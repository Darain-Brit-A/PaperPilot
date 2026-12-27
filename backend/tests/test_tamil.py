from helpers import subject, upload

NOTE = "A semaphore is an integer variable accessed through wait and signal."


def test_citations_are_identical_in_both_languages(client, work):
    sid = subject(client)
    upload(client, sid, "notes", NOTE)
    work()
    llm = client.app.state.llm
    llm.to_tamil = lambda texts: ["செமாஃபோர் விளக்கம்" for _ in texts]
    asked = []
    llm.to_english = lambda q: asked.append(q) or "What is a semaphore?"
    url = f"/subjects/{sid}/ask"
    en = client.post(url, json={"question": "What is a semaphore?"}).json()
    ta = client.post(url, json={"question": "செமாஃபோர் என்றால் என்ன?", "lang": "ta"}).json()
    assert asked == ["செமாஃபோர் என்றால் என்ன?"] and ta["translated"] and not en["translated"]
    assert ta["claims"][0]["text"] != en["claims"][0]["text"]
    drop = lambda r: [{k: v for k, v in c.items() if k != "text"} for c in r["claims"]]
    assert drop(ta) == drop(en)


def test_demo_mode_says_it_did_not_translate(client, work):
    sid = subject(client)
    upload(client, sid, "notes", NOTE)
    work()
    r = client.post(f"/subjects/{sid}/ask", json={"question": "What is a semaphore?", "lang": "ta"}).json()
    assert r["answerable"] and not r["translated"] and r["demo"]
