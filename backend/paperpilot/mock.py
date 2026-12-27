"""A mock paper is picked by code from real past questions, never written by a model."""
import random
import re
from collections import Counter


def build(fmt: dict, questions: list[dict], seed: int) -> dict:
    """Fill the format exactly, or report what is missing. Same seed, same paper."""
    unique = {}
    for q in sorted(questions, key=lambda q: (q["text"], q["id"])):
        unique.setdefault(re.sub(r"\W+", "", q["text"].lower()), q)
    pool = list(unique.values())
    random.Random(seed).shuffle(pool)

    needed, available = Counter(), Counter(q["marks"] for q in pool)
    for s in fmt["sections"]:
        needed[s["marks"]] += s["count"] * (2 if s["choice"] else 1)
    shortfall = [{"section": ", ".join(s["name"] for s in fmt["sections"] if s["marks"] == marks), "marks": marks,
                  "needed": n, "available": available[marks]} for marks, n in needed.items() if available[marks] < n]
    total = sum(s["count"] * s["marks"] for s in fmt["sections"])
    if shortfall:
        return {"seed": seed, "total_marks": total, "sections": [], "shortfall": shortfall}

    used_topics, sections, number = Counter(), [], 0
    for s in fmt["sections"]:
        items = []
        for _ in range(s["count"]):
            options = []
            for _ in range(2 if s["choice"] else 1):
                # Least-used topic first, so one topic does not fill the paper; ties keep the shuffled order.
                q = min((q for q in pool if q["marks"] == s["marks"]), key=lambda q: used_topics[q["topic_id"]])
                pool.remove(q)
                used_topics[q["topic_id"]] += 1
                options.append({"text": q["text"], "topic": q.get("topic")})
            number += 1
            items.append({"number": number, "marks": s["marks"], "options": options})
        sections.append({"name": s["name"], "items": items})
    return {"seed": seed, "total_marks": total, "sections": sections, "shortfall": []}


def format_of(questions: list[dict]) -> dict:
    """Read the format off one paper's questions: sections, how many numbers in each, their marks and choices."""
    sections: dict[str, dict[str, dict]] = {}
    for q in questions:
        if q["marks"]:
            number = q["label"].split("(")[0]
            entry = sections.setdefault(q["section"] or "Questions", {}).setdefault(
                number, {"marks": q["marks"], "choice": False})
            entry["choice"] |= bool(q["choice_group"])
    out = []
    for name, numbers in sections.items():
        marks, choice = Counter((n["marks"], n["choice"]) for n in numbers.values()).most_common(1)[0][0]
        count = sum(n["marks"] == marks for n in numbers.values())
        out.append({"name": name, "count": count, "marks": marks, "choice": choice})
    return {"sections": out}
