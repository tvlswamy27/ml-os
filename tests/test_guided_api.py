import pytest
from fastapi.testclient import TestClient

from mlos.ui.api.main import app
from mlos.ui.api.routers.auth import get_current_user


class FakeUser:
    def __init__(self, user_id):
        self.id = user_id


@pytest.fixture
def as_user(tmp_path, monkeypatch):
    monkeypatch.setenv("MLOS_GUIDED_DIR", str(tmp_path))
    previous = app.dependency_overrides.get(get_current_user)

    def switch(user_id):
        app.dependency_overrides[get_current_user] = lambda: FakeUser(user_id)
        return TestClient(app)

    yield switch
    if previous:
        app.dependency_overrides[get_current_user] = previous
    else:
        app.dependency_overrides.pop(get_current_user, None)


def test_login_required():
    assert TestClient(app).get("/api/guided/projects").status_code == 401


def test_full_flow_and_isolation(as_user):
    client = as_user(1)
    view = client.post("/api/guided/sample", data={"title": "Churn", "problem": "Who will leave?"}).json()
    assert view["name"] == "Churn"
    assert view["step"]["findings"][0] == "Your problem: Who will leave?"
    base = f"/api/guided/projects/{view['id']}"
    while view["current"]:
        response = client.post(f"{base}/submit", json={"stage": view["current"], "choices": {}})
        assert response.status_code == 200, response.text
        view = response.json()

    assert view["metrics"] and view["scores"]
    assert client.get(f"{base}/download/report.docx").status_code == 200
    assert client.get(f"{base}/download/project.json").status_code == 404
    assert client.post(f"{base}/quiz", json={"stage": "problem", "results": [True]}).status_code == 204
    stale = client.post(f"{base}/submit", json={"stage": "problem", "choices": {}})
    assert stale.status_code == 409

    other = as_user(2)
    assert other.get("/api/guided/projects").json() == []
    assert other.get(base).status_code == 404
    assert other.delete(base).status_code == 404

    client = as_user(1)
    assert client.delete(base).status_code == 204


def test_bad_uploads(as_user):
    client = as_user(1)
    assert client.post("/api/guided/projects", files={"file": ("a.txt", b"x")}).status_code == 400
    assert client.post("/api/guided/projects", files={"file": ("a.csv", b"a,b\n1,2\n")}).status_code == 400
