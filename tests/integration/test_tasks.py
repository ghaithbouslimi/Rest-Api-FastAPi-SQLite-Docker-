"""Tests des tâches, des commentaires et des notifications associées."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Comment


def test_task_defaults(client, team, make_task):
    task = make_task("Maquette")
    assert task["status"] == "todo"
    assert task["assignee"] is None
    assert task["project_id"] == team.project_id


def test_update_replaces_task_and_returns_new_assignee(client, team, make_task):
    task = make_task(description="Avant", assignee_id=team.owner.id)
    response = client.put(
        f"/tasks/{task['id']}",
        json={
            "title": "Après",
            "description": None,
            "status": "in_progress",
            "assignee_id": team.contributor.id,
        },
        headers=team.contributor.headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["title"], body["description"], body["status"]) == ("Après", None, "in_progress")
    assert body["assignee"]["id"] == team.contributor.id
    read = client.get(f"/tasks/{task['id']}", headers=team.owner.headers)
    assert read.json() == body


def test_partial_put_is_refused_and_changes_nothing(client, team, make_task):
    task = make_task(assignee_id=team.contributor.id)
    url = f"/tasks/{task['id']}"
    response = client.put(
        url, json={"title": "Nouveau", "status": "done"}, headers=team.owner.headers
    )
    assert response.status_code == 422
    assert client.get(url, headers=team.owner.headers).json() == task


@pytest.mark.parametrize(
    "fields", [{"status": "archived"}, {"title": ""}, {"assignee_id": 0}, {"project_id": 2}]
)
def test_invalid_task_is_refused(client, team, fields):
    response = client.post(
        f"/projects/{team.project_id}/tasks",
        json={"title": "Tâche", **fields},
        headers=team.owner.headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("assignee", ["visitor", "outsider", None])
def test_task_cannot_be_assigned_to_ineligible_user(client, team, make_task, assignee):
    assignee_id = getattr(team, assignee).id if assignee else 9999
    body = {
        "title": "T",
        "description": None,
        "status": "todo",
        "assignee_id": assignee_id,
    }
    created = client.post(
        f"/projects/{team.project_id}/tasks", json=body, headers=team.owner.headers
    )
    updated = client.put(f"/tasks/{make_task()['id']}", json=body, headers=team.owner.headers)
    for response in (created, updated):
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_assignee"


def test_task_filters_and_pagination(client, team, make_task):
    first = make_task("Écrire la doc", status="done", assignee_id=team.contributor.id)["id"]
    second = make_task("Corriger la doc", status="done")["id"]
    third = make_task("Déployer", assignee_id=team.contributor.id)["id"]

    def fetch(**params):
        response = client.get(
            f"/projects/{team.project_id}/tasks", params=params, headers=team.visitor.headers
        )
        assert response.status_code == 200
        page = response.json()
        return [task["id"] for task in page["items"]], page["total"]

    assert fetch() == ([first, second, third], 3)
    assert fetch(status="done") == ([first, second], 2)
    assert fetch(assignee_id=team.contributor.id) == ([first, third], 2)
    assert fetch(status="done", assignee_id=team.contributor.id) == ([first], 1)
    assert fetch(search="DOC") == ([first, second], 2)
    assert fetch(status="done", page=2, size=1) == ([second], 2)


def test_unknown_status_filter_is_refused(client, team):
    response = client.get(
        f"/projects/{team.project_id}/tasks?status=inconnu", headers=team.owner.headers
    )
    assert response.status_code == 422


def test_tasks_from_other_projects_are_not_listed(client, team, make_task):
    make_task()
    other = client.post("/projects", json={"title": "Autre"}, headers=team.owner.headers).json()[
        "id"
    ]
    page = client.get(f"/projects/{other}/tasks", headers=team.owner.headers).json()
    assert page["items"] == []


# --- Commentaires ---


def test_comments_record_author_and_are_chronological(client, team, make_task):
    url = f"/tasks/{make_task()['id']}/comments"
    for account, text in ((team.owner, "Un"), (team.contributor, "Deux"), (team.owner, "Trois")):
        response = client.post(url, json={"text": text}, headers=account.headers)
        assert response.status_code == 201

    first = client.get(url, params={"size": 2}, headers=team.visitor.headers).json()
    assert [(c["text"], c["author"]["id"]) for c in first["items"]] == [
        ("Un", team.owner.id),
        ("Deux", team.contributor.id),
    ]
    assert (first["total"], first["pages"]) == (3, 2)
    second = client.get(url, params={"size": 2, "page": 2}, headers=team.visitor.headers).json()
    assert [c["text"] for c in second["items"]] == ["Trois"]


@pytest.mark.parametrize("body", [{}, {"text": "   "}, {"text": "x", "author_id": 1}])
def test_invalid_comment_is_refused(client, team, make_task, body):
    response = client.post(
        f"/tasks/{make_task()['id']}/comments", json=body, headers=team.owner.headers
    )
    assert response.status_code == 422


def test_delete_task_deletes_its_comments(client, team, make_task, db_engine):
    url = f"/tasks/{make_task()['id']}"
    client.post(f"{url}/comments", json={"text": "Note"}, headers=team.owner.headers)
    assert client.delete(url, headers=team.contributor.headers).status_code == 204
    assert client.get(url, headers=team.owner.headers).status_code == 404
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(Comment)) == 0


# --- Notifications ---


def test_new_member_is_notified(client, team, outbox):
    client.post(
        f"/projects/{team.project_id}/members",
        json={"email": team.outsider.email, "role": "visitor"},
        headers=team.owner.headers,
    )
    assert outbox.recipients() == [team.outsider.email]


def test_assignee_is_notified_only_when_assignment_changes(client, team, make_task, outbox):
    task = make_task(assignee_id=team.contributor.id)
    assert outbox.recipients() == [team.contributor.email]

    outbox.sent.clear()
    body = {
        "title": "T",
        "description": None,
        "status": "done",
        "assignee_id": team.contributor.id,
    }
    client.put(f"/tasks/{task['id']}", json=body, headers=team.owner.headers)
    assert outbox.sent == []


def test_no_notification_for_self_assignment(team, make_task, outbox):
    make_task(assignee_id=team.owner.id)
    assert outbox.sent == []


def test_comment_notifies_owner_and_assignee_except_author(client, team, make_task, outbox):
    url = f"/tasks/{make_task(assignee_id=team.contributor.id)['id']}/comments"

    outbox.sent.clear()
    client.post(url, json={"text": "Question"}, headers=team.owner.headers)
    assert outbox.recipients() == [team.contributor.email]

    outbox.sent.clear()
    client.post(url, json={"text": "Réponse"}, headers=team.contributor.headers)
    assert outbox.recipients() == [team.owner.email]


def test_refused_action_sends_no_notification(client, team, make_task, outbox):
    task = make_task()
    client.post(f"/tasks/{task['id']}/comments", json={"text": "Non"}, headers=team.visitor.headers)
    assert outbox.sent == []
