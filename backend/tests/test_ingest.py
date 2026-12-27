from helpers import subject, upload

PHRASE = "mutual exclusion, hold and wait, no preemption, and circular wait"


def docs(client, sid):
    return client.get(f"/subjects/{sid}/documents").json()


def test_known_phrase_is_stored_on_the_right_page(client, work, conn):
    sid = subject(client)
    assert upload(client, sid, "notes", "Processes and threads.", f"Deadlock needs {PHRASE}.").status_code == 201
    assert docs(client, sid)[0]["status"] == "queued"
    work()
    doc = docs(client, sid)[0]
    assert (doc["status"], doc["pages"]) == ("ready", 2)
    rows = conn.execute("select page from chunks where text like %s", [f"%{PHRASE}%"]).fetchall()
    assert [r["page"] for r in rows] == [2]


def test_same_file_twice_is_one_document(client):
    sid = subject(client)
    first = upload(client, sid, "notes", "Same.")
    second = upload(client, sid, "notes", "Same.")
    assert second.status_code == 200 and second.json()["id"] == first.json()["id"]
    assert len(docs(client, sid)) == 1


def test_corrupt_pdf_becomes_failed(client, work):
    sid = subject(client)
    upload(client, sid, "notes", "corrupt")
    work()
    doc = docs(client, sid)[0]
    assert doc["status"] == "failed" and doc["error"]


def test_upload_rejects_non_pdf_and_oversize(client, monkeypatch):
    sid = subject(client)
    url = f"/subjects/{sid}/documents"
    r = client.post(url, data={"kind": "notes"}, files={"file": ("a.pdf", b"<html>", "application/pdf")})
    assert r.status_code == 415
    monkeypatch.setattr("paperpilot.api.MAX_UPLOAD", 100)
    r = client.post(url, data={"kind": "notes"}, files={"file": ("a.pdf", b"%PDF-" + b"x" * 200, "application/pdf")})
    assert r.status_code == 413
    assert client.post(url, data={"kind": "evil"}, files={"file": ("a.pdf", b"%PDF-", "application/pdf")}).status_code == 422


def test_other_owners_subject_is_404(client, conn):
    sid = conn.execute(
        "insert into subjects (owner, name) values (gen_random_uuid(), 'theirs') returning id").fetchone()["id"]
    assert docs(client, sid) == {"detail": "Not found"}
    assert upload(client, sid, "notes", "x").status_code == 404
    assert client.get("/subjects").json() == []


def test_delete_document_removes_its_chunks(client, work, conn):
    sid = subject(client)
    did = upload(client, sid, "notes", "Gone soon.").json()["id"]
    work()
    assert client.delete(f"/documents/{did}").status_code == 204
    assert conn.execute("select count(*) as n from chunks").fetchone()["n"] == 0


def test_document_stuck_after_three_attempts_is_failed(client, work, conn):
    sid = subject(client)
    upload(client, sid, "notes", "Crashes the worker.")
    conn.execute("update documents set status='processing', attempts=3, claimed_at=now() - interval '2 hours'")
    work()
    assert docs(client, sid)[0]["status"] == "failed"


def test_huge_request_is_refused_before_it_is_read(client):
    sid = subject(client)
    r = client.post(f"/subjects/{sid}/documents", headers={"Content-Length": str(500 * 1024 * 1024)}, content=b"x")
    assert r.status_code == 413
