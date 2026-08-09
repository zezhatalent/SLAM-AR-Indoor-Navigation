# SLAM-AR Indoor Navigation Assistant for the Visually Impaired

**Project 15** - A web-based simulation of an ARCore-based indoor navigation
assistant. Because the real system targets Android with ARCore and needs
physical testing on a phone, this project ships a complete **browser demo** that
reproduces all six core modules using a synthetic indoor map, simulated SLAM,
A\* path planning and the browser's Web Speech API.

```
Python (FastAPI) + React 18 + Three.js / React Three Fiber
```

---

## The 6 Modules

| # | Module                    | What it does                                                              | Simulation mapping                                                          |
|---|---------------------------|---------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| 1 | **Indoor Map Builder**    | Defines spaces as a grid graph (walls, rooms, corridors, doors)           | 48 x 40 m synthetic college floor plan, 18 rooms, H-shaped corridors        |
| 2 | **Simulated Localization**| Tracks the user's pose while moving                                       | Gaussian-noise position/heading tracking + drift + **loop closure**         |
| 3 | **Hazard Detection**      | YOLOv8-style hazard detection                                             | Pre-defined hazard zones produce CAUTION / WARNING / INSIDE alerts          |
| 4 | **Path Planning**         | A\* shortest path on the grid graph                                       | Weighted A\* with hazard-aware edge cost                                    |
| 5 | **Voice Interface**       | Voice commands + turn-by-turn audio guidance                              | Web Speech API: SpeechRecognition (STT) + speechSynthesis (TTS)             |
| 6 | **Field Testing**         | Measures accuracy of navigation guidance                                  | Automated trials at several SLAM noise levels + unguided baseline           |

### Mapping to the real Android app
In the final Android system the browser's speech engine is replaced by
Android's TextToSpeech + SpeechRecognizer, the Three.js scene is replaced by
ARCore's `SceneView`, the simulated position is replaced by ARCore's SLAM pose,
and the synthetic hazard zones are replaced by YOLOv8 detections on the camera
frame. Every algorithm (A\*, instruction generation, alert logic) is identical.

---

## Quick Start

### Prerequisites
- **Python 3.9+**
- **Node.js 18+** and npm

### 1) Setup (one time)
```
setup.bat
```
This creates `.venv`, installs Python requirements and runs `npm install` in
`frontend/`.

> Manual equivalent:
> ```
> python -m venv .venv
> .venv\Scripts\activate
> pip install -r requirements.txt
> cd frontend && npm install && cd ..
> ```

### 2) Run
```
start.bat
```
This opens two windows:
- FastAPI backend  → `http://127.0.0.1:8000`  (API docs at `/docs`)
- Vite frontend    → `http://127.0.0.1:5173`

Open **http://127.0.0.1:5173** in Chrome or Edge (speech recognition needs a
Chromium browser).

---

## How to Use the Demo

1. **Move** - use the buttons, the **arrow keys**, or say *"walk forward"*.
   Watch the green uncertainty ring around the user grow (SLAM drift) and click
   **Loop Closure** to collapse it.
2. **Navigate** - pick a destination from the dropdown and click **Navigate**
   (or **click anywhere on the 3D map**). The A\* path is drawn in blue, the
   goal is marked with a red flag, and turn-by-turn instructions are spoken.
3. **Hazards** - coloured translucent zones are hazard detections. The status
   panel and hazard list show `INSIDE / WARNING / CAUTION` alerts and the path
   planner routes around them when possible.
4. **Voice** - click **Listen** and say *"go to library"*, *"turn left"*,
   *"walk forward 3"*, *"where am I"*, *"any hazards"*, *"stop"*. A text input
   is provided for browsers without speech recognition.
5. **Field Testing** - choose a goal + number of trials and click **Run Test**.
   The panel reports success rate, mean error, max deviation, distance ratio and
   hazard hits per SLAM-noise level, plus the unguided baseline. Sample
   trajectories are overlaid on the 3D scene and minimap (orange).

---

## API Reference

