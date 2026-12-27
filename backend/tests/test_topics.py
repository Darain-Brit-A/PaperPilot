import numpy as np
from helpers import subject, upload

from paperpilot.topics import cluster

PAPER_1 = "1. Define deadlock conditions. (2)\n2. Define deadlock conditions again. (2)\n3. Explain paging frames. (13)"
PAPER_2 = "1. Explain paging frames. (13)"


def test_cluster_groups_similar_vectors():
    a, b = np.array([1.0, 0]), np.array([0, 1.0])
    assert sorted(map(sorted, cluster([a, b, a], 0.8))) == [[0, 2], [1]]
    assert cluster([], 0.8) == []


def setup(client, work):
    sid = subject(client)
    upload(client, sid, "paper", PAPER_1, name="2022.pdf")
    upload(client, sid, "paper", PAPER_2, name="2023.pdf")
    work()
    return sid


def test_frequency_counts_papers_and_weight_is_share_of_marks(client, work):
    sid = setup(client, work)
    assert client.post(f"/subjects/{sid}/topics/rebuild").status_code == 200
    report = client.get(f"/subjects/{sid}/topics").json()
    assert report["papers"] == 2 and report["ungrouped"] == 0
    by_size = {len(t["questions"]): t for t in report["topics"]}
    assert by_size[2]["frequency"] == 2 or by_size[2]["frequency"] == 1
    deadlock = next(t for t in report["topics"] if "deadlock" in t["questions"][0]["text"].lower())
    paging = next(t for t in report["topics"] if "paging" in t["questions"][0]["text"].lower())
    assert deadlock["frequency"] == 1  # asked twice, but in one paper
    assert paging["frequency"] == 2
    assert paging["weight"] == round(26 / 30, 4)


def test_rename_survives_rebuild(client, work):
    sid = setup(client, work)
    client.post(f"/subjects/{sid}/topics/rebuild")
    topic = client.get(f"/subjects/{sid}/topics").json()["topics"][0]
    assert client.patch(f"/topics/{topic['id']}", json={"name": "My name"}).status_code == 200
    client.post(f"/subjects/{sid}/topics/rebuild")
    names = [t["name"] for t in client.get(f"/subjects/{sid}/topics").json()["topics"]]
    assert names.count("My name") == 1


def test_sample_papers_give_exact_labels_and_marks(client, conn, db_url):
    """Uses the text layer via pdfium so it stays fast; test_docling covers OCR."""
    import pypdfium2

    from paperpilot.questions import extract
    from pathlib import Path

    samples = Path(__file__).resolve().parents[2] / "samples"
    for name in ("os-paper-2022.pdf", "os-paper-2023.pdf"):
        pages = [p.get_textpage().get_text_range() for p in pypdfium2.PdfDocument(samples / name)]
        questions, unparsed = extract(pages)
        assert [(q["label"], q["marks"]) for q in questions] == [(str(i), 2) for i in range(1, 6)] + [
            ("6(a)", 13), ("6(b)", 13), ("7(a)", 13), ("7(b)", 13), ("8(a)", 15), ("8(b)", 15)]
        assert unparsed == []
