-- ============================================================
-- PBL4 - File Synchronization System
-- MySQL Database Setup Script
-- ============================================================
-- 
-- Hướng dẫn:
-- 1. Mở XAMPP Control Panel
-- 2. Start MySQL
-- 3. Mở phpMyAdmin: http://localhost/phpmyadmin
-- 4. Chọn tab "SQL"
-- 5. Copy toàn bộ script này và paste vào
-- 6. Click "Go" để chạy
-- ============================================================

-- ============================================================
-- 1. TẠO DATABASE
-- ============================================================
CREATE DATABASE IF NOT EXISTS `filesync` 
    DEFAULT CHARACTER SET utf8mb4 
    COLLATE utf8mb4_unicode_ci;

USE `filesync`;

-- ============================================================
-- 2. TẠO USER VÀ CẤP QUYỀN (TÙY CHỌN)
-- ============================================================
-- Nếu muốn tạo user riêng cho ứng dụng:
-- CREATE USER IF NOT EXISTS 'filesync'@'localhost' IDENTIFIED BY 'FileSync@12345';
-- GRANT ALL PRIVILEGES ON filesync.* TO 'filesync'@'localhost';
-- FLUSH PRIVILEGES;

-- ============================================================
-- 3. TẠO BẢNG USERS
-- ============================================================
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(100) NOT NULL UNIQUE,
    `password_hash` VARCHAR(64) NOT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 4. TẠO BẢNG HISTORY
-- ============================================================
CREATE TABLE IF NOT EXISTS `history` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `path` VARCHAR(500) NOT NULL,
    `client_ip` VARCHAR(45) NOT NULL,
    `event` VARCHAR(50) NOT NULL,
    `size` BIGINT DEFAULT 0,
    `username` VARCHAR(100) DEFAULT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_client_ip` (`client_ip`),
    INDEX `idx_event` (`event`),
    INDEX `idx_created_at` (`created_at`),
    INDEX `idx_path` (`path`(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 5. TẠO BẢNG FILES
-- ============================================================
CREATE TABLE IF NOT EXISTS `files` (
    `path` VARCHAR(500) PRIMARY KEY,
    `latest_size` BIGINT DEFAULT 0,
    `latest_mtime` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_mtime` (`latest_mtime`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 6. TẠO BẢNG CLIENTS (QUẢN LÝ CLIENT)
-- ============================================================
CREATE TABLE IF NOT EXISTS `clients` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `ip_address` VARCHAR(45) NOT NULL UNIQUE,
    `name` VARCHAR(100) DEFAULT NULL,
    `status` ENUM('pending', 'active', 'inactive') DEFAULT 'pending',
    `last_seen` TIMESTAMP NULL DEFAULT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `notes` TEXT DEFAULT NULL,
    INDEX `idx_ip` (`ip_address`),
    INDEX `idx_status` (`status`),
    INDEX `idx_last_seen` (`last_seen`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 7. TẠO BẢNG SESSIONS (QUẢN LÝ SESSION)
-- ============================================================
CREATE TABLE IF NOT EXISTS `sessions` (
    `token` VARCHAR(64) PRIMARY KEY,
    `username` VARCHAR(100) NOT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `expires_at` DATETIME NOT NULL,
    INDEX `idx_username` (`username`),
    INDEX `idx_expires_at` (`expires_at`),
    FOREIGN KEY (`username`) REFERENCES `users`(`username`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================
-- 8. INSERT DỮ LIỆU MẪU (TÙY CHỌN)
-- ============================================================
-- Tạo user admin mẫu (password: admin123)
-- Password hash của "admin123" = SHA256
-- INSERT INTO `users` (`username`, `password_hash`) 
-- VALUES ('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9')
-- ON DUPLICATE KEY UPDATE `username`=`username`;

-- ============================================================
-- 9. VERIFY TABLES
-- ============================================================
-- Kiểm tra các bảng đã tạo:
-- SHOW TABLES;

-- Xem cấu trúc bảng:
-- DESCRIBE users;
-- DESCRIBE history;
-- DESCRIBE files;

-- ============================================================
-- HOÀN TẤT!
-- ============================================================
-- Database "filesync" đã được tạo với 5 bảng:
-- ✅ users      - Quản lý người dùng
-- ✅ history    - Lịch sử thay đổi file
-- ✅ files      - Metadata của files
-- ✅ clients    - Quản lý client (IP, tên, trạng thái)
-- ✅ sessions   - Quản lý session (thay vì lưu trong memory)
-- ============================================================

