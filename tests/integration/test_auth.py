import pytest

from app.core.security import create_access_token

VALID_USER = {"email": "alice@example.com", "full_name": "Alice", "password": "motdepasse123"}


def test_signup_returns_profile_without_password(client):
    response = client.post("/signup", json=VALID_USER)
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "full_name", "created_at"}
    assert response.headers["Location"] == f"/users/{body['id']}"


def test_signup_refuses_duplicate_email_regardless_of_case(client):
    client.post("/signup", json=VALID_USER)
    response = client.post("/signup", json={**VALID_USER, "email": "ALICE@example.com"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "email_already_used"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"email": "pas-un-email"}, "body.email"),
        ({"password": "court"}, "body.password"),
        ({"full_name": "   "}, "body.full_name"),
        ({"is_admin": True}, "body.is_admin"),
    ],
)
def test_signup_refuses_invalid_data(client, overrides, field):
    response = client.post("/signup", json={**VALID_USER, **overrides})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == [field]


def test_validation_error_does_not_echo_password(client):
    response = client.post("/signup", json={**VALID_USER, "password": "s3cr3t"})
    assert response.status_code == 422
    assert "s3cr3t" not in response.text


def test_login_is_case_insensitive_on_email(client):
    client.post("/signup", json=VALID_USER)
    response = client.post(
        "/login", data={"username": "Alice@Example.com", "password": VALID_USER["password"]}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600

    me = client.get("/users/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.json()["email"] == VALID_USER["email"]


def test_login_failures_are_indistinguishable(client):
    client.post("/signup", json=VALID_USER)
    wrong_password = client.post(
        "/login", data={"username": VALID_USER["email"], "password": "mauvais-mdp"}
    )
    unknown_email = client.post(
        "/login", data={"username": "inconnu@example.com", "password": "mauvais-mdp"}
    )
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert wrong_password.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/users/me"),
        ("GET", "/users/1"),
        ("GET", "/projects"),
        ("POST", "/projects"),
        ("GET", "/projects/1"),
        ("PUT", "/projects/1"),
        ("DELETE", "/projects/1"),
        ("GET", "/projects/1/members"),
        ("POST", "/projects/1/members"),
        ("PUT", "/projects/1/members/1"),
        ("DELETE", "/projects/1/members/1"),
        ("GET", "/projects/1/tasks"),
        ("POST", "/projects/1/tasks"),
        ("GET", "/tasks/1"),
        ("PUT", "/tasks/1"),
        ("DELETE", "/tasks/1"),
        ("GET", "/tasks/1/comments"),
        ("POST", "/tasks/1/comments"),
    ],
)
def test_protected_routes_require_a_token(client, method, path):
    response = client.request(method, path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_token_and_deleted_account_are_refused(client):
    for token in ("n-importe-quoi", create_access_token(9999)):
        response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_token"


def test_public_profile_hides_email(client, make_account):
    alice, bob = make_account("alice"), make_account("bob")
    response = client.get(f"/users/{bob.id}", headers=alice.headers)
    assert response.status_code == 200
    assert set(response.json()) == {"id", "full_name", "created_at"}


def test_unknown_user_returns_404(client, make_account):
    response = client.get("/users/999", headers=make_account("alice").headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "user_not_found"
