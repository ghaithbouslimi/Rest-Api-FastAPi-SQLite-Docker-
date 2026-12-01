import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Comment, Project, ProjectMember, Task


def test_create_then_update_project(client, make_account):
    alice = make_account("alice")
    created = client.post(
        "/projects",
        json={"title": "  Refonte  ", "description": "Site web"},
        headers=alice.headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["title"] == "Refonte"
    assert body["owner"]["id"] == alice.id
    assert body["my_role"] == "owner"
    assert body["created_at"].endswith("Z")
    assert created.headers["Location"] == f"/projects/{body['id']}"

    url = created.headers["Location"]
    updated = client.put(
        url, json={"title": "Refonte v2", "description": None}, headers=alice.headers
    )
    assert updated.status_code == 200
    assert client.get(url, headers=alice.headers).json() == {
        **body,
        "title": "Refonte v2",
        "description": None,
    }


@pytest.mark.parametrize("body", [{}, {"title": "  "}, {"title": "x" * 151}, {"title": 12}])
def test_invalid_project_is_refused(client, make_account, body):
    response = client.post("/projects", json=body, headers=make_account("alice").headers)
    assert response.status_code == 422


def test_owner_cannot_be_set_by_client(client, make_account):
    alice, bob = make_account("alice"), make_account("bob")
    response = client.post(
        "/projects", json={"title": "Projet", "owner_id": bob.id}, headers=alice.headers
    )
    assert response.status_code == 422


def test_delete_project_cascades(client, team, make_task, db_engine):
    task = make_task()
    client.post(f"/tasks/{task['id']}/comments", json={"text": "Note"}, headers=team.owner.headers)
    response = client.delete(f"/projects/{team.project_id}", headers=team.owner.headers)
    assert response.status_code == 204
    assert response.content == b""
    with Session(db_engine) as session:
        for model in (Project, ProjectMember, Task, Comment):
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_list_only_contains_accessible_projects(client, team):
    expected_roles = {"owner": "owner", "contributor": "contributor", "visitor": "visitor"}
    for name, role in expected_roles.items():
        page = client.get("/projects", headers=getattr(team, name).headers).json()
        assert page["total"] == 1
        assert page["items"][0]["my_role"] == role
    assert client.get("/projects", headers=team.outsider.headers).json()["total"] == 0


def test_project_filters(client, team):
    own = client.post(
        "/projects", json={"title": "Budget 100%"}, headers=team.contributor.headers
    ).json()["id"]
    shared = team.project_id

    def ids(**params):
        response = client.get("/projects", params=params, headers=team.contributor.headers)
        assert response.status_code == 200
        return [project["id"] for project in response.json()["items"]]

    assert ids() == [own, shared]
    assert ids(owner_id=team.contributor.id) == [own]
    assert ids(owner_id=team.owner.id) == [shared]
    assert ids(user_id=team.visitor.id) == [shared]
    assert ids(user_id=team.contributor.id) == [own, shared]
    assert ids(user_id=team.outsider.id) == []
    assert ids(search="BUDGET") == [own]
    # « % » est recherché littéralement, et non comme un joker SQL.
    assert ids(search="%") == [own]


def test_user_filter_never_reveals_private_projects(client, team):
    response = client.get(
        "/projects", params={"user_id": team.owner.id}, headers=team.outsider.headers
    )
    assert response.json()["total"] == 0


def test_project_pagination(client, make_account):
    alice = make_account("alice")
    created = [
        client.post("/projects", json={"title": f"P{i}"}, headers=alice.headers).json()["id"]
        for i in range(5)
    ]

    seen = []
    for page_number, expected_count in ((1, 2), (2, 2), (3, 1), (4, 0)):
        page = client.get(
            "/projects", params={"page": page_number, "size": 2}, headers=alice.headers
        ).json()
        assert (page["total"], page["pages"], page["page"], page["size"]) == (
            5,
            3,
            page_number,
            2,
        )
        assert len(page["items"]) == expected_count
        seen += [project["id"] for project in page["items"]]
    assert seen == created[::-1]


@pytest.mark.parametrize("params", [{"page": 0}, {"size": 0}, {"size": 101}, {"page": "abc"}])
def test_invalid_pagination_is_refused(client, make_account, params):
    response = client.get("/projects", params=params, headers=make_account("alice").headers)
    assert response.status_code == 422


# --- Membres ---


def test_members_are_listed_with_owner_first(client, team):
    members = client.get(
        f"/projects/{team.project_id}/members", headers=team.visitor.headers
    ).json()
    assert [(member["user"]["id"], member["role"]) for member in members] == [
        (team.owner.id, "owner"),
        (team.contributor.id, "contributor"),
        (team.visitor.id, "visitor"),
    ]
    assert all("email" not in member["user"] for member in members)


@pytest.mark.parametrize(
    ("email", "role", "status", "code"),
    [
        ("contributor@example.com", "visitor", 409, "already_member"),
        ("owner@example.com", "contributor", 409, "already_owner"),
        ("inconnu@example.com", "visitor", 404, "user_not_found"),
        ("outsider@example.com", "owner", 422, "validation_error"),
        ("outsider@example.com", "admin", 422, "validation_error"),
    ],
)
def test_invalid_member_is_refused(client, team, email, role, status, code):
    response = client.post(
        f"/projects/{team.project_id}/members",
        json={"email": email, "role": role},
        headers=team.owner.headers,
    )
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_role_change_applies_immediately(client, team):
    response = client.put(
        f"/projects/{team.project_id}/members/{team.visitor.id}",
        json={"role": "contributor"},
        headers=team.owner.headers,
    )
    assert response.json()["role"] == "contributor"
    created = client.post(
        f"/projects/{team.project_id}/tasks", json={"title": "T"}, headers=team.visitor.headers
    )
    assert created.status_code == 201


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_owner_cannot_be_changed_through_members(client, team, method):
    response = client.request(
        method,
        f"/projects/{team.project_id}/members/{team.owner.id}",
        json={"role": "visitor"},
        headers=team.owner.headers,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "member_not_found"


@pytest.mark.parametrize(("method", "body"), [("PUT", {"role": "visitor"}), ("DELETE", None)])
def test_losing_edit_rights_unassigns_tasks_in_this_project_only(
    client, team, make_task, method, body
):
    task = make_task(assignee_id=team.contributor.id)
    owners_task = make_task(assignee_id=team.owner.id)
    other_project = client.post(
        "/projects", json={"title": "Autre"}, headers=team.contributor.headers
    ).json()["id"]
    other_task = client.post(
        f"/projects/{other_project}/tasks",
        json={"title": "T", "assignee_id": team.contributor.id},
        headers=team.contributor.headers,
    ).json()

    response = client.request(
        method,
        f"/projects/{team.project_id}/members/{team.contributor.id}",
        json=body,
        headers=team.owner.headers,
    )
    assert response.is_success

    def assignee(task_id, account):
        return client.get(f"/tasks/{task_id}", headers=account.headers).json()["assignee"]

    assert assignee(task["id"], team.owner) is None
    assert assignee(owners_task["id"], team.owner)["id"] == team.owner.id
    assert assignee(other_task["id"], team.contributor)["id"] == team.contributor.id
