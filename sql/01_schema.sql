-- =====================================================================
-- BBF 302E Database Systems - Term Project Schema
-- Topic: Mentor–Mentee Matching Platform
-- Relational DBMS: MySQL 8.0+
-- Strict Guideline: Pure SQL DDL, Normalized to 3NF/BCNF, No ORM
-- =====================================================================

CREATE DATABASE IF NOT EXISTS mentor_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE mentor_platform;

-- Disable foreign key checks during cleanup
SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS meeting_notes;
DROP TABLE IF EXISTS reviews_and_ratings;
DROP TABLE IF EXISTS meetings;
DROP TABLE IF EXISTS mentor_availability;
DROP TABLE IF EXISTS mentorship_relations;
DROP TABLE IF EXISTS mentorship_applications;
DROP TABLE IF EXISTS mentorship_goals;
DROP TABLE IF EXISTS user_skills;
DROP TABLE IF EXISTS skills;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- Table 1: users (Member 1)
-- Stores account credentials, core profile, and role-based access flag
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    role ENUM('MENTEE', 'MENTOR', 'ADMIN') NOT NULL DEFAULT 'MENTEE',
    bio TEXT,
    current_title VARCHAR(100),
    organization VARCHAR(100),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_role (role),
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 2: notifications (Member 1)
-- In-app notifications for application status, meeting reminders, etc.
-- ---------------------------------------------------------------------
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_notifications_user_read (user_id, is_read)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 3: skills (Member 2)
-- Standardized taxonomy of technical and professional mentorship domains
-- ---------------------------------------------------------------------
CREATE TABLE skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(60) NOT NULL,
    description TEXT,
    INDEX idx_skills_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 4: user_skills (Member 2)
