"""FR-06 mentor search: skill, skill-category and minimum-proficiency filters on /mentors."""
import re
from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def _mentor_ids(response):
    """Mentor ids of the cards on the /mentors page (links to /mentors/<id>)."""
    return {int(i) for i in re.findall(r'href="/mentors/(\d+)"', response.get_data(as_text=True))}


# ---------------------------------------------------------------------
# SQL construction (DB mocked)
# ---------------------------------------------------------------------

def test_category_and_min_proficiency_build_parameterized_sql(client):
    with patch('app.blueprints.applications.routes.fetch_all') as mock_fetch:
        mock_fetch.side_effect = [[], [], []]
        response = client.get('/mentors?category=Databases&min_proficiency=advanced')

        assert response.status_code == 200
        sql, params = mock_fetch.call_args_list[0].args
        assert 'JOIN user_skills us ON m.id = us.user_id JOIN skills s ON us.skill_id = s.id' in sql
        assert 's.category = %s' in sql
        assert "FIELD(us.proficiency, 'BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT') >= %s" in sql
        # 'advanced' is normalized to ADVANCED, which is level 3 of 4
        assert params == ('Databases', 3)


def test_invalid_min_proficiency_is_ignored(client):
    with patch('app.blueprints.applications.routes.fetch_all') as mock_fetch:
        mock_fetch.side_effect = [[], [], []]
        response = client.get('/mentors?min_proficiency=GURU')

        assert response.status_code == 200
        sql, params = mock_fetch.call_args_list[0].args
        assert 'JOIN user_skills' not in sql
        assert 'FIELD(' not in sql
        assert params is None


def test_no_filters_keeps_the_original_query(client):
    with patch('app.blueprints.applications.routes.fetch_all') as mock_fetch:
        mock_fetch.side_effect = [[], [], []]
        client.get('/mentors')

        sql, params = mock_fetch.call_args_list[0].args
        assert 'JOIN user_skills' not in sql
        assert params is None


# ---------------------------------------------------------------------
# Live MySQL: the page returns exactly the mentors that match
# ---------------------------------------------------------------------

def _expected_mentors(client, category=None, min_level=None, skill_id=None):
    """Independent query: mentors having ONE skill row that satisfies every filter."""
    from app.db import fetch_all
    conds, params = ["m.role = 'MENTOR'"], []
    if category:
        conds.append("s.category = %s")
        params.append(category)
    if min_level:
        conds.append("us.proficiency IN ({})".format(', '.join(['%s'] * len(min_level))))
        params.extend(min_level)
    if skill_id:
        conds.append("us.skill_id = %s")
        params.append(skill_id)
    with client.application.app_context():
        rows = fetch_all(
            "SELECT DISTINCT m.id FROM users m JOIN user_skills us ON us.user_id = m.id "
            "JOIN skills s ON s.id = us.skill_id WHERE " + " AND ".join(conds),
            tuple(params)
        )
    return {r['id'] for r in rows}


def test_live_category_filter(client):
    response = client.get('/mentors?category=Databases')
    assert response.status_code == 200
    expected = _expected_mentors(client, category='Databases')
    assert expected, "seed data should contain mentors with Databases skills"
    assert _mentor_ids(response) == expected


def test_live_min_proficiency_filter(client):
    response = client.get('/mentors?min_proficiency=EXPERT')
    assert response.status_code == 200
    assert _mentor_ids(response) == _expected_mentors(client, min_level=['EXPERT'])


def test_live_category_and_proficiency_apply_to_the_same_skill(client):
    response = client.get('/mentors?category=Databases&min_proficiency=ADVANCED')
    assert response.status_code == 200
    expected = _expected_mentors(client, category='Databases', min_level=['ADVANCED', 'EXPERT'])
    found = _mentor_ids(response)
    assert found == expected
    # Narrower than either filter alone
    assert found <= _expected_mentors(client, category='Databases')
    assert found <= _expected_mentors(client, min_level=['ADVANCED', 'EXPERT'])


def test_live_skill_plus_min_proficiency(client):
    # skill 1 = Python Backend & Flask in the baseline seed
    response = client.get('/mentors?skill_id=1&min_proficiency=EXPERT')
    assert response.status_code == 200
    assert _mentor_ids(response) == _expected_mentors(client, min_level=['EXPERT'], skill_id=1)


def test_live_filters_keep_selection_in_form(client):
    response = client.get('/mentors?category=Databases&min_proficiency=ADVANCED')
    html = response.get_data(as_text=True)
    assert re.search(r'<option value="Databases"\s+selected', html)
    assert re.search(r'<option value="ADVANCED"\s+selected', html)
    assert 'Reset</a>' in html
