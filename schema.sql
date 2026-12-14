-- Run this whole file in MySQL Workbench (File > Open SQL Script > Run)
CREATE DATABASE IF NOT EXISTS capstone_db CHARACTER SET utf8mb4;
USE capstone_db;

CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(100) NOT NULL,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('leader','member') NOT NULL,
    leader_id     INT NULL,                       -- members point to their leader
    group_name    VARCHAR(100) NULL,              -- set on the leader account
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (leader_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tasks (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    leader_id    INT NOT NULL,
    member_id    INT NOT NULL,
    title        VARCHAR(200) NOT NULL,          -- the assigned part / task
    status       ENUM('Pending','In Progress','Done') DEFAULT 'Pending',
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME NULL,
    FOREIGN KEY (leader_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS attendance (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NOT NULL,
    att_date  DATE NOT NULL,
    time_in   DATETIME NULL,
    time_out  DATETIME NULL,
    UNIQUE KEY one_per_day (member_id, att_date),
    FOREIGN KEY (member_id) REFERENCES users(id) ON DELETE CASCADE
);
