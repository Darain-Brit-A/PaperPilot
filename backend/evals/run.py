"""Retrieval and refusal scorecard on the synthetic samples.

    uv run python evals/run.py            (needs the database from docker compose)

Uses its own throwaway subject and removes it afterwards. Text is read with pdfium, so this measures
retrieval, not OCR.
"""
import uuid
from pathlib import Path

import pypdfium2

from paperpilot import db
from paperpilot.answer import retrieve, search, verify
from paperpilot.embed import FastEmbedder
from paperpilot.llm import FakeLLM
from paperpilot.worker import _store_chunks

SAMPLES = Path(__file__).resolve().parents[2] / "samples"

# (question, page of os-notes.pdf that answers it). Paraphrased on purpose.
CASES = [
    ("Which program sits between the user and the hardware?", 1),
    ("What information does the kernel keep about each process?", 1),
    ("Why is switching between processes considered wasted time?", 1),
    ("What do threads of the same process have in common?", 1),
    ("Which scheduling policy causes short jobs to queue behind a long one?", 2),
    ("How can low priority processes be stopped from waiting forever?", 2),
    ("Which algorithm hands out the CPU in fixed time slices?", 2),
    ("What are the conditions needed for processes to block each other permanently?", 3),
    ("How does the system decide whether granting a resource is safe?", 3),
    ("What must a solution to the critical section problem guarantee?", 3),
    ("Which hardware cache speeds up address translation?", 4),
    ("Can adding more memory frames increase page faults?", 4),
    ("What is it called when the machine does nothing but swap pages?", 4),
    ("Which file layout stores all block pointers in one block?", 5),
    ("Why is direct access poor with a linked file?", 5),
]
OFF_TOPIC = ["What is the capital of France?", "Explain photosynthesis in plants.", "Who won the 1983 cricket world cup?",
             "How do vaccines train the immune system?", "What is the boiling point of ethanol?"]


def main():
    embedder, llm = FastEmbedder(), FakeLLM()
    pages = [p.get_textpage().get_text_range() for p in pypdfium2.PdfDocument(SAMPLES / "os-notes.pdf")]
    with db.connect() as conn:
        db.apply_schema(conn)
        sid = conn.execute("insert into subjects (owner, name) values (%s, 'eval') returning id", [uuid.uuid4()]).fetchone()["id"]
        try:
            doc = conn.execute(
                "insert into documents (subject_id, kind, filename, sha256, content, status)"
                " values (%s, 'notes', 'os-notes.pdf', 'eval', '', 'ready') returning id, subject_id", [sid]).fetchone()
            _store_chunks(conn, doc, pages, embedder)
            page_of = {r["id"]: r["page"] for r in conn.execute("select id, page from chunks where subject_id = %s", [sid])}
            print(f"{len(CASES)} questions, {len(page_of)} chunks on {len(pages)} pages")
            for mode in ("vector", "text", "hybrid"):
                hit1 = hit3 = mrr = 0
                for question, page in CASES:
                    found = [page_of[i] for i in search(conn, sid, question, embedder, mode)]
                    hit1 += found[:1] == [page]
                    hit3 += page in found[:3]
                    mrr += 1 / (found.index(page) + 1) if page in found else 0
                n = len(CASES)
                print(f"{mode:7} hit@1 {hit1}/{n}  hit@3 {hit3}/{n}  MRR {mrr / n:.2f}")

            def claims(question):
                chunks = retrieve(conn, sid, question, embedder)
                reply = llm.answer(question, chunks)
                return verify(reply["claims"], chunks) if reply["answerable"] else []

            print(f"demo mode: answered {sum(bool(claims(q)) for q, _ in CASES)}/{len(CASES)} in-notes questions, "
                  f"refused {sum(not claims(q) for q in OFF_TOPIC)}/{len(OFF_TOPIC)} off-topic questions")
        finally:
            conn.execute("delete from subjects where id = %s", [sid])


if __name__ == "__main__":
    main()
