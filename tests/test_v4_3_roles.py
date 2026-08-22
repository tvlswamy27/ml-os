import pytest
from fastapi.testclient import TestClient
from mlos.ui.api.main import app
from mlos.ui.api.models import User, Workspace, WorkspaceMember, Project
from mlos.ui.api.database import get_db, Base, engine, SessionLocal

@pytest.fixture(scope="module", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def test_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture
def setup_roles(test_db_session):
    db = test_db_session
    # Clean up first
    db.query(WorkspaceMember).delete()
    db.query(Project).delete()
    db.query(Workspace).delete()
    db.query(User).delete()
    db.commit()

    # Create users
    admin_user = User(email="admin@test.com", password_hash="hash")
    member_user = User(email="member@test.com", password_hash="hash")
    viewer_user = User(email="viewer@test.com", password_hash="hash")
    other_user = User(email="other@test.com", password_hash="hash")
    
    db.add_all([admin_user, member_user, viewer_user, other_user])
    db.commit()

    # Create Workspace A
    workspace_a = Workspace(name="Workspace A", owner_id=admin_user.id)
    db.add(workspace_a)
    db.commit()
    db.refresh(workspace_a)

    # Memberships for A
    db.add_all([
        WorkspaceMember(workspace_id=workspace_a.id, user_id=admin_user.id, role="admin"),
        WorkspaceMember(workspace_id=workspace_a.id, user_id=member_user.id, role="member"),
        WorkspaceMember(workspace_id=workspace_a.id, user_id=viewer_user.id, role="viewer")
    ])
    
    # Create Project in A
    project_a = Project(workspace_id=workspace_a.id, project_name="Proj A", project_path="path/a")
    db.add(project_a)
    db.commit()
    db.refresh(project_a)

    # Create Workspace B
    workspace_b = Workspace(name="Workspace B", owner_id=other_user.id)
    db.add(workspace_b)
    db.commit()
    db.refresh(workspace_b)
    
    db.add(WorkspaceMember(workspace_id=workspace_b.id, user_id=other_user.id, role="admin"))
    db.commit()

    return {
        "admin": admin_user,
        "member": member_user,
        "viewer": viewer_user,
        "other": other_user,
        "workspace_a": workspace_a,
        "project_a": project_a,
        "workspace_b": workspace_b
    }

def authenticate(client, email):
    # Mock authentication token or use login endpoint
    response = client.post("/api/auth/login", json={"email": email, "password": "password"})
    return response.cookies.get("session_id")

def test_unauthenticated(setup_roles):
    client = TestClient(app)
    ws_id = setup_roles["workspace_a"].id
    
    # Unauthenticated should return 401
    resp = client.get(f"/api/workspaces/{ws_id}/members")
    assert resp.status_code == 401

def test_viewer_permissions(setup_roles):
    client = TestClient(app)
    viewer = setup_roles["viewer"]
    ws_id = setup_roles["workspace_a"].id
    proj_id = setup_roles["project_a"].id
    
    from mlos.ui.api.routers.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: viewer
    
    # Should read
    assert client.get("/api/workspaces").status_code == 200
    assert client.get(f"/api/projects?workspace_id={ws_id}").status_code == 200
    
    # Should not operate
    assert client.post(f"/api/projects?workspace_id={ws_id}", json={"project_name": "x", "project_path": "y"}).status_code == 403
    assert client.post(f"/api/projects/{proj_id}/analyze", json={}).status_code == 403
    assert client.post(f"/api/projects/{proj_id}/run", json={}).status_code == 403
    assert client.post(f"/api/projects/{proj_id}/run/cancel/123").status_code == 403
    
    # Can read members
    assert client.get(f"/api/workspaces/{ws_id}/members").status_code == 200
    
    app.dependency_overrides.clear()

def test_member_permissions(setup_roles):
    client = TestClient(app)
    member = setup_roles["member"]
    ws_id = setup_roles["workspace_a"].id
    proj_id = setup_roles["project_a"].id
    
    from mlos.ui.api.routers.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: member
    
    # Should read
    assert client.get(f"/api/projects?workspace_id={ws_id}").status_code == 200
    
    # Should operate (we might get 400s or 500s because of mock path validation, but not 403)
    # create_project tries to validate path, might throw 400. That means auth passed.
    resp = client.post(f"/api/projects?workspace_id={ws_id}", json={"project_name": "x", "project_path": "y"})
    assert resp.status_code != 403
    
    resp_analyze = client.post(f"/api/projects/{proj_id}/analyze", json={})
    assert resp_analyze.status_code != 403
    
    # Can read members
    assert client.get(f"/api/workspaces/{ws_id}/members").status_code == 200
    
    # Cannot admin (e.g. update roles or delete)
    assert client.delete(f"/api/workspaces/{ws_id}/members/{member.id}").status_code == 403
    
    app.dependency_overrides.clear()

def test_admin_permissions(setup_roles):
    client = TestClient(app)
    admin = setup_roles["admin"]
    ws_id = setup_roles["workspace_a"].id
    other = setup_roles["other"]
    
    from mlos.ui.api.routers.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: admin
    
    # Should read members
    resp = client.get(f"/api/workspaces/{ws_id}/members")
    assert resp.status_code == 200
    assert len(resp.json()) == 3
    
    # Should add member
    resp_add = client.post(f"/api/workspaces/{ws_id}/members", json={"email": other.email})
    assert resp_add.status_code == 201
    
    # Should update role
    resp_update = client.patch(f"/api/workspaces/{ws_id}/members/{other.id}", json={"role": "viewer"})
    assert resp_update.status_code == 200
    assert resp_update.json()["role"] == "viewer"
    
    # Should remove member
    resp_remove = client.delete(f"/api/workspaces/{ws_id}/members/{other.id}")
    assert resp_remove.status_code == 204
    
    app.dependency_overrides.clear()

def test_final_admin_protection(setup_roles):
    client = TestClient(app)
    admin = setup_roles["admin"]
    ws_id = setup_roles["workspace_a"].id
    
    from mlos.ui.api.routers.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: admin
    
    # Try demote self
    resp_demote = client.patch(f"/api/workspaces/{ws_id}/members/{admin.id}", json={"role": "member"})
    assert resp_demote.status_code == 409
    
    # Try remove self
    resp_remove = client.delete(f"/api/workspaces/{ws_id}/members/{admin.id}")
    assert resp_remove.status_code == 409
    
    app.dependency_overrides.clear()

def test_cross_workspace_isolation(setup_roles):
    client = TestClient(app)
    admin = setup_roles["admin"] # Admin of A
    ws_b_id = setup_roles["workspace_b"].id
    
    from mlos.ui.api.routers.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: admin
    
    # Cannot access workspace B
    resp = client.get(f"/api/projects?workspace_id={ws_b_id}")
    assert resp.status_code == 403
    
    resp_members = client.get(f"/api/workspaces/{ws_b_id}/members")
    assert resp_members.status_code == 403
    
    app.dependency_overrides.clear()
