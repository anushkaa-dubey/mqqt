# MQTT Module Discovery System — Python + React

> **Java → Python port** of the MQTT-based module discovery system.  
> FastAPI backend · paho-mqtt · Mosquitto broker · React + Vite frontend.

---

## Project Structure

```
demo project/
├── backend/                    # FastAPI + MQTT Python backend
│   ├── main.py                 # Entry point (≈ Main.java)
│   ├── requirements.txt
│   ├── models/
│   │   └── module.py           # Module dataclass (≈ Module.java)
│   ├── registry/
│   │   └── module_registry.py  # Thread-safe in-memory registry (≈ ModuleRegistry.java)
│   ├── mqtt/
│   │   ├── mqtt_listener.py    # MQTT subscriber (≈ MqttListener.java)
│   │   └── mqtt_publisher.py   # Dummy publisher (≈ MqttPublisher.java)
│   ├── data/
│   │   └── module_master.py    # Static module master dictionary
│   └── api/
│       └── routes.py           # REST API endpoints (FastAPI Router)
│
└── frontend/                   # React + Vite UI
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        ├── api/
        │   └── client.js       # Centralised fetch wrappers
        └── components/
            └── ModuleCard.jsx  # Module detail card
```

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | ≥ 3.12 | For the `X \| Y` union syntax |
| Node.js | ≥ 18 | For the React frontend |
| Mosquitto | any | MQTT broker |

---

## Step 1 — Start Mosquitto

### Option A: Mosquitto installed on Windows
```powershell
# Default config is usually fine; just start the service
net start mosquitto
# OR run manually (adjust path if needed):
& "C:\Program Files\mosquitto\mosquitto.exe" -v
```

### Option B: Docker (easiest)
```bash
docker run -d --name mosquitto -p 1883:1883 eclipse-mosquitto
```

> Mosquitto **must** be running on `localhost:1883` before starting the backend.

---

## Step 2 — Start the Backend

```powershell
cd "d:\FacTech\demo project\backend"

# Create a virtual environment (first time only)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies (first time only)
pip install -r requirements.txt

# Run the FastAPI server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will:
- Connect to Mosquitto
- Start the MQTT listener (subscribes to `sites/#`)
- Start the dummy publisher (publishes heartbeats every 5 s)
- Expose REST API at `http://localhost:8000`

### API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/sites` | All site IDs with active modules |
| GET | `/modules?site={id}` | Active modules for a site |
| GET | `/module/{moduleId}` | Full module details |
| GET | `/health` | Liveness probe |
| GET | `/docs` | Swagger UI (auto-generated) |

---

## Step 3 — Start the Frontend

```powershell
cd "d:\FacTech\demo project\frontend"

# Install dependencies (first time only)
npm install

# Start the dev server
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## How It Works

```
Mosquitto Broker (port 1883)
        │
        ├── MqttPublisher  publishes every 5 s:
        │     sites/1  → { moduleId: "MOD001" }
        │     sites/1  → { moduleId: "MOD002" }
        │     sites/2  → { moduleId: "MOD101" }
        │     sites/2  → { moduleId: "MOD102" }
        │     sites/3  → { moduleId: "MOD201" }
        │     sites/3  → { moduleId: "MOD202" }
        │
        └── MqttListener   subscribes to sites/#
                │
                └── ModuleRegistry  (in-memory dict)
                        │
                        └── FastAPI REST API
                                │
                                └── React UI (http://localhost:5173)
```

---

## Java → Python Mapping

| Java Class | Python Module |
|------------|--------------|
| `Main.java` | `backend/main.py` |
| `Module.java` | `backend/models/module.py` |
| `ModuleRegistry.java` | `backend/registry/module_registry.py` |
| `MqttListener.java` | `backend/mqtt/mqtt_listener.py` |
| `MqttPublisher.java` | `backend/mqtt/mqtt_publisher.py` |
| `Payload.java` | Inlined as `json.loads()` / `json.dumps()` |
| Spring Boot REST | `backend/api/routes.py` (FastAPI) |
| `ConcurrentHashMap` | `dict` + `threading.RLock` |
| `Thread.sleep()` | `time.sleep()` / `threading.Event.wait()` |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Connection refused` on broker | Make sure Mosquitto is running on port 1883 |
| No modules in dropdown | Wait ~6 s for the first publish cycle to complete |
| CORS errors in browser | Ensure backend is on port 8000 and Vite proxy is active |
| `ModuleNotFoundError` | Run from the `backend/` directory; activate the venv |
