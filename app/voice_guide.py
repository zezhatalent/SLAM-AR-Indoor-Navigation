"""Module 5 - Voice Interface.

Two halves:

  1. *Guidance generation* - converts an A* path into spoken turn-by-turn
     instructions ("Walk straight 5 metres", "At the corridor turn left ...",
     "You have arrived at ..."), enriched with hazard cautions.

  2. *Command parsing* - interprets a free-text / speech-recognition transcript
     ("go to library", "turn left", "walk forward 3", "stop", ...) into an
     action the FastAPI backend can execute.

The actual audio synthesis / speech recognition runs in the browser with the
Web Speech API; the backend provides the text, logic and state.
"""

from __future__ import annotations

import math
import re

TURN_EPS = 30.0


# --------------------------------------------------------------------------- #
# 1. Turn-by-turn guidance generation
# --------------------------------------------------------------------------- #
def _turn_type(a1, a2):
    """Classify the turn between two headings (degrees)."""
    diff = (a2 - a1) % 360.0
    if diff > 180.0:
        diff -= 360.0
    if abs(diff) < TURN_EPS:
        return "straight"
    if abs(diff) > 150.0:
        return "around"
    return "left" if diff > 0 else "right"


def path_to_segments(path):
    """Group consecutive same-direction cells of a path into straight segments."""
    segs = []
    for i in range(1, len(path)):
        x, y = path[i]
        px, py = path[i - 1]
        dx, dy = x - px, y - py
        if not segs or (segs[-1]["dx"], segs[-1]["dy"]) != (dx, dy):
            segs.append({"dx": dx, "dy": dy, "len": 0, "start": i - 1, "end": i})
        segs[-1]["len"] += 1
        segs[-1]["end"] = i
    return segs


def _path_warnings(indoor_map, sub_path, margin=0.8):
    warnings = []
    for hz in indoor_map.hazards:
        if any(hz.contains(px, py, margin=margin) for px, py in sub_path):
            warnings.append(f"{hz.name} ahead")
    return warnings


def _instruction_text(turn, dist, landmark, warnings, is_first):
    if turn == "around":
        verb = "turn around"
    elif turn == "left":
        verb = "turn left"
    elif turn == "right":
        verb = "turn right"
    else:
        verb = "continue straight"

    metres = int(round(dist))
    if is_first and turn == "straight":
        base = f"Walk straight for {metres} metres toward {landmark}."
    elif is_first:
        base = f"{verb.capitalize()}, then walk {metres} metres toward {landmark}."
    else:
        base = f"At {landmark}, {verb} and walk {metres} metres."

    if warnings:
        base += " " + " ".join(f"Caution, {w}." for w in warnings[:2])
    return base


def build_instructions(indoor_map, path, start_heading, destination):
    """Build the full turn-by-turn instruction list for a planned path."""
    if not path or len(path) < 2:
        return [{
            "index": 0, "turn": "arrived", "distance": 0,
            "text": f"You have arrived at {destination}.",
            "landmark": destination, "start_index": 0, "end_index": 0,
            "cumulative": 0, "warnings": [],
        }]

    segs = path_to_segments(path)
    instructions = []
    prev_heading = None
    cumulative = 0

    for k, seg in enumerate(segs):
        heading = math.degrees(math.atan2(seg["dy"], seg["dx"])) % 360.0
        if k == 0:
            turn = _turn_type(start_heading, heading)
        else:
            turn = _turn_type(prev_heading, heading)
        dist = seg["len"]
        sx, sy = path[seg["start"]]
        landmark = indoor_map.nearest_room(sx, sy)
        landmark_name = landmark.name if landmark else "corridor intersection"
        warnings = _path_warnings(indoor_map, path[seg["start"]: seg["end"] + 1])
        text = _instruction_text(turn, dist, landmark_name, warnings, k == 0)
        instructions.append({
            "index": k,
            "turn": turn,
            "distance": dist,
            "landmark": landmark_name,
            "start_index": seg["start"],
            "end_index": seg["end"],
            "cumulative": cumulative,
            "warnings": warnings,
            "text": text,
        })
        cumulative += dist
        prev_heading = heading

    instructions.append({
        "index": len(segs),
        "turn": "arrived",
        "distance": 0,
        "text": f"You have arrived at {destination}. Navigation complete.",
        "landmark": destination,
        "start_index": len(path) - 1,
        "end_index": len(path) - 1,
        "cumulative": cumulative,
        "warnings": [],
    })
    return instructions


