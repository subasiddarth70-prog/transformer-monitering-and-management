from flask import Flask
from config import Config
from models import init_db
from routes import routes

app = Flask(__name__)
app.config.from_object(Config)

# Register routes blueprint
app.register_blueprint(routes)

if __name__ == '__main__':
    # Initialize DB (creates MySQL or SQLite fallback schema & seed data)
    init_db()
    print("==================================================================")
    print("  Smart Transformer Health Monitoring & Management System Running ")
    print("  SCADA Server active at: http://127.0.0.1:5000")
    print("  ESP32 Telemetry API: POST http://127.0.0.1:5000/api/update")
    print("==================================================================")
    app.run(host='0.0.0.0', port=5000, debug=True)
