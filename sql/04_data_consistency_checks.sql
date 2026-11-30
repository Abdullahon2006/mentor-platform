-- =====================================================================
-- BBF 302E - Data consistency checks (Milestone 3, report section 4.3)
-- Every query counts rows that would break a business rule.
-- On a correctly populated database every "violations" value is 0.
-- Run: mysql -u root -p mentor_platform < sql/04_data_consistency_checks.sql
-- =====================================================================
USE mentor_platform;

-- C1: a mentorship must come from an ACCEPTED application of the same mentee and mentor
SELECT 'C1 relation without matching accepted application' AS rule_checked, COUNT(*) AS violations
FROM mentorship_relations r
JOIN mentorship_applications a ON a.id = r.application_id
WHERE a.status <> 'ACCEPTED' OR a.mentee_id <> r.mentee_id OR a.mentor_id <> r.mentor_id;

-- C2: a mentor can have at most 5 ACTIVE mentees
SELECT 'C2 mentors above 5 active mentees' AS rule_checked, COUNT(*) AS violations
FROM (SELECT mentor_id FROM mentorship_relations WHERE status = 'ACTIVE'
      GROUP BY mentor_id HAVING COUNT(*) > 5) over_capacity;

-- C3: no two open (PENDING / ACCEPTED) applications for the same mentee-mentor pair
SELECT 'C3 duplicate open applications' AS rule_checked, COUNT(*) AS violations
FROM (SELECT mentee_id, mentor_id FROM mentorship_applications
      WHERE status IN ('PENDING', 'ACCEPTED')
      GROUP BY mentee_id, mentor_id HAVING COUNT(*) > 1) dup;

-- C4: decided applications have decided_at >= created_at, pending ones have none
SELECT 'C4 application decision timestamps' AS rule_checked, COUNT(*) AS violations
FROM mentorship_applications
WHERE (status = 'PENDING' AND decided_at IS NOT NULL)
   OR (status <> 'PENDING' AND (decided_at IS NULL OR decided_at < created_at));

-- C5: users have the right role for their side of a mentorship
SELECT 'C5 relation roles (mentee/mentor)' AS rule_checked, COUNT(*) AS violations
FROM mentorship_relations r
JOIN users me ON me.id = r.mentee_id
JOIN users mo ON mo.id = r.mentor_id
WHERE me.role <> 'MENTEE' OR mo.role <> 'MENTOR';

-- C6: an application's goal belongs to the applying mentee
SELECT 'C6 application goal owned by another mentee' AS rule_checked, COUNT(*) AS violations
FROM mentorship_applications a
JOIN mentorship_goals g ON g.id = a.goal_id
WHERE g.mentee_id <> a.mentee_id;

-- C7: meetings lie inside the mentorship period
SELECT 'C7 meetings outside mentorship dates' AS rule_checked, COUNT(*) AS violations
FROM meetings m
JOIN mentorship_relations r ON r.id = m.relation_id
WHERE DATE(m.scheduled_start) < r.start_date
   OR (r.status IN ('COMPLETED', 'TERMINATED') AND DATE(m.scheduled_start) > r.end_date);

-- C8: a mentor never has two overlapping meetings that are not cancelled
SELECT 'C8 overlapping meetings for one mentor' AS rule_checked, COUNT(*) AS violations
FROM meetings m1
JOIN mentorship_relations r1 ON r1.id = m1.relation_id
JOIN meetings m2 ON m2.id > m1.id
JOIN mentorship_relations r2 ON r2.id = m2.relation_id AND r2.mentor_id = r1.mentor_id
WHERE m1.status <> 'CANCELLED' AND m2.status <> 'CANCELLED'
  AND m1.scheduled_start < m2.scheduled_end AND m2.scheduled_start < m1.scheduled_end;

-- C9: every meeting falls inside one of the mentor's weekly availability windows
-- (WEEKDAY(): 0 = Monday, the same convention as mentor_availability.day_of_week)
SELECT 'C9 meetings outside mentor availability' AS rule_checked, COUNT(*) AS violations
FROM meetings m
JOIN mentorship_relations r ON r.id = m.relation_id
WHERE NOT EXISTS (
    SELECT 1 FROM mentor_availability w
    WHERE w.mentor_id = r.mentor_id
      AND w.day_of_week = WEEKDAY(m.scheduled_start)
      AND TIME(m.scheduled_start) >= w.start_time
      AND TIME(m.scheduled_end) <= w.end_time);

-- C10: meeting status matches time (no COMPLETED / NO_SHOW meetings in the future)
SELECT 'C10 finished meetings dated in the future' AS rule_checked, COUNT(*) AS violations
FROM meetings
WHERE status IN ('COMPLETED', 'NO_SHOW') AND scheduled_start > NOW();

-- C11: reviews are written by one party of the mentorship about the other
SELECT 'C11 reviews by non-participants' AS rule_checked, COUNT(*) AS violations
FROM reviews_and_ratings v
JOIN mentorship_relations r ON r.id = v.relation_id
WHERE NOT ((v.reviewer_id = r.mentee_id AND v.reviewee_id = r.mentor_id)
        OR (v.reviewer_id = r.mentor_id AND v.reviewee_id = r.mentee_id));

-- C12: meeting notes are written by one of the two participants
SELECT 'C12 notes by non-participants' AS rule_checked, COUNT(*) AS violations
FROM meeting_notes n
JOIN meetings m ON m.id = n.meeting_id
JOIN mentorship_relations r ON r.id = m.relation_id
WHERE n.author_id NOT IN (r.mentee_id, r.mentor_id);

-- C13: only mentors publish availability and only mentees own goals
SELECT 'C13 availability/goals owned by wrong role' AS rule_checked,
       (SELECT COUNT(*) FROM mentor_availability w JOIN users u ON u.id = w.mentor_id WHERE u.role <> 'MENTOR')
     + (SELECT COUNT(*) FROM mentorship_goals g JOIN users u ON u.id = g.mentee_id WHERE u.role <> 'MENTEE') AS violations;

-- Summary: row count per table
SELECT 'users' AS table_name, COUNT(*) AS row_count FROM users
UNION ALL SELECT 'notifications', COUNT(*) FROM notifications
UNION ALL SELECT 'skills', COUNT(*) FROM skills
UNION ALL SELECT 'user_skills', COUNT(*) FROM user_skills
UNION ALL SELECT 'mentorship_goals', COUNT(*) FROM mentorship_goals
UNION ALL SELECT 'mentorship_applications', COUNT(*) FROM mentorship_applications
UNION ALL SELECT 'mentorship_relations', COUNT(*) FROM mentorship_relations
UNION ALL SELECT 'mentor_availability', COUNT(*) FROM mentor_availability
UNION ALL SELECT 'meetings', COUNT(*) FROM meetings
UNION ALL SELECT 'meeting_notes', COUNT(*) FROM meeting_notes
UNION ALL SELECT 'reviews_and_ratings', COUNT(*) FROM reviews_and_ratings;
