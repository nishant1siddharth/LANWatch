# LANWatch – Local Network Device Discovery System

> **Cybersecurity & Networking Project** | Medium Complexity  
> Student: **\<YOUR NAME\>** | **\<YOUR COLLEGE\>**

---

## Overview

LANWatch is a web application that discovers devices on an **authorized** local network,
identifies them by IP/MAC address, vendor, and hostname, tracks their online/offline status,
and presents everything in a clean, responsive dashboard.

It is built for education and authorized use only. See [Ethical Use](#ethical-use-disclaimer).

---

## Features

| Feature | Description |
|---|---|
| ARP Device Discovery | Passive ARP sweep (Scapy + fallback ping+ARP table) |
| IP & MAC Identification | Real-time scan results stored in SQLite |
| Vendor Lookup | Offline OUI CSV → manufacturer name |
| Hostname Resolution | Reverse DNS via socket |
| Device Type Guessing | Keyword matching on vendor/hostname |
| Trust Management | Mark devices Trusted / Unknown / Untrusted |
| Unknown Device Detection | Auto-flag new devices with alerts |
| Network Change Detection | Diff new vs previous scan (new, missing, IP-changed) |
| Activity Timeline | First-seen, online/offline events, trust changes per device |
| Interactive Dashboard | Stat cards + 4 Chart.js charts |
| Network Topology Map | vis-network graph, colored by trust status |
| Alert System | Per-event alerts with severity badges and toast notifications |
| Scan History | Full history with per-scan diff view |
| CSV Export | Devices + scan history exports |
| PDF Report | ReportLab-generated multi-section report |
| Demo Mode | Realistic synthetic devices — works without a real LAN |
| Background Scanning | Non-blocking scan thread; live progress bar |
| Scheduler | Optional auto-scan via APScheduler |

---

## Tech Stack

- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js, vis-network
- **Backend:** Python 3.10+, Flask, Flask-Login, Flask-WTF
- **Database:** SQLite + SQLAlchemy (Flask-SQLAlchemy)
- **Discovery:** Scapy (ARP), psutil, socket (fallback: subprocess ping + arp)
- **Reports:** ReportLab (PDF), Python csv module
- **Deployment:** Docker, Gunicorn, IBM Cloud Code Engine

---

## Architecture

```mermaid
graph TB
    Browser -->|HTTP| Flask
    Flask --> Auth
    Flask --> Dashboard
    Flask --> Devices
    Flask --> Scanner
    Flask --> Alerts
    Flask --> Scans
    Flask --> Reports
    Scanner -->|ARP/Demo| Discovery
    Discovery -->|writes| SQLite[(SQLite DB)]
    Dashboard -->|reads| SQLite
    Devices -->|reads/writes| SQLite
    Alerts -->|reads| SQLite
    Reports -->|reads| SQLite
    Scanner -->|background thread| Discovery
```

---

## Project Structure

```
LANWatch/
├── app/
│   ├── __init__.py          # Flask factory
│   ├── extensions.py        # db, login_manager, csrf
│   ├── models.py            # SQLAlchemy models
│   ├── auth/                # Login, register, consent
│   ├── scanner/             # ARP scan, demo mode, scheduler
│   ├── devices/             # Inventory CRUD
│   ├── dashboard/           # Stats + charts API
│   ├── alerts/              # Alert management
│   ├── scans/               # Scan history & diff
│   ├── reports/             # CSV + PDF export
│   ├── templates/           # Jinja2 HTML templates
│   └── static/              # CSS, JS
├── data/oui.csv             # Offline MAC vendor lookup
├── tests/                   # pytest suite
├── config.py                # Config classes
├── run.py                   # Dev entry point
├── wsgi.py                  # Gunicorn entry point
├── Dockerfile
├── .env.example
└── docs/
    ├── DEPLOY_IBM_CLOUD.md
    ├── SCREENSHOTS_CHECKLIST.md
    ├── PPT_CONTENT.md
    └── GITHUB_GUIDE.md
```

---

## Screenshots

> _Replace these placeholders with actual screenshots after running the app._

| Screen | File |
|---|---|
| Login page | `screenshots/login.png` |
| Dashboard | `screenshots/dashboard.png` |
| Device Inventory | `screenshots/devices.png` |
| Topology Map | `screenshots/topology.png` |
| Alerts | `screenshots/alerts.png` |
| Scan History | `screenshots/scans.png` |
| PDF Report | `screenshots/report_pdf.png` |

---

## Setup – Windows

### Prerequisites
1. Python 3.10+ installed  
2. **[Npcap](https://npcap.com/)** installed (required for Scapy on Windows – choose "WinPcap API-compatible mode")
3. Run your terminal **as Administrator** (required for raw socket/ARP access)

```bat
# 1. Clone the repository
git clone https://github.com/<YOUR_USERNAME>/LANWatch.git
cd LANWatch

# 2. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env from example
copy .env.example .env
# Edit .env and set a random SECRET_KEY

# 5. Run the application (as Administrator)
python run.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## Setup – Linux / macOS

```bash
# 1. Clone
git clone https://github.com/<YOUR_USERNAME>/LANWatch.git
cd LANWatch

# 2. Virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Dependencies
pip install -r requirements.txt

# 4. Environment
cp .env.example .env
# Edit .env

# 5. Run as root (required for ARP scanning)
sudo python run.py
```

---

## Demo Mode (no real LAN needed)

```bash
LANWATCH_DEMO_MODE=true python run.py
```

The app will generate synthetic devices across scans.  
A visible **"DEMO MODE"** banner appears in the sidebar.

---

## Running Tests

```bash
pytest
```

---

## Docker

```bash
# Build
docker build -t lanwatch .

# Run in demo mode (default)
docker run -p 8080:8080 lanwatch

# Run with real scanning (Linux, needs host network + privileges)
docker run --net=host --privileged \
  -e LANWATCH_DEMO_MODE=false \
  -p 5000:5000 lanwatch
```

---

## Ethical Use Disclaimer

> LANWatch is designed **exclusively** for use on networks you own or have
> **explicit written authorization** to scan. The application enforces this
> by requiring users to confirm authorization before scanning and by restricting
> scans to private RFC 1918 ranges only (/22 maximum).
>
> Unauthorized network scanning may violate laws including the
> _Computer Fraud and Abuse Act_ (US), _Computer Misuse Act_ (UK),
> and equivalent legislation in your jurisdiction.
> The developers accept no liability for misuse.

---

## License

MIT License – see LICENSE file.
