from unittest.mock import patch
from mysql.connector import IntegrityError, DataError
import pytest
from app import create_app
from flask import url_for


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True

    with app.test_client() as client:
        yield client


def test_skill_search(client):
    fake_skills = [
        {
            'id': 1,
            'name': 'Python',
            'category': 'Programming',
            'description': 'Python programming',
            'user_count': 3
        }
    ]

    with patch(
        'app.blueprints.skills.routes.fetch_all'
    ) as mock_fetch:
        mock_fetch.side_effect = [
            fake_skills,
            [{'category': 'Programming'}]
        ]

        response = client.get('/skills/?search=Python')

        assert response.status_code == 200
        assert b'Python' in response.data
        assert b'Python programming' in response.data

        sql = mock_fetch.call_args_list[0].args[0]
        params = mock_fetch.call_args_list[0].args[1]

        assert 's.name LIKE %s' in sql
        assert params == ('%Python%',)


def test_skill_category_filter(client):
    fake_skills = [
        {
            'id': 2,
            'name': 'Machine Learning',
            'category': 'Artificial Intelligence',
            'description': 'Machine learning fundamentals',
            'user_count': 5
        }
    ]

    with patch(
        'app.blueprints.skills.routes.fetch_all'
    ) as mock_fetch:
        mock_fetch.side_effect = [
            fake_skills,
            [{'category': 'Artificial Intelligence'}]
        ]

        response = client.get(
            '/skills/?category=Artificial+Intelligence'
        )

        assert response.status_code == 200
        assert b'Machine Learning' in response.data

        sql = mock_fetch.call_args_list[0].args[0]
        params = mock_fetch.call_args_list[0].args[1]

        assert 's.category = %s' in sql
        assert params == ('Artificial Intelligence',)


def test_invalid_proficiency(client):
    fake_user = {'id': 1}

    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1

        response = client.post(
            '/skills/manage',
            data={
                'skill_id': '1',
                'proficiency': 'SUPER_EXPERT',
                'years_of_experience': '3'
            },
            follow_redirects=False
        )

        assert response.status_code == 302
        assert 'skills/manage' in response.headers['Location']

        with client.session_transaction() as session:
            messages = session.get('_flashes', [])

        assert any(
            'Invalid proficiency level selected.' in message
            for category, message in messages
        )

        mock_execute.assert_not_called()


def test_negative_experience(client):
    fake_user = {'id': 1}

    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1

        response = client.post(
            '/skills/manage',
            data={
                'skill_id': '1',
                'proficiency': 'ADVANCED',
                'years_of_experience': '-3'
            },
            follow_redirects=False
        )

        assert response.status_code == 302

        with client.session_transaction() as session:
            messages = session.get('_flashes', [])

        assert any(
            'Years of experience must be a whole number between 0 and 40.' in message
            for category, message in messages
        )

        mock_execute.assert_not_called()


def test_nonnumeric_experience(client):
    fake_user = {'id': 1}

    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1

        response = client.post(
            '/skills/manage',
            data={
                'skill_id': '1',
                'proficiency': 'ADVANCED',
                'years_of_experience': 'three'
            },
            follow_redirects=False
        )

        assert response.status_code == 302

        with client.session_transaction() as session:
            messages = session.get('_flashes', [])

        assert any(
            'Years of experience must be a whole number between 0 and 40.' in message
            for category, message in messages
        )

        mock_execute.assert_not_called()


def test_nonexistent_skill(client):
    fake_user = {'id': 1}

    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.fetch_one',
        return_value=None
    ) as mock_fetch, patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1

        response = client.post(
            '/skills/manage',
            data={
                'skill_id': '99999',
                'proficiency': 'ADVANCED',
                'years_of_experience': '3'
            },
            follow_redirects=False
        )

        assert response.status_code == 302

        with client.session_transaction() as session:
            messages = session.get('_flashes', [])

        assert any(
            'The selected skill does not exist.' in message
            for category, message in messages
        )

        mock_fetch.assert_called_once_with(
            "SELECT id FROM skills WHERE id = %s",
            (99999,)
        )
        mock_execute.assert_not_called()


def test_valid_skill_tagging(client):
    fake_user = {'id': 1}

    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.fetch_one',
        return_value={'id': 2}
    ) as mock_fetch, patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1

        response = client.post(
            '/skills/manage',
            data={
                'skill_id': '2',
                'proficiency': 'ADVANCED',
                'years_of_experience': '3'
            },
            follow_redirects=False
        )

        assert response.status_code == 302

        mock_fetch.assert_called_once_with(
            "SELECT id FROM skills WHERE id = %s",
            (2,)
        )

        mock_execute.assert_called_once()

        sql, params = mock_execute.call_args.args

        assert 'INSERT INTO user_skills' in sql
        assert 'ON DUPLICATE KEY UPDATE' in sql
        assert params == (1, 2, 'ADVANCED', 3)



