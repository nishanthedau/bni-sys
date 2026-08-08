-- BNI Referral Portal - reference schema (managed by SQLAlchemy models)
-- Run scripts/init_db.py to create tables from the models instead.

CREATE DATABASE IF NOT EXISTS referral_portal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE referral_portal;

CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100)  NOT NULL,
    profession    VARCHAR(120)  NOT NULL DEFAULT '',
    member_number VARCHAR(20)   NOT NULL UNIQUE,
    profile_photo VARCHAR(255)  NULL,
    password_hash VARCHAR(255)  NOT NULL,
    role          VARCHAR(20)   NOT NULL DEFAULT 'member',
    created_at    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT      NOT NULL,
    token      VARCHAR(64) NOT NULL UNIQUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    INDEX ix_auth_tokens_user (user_id),
    CONSTRAINT fk_tokens_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS meetings (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    date       DATE         NOT NULL,
    created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX ix_meetings_date (date)
);

CREATE TABLE IF NOT EXISTS attendance (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    meeting_id INT      NOT NULL,
    user_id    INT      NOT NULL,
    present    TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_meeting_user (meeting_id, user_id),
    INDEX ix_attendance_meeting (meeting_id),
    CONSTRAINT fk_attendance_meeting FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE CASCADE,
    CONSTRAINT fk_attendance_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS referrals (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    meeting_id   INT           NULL,
    from_user_id INT           NOT NULL,
    to_user_id   INT           NOT NULL,
    note         TEXT          NULL,
    created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX ix_referrals_from (from_user_id),
    INDEX ix_referrals_to (to_user_id),
    INDEX ix_referrals_meeting (meeting_id),
    CONSTRAINT fk_referrals_meeting FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE SET NULL,
    CONSTRAINT fk_referrals_from FOREIGN KEY (from_user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_referrals_to FOREIGN KEY (to_user_id) REFERENCES users (id) ON DELETE CASCADE
);
