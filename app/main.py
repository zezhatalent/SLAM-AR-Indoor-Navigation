"""FastAPI backend for the SLAM-AR Indoor Navigation simulation.

Exposes every module to the React frontend through a small REST API:

    GET  /api/map                       - map / rooms / hazards / POIs
    GET  /api/state                     - current full state (localisation + nav + alerts)
    POST /api/localization/reset        - reset to main entrance
    POST /api/localization/move         - { distance }
    POST /api/localization/turn         - { angle }  (+ = left)
    POST /api/localization/teleport     - { x, y, heading? }
    POST /api/localization/loop_closure - reduce SLAM uncertainty
    POST /api/navigate                  - { destination }
    POST /api/navigate/point            - { x, y }  (click on the 3D map)
    POST /api/navigate/stop             - cancel navigation
    GET  /api/navigate/next             - current instruction
    GET  /api/hazards                   - hazard zones + nearby alerts
    POST /api/voice/command             - { text }  (speech transcript)
    POST /api/fieldtest/run             - { destination, trials, noise_levels }
    GET  /api/fieldtest/results         - last field-test results

Run with:  python -m uvicorn app.main:app --port 8000
"""

from __future__ import annotations

import math
import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .field_test import FieldTester
from .hazard_detector import HazardDetector
from .indoor_map import IndoorMap
from .localization import SimulatedLocalization
from .path_planner import find_path
from .voice_guide import build_instructions, instruction_for_position, parse_command

