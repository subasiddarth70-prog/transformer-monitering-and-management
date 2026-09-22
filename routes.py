import io
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session, send_file
from werkzeug.security import check_password_hash, generate_password_hash
from models import get_db_connection
from config import Config
from datetime import datetime, timedelta
import csv

routes = Blueprint('routes', __name__)

def execute_query(query, params=(), fetchone=False, fetchall=False, commit=False):
    """Generic query runner compatible with both MySQL and SQLite."""
    conn, db_type = get_db_connection()
    cursor = conn.cursor()
    
    # Adjust placeholders if sqlite
    if db_type == 'sqlite':
        query = query.replace('%s', '?')
        
    cursor.execute(query, params)
    
    result = None
    if fetchone:
        row = cursor.fetchone()
        if row and db_type == 'sqlite':
            result = dict(row)
        elif row and db_type == 'mysql':
            columns = [col[0] for col in cursor.description]
            result = dict(zip(columns, row))
    elif fetchall:
        rows = cursor.fetchall()
        if db_type == 'sqlite':
            result = [dict(r) for r in rows]
        elif db_type == 'mysql':
            columns = [col[0] for col in cursor.description]
            result = [dict(zip(columns, r)) for r in rows]
            
    if commit:
        conn.commit()
        
    conn.close()
    return result

def is_logged_in():
    return 'username' in session

# ----------------- PAGE ROUTES ----------------- #

@routes.route('/')
def home():
    if is_logged_in():
        return redirect(url_for('routes.dashboard'))
    return redirect(url_for('routes.login_page'))

@routes.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'GET':
        if is_logged_in():
            return redirect(url_for('routes.dashboard'))
        return render_template('login.html')
        
    data = request.form if request.form else request.get_json(silent=True)
    username = data.get('username') if data else None
    password = data.get('password') if data else None
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and Password required'}), 400
        
    user = execute_query("SELECT * FROM Users WHERE username = %s", (username,), fetchone=True)
    
    if user and check_password_hash(user['password_hash'], password):
        session['username'] = user['username']
        session['role'] = user.get('role', 'Admin')
        
        # Log successful login
        execute_query("INSERT INTO Login_History (username, status) VALUES (%s, %s)",
                      (username, 'SUCCESS'), commit=True)
                      
        if request.is_json:
            return jsonify({'success': True, 'redirect': url_for('routes.dashboard')})
        return redirect(url_for('routes.dashboard'))
    else:
        execute_query("INSERT INTO Login_History (username, status) VALUES (%s, %s)",
                      (username, 'FAILED'), commit=True)
        if request.is_json:
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
        return render_template('login.html', error='Invalid username or password')

@routes.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('routes.login_page'))

@routes.route('/dashboard')
def dashboard():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('dashboard.html')

@routes.route('/transformers')
def transformers():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('transformers.html')

@routes.route('/add_transformer')
def add_transformer_page():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('add_transformer.html')

@routes.route('/live_monitoring')
def live_monitoring():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('live_monitoring.html')

@routes.route('/transformer_details/<t_id>')
def transformer_details(t_id):
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('transformer_details.html', transformer_id=t_id)

@routes.route('/graphs')
def graphs():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('graphs.html')

@routes.route('/history')
def history_page():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('history.html')

@routes.route('/alerts')
def alerts_page():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('alerts.html')

@routes.route('/settings')
def settings_page():
    if not is_logged_in():
        return redirect(url_for('routes.login_page'))
    return render_template('settings.html')


# ----------------- REST API ENDPOINTS ----------------- #