| Method | Path                           | Body / Notes                                          |
|--------|--------------------------------|-------------------------------------------------------|
| GET    | `/api/map`                     | grid, rooms, corridors, doors, walls, hazards, POIs   |
| GET    | `/api/state`                   | localisation + navigation + nearby hazard alerts      |
| POST   | `/api/localization/move`       | `{ distance }` (negative = backwards)                 |
| POST   | `/api/localization/turn`       | `{ angle }` (+90 = left)                              |
| POST   | `/api/localization/reset`      | back to main entrance                                 |
| POST   | `/api/localization/teleport`   | `{ x, y, heading? }`                                  |
| POST   | `/api/localization/loop_closure` | reduces SLAM uncertainty                            |
| POST   | `/api/navigate`                | `{ destination }` (room name or POI)                  |
| POST   | `/api/navigate/point`          | `{ x, y }` - navigate to an arbitrary cell            |
| POST   | `/api/navigate/stop`           | cancel navigation                                     |
| GET    | `/api/navigate/next`           | current instruction                                   |
| GET    | `/api/hazards`                 | all zones + nearby alerts                             |
| POST   | `/api/voice/command`           | `{ text }` - parsed speech transcript                 |
| POST   | `/api/fieldtest/run`           | `{ destination, trials, noise_levels, run_baseline }` |
| GET    | `/api/fieldtest/results`       | last field-test results                               |

---

## Project Structure

```
SLAM-AR-Indoor-Navigation/
├── README.md
├── requirements.txt
├── setup.bat
├── start.bat
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI server (REST API + static hosting)
│   ├── indoor_map.py        # Module 1 - grid map, rooms, corridors, hazards
│   ├── localization.py      # Module 2 - simulated SLAM pose tracking
│   ├── hazard_detector.py   # Module 3 - hazard zones + severity alerts
│   ├── path_planner.py      # Module 4 - A* with hazard-aware costs
│   ├── voice_guide.py       # Module 5 - turn-by-turn text + command parsing
│   └── field_test.py        # Module 6 - accuracy trials + baseline
├── frontend/
│   ├── package.json
│   ├── vite.config.js       # /api proxy -> :8000
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       ├── voice.js         # Web Speech API helpers
│       └── components/      # Scene3D, MiniMap, ControlPanel, VoicePanel,
│                            # FieldTestPanel, StatusBar, InfoPanel
├── tools/
│   └── generate_report.py   # builds docs/figures + docs/Project_Report.docx
└── docs/
    └── figures/             # (generated by tools/generate_report.py)
```

---

## Generating the Project Report

```
python tools/generate_report.py
```
This renders six figures (floor plan, A\* path, SLAM trajectory, field-test
metrics, architecture diagram) into `docs/figures/` and writes the full
`docs/Project_Report.docx`.

---

## Design Notes

- **Map** - every cell is 1 m². Walls are stored as merged rectangles for cheap
  3D rendering; doors and corridor masks are tracked separately.
- **SLAM noise model** - position noise `N(0, noise_std)` per sub-step, heading
  noise `N(0, 1.5°)`, uncertainty grows `0.06 m` per metre travelled and
  collapses on loop closure (default base `noise_std = 0.15 m`).
- **A\*** - 4-connected grid, Manhattan heuristic, hazard penalty
  `2.0 + 1.5 x severity` for cells inside `(radius + 0.5) m` of a hazard.
- **Instructions** - the path is split into straight segments; each segment
  start produces a spoken instruction with turn type, distance, nearest-room
  landmark and any hazard cautions.
- **Field testing** - a trial follows the A\* path exactly but moves with SLAM
  noise; `success` = final error <= 1.5 m. The baseline walks on a compass
  bearing to the goal with no obstacle avoidance.

## Limitations & Future Work

- Simulated localisation and hazards are deterministic placeholders for the
  real ARCore/SLAM + YOLOv8 pipeline.
- Speech recognition requires Chrome/Edge and a working microphone.
- Multi-floor support and live Wi-Fi/BLE fusion are left as future work
  (see the report, Section 7).

## License
Academic project - educational use only.
