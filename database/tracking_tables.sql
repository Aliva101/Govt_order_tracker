-- Run this once as a database administrator (for example the root user).
-- It creates the two tables used by the Audit Log and the Alerts bell.
-- Change the database name on the next line if yours is different.
USE govt_order_tracker;

CREATE TABLE IF NOT EXISTS audit_events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    actor_user_id INT NULL,
    actor_name VARCHAR(150) NULL,
    actor_role VARCHAR(80) NULL,
    action VARCHAR(80) NOT NULL,
    record_type VARCHAR(60) NULL,
    record_id INT NULL,
    details VARCHAR(500) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_created (created_at)
);

CREATE TABLE IF NOT EXISTS user_notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    recipient_user_id INT NOT NULL,
    category VARCHAR(40) NOT NULL,
    message VARCHAR(500) NOT NULL,
    assignment_id INT NULL,
    dedupe_key VARCHAR(120) NULL,
    is_read TINYINT(1) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_notification_dedupe (recipient_user_id, dedupe_key),
    INDEX idx_notification_user (recipient_user_id, is_read)
);
