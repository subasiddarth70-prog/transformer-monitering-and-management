# Smart Transformer Health Monitoring and Management System

A full-stack industrial SCADA web application for real-time monitoring, telemetry analysis, alert generation, and fleet management of electrical power transformers.

Developed as a **Final Year Engineering Project**.

---

## 🛠️ Technology Stack
- **Frontend**: HTML5, CSS3, Bootstrap 5, FontAwesome 6, JavaScript (ES6), Chart.js, AJAX / Fetch API.
- **Backend**: Python Flask REST API.
- **Database**: MySQL (with automatic SQLite fallback for instant setup).
- **Communication Protocol**: ESP32 microcontrollers → Flask REST API via HTTP POST (JSON payloads).

---

## 📁 Project Structure

```
D:\Transformer_Health_Monitoring\
│
├── app.py                      # Flask Application Entry Point
├── config.py                   # Environment & Database Configuration
├── models.py                   # MySQL / SQLite Connection & Table Initialization
├── routes.py                   # Authentication, Page Routes & REST API Endpoints
├── requirements.txt           # Python Dependencies
├── database.sql                # MySQL Schema Script
│
├── templates/                  # Jinja2 Templates
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── transformers.html
│   ├── add_transformer.html
│   ├── live_monitoring.html
│   ├── transformer_details.html
│   ├── graphs.html
│   ├── history.html
│   ├── alerts.html
│   └── settings.html
│
├── static/                     # CSS & JS Assets
│   ├── css/
│   │   └── scada_style.css
│   └── js/
│       └── main.js
│
└── esp32_firmware/
    └── esp32_transformer_node.ino # Arduino C++ Firmware Code
```

---

## ⚡ Quick Start & Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Database (Optional)
By default, if MySQL is not running on `localhost:3306`, the application will **automatically create and use an SQLite database file** at `database/transformer_monitoring.db`.

To use MySQL:
1. Import `database.sql` into MySQL Workbench or phpMyAdmin.
2. Update MySQL credentials in `config.py` or `.env`.

### 3. Run SCADA Flask Server
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000`

- **Default Username**: `admin`
- **Default Password**: `admin123`

---

## 📡 ESP32 Telemetry Integration API

**Endpoint**: `POST /api/update`  
**Content-Type**: `application/json`

```json
{
  "transformer_id": "T001",
  "voltage": 230.5,
  "current": 3.4,
  "temperature": 35.8,
  "oil": "NORMAL",
  "flame": "NO"
}
```

---

## 🚨 Alert Threshold Rules
- **Voltage > 250V**: Over-voltage Alert
- **Voltage < 190V**: Under-voltage Alert
- **Temperature > 60°C**: Overheating Alert
- **Oil Level = LOW**: Critical Oil Level Alert
- **Flame = YES**: Critical Fire Detection Alert
