import pytest
from app import create_app

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# Tables that the route tests below insert into through the app.
_TOUCHED_TABLES = ('mentorship_goals', 'mentorship_applications', 'notifications')


@pytest.fixture
def cleanup_new_rows(client):
    """Deletes rows the test created through the app, so the shared MySQL seed stays unchanged."""
    from app.db import execute_query, fetch_one
    with client.application.app_context():
        before = {t: fetch_one(f"SELECT COALESCE(MAX(id), 0) AS m FROM {t}")['m'] for t in _TOUCHED_TABLES}
    yield
    with client.application.app_context():
        for t in ('notifications', 'mentorship_applications', 'mentorship_goals'):
            execute_query(f"DELETE FROM {t} WHERE id > %s", (before[t],))

def test_browse_mentors(client):
    response = client.get('/mentors')
    assert response.status_code == 200
    assert b"Explore Experienced Mentors" in response.data
    assert b"Demir" in response.data

def test_browse_skills(client):
    response = client.get('/skills/')
    assert response.status_code == 200
    assert b"Skills Taxonomy Catalog" in response.data
    assert b"Python Backend &amp; Flask" in response.data

def test_leaderboard(client):
    response = client.get('/leaderboard')
    assert response.status_code == 200
    assert b"Mentor Leaderboard" in response.data
    assert b"Ahmet Demir" in response.data