def instruction_for_position(instructions, path, x, y):
    """Return the instruction the user should currently follow, based on the
    nearest point on the path."""
    if not instructions or not path:
        return instructions[0] if instructions else None
    idx = min(range(len(path)), key=lambda i: (path[i][0] - x) ** 2 + (path[i][1] - y) ** 2)
    cur = instructions[0]
    for instr in instructions:
        if instr["start_index"] <= idx:
            cur = instr
        else:
            break
    return cur


# --------------------------------------------------------------------------- #
# 2. Voice command parsing
# --------------------------------------------------------------------------- #
ROOM_ALIASES = {
    "library": "Library",
    "computer lab": "Computer Lab",
    "classroom 101": "Classroom 101",
    "classroom 102": "Classroom 102",
    "classroom 201": "Classroom 201",
    "classroom 301": "Classroom 301",
    "classroom 302": "Classroom 302",
    "restroom": "Restroom",
    "bathroom": "Restroom",
    "washroom": "Restroom",
    "toilet": "Restroom",
    "cafeteria": "Cafeteria",
    "canteen": "Cafeteria",
    "food court": "Cafeteria",
    "auditorium": "Auditorium",
    "reception": "Reception",
    "lobby": "Reception",
    "entrance": "Main Entrance",
    "main gate": "Main Entrance",
    "exit": "Main Entrance",
    "front door": "Main Entrance",
    "staff room": "Staff Room",
    "faculty": "Staff Room",
    "lounge": "Lounge",
    "server room": "Server Room",
    "admin office": "Admin Office",
    "admin": "Admin Office",
    "stairwell": "Stairwell West",
    "stairs": "Stairwell West",
    "staircase": "Stairwell West",
    "laboratory": "Laboratory",
    "lab": "Laboratory",
    "lecture hall": "Lecture Hall 2",
}

NAV_WORDS = ("go to", "navigate", "take me", "guide me", "bring me", "walk to",
             "find", "where is", "where's", "heading to", "route to", "get to")


def _match_destination(text, indoor_map):
    for alias, dest in ROOM_ALIASES.items():
        if alias in text:
            return dest
    for room in indoor_map.rooms:
        if room.name.lower() in text:
            return room.name
    for poi in indoor_map.pois:
        if poi.lower() in text:
            return poi
    return None


def _parse_distance(text, default=1.0):
    m = re.search(r"(\d+(?:\.\d+)?)", text)
    if not m:
        return default
    d = float(m.group(1))
    return min(10.0, max(0.5, d))


def parse_command(text, indoor_map):
    """Interpret a speech transcript and return an executable action dict."""
    t = text.lower().strip()
    for ch in ".,!?;:'\"":
        t = t.replace(ch, "")

    if not t:
        return {"action": "help",
                "message": "I did not catch that. Try 'go to library', 'turn left', or 'walk forward'."}

    # navigation intents first
    if any(w in t for w in NAV_WORDS):
        dest = _match_destination(t, indoor_map)
        if dest:
            return {"action": "navigate", "destination": dest,
                    "message": f"Starting navigation to {dest}."}
        return {"action": "help",
                "message": f"I could not find '{text}' on the map. Try 'library', 'restroom', 'cafeteria', or 'entrance'."}

    if any(w in t for w in ("turn around", "flip around", "reverse direction")):
        return {"action": "turn", "angle": 180, "message": "Turning around."}
    if "turn right" in t or "right" == t or t.startswith("right"):
        return {"action": "turn", "angle": -90, "message": "Turning right."}
    if "turn left" in t or "left" == t or t.startswith("left"):
        return {"action": "turn", "angle": 90, "message": "Turning left."}

    if any(w in t for w in ("back", "backward", "reverse", "move back")):
        d = _parse_distance(t)
        return {"action": "move", "distance": -d,
                "message": f"Walking back {d:.1f} metres."}
    if any(w in t for w in ("forward", "ahead", "straight", "walk", "move", "go ahead", "proceed")):
        d = _parse_distance(t)
        return {"action": "move", "distance": d,
                "message": f"Walking forward {d:.1f} metres."}

    if any(w in t for w in ("stop", "halt", "cancel", "quit", "abort", "stand")):
        return {"action": "stop", "message": "Navigation stopped."}
    if any(w in t for w in ("where am i", "where am", "location", "position", "status")):
        return {"action": "where", "message": ""}
    if any(w in t for w in ("hazard", "danger", "obstacle", "caution", "safe")):
        return {"action": "hazards", "message": ""}
    if any(w in t for w in ("help", "what can you do", "commands", "options")):
        return {"action": "help",
                "message": "I can guide you. Say 'go to library', 'turn left', 'walk forward 3', 'stop', or 'where am I'."}

    return {"action": "help",
            "message": f"I did not understand '{text}'. Try 'go to library', 'turn right', or 'walk forward 3'."}
