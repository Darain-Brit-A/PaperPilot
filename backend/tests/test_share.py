from helpers import subject, upload


def test_shared_bank_has_questions_but_no_notes_and_revoke_is_404(client, work, conn):
    sid = subject(client, "OS")
    upload(client, sid, "paper", "1. Define deadlock. (2)", name="secret-name-2022.pdf")
    upload(client, sid, "notes", "PRIVATE NOTE about deadlock.")
    work()
    client.post(f"/subjects/{sid}/topics/rebuild")
    share = client.post(f"/subjects/{sid}/shares").json()
    stored = conn.execute("select token_hash from shares").fetchone()["token_hash"]
    assert share["token"] != stored and len(share["token"]) >= 32

    public = client.get(f"/shared/{share['token']}")
    assert public.status_code == 200
    body = public.json()
    assert body["subject"] == "OS" and body["topics"][0]["questions"][0]["text"] == "Define deadlock."
    assert "PRIVATE" not in public.text and "secret-name" not in public.text

    assert [s["id"] for s in client.get(f"/subjects/{sid}/shares").json()] == [share["id"]]
    assert client.delete(f"/shares/{share['id']}").status_code == 204
    assert client.get(f"/shared/{share['token']}").status_code == 404
    assert client.get("/shared/nonsense").status_code == 404


def test_shared_link_works_without_signing_in(client, work, monkeypatch):
    sid = subject(client)
    token = client.post(f"/subjects/{sid}/shares").json()["token"]
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    assert client.get("/subjects").status_code == 401
    assert client.get(f"/shared/{token}").status_code == 200


def test_cannot_revoke_someone_elses_share(client, conn):
    sid = conn.execute("insert into subjects (owner, name) values (gen_random_uuid(), 'theirs') returning id").fetchone()["id"]
    share = conn.execute("insert into shares (subject_id, token_hash) values (%s, 'h') returning id", [sid]).fetchone()["id"]
    assert client.delete(f"/shares/{share}").status_code == 404
    assert client.post(f"/subjects/{sid}/shares").status_code == 404
