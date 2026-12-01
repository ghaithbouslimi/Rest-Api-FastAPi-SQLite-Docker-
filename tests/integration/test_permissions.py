"""Vérifie chaque route protégée avec chaque niveau d'accès."""

import pytest

PROJECT_BODY = {"title": "Nouveau titre", "description": None}
TASK_BODY = {"title": "T", "description": None, "status": "done", "assignee_id": None}

# (méthode, chemin, corps, propriétaire, contributeur, visiteur, non-membre)
MATRIX = [
    ("GET", "/projects/{project}", None, 200, 200, 200, 404),
    ("PUT", "/projects/{project}", PROJECT_BODY, 200, 200, 403, 404),
    ("DELETE", "/projects/{project}", None, 204, 403, 403, 404),
    ("GET", "/projects/{project}/members", None, 200, 200, 200, 404),
    (
        "POST",
        "/projects/{project}/members",
        {"email": "outsider@example.com", "role": "visitor"},
        201,
        403,
        403,
        404,
    ),
    ("PUT", "/projects/{project}/members/{visitor}", {"role": "contributor"}, 200, 403, 403, 404),
    ("DELETE", "/projects/{project}/members/{visitor}", None, 204, 403, 403, 404),
    ("GET", "/projects/{project}/tasks", None, 200, 200, 200, 404),
    ("POST", "/projects/{project}/tasks", {"title": "T"}, 201, 201, 403, 404),
    ("GET", "/tasks/{task}", None, 200, 200, 200, 404),
    ("PUT", "/tasks/{task}", TASK_BODY, 200, 200, 403, 404),
    ("DELETE", "/tasks/{task}", None, 204, 204, 403, 404),
    ("GET", "/tasks/{task}/comments", None, 200, 200, 200, 404),
    ("POST", "/tasks/{task}/comments", {"text": "Bonjour"}, 201, 201, 403, 404),
]

CASES = [
    pytest.param(method, path, body, role, status, id=f"{role}-{method}-{path}")
    for method, path, body, *statuses in MATRIX
    for role, status in zip(("owner", "contributor", "visitor", "outsider"), statuses, strict=True)
]


@pytest.mark.parametrize(("method", "path", "body", "role", "expected"), CASES)
def test_access_matrix(client, team, make_task, method, path, body, role, expected):
    url = path.format(project=team.project_id, task=make_task()["id"], visitor=team.visitor.id)
    response = client.request(method, url, json=body, headers=getattr(team, role).headers)
    assert response.status_code == expected, response.text


def test_outsider_cannot_tell_private_from_missing(client, team, make_task):
    headers = team.outsider.headers
    private_project = client.get(f"/projects/{team.project_id}", headers=headers)
    assert private_project.json() == client.get("/projects/9999", headers=headers).json()

    private_task = client.get(f"/tasks/{make_task()['id']}", headers=headers)
    assert private_task.json() == client.get("/tasks/9999", headers=headers).json()


def test_removed_member_loses_access_immediately(client, team):
    url = f"/projects/{team.project_id}"
    assert client.get(url, headers=team.contributor.headers).status_code == 200
    client.delete(f"{url}/members/{team.contributor.id}", headers=team.owner.headers)
    assert client.get(url, headers=team.contributor.headers).status_code == 404
