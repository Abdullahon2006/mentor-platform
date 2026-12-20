import type { MemberReportModule } from "../types.ts";

/**
 * Denils Mahmuti (@denilsmahmuti) — Issue #51
 * Owned tables: skills, user_skills | FR-04, FR-05, FR-06, NFR-03 | CQ-02
 * Status: COMPLETE
 */
export const denils: MemberReportModule = {
  id: "denils",
  displayName: "Denils Mahmuti",
  github: "denilsmahmuti",
  issueNumber: 51,

  normalizationFds: [
    {
      relation: "skills",
      candidateKeys: "{id}, {name}\n(Prime: id, name)",
      functionalDependencies:
        "id → name, category, description;\nname → id, category, description\n(name is UNIQUE in the catalog; many skills share one category, so category determines nothing.)",
    },
    {
      relation: "user_skills",
      candidateKeys: "{id}, {user_id, skill_id}\n(Prime: id, user_id, skill_id)",
      functionalDependencies:
        "id → user_id, skill_id, proficiency, years_of_experience;\n(user_id, skill_id) → id, proficiency, years_of_experience\n(A user holds each skill at most once: UNIQUE uq_user_skill.)",
    },
  ],

  normalForms: [
    {
      relation: "skills",
      normalForm: "BCNF",
      justification:
        "1NF: all attributes atomic (one skill per row). 2NF: both candidate keys ({id}, {name}) are single attributes, so no partial dependency is possible. 3NF/BCNF: category does not determine name or description (one category holds many skills), so the only determinants are id and name, both candidate keys.",
    },
    {
      relation: "user_skills",
      normalForm: "BCNF",
      justification:
        "1NF: one (user, skill) pair per row instead of a skill list inside users. 2NF: proficiency and years_of_experience describe the pair, so they depend on the whole key (user_id, skill_id), not on user_id or skill_id alone; skill name/category live in skills. 3NF/BCNF: the only determinants are {id} and {user_id, skill_id}, both candidate keys.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.4 Skills Catalog & User Skills CRUD (FR-04, FR-05) — Denils Mahmuti",
    },
    {
      kind: "paragraph",
      text: "Source: app/blueprints/skills/routes.py — list_skills() (READ, GET /skills/), admin_create_skill() (CREATE, POST /skills/admin/create), admin_edit_skill() (UPDATE, POST /skills/admin/<id>/edit) and admin_delete_skill() (DELETE, POST /skills/admin/<id>/delete), rendered by app/templates/skills/index.html. Create and edit are protected by @role_required('ADMIN'). Before any SQL runs, _skill_form_error() rejects a blank name or category and enforces the column sizes from sql/01_schema.sql (SKILL_NAME_MAX = 80, SKILL_CATEGORY_MAX = 60). A duplicate name is caught as MySQL error 1062 (errorcode.ER_DUP_ENTRY) and shown as a plain message; raw MySQL error text is never shown to the user. The catalog search escapes the LIKE wildcards % and _ (_escape_like()) so they match literally.",
    },
    {
      kind: "code",
      fontSize: 7.6,
      text: `-- READ (FR-04, GET /skills/?search=&category=) — catalog with tagged-user counts
SELECT s.id, s.name, s.category, s.description, COUNT(us.id) AS user_count
FROM skills s
LEFT JOIN user_skills us ON s.id = us.skill_id
WHERE 1 = 1 AND s.name LIKE %s AND s.category = %s      -- each filter added only if given
GROUP BY s.id, s.name, s.category, s.description
ORDER BY s.category, s.name;

-- CREATE (FR-04, Admin, POST /skills/admin/create)
INSERT INTO skills (name, category, description) VALUES (%s, %s, %s);

-- UPDATE (FR-04, Admin, POST /skills/admin/<id>/edit)
UPDATE skills SET name = %s, category = %s, description = %s WHERE id = %s;

-- DELETE (FR-04, Admin, POST /skills/admin/<id>/delete) — one transaction
SELECT id, name FROM skills WHERE id = %s FOR UPDATE;            -- lock the skill row
SELECT COUNT(*) AS total FROM user_skills WHERE skill_id = %s;   -- still assigned?
DELETE FROM skills WHERE id = %s;                                -- only if total = 0, then COMMIT`,
    },
    {
      kind: "paragraph",
      text: "Why the delete is guarded: fk_user_skills_skill is ON DELETE CASCADE, so deleting a skill at database level would silently remove every user's endorsement of it (constraint test T8 in sql/05_constraint_tests_skills.sql shows assigned 1 → 0). admin_delete_skill() therefore locks the skill row with SELECT ... FOR UPDATE, counts its user_skills rows and only deletes when the count is 0; otherwise it rolls back and refuses. Because inserting a user_skills row must check the foreign key on the locked parent row, a concurrent endorsement cannot slip in between the count and the DELETE. The delete form in the UI is also disabled for assigned skills (Figure 4.13).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/a1_skill_create.png",
      widthInches: 6.1,
      caption:
        "Figure 4.9 (Denils): POST /skills/admin/create — admin creates 'Distributed Caching' (System Architecture); the success message is shown after the redirect (Post/Redirect/Get).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/a2_skill_edit.png",
      widthInches: 6.1,
      caption:
        "Figure 4.10 (Denils): POST /skills/admin/<id>/edit — the new skill renamed to 'Distributed Caching & CDNs' (UPDATE skills).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/a3_skill_duplicate.png",
      widthInches: 6.1,
      caption:
        "Figure 4.11 (Denils): Validation — creating a second 'Python Backend & Flask' is rejected by UNIQUE(skills.name); the route turns MySQL error 1062 into a plain message and nothing is inserted.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/a4_skill_delete.png",
      widthInches: 6.1,
      caption:
        "Figure 4.12 (Denils): POST /skills/admin/<id>/delete — the unassigned skill 'Distributed Caching & CDNs' is deleted.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/delete_refused.png",
      widthInches: 6.1,
      caption:
        "Figure 4.13 (Denils): Delete of a skill assigned to 18 users is refused: the modal disables the button, and admin_delete_skill() re-checks user_skills under a FOR UPDATE lock so ON DELETE CASCADE never removes endorsements.",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- Database effect after each admin step (MySQL 8.0, same session as Figures 4.9–4.12):
-- after Figure 4.9: SELECT id, name, category FROM skills WHERE name LIKE 'Distributed%';
-- (id 3 is an existing seed skill that also starts with 'Distributed'; id 63 is the new row)
+----+----------------------------------+---------------------+
| id | name                             | category            |
+----+----------------------------------+---------------------+
| 63 | Distributed Caching              | System Architecture |
|  3 | Distributed Systems Architecture | System Architecture |
+----+----------------------------------+---------------------+
+---------------+
| matching_rows |
+---------------+
|             2 |
+---------------+
-- after Figure 4.10 (rename): ... WHERE name LIKE 'Distributed Caching%';
+----+----------------------------+---------------------+
| id | name                       | category            |
+----+----------------------------+---------------------+
| 63 | Distributed Caching & CDNs | System Architecture |
+----+----------------------------+---------------------+
+---------------+
| matching_rows |
+---------------+
|             1 |
+---------------+
-- after Figure 4.12 (delete):
+---------------+
| matching_rows |
+---------------+
|             0 |
+---------------+`,
    },
    {
      kind: "paragraph",
      text: "User skills (FR-05): manage_user_skills() (GET/POST /skills/manage, @login_required) lists the signed-in user's skills with a JOIN to skills, and adds or updates one with a single MySQL 8.0 row-alias UPSERT on the UNIQUE (user_id, skill_id) key: adding a skill the user already has updates its proficiency and years instead of creating a duplicate. The older VALUES(col) form is deprecated since MySQL 8.0.20 (warning 1287), so the alias form INSERT ... VALUES (...) AS incoming ON DUPLICATE KEY UPDATE ... is used. Validation before SQL: the skill must exist, proficiency must be one of BEGINNER / INTERMEDIATE / ADVANCED / EXPERT, and years_of_experience must be a whole number from 0 to MAX_YEARS_EXPERIENCE = 40 (the database CHECK chk_years_exp only guarantees >= 0, and very large values would otherwise fail with MySQL error 1264). remove_user_skill() (POST /skills/remove/<id>) deletes only a row owned by the signed-in user (AND user_id = %s) and reports 'not on your profile' when no row was deleted.",
    },
    {
      kind: "code",
      fontSize: 7.6,
      text: `-- READ (FR-05, GET /skills/manage)
SELECT us.id, s.name, s.category, us.proficiency, us.years_of_experience
FROM user_skills us JOIN skills s ON us.skill_id = s.id
WHERE us.user_id = %s
ORDER BY s.category, s.name;

-- CREATE / UPDATE (FR-05, POST /skills/manage) — MySQL 8.0 row-alias UPSERT on uq_user_skill
INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience)
VALUES (%s, %s, %s, %s) AS incoming
ON DUPLICATE KEY UPDATE
    proficiency = incoming.proficiency,
    years_of_experience = incoming.years_of_experience;

-- DELETE (FR-05, POST /skills/remove/<id>) — only the owner's row
DELETE FROM user_skills WHERE id = %s AND user_id = %s;`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/b1_upsert_insert.png",
      widthInches: 6.1,
      caption:
        "Figure 4.14 (Denils): POST /skills/manage — mentee Ali Yilmaz adds 'MySQL Performance Tuning' as ADVANCED, 2 years (INSERT branch of the UPSERT).",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/b2_upsert_update.png",
      widthInches: 6.1,
      caption:
        "Figure 4.15 (Denils): Saving the same skill again as EXPERT, 3 years updates the existing row (ON DUPLICATE KEY UPDATE branch); the profile still lists the skill once.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/b3_years_invalid.png",
      widthInches: 6.1,
      caption:
        "Figure 4.16 (Denils): Validation — 99 years of experience is blocked by the form (min=\"0\" max=\"40\") before the request is sent; if the form is bypassed, manage_user_skills() rejects the value before any SQL runs (0 to MAX_YEARS_EXPERIENCE = 40, test_years_above_maximum_rejected). The stored row stays at 3 years.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/b4_remove.png",
      widthInches: 6.1,
      caption:
        "Figure 4.17 (Denils): POST /skills/remove/<id> — the skill is removed from Ali's profile (DELETE user_skills, owner-scoped).",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `-- Database effect on user_skills for user_id = 6 after Figures 4.14, 4.15 and 4.17:
-- after Figure 4.14 (INSERT branch): row 1360 created
+------+----------------------------------+--------------+---------------------+
| id   | name                             | proficiency  | years_of_experience |
+------+----------------------------------+--------------+---------------------+
|   19 | Coding Interview Preparation     | BEGINNER     |                   1 |
| 1360 | MySQL Performance Tuning         | ADVANCED     |                   2 |
|   17 | Python Backend & Flask           | INTERMEDIATE |                   2 |
|   18 | Relational Database Design & SQL | BEGINNER     |                   1 |
+------+----------------------------------+--------------+---------------------+
-- after Figure 4.15 (UPDATE branch): same row 1360, now EXPERT / 3 years, still 4 rows
+------+----------------------------------+--------------+---------------------+
| id   | name                             | proficiency  | years_of_experience |
+------+----------------------------------+--------------+---------------------+
|   19 | Coding Interview Preparation     | BEGINNER     |                   1 |
| 1360 | MySQL Performance Tuning         | EXPERT       |                   3 |
|   17 | Python Backend & Flask           | INTERMEDIATE |                   2 |
|   18 | Relational Database Design & SQL | BEGINNER     |                   1 |
+------+----------------------------------+--------------+---------------------+
-- after Figure 4.17 (remove): row 1360 deleted
+----+----------------------------------+--------------+---------------------+
| id | name                             | proficiency  | years_of_experience |
+----+----------------------------------+--------------+---------------------+
| 19 | Coding Interview Preparation     | BEGINNER     |                   1 |
| 17 | Python Backend & Flask           | INTERMEDIATE |                   2 |
| 18 | Relational Database Design & SQL | BEGINNER     |                   1 |
+----+----------------------------------+--------------+---------------------+`,
    },
    {
      kind: "code",
      fontSize: 7.0,
      text: `-- Constraint verification on MySQL 8.0 (mysql --force ... < sql/05_constraint_tests_skills.sql):
T1: ERROR 1062 (23000) at line 18: Duplicate entry 'Python Backend & Flask' for key 'skills.name'
T2: ERROR 1048 (23000) at line 23: Column 'name' cannot be null
T3: ERROR 1062 (23000) at line 28: Duplicate entry '2-1' for key 'user_skills.uq_user_skill'
T4: ERROR 3819 (HY000) at line 33: Check constraint 'chk_years_exp' is violated.
T5: ERROR 1265 (01000) at line 38: Data truncated for column 'proficiency' at row 1
T6: ERROR 1452 (23000) at line 43: Cannot add or update a child row: a foreign key constraint fails (\`mentor_platform\`.\`user_skills\`, CONSTRAINT \`fk_user_skills_user\` FOREIGN KEY (\`user_id\`) REFERENCES \`users\` (\`id\`) ON DELETE CASCADE)
T7: ERROR 1452 (23000) at line 48: Cannot add or update a child row: a foreign key constraint fails (\`mentor_platform\`.\`user_skills\`, CONSTRAINT \`fk_user_skills_skill\` FOREIGN KEY (\`skill_id\`) REFERENCES \`skills\` (\`id\`) ON DELETE CASCADE)
T8: assigned before skill delete = 1, after = 0 (ON DELETE CASCADE)
leftover test rows = 0

$ pytest tests/test_skills.py tests/test_mentor_search.py -q
31 passed in 1.32s   (full suite: py -m pytest -q -> 127 passed in 11.11s)`,
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.3 CQ-02: Mentor Recommendation Engine & FR-06 Multi-Skill Search — Denils Mahmuti",
    },
    {
      kind: "paragraph",
      text: "Route / Source: GET /skills/recommendations?category= (mentor_recommendations() in app/blueprints/skills/routes.py, @role_required('MENTEE'); template reviews/recommendations.html; same query in sql/03_complex_queries.sql). Purpose (FR-06): rank the mentors who are the best fit for the signed-in mentee. Logic: (1) JOIN users → user_skills → skills keeps only mentor skill rows; (2) the nested subquery us.skill_id IN (SELECT skill_id FROM user_skills WHERE user_id = mentee) keeps only skills the mentee also has; (3) the optional category parameter restricts matching to one skill category ('' means all); (4) m.id NOT IN (... GROUP BY mentor_id HAVING COUNT(*) >= 5) removes mentors who already have 5 ACTIVE mentees, the Milestone 1 capacity rule; (5) a derived table pre-aggregates each mentor's average review rating, so the review join cannot multiply rows; (6) GROUP BY mentor computes matched_skills_count (COUNT DISTINCT), avg_skill_score (CASE maps EXPERT..BEGINNER to 4..1) and the number of active mentees; (7) the result is ordered by shared skills, then proficiency, then rating. All three inputs are bound with %s.",
    },
    {
      kind: "code",
      fontSize: 7.4,
      text: `SELECT m.id AS mentor_id, CONCAT(m.first_name, ' ', m.last_name) AS mentor_name,
       m.current_title, m.organization,
       COUNT(DISTINCT us.skill_id) AS matched_skills_count,
       ROUND(AVG(CASE WHEN us.proficiency = 'EXPERT' THEN 4 WHEN us.proficiency = 'ADVANCED' THEN 3
                      WHEN us.proficiency = 'INTERMEDIATE' THEN 2 ELSE 1 END), 2) AS avg_skill_score,
       COALESCE(r.avg_rating, 0.0) AS mentor_rating,
       COUNT(DISTINCT rel.id) AS active_mentees_count
FROM users m
JOIN user_skills us ON m.id = us.user_id
JOIN skills s       ON us.skill_id = s.id
LEFT JOIN (SELECT reviewee_id, ROUND(AVG(rating), 2) AS avg_rating
           FROM reviews_and_ratings GROUP BY reviewee_id) r ON m.id = r.reviewee_id
LEFT JOIN mentorship_relations rel ON m.id = rel.mentor_id AND rel.status = 'ACTIVE'
WHERE m.role = 'MENTOR'
  AND (%s = '' OR s.category = %s)                                        -- optional category
  AND us.skill_id IN (SELECT skill_id FROM user_skills WHERE user_id = %s) -- mentee's skills
  AND m.id NOT IN (SELECT mentor_id FROM mentorship_relations WHERE status = 'ACTIVE'
                   GROUP BY mentor_id HAVING COUNT(*) >= 5)               -- capacity rule
GROUP BY m.id, m.first_name, m.last_name, m.current_title, m.organization, r.avg_rating
HAVING matched_skills_count >= 1
ORDER BY matched_skills_count DESC, avg_skill_score DESC, mentor_rating DESC;`,
    },
    {
      kind: "code",
      fontSize: 6.9,
      text: `-- Live MySQL 8.0 output, input: mentee_id = 6 (Ali Yilmaz: Python Backend & Flask, Relational Database Design & SQL,
-- Coding Interview Preparation), category = '' (all categories), top 8 rows:
+-----------+------------------+----------------+-----------------+---------------+----------------+
| mentor_id | mentor_name      | matched_skills | avg_skill_score | mentor_rating | active_mentees |
+-----------+------------------+----------------+-----------------+---------------+----------------+
|         2 | Ahmet Demir      |              3 |            3.67 |          5.00 |              1 |
|        94 | Fehmiye Eraslan  |              2 |            4.00 |          4.67 |              2 |
|        25 | Jessica Dudley   |              2 |            4.00 |          4.00 |              2 |
|         4 | Mehmet Oz        |              1 |            4.00 |          5.00 |              1 |
|        97 | Dana Aksu        |              1 |            4.00 |          4.67 |              0 |
|        26 | Boynak Karadeniz |              1 |            4.00 |          4.33 |              1 |
|        48 | Ezgin Romero     |              1 |            4.00 |          4.33 |              2 |
|        81 | Beth Harvey      |              1 |            4.00 |          4.33 |              1 |
+-----------+------------------+----------------+-----------------+---------------+----------------+

-- Same mentee, category = 'Programming' (only the shared Programming skill counts):
+-----------+----------------+----------------+-----------------+---------------+----------------+
| mentor_id | mentor_name    | matched_skills | avg_skill_score | mentor_rating | active_mentees |
+-----------+----------------+----------------+-----------------+---------------+----------------+
|         2 | Ahmet Demir    |              1 |            4.00 |          5.00 |              1 |
|        97 | Dana Aksu      |              1 |            4.00 |          4.67 |              0 |
|        48 | Ezgin Romero   |              1 |            4.00 |          4.33 |              2 |
|        25 | Jessica Dudley |              1 |            4.00 |          4.00 |              2 |
|         3 | Selin Kaya     |              1 |            3.00 |          5.00 |              1 |
|        88 | Natasha Arslan |              1 |            3.00 |          4.67 |              2 |
|        66 | Şazime Nunez   |              1 |            3.00 |          3.67 |              1 |
+-----------+----------------+----------------+-----------------+---------------+----------------+`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/c1_cq02_all.png",
      widthInches: 6.1,
      caption:
        "Figure 4.18 (Denils): GET /skills/recommendations — CQ-02 for Ali Yilmaz, all categories: mentors sharing the most skills come first, with average proficiency, rating and capacity.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/c2_cq02_programming.png",
      widthInches: 6.1,
      caption:
        "Figure 4.19 (Denils): GET /skills/recommendations?category=Programming — CQ-02 restricted to one skill category.",
    },
    {
      kind: "paragraph",
      text: "FR-06 mentor search: GET /mentors (browse_mentors() in app/blueprints/applications/routes.py, public). The base query lists mentors with a derived table of average ratings and their active mentee count. When any skill filter is given, the route adds JOIN user_skills and JOIN skills, and every filter is added as a parameterized condition on the same user_skills row: skill_id, category and a minimum proficiency compared with FIELD(us.proficiency, 'BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT') >= level (1–4). So 'Databases, at least ADVANCED' means one Databases skill at ADVANCED or EXPERT, not one skill of each kind. An unknown proficiency value is ignored and never reaches SQL; GROUP BY keeps each mentor once even if several skill rows match. Note on the data: every Faker mentor has at least one EXPERT skill, so the proficiency filter shows its effect when combined with a skill or category, as below.",
    },
    {
      kind: "code",
      fontSize: 7.4,
      text: `-- FR-06 (GET /mentors?skill_id=&category=&min_proficiency=&q=), as built by browse_mentors()
SELECT m.id, m.first_name, m.last_name, m.current_title, m.organization, m.bio,
       COALESCE(r.avg_rating, 0.0) AS avg_rating, COALESCE(r.total_reviews, 0) AS total_reviews,
       COUNT(DISTINCT rel.id) AS active_mentees
FROM users m
LEFT JOIN (SELECT reviewee_id, ROUND(AVG(rating), 2) AS avg_rating, COUNT(id) AS total_reviews
           FROM reviews_and_ratings GROUP BY reviewee_id) r ON m.id = r.reviewee_id
LEFT JOIN mentorship_relations rel ON m.id = rel.mentor_id AND rel.status = 'ACTIVE'
JOIN user_skills us ON m.id = us.user_id JOIN skills s ON us.skill_id = s.id   -- only with a skill filter
WHERE m.role = 'MENTOR'
  AND us.skill_id = %s                                                        -- if skill_id given
  AND s.category = %s                                                         -- if category given
  AND FIELD(us.proficiency, 'BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT') >= %s   -- if level given
GROUP BY m.id, m.first_name, m.last_name, m.current_title, m.organization, m.bio, r.avg_rating, r.total_reviews
ORDER BY avg_rating DESC, m.first_name ASC;`,
    },
    {
      kind: "code",
      fontSize: 7.0,
      text: `-- Live MySQL 8.0 output: mentors per filter (skill 62 = Secure Code Review)
+-------------+--------------------+-----------------+
| all_mentors | skill_62_any_level | skill_62_expert |
+-------------+--------------------+-----------------+
|          78 |                 17 |               9 |
+-------------+--------------------+-----------------+

-- /mentors?skill_id=62&min_proficiency=EXPERT
+----+--------------------+--------------+------------+---------------+----------------+
| id | mentor_name        | organization | avg_rating | total_reviews | active_mentees |
+----+--------------------+--------------+------------+---------------+----------------+
| 54 | Berkal Anderson    | Siemens      |       5.00 |             1 |              1 |
| 49 | Monica Karadeniz   | Google       |       4.67 |             3 |              4 |
| 30 | Ruhide Aksu        | Insider      |       4.50 |             2 |              2 |
| 74 | Tricia İhsanoğlu   | Aselsan      |       4.00 |             3 |              2 |
| 44 | Gülsalın Durmuş    | Getir        |       3.75 |             4 |              3 |
| 66 | Şazime Nunez       | Google       |       3.67 |             3 |              1 |
| 83 | Kösemen Yüksel     | Google       |       3.00 |             2 |              1 |
| 79 | Brian York         | Aselsan      |       2.33 |             3 |              1 |
| 40 | Yilmaz Osborn      | Google       |       0.00 |             0 |              0 |
+----+--------------------+--------------+------------+---------------+----------------+`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/denils/c3_fr06_mentors.png",
      widthInches: 6.1,
      caption:
        "Figure 4.20 (Denils): GET /mentors?skill_id=62&min_proficiency=EXPERT — FR-06 combined filters: only the Secure Code Review mentors at EXPERT level are listed.",
    },
  ],

  challenges: [
    {
      challenge: "Deprecated UPSERT syntax in MySQL 8.0 (user_skills)",
      solution:
        "Replaced ON DUPLICATE KEY UPDATE proficiency = VALUES(proficiency) with the MySQL 8.0 row-alias form INSERT ... VALUES (...) AS incoming ON DUPLICATE KEY UPDATE proficiency = incoming.proficiency (PR #35).",
      result:
        "No more warning 1287; one statement still inserts a new skill or updates the existing (user_id, skill_id) row.",
    },
    {
      challenge: "ON DELETE CASCADE could silently wipe user endorsements when a skill is deleted",
      solution:
        "admin_delete_skill() locks the skill row (SELECT ... FOR UPDATE), counts its user_skills rows and deletes only when the count is 0; the UI also disables Delete for assigned skills.",
      result:
        "Assigned skills can never be deleted by the application; the CASCADE remains only as the database-level rule (verified by constraint test T8).",
    },
    {
      challenge: "Combining skill, category and proficiency filters correctly (FR-06)",
      solution:
        "All filters are applied to the same joined user_skills row, with FIELD() turning the proficiency ENUM into an ordered level; GROUP BY returns each mentor once.",
      result:
        "'Category X at level Y' returns mentors with one skill meeting both conditions; unknown filter values are ignored, never put into SQL.",
    },
    {
      challenge: "Collation mismatch when running the SQL files from the MySQL client on Windows",
      solution:
        "The tables use utf8mb4_unicode_ci, but a utf8mb4 client session on MySQL 8.0 defaults to utf8mb4_0900_ai_ci, so comparing a session variable such as @category with s.category failed with error 1267 (Illegal mix of collations). The evidence script starts with SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci.",
      result:
        "CQ-02 and the FR-06 queries run unchanged from the command line; the Flask routes were never affected because app/db.py opens its connection pool with collation='utf8mb4_unicode_ci'.",
    },
  ],

  contribution: {
    memberAndId: "Denils Mahmuti\n150230984",
    github: "denilsmahmuti",
    tablesAndFrs: "skills, user_skills\nFR-04, FR-05, FR-06, NFR-03\nCQ-02",
    implementedWork:
      "Skills catalog CRUD with search/category filter and row-locked delete that refuses assigned skills; user_skills MySQL 8.0 row-alias UPSERT and owner-scoped remove; CQ-02 recommendation engine with category filter; FR-06 skill/category/minimum-proficiency mentor search (PR #4, #16, #25, #35, #44); sql/05_constraint_tests_skills.sql; tests/test_skills.py and tests/test_mentor_search.py.",
  },
};
