from conftest import fake_pdf


def subject(client, name="Operating Systems"):
    return client.post("/subjects", json={"name": name}).json()["id"]


def upload(client, sid, kind, *pages, name="a.pdf"):
    return client.post(f"/subjects/{sid}/documents", data={"kind": kind},
                       files={"file": (name, fake_pdf(*pages), "application/pdf")})
