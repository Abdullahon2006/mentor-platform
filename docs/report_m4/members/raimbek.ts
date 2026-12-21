import type { MemberReportModule } from "../types.ts";

/**
 * Raimbek Erik (@RaimbekErik) — Issue #53
 * Owned tables: meetings, meeting_notes (aux), reviews_and_ratings | FR-12..FR-15, NFR-06 | CQ-05
 *
 * Evidence below was captured on MySQL 8.0 after 01_schema.sql → 02_seed_data.sql → seed_faker.py.
 * Screenshots are live pages of the Flask app (signed in as ali.yilmaz@itu.edu.tr) in
 * docs/report_m4/assets/raimbek/.
 */
export const raimbek: MemberReportModule = {
  id: "raimbek",
  displayName: "Raimbek Erik",
  github: "RaimbekErik",
  issueNumber: 53,

  normalizationFds: [
    {
      relation: "meetings",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → relation_id, scheduled_start, scheduled_end, meeting_link, agenda, status, cancellation_reason\n(Two meetings of one relation may share a start time only if one is CANCELLED, so {relation_id, scheduled_start} is not a key.)",
    },
    {
      relation: "meeting_notes",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → meeting_id, author_id, summary, action_items, created_at\n(Both mentor and mentee may author several notes per meeting, so {meeting_id, author_id} is not a key.)",
    },
    {
      relation: "reviews_and_ratings",
      candidateKeys: "{id}, {relation_id, reviewer_id, reviewee_id}\n(Prime: id, relation_id, reviewer_id, reviewee_id)",
      functionalDependencies:
        "id → relation_id, reviewer_id, reviewee_id, rating, review_text, created_at;\n(relation_id, reviewer_id, reviewee_id) → id, rating, review_text, created_at",
    },
  ],

  normalForms: [
    {
      relation: "meetings",
      normalForm: "BCNF",
      justification:
        "1NF: every column is atomic. Session notes are a repeating group (several summaries/action lists per meeting, written by either participant), so they were moved out into meeting_notes instead of being stored as a list or as fixed mentor_note/mentee_note columns. 2NF: the only candidate key {id} is a single attribute, so no partial dependency exists. 3NF/BCNF: no non-key attribute determines another (many meetings share links, agendas, statuses and times; the mentor is reached through relation_id, not stored again), so every determinant is a superkey.",
    },
    {
      relation: "meeting_notes",
      normalForm: "BCNF",
      justification:
        "1NF: one row per authored note with atomic summary and action_items; this decomposition is what lets a meeting have any number of notes by both participants without nullable columns. 2NF/3NF/BCNF: single-attribute candidate key {id}; meeting details and author names are not copied here but joined through meeting_id and author_id, so the only determinant is {id}.",
    },
    {
      relation: "reviews_and_ratings",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values. 2NF: rating, review_text and created_at depend on the whole composite candidate key (relation_id, reviewer_id, reviewee_id) — neither relation_id nor reviewer_id alone determines a review because reviews are bidirectional (mentee→mentor and mentor→mentee in the same relation). 3NF/BCNF: the only determinants are {id} and {relation_id, reviewer_id, reviewee_id}, both superkeys.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.6 Meetings, Session Notes & Bidirectional Reviews CRUD (FR-12 – FR-15) — Raimbek Erik",
    },
    {
      kind: "paragraph",
      text: "Source: app/blueprints/schedule/routes.py — book_meeting() (CREATE, GET/POST /relations/<id>/meetings/book), update_meeting_status() (UPDATE, POST /meetings/<id>/status), delete_meeting() (DELETE, POST /meetings/<id>/delete), add_meeting_notes(), edit_meeting_note(), delete_meeting_note() (POST /meetings/<id>/notes, /notes/<id>/edit, /notes/<id>/delete) and the notes_by_meeting() READ helper; app/blueprints/reviews/routes.py — submit_review(), edit_review(), delete_review() (POST /relations/<id>/review, /reviews/<id>/edit, /reviews/<id>/delete). Meetings, notes and reviews are READ on the mentorship page, GET /relations/<id> (relation_detail()). Every statement is a parameterized raw SQL string executed through app/db.py.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- meetings: CREATE (FR-12) — one transaction, the mentor row is locked first (NFR-05)
SELECT id FROM users WHERE id = %s FOR UPDATE;                       -- lock the mentor
SELECT m.id FROM meetings m JOIN mentorship_relations mr ON m.relation_id = mr.id
 WHERE mr.mentor_id = %s AND m.status <> 'CANCELLED'
   AND m.scheduled_start < %s AND m.scheduled_end > %s;              -- overlap? -> ROLLBACK + message
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, meeting_link, agenda, status)
VALUES (%s, %s, %s, %s, %s, 'SCHEDULED');
INSERT INTO notifications (user_id, title, message) VALUES (%s, %s, %s);  -- then COMMIT

-- meetings: READ (GET /relations/<id>)
SELECT m.id, m.scheduled_start, m.scheduled_end, m.meeting_link, m.agenda, m.status, m.cancellation_reason
FROM meetings m WHERE m.relation_id = %s ORDER BY m.scheduled_start DESC;

-- meetings: UPDATE (FR-13) — only a SCHEDULED meeting; COMPLETED / NO_SHOW only after it started;
-- CANCELLED needs a non-blank reason (route check + CHECK chk_cancel_reason)
UPDATE meetings SET status = %s, cancellation_reason = %s WHERE id = %s;

-- meetings: DELETE (FR-13 "delete invalid records") — participants: CANCELLED / NO_SHOW only,
-- ADMIN: any meeting; its meeting_notes go with it (fk_notes_meeting ON DELETE CASCADE)
DELETE FROM meetings WHERE id = %s AND status IN ('CANCELLED', 'NO_SHOW');   -- participant
DELETE FROM meetings WHERE id = %s;                                          -- admin

-- meeting_notes: CREATE / READ / UPDATE / DELETE (FR-14)
INSERT INTO meeting_notes (meeting_id, author_id, summary, action_items) VALUES (%s, %s, %s, %s);
SELECT mn.id, mn.meeting_id, mn.author_id, mn.summary, mn.action_items, mn.created_at, u.first_name, u.last_name
FROM meeting_notes mn JOIN meetings m ON mn.meeting_id = m.id JOIN users u ON mn.author_id = u.id
WHERE m.relation_id = %s ORDER BY mn.created_at;                     -- all notes of a mentorship in 1 query
UPDATE meeting_notes SET summary = %s, action_items = %s WHERE id = %s AND author_id = %s;
DELETE FROM meeting_notes WHERE id = %s;                             -- author or admin (checked first)

-- reviews_and_ratings: CREATE / READ / UPDATE / DELETE (FR-15)
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE rating = VALUES(rating), review_text = VALUES(review_text);  -- uq_review_per_party
SELECT rr.id, rr.reviewer_id, rr.reviewee_id, rr.rating, rr.review_text, rr.created_at, u.first_name, u.last_name
FROM reviews_and_ratings rr JOIN users u ON rr.reviewer_id = u.id WHERE rr.relation_id = %s;
UPDATE reviews_and_ratings SET rating = %s, review_text = %s WHERE id = %s AND reviewer_id = %s;
DELETE FROM reviews_and_ratings WHERE id = %s;                       -- author or admin (checked first)`,
    },
    {
      kind: "paragraph",
      text: "Validation and consistency. Each route checks first and shows a plain message, and MySQL enforces the same rules again so that no other writer can break them: (1) booking offers only the mentor's ACTIVE availability windows and runs check-then-insert under SELECT ... FOR UPDATE on the mentor's users row, so two simultaneous bookings of one slot run one after the other; the trigger trg_meetings_rules_insert/update rejects any overlapping or out-of-availability meeting with SQLSTATE 45000; (2) a cancellation without a reason is refused by the route and by CHECK chk_cancel_reason; (3) triggers trg_reviews_participants_* and trg_notes_author_* only let the mentee and mentor of the relation write reviews (about each other) and notes; (4) ratings outside 1–5 fail chk_rating_range and a second review in the same direction updates the first one (UNIQUE uq_review_per_party). A failed statement is rolled back by execute_query(), and the booking transaction calls rollback() on every exit path, so a failed operation never leaves a half-written meeting or a held lock.",
    },
    {
      kind: "paragraph",
      text: "FR-13 delete decision: SCHEDULED and COMPLETED meetings are history (CQ-05 counts COMPLETED meetings, and notes hang off them), so participants cannot delete them; they can delete meetings that never took place (CANCELLED or NO_SHOW). An ADMIN can delete any meeting, e.g. a record created by mistake. The DELETE repeats the status condition, so a meeting whose status changes in the meantime is not removed.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/raimbek/m4_booking_form.png",
      widthInches: 6.1,
      caption:
        "Figure 4.31 (Raimbek): GET /relations/1/meetings/book — book_meeting() offers only Ahmet Demir's ACTIVE availability windows (Tuesday and Thursday 17:00–19:00); day and time come from the window, never typed by hand.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/raimbek/m4_booking_overlap_rejected.png",
      widthInches: 6.1,
      caption:
        "Figure 4.32 (Raimbek): Validation — booking a slot that is already taken is refused after the FOR UPDATE overlap check; the transaction is rolled back and no meeting row is inserted.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/raimbek/m4_cancel_reason_required.png",
      widthInches: 6.1,
      caption:
        "Figure 4.33 (Raimbek): Validation — POST /meetings/<id>/status with status CANCELLED and a blank reason is refused (FR-13); the meeting stays SCHEDULED.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/raimbek/m4_relation_workspace.png",
      widthInches: 6.1,
      caption:
        "Figure 4.34 (Raimbek): GET /relations/1 — the cancelled meeting shows its reason and a Delete button, the scheduled one offers Mark Completed / No-show / Cancel; below them a session note (Edit / Delete for its author) and both directions of the review (Edit / Delete for the author).",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- Database effect of the cancel + delete in Figures 4.33–4.34 (MySQL 8.0, same session)
-- after the cancellation: SELECT id, relation_id, scheduled_start, status, cancellation_reason FROM meetings WHERE id = 801;
+-----+-------------+---------------------+-----------+------------------------------+
| id  | relation_id | scheduled_start     | status    | cancellation_reason          |
+-----+-------------+---------------------+-----------+------------------------------+
| 801 |           1 | 2026-12-24 17:00:00 | CANCELLED | Midterm exam on the same day |
+-----+-------------+---------------------+-----------+------------------------------+
-- after POST /meetings/801/delete as the mentee: SELECT COUNT(*) AS meetings_with_id_801 FROM meetings WHERE id = 801;
+----------------------+
| meetings_with_id_801 |
+----------------------+
|                    0 |
+----------------------+`,
    },
    {
      kind: "paragraph",
      text: "Constraint verification (sql/05_constraint_tests_meetings_reviews.sql, run inside a transaction that is rolled back): T1–T8 test the CHECK, UNIQUE, FK, ENUM and NOT NULL rules, T9–T10 chk_cancel_reason, T11–T13 the meeting overlap/availability triggers, T14–T16 the review and note participant triggers, and T17 shows ON DELETE CASCADE from meetings to meeting_notes. All 16 expected errors are raised and no test row is left behind. pytest tests/test_meetings.py covers the same rules through the routes, including the new meeting delete (23 passed).",
    },
    {
      kind: "code",
      fontSize: 6.8,
      text: `$ mysql --force -u root -p mentor_platform < sql/05_constraint_tests_meetings_reviews.sql
ERROR 3819 (HY000) at line 25: Check constraint 'chk_rating_range' is violated.
ERROR 3819 (HY000) at line 30: Check constraint 'chk_rating_range' is violated.
ERROR 1062 (23000) at line 36: Duplicate entry '1-6-2' for key 'reviews_and_ratings.uq_review_per_party'
ERROR 1452 (23000) at line 42: Cannot add or update a child row: a foreign key constraint fails (\`mentor_platform\`.\`reviews_and_ratings\`, CONSTRAINT \`fk_reviews_relation\` ...)
ERROR 3819 (HY000) at line 47: Check constraint 'chk_meeting_times' is violated.
ERROR 1265 (01000) at line 52: Data truncated for column 'status' at row 1
ERROR 1452 (23000) at line 57: Cannot add or update a child row: a foreign key constraint fails (\`mentor_platform\`.\`meetings\`, CONSTRAINT \`fk_meetings_relation\` ...)
ERROR 1048 (23000) at line 62: Column 'summary' cannot be null
ERROR 3819 (HY000) at line 73: Check constraint 'chk_cancel_reason' is violated.
ERROR 3819 (HY000) at line 78: Check constraint 'chk_cancel_reason' is violated.
ERROR 1644 (45000) at line 82: Mentor already has a meeting at this time
ERROR 1644 (45000) at line 87: Meeting is outside the mentor's active availability
ERROR 1644 (45000) at line 92: Mentor already has a meeting at this time
ERROR 1644 (45000) at line 97: Reviewer and reviewee must be the two parties of the mentorship
ERROR 1644 (45000) at line 102: Reviewer and reviewee must be the two parties of the mentorship
ERROR 1644 (45000) at line 107: Note author must be the mentee or mentor of the meeting
step                       meeting  notes
T17 before meeting delete  1        1
T17 after meeting delete   0        0
check_name                                          ok_if_1
meeting 1 still exists                              1
meeting 1 note is back                              1
only one review by 6 for 2 in relation 1            1
meeting 2 unchanged (COMPLETED, Tue 13 Oct 17:00)   1
leftover test rows                                  0

$ pytest tests/test_meetings.py -q
.......................                                                  [100%]
23 passed`,
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.5 CQ-05: Mentor Leaderboard & Multi-Dimensional Performance Analytics — Raimbek Erik",
    },
    {
      kind: "paragraph",
      text: "Purpose (FR-15): rank every mentor by the average rating received from mentees, then by completed meetings and number of reviews, next to how many mentorships they have in total, completed and active. Source: CQ05_LEADERBOARD_SQL in app/blueprints/reviews/routes.py, executed by leaderboard() on the public GET /leaderboard page (also in sql/03_complex_queries.sql).",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `SELECT u.id AS mentor_id, CONCAT(u.first_name, ' ', u.last_name) AS mentor_name,
       u.current_title, u.organization,
       rel.total_mentorships, rel.completed_mentorships, rel.active_mentorships,
       COALESCE(mt.meetings_held, 0)  AS total_meetings_held,
       COALESCE(rv.avg_rating, 0.0)   AS avg_rating,
       COALESCE(rv.review_count, 0)   AS total_reviews_received
FROM users u
-- (1) one row per mentor: mentorships by state
JOIN (SELECT mentor_id, COUNT(*) AS total_mentorships,
             SUM(CASE WHEN status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_mentorships,
             SUM(CASE WHEN status = 'ACTIVE'    THEN 1 ELSE 0 END) AS active_mentorships
      FROM mentorship_relations GROUP BY mentor_id) rel ON rel.mentor_id = u.id
-- (2) one row per mentor: completed meetings over all of their mentorships
LEFT JOIN (SELECT mr.mentor_id, COUNT(*) AS meetings_held
           FROM meetings m JOIN mentorship_relations mr ON m.relation_id = mr.id
           WHERE m.status = 'COMPLETED' GROUP BY mr.mentor_id) mt ON mt.mentor_id = u.id
-- (3) one row per mentor: reviews written ABOUT the mentor
LEFT JOIN (SELECT mr.mentor_id, ROUND(AVG(rr.rating), 2) AS avg_rating, COUNT(*) AS review_count
           FROM reviews_and_ratings rr
           JOIN mentorship_relations mr ON rr.relation_id = mr.id AND rr.reviewee_id = mr.mentor_id
           GROUP BY mr.mentor_id) rv ON rv.mentor_id = u.id
WHERE u.role = 'MENTOR'
ORDER BY avg_rating DESC, total_meetings_held DESC, total_reviews_received DESC;`,
    },
    {
      kind: "paragraph",
      text: "Why three derived tables: joining meetings and reviews directly to the mentor's relations multiplies the rows (a mentor with 10 completed meetings and 3 reviews in the same relation would give 30 joined rows), which inflates COUNT(*) and makes AVG(rating) weight some reviews more than others. Each metric is therefore aggregated to exactly one row per mentor in its own derived table before the join, so the joins are 1:1 and every number is correct. Mentors without meetings or reviews keep their row through LEFT JOIN + COALESCE. The rr.reviewee_id = mr.mentor_id join condition keeps only reviews about the mentor, not the ones the mentor wrote about mentees. tests/test_meetings.py checks every metric against separate COUNT/AVG queries and verifies that one extra meeting changes only total_meetings_held.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- Live MySQL 8.0 output (CQ-05 + LIMIT 10; current_title, organization omitted to fit the page)
+-----------+-----------------+-------+-----------+--------+---------------+------------+---------+
| mentor_id | mentor_name     | total | completed | active | meetings_held | avg_rating | reviews |
+-----------+-----------------+-------+-----------+--------+---------------+------------+---------+
|        44 | Gülsalın Durmuş |     4 |         1 |      3 |            15 |       5.00 |       3 |
|        31 | Yargı Santiago  |     3 |         3 |      0 |            12 |       5.00 |       3 |
|        77 | Beth Adkins     |     3 |         1 |      2 |             6 |       5.00 |       2 |
|        60 | Chad Perez      |     2 |         2 |      0 |             6 |       5.00 |       2 |
|        69 | Robert Ertaş    |     1 |         1 |      0 |             3 |       5.00 |       1 |
|         2 | Ahmet Demir     |     1 |         0 |      1 |             2 |       5.00 |       1 |
|         3 | Selin Kaya      |     1 |         0 |      1 |             2 |       5.00 |       1 |
|         4 | Mehmet Oz       |     1 |         0 |      1 |             1 |       5.00 |       1 |
|        70 | Nancy Ramos     |     4 |         2 |      1 |            14 |       4.67 |       3 |
|        93 | Jennifer Watts  |     3 |         2 |      0 |             9 |       4.67 |       3 |
+-----------+-----------------+-------+-----------+--------+---------------+------------+---------+
(total / completed / active = total_mentorships, completed_mentorships, active_mentorships;
 meetings_held = total_meetings_held; reviews = total_reviews_received)`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/raimbek/m4_leaderboard.png",
      widthInches: 6.1,
      caption:
        "Figure 4.35 (Raimbek): GET /leaderboard — leaderboard() renders the CQ-05 result for all mentors on the MySQL + Faker data (public page, no login needed).",
    },
  ],

  challenges: [
    {
      challenge: "Join Fan-Out Multiplication in the CQ-05 Leaderboard",
      solution:
        "Replaced the flat mentors × relations × meetings × reviews join with three derived tables that each aggregate one metric to one row per mentor before joining; added a regression test that one extra meeting changes only the meeting count.",
      result:
        "Meeting and review counts and AVG(rating) are exact for every mentor; mentors without meetings or reviews still appear with 0.",
    },
    {
      challenge: "Double Booking and Rules That Lived Only in Flask",
      solution:
        "Booking runs check-then-insert under SELECT ... FOR UPDATE on the mentor row; after the Milestone 2 feedback the same rules were added to MySQL: CHECK chk_cancel_reason and triggers for meeting overlap/availability, review participants and note authors (PR #43), with failing cases T9–T16.",
      result:
        "Two simultaneous bookings of one slot cannot both succeed, and even a write that bypasses the Flask routes cannot create an overlapping, out-of-availability, unexplained-cancellation or outsider row.",
    },
  ],

  contribution: {
    memberAndId: "Raimbek Erik\n150230932",
    github: "RaimbekErik",
    tablesAndFrs: "meetings, reviews_and_ratings, meeting_notes (aux)\nFR-12, FR-13, FR-14, FR-15, NFR-06, CQ-05",
    implementedWork:
      "Availability-bound conflict-safe meeting booking (SELECT ... FOR UPDATE), meeting status rules (completed / no-show / cancelled with reason) and guarded meeting delete, meeting_notes CRUD, bidirectional reviews CRUD, CQ-05 fan-out-safe leaderboard, chk_cancel_reason and triggers for overlap/availability/review participants/note authors (PR #43), constraint tests T1–T17 and the tests/test_meetings.py suite.",
  },
};