def test_mentor_login_and_dashboard(client):
    # Login as Mentor Ahmet Demir
    response = client.post('/auth/login', data={
        'email': 'dr.demir@techcorp.com',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Mentor Portal" in response.data
    assert b"Ahmet Demir" in response.data

def test_mentee_login_and_dashboard(client):
    # Login as Mentee Ali Yilmaz
    response = client.post('/auth/login', data={
        'email': 'ali.yilmaz@itu.edu.tr',
        'password': 'password123'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back, Ali!" in response.data
    assert b"Smart Mentor Matches" in response.data

def test_mentee_goals_cq03(client, cleanup_new_rows):
    # Login as Mentee Ali Yilmaz
    client.post('/auth/login', data={
        'email': 'ali.yilmaz@itu.edu.tr',
        'password': 'password123'
    }, follow_redirects=True)

    # View goals (executes CQ-03)
    response = client.get('/goals/manage')
    assert response.status_code == 200
    assert b"Mentorship Learning Goals" in response.data
    assert b"Master Raw SQL &amp; Relational Normalization" in response.data or b"Master Raw SQL & Relational Normalization" in response.data

    # Create new goal
    res_create = client.post('/goals/manage', data={
        'action': 'create',
        'title': 'Learn Redis Caching Layer',
        'description': 'Study Redis key-value caching in accordance with project guidelines',
        'target_date': '2026-11-20'
    }, follow_redirects=True)
    assert res_create.status_code == 200
    assert b"Goal created successfully!" in res_create.data
    assert b"Learn Redis Caching Layer" in res_create.data

def test_application_submission_and_withdrawal(client, cleanup_new_rows):
    from app.db import fetch_one

    # Login as Mentee Ali Yilmaz
    client.post('/auth/login', data={
        'email': 'ali.yilmaz@itu.edu.tr',
        'password': 'password123'
    }, follow_redirects=True)

    # Submit application to Mentor Selin Kaya (id=3)
    res_apply = client.post('/apply/3', data={
        'message': 'Hello Selin, I would appreciate your guidance on modern AI pipelines.'
    }, follow_redirects=True)
    assert res_apply.status_code == 200
    assert b"Application sent successfully!" in res_apply.data

    # Check applications list
    res_list = client.get('/applications')
    assert res_list.status_code == 200
    assert b"Selin Kaya" in res_list.data
    assert b"PENDING" in res_list.data
    assert b"Withdraw" in res_list.data

    # Duplicate open application to the same mentor must be blocked (C3)
    res_dup = client.post('/apply/3', data={
        'message': 'Second pending application should be blocked.'
    }, follow_redirects=True)
    assert res_dup.status_code == 200
    assert b"already have a PENDING application" in res_dup.data

    with client.application.app_context():
        app_row = fetch_one(
            "SELECT id, status FROM mentorship_applications "
            "WHERE mentee_id = 6 AND mentor_id = 3 AND status = 'PENDING' "
            "ORDER BY id DESC LIMIT 1"
        )
        assert app_row is not None
        app_id = app_row['id']

    # Withdraw the pending application
    res_withdraw = client.post(f'/applications/{app_id}/withdraw', follow_redirects=True)
    assert res_withdraw.status_code == 200
    assert b"Application withdrawn successfully." in res_withdraw.data

    with client.application.app_context():
        updated = fetch_one(
            "SELECT status, decided_at FROM mentorship_applications WHERE id = %s",
            (app_id,)
        )
        assert updated['status'] == 'WITHDRAWN'
        assert updated['decided_at'] is not None

    # Withdrawing a non-PENDING application must be rejected
    res_again = client.post(f'/applications/{app_id}/withdraw', follow_redirects=True)
    assert res_again.status_code == 200
    assert b"Only pending applications can be withdrawn." in res_again.data


def test_goal_ownership_rejection_status_and_delete(client, cleanup_new_rows):
    from app.db import fetch_one

    # Login as Mentee Ali Yilmaz (id=6)
    client.post('/auth/login', data={
        'email': 'ali.yilmaz@itu.edu.tr',
        'password': 'password123'
    }, follow_redirects=True)

    # C6 guard: submitting with another mentee's goal (goal id=2 belongs to Ayse Can id=7) must fail
    res_foreign_goal = client.post('/apply/3', data={
        'goal_id': '2',
        'message': 'Trying to attach another mentee goal.'
    }, follow_redirects=True)
    assert res_foreign_goal.status_code == 200
    assert b"Selected goal does not belong to your account." in res_foreign_goal.data

    # Create a goal, link it to an application, verify status updates and ON DELETE SET NULL
    client.post('/goals/manage', data={
        'action': 'create',
        'title': 'Temporary Test Goal For Delete',
        'description': 'Testing status and cascade set null',
        'target_date': '2026-12-20'
    }, follow_redirects=True)

    with client.application.app_context():
        goal = fetch_one(
            "SELECT id FROM mentorship_goals WHERE mentee_id = 6 AND title = 'Temporary Test Goal For Delete'"
        )
        assert goal is not None
        goal_id = goal['id']

    res_abandoned = client.post('/goals/manage', data={
        'action': 'update_status',
        'goal_id': goal_id,
        'status': 'ABANDONED'
    }, follow_redirects=True)
    assert res_abandoned.status_code == 200
    assert b"Goal status updated." in res_abandoned.data

    res_linked_app = client.post('/apply/3', data={
        'goal_id': str(goal_id),
        'message': 'Application linked to test goal before goal deletion.'
    }, follow_redirects=True)
    assert b"Application sent successfully!" in res_linked_app.data

    with client.application.app_context():
        linked_app = fetch_one(
            "SELECT id, goal_id FROM mentorship_applications WHERE mentee_id = 6 AND goal_id = %s",
            (goal_id,)
        )
        assert linked_app is not None
        linked_app_id = linked_app['id']

    # Deleting the goal keeps the application with goal_id = NULL (fk_apps_goal ON DELETE SET NULL)
    res_del = client.post('/goals/manage', data={
        'action': 'delete',
        'goal_id': goal_id
    }, follow_redirects=True)
    assert res_del.status_code == 200
    assert b"Goal removed." in res_del.data

    with client.application.app_context():
        after_del = fetch_one(
            "SELECT id, goal_id FROM mentorship_applications WHERE id = %s",
            (linked_app_id,)
        )
        assert after_del is not None
        assert after_del['goal_id'] is None

    # Log out Ali first because /auth/login redirects when a session is already active
    client.get('/auth/logout')

    # Login as Mentor Selin Kaya (id=3) and reject the pending application
    client.post('/auth/login', data={
        'email': 'selin.kaya@ailabs.org',
        'password': 'password123'
    }, follow_redirects=True)
    res_reject = client.post(
        f'/applications/{linked_app_id}/decide',
        data={'decision': 'REJECTED'},
        follow_redirects=True
    )
    assert res_reject.status_code == 200
    assert b"Application declined." in res_reject.data

    with client.application.app_context():
        rejected = fetch_one(
            "SELECT status, decided_at FROM mentorship_applications WHERE id = %s",
            (linked_app_id,)
        )
        assert rejected['status'] == 'REJECTED'
        assert rejected['decided_at'] is not None
        rel = fetch_one(
            "SELECT id FROM mentorship_relations WHERE application_id = %s",
            (linked_app_id,)
        )
        assert rel is None

def test_mentor_decide_application_capacity_and_atomic(client):
    from app.db import execute_query, fetch_one
    created_app_ids = []
    created_rel_ids = []

    try:
        with client.application.app_context():
            # Real mentee Burak Erdogan (id=8) applies to Mentor Selin Kaya (id=3)
            app_id, _ = execute_query(
                "INSERT INTO mentorship_applications (mentee_id, mentor_id, message, status) VALUES (8, 3, 'Capacity test application', 'PENDING')"
            )
            created_app_ids.append(app_id)

        # Login as Mentor Selin Kaya (id=3)
        client.post('/auth/login', data={
            'email': 'selin.kaya@ailabs.org',
            'password': 'password123'
        }, follow_redirects=True)

        # 1. Accept application normally
        res_accept = client.post(f'/applications/{app_id}/decide', data={'decision': 'ACCEPTED'}, follow_redirects=True)
        assert res_accept.status_code == 200
        assert b"Application accepted! An active mentorship relationship has been established." in res_accept.data

        with client.application.app_context():
            # Verify atomic update
            app_row = fetch_one("SELECT status FROM mentorship_applications WHERE id = %s", (app_id,))
            assert app_row['status'] == 'ACCEPTED'
            rel_row = fetch_one("SELECT id, status FROM mentorship_relations WHERE application_id = %s", (app_id,))
            assert rel_row is not None
            assert rel_row['status'] == 'ACTIVE'
            created_rel_ids.append(rel_row['id'])

        # 2. Test double-click / re-acceptance guard: second accept must be rejected
        res_double = client.post(f'/applications/{app_id}/decide', data={'decision': 'ACCEPTED'}, follow_redirects=True)
        assert b"already been processed" in res_double.data.lower()

        # 3. Test capacity check limit:
        # Selin had 1 seed relation (id=2) and 1 from step 1 (total 2).
        # Insert 3 more valid accepted applications + relations to reach the cap of 5.
        with client.application.app_context():
            # Mentee Damla Aksoy (id=9)
            for i in range(3):
                dummy_app_id, _ = execute_query(
                    "INSERT INTO mentorship_applications (mentee_id, mentor_id, message, status) VALUES (9, 3, %s, 'ACCEPTED')",
                    (f'Dummy app {i}',)
                )
                created_app_ids.append(dummy_app_id)
                dummy_rel_id, _ = execute_query(
                    "INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date, status) VALUES (%s, 9, 3, '2026-11-01', 'ACTIVE')",
                    (dummy_app_id,)
                )
                created_rel_ids.append(dummy_rel_id)

            # Mentee Eren Celik (id=10) submits a 6th pending application
            over_app_id, _ = execute_query(
                "INSERT INTO mentorship_applications (mentee_id, mentor_id, message, status) VALUES (10, 3, 'Over capacity test', 'PENDING')"
            )
            created_app_ids.append(over_app_id)

        res_over = client.post(f'/applications/{over_app_id}/decide', data={'decision': 'ACCEPTED'}, follow_redirects=True)
        assert b"You already have 5 active mentees" in res_over.data

    finally:
        with client.application.app_context():
            if created_rel_ids:
                execute_query(f"DELETE FROM mentorship_relations WHERE id IN ({','.join(map(str, created_rel_ids))})")
            if created_app_ids:
                execute_query(f"DELETE FROM mentorship_applications WHERE id IN ({','.join(map(str, created_app_ids))})")
            # Clean up notifications generated during test
            execute_query("DELETE FROM notifications WHERE user_id IN (8, 9, 10) AND title = 'Application Accepted!'")


def test_mentee_edit_goal_and_datediff(client):
    # Login as Mentee Ali Yilmaz (id=6)
    client.post('/auth/login', data={
        'email': 'ali.yilmaz@itu.edu.tr',
        'password': 'password123'
    }, follow_redirects=True)

    # 1. Create a goal with future target date
    res_create = client.post('/goals/manage', data={
        'action': 'create',
        'title': 'Original Goal Title',
        'description': 'Original description',
        'target_date': '2026-12-31'
    }, follow_redirects=True)
    assert res_create.status_code == 200
    assert b"Goal created successfully!" in res_create.data

    from app.db import fetch_one, execute_query
    with client.application.app_context():
        created_goal = fetch_one(
            "SELECT id, title, target_completion_date FROM mentorship_goals WHERE mentee_id = 6 AND title = 'Original Goal Title'"
        )
        assert created_goal is not None
        goal_id = created_goal['id']

    try:
        # 2. Check /goals/manage displays days remaining and edit button
        res_view = client.get('/goals/manage')
        assert res_view.status_code == 200
        assert b"days remaining" in res_view.data or b"Target Date: 2026-12-31" in res_view.data
        assert f'#editGoalModal{goal_id}'.encode() in res_view.data

        # 3. Check /analytics/goals (reviews CQ-03)
        res_analytics = client.get('/analytics/goals')
        assert res_analytics.status_code == 200
        assert b"Original Goal Title" in res_analytics.data
        assert b"d left" in res_analytics.data

        # 4. Edit the goal
        res_edit = client.post('/goals/manage', data={
            'action': 'edit',
            'goal_id': goal_id,
            'title': 'Updated Advanced Goal Title',
            'description': 'Updated detailed milestone description',
            'target_date': '2026-11-25'
        }, follow_redirects=True)
        assert res_edit.status_code == 200
        assert b"Goal updated successfully!" in res_edit.data
        assert b"Updated Advanced Goal Title" in res_edit.data

        # Verify DB updated
        with client.application.app_context():
            updated_goal = fetch_one(
                "SELECT title, description, target_completion_date FROM mentorship_goals WHERE id = %s",
                (goal_id,)
            )
            assert updated_goal['title'] == 'Updated Advanced Goal Title'
            assert updated_goal['description'] == 'Updated detailed milestone description'
            assert str(updated_goal['target_completion_date']) == '2026-11-25'

        # 5. Validation: empty title should flash danger
        res_bad_edit = client.post('/goals/manage', data={
            'action': 'edit',
            'goal_id': goal_id,
            'title': '   ',
            'description': 'Empty title test',
            'target_date': ''
        }, follow_redirects=True)
        assert res_bad_edit.status_code == 200
        assert b"Goal title is required." in res_bad_edit.data

    finally:
        with client.application.app_context():
            execute_query("DELETE FROM mentorship_goals WHERE id = %s", (goal_id,))



