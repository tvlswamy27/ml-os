import base64
import hashlib
import hmac
import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from mlos.ui.api.main import app
from mlos.ui.api.database import Base, get_db

EMAIL = "engineer@mlos.org"


@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    test_client.post("/api/auth/signup", json={"email": EMAIL, "password": "old-password"})
    yield test_client
    if previous:
        app.dependency_overrides[get_db] = previous
    else:
        app.dependency_overrides.pop(get_db)


def request_link(client, headers=None):
    with patch("mlos.ui.api.services.email_service.EmailService.send_password_reset") as send:
        client.post("/api/auth/forgot-password", json={"email": EMAIL}, headers=headers or {})
    return send.call_args.args[1]


def reset(client, token, password="new-password"):
    return client.post("/api/auth/reset-password", json={"token": token, "new_password": password})


def test_reset_changes_password_and_token_is_single_use(client):
    token = request_link(client).split("token=")[1]
    assert reset(client, token).status_code == 200
    assert reset(client, token, "third-password").status_code == 400
    login = client.post("/api/auth/login", json={"email": EMAIL, "password": "new-password"})
    assert login.status_code == 200


def test_token_forged_with_old_default_key_is_rejected(client):
    message = f"1:{int(time.time()) + 3600}"
    signature = hmac.new(b"super-secret-key-for-dev", message.encode(), hashlib.sha256).hexdigest()
    token = base64.urlsafe_b64encode(f"{message}:{signature}".encode()).decode()
    assert reset(client, token).status_code == 400


def test_reset_link_ignores_origin_header(client, monkeypatch):
    monkeypatch.setenv("FRONTEND_URL", "https://mlos.example.org/")
    link = request_link(client, {"Origin": "https://attacker.example"})
    assert link.startswith("https://mlos.example.org/reset-password?token=")


def test_reset_signs_out_existing_sessions(client):
    client.post("/api/auth/login", json={"email": EMAIL, "password": "old-password"})
    assert client.get("/api/auth/me").status_code == 200
    reset(client, request_link(client).split("token=")[1])
    assert client.get("/api/auth/me").status_code == 401
