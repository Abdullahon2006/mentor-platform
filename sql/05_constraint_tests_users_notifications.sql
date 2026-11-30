-- Milestone 3, section 3.3: users and notifications (MySQL 8, strict mode)
-- Run with mysql --force -u root -p < sql/05_constraint_tests_users_notifications.sql
-- T1, T2 and T4 intentionally raise errors. T3 demonstrates a raw SQL user delete.
USE mentor_platform;
START TRANSACTION;

SET @test_email = CONCAT(UUID(), '@example.test');
INSERT INTO users (email, password_hash, first_name, last_name)
VALUES (@test_email, 'unused', 'Constraint', 'Test');
SET @test_user_id = LAST_INSERT_ID();

-- T1: duplicate email (UNIQUE). Expected ERROR 1062.
INSERT INTO users (email, password_hash, first_name, last_name)
VALUES (@test_email, 'unused', 'Duplicate', 'Email');

-- T2: invalid role (ENUM). Expected ERROR 1265.
UPDATE users SET role = 'GUEST' WHERE id = @test_user_id;

INSERT INTO notifications (user_id, title, message)
VALUES (@test_user_id, 'Cascade check', 'This notification belongs to the test user.');

-- T3: deleting the user cascades to notifications. Expected counts: 1, then 0.
SELECT COUNT(*) AS notifications_before_delete FROM notifications WHERE user_id = @test_user_id;
DELETE FROM users WHERE id = @test_user_id;
SELECT COUNT(*) AS notifications_after_delete FROM notifications WHERE user_id = @test_user_id;

-- T4: the deleted user is now a known missing parent. Expected ERROR 1452.
INSERT INTO notifications (user_id, title, message)
VALUES (@test_user_id, 'Missing parent', 'A notification requires an existing user.');

ROLLBACK;
