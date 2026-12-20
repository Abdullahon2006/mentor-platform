import pytest

from app import create_app
import app.auth_util as auth_util
import app.blueprints.admin.routes as admin_routes
import app.blueprints.profile.routes as profile_routes


@pytest.fixture
def app():
    application = create_app()
    application.config.update(TESTING=True, SECRET_KEY="test-secret-key")
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def sign_in(client, user_id=7):
    with client.session_transaction() as user_session:
        user_session["user_id"] = user_id
        user_session["role"] = "ADMIN"


@pytest.mark.parametrize(
    ("first_name", "last_name"),
    [
        ("", "Seyfullayev"),
        ("   ", "Seyfullayev"),
        ("Ravan", ""),
        ("Ravan", "   "),
    ],
)
def test_edit_profile_rejects_empty_or_whitespace_names(
    client, monkeypatch, first_name, last_name
):
    sign_in(client)
    monkeypatch.setattr(
        profile_routes,
        "get_current_user",
        lambda: {"id": 7, "role": "ADMIN"},
    )

    def fail_if_called(*args, **kwargs):
        pytest.fail("Invalid profile names must not be saved")

    monkeypatch.setattr(profile_routes, "execute_query", fail_if_called)

    response = client.post(
        "/profile/edit",
        data={"first_name": first_name, "last_name": last_name},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile/edit")
    with client.session_transaction() as user_session:
        assert ("danger", "First name and last name are required.") in user_session["_flashes"]


def test_edit_profile_updates_only_the_authenticated_user(client, monkeypatch):
    sign_in(client)
    monkeypatch.setattr(
        profile_routes,
        "get_current_user",
        lambda: {"id": 7, "role": "ADMIN"},
    )
    calls = []
    monkeypatch.setattr(
        profile_routes,
        "execute_query",
        lambda sql, params: calls.append((" ".join(sql.split()), params)) or (None, 1),
    )

    response = client.post(
        "/profile/edit",
        data={
            "first_name": " Ravan ",
            "last_name": " Seyfullayev ",
            "current_title": "Developer",
            "organization": "ITU",
            "bio": "Profile test",
        },
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    assert calls == [
        (
            "UPDATE users SET first_name = %s, last_name = %s, current_title = %s, organization = %s, bio = %s WHERE id = %s",
            ("Ravan", "Seyfullayev", "Developer", "ITU", "Profile test", 7),
        )
    ]


def test_admin_cannot_demote_own_active_account(client, monkeypatch):
    sign_in(client)
    monkeypatch.setattr(auth_util, "fetch_one", lambda sql, params: {"id": 7, "role": "ADMIN"})

    def fail_if_called(*args, **kwargs):
        pytest.fail("Self-demotion must not execute an UPDATE query")

    monkeypatch.setattr(admin_routes, "execute_query", fail_if_called)

    response = client.post(
        "/admin/users/7/role", data={"role": "MENTEE"}, follow_redirects=False
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/")
    with client.session_transaction() as user_session:
        assert ("danger", "You cannot demote your own active account.") in user_session["_flashes"]


def test_admin_can_change_another_users_role(client, monkeypatch):
    sign_in(client)
    monkeypatch.setattr(auth_util, "fetch_one", lambda sql, params: {"id": 7, "role": "ADMIN"})
    calls = []
    monkeypatch.setattr(
        admin_routes,
        "execute_query",
        lambda sql, params: calls.append((sql, params)) or (0, 1),
    )

    response = client.post(
        "/admin/users/8/role", data={"role": "MENTOR"}, follow_redirects=False
    )

    assert response.status_code == 302
    assert calls == [("UPDATE users SET role = %s WHERE id = %s", ("MENTOR", 8))]
