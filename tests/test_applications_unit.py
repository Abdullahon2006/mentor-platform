"""Unit tests for Abdullokhon Valikhonov's module (mentorship_goals & mentorship_applications).

Uses monkeypatching on DB helpers so route validation, consistency guards (C3/C6),
role access, and CQ-03 query wiring can be verified even without a live MySQL instance.
"""

import pytest

from app import create_app
import app.auth_util as auth_util
import app.blueprints.applications.routes as app_routes
import app.blueprints.reviews.routes as rev_routes


@pytest.fixture
def client():
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-secret-key")
    with app.test_client() as c:
        yield c


def sign_in(client, user_id=6, role="MENTEE", first_name="Ali", last_name="Yilmaz"):
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
        sess["role"] = role
        sess["user_name"] = f"{first_name} {last_name}"


def _patch_current_user(monkeypatch, user_id=6, role="MENTEE", first_name="Ali", last_name="Yilmaz"):
    user = {
        "id": user_id,
        "email": "user@itu.edu.tr",
        "first_name": first_name,
        "last_name": last_name,
        "role": role,
    }
    monkeypatch.setattr(auth_util, "fetch_one", lambda sql, params=None: user)
    return user


def _flashes(client):
    with client.session_transaction() as sess:
        return sess.get("_flashes", [])


