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
      text: "Requirements Fulfillment Summary: All 15 Functional Requirements (FR-01 through FR-15), all 6 Non-Functional Requirements (NFR-01 through NFR-06), and all 5 Complex Analytical Queries (CQ-01 through CQ-05) are implemented and verified against live MySQL 8.0.46 with 121 passing automated pytest tests and 0 violations across all 13 data-consistency checks (C1–C13). Honest scope notes: (a) Werkzeug scrypt password hashing replaced bcrypt to avoid extra native C-extension build issues while maintaining salted cryptographic hashing (VARCHAR(255)); (b) meeting records under FR-13 use enforced cancellation with mandatory reason (chk_cancel_reason) and ON DELETE CASCADE via mentorship relations rather than standalone hard deletion to preserve scheduling audit history (update if #53 adds standalone delete).",
    },
    {
      kind: "todo",
      owner: "@gaffar-dulkadir",
      issue: 49,
      text: "Review and finalize Section 2.1 overview text (then delete this todo block before Ninova submission).",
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
      kind: "todo",
      owner: "@gaffar-dulkadir",
      issue: 49,
      text: "Replace this block with actual raw SQL, Flask code references (app/blueprints/relations/routes.py & schedule/routes.py), MySQL constraint outputs (05_constraint_tests_relations_availability.sql including PR #46 T3/T8/T9/T10), and labeled screenshots from docs/report_m4/assets/gaffar/.",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.4 CQ-04: Mentor Weekly Utilization & Availability Analysis — Gaffar Dulkadir",
    },
    {
      kind: "todo",
      owner: "@gaffar-dulkadir",
      issue: 49,
      text: "Replace this block with CQ-04 SQL (2 derived tables avoiding fan-out, TIMEDIFF, TIME_TO_SEC, NULLIF), live MySQL 8.0 tabular output, route references (/availability, /availability/utilization), and screenshots from docs/report_m4/assets/gaffar/.",
    },
  ],

  dataPopulationIntro: [
    {
      kind: "paragraph",
      text: "Data is populated in two deterministic, FK-safe tiers: (1) sql/02_seed_data.sql inserts 10 curated demo accounts, baseline skills, goals, applications, relationships, availability, meetings, notes, and reviews; (2) seed_faker.py uses Python Faker with parameterized raw SQL to generate realistic multi-month mentorship activity across all 11 tables (totaling 5,572 rows verified on MySQL 8.0.46). Parents are always inserted before children (users → skills → user_skills & mentor_availability → mentorship_goals → mentorship_applications → mentorship_relations → meetings → meeting_notes & reviews_and_ratings → notifications), and sql/04_data_consistency_checks.sql verifies 0 violations across all 13 business-rule invariants (C1–C13).",
    },
    {
      kind: "code",
      fontSize: 7.3,
      text: `$ mysql -u root mentor_platform < sql/04_data_consistency_checks.sql
+-------------------------------------------------+------------+
| rule_checked                                    | violations |
+-------------------------------------------------+------------+
| C1 relation without matching accepted application| 0          |
| C2 mentors above 5 active mentees               | 0          |
| C3 duplicate open applications                  | 0          |
| C4 application decision timestamps              | 0          |
| C5 relation roles (mentee/mentor)               | 0          |
| C6 application goal owned by another mentee     | 0          |
| C7 meetings outside mentorship dates            | 0          |
| C8 overlapping meetings for one mentor          | 0          |
| C9 meetings outside mentor availability         | 0          |
| C10 finished meetings dated in the future       | 0          |
| C11 reviews by non-participants                 | 0          |
| C12 notes by non-participants                   | 0          |
| C13 availability/goals owned by wrong role      | 0          |
+-------------------------------------------------+------------+`,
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
    { table: "meetings", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "782", notes: "Step 8; inside mentorship dates (C7=0), no overlaps (C8=0), inside availability (C9=0), status/time valid (C10=0)" },
    { table: "meeting_notes", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "433", notes: "Step 9; authored only by meeting participants (C12 = 0)" },
    { table: "reviews_and_ratings", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "317", notes: "Step 10; 1–5 stars, unique per party, participants only (C11 = 0)" },
    { table: "notifications", sourceMethod: "sql/02_seed_data.sql + seed_faker.py", actualRows: "1175", notes: "Step 11; generated alongside applications, decisions, meetings & reviews" },
    { table: "TOTAL (11 tables)", sourceMethod: "Reproducible via 01_schema + 02_seed + seed_faker.py", actualRows: "5,572", notes: "All 13 consistency invariants C1–C13 = 0 violations" },
  ],

  challenges: [
    {
      challenge: "Keeping Denormalized mentorship_relations.(mentee_id, mentor_id) Consistent",
      solution:
        "Retained indexed mentee_id/mentor_id FKs for fast reads (Option B) and added 3 MySQL triggers (trg_relations_parties_insert/update, trg_applications_parties_update; PR #46).",
      result:
        "Preserves query performance while making application–relation party mismatch impossible at the DBMS level.",
    },
  ],

  contribution: {
    memberAndId: "Gaffar Dulkadir\n150210306 (Team Leader)",
    github: "gaffar-dulkadir",
    tablesAndFrs: "mentorship_relations, mentor_availability\nFR-10, FR-11, NFR-05",
    implementedWork:
      "Mentorship lifecycle state machine & admin CASCADE delete (PR #26), recurring weekly availability CRUD/toggle, CQ-04 utilization analytics, PR #46 party-sync triggers (trg_relations_parties_*, trg_applications_parties_update), constraint & integration tests, final report compilation & Ninova submission.",
  },
};
