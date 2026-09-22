import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'transformer_super_secret_scada_key_2026')
    
    # MySQL Database Config
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'transformer_monitoring_db')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    
    # SQLite Fallback DB path
    SQLITE_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database', 'transformer_monitoring.db')

    # Alert Thresholds
    VOLTAGE_MIN = 190.0
    VOLTAGE_MAX = 250.0
    TEMP_MAX = 60.0
