-- =====================================================================
-- BBF 302E - Integrity constraint verification (Milestone 3, section 3.3)
-- Tables: mentorship_goals, mentorship_applications
-- Responsible member: Abdullokhon Valikhonov (150240942)
--
-- Each test runs inside a transaction that is rolled back, so no test
-- rows are left behind. Tests T1-T6 are EXPECTED to fail with the error
-- shown next to them; T7 is expected to succeed and shows the referential
-- action. Run with --force so the client continues after expected errors:
--   mysql --force -u root -p mentor_platform < sql/05_constraint_tests_goals_applications.sql
-- =====================================================================
USE mentor_platform;

START TRANSACTION;

-- T1  fk_goals_mentee: a goal must belong to an existing user
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails
INSERT INTO mentorship_goals (mentee_id, title) VALUES (999999, 'Goal for a missing user');

-- T2  mentorship_goals.title NOT NULL: a goal must have a title
--     Expected: ERROR 1048 (23000) Column 'title' cannot be null
INSERT INTO mentorship_goals (mentee_id, title) VALUES (6, NULL);

-- T3  mentorship_goals.status ENUM: only ACTIVE / ACHIEVED / ABANDONED
--     Expected: ERROR 1265 (01000) Data truncated for column 'status'
INSERT INTO mentorship_goals (mentee_id, title, status) VALUES (6, 'Bad status goal', 'DONE');

-- T4  fk_apps_mentor: an application must target an existing user
--     Expected: ERROR 1452 (23000) ... foreign key constraint fails (fk_apps_mentor)
INSERT INTO mentorship_applications (mentee_id, mentor_id, message) VALUES (6, 999999, 'Hello');

-- T5  mentorship_applications.message NOT NULL: an application needs a message
--     Expected: ERROR 1048 (23000) Column 'message' cannot be null
INSERT INTO mentorship_applications (mentee_id, mentor_id, message) VALUES (6, 3, NULL);

-- T6  fk_relations_app ON DELETE RESTRICT: an accepted application that
--     produced a mentorship cannot be deleted (application 1 -> relation 1)
--     Expected: ERROR 1451 (23000) Cannot delete or update a parent row
DELETE FROM mentorship_applications WHERE id = 1;

-- T7  fk_apps_goal ON DELETE SET NULL: deleting a goal keeps the
--     application but clears its goal_id
--     Expected: before -> goal_id = <new goal id>, after -> goal_id = NULL
INSERT INTO mentorship_goals (mentee_id, title) VALUES (6, 'Temporary goal for T7');
SET @goal_id = LAST_INSERT_ID();
INSERT INTO mentorship_applications (mentee_id, mentor_id, goal_id, message)
VALUES (6, 4, @goal_id, 'Temporary application for T7');
SET @app_id = LAST_INSERT_ID();
SELECT 'T7 before goal delete' AS step, id, goal_id FROM mentorship_applications WHERE id = @app_id;
DELETE FROM mentorship_goals WHERE id = @goal_id;
SELECT 'T7 after goal delete' AS step, id, goal_id FROM mentorship_applications WHERE id = @app_id;

ROLLBACK;

-- Confirms nothing from the tests was kept
SELECT 'leftover test rows' AS check_name,
       (SELECT COUNT(*) FROM mentorship_goals WHERE title LIKE '%T7%' OR title LIKE 'Bad status%')
     + (SELECT COUNT(*) FROM mentorship_applications WHERE message LIKE 'Temporary application%') AS row_count;
