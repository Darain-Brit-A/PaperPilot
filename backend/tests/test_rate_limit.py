def test_model_routes_are_limited_per_user(client):
    subject = client.post("/subjects", json={"name": "OS"}).json()["id"]
    codes = [client.post(f"/subjects/{subject}/ask", json={"question": "deadlock?"}).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]
    assert client.post(f"/subjects/{subject}/topics/rebuild").status_code == 429
    assert client.get(f"/subjects/{subject}/topics").status_code == 200  # reads stay open
