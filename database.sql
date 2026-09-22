CREATE DATABASE IF NOT EXISTS transformer_monitoring_db;
USE transformer_monitoring_db;

-- Users Table
CREATE TABLE IF NOT EXISTS Users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'Admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Transformers Table
CREATE TABLE IF NOT EXISTS Transformers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transformer_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(150) NOT NULL,
    capacity VARCHAR(50) NOT NULL,
    installation_date DATE,
    esp32_device_id VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    status VARCHAR(20) DEFAULT 'Active',
    health_status VARCHAR(20) DEFAULT 'Healthy',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Sensor Data Table
CREATE TABLE IF NOT EXISTS Sensor_Data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transformer_id VARCHAR(50) NOT NULL,
    voltage DOUBLE NOT NULL,
    current DOUBLE NOT NULL,
    temperature DOUBLE NOT NULL,
    oil VARCHAR(20) NOT NULL,
    flame VARCHAR(10) NOT NULL,
    health_status VARCHAR(20) NOT NULL,
    power_kw DOUBLE NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX (transformer_id),
    INDEX (timestamp)
);

-- Alert History Table
CREATE TABLE IF NOT EXISTS Alert_History (
    id INT AUTO_INCREMENT PRIMARY KEY,
    transformer_id VARCHAR(50) NOT NULL,
    alert_type VARCHAR(50) NOT NULL,
    alert_message TEXT NOT NULL,
    severity VARCHAR(20) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Login History Table
CREATE TABLE IF NOT EXISTS Login_History (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR(45),
    status VARCHAR(20) NOT NULL
);

-- Settings Table
CREATE TABLE IF NOT EXISTS Settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(50) UNIQUE NOT NULL,
    setting_value VARCHAR(255) NOT NULL
);

-- Default Admin User (Password: admin123 hashed via PBKDF2/SHA256)
INSERT INTO Users (username, password_hash, role) 
VALUES ('admin', 'pbkdf2:sha256:600000$8xZ...admin123_hash_placeholder...', 'Admin')
ON DUPLICATE KEY UPDATE username=username;

-- Seed Sample Transformers
INSERT INTO Transformers (transformer_id, name, location, capacity, installation_date, esp32_device_id, description, status, health_status)
VALUES 
('T001', 'Substation Alpha - Main Tx', 'Grid Substation Sector 4', '500 kVA', '2023-01-15', 'ESP32_TX_001', 'Primary distribution transformer for Sector 4 industrial area.', 'Active', 'Healthy'),
('T002', 'Substation Beta - Aux Tx', 'North Substation Block B', '750 kVA', '2022-06-20', 'ESP32_TX_002', 'Auxiliary transformer feeding Commercial Zone B.', 'Active', 'Warning'),
('T003', 'Substation Gamma - High Volt', 'South Power Station', '1000 kVA', '2021-11-05', 'ESP32_TX_003', 'High capacity step-down transformer for Heavy Industry.', 'Active', 'Healthy')
ON DUPLICATE KEY UPDATE transformer_id=transformer_id;
