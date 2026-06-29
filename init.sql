SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;
SET character_set_client = utf8mb4;

-- 创建数据库
CREATE DATABASE IF NOT EXISTS travel_recommend CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE travel_recommend;

-- 景点表
CREATE TABLE IF NOT EXISTS spots (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) CHARACTER SET utf8mb4 NOT NULL,
    city VARCHAR(50) CHARACTER SET utf8mb4 DEFAULT '',
    description TEXT CHARACTER SET utf8mb4,
    image_url VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    tags VARCHAR(200) CHARACTER SET utf8mb4 DEFAULT '',
    buy_url VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    heat_score INT DEFAULT 500,
    address VARCHAR(200) CHARACTER SET utf8mb4 DEFAULT '',
    opening_hours VARCHAR(200) CHARACTER SET utf8mb4 DEFAULT '',
    status INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 用户表（含管理员角色和状态）
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) CHARACTER SET utf8mb4 NOT NULL UNIQUE,
    password VARCHAR(64) CHARACTER SET utf8mb4 NOT NULL,
    nickname VARCHAR(50) CHARACTER SET utf8mb4,
    email VARCHAR(100) CHARACTER SET utf8mb4,
    avatar_url VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    avatar VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    bio VARCHAR(200) CHARACTER SET utf8mb4 DEFAULT '',
    gender VARCHAR(10) CHARACTER SET utf8mb4 DEFAULT '',
    phone VARCHAR(20) CHARACTER SET utf8mb4 DEFAULT '',
    level INT DEFAULT 1,
    role VARCHAR(20) CHARACTER SET utf8mb4 DEFAULT 'user',
    status INT DEFAULT 1,
    bg_image VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 评论表
CREATE TABLE IF NOT EXISTS comments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    spot_id INT NOT NULL,
    user_id INT DEFAULT NULL,
    username VARCHAR(50) CHARACTER SET utf8mb4 NOT NULL DEFAULT '游客',
    avatar VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    rating DECIMAL(2,1) NOT NULL DEFAULT 5.0,
    content TEXT CHARACTER SET utf8mb4 NOT NULL,
    likes INT DEFAULT 0,
    reply VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT NULL,
    images TEXT CHARACTER SET utf8mb4 DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    parent_id INT DEFAULT NULL,
    FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 路线表
CREATE TABLE IF NOT EXISTS spot_routes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    spot_id INT NOT NULL,
    title VARCHAR(100) CHARACTER SET utf8mb4 NOT NULL,
    description TEXT CHARACTER SET utf8mb4,
    duration VARCHAR(50) CHARACTER SET utf8mb4,
    icon VARCHAR(10) CHARACTER SET utf8mb4 DEFAULT '🚶',
    image_url VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 美食表
CREATE TABLE IF NOT EXISTS spot_foods (
    id INT PRIMARY KEY AUTO_INCREMENT,
    spot_id INT NOT NULL,
    name VARCHAR(100) CHARACTER SET utf8mb4 NOT NULL,
    price VARCHAR(50) CHARACTER SET utf8mb4,
    description TEXT CHARACTER SET utf8mb4,
    image_url VARCHAR(500) CHARACTER SET utf8mb4 DEFAULT '',
    FOREIGN KEY (spot_id) REFERENCES spots(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 搜索历史表
CREATE TABLE IF NOT EXISTS search_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    keyword VARCHAR(255) CHARACTER SET utf8mb4 NOT NULL,
    searched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_keyword (keyword),
    INDEX idx_searched_at (searched_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 操作日志表（管理员用）
CREATE TABLE IF NOT EXISTS operation_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT NOT NULL,
    admin_name VARCHAR(50) CHARACTER SET utf8mb4 NOT NULL,
    action VARCHAR(50) CHARACTER SET utf8mb4 NOT NULL,
    target_type VARCHAR(50) CHARACTER SET utf8mb4 DEFAULT '',
    target_id INT DEFAULT NULL,
    detail TEXT CHARACTER SET utf8mb4,
    ip_address VARCHAR(50) CHARACTER SET utf8mb4 DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_admin_id (admin_id),
    INDEX idx_action (action),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================
-- 插入默认管理员账号
-- 账号: admin
-- 密码: admin123
-- (密码使用SHA256加密)
-- ============================================
INSERT INTO users (username, password, nickname, email, role, status) VALUES
('admin', SHA2('admin123', 256), '系统管理员', 'admin@travel.com', 'admin', 1)
ON DUPLICATE KEY UPDATE nickname=VALUES(nickname), role=VALUES(role), status=VALUES(status);