from helpers import subject, upload

from paperpilot.mock import build

FORMAT = {"sections": [{"name": "Part A", "count": 2, "marks": 2, "choice": False},
                       {"name": "Part B", "count": 1, "marks": 13, "choice": True}]}


def q(i, marks, topic="t", text=None):
    return {"id": i, "marks": marks, "text": text or f"question {i}", "topic_id": topic, "topic": topic}


POOL = [q(1, 2, "x"), q(2, 2, "x"), q(3, 2, "y"), q(4, 13), q(5, 13), q(6, 13)]


def total(paper):
    return sum(item["marks"] for s in paper["sections"] for item in s["items"])


def test_marks_equal_the_format_and_same_seed_same_paper():
    a, b = build(FORMAT, POOL, seed=7), build(FORMAT, list(reversed(POOL)), seed=7)
    assert a == b and a["shortfall"] == []
    assert total(a) == a["total_marks"] == 17
    assert len(a["sections"][1]["items"][0]["options"]) == 2
    assert {o for i in a["sections"][0]["items"] for o in [i["options"][0]["topic"]]} == {"x", "y"}  # spread


def test_same_question_in_two_papers_is_used_once():
    paper = build(FORMAT, [q(1, 2, text="Define a process."), q(2, 2, text="define a  process"), q(4, 13), q(5, 13)], 1)
    assert paper["sections"] == []
    assert paper["shortfall"] == [{"section": "Part A", "marks": 2, "needed": 2, "available": 1}]


def test_mock_endpoint_derives_format_from_latest_paper(client, work):
    sid = subject(client)
    upload(client, sid, "paper", "PART A (2 x 2 = 4)\n1. Define a. (2)\n2. Define b. (2)\nPART B (1 x 13 = 13)\n"
                                 "3. (a) Explain c. (13)\nOR\n(b) Explain d. (13)")
    work()
    fmt = client.get(f"/subjects/{sid}/format").json()
    assert fmt == {"sections": [{"name": "Part A", "count": 2, "marks": 2, "choice": False},
                                {"name": "Part B", "count": 1, "marks": 13, "choice": True}]}
    paper = client.post(f"/subjects/{sid}/mock", json={"seed": 3}).json()
    assert paper["total_marks"] == 17 and paper["shortfall"] == []
    bigger = {"sections": [{"name": "Part A", "count": 9, "marks": 2, "choice": False}]}
    assert client.put(f"/subjects/{sid}/format", json=bigger).status_code == 200
    assert client.post(f"/subjects/{sid}/mock", json={"seed": 3}).json()["shortfall"][0]["available"] == 2


def test_plan_endpoint(client, work):
    sid = subject(client)
    assert client.post(f"/subjects/{sid}/plan", json={"exam_date": "2000-01-01", "today": "2026-01-01"}).status_code == 422
    upload(client, sid, "paper", "1. Define deadlock. (2)")
    work()
    client.post(f"/subjects/{sid}/topics/rebuild")
    r = client.post(f"/subjects/{sid}/plan", json={"exam_date": "2026-01-02", "today": "2026-01-01"})
    assert r.json()["days"][0]["topics"]
