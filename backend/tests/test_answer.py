from helpers import subject, upload

from paperpilot.answer import verify

CHUNKS = [{"id": 1, "text": "A deadlock needs four conditions:\nmutual exclusion and  circular wait.", "page": 3}]


def claim(**over):
    return {"text": "t", "chunk_id": 1, "quote": "four conditions: mutual exclusion and circular wait"} | over


def test_quote_must_occur_in_the_cited_chunk():
    assert verify([claim()], CHUNKS)[0]["page"] == 3
    assert verify([claim(quote="deadlock is caused by low memory")], CHUNKS) == []
    assert verify([claim(chunk_id=99)], CHUNKS) == []
    assert verify([claim(quote="a")], CHUNKS) == []


def test_quote_match_ignores_case_quotes_and_line_breaks():
    chunks = [{"id": 1, "text": "Belady’s anomaly: more frames,\nmore faults.", "page": 1}]
    assert verify([claim(quote="belady's ANOMALY: more frames, more faults")], chunks)


def ask(client, sid, question, **kw):
    return client.post(f"/subjects/{sid}/ask", json={"question": question, **kw}).json()


def notes(client, work):
    sid = subject(client)
    upload(client, sid, "notes", "Paging removes external fragmentation.",
           "A semaphore is an integer variable accessed through wait and signal.")
    work()
    return sid


def test_answer_cites_the_page_from_the_database(client, work):
    sid = notes(client, work)
    r = ask(client, sid, "What is a semaphore?")
    assert r["answerable"] and r["claims"][0]["page"] == 2 and r["claims"][0]["filename"] == "a.pdf"
    assert r["claims"][0]["quote"] in "A semaphore is an integer variable accessed through wait and signal."


def test_off_topic_question_is_refused(client, work):
    sid = notes(client, work)
    assert ask(client, sid, "What is the capital of France?") == {
        "answerable": False, "claims": [], "translated": False, "demo": True}


def test_invented_quote_from_the_model_is_dropped(client, work):
    sid = notes(client, work)
    client.app.state.llm.answer = lambda q, chunks: {
        "answerable": True, "claims": [{"text": "lie", "chunk_id": chunks[0]["id"], "quote": "semaphores are a kind of fruit"}]}
    r = ask(client, sid, "What is a semaphore?")
    assert (r["answerable"], r["claims"]) == (False, [])


def test_another_subjects_chunk_is_never_retrieved(client, work):
    notes(client, work)
    other = subject(client, "History")
    upload(client, other, "notes", "The French Revolution began in 1789.")
    work()
    seen = []
    client.app.state.llm.answer = lambda q, chunks: seen.extend(chunks) or {"answerable": False, "claims": []}
    ask(client, other, "What is a semaphore?")
    assert [c["text"] for c in seen] == ["The French Revolution began in 1789."]


def test_question_is_validated(client):
    sid = subject(client)
    assert client.post(f"/subjects/{sid}/ask", json={"question": ""}).status_code == 422
    assert client.post(f"/subjects/{sid}/ask", json={"question": "q", "lang": "fr"}).status_code == 422


def test_claim_its_quote_does_not_support_is_dropped(client, work):
    sid = notes(client, work)
    llm = client.app.state.llm
    llm.supported = lambda claims: [False] * len(claims)
    r = ask(client, sid, "What is a semaphore?")
    assert not r["answerable"] and r["claims"] == []
