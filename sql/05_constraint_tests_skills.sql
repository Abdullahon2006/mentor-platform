-- =====================================================================
-- BBF 302E - Integrity constraint verification (Milestone 3, section 3.3)
-- Tables: skills, user_skills
-- Responsible member: Denils Mahmuti (150230984)
--
-- Each test runs inside a transaction that is rolled back, so no test
-- rows are left behind. Tests T1-T7 are EXPECTED to fail with the error
-- shown next to them; T8 is expected to succeed and shows the referential
-- action. Run with --force so the client continues after expected errors:
--   mysql --force -u root -p mentor_platform < sql/05_constraint_tests_skills.sql
-- =====================================================================
USE mentor_platform;

START TRANSACTION;

-- T1  skills.name UNIQUE: the same skill cannot exist twice in the catalog
--     Expected: ERROR 1062 (23000) Duplicate entry 'Python Backend & Flask' for key 'skills.name'
INSERT INTO skills (name, category, description)
VALUES ('Python Backend & Flask', 'Programming', 'Duplicate catalog entry');

-- T2  skills.name NOT NULL: a skill must have a name
--     Expected: ERROR 1048 (23000) Column 'name' cannot be null
INSERT INTO skills (name, category) VALUES (NULL, 'Programming');

-- T3  uq_user_skill UNIQUE (user_id, skill_id): a user cannot hold the
--     same skill twice (user 2 already has skill 1 in the seed data)
--     Expected: ERROR 1062 (23000) Duplicate entry '2-1' for key 'user_skills.uq_user_skill'
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (2, 1, 'BEGINNER', 1);

-- T4  chk_years_exp CHECK (years_of_experience >= 0)
--     Expected: ERROR 3819 (HY000) Check constraint 'chk_years_exp' is violated.
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (2, 12, 'BEGINNER', -1);

-- T5  user_skills.proficiency ENUM: only BEGINNER / INTERMEDIATE / ADVANCED / EXPERT
--     Expected: ERROR 1265 (01000) Data truncated for column 'proficiency'
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (2, 12, 'GURU', 3);

-- T6  fk_user_skills_user: the user must exist
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_user_skills_user)
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (999999, 1, 'BEGINNER', 0);

-- T7  fk_user_skills_skill: the skill must exist in the catalog
--     Expected: ERROR 1452 (23000) Cannot add or update a child row: a foreign key constraint fails (fk_user_skills_skill)
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (2, 999999, 'BEGINNER', 0);

-- T8  fk_user_skills_skill ON DELETE CASCADE: deleting a skill at the
--     database level also deletes its user_skills rows. This is why the
--     admin delete route checks COUNT(*) in user_skills first and refuses
--     to delete a skill that is still assigned.
--     Expected: before -> assigned = 1, after -> assigned = 0
INSERT INTO skills (name, category, description)
VALUES ('Temporary skill for T8', 'Testing', 'Removed by ROLLBACK');
SET @skill_id = LAST_INSERT_ID();
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (2, @skill_id, 'INTERMEDIATE', 2);
SELECT 'T8 before skill delete' AS step, COUNT(*) AS assigned FROM user_skills WHERE skill_id = @skill_id;
DELETE FROM skills WHERE id = @skill_id;
SELECT 'T8 after skill delete' AS step, COUNT(*) AS assigned FROM user_skills WHERE skill_id = @skill_id;

ROLLBACK;

-- Confirms nothing from the tests was kept
SELECT 'leftover test rows' AS check_name,
       (SELECT COUNT(*) FROM skills WHERE name LIKE 'Temporary skill for T8%') AS row_count;