# --------------------------------------------------------------------------- #
# Application + global simulation state
# --------------------------------------------------------------------------- #
app = FastAPI(
    title="SLAM-AR Indoor Navigation Assistant (Simulation)",
    description="Project 15 - web simulation of an ARCore-based indoor navigation "
                "assistant for the visually impaired.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAP = IndoorMap()
LOC = SimulatedLocalization(MAP)
DETECTOR = HazardDetector(MAP)
TESTER = FieldTester(MAP)

NAV = {
    "active": False,
    "destination": None,
    "goal": None,
    "path": [],
    "instructions": [],
    "index": 0,
    "start": None,
}


# --------------------------------------------------------------------------- #
# Request models
# --------------------------------------------------------------------------- #
class MoveRequest(BaseModel):
    distance: float = 1.0


class TurnRequest(BaseModel):
    angle: float = 90.0


class TeleportRequest(BaseModel):
    x: float
    y: float
    heading: Optional[float] = None


class NavigateRequest(BaseModel):
    destination: str


class NavigatePointRequest(BaseModel):
    x: float
    y: float


class VoiceRequest(BaseModel):
    text: str


class FieldTestRequest(BaseModel):
    destination: str = "Library"
    trials: int = 20
    noise_levels: List[float] = [0.10, 0.25, 0.50]
    run_baseline: bool = True
    baseline_trials: int = 80


# --------------------------------------------------------------------------- #
# Internal helpers
# --------------------------------------------------------------------------- #
def _current_instruction():
    if not NAV["active"]:
        return None
    instr = instruction_for_position(NAV["instructions"], NAV["path"], LOC.x, LOC.y)
    NAV["index"] = instr["index"]
    return instr


def _arrived():
    if not NAV["path"]:
        return False
    gx, gy = NAV["path"][-1]
    return math.hypot(LOC.x - gx, LOC.y - gy) <= 1.5


def _off_path(threshold=1.6):
    if not NAV["path"]:
        return False
    x, y = LOC.x, LOC.y
    return all(math.hypot(px - x, py - y) > threshold for px, py in NAV["path"])


def _nav_summary():
    if not NAV["active"]:
        return {"active": False, "destination": None, "goal": None, "path": [],
                "instruction": None, "progress": 0.0, "off_path": False, "arrived": False}
    instr = _current_instruction()
    total = max(1, len(NAV["instructions"]))
    return {
        "active": True,
        "destination": NAV["destination"],
        "goal": NAV["goal"],
        "path": NAV["path"],
        "instruction": instr,
        "progress": round(min(1.0, (instr["index"] + 1) / total), 3),
        "off_path": _off_path(),
        "arrived": _arrived(),
    }


def _state():
    return {
        "localization": LOC.state(),
        "navigation": _nav_summary(),
        "nearby_hazards": DETECTOR.nearby(LOC.x, LOC.y, alert_radius=8.0),
    }


def _plan_to(px, py, label):
    start = (LOC.x, LOC.y)
    goal = (int(round(px)), int(round(py)))
    path = find_path(MAP.grid, MAP.width, MAP.height, start, goal, hazards=MAP.hazards)
    if path is None:
        raise HTTPException(400, f"No walkable path to {label}.")
    instructions = build_instructions(MAP, path, LOC.heading, label)
    NAV.update({
        "active": True,
        "destination": label,
        "goal": goal,
        "path": path,
        "instructions": instructions,
        "index": 0,
        "start": start,
    })
    return _nav_summary()


def _start_navigation(destination_name):
    poi = MAP.get_poi(destination_name)
    if poi is None:
        raise HTTPException(404, f"Unknown destination: {destination_name!r}")
    return _plan_to(poi[0], poi[1], destination_name)


def _stop_navigation():
    NAV.update({"active": False, "destination": None, "goal": None,
                "path": [], "instructions": [], "index": 0, "start": None})


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@app.get("/")
def root():
    return {
        "name": "SLAM-AR Indoor Navigation Assistant (Simulation)",
        "docs": "/docs",
        "api": "/api/map",
    }


@app.get("/api/map")
def get_map():
    return MAP.to_dict()


@app.get("/api/state")
def get_state():
    return _state()


@app.get("/api/hazards")
def get_hazards():
    return {
        "hazards": [h.to_dict() for h in MAP.hazards],
        "nearby": DETECTOR.nearby(LOC.x, LOC.y, alert_radius=8.0),
    }


@app.post("/api/localization/reset")
def reset():
    LOC.teleport(23.5, 1.5, 90.0)
    _stop_navigation()
    return _state()


@app.post("/api/localization/move")
def move(req: MoveRequest):
    LOC.move(req.distance)
    return _state()


@app.post("/api/localization/turn")
def turn(req: TurnRequest):
    LOC.turn(req.angle)
    return _state()


@app.post("/api/localization/teleport")
def teleport(req: TeleportRequest):
    LOC.teleport(req.x, req.y, req.heading)
    return _state()


@app.post("/api/localization/loop_closure")
def loop_closure():
    LOC.loop_closure()
    return _state()


@app.post("/api/navigate")
def navigate(req: NavigateRequest):
    return _start_navigation(req.destination)


@app.post("/api/navigate/point")
def navigate_point(req: NavigatePointRequest):
    label = f"Point ({int(round(req.x))},{int(round(req.y))})"
    room = MAP.nearest_room(req.x, req.y)
    if room and room.contains(round(req.x), round(req.y)):
        label = room.name
    return _plan_to(req.x, req.y, label)


@app.post("/api/navigate/stop")
def stop_navigation():
    _stop_navigation()
    return _state()


@app.get("/api/navigate/next")
def navigate_next():
    if not NAV["active"]:
        return {"active": False, "instruction": None}
    return {"active": True, "instruction": _current_instruction(), "state": _state()}


@app.post("/api/voice/command")
def voice_command(req: VoiceRequest):
    result = parse_command(req.text, MAP)
    action = result["action"]
    message = result["message"]

    if action == "navigate":
        result["navigation"] = _start_navigation(result["destination"])
    elif action == "move":
        LOC.move(result["distance"])
    elif action == "turn":
        LOC.turn(result["angle"])
    elif action == "stop":
        _stop_navigation()
    elif action == "where":
        room = MAP.nearest_room(LOC.x, LOC.y)
        message = (f"You are near {room.name}. "
                   f"Position x {LOC.x:.1f}, y {LOC.y:.1f} metres.")
    elif action == "hazards":
        nearby = DETECTOR.nearby(LOC.x, LOC.y, alert_radius=8.0)
        if nearby:
            hz = nearby[0]["hazard"]
            message = (f"{len(nearby)} hazard zone(s) nearby. Nearest: "
                       f"{hz['type_label']}, about {nearby[0]['distance']:.0f} metres away.")
        else:
            message = "No hazards detected nearby."

    result["message"] = message
    result["state"] = _state()
    return result


@app.post("/api/fieldtest/run")
def fieldtest_run(req: FieldTestRequest):
    poi = MAP.get_poi(req.destination)
    if poi is None:
        raise HTTPException(404, f"Unknown destination: {req.destination!r}")
    start = (round(LOC.x, 1), round(LOC.y, 1))
    goal = (int(round(poi[0])), int(round(poi[1])))
    trials = max(1, min(200, req.trials))
    results = TESTER.run_test(start, goal, trials=trials, noise_levels=req.noise_levels)
    if req.run_baseline:
        results["baseline"] = TESTER.run_baseline(
            start, goal, trials=max(10, min(500, req.baseline_trials)))
    return {
        "destination": req.destination,
        "start": start,
        "goal": goal,
        "trials": trials,
        **results,
    }


@app.get("/api/fieldtest/results")
def fieldtest_results():
    return TESTER.results or {"noise_levels": {}, "trials_per_noise": 0}


# --------------------------------------------------------------------------- #
# Optionally serve a production build of the frontend (frontend/dist)
# --------------------------------------------------------------------------- #
_DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "frontend", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="frontend")
