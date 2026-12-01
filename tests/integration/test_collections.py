"""Tests des listes globales : une route GET sans identifiant par entité."""

import pytest

PAGINATED = ["/users", "/projects", "/tasks", "/comments"]


@pytest.fixture
def two_projects(client, team, make_task):
    """Ajoute une tâche commentée au projet de l'équipe et à un projet privé d'`outsider`."""
    shared = make_task("Partagée", assignee_id=team.contributor.id)
    headers = team.outsider.headers
    project = client.post("/projects", json={"title": "Privé"}, headers=headers).json()
    private = client.post(
        f"/projects/{project['id']}/tasks", json={"title": "Privée"}, headers=headers
    ).json()
    for task, account in ((shared, team.owner), (private, team.outsider)):
        created = client.post(
            f"/tasks/{task['id']}/comments", json={"text": "Bonjour"}, headers=account.headers
        )
        assert created.status_code == 201, created.text
    return shared, private


@pytest.mark.parametrize("path", [*PAGINATED, "/roles"])
def test_collections_require_a_token(client, path):
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("path", PAGINATED)
def test_collections_are_paginated(client, team, two_projects, path):
    body = client.get(path, params={"size": 1}, headers=team.owner.headers).json()
    assert len(body["items"]) == body["size"] == 1
    assert body["pages"] == body["total"]
    response = client.get(path, params={"size": 101}, headers=team.owner.headers)
    assert response.status_code == 422


def test_users_are_listed_without_private_data(client, team):
    body = client.get("/users", headers=team.outsider.headers).json()
    accounts = (team.owner, team.contributor, team.visitor, team.outsider)
    assert [user["id"] for user in body["items"]] == [account.id for account in accounts]
    assert all(user.keys() == {"id", "full_name", "created_at"} for user in body["items"])


def test_roles_are_listed(client, team):
    response = client.get("/roles", headers=team.outsider.headers)
    assert response.status_code == 200
    assert response.json() == [
        {"code": "contributor", "label": "Contributeur"},
        {"code": "owner", "label": "Propriétaire"},
        {"code": "visitor", "label": "Visiteur"},
    ]


@pytest.mark.parametrize("role", ["owner", "contributor", "visitor", "outsider"])
def test_tasks_and_comments_are_limited_to_own_projects(client, team, two_projects, role):
    shared, private = two_projects
    expected = private if role == "outsider" else shared
    headers = getattr(team, role).headers

    tasks = client.get("/tasks", headers=headers).json()
    assert (tasks["items"], tasks["total"]) == ([expected], 1)

    comments = client.get("/comments", headers=headers).json()
    assert [comment["task_id"] for comment in comments["items"]] == [expected["id"]]
    assert comments["total"] == 1


def test_lists_combine_owned_and_joined_projects(client, team, two_projects):
    shared, private = two_projects
    added = client.post(
        f"/projects/{private['project_id']}/members",
        json={"email": team.owner.email, "role": "visitor"},
        headers=team.outsider.headers,
    )
    assert added.status_code == 201
    expected = [shared["id"], private["id"]]
    tasks = client.get("/tasks", headers=team.owner.headers).json()["items"]
    assert [task["id"] for task in tasks] == expected
    comments = client.get("/comments", headers=team.owner.headers).json()["items"]
    assert [comment["task_id"] for comment in comments] == expected


def test_removed_member_no_longer_sees_tasks_or_comments(client, team, two_projects):
    removed = client.delete(
        f"/projects/{team.project_id}/members/{team.visitor.id}", headers=team.owner.headers
    )
    assert removed.status_code == 204
    for path in ("/tasks", "/comments"):
        assert client.get(path, headers=team.visitor.headers).json()["total"] == 0


def test_task_filters_apply_without_widening_access(client, team, two_projects):
    shared, _ = two_projects

    def search(**params):
        response = client.get("/tasks", params=params, headers=team.owner.headers)
        return [task["id"] for task in response.json()["items"]]

    assert search(status="todo", assignee_id=team.contributor.id, search="partag") == [shared["id"]]
    assert search(status="done") == []
    assert search(assignee_id=team.owner.id) == []
    assert search(search="Privée") == []