@routes.route('/api/update', methods=['POST'])
def esp32_update():
    """Receives JSON telemetric data from ESP32 nodes."""
    data = request.get_json(silent=True)
    if not data:
        print("[API /api/update ERROR] Invalid or missing JSON payload received.")
        return jsonify({'status': 'error', 'message': 'Invalid or missing JSON payload'}), 400
        
    transformer_id = data.get('transformer_id')
    if not transformer_id:
        print("[API /api/update ERROR] Missing transformer_id in JSON payload.")
        return jsonify({'status': 'error', 'message': 'transformer_id required'}), 400

    try:
        voltage = float(data.get('voltage', 0))
        current = float(data.get('current', 0))
        temperature = float(data.get('temperature', 0))
    except (ValueError, TypeError) as e:
        print(f"[API /api/update ERROR] Invalid numerical values: {e}")
        return jsonify({'status': 'error', 'message': f'Invalid numerical sensor values: {str(e)}'}), 400

    # Parse Oil level (handles both oil_level int/float e.g. 75 or oil string "NORMAL"/"LOW")
    raw_oil = data.get('oil_level', data.get('oil', 'NORMAL'))
    if isinstance(raw_oil, (int, float)):
        oil_level = float(raw_oil)
        oil_str = 'LOW' if oil_level < 20 else 'NORMAL'
    else:
        oil_str = str(raw_oil).upper()
        oil_level = 15.0 if oil_str == 'LOW' else 75.0

    # Parse Flame / Fire (handles both boolean e.g. false/true or string "YES"/"NO")
    raw_flame = data.get('fire', data.get('flame', 'NO'))
    if isinstance(raw_flame, bool):
        fire_flag = 1 if raw_flame else 0
        flame_str = 'YES' if raw_flame else 'NO'
    elif isinstance(raw_flame, (int, float)):
        fire_flag = 1 if raw_flame > 0 else 0
        flame_str = 'YES' if fire_flag == 1 else 'NO'
    else:
        flame_str = str(raw_flame).upper()
        fire_flag = 1 if flame_str in ['YES', 'TRUE', '1'] else 0

    # Calculate Power in kW (Power = V * I * PF / 1000, assuming PF=0.9)
    power_kw = round((voltage * current * 0.9) / 1000.0, 2)
    
    # Evaluate Health Status & Alerts
    health_status = 'Healthy'
    alerts_triggered = []
    
    if voltage > Config.VOLTAGE_MAX:
        health_status = 'Warning'
        alerts_triggered.append(('OVER_VOLTAGE', f'Voltage ({voltage}V) exceeded upper threshold ({Config.VOLTAGE_MAX}V)', 'Critical' if voltage > 260 else 'Warning'))
    elif voltage < Config.VOLTAGE_MIN:
        health_status = 'Warning'
        alerts_triggered.append(('UNDER_VOLTAGE', f'Voltage ({voltage}V) below threshold ({Config.VOLTAGE_MIN}V)', 'Warning'))
        
    if temperature > Config.TEMP_MAX:
        health_status = 'Critical' if temperature > 75 else 'Warning'
        alerts_triggered.append(('HIGH_TEMPERATURE', f'Temperature ({temperature}°C) exceeded maximum threshold ({Config.TEMP_MAX}°C)', 'Critical' if temperature > 75 else 'Warning'))
        
    if oil_str == 'LOW' or oil_level < 20.0:
        health_status = 'Critical'
        alerts_triggered.append(('OIL_LEVEL_LOW', f'Transformer oil level is critically LOW ({oil_level}%)', 'Critical'))
        
    if flame_str == 'YES' or fire_flag == 1:
        health_status = 'Critical'
        alerts_triggered.append(('FLAME_DETECTED', 'CRITICAL FIRE/FLAME DETECTED ON TRANSFORMER NODE', 'Critical'))
        
    # Upsert Transformer T001 record (Ensures T001 is updated, never duplicated)
    existing_t = execute_query("SELECT * FROM Transformers WHERE transformer_id = %s", (transformer_id,), fetchone=True)
    if not existing_t:
        execute_query('''
            INSERT INTO Transformers (transformer_id, name, location, capacity, installation_date, esp32_device_id, description, status, health_status)
            VALUES (%s, %s, %s, %s, CURRENT_DATE, %s, %s, %s, %s)
        ''', (transformer_id, f'Substation Alpha ({transformer_id})', 'Main Grid', '500 kVA', f'ESP32_{transformer_id}', 'Primary Transformer Node', 'Active', health_status), commit=True)
    else:
        execute_query('''
            UPDATE Transformers SET health_status = %s, last_updated = CURRENT_TIMESTAMP
            WHERE transformer_id = %s
        ''', (health_status, transformer_id), commit=True)

    # Insert historical sensor telemetry reading
    execute_query('''
        INSERT INTO Sensor_Data (transformer_id, voltage, current, temperature, oil, oil_level, flame, fire, health_status, power_kw)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ''', (transformer_id, voltage, current, temperature, oil_str, oil_level, flame_str, fire_flag, health_status, power_kw), commit=True)
    
    # Insert any generated alerts
    for alert_type, message, severity in alerts_triggered:
        execute_query('''
            INSERT INTO Alert_History (transformer_id, alert_type, alert_message, severity)
            VALUES (%s, %s, %s, %s)
        ''', (transformer_id, alert_type, message, severity), commit=True)

    print(f"[API /api/update SUCCESS] Logged telemetry for {transformer_id}: {voltage}V, {current}A, {temperature}°C, Health={health_status}")

    return jsonify({
        'status': 'success',
        'message': 'Telemetry logged successfully',
        'transformer_id': transformer_id,
        'health_status': health_status,
        'alerts_generated': len(alerts_triggered)
    }), 200

