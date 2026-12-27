from conftest import fake_pdf


def new_subject(client):
    return client.post("/subjects", json={"name": "OS"}).json()["id"]


def upload(client, subject, text, **headers):
    return client.post(f"/subjects/{subject}/documents", data={"kind": "notes"},
                       files={"file": ("n.pdf", fake_pdf(text))}, headers=headers)


def test_daily_model_limit_is_stored_in_the_database(client, conn, monkeypatch):
    monkeypatch.setenv("LLM_DAILY_LIMIT", "2")
    subject = new_subject(client)
    codes = [client.post(f"/subjects/{subject}/ask", json={"question": "deadlock?"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert conn.execute("select calls from llm_usage").fetchone()["calls"] >= 2


def test_storage_cap_per_user(client, monkeypatch):
    monkeypatch.setenv("STORAGE_LIMIT_MB", "1")
    subject = new_subject(client)
    assert upload(client, subject, "a" * 700_000).status_code == 201
    assert upload(client, subject, "b" * 700_000).status_code == 413
    assert upload(client, subject, "a" * 700_000).status_code == 200  # same file again stores nothing new


def test_upload_ticket_replaces_sign_in_once(client, monkeypatch):
    subject, other = new_subject(client), new_subject(client)
    ticket = client.post(f"/subjects/{subject}/upload-ticket").json()["ticket"]
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")  # sign-in is now required
    assert upload(client, subject, "no sign in").status_code == 401
    assert upload(client, other, "wrong subject", **{"X-Upload-Ticket": ticket}).status_code == 401
    ticket_header = {"X-Upload-Ticket": ticket}
    assert upload(client, subject, "used up by the wrong subject", **ticket_header).status_code == 401
    monkeypatch.delenv("SUPABASE_URL")
    ticket_header = {"X-Upload-Ticket": client.post(f"/subjects/{subject}/upload-ticket").json()["ticket"]}
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    assert upload(client, subject, "with ticket", **ticket_header).status_code == 201
    assert upload(client, subject, "ticket reused", **ticket_header).status_code == 401
