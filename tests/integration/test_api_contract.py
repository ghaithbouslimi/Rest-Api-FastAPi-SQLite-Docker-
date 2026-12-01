"""Tests du contrat de l'API : routes du cahier des charges, documentation et erreurs."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_user
from app.main import create_app

REQUIRED_ROUTES = {
    ("post", "/signup"),
    ("post", "/login"),
    ("get", "/users/{user_id}"),
    ("get", "/projects"),
    ("post", "/projects"),
    ("get", "/projects/{project_id}"),
    ("put", "/projects/{project_id}"),
    ("delete", "/projects/{project_id}"),
    ("get", "/projects/{project_id}/tasks"),
    ("post", "/projects/{project_id}/tasks"),
    ("get", "/tasks/{task_id}"),
    ("put", "/tasks/{task_id}"),
    ("delete", "/tasks/{task_id}"),
    ("get", "/tasks/{task_id}/comments"),
    ("post", "/tasks/{task_id}/comments"),
}


def test_all_required_routes_are_documented(client):
    paths = client.get("/openapi.json").json()["paths"]
    documented = {(method, path) for path, methods in paths.items() for method in methods}
    assert documented >= REQUIRED_ROUTES


def test_swagger_is_available_and_documents_actual_error_format(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    flows = schema["components"]["securitySchemes"]["OAuth2PasswordBearer"]["flows"]
    assert flows["password"]["tokenUrl"] == "login"


def test_application_starts_and_creates_its_schema():
    with TestClient(create_app()) as started:
        assert started.get("/docs").status_code == 200


def test_unknown_route_and_method_use_the_common_error_format(client):
    missing = client.get("/inconnu")
    assert (missing.status_code, missing.json()["error"]["code"]) == (404, "not_found")
    wrong_method = client.patch("/projects")
    assert wrong_method.status_code == 405
    assert wrong_method.json()["error"]["code"] == "method_not_allowed"


@pytest.mark.parametrize("value", ["0", "-1", "abc", str(2**63)])
def test_invalid_identifiers_are_refused(client, make_account, value):
    headers = make_account("alice").headers
    for path in ("/users", "/projects", "/tasks"):
        assert client.get(f"{path}/{value}", headers=headers).status_code == 422
    response = client.get("/projects", params={"owner_id": value}, headers=headers)
    assert response.status_code == 422


def test_malformed_json_is_refused(client, make_account):
    response = client.post(
        "/projects",
        content="{invalide",
        headers={**make_account("alice").headers, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (RuntimeError("détail interne"), 500, "internal_error"),
        (IntegrityError("détail interne", {}, Exception("détail interne")), 409, "conflict"),
    ],
)
def test_internal_details_are_never_exposed(api, error, status, code):
    def fail():
        raise error

    api.dependency_overrides[get_current_user] = fail
    response = TestClient(api, raise_server_exceptions=False).get("/users/me")
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert "détail interne" not in response.text
