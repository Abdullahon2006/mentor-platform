-- =====================================================================
-- BBF 302E - Integrity constraint verification (Milestone 3, section 3.3)
-- Tables: meetings, reviews_and_ratings, meeting_notes
-- Responsible member: Raimbek Erik (150230932)
--
-- Each test runs inside a transaction that is rolled back, so no test
-- rows are left behind. Tests T1-T16 are EXPECTED to fail with the error
-- shown next to them; T17 is expected to succeed and shows the CASCADE
-- referential action. T9-T16 cover the CHECK and triggers added after the
-- Milestone 2 feedback (rules that used to live only in Flask). Run with --force so the client continues after
-- expected errors:
--   mysql --force -u root -p mentor_platform < sql/05_constraint_tests_meetings_reviews.sql
--
-- The tests use the ids of sql/02_seed_data.sql: relation 1 (mentee 6,
-- mentor 2), review 1 = mentee 6 reviewing mentor 2 in relation 1,
-- meetings 1 and 2 belong to relation 1 and meeting 1 has meeting note 1,
-- user 3 (mentor) and user 7 (mentee) belong to relation 2 only.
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

-- T4  fk_reviews_relation: a review must belong to an existing mentorship
--     (an unknown reviewer/reviewee is now stopped earlier by T14's trigger)
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_reviews_relation)
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating)
VALUES (999999, 6, 2, 5);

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

-- ---------------------------------------------------------------------
-- Rules added after the Milestone 2 feedback (CHECK + triggers, issue #37)
-- Mentor 2 is available on Tuesdays and Thursdays 17:00-19:00.
-- Meeting 1 = Tue 2026-10-06 17:00-18:00, meeting 2 = Tue 2026-10-13 17:00-18:00.
-- ---------------------------------------------------------------------

-- T9  chk_cancel_reason: a CANCELLED meeting needs a reason (INSERT without one)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_cancel_reason' is violated.
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, agenda, status, cancellation_reason)
VALUES (1, '2026-10-06 18:00:00', '2026-10-06 19:00:00', '[constraint test] no reason', 'CANCELLED', NULL);

-- T10 chk_cancel_reason: a reason made only of spaces does not count (UPDATE)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_cancel_reason' is violated.
UPDATE meetings SET status = 'CANCELLED', cancellation_reason = '   ' WHERE id = 2;

-- T11 trg_meetings_rules_insert: the mentor already has meeting 1 at this time
--     Expected: ERROR 1644 (45000) Mentor already has a meeting at this time
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, agenda)
VALUES (1, '2026-10-06 17:30:00', '2026-10-06 18:30:00', '[constraint test] overlap');

-- T12 trg_meetings_rules_insert: Wednesday is not in the mentor's availability
--     Expected: ERROR 1644 (45000) Meeting is outside the mentor's active availability
INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, agenda)
VALUES (1, '2026-12-16 17:00:00', '2026-12-16 18:00:00', '[constraint test] outside availability');

-- T13 trg_meetings_rules_update: moving meeting 2 onto meeting 1's time
--     Expected: ERROR 1644 (45000) Mentor already has a meeting at this time
UPDATE meetings SET scheduled_start = '2026-10-06 17:00:00', scheduled_end = '2026-10-06 18:00:00'
WHERE id = 2;

-- T14 trg_reviews_participants_insert: user 7 is not part of relation 1
--     Expected: ERROR 1644 (45000) Reviewer and reviewee must be the two parties of the mentorship
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (1, 7, 2, 1, '[constraint test] outsider review');

-- T15 trg_reviews_participants_insert: the mentor cannot review himself
--     Expected: ERROR 1644 (45000) Reviewer and reviewee must be the two parties of the mentorship
INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text)
VALUES (1, 2, 2, 5, '[constraint test] self review');

-- T16 trg_notes_author_insert: user 3 is not the mentee or mentor of meeting 1
--     Expected: ERROR 1644 (45000) Note author must be the mentee or mentor of the meeting
INSERT INTO meeting_notes (meeting_id, author_id, summary)
VALUES (1, 3, '[constraint test] outsider note');

-- T17 ON DELETE CASCADE (fk_notes_meeting): deleting a meeting removes its notes
--     Expected: before -> meeting = 1 and notes >= 1, after -> meeting = 0 and notes = 0
SELECT 'T17 before meeting delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS meeting,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1) AS notes;
DELETE FROM meetings WHERE id = 1;
SELECT 'T17 after meeting delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS meeting,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1) AS notes;

ROLLBACK;

-- Confirms nothing from the tests was kept: meeting 1 and its note are back,
-- review 1 and meeting 2 are unchanged and no test row was added
-- (expected: 1, 1, 1, 1, 0)
SELECT 'meeting 1 still exists' AS check_name,
       (SELECT COUNT(*) FROM meetings WHERE id = 1) AS ok_if_1
UNION ALL
SELECT 'meeting 1 note is back',
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id = 1)
UNION ALL
SELECT 'only one review by 6 for 2 in relation 1',
       (SELECT COUNT(*) FROM reviews_and_ratings WHERE relation_id = 1 AND reviewer_id = 6 AND reviewee_id = 2)
UNION ALL
SELECT 'meeting 2 unchanged (COMPLETED, Tue 13 Oct 17:00)',
       (SELECT COUNT(*) FROM meetings WHERE id = 2 AND status = 'COMPLETED'
           AND scheduled_start = '2026-10-13 17:00:00')
UNION ALL
SELECT 'leftover test rows',
       (SELECT COUNT(*) FROM reviews_and_ratings
         WHERE rating NOT BETWEEN 1 AND 5 OR relation_id = 999999 OR review_text LIKE '[constraint test]%')
     + (SELECT COUNT(*) FROM meetings
         WHERE scheduled_end <= scheduled_start OR relation_id = 999999 OR agenda LIKE '[constraint test]%')
     + (SELECT COUNT(*) FROM meeting_notes WHERE summary LIKE '[constraint test]%');