def test_manage_goals_rejects_invalid_target_date(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")

    def fail_execute(*args, **kwargs):
        pytest.fail("Invalid target_date must not execute INSERT")

    monkeypatch.setattr(app_routes, "execute_query", fail_execute)

    res = client.post(
        "/goals/manage",
        data={
            "action": "create",
            "title": "Valid Title",
            "description": "Desc",
            "target_date": "not-a-date",
        },
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert any("Invalid target completion date" in msg for _, msg in _flashes(client))


def test_manage_goals_rejects_non_integer_goal_id_on_edit_and_delete(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda *a, **kw: pytest.fail("Invalid goal_id must not execute query"),
    )

    for payload in (
        {"action": "edit", "goal_id": "abc", "title": "Updated"},
        {"action": "delete", "goal_id": "-5"},
        {"action": "update_status", "goal_id": "0", "status": "ABANDONED"},
    ):
        res = client.post("/goals/manage", data=payload, follow_redirects=False)
        assert res.status_code == 302
        assert any("Invalid goal" in msg for _, msg in _flashes(client))


def test_manage_goals_executes_scoped_queries_for_create_edit_status_delete(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    calls = []
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda sql, params=None, commit=True: calls.append((sql, params)) or (11, 1),
    )

    client.post(
        "/goals/manage",
        data={"action": "create", "title": "Learn SQL", "description": "3NF", "target_date": "2026-12-20"},
    )
    client.post(
        "/goals/manage",
        data={"action": "edit", "goal_id": "11", "title": "Learn Raw SQL", "description": "BCNF", "target_date": ""},
    )
    client.post(
        "/goals/manage",
        data={"action": "update_status", "goal_id": "11", "status": "ABANDONED"},
    )
    client.post(
        "/goals/manage",
        data={"action": "delete", "goal_id": "11"},
    )

    assert len(calls) == 4
    assert "INSERT INTO mentorship_goals" in calls[0][0]
    assert calls[0][1][0] == 6
    assert "WHERE id = %s AND mentee_id = %s" in calls[1][0]
    assert calls[1][1][-2:] == (11, 6)
    assert "SET status = %s WHERE id = %s AND mentee_id = %s" in calls[2][0]
    assert calls[2][1] == ("ABANDONED", 11, 6)
    assert "DELETE FROM mentorship_goals WHERE id = %s AND mentee_id = %s" in calls[3][0]
    assert calls[3][1] == (11, 6)


def test_apply_to_mentor_blocks_duplicate_open_application_c3(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")

    def fake_fetch_one(sql, params=None):
        if "FROM users WHERE id = %s AND role = 'MENTOR'" in sql:
            return {"id": 3, "first_name": "Selin", "last_name": "Kaya", "current_title": "AI", "organization": "Labs"}
        if "FROM mentorship_applications" in sql:
            return {"id": 99, "status": "PENDING"}
        return None

    monkeypatch.setattr(app_routes, "fetch_one", fake_fetch_one)
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda *a, **kw: pytest.fail("Duplicate open application must not insert"),
    )

    res = client.post("/apply/3", data={"message": "Duplicate request"}, follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/applications")
    assert any("already have a PENDING application" in msg for _, msg in _flashes(client))


def test_apply_to_mentor_blocks_foreign_goal_c6(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")

    def fake_fetch_one(sql, params=None):
        if "FROM users WHERE id = %s AND role = 'MENTOR'" in sql:
            return {"id": 3, "first_name": "Selin", "last_name": "Kaya", "current_title": "AI", "organization": "Labs"}
        if "FROM mentorship_applications" in sql:
            return None
        if "FROM mentorship_goals WHERE id = %s AND mentee_id = %s" in sql:
            return None
        return None

    monkeypatch.setattr(app_routes, "fetch_one", fake_fetch_one)
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda *a, **kw: pytest.fail("Foreign goal_id must not insert"),
    )

    res = client.post("/apply/3", data={"goal_id": "2", "message": "Hello"}, follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/apply/3")
    assert any("does not belong to your account" in msg for _, msg in _flashes(client))


def test_withdraw_application_checks_pending_and_notifies_mentor(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    monkeypatch.setattr(
        app_routes,
        "fetch_one",
        lambda sql, params=None: {"id": 15, "mentor_id": 3, "status": "PENDING"},
    )
    calls = []
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda sql, params=None, commit=True: calls.append((sql, params)) or (1, 1),
    )

    res = client.post("/applications/15/withdraw", follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/applications")
    assert "STATUS = 'WITHDRAWN'".lower() in calls[0][0].lower()
    assert "AND status = 'PENDING'" in calls[0][0]
    assert calls[0][1] == (15, 6)
    assert "INSERT INTO notifications" in calls[1][0]
    assert calls[1][1][0] == 3


def test_goal_analytics_uses_shared_cq03_constant(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    captured = []
    monkeypatch.setattr(
        rev_routes,
        "fetch_all",
        lambda sql, params=None: captured.append((sql, params)) or [
            {
                "goal_id": 1,
                "goal_title": "Master Raw SQL",
                "goal_status": "ACTIVE",
                "target_completion_date": "2026-12-15",
                "days_until_target": 11,
                "assigned_mentor": "Ahmet Demir",
                "total_completed_sessions": 2,
                "latest_session_date": "2026-10-13 17:00:00",
            }
        ],
    )

    res = client.get("/analytics/goals")
    assert res.status_code == 200
    assert b"Master Raw SQL" in res.data
    assert captured == [(app_routes.CQ03_GOAL_PROGRESS_SQL, (6,))]


@pytest.mark.parametrize("status", ["PENDING", "WITHDRAWN", "REJECTED"])
def test_delete_application_allows_mentee_on_non_accepted_status(client, monkeypatch, status):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    monkeypatch.setattr(
        app_routes,
        "fetch_one",
        lambda sql, params=None: {"id": 22, "mentee_id": 6, "mentor_id": 3, "status": status},
    )
    calls = []
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda sql, params=None, commit=True: calls.append((sql, params)) or (0, 1),
    )

    res = client.post("/applications/22/delete", follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["Location"].endswith("/applications")
    assert len(calls) == 1
    assert "DELETE FROM mentorship_applications" in calls[0][0]
    assert "mentee_id = %s" in calls[0][0]
    assert "status <> 'ACCEPTED'" in calls[0][0]
    assert calls[0][1] == (22, 6)
    assert any("deleted successfully" in msg for _, msg in _flashes(client))


def test_delete_application_refuses_accepted_application(client, monkeypatch):
    sign_in(client, user_id=6, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=6, role="MENTEE")
    monkeypatch.setattr(
        app_routes,
        "fetch_one",
        lambda sql, params=None: {"id": 1, "mentee_id": 6, "mentor_id": 2, "status": "ACCEPTED"},
    )
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda *a, **kw: pytest.fail("ACCEPTED application must not be deleted"),
    )

    res = client.post("/applications/1/delete", follow_redirects=False)
    assert res.status_code == 302
    assert any("Accepted applications cannot be deleted" in msg for _, msg in _flashes(client))


def test_delete_application_blocks_other_mentee_and_mentor_role(client, monkeypatch):
    sign_in(client, user_id=7, role="MENTEE")
    _patch_current_user(monkeypatch, user_id=7, role="MENTEE")
    monkeypatch.setattr(
        app_routes,
        "fetch_one",
        lambda sql, params=None: {"id": 22, "mentee_id": 6, "mentor_id": 3, "status": "PENDING"},
    )
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda *a, **kw: pytest.fail("Non-owner mentee must not delete application"),
    )

    res = client.post("/applications/22/delete", follow_redirects=False)
    assert res.status_code == 302
    assert any("unauthorized" in msg.lower() for _, msg in _flashes(client))

    # Mentor role is rejected by @role_required('MENTEE', 'ADMIN')
    sign_in(client, user_id=2, role="MENTOR", first_name="Ahmet", last_name="Demir")
    _patch_current_user(monkeypatch, user_id=2, role="MENTOR", first_name="Ahmet", last_name="Demir")
    res_mentor = client.post("/applications/22/delete", follow_redirects=False)
    assert res_mentor.status_code == 302
    assert res_mentor.headers["Location"].endswith("/dashboard")


def test_delete_application_allows_admin_and_handles_fk_restrict(client, monkeypatch):
    sign_in(client, user_id=1, role="ADMIN", first_name="System", last_name="Admin")
    _patch_current_user(monkeypatch, user_id=1, role="ADMIN", first_name="System", last_name="Admin")
    monkeypatch.setattr(
        app_routes,
        "fetch_one",
        lambda sql, params=None: {"id": 25, "mentee_id": 6, "mentor_id": 3, "status": "REJECTED"},
    )
    calls = []
    monkeypatch.setattr(
        app_routes,
        "execute_query",
        lambda sql, params=None, commit=True: calls.append((sql, params)) or (0, 1),
    )

    res = client.post("/applications/25/delete", follow_redirects=False)
    assert res.status_code == 302
    assert calls[0][1] == (25,)
    assert "DELETE FROM mentorship_applications WHERE id = %s AND status <> 'ACCEPTED'" in calls[0][0]

    # Defense-in-depth: FK ON DELETE RESTRICT IntegrityError handled gracefully
    def raise_fk(*args, **kwargs):
        raise app_routes.MySQLIntegrityError("fk_relations_app")

    monkeypatch.setattr(app_routes, "execute_query", raise_fk)
    res_fk = client.post("/applications/25/delete", follow_redirects=False)
    assert res_fk.status_code == 302
    assert any("linked to a mentorship relationship" in msg for _, msg in _flashes(client))


def test_delete_application_live_mysql_roundtrip():
    """Live MySQL 8.0 integration check: insert PENDING app, delete via route, confirm gone;
    also confirm an ACCEPTED application linked to mentorship_relations is refused."""
    from app.db import fetch_one, execute_query

    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-secret-key")
    with app.app_context():
        mentee = fetch_one("SELECT id, first_name, last_name FROM users WHERE role = 'MENTEE' ORDER BY id LIMIT 1")
        mentor = fetch_one(
            """
            SELECT u.id FROM users u
            WHERE u.role = 'MENTOR'
              AND u.id NOT IN (
                  SELECT mentor_id FROM mentorship_applications
                  WHERE mentee_id = %s AND status IN ('PENDING', 'ACCEPTED')
              )
            ORDER BY u.id LIMIT 1
            """,
            (mentee["id"],),
        )
        assert mentee and mentor
        app_id, _ = execute_query(
            """
            INSERT INTO mentorship_applications (mentee_id, mentor_id, goal_id, message, status)
            VALUES (%s, %s, NULL, %s, 'PENDING')
            """,
            (mentee["id"], mentor["id"], "Temporary pytest application for DELETE verification"),
        )
        accepted = fetch_one(
            "SELECT id, mentee_id FROM mentorship_applications WHERE status = 'ACCEPTED' ORDER BY id LIMIT 1"
        )

    try:
        with app.test_client() as c:
            sign_in(c, user_id=mentee["id"], role="MENTEE", first_name=mentee["first_name"], last_name=mentee["last_name"])
            res = c.post(f"/applications/{app_id}/delete", follow_redirects=False)
            assert res.status_code == 302

            with app.app_context():
                assert fetch_one("SELECT id FROM mentorship_applications WHERE id = %s", (app_id,)) is None

            # Also verify ACCEPTED application cannot be deleted
            if accepted:
                sign_in(c, user_id=accepted["mentee_id"], role="MENTEE")
                res_acc = c.post(f"/applications/{accepted['id']}/delete", follow_redirects=False)
                assert res_acc.status_code == 302
                with app.app_context():
                    assert fetch_one("SELECT id FROM mentorship_applications WHERE id = %s", (accepted["id"],)) is not None
    finally:
        with app.app_context():
            execute_query("DELETE FROM mentorship_applications WHERE id = %s", (app_id,))
