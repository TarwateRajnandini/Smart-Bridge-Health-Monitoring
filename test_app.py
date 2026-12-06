"""
Unit and Integration Test Suite for Smart Bridge Health Monitoring System.
Tests the Physics Simulation Engine, SQLite Database, and Flask REST API.
"""

import unittest
import json
import os
import database as db
from simulation import BridgeSimulation
from app import app


class TestBridgeHealthMonitoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db.init_db()

    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        self.sim = BridgeSimulation()

    def test_database_crud(self):
        """Test database experiment logging, retrieval, deletion, and CSV export."""
        record = {
            'timestamp': '2026-11-24 14:00:00',
            'mode': 'MANUAL',
            'traffic_load': 75.5,
            'vibration': 4.25,
            'strain': 850.0,
            'temperature': 32.0,
            'health_score': 62.5,
            'status': 'WARNING',
            'notes': 'Unit Test Snapshot'
        }
        rec_id = db.save_experiment(record)
        self.assertIsNotNone(rec_id)
        self.assertGreater(rec_id, 0)

        records = db.get_experiments(limit=10)
        self.assertTrue(any(r['id'] == rec_id for r in records))

        # Test CSV export
        csv_str = db.export_experiments_csv()
        self.assertIn('Unit Test Snapshot', csv_str)
        self.assertIn('Traffic Load (%)', csv_str)

        # Test deletion
        deleted = db.delete_experiment(rec_id)
        self.assertTrue(deleted)

    def test_simulation_physics_and_health(self):
        """Test physical mechanics and health scoring boundaries."""
        # 1. Normal conditions: 20% traffic, 1.0 mm/s vib, 22°C
        strain_normal = self.sim.calculate_strain(20.0, 1.0, 22.0)
        health_normal, status_normal = self.sim.calculate_health_score(20.0, 1.0, strain_normal, 22.0)
        self.assertGreaterEqual(health_normal, 70.0)
        self.assertEqual(status_normal, 'NORMAL')

        # 2. Warning conditions: 70% traffic, 4.0 mm/s vib, 35°C
        strain_warning = self.sim.calculate_strain(70.0, 4.0, 35.0)
        health_warning, status_warning = self.sim.calculate_health_score(70.0, 4.0, strain_warning, 35.0)
        self.assertTrue(40.0 <= health_warning < 70.0, f"Expected warning health, got {health_warning}")
        self.assertEqual(status_warning, 'WARNING')

        # 3. Critical conditions: 95% traffic, 8.5 mm/s vib, 50°C
        strain_critical = self.sim.calculate_strain(95.0, 8.5, 50.0)
        health_critical, status_critical = self.sim.calculate_health_score(95.0, 8.5, strain_critical, 50.0)
        self.assertLess(health_critical, 40.0)
        self.assertEqual(status_critical, 'CRITICAL')

    def test_simulation_mode_and_controls(self):
        """Test manual and auto switching, pause/resume, and reset."""
        self.sim.set_mode('MANUAL')
        self.assertEqual(self.sim.mode, 'MANUAL')

        self.sim.set_manual_controls(traffic=80.0, vibration=5.0, temperature=30.0)
        self.assertAlmostEqual(self.sim.traffic_load, 80.0, delta=1.0)
        self.assertAlmostEqual(self.sim.vibration, 5.0, delta=0.5)

        # Verify history buffer immediately has the updated values
        self.assertEqual(len(self.sim.history['timestamps']), 30)
        self.assertAlmostEqual(self.sim.history['traffic_load'][-1], 80.0, delta=1.0)
        self.assertAlmostEqual(self.sim.history['vibration'][-1], 5.0, delta=0.5)
        self.assertAlmostEqual(self.sim.history['temperature'][-1], 30.0, delta=1.0)

        self.sim.pause()
        self.assertTrue(self.sim.is_paused)

        self.sim.resume()
        self.assertFalse(self.sim.is_paused)

        self.sim.reset()
        self.assertEqual(self.sim.mode, 'AUTOMATIC')
        self.assertFalse(self.sim.is_paused)

    def test_flask_endpoints(self):
        """Test all Flask REST endpoints and template rendering."""
        # Page routes
        res = self.app.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'SMART BRIDGE', res.data)

        res_about = self.app.get('/about')
        self.assertEqual(res_about.status_code, 200)
        self.assertIn(b'Physics PBL', res_about.data)

        # Telemetry API
        res_readings = self.app.get('/api/readings')
        self.assertEqual(res_readings.status_code, 200)
        data = json.loads(res_readings.data)
        self.assertEqual(data['status'], 'success')
        self.assertIn('health_score', data['data'])
        self.assertIn('traffic_load', data['data'])
        self.assertIn('vibration', data['data'])
        self.assertIn('strain', data['data'])

        # Mode toggle API
        res_mode = self.app.post('/api/controls/mode', json={'mode': 'MANUAL'})
        self.assertEqual(res_mode.status_code, 200)

        # Manual setpoint API
        res_manual = self.app.post('/api/controls/manual', json={
            'traffic': 65.0,
            'vibration': 3.5,
            'temperature': 28.0
        })
        self.assertEqual(res_manual.status_code, 200)

        # Pause & Resume API
        res_pause = self.app.post('/api/controls/pause')
        self.assertEqual(res_pause.status_code, 200)
        res_resume = self.app.post('/api/controls/resume')
        self.assertEqual(res_resume.status_code, 200)

        # Alerts API
        res_alerts = self.app.get('/api/alerts')
        self.assertEqual(res_alerts.status_code, 200)

        # Experiment Save, Get, Export, Clear
        res_save = self.app.post('/api/experiments/save', json={'notes': 'Automated API Test Snapshot'})
        self.assertEqual(res_save.status_code, 200)
        save_data = json.loads(res_save.data)
        rec_id = save_data['record_id']

        res_list = self.app.get('/api/experiments')
        self.assertEqual(res_list.status_code, 200)

        res_export = self.app.get('/api/experiments/export')
        self.assertEqual(res_export.status_code, 200)
        self.assertIn(b'Automated API Test Snapshot', res_export.data)

        res_del = self.app.delete(f'/api/experiments/{rec_id}')
        self.assertEqual(res_del.status_code, 200)

    def test_temperature_control_and_alerts(self):
        """Test exact PBL temperature conditions, health score impacts, and smart alert lifecycle."""
        sim = BridgeSimulation()

        # Test 1: 2°C — LOW TEMPERATURE WARNING
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=2.0)
        cond1, sev1, desc1, act1 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond1, "LOW TEMPERATURE WARNING")
        self.assertEqual(sev1, "WARNING")
        self.assertEqual(sim.status, "WARNING")
        self.assertTrue(40.0 <= sim.health_score < 70.0)
        self.assertTrue(any(a['alert_type'] == 'LOW_TEMP_WARNING' for a in sim.active_alerts))

        # Test 2: 20°C — NORMAL
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=20.0)
        cond2, sev2, desc2, act2 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond2, "NORMAL")
        self.assertEqual(sev2, "NORMAL")
        self.assertEqual(sim.status, "NORMAL")
        self.assertGreaterEqual(sim.health_score, 70.0)
        # Verify recovery alert from low temp warning
        self.assertTrue(any(a['alert_type'] == 'TEMP_RECOVERY_NORMAL' for a in sim.active_alerts))

        # Test 3: 35°C — NORMAL
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=35.0)
        cond3, sev3, desc3, act3 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond3, "NORMAL")
        self.assertEqual(sev3, "NORMAL")
        self.assertEqual(sim.status, "NORMAL")
        self.assertGreaterEqual(sim.health_score, 70.0)

        # Test 4: 43°C — HIGH TEMPERATURE WARNING
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=43.0)
        cond4, sev4, desc4, act4 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond4, "HIGH TEMPERATURE WARNING")
        self.assertEqual(sev4, "WARNING")
        self.assertEqual(sim.status, "WARNING")
        self.assertTrue(40.0 <= sim.health_score < 70.0)
        self.assertTrue(any(a['alert_type'] == 'HIGH_TEMP_WARNING' for a in sim.active_alerts))

        # Test 5: 55°C — CRITICAL HIGH TEMPERATURE
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=55.0)
        cond5, sev5, desc5, act5 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond5, "CRITICAL HIGH TEMPERATURE")
        self.assertEqual(sev5, "CRITICAL")
        self.assertEqual(sim.status, "CRITICAL")
        self.assertLess(sim.health_score, 40.0)
        self.assertTrue(any(a['alert_type'] == 'CRITICAL_HIGH_TEMP' for a in sim.active_alerts))

        # Test 6: Return from 55°C to 25°C — RECOVERY Notification
        sim.set_manual_controls(traffic=30.0, vibration=1.5, temperature=25.0)
        cond6, sev6, desc6, act6 = sim.get_temperature_condition(sim.temperature)
        self.assertEqual(cond6, "NORMAL")
        self.assertEqual(sev6, "NORMAL")
        self.assertEqual(sim.status, "NORMAL")
        self.assertGreaterEqual(sim.health_score, 70.0)
        self.assertEqual(sim.active_alerts[0]['alert_type'], 'TEMP_RECOVERY_NORMAL')

        # Test Freezing Extension: -2°C — FREEZING CONDITION
        cond_f, sev_f, desc_f, act_f = sim.get_temperature_condition(-2.0)
        self.assertEqual(cond_f, "FREEZING CONDITION")
        self.assertEqual(sev_f, "CRITICAL")

        # Test Flask API endpoint /api/controls/manual with temperature
        res = self.app.post('/api/controls/manual', json={
            'traffic': 25.0,
            'vibration': 1.0,
            'temperature': 55.0
        })
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['mode'], 'MANUAL')
        self.assertEqual(data['data']['temperature'], 55.0)
        self.assertEqual(data['data']['temperature_condition'], 'CRITICAL HIGH TEMPERATURE')
        self.assertEqual(data['data']['status'], 'CRITICAL')
        self.assertIn('new_alerts', data)

    def test_vibration_alert_lifecycle(self):
        """Test vibration warning, critical escalation, recovery, and deduplication."""
        sim = BridgeSimulation()

        # Step 1: Normal vibration (1.5 mm/s)
        sim.set_manual_controls(traffic=20.0, vibration=1.5, temperature=22.0)
        self.assertEqual(sim.condition_states['vibration'], 'NORMAL')

        # Step 2: Warning threshold (4.5 mm/s)
        alerts1 = sim.set_manual_controls(traffic=20.0, vibration=4.5, temperature=22.0)
        self.assertEqual(sim.condition_states['vibration'], 'HIGH_VIBRATION_WARNING')
        warning_alert = next((a for a in alerts1 if a['alert_type'] == 'HIGH_VIBRATION_WARNING'), None)
        self.assertIsNotNone(warning_alert)
        self.assertEqual(warning_alert['severity'], 'WARNING')
        self.assertIn('mm/s', warning_alert['reading'])
        self.assertIn('id', warning_alert)

        # Step 3: Deduplication - keeping at 4.5 mm/s must NOT produce duplicate alert
        alerts_dup = sim.set_manual_controls(traffic=20.0, vibration=4.5, temperature=22.0)
        self.assertFalse(any(a['alert_type'] == 'HIGH_VIBRATION_WARNING' for a in alerts_dup))

        # Step 4: Escalation to Critical (7.2 mm/s)
        alerts2 = sim.set_manual_controls(traffic=20.0, vibration=7.2, temperature=22.0)
        self.assertEqual(sim.condition_states['vibration'], 'HIGH_VIBRATION_CRITICAL')
        crit_alert = next((a for a in alerts2 if a['alert_type'] == 'HIGH_VIBRATION_CRITICAL'), None)
        self.assertIsNotNone(crit_alert)
        self.assertEqual(crit_alert['severity'], 'CRITICAL')

        # Step 5: Recovery to Normal (1.5 mm/s)
        alerts3 = sim.set_manual_controls(traffic=20.0, vibration=1.5, temperature=22.0)
        self.assertEqual(sim.condition_states['vibration'], 'NORMAL')
        rec_alert = next((a for a in alerts3 if a['alert_type'] == 'VIBRATION_RECOVERY'), None)
        self.assertIsNotNone(rec_alert)
        self.assertEqual(rec_alert['severity'], 'NORMAL')

    def test_traffic_load_alert_lifecycle(self):
        """Test traffic load warning, critical congestion, and recovery."""
        sim = BridgeSimulation()

        # Step 1: Normal (30%)
        sim.set_manual_controls(traffic=30.0, vibration=1.0, temperature=22.0)
        self.assertEqual(sim.condition_states['traffic'], 'NORMAL')

        # Step 2: Warning load (75%)
        alerts1 = sim.set_manual_controls(traffic=75.0, vibration=1.0, temperature=22.0)
        self.assertEqual(sim.condition_states['traffic'], 'HIGH_TRAFFIC_WARNING')
        w_alert = next((a for a in alerts1 if a['alert_type'] == 'HIGH_TRAFFIC_WARNING'), None)
        self.assertIsNotNone(w_alert)
        self.assertEqual(w_alert['severity'], 'WARNING')

        # Step 3: Critical load (90%)
        alerts2 = sim.set_manual_controls(traffic=90.0, vibration=1.0, temperature=22.0)
        self.assertEqual(sim.condition_states['traffic'], 'HIGH_TRAFFIC_CRITICAL')
        c_alert = next((a for a in alerts2 if a['alert_type'] == 'HIGH_TRAFFIC_CRITICAL'), None)
        self.assertIsNotNone(c_alert)
        self.assertEqual(c_alert['severity'], 'CRITICAL')

        # Step 4: Recovery (25%)
        alerts3 = sim.set_manual_controls(traffic=25.0, vibration=1.0, temperature=22.0)
        self.assertEqual(sim.condition_states['traffic'], 'NORMAL')
        r_alert = next((a for a in alerts3 if a['alert_type'] == 'TRAFFIC_RECOVERY'), None)
        self.assertIsNotNone(r_alert)
        self.assertEqual(r_alert['severity'], 'NORMAL')

    def test_structural_strain_and_health_alerts(self):
        """Test structural strain warnings, composite health alerts, and recovery."""
        sim = BridgeSimulation()

        # Strain is calculated from traffic, vibration, and temperature
        # Increasing traffic to 85% and vibration to 3.5 creates strain > 800 με
        alerts1 = sim.set_manual_controls(traffic=85.0, vibration=3.5, temperature=25.0)
        self.assertGreaterEqual(sim.strain, 750.0)
        strain_alert = next((a for a in alerts1 if 'STRAIN' in a['alert_type']), None)
        self.assertIsNotNone(strain_alert)

        # Extreme loading: Traffic 95%, Vibration 8.0, Temp 55°C -> Critical health
        alerts2 = sim.set_manual_controls(traffic=95.0, vibration=8.0, temperature=55.0)
        self.assertEqual(sim.status, 'CRITICAL')
        self.assertEqual(sim.condition_states['health'], 'CRITICAL')
        self.assertTrue(any(a['severity'] == 'CRITICAL' for a in alerts2))

        # Reset to baseline -> health restored
        alerts3 = sim.set_manual_controls(traffic=25.0, vibration=1.0, temperature=22.0)
        self.assertEqual(sim.status, 'NORMAL')
        self.assertEqual(sim.condition_states['health'], 'NORMAL')
        h_rec = next((a for a in alerts3 if a['alert_type'] == 'HEALTH_RECOVERY'), None)
        self.assertIsNotNone(h_rec)
        self.assertEqual(h_rec['severity'], 'NORMAL')



if __name__ == '__main__':
    unittest.main()
