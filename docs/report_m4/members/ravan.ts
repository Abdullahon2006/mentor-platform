import type { MemberReportModule } from "../types.ts";

/**
 * Ravan Seyfullayev (@rseyfullayev) — Issue #50
 * Owned tables: users, notifications | FR-01, FR-02, FR-03, NFR-01, NFR-02 | CQ-01 | Section 5.5 Auth & RBAC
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
        "1NF: first_name and last_name are separate atomic values and every remaining column stores one scalar value. 2NF: each candidate key is a single attribute, so no partial dependency is possible. 3NF/BCNF: the non-trivial business-rule dependencies are id → all other user attributes and email → all other user attributes; both determinants are candidate keys because id is primary and email is UNIQUE. No non-key attribute determines another non-key attribute.",
    },
    {
      relation: "notifications",
      normalForm: "BCNF",
      justification:
        "1NF: user_id, title, message, is_read, and created_at are atomic. 2NF: the sole candidate key {id} is single-attribute, so no partial dependency exists. 3NF/BCNF: the business rule is id → user_id, title, message, is_read, created_at; no other non-trivial functional dependency is imposed among non-key attributes, so every determinant is a superkey.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.3 Users, Admin & Notifications CRUD (FR-01, FR-02, FR-03) — Ravan Seyfullayev",
    },
    {
      kind: "paragraph",
      text: "Implementation: app/blueprints/auth/routes.py (register(), login()), app/blueprints/profile/routes.py (dashboard(), edit_profile(), notification routes), and app/blueprints/admin/routes.py (index(), change_user_role(), delete_user()). Registration trims and lowercases email, requires email/password/first/last name, restricts self-selected roles to MENTEE or MENTOR, checks for an existing email, and relies on the users.email UNIQUE key as the final duplicate guard. Edit Profile trims names and rejects either blank name before UPDATE. Notification read/update/delete statements are scoped by both notification id and the authenticated user id. Admin role changes accept only MENTEE, MENTOR, or ADMIN; self-demotion is blocked by a danger flash. The admin UI disables the current admin's Delete button; the delete route also blocks a direct self-delete POST with a danger flash. User deletion catches MySQLIntegrityError when mentorship history is protected by FK RESTRICT. Registration creates a welcome notification; application decisions, relationship changes, meetings, and reviews also create system notifications.",
    },
    {
      kind: "code",
      fontSize: 7.4,
      text: `-- CREATE user (POST /auth/register; email normalized and fields validated first)
SELECT id FROM users WHERE email = %s; -- duplicate check; email UNIQUE is final guard
INSERT INTO users (email, password_hash, first_name, last_name, role, current_title, organization, bio)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s);

-- CREATE welcome notification (registration; other event routes use the same INSERT)
INSERT INTO notifications (user_id, title, message) VALUES (%s, %s, %s);

-- READ user/profile and dashboard notifications
SELECT id, email, first_name, last_name, role, bio, current_title, organization, created_at
FROM users WHERE id = %s;
SELECT id, email, first_name, last_name, role, current_title, organization, created_at
FROM users ORDER BY created_at DESC LIMIT 15; -- Admin user list
SELECT id, title, message, is_read, created_at FROM notifications
WHERE user_id = %s ORDER BY created_at DESC LIMIT 5;

-- UPDATE profile (POST /profile/edit; blank first/last names rejected before SQL)
UPDATE users SET first_name = %s, last_name = %s, current_title = %s,
  organization = %s, bio = %s WHERE id = %s;

-- UPDATE notification state; read-all is similarly restricted to user_id = %s
UPDATE notifications SET is_read = TRUE WHERE id = %s AND user_id = %s;
UPDATE notifications SET is_read = TRUE WHERE user_id = %s AND is_read = FALSE;

-- DELETE notification (POST /notifications/<id>/delete)
DELETE FROM notifications WHERE id = %s AND user_id = %s;

-- UPDATE role / DELETE user (POST /admin/users/<id>/role and /delete)
UPDATE users SET role = %s WHERE id = %s;
DELETE FROM users WHERE id = %s; -- fk_relations_* ON DELETE RESTRICT may reject this`,
    },
    {
      kind: "paragraph",
      text: "Previously saved MySQL 8.0.46 constraint output (docs/evidence/issue30_users_notifications_mysql.txt, from Issue #30): T1 duplicate users.email produced ERROR 1062 (23000), demonstrating UNIQUE enforcement. T2 invalid role produced ERROR 1265 (01000), demonstrating the role ENUM. T3 deleted a test user and its notification count changed from 1 to 0 through fk_notifications_user ON DELETE CASCADE. T4 attempted a notification for the deleted user and produced ERROR 1452 (23000), demonstrating the notification foreign key. The script uses a transaction and rolls back test data. This is prior evidence, not the required M4 rerun. Admin self-demotion/self-delete guards and FK RESTRICT feedback are implemented in admin/routes.py. User deletion is restricted by fk_relations_mentee and fk_relations_mentor while mentorship history exists; delete_user() catches MySQLIntegrityError and flashes a user-facing message.",
    },
    {
      kind: "paragraph",
      text: "Fresh M4 constraint rerun on 2026-12-20 against MySQL 8.0.46 in the existing Docker container. The host does not have the mysql CLI, so the repository script was piped into the container's mysql client with `docker exec -i mentor-platform-issue30-db mysql --force -uroot < sql/05_constraint_tests_users_notifications.sql`. The script's transaction rolled back the temporary test rows. T1 rejected the duplicate email (1062), T2 rejected the invalid role (1265), T3 confirmed notifications cascaded from 1 to 0 after user deletion, and T4 rejected an orphan notification (1452).",
    },
    {
      kind: "code",
      fontSize: 7.2,
      text: `$ docker exec -i mentor-platform-issue30-db mysql --force -uroot < sql/05_constraint_tests_users_notifications.sql
ERROR 1062 (23000) at line 13: Duplicate entry 'a3679444-fc6f-11f1-9d7d-52678c7cac70@example.test' for key 'users.email'
ERROR 1265 (01000) at line 17: Data truncated for column 'role' at row 1
ERROR 1452 (23000) at line 28: Cannot add or update a child row: a foreign key constraint fails (\`mentor_platform\`.\`notifications\`, CONSTRAINT \`fk_notifications_user\` FOREIGN KEY (\`user_id\`) REFERENCES \`users\` (\`id\`) ON DELETE CASCADE)
notifications_before_delete
1
notifications_after_delete
0`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/registration.png",
      widthInches: 5.9,
      caption: "Figure 4.5 (Ravan): Registration form for FR-01, including account role and profile fields.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/profile_edit.png",
      widthInches: 5.9,
      caption: "Figure 4.6 (Ravan): Edit Profile UI for FR-02; the route rejects empty first or last names before issuing the parameterized UPDATE.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/admin_panel.png",
      widthInches: 5.9,
      caption: "Figure 4.7 (Ravan): Admin users panel for authorized user reads and role/delete controls (FR-03).",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.2 CQ-01: Personal Dashboard Summary & Activity Monitor — Ravan Seyfullayev",
    },
    {
      kind: "paragraph",
      text: "Route/source: GET /dashboard in app/blueprints/profile/routes.py (dashboard(), lines 12–210; CQ-01 SQL is defined on lines 18–61). The current user row is the outer relation; four correlated scalar subqueries calculate unread notifications, pending applications involving that user, active mentorships involving that user, and scheduled meetings in the next seven days. The meetings subquery joins mentorship_relations so sessions are counted for either role. Parameterization with WHERE u.id = %s scopes the summary to the signed-in account. The query was executed against MySQL 8.0.46 with user_id = 6 (Ali Yilmaz).",
    },
    {
      kind: "code",
      fontSize: 7.1,
      text: `SELECT u.id AS user_id,
       CONCAT(u.first_name, ' ', u.last_name) AS full_name,
       u.email, u.role,
       (SELECT COUNT(*) FROM notifications n
        WHERE n.user_id = u.id AND n.is_read = FALSE)
          AS unread_notifications_count,
       (SELECT COUNT(*) FROM mentorship_applications ma
        WHERE (ma.mentee_id = u.id OR ma.mentor_id = u.id)
          AND ma.status = 'PENDING')
          AS pending_applications_count,
       (SELECT COUNT(*) FROM mentorship_relations mr
        WHERE (mr.mentee_id = u.id OR mr.mentor_id = u.id)
          AND mr.status = 'ACTIVE')
          AS active_mentorships_count,
       (SELECT COUNT(*) FROM meetings m
        JOIN mentorship_relations rel ON m.relation_id = rel.id
        WHERE (rel.mentee_id = u.id OR rel.mentor_id = u.id)
          AND m.status = 'SCHEDULED'
        AND m.scheduled_start >= NOW()
        AND m.scheduled_start <= DATE_ADD(NOW(), INTERVAL 7 DAY))
          AS upcoming_meetings_next_7_days
FROM users u
WHERE u.id = %s;`,
    },
    {
      kind: "code",
      fontSize: 7.2,
      text: `user_id  full_name  email                 role    unread_notifications_count  pending_applications_count  active_mentorships_count  upcoming_meetings_next_7_days
6        Ali Yilmaz  ali.yilmaz@itu.edu.tr MENTEE  1                           0                           1                         0`,
    },
    {
      kind: "paragraph",
      text: "Live MySQL output above is from the exact parameterized CQ-01 query in this section with user_id bound to 6. It is the database result, separate from Figure 4.8's dashboard UI evidence.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/dashboard_notifications_cq01.png",
      widthInches: 6.1,
      caption: "Figure 4.8 (Ravan): Mentee dashboard showing all four CQ-01 counters, active mentorship, profile skills, and notification controls.",
    },
  ],

  authAndRbac: [
    {
      kind: "paragraph",
      text: "Authentication uses parameterized raw SQL and Werkzeug password helpers (app/auth_util.py). Registration stores generate_password_hash(password), which uses Werkzeug's scrypt method by default; login calls check_password_hash rather than comparing plaintext. After successful verification, login clears the session before storing user_id, role, and user_name. Flask signs its session cookie with SECRET_KEY. config.py explicitly sets SESSION_COOKIE_HTTPONLY=True and SESSION_COOKIE_SAMESITE='Lax'; SESSION_COOKIE_SECURE is environment-controlled and remains false for local HTTP development. Access control has four states: Guest (no user_id in session), MENTEE, MENTOR, and ADMIN. @login_required redirects guests to /auth/login with a warning flash. @role_required checks the current database role and redirects an authenticated user outside the allowed role set to /dashboard with a danger flash. Object-level checks bind mutations to the authenticated owner (for example, notification WHERE user_id = %s); Admin-only actions additionally guard self-demotion and self-delete.",
    },
    {
      kind: "code",
      fontSize: 7.5,
      text: `# app/auth_util.py — password storage and guest denial
def hash_password(password: str) -> str:
    return generate_password_hash(password)  # Werkzeug scrypt default

def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get('user_id'):
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for('auth.login'))
        return view_func(*args, **kwargs)
    return wrapped_view

# app/blueprints/auth/routes.py — successful login
if user and verify_password(password, user['password_hash']):
    session.clear()
    session['user_id'] = user['id']
    session['role'] = user['role']
    session['user_name'] = f"{user['first_name']} {user['last_name']}"
    return redirect(url_for('profile.dashboard'))

# app/blueprints/admin/routes.py — object-level admin safety checks
if current_user['id'] == user_id and new_role != 'ADMIN':
    flash("You cannot demote your own active account.", "danger")
    return redirect(url_for('admin.index'))
if current_user['id'] == user_id:
    flash("You cannot delete your own active account.", "danger")
    return redirect(url_for('admin.index'))`,
    },
    {
      kind: "code",
      fontSize: 7.2,
      text: `# config.py — signed session cookie attributes
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1')

# app/auth_util.py — role authorization check
def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if not session.get('user_id'):
                flash("Please sign in to access this page.", "warning")
                return redirect(url_for('auth.login'))
            user = get_current_user()
            if not user or user.get('role') not in allowed_roles:
                flash("You do not have permission to access this resource.", "danger")
                return redirect(url_for('profile.dashboard'))
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator`,
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/login.png",
      widthInches: 5.7,
      caption: "Figure 5.5 (Ravan): Login page at /auth/login; valid credentials establish the signed session and redirect to /dashboard.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_allowed_dashboard.png",
      widthInches: 5.8,
      caption: "Figure 5.6 (Ravan): Allowed MENTEE dashboard access, showing the CQ-01 snapshot and notifications.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_guest_dashboard_denied.png",
      widthInches: 5.8,
      caption: "Figure 5.7 (Ravan): Guest request for /dashboard redirected to login with the sign-in-required warning.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_mentee_admin_denied.png",
      widthInches: 5.8,
      caption: "Figure 5.8 (Ravan): MENTEE access to an admin resource denied with the authorization warning.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_admin_self_demote_blocked.png",
      widthInches: 5.8,
      caption: "Figure 5.9 (Ravan): Admin self-demotion blocked with a danger flash; the active account remains ADMIN.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_admin_self_delete_blocked.png",
      widthInches: 5.8,
      caption: "Figure 5.10 (Ravan): The active admin's Delete control is disabled in the user management UI.",
    },
    {
      kind: "image",
      path: "docs/report_m4/assets/ravan/auth_admin_fk_restrict.png",
      widthInches: 5.8,
      caption: "Figure 5.11 (Ravan): User deletion blocked because mentorship history references the account (FK RESTRICT).",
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
    {
      challenge: "Accurate Authorization Evidence and Session Cookie Documentation",
      solution:
        "Documented Werkzeug scrypt hashing, Flask's signed session lifecycle, both RBAC decorators, and the explicit HttpOnly/SameSite=Lax cookie policy from PR #57. Kept Secure environment-configurable for local HTTP and HTTPS deployments.",
      result:
        "The report's authentication and cookie details match the implementation; role checks and ownership-scoped mutations are illustrated with source snippets, while live route outcomes are tracked in Section 5.5 evidence.",
    },
  ],

  contribution: {
    memberAndId: "Ravan Seyfullayev\n150240928",
    github: "rseyfullayev",
    tablesAndFrs: "users, notifications\nFR-01, FR-02, FR-03, NFR-01, NFR-02, CQ-01",
    implementedWork:
      "Registration, login, scrypt hashing, session RBAC decorators, profile edit validation, admin user role/delete with self-demotion guard (PR #45), notifications CRUD, CQ-01 personal dashboard summary, Section 5.5 auth/RBAC report and evidence, constraint & route tests.",
  },
};
