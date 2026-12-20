import type { MemberReportModule } from "../types.ts";

/**
 * Raimbek Erik (@RaimbekErik) — Issue #53
 * Owned tables: meetings, meeting_notes (aux), reviews_and_ratings | FR-12..FR-15, NFR-06 | CQ-05
 *
 * HOW TO COMPLETE YOUR PART:
 * 1. Drop your screenshots in `docs/report_m4/assets/raimbek/`
 * 2. Replace the `{ kind: "todo", ... }` blocks below with `{ kind: "paragraph" | "code" | "image", ... }`
 * 3. Verify locally via `node docs/report_m4/build.ts`
 */
export const raimbek: MemberReportModule = {
  id: "raimbek",
  displayName: "Raimbek Erik",
  github: "RaimbekErik",
  issueNumber: 53,

  normalizationFds: [
    {
      relation: "meetings",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → relation_id, scheduled_start, scheduled_end, meeting_link, agenda, status, cancellation_reason",
    },
    {
      relation: "meeting_notes",
      candidateKeys: "{id}\n(Prime: id)",
      functionalDependencies:
        "id → meeting_id, author_id, summary, action_items, created_at\n(Both mentor and mentee may author multiple notes per meeting.)",
    },
    {
      relation: "reviews_and_ratings",
      candidateKeys: "{id}, {relation_id, reviewer_id, reviewee_id}\n(Prime: id, relation_id, reviewer_id, reviewee_id)",
      functionalDependencies:
        "id → relation_id, reviewer_id, reviewee_id, rating, review_text, created_at;\n(relation_id, reviewer_id, reviewee_id) → id, rating, review_text, created_at",
    },
  ],

  normalForms: [
    {
      relation: "meetings",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values (notes decomposed out into meeting_notes). 2NF/3NF/BCNF: single-attribute candidate key {id}; no non-key determinant exists (multiple meetings share links, statuses, or times), so every determinant is a superkey.",
    },
    {
      relation: "meeting_notes",
      normalForm: "BCNF",
      justification:
        "1NF: atomic summary and action_items per authored note. 2NF/3NF/BCNF: single-attribute candidate key {id}; every non-trivial FD has {id} as determinant.",
    },
    {
      relation: "reviews_and_ratings",
      normalForm: "BCNF",
      justification:
        "1NF: atomic values. 2NF: rating, review_text, and created_at depend on the full composite candidate key (relation_id, reviewer_id, reviewee_id) — neither relation_id nor reviewer_id alone determines a review because reviews are bidirectional. 3NF/BCNF: every determinant ({id} or {relation_id, reviewer_id, reviewee_id}) is a superkey.",
    },
  ],

  crudEvidence: [
    {
      kind: "subheading",
      text: "4.2.6 Meetings, Session Notes & Bidirectional Reviews CRUD (FR-12 – FR-15) — Raimbek Erik",
    },
    {
      kind: "todo",
      owner: "@RaimbekErik",
      issue: 53,
      text: "Replace this block with actual raw SQL, Flask references (schedule/routes.py & reviews/routes.py), SELECT ... FOR UPDATE booking rollback explanation, chk_cancel_reason & T1–T17 constraint outputs (05_constraint_tests_meetings_reviews.sql), FR-13 delete decision, and labeled screenshots from docs/report_m4/assets/raimbek/.",
    },
  ],

  complexQueryEvidence: [
    {
      kind: "subheading",
      text: "4.4.5 CQ-05: Mentor Leaderboard & Multi-Dimensional Performance Analytics — Raimbek Erik",
    },
    {
      kind: "todo",
      owner: "@RaimbekErik",
      issue: 53,
      text: "Replace this block with CQ-05 SQL (3 independent derived tables preventing meetings × reviews fan-out), live MySQL 8.0 tabular output, /leaderboard route reference, and screenshot from docs/report_m4/assets/raimbek/.",
    },
  ],

  challenges: [
    {
      challenge: "Join Fan-Out Multiplication in CQ-04 & CQ-05 Analytics + Double-Booking Races",
      solution:
        "Refactored flat multi-1:N joins (mentors × meetings × reviews) into independent per-mentor derived tables (PR #28), and enforced meeting overlap/availability & participant rules via SELECT ... FOR UPDATE + MySQL triggers (PR #43).",
      result:
        "Eliminated inflated meeting/review counts and skewed AVG(rating) scores, while guaranteeing conflict-free bookings at both app and DBMS layers.",
    },
  ],

  contribution: {
    memberAndId: "Raimbek Erik\n150230932",
    github: "RaimbekErik",
    tablesAndFrs: "meetings, reviews_and_ratings, meeting_notes (aux)\nFR-12, FR-13, FR-14, FR-15, NFR-06",
    implementedWork:
      "Availability-bound conflict-safe meeting booking (SELECT ... FOR UPDATE), meeting status/cancellation rules + chk_cancel_reason, DBMS triggers for overlap/availability/review participants/note authors (PR #43), meeting_notes CRUD, bidirectional reviews CRUD, CQ-05 fan-out-safe leaderboard (PR #28), T1–T17 constraint tests & pytest suite.",
  },
};
