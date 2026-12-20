import type { MemberReportModule } from "../types.ts";

/**
 * Ravan Seyfullayev (@rseyfullayev) — Issue #50
 * Owned tables: users, notifications | FR-01, FR-02, FR-03, NFR-01, NFR-02 | CQ-01 | Section 5.5 Auth & RBAC
 *
 * HOW TO COMPLETE YOUR PART:
 * 1. Drop your screenshots (including BOTH allowed & denied access!) into `docs/report_m4/assets/ravan/`
 * 2. Replace the `{ kind: "todo", ... }` blocks below with `{ kind: "paragraph" | "code" | "image", ... }`
 * 3. Verify locally via `node docs/report_m4/build.ts`
 */
export const ravan: MemberReportModule = {
  id: "ravan",
  displayName: "Ravan Seyfullayev",
  github: "rseyfullayev",
  issueNumber: 50,

  normalizationFds: [
    {
      relation: "users",
      candidateKeys: "{id}, {email}\n(Prime: id, email)",
      functionalDependencies:
        "id → email, password_hash, first_name, last_name, role, bio, current_title, organization, created_at;\nemail → id, password_hash, first_name, last_name, role, bio, current_title, organization, created_at",
    },
    {
      relation: "notifications",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies: "id → user_id, title, message, is_read, created_at",
    },
  ],

  normalForms: [
    {
      relation: "users",
      normalForm: "BCNF",
      justification:
        "1NF: full_name decomposed into atomic first_name/last_name; all other columns scalar. 2NF/3NF/BCNF: single-attribute candidate keys {id} and {email}; every non-trivial FD has {id} or {email} (a superkey) as determinant. No non-key attribute (e.g., organization → current_title) determines another.",
    },
    {
      relation: "notifications",
      normalForm: "BCNF",
      justification:
        "1NF: all attributes atomic. 2NF/3NF/BCNF: sole candidate key {id} is single-attribute (no partial dependencies possible) and no transitive dependencies exist among (user_id, title, message, is_read, created_at).",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.3 Users, Admin & Notifications CRUD (FR-01, FR-02, FR-03) — Ravan Seyfullayev",
    },
    {
      kind: "todo",
      owner: "@rseyfullayev",
      issue: 50,
      text: "Replace this block with actual raw SQL, Flask references (auth/routes.py, profile/routes.py, admin/routes.py), MySQL constraint outputs (05_constraint_tests_users_notifications.sql), validation/error handling, and labeled screenshots from docs/report_m4/assets/ravan/.",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.2 CQ-01: Personal Dashboard Summary & Activity Monitor — Ravan Seyfullayev",
    },
    {
      kind: "todo",
      owner: "@rseyfullayev",
      issue: 50,
      text: "Replace this block with CQ-01 SQL (4 correlated scalar subqueries + DATE_ADD), live MySQL 8.0 tabular output, route reference (/dashboard), and screenshot from docs/report_m4/assets/ravan/.",
    },
  ],

  authAndRbac: [
    {
      kind: "paragraph",
      text: "Authentication and role-based access control (RBAC) are implemented in app/auth_util.py and app/blueprints/auth/routes.py without external auth ORMs. Passwords are hashed using Werkzeug scrypt (generate_password_hash / check_password_hash). On login, session.clear() prevents session fixation before storing user_id, role, and user_name in Flask's signed HttpOnly/SameSite=Lax session cookie. Protected routes enforce @login_required (redirecting unauthenticated guests to /auth/login) and @role_required('MENTEE' | 'MENTOR' | 'ADMIN') (redirecting unauthorized roles to /dashboard with a danger flash), complemented by object-level SQL ownership checks (e.g., WHERE id = %s AND mentee_id = %s) and admin self-demotion / self-delete guards.",
    },
    {
      kind: "todo",
      owner: "@rseyfullayev",
      issue: 50,
      text: "Add actual app/auth_util.py & auth/routes.py code snippets plus labeled live screenshots from docs/report_m4/assets/ravan/ proving BOTH allowed access (register/login/admin panel) AND denied/unauthorized access (guest → /dashboard redirected to login; mentee → /admin/ rejected with danger flash; admin self-demotion blocked).",
    },
  ],

  challenges: [
    {
      challenge: "Graceful Admin User Deletion & Self-Demotion Safeguards",
      solution:
        "Guarded /admin/users/<id>/role against admin self-demotion and wrapped /admin/users/<id>/delete in MySQLIntegrityError handling for mentorship_relations ON DELETE RESTRICT (PR #45).",
      result:
        "Admins cannot lock themselves out, and attempting to delete users with mentorship history returns clean UI feedback instead of HTTP 500.",
    },
  ],

  contribution: {
    memberAndId: "Ravan Seyfullayev\n150240928",
    github: "rseyfullayev",
    tablesAndFrs: "users, notifications\nFR-01, FR-02, FR-03, NFR-01, NFR-02",
    implementedWork:
      "Registration, login, scrypt hashing, session RBAC decorators, profile edit validation, admin user role/delete with self-demotion guard (PR #45), notifications CRUD, CQ-01 personal dashboard summary, Section 5.5 auth/RBAC evidence, constraint & route tests.",
  },
};
