# Intelligent Object Monitoring Camera

Real-time object detection, perimeter surveillance monitoring, and instant multi-channel alerting built with Python, OpenCV, Ultralytics YOLOv8, CustomTkinter, and the Telegram Bot API.

---

## Tech Stack

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Contrib-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![YOLOv8](https://img.shields.io/badge/Ultralytics-YOLOv8-00FFFF?style=for-the-badge&logo=yolo&logoColor=black)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-1F6AA5?style=for-the-badge&logo=python&logoColor=white)
![Telegram Bot API](https://img.shields.io/badge/Alerts-Telegram%20Bot%20API-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)
![Pillow](https://img.shields.io/badge/Imaging-Pillow-8CAAE6?style=for-the-badge)
![Requests](https://img.shields.io/badge/HTTP-Requests-2CA5E0?style=for-the-badge)
![Plyer](https://img.shields.io/badge/Desktop%20Notify-Plyer-4B8BBE?style=for-the-badge)

---

## Key Features

- **Real-Time YOLOv8 Object Detection (`detector.py`)**: Runs `yolov8n.pt` inference on live webcam frames (every 2nd frame) with configurable confidence (`0.3`) and IoU (`0.45`) thresholds to detect objects and people in real time.
- **Click-to-Track & CSRT Perimeter Monitoring (`object_tracker.py`)**: Click any detected object in the live video feed to lock onto it using OpenCV's CSRT tracker (`TrackerCSRT`), define a circular monitoring radius (`50–500 px`), and automatically attempt re-detection recovery via YOLO if the tracker loses lock.
- **Context-Aware Intrusion & Movement Alerts (`alert_manager.py`, `notifications.py`)**:
  - Triggers an alert when the monitored object moves outside its initial radius or disappears from view.
  - Detects when a `person` enters the active monitoring zone around the tracked object.
  - Enforces a 15-second alert cooldown (`ALERT_COOLDOWN`) to prevent notification spam.
- **Instant Telegram & Local Alerts (`telegram_alert.py`, `smart_camera_ui.py`)**:
  - Sends text alerts (`sendMessage`) and captured frame snapshots (`sendPhoto`) to a configured Telegram chat.
  - Saves timestamped intrusion snapshots locally to `camera_ui_project/intruder_logs/` and displays recent event thumbnails directly on the video feed.
  - Flashes color-coded status banners, plays audible Windows alerts (`winsound.Beep`), supports desktop notifications via `plyer`, and records events in the UI log.
- **Dark-Mode Desktop Dashboard (`smart_camera_ui.py`)**: Built with CustomTkinter, featuring a live video canvas with FPS/timestamp/radius overlays, camera controls (`Select Object`, `Reset Tracking`), a radius slider, an alert toggle checkbox, a scrollable event log, and a live status bar.
- **Modular Architecture**: Separates video orchestration (`project.py`), inference (`detector.py`), tracking (`object_tracker.py`), UI (`smart_camera_ui.py`), and alerting (`alert_manager.py`, `telegram_alert.py`, `notifications.py`), with an experimental Kalman-filter SORT tracker in `experimental/sort_tracker.py`.

---

## Architecture / How It Works

```text
Webcam Feed (cv2.VideoCapture)
        │
        ▼
[1. Detection] ──► YoloDetector (detector.py) runs YOLOv8n inference on frames
        │
        ▼
[2. Tracking & Zone Check] ──► SmartCameraApp (project.py) + ObjectTracker (object_tracker.py)
        │                       • User clicks a detected object to initialize CSRT tracker
        │                       • Computes Euclidean distance from initial center vs. slider radius
        │                       • Checks if any detected "person" enters the monitoring radius
        ▼
[3. Alerting & UI] ──► AlertManager (alert_manager.py) + SmartCameraUI (smart_camera_ui.py)
                        • Updates live CustomTkinter video canvas, overlays, and status bar
                        • Saves snapshots to camera_ui_project/intruder_logs/
                        • Sends text + photo alerts via telegram_alert.py (15s cooldown)
                        • Flashes UI banner, plays winsound beep, and logs event
```

---

## Project Structure

```text
Smart_camera/
├── .env.example                          # Template for Telegram Bot Token and Chat ID
├── .gitignore                            # Ignores virtualenvs, logs, temp images, and .env
├── models/
│   └── yolov8n.pt                        # Pretrained YOLOv8 nano weights (used at runtime)
├── assets/
│   └── captured_faces/                   # Directory for captured face assets
└── camera_ui_project/
    ├── requirements.txt                  # Python package dependencies
    ├── test_camera.py                    # Standalone script to verify webcam access
    ├── models/
    │   └── yolov8n.pt                    # Local copy of YOLOv8 nano weights
    ├── intruder_logs/                    # Saved snapshots from radius/person alert events
    ├── logs/
    │   └── events.log                    # Persistent text log of UI alert events
    └── src/
        ├── project.py                    # Main application entry point & frame processing loop
        ├── smart_camera_ui.py            # CustomTkinter dark-mode desktop dashboard
        ├── detector.py                   # YOLOv8 object detection wrapper
        ├── object_tracker.py             # OpenCV CSRT tracker & radius violation logic
        ├── alert_manager.py              # Alert cooldown, snapshot saving & dispatch logic
        ├── telegram_alert.py             # Telegram Bot API text & photo alert sender
        ├── notifications.py              # Context-aware local snapshot & console alerting
        ├── face_manager.py               # Placeholder module for future face management
        ├── face_loader_old.py            # Legacy face_recognition loader/identifier script
        └── experimental/
            └── sort_tracker.py           # Experimental SORT (Kalman + IoU) multi-object tracker
```

---

## Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/sarinah20/intelligent-object-monitoring-camera.git
cd intelligent-object-monitoring-camera
```

### 2. Create and Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r camera_ui_project/requirements.txt
```

> **Note:** `opencv-contrib-python` is required (rather than standard `opencv-python`) for OpenCV's CSRT tracker (`cv2.TrackerCSRT_create` / `cv2.legacy.TrackerCSRT_create`). `winsound` is used for audio alerts on Windows.

### 4. Configure Telegram Alerts

Copy `.env.example` to `.env` and fill in your Telegram credentials:

```bash
cp .env.example .env
```

```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
```

`camera_ui_project/src/telegram_alert.py` automatically loads `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from `.env` (or system environment variables).

### 5. Verify Webcam Access (Optional)

```bash
python camera_ui_project/test_camera.py
```

Press `q` to close the webcam test window.

### 6. Run the Application

Run from the repository root (`Smart_camera/`) so relative paths (`models/yolov8n.pt`, `camera_ui_project/intruder_logs`, `assets/captured_faces`) resolve correctly:

```bash
python camera_ui_project/src/project.py
```

**Usage:**
1. Wait for the live webcam feed and YOLOv8 bounding boxes to appear.
2. Click **Select Object** (or click directly on any detected object in the feed) to lock the CSRT tracker onto it.
3. Adjust the **Monitoring Radius** slider (`50–500 px`) to set the allowed perimeter.
4. Click **Reset Tracking** at any time to stop monitoring the current target.

---

## Future Roadmap

- **Environment-Based Secrets & Cross-Platform Audio**: Load `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` from `.env` via `python-dotenv` and add cross-platform audio fallbacks for Linux/macOS.
- **Authorized Face Recognition Integration**: Connect `face_manager.py` to distinguish authorized personnel from unknown intruders inside the alert zone.
- **Multi-Camera & RTSP Stream Support**: Extend `SmartCameraApp` to monitor multiple USB or IP/RTSP camera streams concurrently.
- **Cloud Clip Storage & Containerization**: Upload alert snapshots/video clips to cloud storage (e.g., AWS S3 or Firebase Storage) and package the pipeline with Docker.

---

## Author

**Sarinah Siddiqui**  
B.Sc. IT Graduate | AI Automation & Python Developer  
[LinkedIn](https://www.linkedin.com/in/sarinah-at-tech/)
