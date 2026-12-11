-- =====================================================================
-- BBF 302E - Integrity constraint verification (Milestone 3, section 3.3)
-- Tables: mentorship_relations, mentor_availability
-- Responsible member: Gaffar Dulkadir (150210306)
--
-- Each test runs inside a transaction that is rolled back, so no test
-- rows are left behind. Tests T1-T9 are EXPECTED to fail with the error
-- shown next to them; T10 is expected to succeed and shows the CASCADE
-- referential action. Run with --force so the client continues after
-- expected errors:
--   mysql --force -u root -p mentor_platform < sql/05_constraint_tests_relations_availability.sql
--
-- The tests use the ids of sql/02_seed_data.sql: application 1 -> relation 1
-- (mentee 6, mentor 2), application 4 has no relation, user 2 is a mentor.
-- =====================================================================
USE mentor_platform;

START TRANSACTION;

-- T1  mentorship_relations.application_id UNIQUE: one application can
--     produce only one mentorship (application 1 already has relation 1)
--     Expected: ERROR 1062 (23000) Duplicate entry '1' for key 'mentorship_relations.application_id'
INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date)
VALUES (1, 6, 2, CURRENT_DATE);

-- T2  mentorship_relations.status ENUM: only ACTIVE / PAUSED / COMPLETED / TERMINATED
--     Expected: ERROR 1265 (01000) Data truncated for column 'status'
INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date, status)
VALUES (4, 9, 5, CURRENT_DATE, 'DONE');

-- T3  trg_relations_parties_insert (M2 feedback #38): the mentee/mentor of a
--     mentorship must be the mentee/mentor of its application. Application 4
--     is mentee 9 -> mentor 5; mentee 6 is a real user but not on it.
--     (fk_relations_mentee / fk_relations_mentor still exist, but this trigger
--     runs first, so a wrong user id can no longer reach them.)
--     Expected: ERROR 1644 (45000) Relation mentee/mentor must match its application
INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date)
VALUES (4, 6, 5, CURRENT_DATE);

-- T4  chk_day_of_week: day_of_week must be between 0 (Monday) and 6 (Sunday)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_day_of_week' is violated.
INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time)
VALUES (2, 7, '10:00:00', '11:00:00');

-- T5  chk_time_window: a window must end after it starts
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_time_window' is violated.
INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time)
VALUES (2, 6, '12:00:00', '10:00:00');

-- T6  fk_availability_mentor: a window must belong to an existing user
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_availability_mentor)
INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time)
VALUES (999999, 1, '10:00:00', '11:00:00');

-- T7  ON DELETE RESTRICT: a user who has a mentorship cannot be deleted.
--     Deleting user 2 first cascades to his applications, and the accepted
--     application 1 is protected by its mentorship (fk_relations_app).
--     Expected: ERROR 1451 (23000) Cannot delete or update a parent row: a foreign key constraint fails
DELETE FROM users WHERE id = 2;

-- T8  trg_relations_parties_update: the copied mentor of a mentorship cannot
--     be changed away from its application (relation 1 is mentee 6 -> mentor 2)
--     Expected: ERROR 1644 (45000) Relation mentee/mentor must match its application
UPDATE mentorship_relations SET mentor_id = 3 WHERE id = 1;

-- T9  trg_applications_parties_update: the mentee/mentor of an application that
--     already has a mentorship cannot be changed (application 1 -> relation 1)
--     Expected: ERROR 1644 (45000) Cannot change mentee/mentor of an application that has a mentorship
UPDATE mentorship_applications SET mentor_id = 3 WHERE id = 1;

-- T10 ON DELETE CASCADE: deleting a mentorship removes its meetings, the
--     notes of those meetings and its reviews (relation 1)
--     Expected: before -> counts above 0, after -> all counts 0
SELECT COUNT(*) INTO @meetings_before FROM meetings WHERE relation_id = 1;
SELECT 'T10 before relation delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE relation_id = 1) AS meetings,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id IN (SELECT id FROM meetings WHERE relation_id = 1)) AS meeting_notes,
       (SELECT COUNT(*) FROM reviews_and_ratings WHERE relation_id = 1) AS reviews;
DELETE FROM mentorship_relations WHERE id = 1;
SELECT 'T10 after relation delete' AS step,
       (SELECT COUNT(*) FROM meetings WHERE relation_id = 1) AS meetings,
       (SELECT COUNT(*) FROM meeting_notes WHERE meeting_id IN (SELECT id FROM meetings WHERE relation_id = 1)) AS meeting_notes,
       (SELECT COUNT(*) FROM reviews_and_ratings WHERE relation_id = 1) AS reviews;

ROLLBACK;

-- Confirms nothing from the tests was kept: relation 1 and its meetings are back,
-- and no test window or relation was added (expected: 1, 1, 0)
SELECT 'relation 1 still exists' AS check_name,
       (SELECT COUNT(*) FROM mentorship_relations WHERE id = 1) AS ok_if_1
UNION ALL
SELECT 'relation 1 meetings are back',
       (SELECT COUNT(*) = @meetings_before FROM meetings WHERE relation_id = 1)
UNION ALL
SELECT 'leftover test rows',
       (SELECT COUNT(*) FROM mentor_availability WHERE mentor_id = 999999 OR day_of_week > 6)
     + (SELECT COUNT(*) FROM mentorship_relations WHERE application_id = 4 OR status NOT IN ('ACTIVE', 'PAUSED', 'COMPLETED', 'TERMINATED'))
     + (SELECT COUNT(*) FROM mentorship_relations r JOIN mentorship_applications a ON a.id = r.application_id
         WHERE r.mentee_id <> a.mentee_id OR r.mentor_id <> a.mentor_id);
