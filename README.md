# Smart Bridge Health Monitoring System

> **College Physics Project-Based Learning (PBL) Demonstration**  
> *A 100% software-only digital twin simulation of civil infrastructure health diagnostics, structural mechanics, and real-time sensor telemetry.*

---

## 1. Executive Summary

The **Smart Bridge Health Monitoring System** is an end-to-end, full-stack educational digital twin designed for undergraduate physics and engineering mechanics courses. Modern suspension and cable-stayed bridges are constantly subjected to dynamic live traffic loads, harmonic environmental vibrations, and diurnal thermal expansion. 

Instead of requiring expensive physical microcontrollers, breadboards, or sensors (such as Arduino, ESP32, or Raspberry Pi), this project uses a pure **Python mathematical simulation engine** to model structural mechanics (Hooke's Law, damped harmonic oscillators, Euler-Bernoulli beam deflection, and thermal expansion). Telemetry data is streamed into an interactive dark-themed engineering control room dashboard featuring dynamic SVG graphics, Chart.js time-series graphs, intelligent debounced alerts, and persistent SQLite experiment logging.

> [!NOTE]
> **Educational Simulation Disclaimer:** This software is an educational simulation developed strictly for academic physics PBL demonstrations and does not replace certified structural engineering assessments or commercial civil infrastructure monitoring instrumentation.

---

## 2. Key Features

- **100% Software-Only Digital Twin:** Zero hardware required. All physical parameters are generated using solid mechanics and stochastic physics equations.
- **Interactive 2D SVG Bridge Visualizer:**
  - Dynamic deck vertical deflection (sag) proportional to traffic load and structural strain.
  - Real-time harmonic wave oscillation representing deck vibration.
  - Animated traffic vehicles (cars and trucks) that traverse the deflected deck.
  - Parabolic main suspension cables and vertical suspender hangers that deform dynamically.
  - Stress color shifting on key structural components.
- **Dual Operating Modes:**
  - **Automatic Mode:** Generates continuous stochastic traffic fluctuations, rush-hour congestion waves, harmonic vibration bursts, and diurnal thermal drift.
  - **Manual Mode:** Provides interactive sliders for Traffic Load (0–100%), Deck Vibration (0–10 mm/s), and Temperature (0–60 °C) with instantaneous recalculation of structural strain and health index.
- **Transparent Structural Health Calculation:**
  - Evaluates composite risk based on four weighted factors: Traffic (20%), Vibration ISO criteria (35%), Microstrain yield limit (35%), and Thermal stress (10%).
  - Prominent circular SVG progress gauge displaying three conditions: **NORMAL (70–100)**, **WARNING (40–69)**, and **CRITICAL (0–39)**.
- **Live Real-Time Graphs (Chart.js):**
  - Traffic Load vs. Time (%)
  - Deck Vibration RMS vs. Time (mm/s)
  - Structural Microstrain vs. Time ($\mu\varepsilon$)
  - Superstructure Temperature vs. Time (°C)
  - Composite Health Score vs. Time (0–100)
- **Intelligent Alert System:**
  - Automatic detection of critical conditions (severe congestion, dangerous resonance, plastic strain risk, thermal extremes).
  - Cooldown deduplication preventing repetitive alarm spam.
- **Persistent Experiment History (SQLite):**
  - One-click snapshot logging of telemetry trials.
  - Interactive history table with filtering, record deletion, and database clearing.
  - One-click **CSV Dataset Export** for post-lab data analysis in Excel, MATLAB, or Python.

---

## 3. Technology Stack

| Layer | Technologies | Purpose |
| :--- | :--- | :--- |
| **Backend** | Python 3.12, Flask 3.0.3, Werkzeug 3.0.3 | Web server, REST API endpoints, background simulation worker thread |
| **Simulation** | Python (`math`, `random`, `threading`) | Solid mechanics modeling, harmonic oscillation, Hooke's law, debounced alerts |
| **Database** | SQLite3 (`database.py`) | Persistent storage for experiment snapshots and alert logs |
| **Frontend UI** | HTML5, CSS3, JavaScript (Vanilla ES6+) | Responsive dark engineering control room dashboard |
| **Visualization** | SVG (Scalable Vector Graphics) | 2D dynamic animated suspension bridge with live deflection |
| **Plotting** | Chart.js 4.4.1 (CDN) | Real-time multi-sensor telemetry time-series charts |
| **Typography/Icons** | Font Awesome 6, Inter, JetBrains Mono | Professional civil engineering control room aesthetics |

---

## 4. Applied Physics Concepts & Mathematical Formulations

### A. Hooke's Law & Bending Strain
In linear elastic structural mechanics, stress ($\sigma$) is directly proportional to strain ($\varepsilon$):

$$\sigma = E \cdot \varepsilon \quad \Longleftrightarrow \quad \varepsilon = \frac{\sigma}{E}$$

For a suspension bridge deck of span length $L$ subjected to distributed live traffic load $w(t)$, the flexural bending stress at vertical distance $y$ from the neutral axis is given by the Euler-Bernoulli beam equation:

$$\sigma(x, y) = \frac{M(x) \cdot y}{I}$$

Where:
- $E = 210 \text{ GPa}$ (Young's Modulus of Structural Steel)
- $I$ = Second moment of area ($m^4$)
- $M(x)$ = Bending moment ($N \cdot m$)
- $\varepsilon$ is measured in microstrain ($\mu\varepsilon = 10^{-6} \text{ m/m}$)

In the simulation engine:
$$\varepsilon_{\text{total}} = \varepsilon_{\text{dead\_load}} + \varepsilon_{\text{live\_traffic}} + \varepsilon_{\text{vibration}} + \varepsilon_{\text{thermal}}$$

### B. Dynamic Harmonic Oscillation & Resonance
The bridge superstructure behaves as an underdamped multi-degree-of-freedom oscillator governed by:

$$m \frac{d^2 x}{dt^2} + c \frac{dx}{dt} + k x = F_0 \cos(\omega t)$$

The fundamental natural bending frequency of the 250-meter suspension span is approximated as:

$$f_n = \frac{1}{2\pi} \sqrt{\frac{k}{m}} \approx 0.42 \text{ Hz}$$

When dynamic vehicle passage frequency approaches $f_n$, the **Dynamic Amplification Factor (DAF)** increases:

$$\text{DAF} = 1.0 + \left(\frac{\text{Vibration}}{10}\right) \times 0.48$$

### C. Linear Thermal Expansion
Temperature changes induce dimensional variations and thermal stress in constrained members:

$$\Delta L = \alpha \cdot L_0 \cdot \Delta T$$
$$\varepsilon_{\text{thermal}} = \alpha \cdot (T - T_{\text{ref}})$$

Where $\alpha \approx 12.0 \times 10^{-6} / ^\circ\text{C}$ (coefficient of thermal expansion for structural steel) and $T_{\text{ref}} = 22.0 ^\circ\text{C}$.

### D. Composite Health Index Algorithm
The bridge health score ($H \in [0, 100]$) is computed using a multi-criteria penalty function:

$$H = 100 - \left( 0.20 \cdot P_{\text{traffic}} + 0.35 \cdot P_{\text{vibration}} + 0.35 \cdot P_{\text{strain}} + 0.10 \cdot P_{\text{temp}} \right)$$

Threshold classification:
- **NORMAL (70 – 100):** Bridge operates safely within design limits.
- **WARNING (40 – 69):** Elevated stress, traffic congestion, or moderate vibration.
- **CRITICAL (0 – 39):** Near-yield microstrain, excessive vibration resonance, or multi-factor failure hazard.

---

## 5. Project Directory Structure

```text
Smart-Bridge-Monitoring/
│
├── app.py                     # Flask web server and REST API routes
├── simulation.py              # Physics simulation engine and health algorithms
├── database.py                # SQLite database management and CSV export
├── requirements.txt           # Python package dependencies (Flask, Werkzeug)
├── test_app.py                # Automated unit and integration test suite
├── run.bat                    # One-click Windows batch launcher
├── README.md                  # Comprehensive documentation and PBL guide
│
├── templates/
│   ├── index.html             # Main dark engineering dashboard template
│   └── about.html             # College PBL reference and physics theory page
│
├── static/
│   ├── css/
│   │   └── style.css          # Control room styling, animations, responsive layout
│   ├── js/
│   │   ├── dashboard.js       # Master controller (polling, sliders, experiments, alerts)
│   │   ├── bridge.js          # Interactive 2D SVG bridge physics and traffic animation
│   │   └── charts.js          # Chart.js live telemetry visualizer
│   └── images/                # Static assets and icons
│
└── data/
    └── bridge.db              # SQLite persistent database (auto-created)
```

---

## 6. Installation & Quick Start

### Prerequisites
- Python 3.9 or higher (Python 3.12 recommended).
- Modern web browser (Chrome, Edge, Firefox, or Safari).

### Step 1: Open the Project Directory
Open your terminal or command prompt in the project root:
```bash
cd D:\Smart-Bridge-Monitoring
```

### Step 2: Install Required Dependencies
Install the lightweight requirements:
```bash
python -m pip install -r requirements.txt
```

### Step 3: Run the Application
Launch the Flask web server:
```bash
python app.py
```
*(On Windows, you can also double-click `run.bat` for automatic execution).*

### Step 4: Open in Web Browser
Open your browser and navigate to:
```text
http://localhost:5000
```
or
```text
http://127.0.0.1:5000
```

---

## 7. Running the Automated Test Suite

To verify all components (database CRUD, physics engine algorithms, and Flask REST endpoints):
```bash
python -m unittest test_app.py
```
Expected output:
```text
....
----------------------------------------------------------------------
Ran 4 tests in ~1.2s

OK
```

---

## 8. College PBL Demonstration Steps (Viva / Lab Presentation)

Follow this step-by-step walkthrough during your project demonstration:

1. **Overview & Baseline State:**
   - Open `http://localhost:5000`. Show the dark engineering dashboard and circular health indicator.
   - Point out that the system starts in **Automatic Mode**, with live readings updating every second.
2. **Interactive 2D Bridge Visualizer:**
   - Navigate to the **2D Bridge Simulation** section.
   - Observe moving cars and trucks on the deck.
   - Point out the vertical deflection (sag) in millimeters and harmonic deck oscillation.
3. **Live Telemetry Charts:**
   - Navigate to **Live Monitoring**.
   - Show the 5 real-time Chart.js graphs tracking Traffic Load, Vibration, Microstrain, Temperature, and Health Index over a rolling 30-second window.
4. **Demonstrating Edge Cases (Manual Mode):**
   - Click **Manual Sliders** on the top control bar or drag a slider in the Manual Panel.
   - **Test 1 (High Load):** Drag Traffic Load slider to `92%`. Observe the deck visibly sagging, microstrain exceeding $800\,\mu\varepsilon$, and a yellow **WARNING** state.
   - **Test 2 (Resonant Vibration):** Drag Vibration slider to `7.5 mm/s`. Notice the bridge vibrating vigorously, the health index dropping below 40, and the system transitioning to red **CRITICAL ALERT**.
   - **Test 3 (Thermal Stress):** Set Temperature to `52 °C`. Show the calculated thermal microstrain $\varepsilon_{\text{thermal}}$ expanding.
5. **Alert System:**
   - Navigate to **Alerts & Logs**. Show the debounced alerts with timestamps, severity badges, and engineering descriptions.
6. **Logging Experiments & CSV Export:**
   - Click **Save Snapshot** on the top bar or inside the Experiment History section.
   - Enter observation notes (e.g., *"Trial 4: High Dynamic Vibration Resonance"*).
   - Show the newly recorded row in the SQLite table.
   - Click **Export CSV** to download `bridge_experiment_data.csv` and show the recorded dataset.
7. **Theory Reference:**
   - Click **About & Physics** in the top navigation bar to showcase the Hooke's Law derivations, DAF equations, and educational documentation.

---

## 9. REST API Reference

| Endpoint | Method | Description | Payload Example |
| :--- | :--- | :--- | :--- |
| `/api/readings` | `GET` | Fetches current sensor readings, health status, and history | None |
| `/api/controls/mode` | `POST` | Toggles simulation mode | `{"mode": "AUTOMATIC"}` or `{"mode": "MANUAL"}` |
| `/api/controls/manual` | `POST` | Injects manual slider setpoints | `{"traffic": 85.0, "vibration": 5.2, "temperature": 30.0}` |
| `/api/controls/pause` | `POST` | Pauses simulation clock | None |
| `/api/controls/resume` | `POST` | Resumes simulation clock | None |
| `/api/controls/reset` | `POST` | Resets bridge to baseline normal state | None |
| `/api/alerts` | `GET` | Retrieves active and historical alerts | None |
| `/api/alerts/clear` | `POST` | Clears alert buffer and database | None |
| `/api/experiments` | `GET` | Retrieves list of recorded snapshots | `?limit=50` (optional) |
| `/api/experiments/save` | `POST` | Saves current telemetry state as snapshot | `{"notes": "Trial 1"}` |
| `/api/experiments/<id>` | `DELETE` | Deletes a single experiment snapshot | None |
| `/api/experiments/clear`| `POST` | Clears all experiment history | None |
| `/api/experiments/export`| `GET` | Downloads experiment history as CSV file | None |

---

## 10. Future Scope & Civil Engineering Extensions

1. **Finite Element Method (FEM) Integration:** Extend the 1D beam bending simulation to a 2D/3D matrix displacement method for multi-span continuous bridges.
2. **Aeroelastic Flutter Modeling:** Simulate wind tunnel aerodynamic flutter (as occurred in the Tacoma Narrows Bridge disaster).
3. **Machine Learning Anomaly Detection:** Implement an Isolation Forest or LSTM autoencoder in Python to predict structural fatigue before critical limits are breached.
4. **Multi-Sensor Triangulation:** Model acoustic emission sensors and fiber Bragg grating (FBG) optical sensors for crack propagation localization.
5. **Mobile Responsive App / PWA:** Convert the dashboard into an offline-first Progressive Web App for field civil inspectors.

---

*Developed for College Physics Project-Based Learning (PBL).*
