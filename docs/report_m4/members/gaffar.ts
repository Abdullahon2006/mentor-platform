import type { MemberReportModule } from "../types.ts";

/**
 * Gaffar Dulkadir (@gaffar-dulkadir, Team Leader) — Issue #49
 * Owned tables: mentorship_relations, mentor_availability | FR-10, FR-11, NFR-05 | CQ-04
 *
 * HOW TO COMPLETE YOUR PART:
 * 1. Drop your screenshots in `docs/report_m4/assets/gaffar/`
 * 2. Replace the `{ kind: "todo", ... }` entries below with `{ kind: "paragraph" | "code" | "image", ... }`
 * 3. Verify Section 2.1, Section 6.2 row counts, and set `checklistTicked: true` in `sections/shared.ts` before final export
 * 4. Run `node docs/report_m4/build.ts --pdf --final`
 */
export const gaffar: MemberReportModule = {
  id: "gaffar",
  displayName: "Gaffar Dulkadir",
  github: "gaffar-dulkadir",
  issueNumber: 49,

  projectOverview: [
    {
      kind: "paragraph",
      text: "The Mentor–Mentee Matching Platform (MentorMatch) is a relational database-driven web application built with Python, Flask, Jinja2 templates, Bootstrap 5, and MySQL 8.0+ using 100% raw parameterized SQL (strictly no ORM and no SQLite). Informal mentorship matching often fails because mentees cannot systematically discover mentors aligned with their target skills, proficiency needs, learning goals, and weekly schedules. Our platform structures the entire mentorship lifecycle inside an 11-table InnoDB schema normalized to BCNF and guarded by 17 foreign keys, 6 CHECK constraints, and 11 MySQL triggers.",
    },
    {
      kind: "paragraph",
      text: "Target Users and Roles: The system supports four distinct roles: (1) Guest — browses the public mentor catalog, skills taxonomy, and mentor leaderboard, and registers or signs in; (2) Mentee — manages profile and skills, defines learning goals, searches and receives ranked mentor recommendations, submits/withdraws/deletes applications, books and cancels sessions inside mentor availability windows, records meeting notes, and reviews mentors; (3) Mentor — reviews incoming applications with atomic capacity enforcement (at most 5 ACTIVE mentees), publishes recurring weekly availability blocks, manages mentorship statuses, conducts sessions, records notes, and reviews mentees; (4) Admin — manages the standardized skill taxonomy, user roles/accounts (with self-demotion/self-delete protection), system-wide applications, mentorship relations, and weekly utilization analytics.",
    },
    {
      kind: "paragraph",
      text: "Requirements Fulfillment Summary: All 15 Functional Requirements (FR-01 through FR-15), all 6 Non-Functional Requirements (NFR-01 through NFR-06), and all 5 Complex Analytical Queries (CQ-01 through CQ-05) are implemented and verified against live MySQL 8.0.46 (fresh rebuild on Dec 22, 2026): 133 automated pytest tests pass and all 13 data-consistency checks (C1–C13) report 0 violations. Honest scope notes: (a) Werkzeug scrypt password hashing is used instead of bcrypt to avoid an extra native C-extension dependency while keeping salted cryptographic hashes (VARCHAR(255)); (b) under FR-13 a participant can delete only CANCELLED or NO_SHOW meetings, while SCHEDULED and COMPLETED meetings are kept as the mentorship's history (an admin can delete any meeting); (c) the mentorship lifecycle has no undo: COMPLETED and TERMINATED are final states, and an admin delete removes the relation together with its meetings, notes and reviews; (d) mentors publish weekly recurring windows only, with no one-off exceptions such as holidays.",
    },
  ],

  normalizationFds: [
    {
      relation: "mentorship_relations",
      candidateKeys: "{id}, {application_id}\n(Prime: id, application_id)",
      functionalDependencies:
        "id → application_id, mentee_id, mentor_id, start_date, end_date, status, notes;\napplication_id → id, mentee_id, mentor_id, start_date, end_date, status, notes",
    },
    {
      relation: "mentor_availability",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → mentor_id, day_of_week, start_time, end_time, is_active\n(A mentor may publish multiple non-overlapping windows on the same day_of_week.)",
    },
  ],

  normalForms: [
    {
      relation: "mentorship_relations",
      normalForm: "BCNF (local) + trigger-enforced inter-table sync",
      justification:
        "1NF: atomic values. 2NF/3NF/BCNF: both candidate keys {id} and {application_id} are single-attribute superkeys, so every intra-table FD (including application_id → mentee_id, mentor_id) has a superkey LHS. Cross-table redundancy with mentorship_applications is explicitly controlled via 3 MySQL triggers (Section 3.3).",
    },
    {
      relation: "mentor_availability",
      normalForm: "BCNF",
      justification:
        "1NF: atomic time/day values. 2NF/3NF/BCNF: single-attribute candidate key {id}; no partial or transitive dependencies exist across (mentor_id, day_of_week, start_time, end_time, is_active).",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.5 Mentorship Relations & Weekly Availability CRUD (FR-10, FR-11) — Gaffar Dulkadir",
    },
    {
      kind: "paragraph",
      text: "mentorship_relations (FR-10) is never inserted by hand: a relation is created only when a mentor accepts an application (Section 4.2.2), inside the same transaction that locks the mentor row and checks the 5-mentee cap. Read, update and delete live in app/blueprints/relations/routes.py: list_relations() (GET /relations/), relation_detail() (GET /relations/<id>, participants and admins only), update_relation_status() (POST /relations/<id>/status) and delete_relation() (POST /relations/<id>/delete, admin only). mentor_availability (FR-11) is full CRUD for the mentor in app/blueprints/schedule/routes.py: manage_availability() (GET/POST /availability), edit_availability() (POST /availability/<id>/edit), toggle_availability() (POST /availability/<id>/toggle) and delete_availability() (POST /availability/delete/<id>). Every statement is parameterized raw SQL run through app/db.py.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- mentorship_relations: READ (list for a mentor; the mentee variant joins on mentor_id instead)
SELECT mr.id, mr.start_date, mr.end_date, mr.status, mr.notes,
       m.id AS partner_id, m.first_name, m.last_name, m.current_title, m.organization,
       COUNT(DISTINCT mt.id) AS meeting_count
FROM mentorship_relations mr
JOIN users m ON mr.mentee_id = m.id
LEFT JOIN meetings mt ON mr.id = mt.relation_id
WHERE mr.mentor_id = %s
GROUP BY mr.id, mr.start_date, mr.end_date, mr.status, mr.notes, m.id, m.first_name,
         m.last_name, m.current_title, m.organization
ORDER BY (mr.status = 'ACTIVE') DESC, mr.start_date DESC;

-- mentorship_relations: UPDATE (FR-10 state machine), one transaction (commit=False)
UPDATE mentorship_relations
SET status = %s, end_date = COALESCE(%s, end_date), notes = COALESCE(NULLIF(%s, ''), notes)
WHERE id = %s AND status = %s;      -- 0 rows changed -> ROLLBACK, "changed by someone else"
UPDATE meetings SET status = 'CANCELLED', cancellation_reason = %s  -- not when resuming
WHERE relation_id = %s AND status = 'SCHEDULED' AND scheduled_start > %s;
INSERT INTO notifications (user_id, title, message) VALUES (%s, %s, %s);  -- other party
COMMIT;

-- mentorship_relations: DELETE (admin); meetings, notes, reviews go by ON DELETE CASCADE
DELETE FROM mentorship_relations WHERE id = %s;
UPDATE mentorship_applications SET status = 'WITHDRAWN' WHERE id = %s AND status = 'ACCEPTED';
INSERT INTO notifications (user_id, title, message)                   -- both parties
VALUES (%s, 'Mentorship Removed', %s);
COMMIT;

-- mentor_availability: CREATE / UPDATE / TOGGLE / DELETE (scoped to the signed-in mentor)
SELECT id FROM mentor_availability          -- overlap guard before insert / edit / turn on
WHERE mentor_id = %s AND day_of_week = %s AND id <> %s AND is_active = TRUE
  AND start_time < %s AND end_time > %s;
INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time, is_active)
VALUES (%s, %s, %s, %s, TRUE);
UPDATE mentor_availability SET day_of_week = %s, start_time = %s, end_time = %s
WHERE id = %s AND mentor_id = %s;
UPDATE mentor_availability SET is_active = NOT is_active WHERE id = %s AND mentor_id = %s;
DELETE FROM mentor_availability WHERE id = %s AND mentor_id = %s;`,
    },
    {
      kind: "paragraph",
      text: "Validation and consistency. (1) The lifecycle is a fixed state machine (ALLOWED_TRANSITIONS): ACTIVE ↔ PAUSED, and either one → COMPLETED or TERMINATED, which are final; any other move is refused with a message. Resuming a PAUSED mentorship first checks the mentor's 5-mentee cap, and the triggers trg_relations_capacity_insert/update enforce the same cap in MySQL. (2) The status UPDATE repeats the old status in its WHERE clause, so if two people change the same mentorship at once the second UPDATE matches 0 rows, the transaction is rolled back and the user is asked to retry. (3) Only the two participants and admins can open or change a relation (Figure 4.23). (4) Since PR #46, the triggers trg_relations_parties_insert/update and trg_applications_parties_update keep the stored (mentee_id, mentor_id) equal to the application's pair (Section 3). (5) For availability, the form must have a valid day (0–6) and an end time after the start time, and an active window may not overlap another active window of the same mentor on the same day; the CHECK constraints chk_day_of_week and chk_time_window enforce the first two rules in MySQL as well. Every UPDATE/DELETE on mentor_availability also filters by mentor_id = signed-in mentor, so one mentor cannot change another mentor's windows by editing the URL.",
    },
    {
      kind: "paragraph",
      text: "FR-10 walkthrough (mentor John Herrera, relation 23 with mentee Sunay Nolan, on the Faker data). The UI steps below were done in the browser; the tables after them are the MySQL state read right after each step.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g01_relations_list_mentor.png",
      widthInches: 6.1,
      caption:
        "Figure 4.21 (Gaffar): GET /relations/ — list_relations() for mentor John Herrera: each mentorship with its status and session count, ACTIVE ones first.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g04_relation_paused.png",
      widthInches: 6.1,
      caption:
        "Figure 4.22 (Gaffar): POST /relations/23/status with status PAUSED and a note — update_relation_status() pauses the mentorship, cancels its 2 upcoming meetings with the reason \"Mentorship was paused\" and now offers only Resume / Complete / Terminate.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- before the pause
+----+--------+------------+------------------------------------------+
| id | status | end_date   | notes                                    |
+----+--------+------------+------------------------------------------+
| 23 | ACTIVE | 2027-03-13 | Focus: Ship a production-ready REST API. |
+----+--------+------------+------------------------------------------+
| 83 | SCHEDULED | 2026-12-26 11:00:00 | NULL |     (upcoming meetings of relation 23)
| 84 | SCHEDULED | 2027-01-25 19:00:00 | NULL |

-- after the pause (same transaction: relation + meetings + notification)
+----+--------+------------+-------------------------------------+
| id | status | end_date   | notes                               |
+----+--------+------------+-------------------------------------+
| 23 | PAUSED | 2027-03-13 | Mentee is travelling for two weeks. |
+----+--------+------------+-------------------------------------+
+----+-----------+---------------------+-----------------------+
| id | status    | scheduled_start     | cancellation_reason   |
+----+-----------+---------------------+-----------------------+
| 83 | CANCELLED | 2026-12-26 11:00:00 | Mentorship was paused |
| 84 | CANCELLED | 2027-01-25 19:00:00 | Mentorship was paused |
+----+-----------+---------------------+-----------------------+
notification to user 260 (Sunay Nolan): "John Herrera paused the mentorship between Sunay Nolan
and John Herrera. 2 upcoming meeting(s) were cancelled."`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g05_relation_access_denied.png",
      widthInches: 6.1,
      caption:
        "Figure 4.23 (Gaffar): Authorization — mentee Ali Yilmaz is not a participant of relation 23, so GET /relations/23 redirects him to his own list with \"Access unauthorized.\"",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g07_relation_deleted.png",
      widthInches: 6.1,
      caption:
        "Figure 4.24 (Gaffar): POST /relations/23/delete as admin — delete_relation() removes the mentorship after a confirmation dialog; the admin list no longer shows Sunay Nolan → John Herrera.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- before / after the admin delete of relation 23
+----------+----------+-------+---------+          +----------+----------+-------+---------+
| relation | meetings | notes | reviews |          | relation | meetings | notes | reviews |
+----------+----------+-------+---------+   --->   +----------+----------+-------+---------+
|        1 |        3 |     1 |       2 |          |        0 |        0 |     0 |       0 |
+----------+----------+-------+---------+          +----------+----------+-------+---------+
application 25: ACCEPTED  --->  WITHDRAWN   (the mentee may apply to this mentor again)`,
    },
    {
      kind: "paragraph",
      text: "FR-11 walkthrough (same mentor, /availability). John starts with three active windows (Monday 18:00–20:00, Tuesday 10:00–13:00, Saturday 10:00–12:00).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g09_availability_created.png",
      widthInches: 6.1,
      caption:
        "Figure 4.25 (Gaffar): POST /availability — manage_availability() adds a Wednesday 18:00–20:00 window (row 198); the weekly total in the CQ-04 summary goes from 7.00 h to 9.00 h.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g10_availability_overlap_rejected.png",
      widthInches: 6.1,
      caption:
        "Figure 4.26 (Gaffar): Validation — a Wednesday 19:00–21:00 window overlaps row 198 and is refused; an end time before the start time is refused the same way (\"End time must be after start time.\"). No row is inserted in either case.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g13_availability_toggled_off.png",
      widthInches: 6.1,
      caption:
        "Figure 4.27 (Gaffar): POST /availability/198/edit moved the window to 18:30–20:30, then POST /availability/198/toggle turned it off: the row is kept but marked Inactive, so it is no longer bookable and no longer counted by CQ-04 (weekly total back to 7.00 h).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g14_availability_deleted.png",
      widthInches: 6.1,
      caption:
        "Figure 4.28 (Gaffar): POST /availability/delete/198 — delete_availability() removes the window after a confirmation dialog.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- SELECT id, day_of_week, start_time, end_time, is_active
--   FROM mentor_availability WHERE mentor_id = 68;      (row 198 is the new Wednesday window)
before          : 119 (Mon 18-20), 120 (Tue 10-13), 121 (Sat 10-12), all is_active = 1
after create    : + 198 | 2 | 18:00:00 | 20:00:00 | 1
after 2 refusals: unchanged, still 4 rows (overlap, end <= start)
after edit      :   198 | 2 | 18:30:00 | 20:30:00 | 1
after toggle    :   198 | 2 | 18:30:00 | 20:30:00 | 0
after delete    : row 198 gone; 119, 120, 121 unchanged`,
    },
    {
      kind: "paragraph",
      text: "Database-level evidence: sql/05_constraint_tests_relations_availability.sql (run with mysql --force on MySQL 8.0.46) tries ten writes. T1–T9 must fail and T10 must succeed; the script cleans up after itself.",
    },
    {
      kind: "code",
      fontSize: 6.8,
      text: `$ mysql --force -u root mentor_platform < sql/05_constraint_tests_relations_availability.sql
-- T1 a second relation for one application
ERROR 1062 (23000): Duplicate entry '1' for key 'mentorship_relations.application_id'
-- T2 status outside the ENUM
ERROR 1265 (01000): Data truncated for column 'status' at row 1
-- T3 relation whose mentee/mentor differ from its application (PR #46 trigger)
ERROR 1644 (45000): Relation mentee/mentor must match its application
-- T4 day_of_week = 7
ERROR 3819 (HY000): Check constraint 'chk_day_of_week' is violated.
-- T5 end_time <= start_time
ERROR 3819 (HY000): Check constraint 'chk_time_window' is violated.
-- T6 window for a user that does not exist
ERROR 1452 (23000): Cannot add or update a child row: ... CONSTRAINT \`fk_availability_mentor\`
-- T7 delete a user who has a mentorship
ERROR 1451 (23000): Cannot delete or update a parent row: ... CONSTRAINT \`fk_relations_app\`
-- T8 UPDATE the relation's mentor_id (PR #46 trigger)
ERROR 1644 (45000): Relation mentee/mentor must match its application
-- T9 UPDATE the mentor_id of an application that has a mentorship (PR #46 trigger)
ERROR 1644 (45000): Cannot change mentee/mentor of an application that has a mentorship
-- T10 ON DELETE CASCADE (must succeed, then rolled back)
+----------------------------+----------+---------------+---------+
| step                       | meetings | meeting_notes | reviews |
+----------------------------+----------+---------------+---------+
| T10 before relation delete |        2 |             1 |       2 |
| T10 after relation delete  |        0 |             0 |       0 |
+----------------------------+----------+---------------+---------+
-- clean-up check: relation 1 still exists = 1, its meetings are back = 1, leftover test rows = 0`,
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.4 CQ-04: Mentor Weekly Utilization & Availability Analysis — Gaffar Dulkadir",
    },
    {
      kind: "paragraph",
      text: "Purpose. CQ-04 answers \"how busy is each mentor this week?\": it compares the hours a mentor publishes every week (active rows of mentor_availability) with the hours already booked in the next 7 days (SCHEDULED meetings of that mentor's mentorships), and returns the free hours and the utilization rate. It is defined once as CQ04_UTILIZATION_SQL in app/blueprints/schedule/routes.py and used in two places: mentor_utilization() (GET /availability/utilization, admin) runs it for all mentors with the parameters (None, None), and manage_availability() (GET /availability, mentor) runs it for the signed-in mentor only with (mentor_id, mentor_id) to fill the summary cards above the weekly windows.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `SELECT
    u.id AS mentor_id,
    CONCAT(u.first_name, ' ', u.last_name) AS mentor_name,
    u.current_title,
    COALESCE(avail.active_windows, 0) AS active_windows,
    COALESCE(avail.total_available_hours_weekly, 0.0) AS weekly_available_hours,
    COALESCE(scheduled.total_scheduled_hours, 0.0) AS upcoming_scheduled_hours,
    CASE
        WHEN COALESCE(avail.total_available_hours_weekly, 0.0)
             > COALESCE(scheduled.total_scheduled_hours, 0.0)
        THEN COALESCE(avail.total_available_hours_weekly, 0.0)
             - COALESCE(scheduled.total_scheduled_hours, 0.0)
        ELSE 0.0
    END AS free_hours,
    ROUND((COALESCE(scheduled.total_scheduled_hours, 0.0)
           / NULLIF(avail.total_available_hours_weekly, 0)) * 100, 1) AS utilization_rate_pct
FROM users u
LEFT JOIN (                                   -- derived table 1: one row per mentor
    SELECT mentor_id,
           COUNT(*) AS active_windows,
           ROUND(SUM(TIME_TO_SEC(TIMEDIFF(end_time, start_time)) / 3600), 2)
               AS total_available_hours_weekly
    FROM mentor_availability
    WHERE is_active = TRUE
    GROUP BY mentor_id
) avail ON u.id = avail.mentor_id
LEFT JOIN (                                   -- derived table 2: one row per mentor
    SELECT mr.mentor_id,
           ROUND(SUM(TIMESTAMPDIFF(MINUTE, m.scheduled_start, m.scheduled_end) / 60.0), 2)
               AS total_scheduled_hours
    FROM mentorship_relations mr
    JOIN meetings m ON mr.id = m.relation_id
    WHERE m.status = 'SCHEDULED'
      AND m.scheduled_start >= NOW()
      AND m.scheduled_start < DATE_ADD(NOW(), INTERVAL 7 DAY)
    GROUP BY mr.mentor_id
) scheduled ON u.id = scheduled.mentor_id
WHERE u.role = 'MENTOR'
  AND (%s IS NULL OR u.id = %s)        -- (None, None) = all mentors, (id, id) = one mentor
ORDER BY utilization_rate_pct DESC, mentor_name;`,
    },
    {
      kind: "paragraph",
      text: "How it works. (1) Each derived table is grouped by mentor before it is joined, so the result keeps exactly one row per mentor. Joining mentor_availability and meetings directly would repeat every window once per booked meeting and every meeting once per window (fan-out), inflating both sums. (2) TIMEDIFF(end_time, start_time) gives a window's length as a TIME and TIME_TO_SEC(...) / 3600 turns it into hours; TIMESTAMPDIFF(MINUTE, ...) / 60.0 does the same for meetings, which are DATETIMEs. (3) Only active windows and only SCHEDULED meetings starting in [NOW(), NOW() + 7 days) are counted, so cancelled or finished sessions do not make a mentor look busy. (4) LEFT JOINs with COALESCE keep mentors who have no windows or no bookings (0 hours instead of NULL), NULLIF(..., 0) prevents a division by zero for a mentor with no active window, and the CASE never reports negative free hours.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- live MySQL 8.0.46 output on the Faker data (Dec 22, 2026), first 8 of 78 mentors
-- (same query; the outer SELECT only gives the columns shorter names to fit the page)
+----------------------+---------+----------+-------------+--------+----------+
| mentor_name          | windows | weekly_h | booked_7d_h | free_h | util_pct |
+----------------------+---------+----------+-------------+--------+----------+
| Monica Karadeniz     |       3 |     6.00 |        2.00 |   4.00 |     33.3 |
| Fehmiye Eraslan      |       2 |     4.00 |        1.00 |   3.00 |     25.0 |
| Mansurali Marquez    |       2 |     4.00 |        1.00 |   3.00 |     25.0 |
| Albert Jones         |       2 |     5.00 |        1.00 |   4.00 |     20.0 |
| Michele Palmer       |       2 |     5.00 |        1.00 |   4.00 |     20.0 |
| Natasha Arslan       |       2 |     5.00 |        1.00 |   4.00 |     20.0 |
| Tagangül Dumanlı     |       2 |     5.00 |        1.00 |   4.00 |     20.0 |
| Ağbegim İhsanoğlu    |       3 |     7.00 |        1.00 |   6.00 |     14.3 |
+----------------------+---------+----------+-------------+--------+----------+

-- the same mentor with one plain join (availability x meetings) instead of two derived tables
+-----------+--------------------+--------------------+
| mentor_id | naive_weekly_hours | naive_booked_hours |
+-----------+--------------------+--------------------+
|        49 |              12.00 |               6.00 |
+-----------+--------------------+--------------------+
-- wrong: 3 windows x 2 meetings = 6 joined rows; CQ-04 gives 6.00 h and 2.00 h`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g15_cq04_utilization_admin.png",
      widthInches: 6.1,
      caption:
        "Figure 4.29 (Gaffar): GET /availability/utilization (admin) — mentor_utilization() runs CQ-04 for all mentors; the page shows the same rows as the MySQL output above, busiest mentors first.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/gaffar/g16_cq04_mentor_summary.png",
      widthInches: 6.1,
      caption:
        "Figure 4.30 (Gaffar): GET /availability as mentor Monica Karadeniz — manage_availability() runs CQ-04 for her only (6.00 h published, 2.00 h booked in the next 7 days, 4.00 h free, 33.3 %) above her weekly windows.",
    },
  ],

  dataPopulationIntro: [
    {
      kind: "paragraph",
      text: "Data is populated in two deterministic, FK-safe tiers: (1) sql/02_seed_data.sql inserts 10 curated demo accounts, baseline skills, goals, applications, relationships, availability, meetings, notes, and reviews; (2) seed_faker.py uses Python Faker with parameterized raw SQL to generate realistic multi-month mentorship activity across all 11 tables. Parents are always inserted before children (users → skills → user_skills & mentor_availability → mentorship_goals → mentorship_applications → mentorship_relations → meetings → meeting_notes & reviews_and_ratings → notifications), and sql/04_data_consistency_checks.sql verifies 0 violations across all 13 business-rule invariants (C1–C13). The row counts in the table below come from a fresh rebuild on MySQL 8.0.46 on Dec 22, 2026 (01_schema → 02_seed_data → seed_faker.py), 5,591 rows in total. seed_faker.py uses a fixed random seed but dates its activity relative to the day it runs (TODAY = date.today()), so meetings, notes, reviews and notifications can differ by a few rows from one day to the next; the other tables are identical on every run.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `$ mysql -u root -t mentor_platform < sql/04_data_consistency_checks.sql
-- the script prints one result set per rule; the 13 rows are shown together here
+---------------------------------------------------+------------+
| rule_checked                                      | violations |
+---------------------------------------------------+------------+
| C1 relation without matching accepted application |          0 |
| C2 mentors above 5 active mentees                 |          0 |
| C3 duplicate open applications                    |          0 |
| C4 application decision timestamps                |          0 |
| C5 relation roles (mentee/mentor)                 |          0 |
| C6 application goal owned by another mentee       |          0 |
| C7 meetings outside mentorship dates              |          0 |
| C8 overlapping meetings for one mentor            |          0 |
| C9 meetings outside mentor availability           |          0 |
| C10 finished meetings dated in the future         |          0 |
| C11 reviews by non-participants                   |          0 |
| C12 notes by non-participants                     |          0 |
| C13 availability/goals owned by wrong role        |          0 |
+---------------------------------------------------+------------+`,
    },
  ],

  dataPopulationRows: [
    { table: "users", sourceMethod: "sql/02_seed_data.sql (10) + seed_faker.py (298)", actualRows: "308", notes: "Step 1; unique emails, scrypt hashes, MENTEE/MENTOR/ADMIN roles" },
    { table: "skills", sourceMethod: "sql/02_seed_data.sql + seed_faker.py taxonomy", actualRows: "62", notes: "Step 2; unique standardized skill names across categories" },
    { table: "user_skills", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "1359", notes: "Step 3; UNIQUE(user_id, skill_id), years_of_experience >= 0" },
    { table: "mentorship_goals", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "326", notes: "Step 4; owned exclusively by MENTEE users (C13 = 0)" },
    { table: "mentorship_applications", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "410", notes: "Step 5; C3 (no duplicate open), C4 (timestamps), C6 (goal owner) = 0" },
    { table: "mentorship_relations", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "203", notes: "Step 6; 1:1 with ACCEPTED apps (C1 = 0), <=5 ACTIVE/mentor (C2 = 0), roles match (C5 = 0)" },
    { table: "mentor_availability", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "197", notes: "Step 7; MENTOR-only (C13 = 0), day_of_week 0–6, end_time > start_time" },
    { table: "meetings", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "790", notes: "Step 8; inside mentorship dates (C7=0), no overlaps (C8=0), inside availability (C9=0), status/time valid (C10=0)" },
    { table: "meeting_notes", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "435", notes: "Step 9; authored only by meeting participants (C12 = 0)" },
    { table: "reviews_and_ratings", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "324", notes: "Step 10; 1–5 stars, unique per party, participants only (C11 = 0)" },
    { table: "notifications", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "1177", notes: "Step 11; generated alongside applications, decisions, meetings & reviews" },
    { table: "TOTAL (11 tables)", sourceMethod: "Reproducible via 01_schema + 02_seed + seed_faker.py", actualRows: "5,591", notes: "All 13 consistency invariants C1–C13 = 0 violations (fresh rebuild, Dec 22, 2026)" },
  ],

  challenges: [
    {
      challenge: "Keeping Denormalized mentorship_relations.(mentee_id, mentor_id) Consistent",
      solution:
        "Retained indexed mentee_id/mentor_id FKs for fast reads (Option B) and added 3 MySQL triggers (trg_relations_parties_insert/update, trg_applications_parties_update; PR #46).",
      result:
        "Preserves query performance while making application–relation party mismatch impossible at the DBMS level.",
    },
    {
      challenge: "CQ-04 Utilization Inflated by Join Fan-Out",
      solution:
        "Joining mentor_availability and meetings in one query repeated each window once per booked meeting. CQ-04 now sums each side in its own derived table grouped by mentor (one row per mentor) and only then LEFT JOINs them to users; NULLIF guards mentors with no active window.",
      result:
        "Correct hours for every mentor (Monica Karadeniz: 6.00 h published / 2.00 h booked = 33.3 %, where the plain join gave 12.00 h / 6.00 h), and the same query serves both the admin page and the mentor's own summary.",
    },
  ],

  contribution: {
    memberAndId: "Gaffar Dulkadir\n150210306 (Team Leader)",
    github: "gaffar-dulkadir",
    tablesAndFrs: "mentorship_relations, mentor_availability\nFR-10, FR-11, NFR-05",
    implementedWork:
      "Relations, availability and CQ-04 module (PR #5, #14); mentorship lifecycle state machine with atomic meeting cancellation and admin CASCADE delete (PR #26); recurring weekly availability CRUD with overlap guard and on/off toggle; CQ-04 fan-out-safe utilization query; PR #46 party-sync triggers (trg_relations_parties_*, trg_applications_parties_update) for the M2 normalization feedback; sql/05 relations/availability constraint tests and pytest coverage; MySQL rebuild and C1–C13 verification, M3/M4 report compilation and Ninova submission (team leader).",
  },
};