@routes.route('/api/transformer/<t_id>', methods=['GET'])
def get_single_transformer(t_id):
    """Returns details and latest telemetry for a specific transformer (e.g. T001)."""
    t = execute_query("SELECT * FROM Transformers WHERE transformer_id = %s", (t_id,), fetchone=True)
    if not t:
        return jsonify({'status': 'error', 'message': f'Transformer {t_id} not found'}), 404
        
    latest = execute_query("SELECT * FROM Sensor_Data WHERE transformer_id = %s ORDER BY id DESC LIMIT 1", (t_id,), fetchone=True)
    t_dict = dict(t)
    t_dict['latest_telemetry'] = latest
    return jsonify(t_dict)

@routes.route('/api/transformer/<t_id>/telemetry', methods=['GET'])
def get_transformer_telemetry_history(t_id):
    """Returns telemetry history array specifically for T001."""
    limit = request.args.get('limit', 100, type=int)
    history = execute_query("SELECT * FROM Sensor_Data WHERE transformer_id = %s ORDER BY id ASC LIMIT %s", (t_id, limit), fetchall=True) or []
    return jsonify(history)

@routes.route('/api/latest', methods=['GET'])
def get_latest_data():
    """Returns the latest sensor reading for all or a specific transformer."""
    t_id = request.args.get('transformer_id')
    if t_id:
        reading = execute_query('''
            SELECT * FROM Sensor_Data WHERE transformer_id = %s ORDER BY id DESC LIMIT 1
        ''', (t_id,), fetchone=True)
        return jsonify({'status': 'success', 'data': reading})
        
    transformers = execute_query('SELECT * FROM Transformers', fetchall=True) or []
    latest_list = []
    for t in transformers:
        reading = execute_query('''
            SELECT * FROM Sensor_Data WHERE transformer_id = %s ORDER BY id DESC LIMIT 1
        ''', (t['transformer_id'],), fetchone=True)
        t_data = dict(t)
        t_data['latest_telemetry'] = reading
        latest_list.append(t_data)
        
    return jsonify({'status': 'success', 'data': latest_list})

