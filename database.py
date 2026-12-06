"""
Smart Bridge Health Monitoring System - Database Management
Handles SQLite persistence for experiment history and system alerts.
"""

import os
import sqlite3
import csv
import io
from datetime import datetime

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
DB_PATH = os.path.join(DB_DIR, 'bridge.db')


def get_db_connection():
    """Create and return a database connection with row factory."""
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database tables if they do not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table for recorded experimental trials / snapshots
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS experiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            mode TEXT NOT NULL,
            traffic_load REAL NOT NULL,
            vibration REAL NOT NULL,
            strain REAL NOT NULL,
            temperature REAL NOT NULL,
            health_score REAL NOT NULL,
            status TEXT NOT NULL,
            notes TEXT DEFAULT ''
        )
    ''')

    # Table for structural alerts and notifications
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL
        )
    ''')

    conn.commit()
    conn.close()


def save_experiment(record):
    """Save an experiment snapshot into database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO experiments (timestamp, mode, traffic_load, vibration, strain, temperature, health_score, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        record.get('timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        record.get('mode', 'AUTOMATIC'),
        round(float(record.get('traffic_load', 0)), 1),
        round(float(record.get('vibration', 0)), 2),
        round(float(record.get('strain', 0)), 1),
        round(float(record.get('temperature', 0)), 1),
        round(float(record.get('health_score', 100)), 1),
        record.get('status', 'NORMAL'),
        record.get('notes', 'Manual Snapshot')
    ))
    conn.commit()
    record_id = cursor.lastrowid
    conn.close()
    return record_id


def get_experiments(limit=50):
    """Retrieve experiment records ordered by timestamp descending."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM experiments
        ORDER BY id DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def delete_experiment(record_id):
    """Delete a single experiment record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM experiments WHERE id = ?', (record_id,))
    conn.commit()
    conn.close()
    return True


def clear_experiments():
    """Clear all experiment records from the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM experiments')
    conn.commit()
    conn.close()
    return True


def save_alert(alert_type, severity, description, timestamp=None):
    """Record an alert in the database."""
    conn = get_db_connection()
    cursor = conn.cursor()
    if timestamp is None:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute('''
        INSERT INTO alerts (timestamp, alert_type, severity, description)
        VALUES (?, ?, ?, ?)
    ''', (timestamp, alert_type, severity, description))
    conn.commit()
    alert_id = cursor.lastrowid
    conn.close()
    return alert_id


def get_alerts(limit=50):
    """Retrieve alerts ordered by id descending."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM alerts
        ORDER BY id DESC
        LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def clear_alerts():
    """Clear all alerts."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM alerts')
    conn.commit()
    conn.close()
    return True


def export_experiments_csv():
    """Export all experiment records as a CSV string."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM experiments ORDER BY id ASC')
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'ID', 'Timestamp', 'Mode', 'Traffic Load (%)', 'Vibration (mm/s)',
        'Strain (microstrain)', 'Temperature (C)', 'Health Score', 'Status', 'Notes'
    ])
    for row in rows:
        writer.writerow([
            row['id'],
            row['timestamp'],
            row['mode'],
            row['traffic_load'],
            row['vibration'],
            row['strain'],
            row['temperature'],
            row['health_score'],
            row['status'],
            row['notes']
        ])
    return output.getvalue()
