import type { MemberReportModule } from "../types.ts";

/**
 * Abdullokhon Valikhonov (@Abdullahon2006) — Issue #52
 * Owned tables: mentorship_goals, mentorship_applications | FR-07, FR-08, FR-09 | CQ-03
 * Status: COMPLETE
 */
export const abdullokhon: MemberReportModule = {
  id: "abdullokhon",
  displayName: "Abdullokhon Valikhonov",
  github: "Abdullahon2006",
  issueNumber: 52,

  normalizationFds: [
    {
      relation: "mentorship_goals",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → mentee_id, title, description, target_completion_date, status, created_at\n(A mentee may create multiple goals even with similar titles over time, so id is the sole candidate key.)",
    },
    {
      relation: "mentorship_applications",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → mentee_id, mentor_id, goal_id, message, status, created_at, decided_at\n(A mentee can re-apply after WITHDRAWN/REJECTED, so (mentee_id, mentor_id) is not unique globally; id is the sole candidate key.)",
    },
  ],

  normalForms: [
    {
      relation: "mentorship_goals",
      normalForm: "BCNF",
      justification:
        "1NF: all attributes atomic. 2NF/3NF/BCNF: single-attribute candidate key {id}; no non-key attribute determines another (status, target_completion_date, title, mentee_id are independent), so every determinant is a superkey.",
    },
    {
      relation: "mentorship_applications",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values. 2NF/3NF/BCNF: single-attribute candidate key {id}; decided_at is independent of status value (same status occurs at many timestamps) and mentee_id/mentor_id/goal_id are independent foreign keys; every determinant is a superkey.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.1 Mentorship Goals CRUD (FR-07) — Abdullokhon Valikhonov",
    },
    {
      kind: "paragraph",
      text: "Source: app/blueprints/applications/routes.py (manage_goals(), lines 195–293) and app/templates/applications/goals.html. Mentees create, view, edit, transition status (ACTIVE / ACHIEVED / ABANDONED), and delete learning goals. Validation rejects blank titles, malformed ISO dates (_parse_iso_date), non-positive integer IDs (_parse_int), and invalid statuses before any SQL runs. Every UPDATE and DELETE includes AND mentee_id = %s so a mentee can never alter another user's goal. Deleting a goal linked to historical applications preserves referential integrity via fk_apps_goal ON DELETE SET NULL.",
    },
    {
      kind: "code",
      fontSize: 7.6,
      text: `-- CREATE (FR-07, POST /goals/manage action=create)
INSERT INTO mentorship_goals (mentee_id, title, description, target_completion_date, status)
VALUES (%s, %s, %s, %s, 'ACTIVE');

-- READ (FR-07, GET /goals/manage — uses CQ03_GOAL_PROGRESS_SQL to pair each goal with mentor & session count)
-- UPDATE details (action=edit) / status (action=update_status)
UPDATE mentorship_goals SET title = %s, description = %s, target_completion_date = %s
WHERE id = %s AND mentee_id = %s;
UPDATE mentorship_goals SET status = %s WHERE id = %s AND mentee_id = %s;

-- DELETE (action=delete — sets mentorship_applications.goal_id = NULL via ON DELETE SET NULL)
DELETE FROM mentorship_goals WHERE id = %s AND mentee_id = %s;`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/abdullokhon/03_goals_manage.png",
      widthInches: 6.1,
      caption:
        "Figure 4.1 (Abdullokhon): GET /goals/manage — Goal CRUD workspace showing Create form, Edit modal, Mark Achieved / Abandon status actions, Delete control, and live CQ-03 session counters.",
    },
    {
      kind: "subheading",
      text: "4.2.2 Mentorship Applications CRUD & Atomic Acceptance (FR-08, FR-09) — Abdullokhon Valikhonov",
    },
    {
      kind: "paragraph",
      text: "Source: app/blueprints/applications/routes.py (apply_to_mentor(), list_applications(), decide_application(), withdraw_application(), delete_application(), lines 295–581). CREATE enforces rule C3 (rejects duplicate PENDING/ACCEPTED applications for the same mentee–mentor pair) and rule C6 (verifies the selected goal_id belongs to the logged-in mentee). UPDATE (Mentor Accept) runs inside a single InnoDB transaction guarded by SELECT id FROM users WHERE id = %s FOR UPDATE to serialize concurrent acceptances: it checks active mentees < 5 (backed by DBMS triggers trg_relations_capacity_insert/update), atomically updates mentorship_applications WHERE id = %s AND status = 'PENDING' (double-click guard), inserts the mentorship_relations row, and creates a notification — rolling back everything on any exception. DELETE (POST /applications/<id>/delete) allows the owning mentee or an admin to permanently delete PENDING, WITHDRAWN, or REJECTED applications while refusing ACCEPTED applications (AND status <> 'ACCEPTED', plus MySQLIntegrityError catch for fk_relations_app ON DELETE RESTRICT).",
    },
    {
      kind: "code",
      fontSize: 7.5,
      text: `-- CREATE (FR-08, POST /apply/<mentor_id> after C3 duplicate check & C6 goal-ownership check)
INSERT INTO mentorship_applications (mentee_id, mentor_id, goal_id, message, status)
VALUES (%s, %s, %s, %s, 'PENDING');

-- UPDATE: Atomic Mentor Acceptance (FR-09, POST /applications/<id>/decide inside single transaction)
SELECT id FROM users WHERE id = %s FOR UPDATE;                       -- serialize concurrent mentor accepts
SELECT COUNT(*) AS cnt FROM mentorship_relations WHERE mentor_id = %s AND status = 'ACTIVE'; -- cap < 5
UPDATE mentorship_applications SET status = %s, decided_at = NOW() WHERE id = %s AND status = 'PENDING';
INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date, status)
VALUES (%s, %s, %s, %s, 'ACTIVE');
INSERT INTO notifications (user_id, title, message) VALUES (%s, %s, %s);  -- COMMIT (or ROLLBACK on error)

-- UPDATE: Mentee Withdraw (FR-08, POST /applications/<id>/withdraw)
UPDATE mentorship_applications SET status = 'WITHDRAWN', decided_at = NOW()
WHERE id = %s AND mentee_id = %s AND status = 'PENDING';

-- DELETE: Guarded Delete (FR-08, POST /applications/<id>/delete — refuses ACCEPTED / ON DELETE RESTRICT)
DELETE FROM mentorship_applications WHERE id = %s AND mentee_id = %s AND status <> 'ACCEPTED';`,
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `# Live MySQL 8.0.46 constraint & trigger verification (sql/05_constraint_tests_goals_applications.sql):
# T1 (fk_goals_mentee):    ERROR 1452 (23000): foreign key constraint fails (\`mentorship_goals\`, \`fk_goals_mentee\`)
# T2 (title NOT NULL):     ERROR 1048 (23000): Column 'title' cannot be null
# T3 (status ENUM):        ERROR 1265 (01000): Data truncated for column 'status' at row 1
# T4 (fk_apps_mentor):     ERROR 1452 (23000): foreign key constraint fails (\`mentorship_applications\`, \`fk_apps_mentor\`)
# T5 (message NOT NULL):   ERROR 1048 (23000): Column 'message' cannot be null
# T6 (ON DELETE RESTRICT): ERROR 1451 (23000): Cannot delete parent row (\`fk_relations_app\` ON DELETE RESTRICT)
# T7 (ON DELETE SET NULL): goal_id 331 -> NULL after deleting parent goal
# T8/T9 (5-mentee triggers): ERROR 1644 (45000): Mentor already has 5 active mentees  (0 leftover test rows)`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/abdullokhon/m4_mentee_applications_delete.png",
      widthInches: 6.1,
      caption:
        "Figure 4.2 (Abdullokhon): GET /applications (Mentee view, live MySQL 8.0.46) — PENDING row exposes both Withdraw (UPDATE) and Delete (DELETE) actions; ACCEPTED row is protected as 'Linked to mentorship' (ON DELETE RESTRICT).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/abdullokhon/07_mentor_applications.png",
      widthInches: 6.1,
      caption:
        "Figure 4.3 (Abdullokhon): GET /applications (Mentor view) — PENDING applications with atomic Accept / Decline controls.",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.1 CQ-03: Mentee Goal Progress & Activity Correlation — Abdullokhon Valikhonov",
    },
    {
      kind: "paragraph",
      text: "Route / Source: GET /analytics/goals (goal_analytics() in app/blueprints/reviews/routes.py) and GET /goals/manage (manage_goals() in app/blueprints/applications/routes.py), both executing the shared constant CQ03_GOAL_PROGRESS_SQL (matching sql/03_complex_queries.sql lines 170–197). Logic: Starting from mentorship_goals filtered by g.mentee_id = %s, the query traverses four LEFT JOINs (only ACCEPTED applications → mentorship_relations → mentor user → COMPLETED meetings) so goals without an assigned mentor still appear with 'No Mentor Yet' and 0 sessions. DATEDIFF(g.target_completion_date, CURRENT_DATE) computes days remaining (negative = overdue), COUNT(DISTINCT mt.id) counts completed sessions without duplication, and MAX(mt.scheduled_start) captures the latest completed session timestamp.",
    },
    {
      kind: "code",
      fontSize: 7.6,
      text: `SELECT
    g.id AS goal_id, g.title AS goal_title, g.status AS goal_status,
    g.target_completion_date,
    DATEDIFF(g.target_completion_date, CURRENT_DATE) AS days_until_target,
    COALESCE(CONCAT(mentor.first_name, ' ', mentor.last_name), 'No Mentor Yet') AS assigned_mentor,
    COUNT(DISTINCT mt.id) AS total_completed_sessions,
    MAX(mt.scheduled_start) AS latest_session_date
FROM mentorship_goals g
LEFT JOIN mentorship_applications ma ON g.id = ma.goal_id AND ma.status = 'ACCEPTED'
LEFT JOIN mentorship_relations mr    ON ma.id = mr.application_id
LEFT JOIN users mentor               ON mr.mentor_id = mentor.id
LEFT JOIN meetings mt                ON mr.id = mt.relation_id AND mt.status = 'COMPLETED'
WHERE g.mentee_id = %s
GROUP BY g.id, g.title, g.status, g.target_completion_date, mentor.first_name, mentor.last_name
ORDER BY g.target_completion_date ASC;`,
    },
    {
      kind: "code",
      fontSize: 6.8,
      text: `-- Live MySQL 8.0.46 execution (input: mentee_id = 6, Ali Yilmaz):
+---------+-------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+
| goal_id | goal_title                                | goal_status | target_completion_date | days_until_target | assigned_mentor | total_completed_sessions | latest_session_date |
+---------+-------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+
| 1       | Master Raw SQL & Relational Normalization | ACTIVE      | 2026-12-15             | -1                | Ahmet Demir     | 2                        | 2026-10-13 17:00:00 |
+---------+-------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+

-- Live MySQL 8.0.46 execution (input: mentee_id = 108, James Ergül — proves LEFT JOIN preserves unassigned goals):
+---------+---------------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+
| goal_id | goal_title                                        | goal_status | target_completion_date | days_until_target | assigned_mentor | total_completed_sessions | latest_session_date |
+---------+---------------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+
| 21      | Harden a web app against the OWASP Top 10         | ACTIVE      | 2026-08-30             | -108              | Brooke Powell   | 1                        | 2026-11-17 18:00:00 |
| 20      | Understand distributed consensus and transactions | ACTIVE      | 2026-09-10             | -97               | No Mentor Yet   | 0                        | NULL                |
+---------+---------------------------------------------------+-------------+------------------------+-------------------+-----------------+--------------------------+---------------------+`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/abdullokhon/m4_cq03_goal_analytics_multi.png",
      widthInches: 6.1,
      caption:
        "Figure 4.4 (Abdullokhon): GET /analytics/goals — Live CQ-03 output for James Ergül showing both an assigned goal with completed sessions (Brooke Powell, 1 session) and an unassigned goal preserved via LEFT JOIN ('No Mentor Yet', 0).",
    },
  ],

  challenges: [
    {
      challenge: "Strict Raw-SQL Connection & Transaction Lifecycle without an ORM",
      solution:
        "Built centralized app/db.py using MySQLConnectionPool (pool_reset_session=True), request-scoped flask.g.db teardown, explicit commit=False multi-statement transactions, and custom db_error.html fallback.",
      result:
        "Zero leaked connections, zero SQL injection vectors, and clean error reporting when MySQL is stopped.",
    },
    {
      challenge: "Race Conditions on 5-Mentee Capacity & Application Deletion",
      solution:
        "Combined pessimistic row locking (SELECT id FROM users WHERE id = %s FOR UPDATE) in decide_application() with MySQL triggers (trg_relations_capacity_*) and guarded DELETE (status <> 'ACCEPTED' + MySQLIntegrityError handler).",
      result:
        "Concurrent acceptances are serialized cleanly at app and DBMS layers; linked applications return friendly UI feedback instead of HTTP 500.",
    },
  ],

  contribution: {
    memberAndId: "Abdullokhon Valikhonov\n150240942",
    github: "Abdullahon2006",
    tablesAndFrs: "mentorship_goals, mentorship_applications\nFR-07, FR-08, FR-09, NFR-04",
    implementedWork:
      "MySQL-only raw SQL DB layer (app/db.py, PR #20), DDL/seed/Faker/C1–C13 consistency scripts, 5-mentee capacity triggers, mentorship_goals CRUD, mentorship_applications C/R/U/D (C3/C6 guards, atomic FOR UPDATE acceptance, guarded DELETE route in M4 #52), CQ-03 analytics, mandatory Chen/EER & Crow's Foot diagram generators (docs/er_diagram_chen.py, docs/er_diagram.py), modular TypeScript M4 report pipeline & slides scaffold, unit & integration tests.",
  },
};
