# Veeam ONE AI Command Center

A lightweight, self-hosted, modern web dashboard and Operations AI Copilot for **Veeam ONE v13** (REST API v2.3) and **Veeam Backup & Replication v13** (REST API v1.3).

Designed for backup administrators, NOC/SOC teams, and MSPs who want a fast, single-pane operational view with **multi-site profile switching**, **live telemetry**, **security & compliance visibility**, and a **built-in AI Operations Assistant** — with zero database setup and only two Python dependencies (`fastapi` + `uvicorn`).

---

## Features


<img src="https://raw.githubusercontent.com/serhatcoklu/veeam/main/1.png" alt="Veeam Dashboard" width="1024">

- **Command Center (Overview):** Real-time health KPIs, anomaly summary, and infrastructure status at a glance.
- **Security & Compliance:** Security posture, hardening checks, and compliance visibility pulled from Veeam ONE.
- **Backup Jobs & RPO:** Live backup job states, RPO tracking, and success/warning/failure breakdown.
- **Schedules & Policies:** Full/incremental schedules and retention policy overview.
- **Copy & Replication:** Dedicated monitoring for Backup Copy and Replication jobs.
- **Proxy Servers:** Proxy health, transport status, and availability monitoring.
- **vSphere & Sensors:** ESXi hosts, VMs, and infrastructure telemetry.
- **Alarms & Correlation:** Active Veeam ONE alarms with automated correlation.
- **Built-in Operations AI Copilot:** Ask natural-language questions about your live Veeam environment (jobs, failures, RPO, schedules, alarms, capacity) with zero external API required — plus optional support for external LLMs (OpenAI / Gemini / Ollama / OpenAI-compatible endpoints).
- **Multi-Site / Customer Profile Switcher:** Add, test, save, and switch between multiple Veeam ONE + VBR environments right from the web UI.
- **Bilingual UI (EN / TR):** Instant English and Turkish language toggle built into the interface.
- **Zero-Database & Portable:** Pure Python (`fastapi` + `uvicorn`) + vanilla HTML/CSS/JS frontend.
<img src="https://raw.githubusercontent.com/serhatcoklu/veeam/main/2.png" alt="Veeam Dashboard" width="1024">

---

## Requirements

- **Python 3.9+** *(Windows launcher `baslat.bat` can automatically install Python 3.11 and create a virtual environment if Python is missing)*
- **Veeam ONE v13** with REST API enabled (default port `1239`)
- *(Optional)* **Veeam Backup & Replication v13** with REST API enabled (default port `9419`)
<img src="https://raw.githubusercontent.com/serhatcoklu/veeam/main/3.png" alt="Veeam Dashboard" width="1024">
---

## Quick Start

### Windows (One-Click)
1. Download or clone this repository.
2. Double-click **`baslat.bat`**.
3. The script automatically sets up the virtual environment, installs dependencies (`fastapi`, `uvicorn`), starts the server on port **`8099`**, and opens `http://127.0.0.1:8099` in  browser.
4. Click **"Connect / Switch Veeam ONE"** in the bottom-left sidebar to enter  Veeam ONE (and optional VBR) URL and credentials, test the connection, and save  profile.
5. To stop the server, close the console window or run **`durdur.bat`**.

### Linux / macOS
```bash
git clone https://github.com/serhatcoklu/veeam.git
cd veeam
chmod +x start.sh
./start.sh
```
Then open `http://<server-ip>:8099` in your browser and configure your connection from the UI.

### Manual Run
```bash
pip install -r requirements.txt
uvicorn server:app --host 0.0.0.0 --port 8099
```

---

## Configuration & Security Notes

- On first launch, the app creates a local `config.json` (see `config.example.json` for structure).
- **`config.json` is listed in `.gitignore`** so your credentials are never accidentally pushed to Git.
- Connection credentials can also be passed via environment variables (`VONE_HOST`, `VONE_USER`, `VONE_PASS`, `VBR_HOST`, `VBR_USER`, `VBR_PASS`, `LLM_API_KEY`).
- **Recommendation:** Use a dedicated **read-only** Veeam ONE / VBR service account when connecting production environments, and run the dashboard inside a trusted management network or behind a reverse proxy with HTTPS.

---

## Architecture

```text
veeam-one-ai-dashboard/
├── server.py            # FastAPI backend, Veeam ONE v2.3 & VBR v1.3 REST API poller
├── copilot_engine.py    # Built-in Operations AI Copilot + optional external LLM connector
├── tr_catalog.py        # Localization & alarm/compliance translation catalog
├── static/
│   ├── index.html       # Single-page web UI
│   ├── app.js           # Frontend logic, charts, i18n (EN/TR), profile switcher
│   └── style.css        # Modern dark NOC/SOC theme
├── config.example.json  # Clean configuration template
├── requirements.txt     # fastapi, uvicorn
├── baslat.bat           # Windows one-click setup & launcher
├── durdur.bat           # Windows stop script
└── start.sh             # Linux/macOS launcher
```

---

## Disclaimer

This is an **unofficial, community-built open-source project** and is not affiliated with, endorsed by, or officially supported by Veeam Software. Use at your own discretion and always test in a lab or with read-only credentials first.

## License

MIT License — see [LICENSE](LICENSE) for details.
