"""Cited answers over a subject's notes: hybrid retrieval, then quotes verified in code."""
import re
import unicodedata

from . import db

TOP = 6
CANDIDATES = 20
RRF_K = 60

VECTOR_SQL = """select c.id from chunks c join documents d on d.id = c.document_id
where c.subject_id = %s and d.kind = 'notes' order by c.embedding <=> %s::vector, c.id limit %s"""

TEXT_SQL = """with q as (select replace(plainto_tsquery('english', %s)::text, '&', '|')::tsquery as q)
select c.id from chunks c join documents d on d.id = c.document_id, q
where c.subject_id = %s and d.kind = 'notes' and c.tsv @@ q.q order by ts_rank(c.tsv, q.q) desc, c.id limit %s"""


def rrf(rankings: list[list[int]]) -> list[int]:
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking):
            score[key] = score.get(key, 0) + 1 / (RRF_K + rank + 1)
    return sorted(score, key=lambda k: (-score[k], k))


def search(conn, subject_id, question: str, embedder, mode: str = "hybrid") -> list[int]:
    rankings = []
    if mode in ("hybrid", "vector"):
        v = db.vec(embedder.query(question))
        rankings.append([r["id"] for r in conn.execute(VECTOR_SQL, [subject_id, v, CANDIDATES])])
    if mode in ("hybrid", "text"):
        rankings.append([r["id"] for r in conn.execute(TEXT_SQL, [question, subject_id, CANDIDATES])])
    return rrf(rankings)[:TOP]


def retrieve(conn, subject_id, question: str, embedder) -> list[dict]:
    ids = search(conn, subject_id, question, embedder)
    rows = conn.execute(
        "select c.id, c.text, c.page, c.document_id, d.filename from chunks c join documents d on d.id = c.document_id"
        " where c.id = any(%s) and c.subject_id = %s", [ids, subject_id]).fetchall()
    return sorted(rows, key=lambda r: ids.index(r["id"]))


def _normal(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(str.maketrans("‘’“”", "''\"\""))
    return re.sub(r"\s+", " ", text).strip().casefold()


def verify(claims: list[dict], chunks: list[dict]) -> list[dict]:
    """Keep a claim only if its chunk was retrieved and the quote occurs in it. Page numbers come from the database."""
    by_id = {c["id"]: c for c in chunks}
    kept = []
    for claim in claims:
        chunk = by_id.get(claim["chunk_id"])
        quote = _normal(claim["quote"]).strip(" .")
        if chunk and len(quote) >= 12 and quote in _normal(chunk["text"]):
            kept.append({"text": claim["text"], "quote": claim["quote"].strip(), "page": chunk["page"],
                         "filename": chunk.get("filename"), "document_id": chunk.get("document_id")})
    return kept


def answer(conn, subject_id, question: str, lang: str, llm, embedder) -> dict:
    if re.search(r"[஀-௿]", question):
        question = llm.to_english(question)
    chunks = retrieve(conn, subject_id, question, embedder)
    reply = llm.answer(question, chunks) if chunks else {"answerable": False, "claims": []}
    claims = verify(reply["claims"], chunks) if reply["answerable"] else []
    if claims:  # the quote exists; now check that it actually says what the claim says
        claims = [c for c, ok in zip(claims, llm.supported(claims)) if ok]
    translated = False
    if lang == "ta" and claims and (tamil := llm.to_tamil([c["text"] for c in claims])):
        claims = [c | {"text": t} for c, t in zip(claims, tamil)]
        translated = True
    return {"answerable": bool(claims), "claims": claims, "translated": translated, "demo": llm.demo}
