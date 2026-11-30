-- =====================================================================
-- BBF 302E - Integrity constraint verification (Milestone 3, section 3.3)
-- Tables: meetings, reviews_and_ratings, meeting_notes
-- Responsible member: Raimbek Erik (150230932)
--
-- Each test runs inside a transaction that is rolled back, so no test
-- rows are left behind. Tests T1-T8 are EXPECTED to fail with the error
-- shown next to them; T9 is expected to succeed and shows the CASCADE
-- referential action. Run with --force so the client continues after
-- expected errors:
--   mysql --force -u root -p mentor_platform < sql/05_constraint_tests_meetings_reviews.sql
--
-- The tests use the ids of sql/02_seed_data.sql: relation 1 (mentee 6,
-- mentor 2), review 1 = mentee 6 reviewing mentor 2 in relation 1,
-- meeting 1 belongs to relation 1 and has meeting note 1.
-- =====================================================================
USE mentor_platform;

START TRANSACTION;

-- T1  chk_rating_range: a rating must be between 1 and 5 (too high)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_rating_range' is violated.
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (1, 2, 6, 6, 'Six stars is not allowed');

-- T2  chk_rating_range: a rating must be between 1 and 5 (too low)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_rating_range' is violated.
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (1, 2, 6, 0, 'Zero stars is not allowed');

-- T3  uq_review_per_party: one review per (relation, reviewer, reviewee).
--     Mentee 6 already reviewed mentor 2 in relation 1 (review 1).
--     Expected: ERROR 1062 (23000) Duplicate entry '1-6-2' for key 'reviews_and_ratings.uq_review_per_party'
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (1, 6, 2, 4, 'Second review for the same mentor');

-- T4  fk_reviews_reviewee: the reviewed person must be an existing user
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_reviews_reviewee)
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating)
VALUES (1, 6, 999999, 5);

-- T5  chk_meeting_times: a meeting must end after it starts
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_meeting_times' is violated.
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, agenda)
VALUES (1, '2026-12-10 18:00:00', '2026-12-10 17:00:00', 'Ends before it starts');

-- T6  meetings.status ENUM: only SCHEDULED / COMPLETED / CANCELLED / NO_SHOW
--     Expected: ERROR 1265 (01000) Data truncated for column 'status'
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, status)
VALUES (1, '2026-12-10 17:00:00', '2026-12-10 18:00:00', 'DONE');

-- T7  fk_meetings_relation: a meeting must belong to an existing mentorship
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_meetings_relation)
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end)
VALUES (999999, '2026-12-10 17:00:00', '2026-12-10 18:00:00');

-- T8  meeting_notes.summary NOT NULL: a note needs a summary
--     Expected: ERROR 1048 (23000) Column 'summary' cannot be null
INSERT INTO meeting_notes (meeting_id, author_id, summary)
VALUES (1, 2, NULL);

-- T9  ON DELETE CASCADE (fk_notes_meeting): deleting a meeting removes its notes
--     Expected: before -> meeting = 1 and notes >= 1, after -> meeting = 0 and notes = 0
SELECT 'T9 before meeting delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS meeting,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1) AS notes;
DELETE FROM meetings WHERE id = 1;
SELECT 'T9 after meeting delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS meeting,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1) AS notes;

ROLLBACK;

-- Confirms nothing from the tests was kept: meeting 1 and its note are back,
-- review 1 is unchanged and no test row was added (expected: 1, 1, 1, 0)
SELECT 'meeting 1 still exists' AS check_name,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS ok_if_1
UNION ALL
SELECT 'meeting 1 note is back',
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1)
UNION ALL
SELECT 'only one review by 6 for 2 in relation 1',
       (SELECT COUNT(*) FROM reviews_and_ratings WHERE relation_id = 1 AND reviewer_id = 6 AND reviewee_id = 2)
UNION ALL
SELECT 'leftover test rows',
       (SELECT COUNT(*) FROM reviews_and_ratings WHERE rating NOT BETWEEN 1 AND 5 OR reviewee_id = 999999)
     + (SELECT COUNT(*) FROM meetings WHERE scheduled_end <= scheduled_start OR relation_id = 999999);
