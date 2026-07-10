from tests.conftest import auth_header, make_user


def test_register_creates_user(client):
    response = client.post("/auth/register", json={
        "username": "newuser", "password": "supersecret1", "role": "viewer",
    })
    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "newuser"
    assert body["role"] == "viewer"
    assert "hashed_password" not in body  # never leak the hash in a response


def test_register_rejects_duplicate_username(client):
    client.post("/auth/register", json={"username": "dupe", "password": "supersecret1"})
    response = client.post("/auth/register", json={"username": "dupe", "password": "different1"})
    assert response.status_code == 400


def test_login_succeeds_with_correct_credentials(client, db_session):
    from app.models.user import Role
    make_user(db_session, "bria", "correcthorse1", Role.ADMIN)

    response = client.post("/auth/login", data={"username": "bria", "password": "correcthorse1"})
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_fails_with_wrong_password(client, db_session):
    from app.models.user import Role
    make_user(db_session, "bria", "correcthorse1", Role.ADMIN)

    response = client.post("/auth/login", data={"username": "bria", "password": "wrongpassword"})
    assert response.status_code == 401


def test_protected_route_rejects_missing_token(client):
    response = client.get("/products")
    assert response.status_code == 401


def test_protected_route_rejects_invalid_token(client):
    response = client.get("/products", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401
