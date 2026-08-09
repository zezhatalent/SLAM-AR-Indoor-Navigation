"""Module 3 - Hazard Detection.

In the real system a YOLOv8 detector would analyse the ARCore camera frame and
emit bounding-box detections (wet floor, chair, pillar, stair opening, ...).
This module *simulates* that detector: hazard zones are predefined on the map
and produce:

  * ``CAUTION``  - hazard is approaching (within the outer alert radius),
  * ``WARNING``  - hazard is close (within a few metres),
  * ``INSIDE``   - the user is inside the hazard footprint.

The same objects are used by the A* planner (extra routing cost) and by the
voice guide (spoken cautions).
"""

from __future__ import annotations

import math


class HazardDetector:
    def __init__(self, indoor_map):
        self.map = indoor_map

    def nearby(self, x, y, alert_radius=6.0):
        """Hazards within ``alert_radius`` of the user, sorted by distance."""
        alerts = []
        for hz in self.map.hazards:
            if not hz.active:
                continue
            d = hz.distance(x, y)
            if d <= hz.radius + alert_radius:
                if d <= hz.radius:
                    status = "INSIDE"
                elif d <= hz.radius + 2.5:
                    status = "WARNING"
                else:
                    status = "CAUTION"
                alerts.append({
                    "hazard": hz.to_dict(),
                    "distance": round(d, 2),
                    "status": status,
                })
        alerts.sort(key=lambda a: a["distance"])
        return alerts

    def path_alerts(self, path, margin=0.8):
        """Hazard zones that intersect a given path (used for voice cautions)."""
        out = []
        for hz in self.map.hazards:
            if any(hz.contains(px, py, margin=margin) for px, py in path):
                out.append(hz.to_dict())
        return out
