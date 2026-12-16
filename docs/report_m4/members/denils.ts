import type { MemberReportModule } from "../types.ts";

/**
 * Denils Mahmuti (@denilsmahmuti) — Issue #51
 * Owned tables: skills, user_skills | FR-04, FR-05, FR-06, NFR-03 | CQ-02
 *
 * HOW TO COMPLETE YOUR PART:
 * 1. Drop your screenshots in `docs/report_m4/assets/denils/`
 * 2. Replace the `{ kind: "todo", ... }` blocks below with `{ kind: "paragraph" | "code" | "image", ... }`
 * 3. Verify locally via `node docs/report_m4/build.ts`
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
        "id → name, category, description;\nname → id, category, description",
    },
    {
      relation: "user_skills",
      candidateKeys: "{id}, {user_id, skill_id}\n(Prime: id, user_id, skill_id)",
      functionalDependencies:
        "id → user_id, skill_id, proficiency, years_of_experience;\n(user_id, skill_id) → id, proficiency, years_of_experience",
    },
  ],

  normalForms: [
    {
      relation: "skills",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values. 2NF/3NF/BCNF: candidate keys {id} and {name} are single-attribute; category does not determine description or name, so every determinant is a superkey.",
    },
    {
      relation: "user_skills",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values. 2NF: proficiency and years_of_experience depend on the full composite candidate key (user_id, skill_id), not on user_id or skill_id alone. 3NF/BCNF: every non-trivial determinant ({id} or {user_id, skill_id}) is a superkey.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.4 Skills Catalog & User Skills CRUD (FR-04, FR-05, FR-06) — Denils Mahmuti",
    },
    {
      kind: "todo",
      owner: "@denilsmahmuti",
      issue: 51,
      text: "Replace this block with actual raw SQL, Flask references (app/blueprints/skills/routes.py & browse_mentors), MySQL 8.0 row-alias UPSERT, FOR UPDATE assigned-skill delete guard, 05_constraint_tests_skills.sql output, and labeled screenshots from docs/report_m4/assets/denils/.",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.3 CQ-02: Mentor Recommendation Engine & FR-06 Multi-Skill Search — Denils Mahmuti",
    },
    {
      kind: "todo",
      owner: "@denilsmahmuti",
      issue: 51,
      text: "Replace this block with CQ-02 & FR-06 SQL, explanation (CASE proficiency weights, IN / NOT IN capacity filter, FIELD() same-row filter), live MySQL 8.0 tabular outputs (unfiltered + category-filtered), and screenshots from docs/report_m4/assets/denils/.",
    },
  ],

  challenges: [
    {
      challenge: "MySQL 8.0 UPSERT Deprecation & Unintended CASCADE Loss on Skill Delete",
      solution:
        "Migrated user_skills UPSERT to MySQL 8.0 row-alias syntax (AS new_us) and guarded admin_delete_skill() with SELECT ... FOR UPDATE checking assigned user_skills before DELETE (PR #35).",
      result:
        "Eliminates MySQL 8.0 deprecation warnings and prevents accidental cascading wipe of user skill endorsements.",
    },
  ],

  contribution: {
    memberAndId: "Denils Mahmuti\n150230984",
    github: "denilsmahmuti",
    tablesAndFrs: "skills, user_skills\nFR-04, FR-05, FR-06, NFR-03",
    implementedWork:
      "Skills catalog CRUD (create/edit/row-locked delete refusing assigned skills), user_skills MySQL 8.0 row-alias UPSERT/remove, CQ-02 recommendation engine with category filter, FR-06 multi-criteria mentor search (PR #4, #16, #25, #35, #44), constraint & unit tests.",
  },
};
