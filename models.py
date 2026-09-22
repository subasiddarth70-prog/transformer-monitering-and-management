import sqlite3
import mysql.connector
from mysql.connector import Error as MySQLError
import os
from datetime import datetime
from config import Config
from werkzeug.security import generate_password_hash, check_password_hash

def get_db_connection():
    """
    Attempts to connect to MySQL database first.
    If MySQL server is unavailable or fails, seamlessly falls back to SQLite file database.
    """
    try:
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            port=Config.MYSQL_PORT,
            connect_timeout=3
        )
        if conn.is_connected():
            return conn, 'mysql'
    except Exception as e:
        pass
    
    # SQLite Fallback Connection
    db_dir = os.path.dirname(Config.SQLITE_DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
        
    conn = sqlite3.connect(Config.SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn, 'sqlite'

def init_db():
    """Initializes tables and seeds default data for both MySQL and SQLite fallback."""
    conn, db_type = get_db_connection()
    cursor = conn.cursor()

    if db_type == 'sqlite':
        cursor.executescript('''
            CREATE TABLE IF NOT EXISTS Users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'Admin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Transformers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transformer_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity TEXT NOT NULL,
                installation_date TEXT,
                esp32_device_id TEXT UNIQUE NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'Active',
                health_status TEXT DEFAULT 'Healthy',
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Sensor_Data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transformer_id TEXT NOT NULL,
                voltage REAL NOT NULL,
                current REAL NOT NULL,
                temperature REAL NOT NULL,
                oil TEXT NOT NULL,
                oil_level REAL DEFAULT 100,
                flame TEXT NOT NULL,
                fire INTEGER DEFAULT 0,
                health_status TEXT NOT NULL,
                power_kw REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Alert_History (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transformer_id TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                alert_message TEXT NOT NULL,
                severity TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS Login_History (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                ip_address TEXT,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS Settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT UNIQUE NOT NULL,
                setting_value TEXT NOT NULL
            );
        ''')
        
        # Seed default Admin User if not exists
        cursor.execute("SELECT * FROM Users WHERE username = ?", ('admin',))
        if not cursor.fetchone():
            default_pass = generate_password_hash('admin123')
            cursor.execute("INSERT INTO Users (username, password_hash, role) VALUES (?, ?, ?)", 
                           ('admin', default_pass, 'Admin'))
            
        # Clean up any old duplicate sample transformers (T002, T003, etc.) if user requested single physical transformer T001
        cursor.execute("DELETE FROM Transformers WHERE transformer_id != 'T001'")
        cursor.execute("DELETE FROM Sensor_Data WHERE transformer_id != 'T001'")
        cursor.execute("DELETE FROM Alert_History WHERE transformer_id != 'T001'")

        # Ensure single physical Transformer T001 exists
        cursor.execute("SELECT COUNT(*) FROM Transformers WHERE transformer_id = 'T001'")
        if cursor.fetchone()[0] == 0:
            sample_transformer = (
                'T001', 'Substation Alpha - Main Tx', 'Grid Substation Sector 4', '500 kVA', '2023-01-15', 'ESP32_TX_001', 'Primary distribution transformer node for physical setup.', 'Active', 'Healthy'
            )
            cursor.execute('''INSERT INTO Transformers 
                (transformer_id, name, location, capacity, installation_date, esp32_device_id, description, status, health_status) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', sample_transformer)
            
            # Seed initial sensor record for T001
            initial_reading = ('T001', 230.0, 5.2, 42.5, 'NORMAL', 75.0, 'NO', 0, 'Healthy', 1.08)
            cursor.execute('''INSERT INTO Sensor_Data 
                (transformer_id, voltage, current, temperature, oil, oil_level, flame, fire, health_status, power_kw)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', initial_reading)

        conn.commit()
    conn.close()
