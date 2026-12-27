"""Claims queued documents and turns them into chunks and questions. Run: python -m paperpilot.worker"""
import logging
import time

from . import db
from .chunking import chunk_page
from .llm import STOP
from .questions import extract

MAX_ATTEMPTS = 3
log = logging.getLogger("paperpilot.worker")

CLAIM = """
update documents set status = 'processing', claimed_at = now(), attempts = attempts + 1
where id = (
  select id from documents
  where status = 'queued' or (status = 'processing' and claimed_at < now() - interval '30 minutes')
  order by created_at for update skip locked limit 1)
returning id, subject_id, kind, content, attempts
"""


def process_one(conn, parser, embedder) -> bool:
    doc = conn.execute(CLAIM).fetchone()
    if not doc:
        return False
    try:
        if doc["attempts"] > MAX_ATTEMPTS:
            raise ValueError("gave up after repeated crashes")
        pages = parser.parse(bytes(doc["content"]))
        if not any(p.strip() for p in pages):
            raise ValueError("no text found")
        unparsed = []
        with conn.transaction():
            conn.execute("delete from chunks where document_id = %s", [doc["id"]])
            conn.execute("delete from questions where document_id = %s", [doc["id"]])
            if doc["kind"] == "notes":
                _store_chunks(conn, doc, pages, embedder)
            else:
                unparsed = _store_questions(conn, doc, pages, embedder)
            conn.execute("update documents set status = 'ready', error = null, pages = %s, unparsed_pages = %s"
                         " where id = %s", [len(pages), unparsed, doc["id"]])
    except Exception as e:
        log.exception("document %s failed", doc["id"])
        conn.execute("update documents set status = 'failed', error = %s where id = %s",
                     [f"Could not read this PDF ({type(e).__name__})", doc["id"]])
    return True


def _store_chunks(conn, doc, pages, embedder):
    rows = [(n, chunk) for n, text in enumerate(pages, 1) for chunk in chunk_page(text)]
    for (page, chunk), v in zip(rows, embedder.passages([c for _, c in rows])):
        conn.execute("insert into chunks (document_id, subject_id, page, text, embedding) values (%s,%s,%s,%s,%s::vector)",
                     [doc["id"], doc["subject_id"], page, chunk, db.vec(v)])


def _topic_text(text):
    """Drop "Explain", "Define" and friends so questions group by subject matter, not by verb."""
    return " ".join(w for w in text.split() if w.lower().strip(".,:?") not in STOP) or text


def _store_questions(conn, doc, pages, embedder):
    questions, unparsed = extract(pages)
    for q, v in zip(questions, embedder.passages([_topic_text(q["text"]) for q in questions])):
        conn.execute(
            "insert into questions (subject_id, document_id, label, section, marks, page, choice_group, text, embedding)"
            " values (%s,%s,%s,%s,%s,%s,%s,%s,%s::vector)",
            [doc["subject_id"], doc["id"], q["label"], q["section"], q["marks"], q["page"], q["choice_group"], q["text"],
             db.vec(v)])
    return unparsed


def main():
    from .embed import make_embedder
    from .parser import DoclingParser

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    parser, embedder = DoclingParser(), make_embedder()
    with db.connect() as conn:
        db.apply_schema(conn)
    log.info("worker ready")
    while True:
        try:
            with db.connect() as conn:
                while process_one(conn, parser, embedder):
                    log.info("processed a document")
        except Exception:
            log.exception("database unavailable, retrying")
        time.sleep(2)


if __name__ == "__main__":
    main()