-- M:N junction table mapping users to skills with proficiency & experience
-- ---------------------------------------------------------------------
CREATE TABLE user_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency ENUM('BEGINNER', 'INTERMEDIATE', 'ADVANCED', 'EXPERT') NOT NULL,
    years_of_experience INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_user_skills_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_user_skills_skill FOREIGN KEY (skill_id)
        REFERENCES skills (id) ON DELETE CASCADE,
    CONSTRAINT uq_user_skill UNIQUE (user_id, skill_id),
    CONSTRAINT chk_years_exp CHECK (years_of_experience >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 5: mentorship_goals (Member 3)
-- Milestones and objectives defined by mentees
-- ---------------------------------------------------------------------
CREATE TABLE mentorship_goals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    mentee_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    target_completion_date DATE,
    status ENUM('ACTIVE', 'ACHIEVED', 'ABANDONED') NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_goals_mentee FOREIGN KEY (mentee_id)
        REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_goals_mentee_status (mentee_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 6: mentorship_applications (Member 3)
-- Formal connection requests from a mentee to a mentor
-- ---------------------------------------------------------------------
CREATE TABLE mentorship_applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    mentee_id INT NOT NULL,
    mentor_id INT NOT NULL,
    goal_id INT NULL,
    message TEXT NOT NULL,
    status ENUM('PENDING', 'ACCEPTED', 'REJECTED', 'WITHDRAWN') NOT NULL DEFAULT 'PENDING',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    decided_at DATETIME NULL,
    CONSTRAINT fk_apps_mentee FOREIGN KEY (mentee_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_apps_mentor FOREIGN KEY (mentor_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_apps_goal FOREIGN KEY (goal_id)
        REFERENCES mentorship_goals (id) ON DELETE SET NULL,
    INDEX idx_apps_mentor_status (mentor_id, status),
    INDEX idx_apps_mentee_status (mentee_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 7: mentorship_relations (Member 4)
-- Formally active or historic mentorship partnerships
-- ---------------------------------------------------------------------
CREATE TABLE mentorship_relations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    application_id INT NOT NULL UNIQUE,
    mentee_id INT NOT NULL,
    mentor_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NULL,
    status ENUM('ACTIVE', 'PAUSED', 'COMPLETED', 'TERMINATED') NOT NULL DEFAULT 'ACTIVE',
    notes TEXT,
    CONSTRAINT fk_relations_app FOREIGN KEY (application_id)
        REFERENCES mentorship_applications (id) ON DELETE RESTRICT,
    CONSTRAINT fk_relations_mentee FOREIGN KEY (mentee_id)
        REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_relations_mentor FOREIGN KEY (mentor_id)
        REFERENCES users (id) ON DELETE RESTRICT,
    INDEX idx_relations_mentor_status (mentor_id, status),
    INDEX idx_relations_mentee_status (mentee_id, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 8: mentor_availability (Member 4)
-- Recurring weekly availability blocks set by mentors
-- ---------------------------------------------------------------------
CREATE TABLE mentor_availability (
    id INT AUTO_INCREMENT PRIMARY KEY,
    mentor_id INT NOT NULL,
    day_of_week TINYINT NOT NULL COMMENT '0=Monday, 1=Tuesday, 2=Wednesday, 3=Thursday, 4=Friday, 5=Saturday, 6=Sunday',
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_availability_mentor FOREIGN KEY (mentor_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_day_of_week CHECK (day_of_week BETWEEN 0 AND 6),
    CONSTRAINT chk_time_window CHECK (end_time > start_time),
    INDEX idx_availability_mentor (mentor_id, day_of_week, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 9: meetings (Member 5)
-- Specific 1-on-1 scheduled sessions under an active relationship
-- ---------------------------------------------------------------------
CREATE TABLE meetings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    relation_id INT NOT NULL,
    scheduled_start DATETIME NOT NULL,
    scheduled_end DATETIME NOT NULL,
    meeting_link VARCHAR(255),
    agenda TEXT,
    status ENUM('SCHEDULED', 'COMPLETED', 'CANCELLED', 'NO_SHOW') NOT NULL DEFAULT 'SCHEDULED',
    cancellation_reason VARCHAR(255),
    CONSTRAINT fk_meetings_relation FOREIGN KEY (relation_id)
        REFERENCES mentorship_relations (id) ON DELETE CASCADE,
    CONSTRAINT chk_meeting_times CHECK (scheduled_end > scheduled_start),
    -- FR-13: a cancelled meeting must say why it was cancelled
    CONSTRAINT chk_cancel_reason CHECK (status <> 'CANCELLED'
        OR (cancellation_reason IS NOT NULL AND TRIM(cancellation_reason) <> '')),
    INDEX idx_meetings_relation_status (relation_id, status),
    INDEX idx_meetings_schedule (scheduled_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 10: reviews_and_ratings (Member 5)
-- Quantitative (1-5 stars) and qualitative evaluations
-- ---------------------------------------------------------------------
CREATE TABLE reviews_and_ratings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    relation_id INT NOT NULL,
    reviewer_id INT NOT NULL,
    reviewee_id INT NOT NULL,
    rating TINYINT NOT NULL,
    review_text TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_reviews_relation FOREIGN KEY (relation_id)
        REFERENCES mentorship_relations (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_reviewer FOREIGN KEY (reviewer_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_reviewee FOREIGN KEY (reviewee_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_rating_range CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT uq_review_per_party UNIQUE (relation_id, reviewer_id, reviewee_id),
    INDEX idx_reviews_reviewee (reviewee_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------------
-- Table 11: meeting_notes (Auxiliary Table - Member 5)
-- Discussion notes, takeaways, and action items recorded per meeting
-- ---------------------------------------------------------------------
CREATE TABLE meeting_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meeting_id INT NOT NULL,
    author_id INT NOT NULL,
    summary TEXT NOT NULL,
    action_items TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notes_meeting FOREIGN KEY (meeting_id)
        REFERENCES meetings (id) ON DELETE CASCADE,
    CONSTRAINT fk_notes_author FOREIGN KEY (author_id)
        REFERENCES users (id) ON DELETE CASCADE,
    INDEX idx_notes_meeting (meeting_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =====================================================================
-- Triggers: business rules from Milestone 1 enforced by the DBMS itself
-- (the Flask routes check the same rules first and show a friendly message;
--  these triggers are the last line of defence for any other writer).
-- Add new triggers to this block. DELIMITER is needed for the mysql client.
-- =====================================================================
DELIMITER $$

-- M1 rule: a mentor can have at most 5 ACTIVE mentees.
-- The mentor is read from the application (application_id), so the rule
-- does not depend on mentorship_relations.mentor_id.
CREATE TRIGGER trg_relations_capacity_insert
BEFORE INSERT ON mentorship_relations
FOR EACH ROW
BEGIN
    DECLARE v_mentor INT;
    DECLARE v_active INT;
    IF NEW.status = 'ACTIVE' THEN
        SELECT mentor_id INTO v_mentor
          FROM mentorship_applications WHERE id = NEW.application_id;
        SELECT COUNT(*) INTO v_active
          FROM mentorship_relations r
          JOIN mentorship_applications a ON a.id = r.application_id
         WHERE a.mentor_id = v_mentor AND r.status = 'ACTIVE';
        IF v_active >= 5 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Mentor already has 5 active mentees';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_relations_capacity_update
BEFORE UPDATE ON mentorship_relations
FOR EACH ROW
BEGIN
    DECLARE v_mentor INT;
    DECLARE v_active INT;
    IF NEW.status = 'ACTIVE'
       AND (OLD.status <> 'ACTIVE' OR NEW.application_id <> OLD.application_id) THEN
        SELECT mentor_id INTO v_mentor
          FROM mentorship_applications WHERE id = NEW.application_id;
        SELECT COUNT(*) INTO v_active
          FROM mentorship_relations r
          JOIN mentorship_applications a ON a.id = r.application_id
         WHERE a.mentor_id = v_mentor AND r.status = 'ACTIVE' AND r.id <> OLD.id;
        IF v_active >= 5 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Mentor already has 5 active mentees';
        END IF;
    END IF;
END$$

-- M2 feedback (#38): mentorship_relations.mentee_id / mentor_id are a
-- deliberate, controlled denormalization of the application's mentee/mentor
-- (kept for the hot read paths: dashboards, meetings, reviews, CQ-04/CQ-05).
-- These triggers keep the copy equal to the source, so the transitive
-- dependency application_id -> (mentee_id, mentor_id) can never disagree.
-- If the application does not exist the check is skipped so that
-- fk_relations_app reports the error instead.
CREATE TRIGGER trg_relations_parties_insert
BEFORE INSERT ON mentorship_relations
FOR EACH ROW
BEGIN
    DECLARE v_mentee INT;
    DECLARE v_mentor INT;
    SELECT mentee_id, mentor_id INTO v_mentee, v_mentor
      FROM mentorship_applications WHERE id = NEW.application_id;
    IF v_mentee IS NOT NULL
       AND (NEW.mentee_id <> v_mentee OR NEW.mentor_id <> v_mentor) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Relation mentee/mentor must match its application';
    END IF;
END$$

CREATE TRIGGER trg_relations_parties_update
BEFORE UPDATE ON mentorship_relations
FOR EACH ROW
BEGIN
    DECLARE v_mentee INT;
    DECLARE v_mentor INT;
    IF NEW.application_id <> OLD.application_id
       OR NEW.mentee_id <> OLD.mentee_id
       OR NEW.mentor_id <> OLD.mentor_id THEN
        SELECT mentee_id, mentor_id INTO v_mentee, v_mentor
          FROM mentorship_applications WHERE id = NEW.application_id;
        IF v_mentee IS NOT NULL
           AND (NEW.mentee_id <> v_mentee OR NEW.mentor_id <> v_mentor) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Relation mentee/mentor must match its application';
        END IF;
    END IF;
END$$

-- The other side of the same rule: once an application has a mentorship,
-- its mentee/mentor can no longer be changed (that would leave the relation's
-- copy stale).
CREATE TRIGGER trg_applications_parties_update
BEFORE UPDATE ON mentorship_applications
FOR EACH ROW
BEGIN
    IF (NEW.mentee_id <> OLD.mentee_id OR NEW.mentor_id <> OLD.mentor_id)
       AND EXISTS (SELECT 1 FROM mentorship_relations WHERE application_id = OLD.id) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot change mentee/mentor of an application that has a mentorship';
    END IF;
END$$

-- FR-12: a mentor cannot be in two meetings at the same time (check C8), and a
-- meeting must fit inside one of the mentor's ACTIVE weekly availability
-- windows (check C9). CANCELLED meetings do not block a slot. The mentor is
-- read from the relation; if the relation does not exist the checks are
-- skipped so that fk_meetings_relation reports the error instead.
CREATE TRIGGER trg_meetings_rules_insert
BEFORE INSERT ON meetings
FOR EACH ROW
BEGIN
    DECLARE v_mentor INT;
    SELECT mentor_id INTO v_mentor
      FROM mentorship_relations WHERE id = NEW.relation_id;
    IF v_mentor IS NOT NULL THEN
        IF NEW.status <> 'CANCELLED' AND EXISTS (
            SELECT 1 FROM meetings m
              JOIN mentorship_relations r ON r.id = m.relation_id
             WHERE r.mentor_id = v_mentor AND m.status <> 'CANCELLED'
               AND m.scheduled_start < NEW.scheduled_end
               AND NEW.scheduled_start < m.scheduled_end) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Mentor already has a meeting at this time';
        END IF;
        IF NOT EXISTS (
            SELECT 1 FROM mentor_availability w
             WHERE w.mentor_id = v_mentor AND w.is_active = TRUE
               AND w.day_of_week = WEEKDAY(NEW.scheduled_start)
               AND DATE(NEW.scheduled_end) = DATE(NEW.scheduled_start)
               AND TIME(NEW.scheduled_start) >= w.start_time
               AND TIME(NEW.scheduled_end) <= w.end_time) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Meeting is outside the mentor''s active availability';
        END IF;
    END IF;
END$$

-- Same rules on UPDATE, but only when the time or the relation changes (or a
-- cancelled meeting is brought back), so a plain status change such as
-- SCHEDULED -> COMPLETED on an old meeting is never blocked.
CREATE TRIGGER trg_meetings_rules_update
BEFORE UPDATE ON meetings
FOR EACH ROW
BEGIN
    DECLARE v_mentor INT;
    DECLARE v_moved BOOLEAN;
    SET v_moved = NEW.scheduled_start <> OLD.scheduled_start
               OR NEW.scheduled_end <> OLD.scheduled_end
               OR NEW.relation_id <> OLD.relation_id;
    SELECT mentor_id INTO v_mentor
      FROM mentorship_relations WHERE id = NEW.relation_id;
    IF v_mentor IS NOT NULL THEN
        IF NEW.status <> 'CANCELLED' AND (v_moved OR OLD.status = 'CANCELLED') AND EXISTS (
            SELECT 1 FROM meetings m
              JOIN mentorship_relations r ON r.id = m.relation_id
             WHERE r.mentor_id = v_mentor AND m.status <> 'CANCELLED'
               AND m.id <> OLD.id
               AND m.scheduled_start < NEW.scheduled_end
               AND NEW.scheduled_start < m.scheduled_end) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Mentor already has a meeting at this time';
        END IF;
        IF v_moved AND NOT EXISTS (
            SELECT 1 FROM mentor_availability w
             WHERE w.mentor_id = v_mentor AND w.is_active = TRUE
               AND w.day_of_week = WEEKDAY(NEW.scheduled_start)
               AND DATE(NEW.scheduled_end) = DATE(NEW.scheduled_start)
               AND TIME(NEW.scheduled_start) >= w.start_time
               AND TIME(NEW.scheduled_end) <= w.end_time) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Meeting is outside the mentor''s active availability';
        END IF;
    END IF;
END$$

-- FR-15: a review is written by one party of the mentorship about the other
-- (mentee -> mentor or mentor -> mentee): nobody outside the mentorship can
-- write one and nobody can review themselves (check C11). If the relation does
-- not exist, fk_reviews_relation reports the error instead.
CREATE TRIGGER trg_reviews_participants_insert
BEFORE INSERT ON reviews_and_ratings
FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM mentorship_relations WHERE id = NEW.relation_id)
       AND NOT EXISTS (
        SELECT 1 FROM mentorship_relations r
         WHERE r.id = NEW.relation_id
           AND ((NEW.reviewer_id = r.mentee_id AND NEW.reviewee_id = r.mentor_id)
             OR (NEW.reviewer_id = r.mentor_id AND NEW.reviewee_id = r.mentee_id))) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Reviewer and reviewee must be the two parties of the mentorship';
    END IF;
END$$

CREATE TRIGGER trg_reviews_participants_update
BEFORE UPDATE ON reviews_and_ratings
FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM mentorship_relations WHERE id = NEW.relation_id)
       AND NOT EXISTS (
        SELECT 1 FROM mentorship_relations r
         WHERE r.id = NEW.relation_id
           AND ((NEW.reviewer_id = r.mentee_id AND NEW.reviewee_id = r.mentor_id)
             OR (NEW.reviewer_id = r.mentor_id AND NEW.reviewee_id = r.mentee_id))) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Reviewer and reviewee must be the two parties of the mentorship';
    END IF;
END$$

-- FR-14: a meeting note is written by the mentee or the mentor of the
-- meeting's mentorship (check C12).
CREATE TRIGGER trg_notes_author_insert
BEFORE INSERT ON meeting_notes
FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM meetings WHERE id = NEW.meeting_id)
       AND NOT EXISTS (
        SELECT 1 FROM meetings m
          JOIN mentorship_relations r ON r.id = m.relation_id
         WHERE m.id = NEW.meeting_id
           AND NEW.author_id IN (r.mentee_id, r.mentor_id)) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Note author must be the mentee or mentor of the meeting';
    END IF;
END$$

CREATE TRIGGER trg_notes_author_update
BEFORE UPDATE ON meeting_notes
FOR EACH ROW
BEGIN
    IF EXISTS (SELECT 1 FROM meetings WHERE id = NEW.meeting_id)
       AND NOT EXISTS (
        SELECT 1 FROM meetings m
          JOIN mentorship_relations r ON r.id = m.relation_id
         WHERE m.id = NEW.meeting_id
           AND NEW.author_id IN (r.mentee_id, r.mentor_id)) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Note author must be the mentee or mentor of the meeting';
    END IF;
END$$

DELIMITER ;
