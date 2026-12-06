"""
Smart Bridge Health Monitoring System - Flask Web Application & API
Provides endpoints for live telemetry, simulation controls, experiment logging,
and data export.
"""

import os
import time
import threading
from flask import Flask, render_template, jsonify, request, Response
from simulation import engine
import database as db

app = Flask(__name__)
app.config['SECRET_KEY'] = 'smart-bridge-secret-key-2026'

# Initialize SQLite database
db.init_db()


def persist_alerts(alerts):
    """Persist new simulation alerts into SQLite with recommended actions."""
    if not alerts:
        return
    for alert in alerts:
        desc = alert.get('description', '')
        action = alert.get('recommended_action', '')
        if action and action not in desc:
            full_desc = f"{desc} [Action: {action}]"
        else:
            full_desc = desc
        db.save_alert(
            alert_type=alert.get('alert_type'),
            severity=alert.get('severity'),
            description=full_desc,
            timestamp=alert.get('timestamp')
        )


def background_simulation_loop():
    """
    Background daemon thread that advances the physics simulation engine
    every 1 second and persists critical alerts into SQLite.
    """
    while True:
        try:
            new_alerts = engine.step()
            persist_alerts(new_alerts)
        except Exception as e:
            print(f"[Simulation Worker Error]: {e}")
        time.sleep(1.0)


# Start background physics worker thread
sim_thread = threading.Thread(target=background_simulation_loop, daemon=True)
sim_thread.start()


# ==========================================
# PAGE ROUTES
# ==========================================

@app.route('/')
def index():
    """Main dashboard page."""
    return render_template('index.html')


@app.route('/about')
def about():
    """About & College PBL Physics documentation page."""
    return render_template('about.html')


# ==========================================
# REST API ENDPOINTS
# ==========================================

@app.route('/api/readings', methods=['GET'])
def get_readings():
    """Get current bridge sensor readings, health status, and live history."""
    state = engine.get_state()
    return jsonify({
        'status': 'success',
        'data': state
    })


@app.route('/api/controls/mode', methods=['POST'])
def set_mode():
    """Set simulation mode: AUTOMATIC or MANUAL."""
    data = request.get_json(silent=True) or {}
    mode = data.get('mode', 'AUTOMATIC')
    new_alerts = engine.set_mode(mode)
    persist_alerts(new_alerts)
    return jsonify({
        'status': 'success',
        'message': f'Simulation mode set to {mode}',
        'current_mode': engine.mode,
        'new_alerts': new_alerts,
        'data': engine.get_state()
    })


@app.route('/api/controls/manual', methods=['POST'])
def set_manual_controls():
    """Update manual control slider values (traffic, vibration, temperature)."""
    data = request.get_json(silent=True) or {}
    traffic = data.get('traffic')
    vibration = data.get('vibration')
    temperature = data.get('temperature')

    new_alerts = engine.set_manual_controls(traffic=traffic, vibration=vibration, temperature=temperature)
    persist_alerts(new_alerts)
    return jsonify({
        'status': 'success',
        'message': 'Manual setpoints updated successfully',
        'new_alerts': new_alerts,
        'data': engine.get_state()
    })


@app.route('/api/controls/pause', methods=['POST'])
def pause_simulation():
    """Pause the simulation engine."""
    engine.pause()
    return jsonify({
        'status': 'success',
        'message': 'Simulation paused',
        'is_paused': True
    })


@app.route('/api/controls/resume', methods=['POST'])
def resume_simulation():
    """Resume the simulation engine."""
    engine.resume()
    return jsonify({
        'status': 'success',
        'message': 'Simulation resumed',
        'is_paused': False
    })


@app.route('/api/controls/reset', methods=['POST'])
def reset_simulation():
    """Reset the simulation engine to baseline state."""
    engine.reset()
    return jsonify({
        'status': 'success',
        'message': 'Simulation reset to baseline state',
        'data': engine.get_state()
    })


# ==========================================
# ALERTS API
# ==========================================

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Retrieve active and recent alerts from memory and database."""
    db_alerts = db.get_alerts(limit=30)
    return jsonify({
        'status': 'success',
        'active_alerts': engine.active_alerts,
        'alert_history': db_alerts
    })


@app.route('/api/alerts/clear', methods=['POST'])
def clear_alerts():
    """Clear all alerts from memory and database."""
    engine.active_alerts.clear()
    engine.condition_states = {
        'temperature': 'NORMAL',
        'vibration': 'NORMAL',
        'traffic': 'NORMAL',
        'strain': 'NORMAL',
        'health': 'NORMAL'
    }
    engine.last_temp_condition = "NORMAL"
    engine._alert_cooldowns.clear()
    db.clear_alerts()
    return jsonify({
        'status': 'success',
        'message': 'All alerts cleared successfully'
    })


# ==========================================
# EXPERIMENT HISTORY API
# ==========================================

@app.route('/api/experiments', methods=['GET'])
def get_experiments():
    """Get list of saved experiment snapshots."""
    limit = request.args.get('limit', default=50, type=int)
    records = db.get_experiments(limit=limit)
    return jsonify({
        'status': 'success',
        'count': len(records),
        'records': records
    })


@app.route('/api/experiments/save', methods=['POST'])
def save_experiment():
    """Save current bridge state as an experiment snapshot."""
    data = request.get_json(silent=True) or {}
    notes = data.get('notes', 'Manual Snapshot')

    state = engine.get_state()
    record = {
        'timestamp': state['timestamp'],
        'mode': state['mode'],
        'traffic_load': state['traffic_load'],
        'vibration': state['vibration'],
        'strain': state['strain'],
        'temperature': state['temperature'],
        'health_score': state['health_score'],
        'status': state['status'],
        'notes': notes
    }

    record_id = db.save_experiment(record)
    return jsonify({
        'status': 'success',
        'message': f'Experiment snapshot #{record_id} saved successfully',
        'record_id': record_id,
        'record': record
    })


@app.route('/api/experiments/<int:record_id>', methods=['DELETE'])
def delete_experiment(record_id):
    """Delete a single experiment snapshot."""
    db.delete_experiment(record_id)
    return jsonify({
        'status': 'success',
        'message': f'Experiment snapshot #{record_id} deleted'
    })


@app.route('/api/experiments/clear', methods=['POST'])
def clear_experiments():
    """Clear all experiment history."""
    db.clear_experiments()
    return jsonify({
        'status': 'success',
        'message': 'All experiment history cleared'
    })


@app.route('/api/experiments/export', methods=['GET'])
def export_experiments():
    """Export experiment history as a downloadable CSV file."""
    csv_data = db.export_experiments_csv()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=bridge_experiment_data.csv"}
    )


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"[*] Starting Smart Bridge Health Monitoring System on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