def test_recommendations_category_filter(client):
    fake_user = {
    'id': 1,
    'role': 'MENTEE'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.fetch_all'
    ) as mock_fetch:

        mock_fetch.side_effect = [
            [],
            [{'category': 'Programming'}]
        ]

        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'MENTEE'

        with client.application.test_request_context():
            recommendations_url = url_for(
                'skills.mentor_recommendations',
                category='Programming'
            )

        response = client.get(recommendations_url)

        assert response.status_code == 200

        sql, params = mock_fetch.call_args_list[0].args

        assert 'JOIN skills s ON us.skill_id = s.id' in sql
        assert 's.category = %s' in sql
        assert params == ('Programming', 'Programming', 1)

def test_admin_edit_rejects_empty_name(client):
    fake_admin = {
        'id': 1,
        'role': 'ADMIN'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_admin
    ):
        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'ADMIN'

        response = client.post(
            '/skills/admin/5/edit',
            data={
                'name': '',
                'category': 'Programming',
                'description': 'A programming skill'
            }
        )

        assert response.status_code == 302
        assert response.headers['Location'].endswith('/skills/')

def test_admin_edit_skill_success(client):
    fake_admin = {
        'id': 1,
        'role': 'ADMIN'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_admin
    ), patch(
        'app.blueprints.skills.routes.fetch_one',
        return_value={'id': 5}
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'ADMIN'

        response = client.post(
            '/skills/admin/5/edit',
            data={
                'name': 'Python Programming',
                'category': 'Programming',
                'description': 'Developing applications with Python'
            }
        )

        assert response.status_code == 302

        mock_execute.assert_called_once_with(
            """
        UPDATE skills
        SET name = %s, category = %s, description = %s
        WHERE id = %s
    """,
            (
                'Python Programming',
                'Programming',
                'Developing applications with Python',
                5
            )
        )

def test_admin_delete_rejects_assigned_skill(client):
    fake_admin = {
        'id': 1,
        'role': 'ADMIN'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_admin
    ), patch(
        'app.blueprints.skills.routes.fetch_one'
    ) as mock_fetch, patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute, patch(
        'app.blueprints.skills.routes.get_db'
    ) as mock_get_db:
        mock_fetch.side_effect = [
            {'id': 5, 'name': 'Python'},
            {'total': 2}
        ]

        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'ADMIN'

        response = client.post('/skills/admin/5/delete')

        assert response.status_code == 302
        mock_execute.assert_not_called()
        assert mock_get_db.return_value.rollback.call_count == 2
        mock_get_db.return_value.commit.assert_not_called()

def test_admin_delete_unassigned_skill(client):
    fake_admin = {
        'id': 1,
        'role': 'ADMIN'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_admin
    ), patch(
        'app.blueprints.skills.routes.fetch_one'
    ) as mock_fetch, patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute, patch(
        'app.blueprints.skills.routes.get_db'
    ) as mock_get_db:

        mock_fetch.side_effect = [
            {'id': 5, 'name': 'Python'},
            {'total': 0}
        ]

        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'ADMIN'

        response = client.post('/skills/admin/5/delete')

        assert response.status_code == 302

        mock_execute.assert_called_once_with(
        "DELETE FROM skills WHERE id = %s",
        (5,),
        commit=False
        )

        mock_get_db.return_value.commit.assert_called_once()

def test_non_admin_cannot_edit_or_delete_skills(client):
    fake_user = {
        'id': 1,
        'role': 'MENTEE'
    }

    with patch(
        'app.auth_util.get_current_user',
        return_value=fake_user
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:

        with client.session_transaction() as session:
            session['user_id'] = 1
            session['role'] = 'MENTEE'

        edit_response = client.post(
            '/skills/admin/5/edit',
            data={
                'name': 'Modified Python',
                'category': 'Programming',
                'description': 'Modified description'
            }
        )

        delete_response = client.post('/skills/admin/5/delete')

        assert edit_response.status_code in (302, 403)
        assert delete_response.status_code in (302, 403)

        mock_execute.assert_not_called()


# ---------------------------------------------------------------------
# Issue #31 review fixes
# ---------------------------------------------------------------------

FAKE_ADMIN = {'id': 1, 'role': 'ADMIN'}
FAKE_MENTEE = {'id': 6, 'role': 'MENTEE'}


def _login(client, user):
    with client.session_transaction() as session:
        session['user_id'] = user['id']
        session['role'] = user['role']


def _flashes(client):
    with client.session_transaction() as session:
        return [message for category, message in session.get('_flashes', [])]


def test_years_above_maximum_rejected(client):
    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=FAKE_MENTEE
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:
        _login(client, FAKE_MENTEE)
        response = client.post('/skills/manage', data={
            'skill_id': '1',
            'proficiency': 'ADVANCED',
            'years_of_experience': '99999999999'
        })

        assert response.status_code == 302
        assert any('between 0 and 40' in m for m in _flashes(client))
        mock_execute.assert_not_called()


def test_upsert_uses_row_alias_not_deprecated_values(client):
    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=FAKE_MENTEE
    ), patch(
        'app.blueprints.skills.routes.fetch_one',
        return_value={'id': 1}
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:
        _login(client, FAKE_MENTEE)
        client.post('/skills/manage', data={
            'skill_id': '1',
            'proficiency': 'EXPERT',
            'years_of_experience': '40'
        })

        sql, params = mock_execute.call_args.args
        assert 'AS incoming' in sql
        update_part = sql.split('ON DUPLICATE KEY UPDATE')[1]
        assert 'VALUES(' not in update_part.replace(' ', '')
        assert params == (6, 1, 'EXPERT', 40)


def test_admin_create_duplicate_hides_mysql_error(client):
    duplicate = IntegrityError(
        msg="Duplicate entry 'Python' for key 'skills.name'", errno=1062
    )
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_ADMIN
    ), patch(
        'app.blueprints.skills.routes.execute_query',
        side_effect=duplicate
    ):
        _login(client, FAKE_ADMIN)
        response = client.post('/skills/admin/create', data={
            'name': 'Python',
            'category': 'Programming'
        })

        assert response.status_code == 302
        messages = _flashes(client)
        assert "A skill named 'Python' already exists." in messages
        assert not any('1062' in m or 'Duplicate entry' in m for m in messages)


def test_admin_create_other_db_error_is_generic(client):
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_ADMIN
    ), patch(
        'app.blueprints.skills.routes.execute_query',
        side_effect=DataError(msg='Data too long', errno=1406)
    ):
        _login(client, FAKE_ADMIN)
        client.post('/skills/admin/create', data={
            'name': 'Caching',
            'category': 'Programming'
        })

        assert 'Could not create the skill.' in _flashes(client)


