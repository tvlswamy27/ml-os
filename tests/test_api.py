import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

from mlos.ui.api.main import app
from mlos.ui.api.database import Base, get_db
import mlos.ui.api.models as models

from sqlalchemy.pool import StaticPool

# Configure isolated testing SQLite in-memory database
SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Re-create tables inside in-memory testing DB
Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Override FastAPI database session dependency provider
app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    """Ensure database state is clean before each test run."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


# --- 1. AUTH TESTS ---

def test_signup_success():
    response = client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["email"] == "engineer@mlos.org"

def test_signup_duplicate_email():
    # Register first
    client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    # Register same email again
    response = client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "anotherpassword"}
    )
    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]

def test_login_success():
    client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    assert response.status_code == 200
    assert "session_id" in response.cookies
    assert response.json()["email"] == "engineer@mlos.org"

def test_login_invalid_credentials():
    client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "engineer@mlos.org", "password": "wrongpassword"}
    )
    assert response.status_code == 401
    assert "Invalid email or password." in response.json()["detail"]

def test_me_authenticated():
    client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    session_cookie = login_resp.cookies.get("session_id")
    
    # Request profile passing session cookie
    response = client.get("/api/auth/me", cookies={"session_id": session_cookie})
    assert response.status_code == 200
    assert response.json()["email"] == "engineer@mlos.org"

def test_me_unauthenticated():
    response = client.get("/api/auth/me")
    assert response.status_code == 401

def test_logout():
    client.post(
        "/api/auth/signup",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "engineer@mlos.org", "password": "securepassword123"}
    )
    session_cookie = login_resp.cookies.get("session_id")
    
    # Perform logout
    logout_resp = client.post("/api/auth/logout", cookies={"session_id": session_cookie})
    assert logout_resp.status_code == 200
    
    # Session cookie must be empty or invalid now
    me_resp = client.get("/api/auth/me", cookies={"session_id": session_cookie})
    assert me_resp.status_code == 401

def test_expired_session():
    db = TestingSessionLocal()
    # Create user manually
    user = models.User(email="test@mlos.org", password_hash="dummy")
    db.add(user)
    db.commit()
    
    # Create an expired session
    session_id = "expired-token-id"
    session = models.Session(
        id=session_id,
        user_id=user.id,
        expires_at=datetime.utcnow() - timedelta(minutes=10)
    )
    db.add(session)
    db.commit()
    db.close()
    
    # Request /me using expired session
    response = client.get("/api/auth/me", cookies={"session_id": session_id})
    assert response.status_code == 401


# --- 2. AUTHORIZATION TESTS ---