@routes.route('/api/dashboard_summary', methods=['GET'])
def get_dashboard_summary():
    """Provides overall stats for the dashboard counters."""
    transformers = execute_query('SELECT * FROM Transformers', fetchall=True) or []
    
    total = len(transformers)
    healthy = sum(1 for t in transformers if t.get('health_status') == 'Healthy')
    warning = sum(1 for t in transformers if t.get('health_status') == 'Warning')
    critical = sum(1 for t in transformers if t.get('health_status') == 'Critical')
    active_count = sum(1 for t in transformers if t.get('status') == 'Active')
    inactive_count = total - active_count
    
    # Recent alerts count
    alerts = execute_query('SELECT * FROM Alert_History ORDER BY id DESC LIMIT 50', fetchall=True) or []
    
    return jsonify({
        'status': 'success',
        'summary': {
            'total': total,
            'active': active_count,
            'inactive': inactive_count,
            'healthy': healthy,
            'warning': warning,
            'critical': critical,
            'alerts_count': len(alerts)
        },
        'alerts': alerts[:5]
    })

@routes.route('/api/history', methods=['GET'])
def get_history_data():
    t_id = request.args.get('transformer_id', 'T001')
    
    query = "SELECT * FROM Sensor_Data WHERE transformer_id = %s ORDER BY id DESC LIMIT 200"
    history = execute_query(query, (t_id,), fetchall=True) or []
    return jsonify({'status': 'success', 'data': history})

@routes.route('/api/transformers', methods=['GET'])
def get_transformers():
    transformers = execute_query('SELECT * FROM Transformers', fetchall=True) or []
    return jsonify({'status': 'success', 'data': transformers})

@routes.route('/api/add_transformer', methods=['POST'])
def add_transformer():
    data = request.get_json(silent=True) or request.form
    t_id = data.get('transformer_id')
    name = data.get('name')
    location = data.get('location')
    capacity = data.get('capacity')
    install_date = data.get('installation_date', '')
    esp32_id = data.get('esp32_device_id')
    desc = data.get('description', '')
    status = data.get('status', 'Active')

    if not t_id or not name or not esp32_id:
        return jsonify({'status': 'error', 'message': 'Transformer ID, Name & ESP32 ID required'}), 400

    try:
        execute_query('''
            INSERT INTO Transformers (transformer_id, name, location, capacity, installation_date, esp32_device_id, description, status, health_status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (t_id, name, location, capacity, install_date, esp32_id, desc, status, 'Healthy'), commit=True)
        return jsonify({'status': 'success', 'message': 'Transformer registered successfully'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Database error: {str(e)}'}), 400

@routes.route('/api/update_transformer', methods=['PUT', 'POST'])
def update_transformer():
    data = request.get_json(silent=True) or request.form
    t_id = data.get('transformer_id')
    if not t_id:
        return jsonify({'status': 'error', 'message': 'transformer_id required'}), 400
        
    execute_query('''
        UPDATE Transformers 
        SET name = %s, location = %s, capacity = %s, esp32_device_id = %s, description = %s, status = %s
        WHERE transformer_id = %s
    ''', (data.get('name'), data.get('location'), data.get('capacity'), data.get('esp32_device_id'), data.get('description'), data.get('status'), t_id), commit=True)
    
    return jsonify({'status': 'success', 'message': 'Transformer updated successfully'})

@routes.route('/api/delete_transformer', methods=['DELETE', 'POST'])
def delete_transformer():
    data = request.get_json(silent=True) or request.form
    t_id = data.get('transformer_id')
    if not t_id:
        return jsonify({'status': 'error', 'message': 'transformer_id required'}), 400
        
    execute_query('DELETE FROM Transformers WHERE transformer_id = %s', (t_id,), commit=True)
    return jsonify({'status': 'success', 'message': 'Transformer deleted successfully'})

@routes.route('/api/export_csv', methods=['GET'])
def export_csv():
    history = execute_query('SELECT * FROM Sensor_Data ORDER BY id DESC LIMIT 500', fetchall=True) or []
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Transformer ID', 'Voltage (V)', 'Current (A)', 'Temp (°C)', 'Oil', 'Flame', 'Health Status', 'Power (kW)', 'Timestamp'])
    
    for r in history:
        writer.writerow([r['id'], r['transformer_id'], r['voltage'], r['current'], r['temperature'], r['oil'], r['flame'], r['health_status'], r.get('power_kw', 0), r['timestamp']])
        
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='transformer_sensor_history.csv'
    )
