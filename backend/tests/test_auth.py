import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from paperpilot import auth

KEY = ec.generate_private_key(ec.SECP256R1())
URL = "https://proj.supabase.co"


def token(**over):
    claims = {"sub": str(uuid.uuid4()), "aud": "authenticated", "iss": f"{URL}/auth/v1", "exp": time.time() + 60}
    return jwt.encode(claims | over, KEY, algorithm="ES256")


@pytest.fixture
def supabase(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", URL)
    monkeypatch.setattr(auth, "_signing_key", lambda url, tok: KEY.public_key())


def test_production_without_supabase_refuses_the_dev_user(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    assert client.get("/subjects").status_code == 503


def test_supabase_mode_requires_a_valid_token(client, supabase):
    assert client.get("/subjects").status_code == 401
    for bad in (token(aud="anon"), token(exp=time.time() - 10), token(iss="https://evil"), "junk"):
        assert client.get("/subjects", headers={"Authorization": f"Bearer {bad}"}).status_code == 401
    assert client.get("/subjects", headers={"Authorization": f"Bearer {token()}"}).status_code == 200


def test_dev_mode_blocks_cross_site_writes_and_foreign_hosts(client, monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    r = client.post("/subjects", json={"name": "x"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert client.get("/subjects", headers={"Host": "evil.example"}).status_code == 400