def test_admin_create_rejects_too_long_name(client):
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_ADMIN
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:
        _login(client, FAKE_ADMIN)
        client.post('/skills/admin/create', data={
            'name': 'X' * 81,
            'category': 'Programming'
        })

        assert 'Skill name must be at most 80 characters.' in _flashes(client)
        mock_execute.assert_not_called()


def test_admin_edit_rejects_too_long_category(client):
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_ADMIN
    ), patch(
        'app.blueprints.skills.routes.execute_query'
    ) as mock_execute:
        _login(client, FAKE_ADMIN)
        client.post('/skills/admin/5/edit', data={
            'name': 'Python',
            'category': 'C' * 61
        })

        assert 'Category must be at most 60 characters.' in _flashes(client)
        mock_execute.assert_not_called()


def test_admin_edit_duplicate_name_message(client):
    duplicate = IntegrityError(msg='Duplicate entry', errno=1062)
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_ADMIN
    ), patch(
        'app.blueprints.skills.routes.fetch_one',
        return_value={'id': 5}
    ), patch(
        'app.blueprints.skills.routes.execute_query',
        side_effect=duplicate
    ):
        _login(client, FAKE_ADMIN)
        client.post('/skills/admin/5/edit', data={
            'name': 'Python',
            'category': 'Programming'
        })

        assert "A skill named 'Python' already exists." in _flashes(client)


def test_remove_skill_not_owned_shows_warning(client):
    with patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=FAKE_MENTEE
    ), patch(
        'app.blueprints.skills.routes.execute_query',
        return_value=(0, 0)
    ):
        _login(client, FAKE_MENTEE)
        client.post('/skills/remove/999')

        messages = _flashes(client)
        assert 'That skill is not on your profile.' in messages
        assert 'Skill removed from your profile.' not in messages


def test_skill_search_escapes_like_wildcards(client):
    with patch('app.blueprints.skills.routes.fetch_all') as mock_fetch:
        mock_fetch.side_effect = [[], []]
        client.get('/skills/?search=50%25_off')

        sql, params = mock_fetch.call_args_list[0].args
        assert params == ('%50\\%\\_off%',)


def test_recommendations_show_no_reviews_label(client):
    unrated = {
        'mentor_id': 9, 'mentor_name': 'New Mentor', 'current_title': 'Engineer',
        'organization': 'Acme', 'matched_skills_count': 1, 'avg_skill_score': 3.0,
        'mentor_rating': 0.0, 'active_mentees_count': 0
    }
    with patch(
        'app.auth_util.get_current_user',
        return_value=FAKE_MENTEE
    ), patch(
        'app.blueprints.skills.routes.get_current_user',
        return_value=FAKE_MENTEE
    ), patch(
        'app.blueprints.skills.routes.fetch_all',
        side_effect=[[unrated], []]
    ):
        _login(client, FAKE_MENTEE)
        response = client.get('/skills/recommendations')

        html = response.get_data(as_text=True)
        assert 'No reviews yet' in html
        assert '★ 0.0' not in html
