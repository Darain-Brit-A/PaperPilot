"""Group a subject's questions into topics; count in how many papers each appears."""
import json

import numpy as np

from . import config, db


def cluster(vectors: list, threshold: float) -> list[list[int]]:
    """Average-linkage agglomerative clustering on cosine similarity."""
    if not vectors:
        return []
    m = np.array(vectors, dtype=float)
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    sim = m @ m.T
    np.fill_diagonal(sim, -np.inf)
    groups = [[i] for i in range(len(vectors))]
    # shortcut: O(n^3) overall, fine for a few hundred questions per subject.
    while len(groups) > 1:
        i, j = divmod(int(np.argmax(sim)), len(groups))
        if sim[i, j] < threshold:
            break
        i, j = min(i, j), max(i, j)
        a, b = len(groups[i]), len(groups[j])
        sim[i] = sim[:, i] = (a * sim[i] + b * sim[j]) / (a + b)
        sim[i, i] = -np.inf
        sim = np.delete(np.delete(sim, j, 0), j, 1)
        groups[i] += groups.pop(j)
    return groups


def rebuild(conn, subject_id, llm, threshold: float) -> None:
    rows = conn.execute("select id, text, embedding::text as v, topic_id from questions where subject_id = %s order by id",
                        [subject_id]).fetchall()
    groups = cluster([json.loads(r["v"]) for r in rows], threshold)
    names = llm.name_topics([[rows[i]["text"] for i in g[:3]] for g in groups]) if groups else []
    renamed = conn.execute("select id from topics where subject_id = %s and renamed", [subject_id]).fetchall()

    # A renamed topic moves to whichever new group holds most of its questions.
    keep: dict[int, object] = {}
    for topic in renamed:
        overlap = [(sum(rows[i]["topic_id"] == topic["id"] for i in g), n) for n, g in enumerate(groups) if n not in keep]
        count, n = max(overlap, default=(0, None))
        if count:
            keep[n] = topic["id"]

    with conn.transaction():
        conn.execute("delete from topics where subject_id = %s and not (id = any(%s))", [subject_id, list(keep.values())])
        for n, group in enumerate(groups):
            topic_id = keep.get(n) or conn.execute(
                "insert into topics (subject_id, name) values (%s, %s) returning id", [subject_id, names[n]]).fetchone()["id"]
            conn.execute("update questions set topic_id = %s where id = any(%s)", [topic_id, [rows[i]["id"] for i in group]])


def report(conn, subject_id) -> dict:
    topics = conn.execute("select id, name, renamed from topics where subject_id = %s", [subject_id]).fetchall()
    questions = conn.execute(
        "select q.topic_id, q.document_id, q.label, q.marks, q.page, q.text, d.filename as paper from questions q"
        " join documents d on d.id = q.document_id where q.subject_id = %s order by d.filename, q.id", [subject_id]).fetchall()
    total = sum(q["marks"] or 0 for q in questions)
    out = []
    for t in topics:
        mine = [q for q in questions if q["topic_id"] == t["id"]]
        if mine:
            marks = sum(q["marks"] or 0 for q in mine)
            out.append(t | {"frequency": len({q["document_id"] for q in mine}),
                            "weight": round(marks / total, 4) if total else 0,
                            "questions": [{k: q[k] for k in ("label", "marks", "page", "text", "paper")} for q in mine]})
    out.sort(key=lambda t: (-t["frequency"], -t["weight"], t["name"]))
    return {"papers": len({q["document_id"] for q in questions}), "topics": out,
            "ungrouped": sum(q["topic_id"] is None for q in questions)}


def threshold(embedder) -> float:
    return float(config.get("TOPIC_THRESHOLD") or getattr(embedder, "topic_threshold", 0.8))
