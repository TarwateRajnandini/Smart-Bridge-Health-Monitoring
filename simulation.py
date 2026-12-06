"""
Smart Bridge Health Monitoring System - Physics Simulation Engine
Mathematical simulation of traffic live loads, harmonic bridge deck vibration,
material strain (Hooke's Law + thermal expansion), and composite health index.

EDUCATIONAL DISCLAIMER:
This software is an educational simulation developed for academic physics PBL
demonstrations and does not replace certified structural engineering assessments
or commercial civil infrastructure monitoring instrumentation.
"""

import time
import math
import random
import threading
from datetime import datetime


class BridgeSimulation:
    def __init__(self):
        self._lock = threading.Lock()
        self.is_running = True
        self.is_paused = False
        self.mode = "AUTOMATIC"  # "AUTOMATIC" or "MANUAL"
        
        # Simulation tick counter and elapsed time
        self.step_count = 0
        self.start_time = time.time()
        self.last_update_time = time.time()

        # Current sensor readings
        self.traffic_load = 28.5        # % (0 - 100)
        self.vibration = 1.45           # mm/s RMS (0 - 10)
        self.strain = 420.0             # microstrain (με)
        self.temperature = 25.0         # °C (0 - 60)
        self.health_score = 92.0        # 0 - 100
        self.status = "NORMAL"          # NORMAL, WARNING, CRITICAL
        self.deck_deflection_mm = 2.1   # mm vertical displacement

        # Manual setpoints (used when mode == "MANUAL")
        self.manual_traffic = 30.0
        self.manual_vibration = 1.5
        self.manual_temperature = 25.0

        # Physical constants for simulation model (Steel-Concrete Composite Suspension Bridge)
        # Material: Structural Steel S355 / High Strength Concrete
        self.youngs_modulus_gpa = 210.0         # GPa (Steel)
        self.thermal_expansion_coeff = 12.0     # με / °C (12 x 10^-6 / °C)
        self.reference_temperature = 22.0       # °C
        self.bridge_span_meters = 250.0         # meters
        
        # Alert state tracking per sensor/metric to detect threshold crossings and recoveries
        self._alert_counter = 0
        self.condition_states = {
            'temperature': 'NORMAL',
            'vibration': 'NORMAL',
            'traffic': 'NORMAL',
            'strain': 'NORMAL',
            'health': 'NORMAL'
        }
        self.last_temp_condition = "NORMAL"

        # Active alerts list (in-memory ring buffer, latest first)
        self.active_alerts = []
        self._alert_cooldowns = {}  # {condition_key: last_triggered_timestamp}
        self._last_condition_state = {}

        # Historical buffer for live charts (last 30 samples)
        self.history = {
            'timestamps': [],
            'traffic_load': [],
            'vibration': [],
            'strain': [],
            'temperature': [],
            'health_score': []
        }
        self.max_history_length = 30

        # Prepopulate history with baseline normal state
        now = datetime.now()
        for i in range(self.max_history_length, 0, -1):
            past_time = datetime.fromtimestamp(now.timestamp() - i * 2).strftime('%H:%M:%S')
            self.history['timestamps'].append(past_time)
            self.history['traffic_load'].append(25.0 + random.uniform(-2, 2))
            self.history['vibration'].append(1.2 + random.uniform(-0.1, 0.1))
            self.history['strain'].append(410.0 + random.uniform(-5, 5))
            self.history['temperature'].append(25.0 + random.uniform(-0.2, 0.2))
            self.history['health_score'].append(93.0)

    @staticmethod
    def get_temperature_condition(temp):
        """
        Classifies temperature according to educational PBL criteria:
        | Temperature         | Condition                 | Severity |
        | Below 0°C           | FREEZING CONDITION        | CRITICAL |
        | 0°C to 5°C          | LOW TEMPERATURE WARNING   | WARNING  |
        | Above 5°C to 40°C   | NORMAL                    | NORMAL   |
        | Above 40°C to 50°C  | HIGH TEMPERATURE WARNING  | WARNING  |
        | Above 50°C to 60°C  | CRITICAL HIGH TEMPERATURE | CRITICAL |

        Boundary definitions:
        - temp < 0.0: FREEZING CONDITION
        - 0.0 <= temp <= 5.0: LOW TEMPERATURE WARNING
        - 5.0 < temp <= 40.0: NORMAL
        - 40.0 < temp <= 50.0: HIGH TEMPERATURE WARNING
        - temp > 50.0: CRITICAL HIGH TEMPERATURE

        Returns: (condition_label, severity, description, recommended_action)
        """
        if temp < 0.0:
            return (
                "FREEZING CONDITION",
                "CRITICAL",
                f"CRITICAL: Freezing temperature detected. Current temperature: {temp:.1f}°C. Possible ice and thermal stress conditions in the simulation.",
                "Activate simulated de-icing protocols and inspect contraction joints."
            )
        elif 0.0 <= temp <= 5.0:
            return (
                "LOW TEMPERATURE WARNING",
                "WARNING",
                f"WARNING: Bridge deck temperature is unusually low. Current temperature: {temp:.1f}°C. Possible thermal contraction risk in the simulated bridge.",
                "Monitor bearing pads and contraction joints for tensile strain."
            )
        elif 5.0 < temp <= 40.0:
            return (
                "NORMAL",
                "NORMAL",
                f"Bridge deck temperature is within the normal simulated operating range. Current temperature: {temp:.1f}°C.",
                "Standard environmental monitoring."
            )
        elif 40.0 < temp <= 50.0:
            return (
                "HIGH TEMPERATURE WARNING",
                "WARNING",
                f"WARNING: Bridge deck temperature is elevated. Current temperature: {temp:.1f}°C. Thermal stress risk may increase.",
                "Inspect roller bearings and expansion gaps for clearance."
            )
        else:  # temp > 50.0
            return (
                "CRITICAL HIGH TEMPERATURE",
                "CRITICAL",
                f"CRITICAL: Bridge deck temperature has exceeded the critical simulation threshold. Current temperature: {temp:.1f}°C. Immediate inspection is recommended in this simulated scenario.",
                "Conduct immediate simulated structural thermography and load assessment."
            )

    def calculate_strain(self, traffic, vibration, temp):
        """
        Structural Mechanics Strain Calculation:
        Total Strain ε_total = ε_static + ε_dynamic + ε_thermal
        - ε_static: Hooke's Law bending strain proportional to traffic live load.
        - ε_dynamic: Dynamic amplification factor caused by oscillatory vibration.
        - ε_thermal: Linear thermal expansion / contraction strain relative to T_ref = 22°C.
        """
        dead_load_strain = 210.0
        live_load_strain = (traffic / 100.0) * 650.0
        dynamic_strain = vibration * 45.0

        # Thermal expansion / contraction strain:
        delta_temp = temp - self.reference_temperature
        if delta_temp < 0:
            # Cold contraction restraint generates internal tensile strain
            thermal_strain = abs(delta_temp) * (self.thermal_expansion_coeff * 0.75)
        else:
            thermal_strain = delta_temp * self.thermal_expansion_coeff

        total_strain = dead_load_strain + live_load_strain + dynamic_strain + thermal_strain
        noise = random.gauss(0, 1.2) if self.mode == "AUTOMATIC" else 0.0
        return max(50.0, round(total_strain + noise, 1))

    def calculate_health_score(self, traffic, vibration, strain, temp):
        """
        Composite Structural Health Index (0 - 100)
        Weighted penalty model evaluating civil engineering risk factors:
        - Traffic Load Penalty (weight: 20%)
        - Vibration Severity ISO 10816 Risk (weight: 30%)
        - Strain Elastic Fatigue Limit (weight: 30%)
        - Thermal Gradient Stress (weight: 20%)
        """
        # 1. Traffic Load Penalty (0 to 100)
        if traffic <= 50.0:
            traffic_penalty = (traffic / 50.0) * 15.0
        elif traffic <= 80.0:
            traffic_penalty = 15.0 + ((traffic - 50.0) / 30.0) * 45.0
        else:
            traffic_penalty = 60.0 + ((traffic - 80.0) / 20.0) * 40.0

        # 2. Vibration Penalty (ISO 10816 Bridge Superstructure Criteria)
        if vibration <= 2.5:
            vibration_penalty = (vibration / 2.5) * 15.0
        elif vibration <= 5.0:
            vibration_penalty = 15.0 + ((vibration - 2.5) / 2.5) * 40.0
        else:
            vibration_penalty = 55.0 + min(45.0, ((vibration - 5.0) / 5.0) * 45.0)

        # 3. Strain Penalty (Microstrain relative to structural yield margin)
        if strain <= 600.0:
            strain_penalty = max(0.0, (strain - 200.0) / 400.0 * 20.0)
        elif strain <= 950.0:
            strain_penalty = 20.0 + ((strain - 600.0) / 350.0) * 45.0
        else:
            strain_penalty = 65.0 + min(35.0, ((strain - 950.0) / 400.0) * 35.0)

        # 4. Temperature Stress Penalty aligned with PBL thresholds:
        if 5.0 < temp <= 40.0:
            # Safe operating envelope
            if 18.0 <= temp <= 26.0:
                temp_penalty = 0.0
            elif temp > 26.0:
                temp_penalty = ((temp - 26.0) / 14.0) * 18.0
            else:
                temp_penalty = ((18.0 - temp) / 13.0) * 18.0
        elif 40.0 < temp <= 50.0:
            # High Temperature Warning (Penalty: 52 to 68)
            temp_penalty = 52.0 + ((temp - 40.0) / 10.0) * 16.0
        elif temp > 50.0:
            # Critical High Temperature (Penalty: 88 to 100)
            temp_penalty = 88.0 + min(12.0, ((temp - 50.0) / 10.0) * 12.0)
        elif 0.0 <= temp <= 5.0:
            # Low Temperature Warning (Penalty: 52 to 68)
            temp_penalty = 52.0 + ((5.0 - temp) / 5.0) * 16.0
        else:
            # Freezing Condition (< 0°C) (Penalty: 88 to 100)
            temp_penalty = 88.0 + min(12.0, abs(temp) * 3.0)

        total_risk = (
            0.20 * traffic_penalty +
            0.30 * vibration_penalty +
            0.30 * strain_penalty +
            0.20 * temp_penalty
        )

        health = max(0.0, min(100.0, 100.0 - total_risk))

        # Enforce structural integrity thresholds for thermal extremes:
        if temp > 50.0 or temp < 0.0:
            # Critical high / freezing condition requires health score to fall in CRITICAL range (< 40)
            health = min(health, 38.0 - min(10.0, max(0.0, temp - 50.0) * 0.8))
        elif (40.0 < temp <= 50.0) or (0.0 <= temp <= 5.0):
            # Warning condition must not reflect NORMAL health (maximum 65.0)
            health = min(health, 65.0)

        # Status categorization according to PBL specification
        if health >= 70.0:
            status = "NORMAL"
        elif health >= 40.0:
            status = "WARNING"
        else:
            status = "CRITICAL"

        return round(health, 1), status

    def evaluate_alerts(self, traffic, vibration, strain, temp, health, status):
        """
        Evaluate physical thresholds and produce intelligent, debounced alerts.
        Uses full state-machine transition tracking across all 5 telemetry domains
        (Temperature, Vibration, Traffic Load, Structural Strain, and Bridge Health).
        Guarantees:
        1. Instant alert on threshold crossings (NORMAL -> WARNING, WARNING -> CRITICAL).
        2. Instant recovery notifications on return to normal condition.
        3. Zero duplicate alert spamming when a condition remains unchanged.
        4. Unique alert IDs and structured sensor telemetry payloads.
        """
        new_alerts = []
        now_ts = time.time()
        time_str = datetime.now().strftime('%H:%M:%S')
        iso_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        def create_alert(code, title, sev, sensor_type, val, unit, reading_str, desc, act):
            self._alert_counter += 1
            alert_id = f"alert_{int(now_ts * 1000)}_{self._alert_counter}"
            return {
                'id': alert_id,
                'alert_type': code,
                'title': title,
                'severity': sev,
                'sensor_type': sensor_type,
                'value': val,
                'unit': unit,
                'reading': reading_str,
                'temperature': round(temp, 1),
                'description': desc,
                'recommended_action': act,
                'time': time_str,
                'timestamp': iso_timestamp
            }

        # ==========================================
        # 1. TEMPERATURE ALERT STATE MACHINE
        # ==========================================
        temp_cond, temp_sev, temp_desc, temp_action = self.get_temperature_condition(temp)
        prev_temp = self.condition_states.get('temperature', 'NORMAL')

        if temp_cond != prev_temp:
            if temp_cond == "NORMAL":
                if prev_temp in [
                    "LOW TEMPERATURE WARNING", "HIGH TEMPERATURE WARNING",
                    "CRITICAL HIGH TEMPERATURE", "FREEZING CONDITION"
                ]:
                    new_alerts.append(create_alert(
                        code='TEMP_RECOVERY_NORMAL',
                        title='TEMPERATURE RECOVERED',
                        sev='NORMAL',
                        sensor_type='temperature',
                        val=round(temp, 1),
                        unit='°C',
                        reading_str=f"{temp:.1f}°C",
                        desc=f"Bridge deck temperature has returned to the normal simulated range ({temp:.1f}°C). Thermal stresses stabilized.",
                        act="Resume standard environmental monitoring."
                    ))
            else:
                code_map = {
                    "LOW TEMPERATURE WARNING": ("LOW_TEMP_WARNING", "LOW TEMPERATURE WARNING"),
                    "HIGH TEMPERATURE WARNING": ("HIGH_TEMP_WARNING", "HIGH TEMPERATURE WARNING"),
                    "CRITICAL HIGH TEMPERATURE": ("CRITICAL_HIGH_TEMP", "CRITICAL HIGH TEMPERATURE"),
                    "FREEZING CONDITION": ("FREEZING_CONDITION", "FREEZING TEMPERATURE WARNING")
                }
                code, title = code_map.get(temp_cond, ('TEMP_ALERT', temp_cond))
                new_alerts.append(create_alert(
                    code=code,
                    title=title,
                    sev=temp_sev,
                    sensor_type='temperature',
                    val=round(temp, 1),
                    unit='°C',
                    reading_str=f"{temp:.1f}°C",
                    desc=temp_desc,
                    act=temp_action
                ))

            self.condition_states['temperature'] = temp_cond
            self.last_temp_condition = temp_cond

        # ==========================================
        # 2. VIBRATION ALERT STATE MACHINE
        # ==========================================
        # Normal: < 4.0 mm/s, Warning: 4.0 - 6.5 mm/s, Critical: >= 6.5 mm/s
        if vibration >= 6.5:
            current_vib = "HIGH_VIBRATION_CRITICAL"
        elif vibration >= 4.0:
            current_vib = "HIGH_VIBRATION_WARNING"
        else:
            current_vib = "NORMAL"

        prev_vib = self.condition_states.get('vibration', 'NORMAL')
        if current_vib != prev_vib:
            if current_vib == "NORMAL":
                if prev_vib in ["HIGH_VIBRATION_WARNING", "HIGH_VIBRATION_CRITICAL"]:
                    new_alerts.append(create_alert(
                        code='VIBRATION_RECOVERY',
                        title='VIBRATION RECOVERED',
                        sev='NORMAL',
                        sensor_type='vibration',
                        val=round(vibration, 2),
                        unit='mm/s',
                        reading_str=f"{vibration:.2f} mm/s",
                        desc=f"Bridge deck vibration has returned to the normal simulated range ({vibration:.2f} mm/s). Resonant oscillations damped.",
                        act="Resume standard modal vibration monitoring."
                    ))
            elif current_vib == "HIGH_VIBRATION_WARNING":
                new_alerts.append(create_alert(
                    code='HIGH_VIBRATION_WARNING',
                    title='HIGH VIBRATION WARNING',
                    sev='WARNING',
                    sensor_type='vibration',
                    val=round(vibration, 2),
                    unit='mm/s',
                    reading_str=f"{vibration:.2f} mm/s",
                    desc=f"Bridge deck vibration has increased to {vibration:.2f} mm/s. Elevated dynamic oscillation detected.",
                    act="Log oscillatory frequencies against natural modal peak."
                ))
            elif current_vib == "HIGH_VIBRATION_CRITICAL":
                new_alerts.append(create_alert(
                    code='HIGH_VIBRATION_CRITICAL',
                    title='CRITICAL VIBRATION WARNING',
                    sev='CRITICAL',
                    sensor_type='vibration',
                    val=round(vibration, 2),
                    unit='mm/s',
                    reading_str=f"{vibration:.2f} mm/s",
                    desc=f"CRITICAL: RMS Vibration measured at {vibration:.2f} mm/s. Dangerous deck resonance risk detected in simulation!",
                    act="Inspect tuned mass dampers and consider speed limits."
                ))
            self.condition_states['vibration'] = current_vib

        # ==========================================
        # 3. TRAFFIC LOAD ALERT STATE MACHINE
        # ==========================================
        # Normal: < 70.0%, Warning: 70.0% - 85.0%, Critical: >= 85.0%
        if traffic >= 85.0:
            current_traffic = "HIGH_TRAFFIC_CRITICAL"
        elif traffic >= 70.0:
            current_traffic = "HIGH_TRAFFIC_WARNING"
        else:
            current_traffic = "NORMAL"

        prev_traffic = self.condition_states.get('traffic', 'NORMAL')
        if current_traffic != prev_traffic:
            if current_traffic == "NORMAL":
                if prev_traffic in ["HIGH_TRAFFIC_WARNING", "HIGH_TRAFFIC_CRITICAL"]:
                    new_alerts.append(create_alert(
                        code='TRAFFIC_RECOVERY',
                        title='LOAD RETURNING TO NORMAL',
                        sev='NORMAL',
                        sensor_type='traffic',
                        val=round(traffic, 1),
                        unit='%',
                        reading_str=f"{traffic:.1f}%",
                        desc=f"Simulated traffic load has returned to normal range ({traffic:.1f}%). Deck stresses stabilized.",
                        act="Resume standard live load monitoring."
                    ))
            elif current_traffic == "HIGH_TRAFFIC_WARNING":
                new_alerts.append(create_alert(
                    code='HIGH_TRAFFIC_WARNING',
                    title='HIGH LOAD WARNING',
                    sev='WARNING',
                    sensor_type='traffic',
                    val=round(traffic, 1),
                    unit='%',
                    reading_str=f"{traffic:.1f}%",
                    desc=f"Simulated traffic load has reached {traffic:.1f}%. Elevated axial deck compression detected.",
                    act="Monitor midspan deflection and approach ramps."
                ))
            elif current_traffic == "HIGH_TRAFFIC_CRITICAL":
                new_alerts.append(create_alert(
                    code='HIGH_TRAFFIC_CRITICAL',
                    title='CRITICAL TRAFFIC LOAD WARNING',
                    sev='CRITICAL',
                    sensor_type='traffic',
                    val=round(traffic, 1),
                    unit='%',
                    reading_str=f"{traffic:.1f}%",
                    desc=f"CRITICAL: Severe traffic congestion with live load at {traffic:.1f}%. High axial compression detected.",
                    act="Enforce simulated vehicle metering and traffic divergence."
                ))
            self.condition_states['traffic'] = current_traffic

        # ==========================================
        # 4. STRUCTURAL STRAIN ALERT STATE MACHINE
        # ==========================================
        # Normal: < 750 με, Warning: 750 - 1050 με, Critical: >= 1050 με
        if strain >= 1050.0:
            current_strain = "HIGH_STRAIN_CRITICAL"
        elif strain >= 750.0:
            current_strain = "HIGH_STRAIN_WARNING"
        else:
            current_strain = "NORMAL"

        prev_strain = self.condition_states.get('strain', 'NORMAL')
        if current_strain != prev_strain:
            if current_strain == "NORMAL":
                if prev_strain in ["HIGH_STRAIN_WARNING", "HIGH_STRAIN_CRITICAL"]:
                    new_alerts.append(create_alert(
                        code='STRAIN_RECOVERY',
                        title='STRAIN RETURNING TO NORMAL',
                        sev='NORMAL',
                        sensor_type='strain',
                        val=round(strain, 1),
                        unit='με',
                        reading_str=f"{round(strain)} με",
                        desc=f"Superstructure strain has returned to nominal levels ({round(strain)} με). Structural elastic margin restored.",
                        act="Standard solid mechanics telemetry."
                    ))
            elif current_strain == "HIGH_STRAIN_WARNING":
                new_alerts.append(create_alert(
                    code='HIGH_STRAIN_WARNING',
                    title='STRUCTURAL STRAIN WARNING',
                    sev='WARNING',
                    sensor_type='strain',
                    val=round(strain, 1),
                    unit='με',
                    reading_str=f"{round(strain)} με",
                    desc=f"Estimated structural strain has exceeded the warning threshold at {round(strain)} με. Deck bending stress rising.",
                    act="Check strain gauge telemetry arrays."
                ))
            elif current_strain == "HIGH_STRAIN_CRITICAL":
                new_alerts.append(create_alert(
                    code='HIGH_STRAIN_CRITICAL',
                    title='CRITICAL STRUCTURAL STRAIN',
                    sev='CRITICAL',
                    sensor_type='strain',
                    val=round(strain, 1),
                    unit='με',
                    reading_str=f"{round(strain)} με",
                    desc=f"CRITICAL: Excessive mechanical strain at {round(strain)} με. Approaching structural fatigue safety limit!",
                    act="Simulate lane closure to reduce live load."
                ))
            self.condition_states['strain'] = current_strain

        # ==========================================
        # 5. OVERALL COMPOSITE HEALTH STATE MACHINE
        # ==========================================
        if health < 40.0 or status == "CRITICAL":
            current_health = "CRITICAL"
        elif health < 70.0 or status == "WARNING":
            current_health = "WARNING"
        else:
            current_health = "NORMAL"

        prev_health = self.condition_states.get('health', 'NORMAL')
        if current_health != prev_health:
            if current_health == "NORMAL":
                if prev_health in ["WARNING", "CRITICAL"]:
                    new_alerts.append(create_alert(
                        code='HEALTH_RECOVERY',
                        title='BRIDGE HEALTH RESTORED',
                        sev='NORMAL',
                        sensor_type='health',
                        val=round(health, 1),
                        unit='/ 100',
                        reading_str=f"{health:.1f} / 100",
                        desc=f"RECOVERY: Overall bridge condition returned to NORMAL (Health Score: {health:.1f}/100). Superstructure safe.",
                        act="Resume standard routine monitoring."
                    ))
            elif current_health == "WARNING":
                new_alerts.append(create_alert(
                    code='SYSTEM_WARNING_HEALTH',
                    title='OVERALL HEALTH WARNING',
                    sev='WARNING',
                    sensor_type='health',
                    val=round(health, 1),
                    unit='/ 100',
                    reading_str=f"{health:.1f} / 100",
                    desc=f"WARNING: Composite bridge health index dropped to {health:.1f}%. Elevated risk factors active.",
                    act="Review individual sensor telemetry channels."
                ))
            elif current_health == "CRITICAL":
                new_alerts.append(create_alert(
                    code='SYSTEM_CRITICAL_HEALTH',
                    title='CRITICAL BRIDGE CONDITION',
                    sev='CRITICAL',
                    sensor_type='health',
                    val=round(health, 1),
                    unit='/ 100',
                    reading_str=f"{health:.1f} / 100",
                    desc=f"CRITICAL: Superstructure health index dropped to {health:.1f}%. Immediate inspection simulated.",
                    act="Conduct full structural integrity check across all sectors."
                ))
            self.condition_states['health'] = current_health

        # Maintain last 30 in-memory alerts (latest first)
        if new_alerts:
            self.active_alerts = new_alerts + self.active_alerts
            self.active_alerts = self.active_alerts[:30]

        return new_alerts

    def step(self):
        """
        Execute one continuous simulation time-step (called every ~1 second).
        Generates smooth, physics-based dynamic changes in AUTOMATIC mode or
        maintains setpoints in MANUAL mode.
        """
        with self._lock:
            if not self.is_running or self.is_paused:
                return []

            self.step_count += 1
            t = self.step_count

            if self.mode == "AUTOMATIC":
                # Realistic traffic wave simulation
                wave1 = 18.0 * math.sin(t * 0.08)
                wave2 = 9.0 * math.sin(t * 0.22)
                stochastic = random.gauss(0, 3.2)
                burst = 22.0 if (t % 70) in range(25, 45) else 0.0
                raw_traffic = 35.0 + wave1 + wave2 + burst + stochastic
                self.traffic_load = max(5.0, min(98.0, raw_traffic))

                # Dynamic vibration
                traffic_vib_influence = (self.traffic_load / 100.0) ** 1.35 * 6.5
                harmonic_osc = 0.65 * math.sin(t * 0.45)
                micro_flutter = random.uniform(-0.15, 0.2)
                ambient_base = 0.55
                raw_vib = ambient_base + traffic_vib_influence + harmonic_osc + micro_flutter
                self.vibration = max(0.2, min(9.9, raw_vib))

                # Temperature: environmental diurnal drift
                day_cycle = 7.0 * math.sin(t * 0.015)
                temp_noise = random.uniform(-0.1, 0.1)
                self.temperature = max(0.0, min(60.0, 26.0 + day_cycle + temp_noise))

            else:
                # MANUAL MODE: lock to manual setpoints
                self.traffic_load = self.manual_traffic
                self.vibration = self.manual_vibration
                self.temperature = self.manual_temperature

            # Calculate mechanical and thermal strain based on solid mechanics
            self.strain = self.calculate_strain(self.traffic_load, self.vibration, self.temperature)

            # Calculate composite bridge health score and status
            self.health_score, self.status = self.calculate_health_score(
                self.traffic_load, self.vibration, self.strain, self.temperature
            )

            # Simulated physical deck deflection in mm
            self.deck_deflection_mm = round((self.traffic_load / 100.0) * 28.0 + (self.vibration / 10.0) * 12.0, 1)

            # Evaluate alerts
            new_alerts = self.evaluate_alerts(
                self.traffic_load, self.vibration, self.strain, self.temperature,
                self.health_score, self.status
            )

            # Update historical ring buffers
            self._record_history_sample()

            return new_alerts

    def _record_history_sample(self):
        """Append or update current state in the 30-sample historical buffer."""
        now_time = datetime.now().strftime('%H:%M:%S')
        if self.history['timestamps'] and self.history['timestamps'][-1] == now_time:
            self.history['traffic_load'][-1] = round(self.traffic_load, 1)
            self.history['vibration'][-1] = round(self.vibration, 2)
            self.history['strain'][-1] = round(self.strain, 1)
            self.history['temperature'][-1] = round(self.temperature, 1)
            self.history['health_score'][-1] = round(self.health_score, 1)
        else:
            self.history['timestamps'].append(now_time)
            self.history['traffic_load'].append(round(self.traffic_load, 1))
            self.history['vibration'].append(round(self.vibration, 2))
            self.history['strain'].append(round(self.strain, 1))
            self.history['temperature'].append(round(self.temperature, 1))
            self.history['health_score'].append(round(self.health_score, 1))

        if len(self.history['timestamps']) > self.max_history_length:
            for k in self.history:
                self.history[k] = self.history[k][-self.max_history_length:]

    def set_manual_controls(self, traffic=None, vibration=None, temperature=None):
        """
        Update manual control slider values, immediately recalculate structural
        mechanics, health score, and evaluate alerts. Automatically switches mode to MANUAL.
        """
        with self._lock:
            if traffic is not None:
                self.manual_traffic = max(0.0, min(100.0, float(traffic)))
                self.traffic_load = self.manual_traffic
            if vibration is not None:
                self.manual_vibration = max(0.0, min(10.0, float(vibration)))
                self.vibration = self.manual_vibration
            if temperature is not None:
                self.manual_temperature = max(-20.0, min(60.0, float(temperature)))
                self.temperature = self.manual_temperature

            # Always switch mode to MANUAL when manual controls are set
            self.mode = "MANUAL"

            self.strain = self.calculate_strain(self.traffic_load, self.vibration, self.temperature)
            self.health_score, self.status = self.calculate_health_score(
                self.traffic_load, self.vibration, self.strain, self.temperature
            )
            self.deck_deflection_mm = round((self.traffic_load / 100.0) * 28.0 + (self.vibration / 10.0) * 12.0, 1)

            # Record sample into history immediately so manual updates are graphed at once
            self._record_history_sample()

            new_alerts = self.evaluate_alerts(
                self.traffic_load, self.vibration, self.strain, self.temperature,
                self.health_score, self.status
            )
            return new_alerts

    def set_mode(self, mode):
        """Switch between AUTOMATIC and MANUAL simulation modes."""
        with self._lock:
            if mode.upper() in ["AUTOMATIC", "MANUAL"]:
                self.mode = mode.upper()
                if self.mode == "MANUAL":
                    self.traffic_load = self.manual_traffic
                    self.vibration = self.manual_vibration
                    self.temperature = self.manual_temperature
                    self.strain = self.calculate_strain(self.traffic_load, self.vibration, self.temperature)
                    self.health_score, self.status = self.calculate_health_score(
                        self.traffic_load, self.vibration, self.strain, self.temperature
                    )
                    self._record_history_sample()
                    return self.evaluate_alerts(
                        self.traffic_load, self.vibration, self.strain, self.temperature,
                        self.health_score, self.status
                    )
            return []

    def pause(self):
        """Pause simulation execution."""
        with self._lock:
            self.is_paused = True

    def resume(self):
        """Resume paused simulation execution."""
        with self._lock:
            self.is_paused = False

    def reset(self):
        """Reset simulation to initial baseline state."""
        with self._lock:
            self.step_count = 0
            self.is_paused = False
            self.mode = "AUTOMATIC"
            self.traffic_load = 28.5
            self.vibration = 1.45
            self.temperature = 25.0
            self.manual_traffic = 30.0
            self.manual_vibration = 1.5
            self.manual_temperature = 25.0
            self.last_temp_condition = "NORMAL"
            self.condition_states = {
                'temperature': 'NORMAL',
                'vibration': 'NORMAL',
                'traffic': 'NORMAL',
                'strain': 'NORMAL',
                'health': 'NORMAL'
            }
            self.strain = self.calculate_strain(self.traffic_load, self.vibration, self.temperature)
            self.health_score, self.status = self.calculate_health_score(
                self.traffic_load, self.vibration, self.strain, self.temperature
            )
            self.deck_deflection_mm = 2.1
            self.active_alerts.clear()
            self._alert_cooldowns.clear()
            self._last_condition_state.clear()

    def get_state(self):
        """Return full snapshot of current simulation readings."""
        with self._lock:
            temp_cond, temp_sev, temp_desc, temp_action = self.get_temperature_condition(self.temperature)
            return {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'is_running': self.is_running,
                'is_paused': self.is_paused,
                'mode': self.mode,
                'step_count': self.step_count,
                'traffic_load': round(self.traffic_load, 1),
                'vibration': round(self.vibration, 2),
                'strain': round(self.strain, 1),
                'temperature': round(self.temperature, 1),
                'temperature_condition': temp_cond,
                'temperature_severity': temp_sev,
                'temperature_description': temp_desc,
                'temperature_action': temp_action,
                'health_score': round(self.health_score, 1),
                'status': self.status,
                'deck_deflection_mm': self.deck_deflection_mm,
                'manual_controls': {
                    'traffic': round(self.manual_traffic, 1),
                    'vibration': round(self.manual_vibration, 2),
                    'temperature': round(self.manual_temperature, 1)
                },
                'history': self.history,
                'alerts': self.active_alerts[:30]
            }


# Global singleton simulation instance
engine = BridgeSimulation()
