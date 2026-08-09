"""Module 2 - Simulated SLAM Localization.

A real Android app would use ARCore / SLAM to estimate the phone's pose from
the camera + IMU + a prebuilt map.  This module *simulates* that behaviour:

  * the user "moves" through the grid map and the system tracks position and
    heading exactly like a SLAM pipeline would;
  * every movement carries Gaussian noise whose magnitude represents the SLAM
    uncertainty;
  * uncertainty grows as the user travels and is reduced by a "loop closure"
    (an action a real SLAM system performs automatically when it recognises a
    previously seen place);
  * wall collision detection mirrors the physical world.
"""

from __future__ import annotations

import math
import random


class SimulatedLocalization:
    """Tracks the simulated user pose: (x, y) in metres + heading in degrees.

    Heading convention: 0 deg = east, 90 deg = north (counter-clockwise),
    matching the grid coordinates of :class:`IndoorMap`.
    """

    def __init__(self, indoor_map, x=23.5, y=1.5, heading=90.0, noise_std=0.15):
        self.map = indoor_map
        self.x = float(x)
        self.y = float(y)
        self.heading = float(heading) % 360.0
        self.noise_std = noise_std                 # base SLAM noise (metres)
        self.collision = False
        self.travel_distance = 0.0
        self.turns = 0
        self.slam_loop_closures = 0
        self._dist_since_closure = 0.0

    # ------------------------------------------------------------------ #
    @property
    def uncertainty(self):
        """Estimated SLAM uncertainty in metres (grows with travel, shrinks
        after a loop closure)."""
        return min(2.5, self.noise_std + 0.06 * self._dist_since_closure)

    # ------------------------------------------------------------------ #
    def turn(self, angle_deg):
        """Turn by ``angle_deg`` (positive = left). Adds small heading noise."""
        noisy = float(angle_deg) + random.gauss(0.0, 1.5)
        self.heading = (self.heading + noisy) % 360.0
        self.turns += 1
        self.collision = False
        return self.heading

    def move(self, distance, step=0.1):
        """Move ``distance`` metres in the current heading direction.

        Negative ``distance`` moves backwards.  Movement is broken into small
        sub-steps so wall collisions stop the user exactly at the wall (the
        same behaviour the physical world would impose).
        """
        direction = self.heading + (180.0 if distance < 0 else 0.0)
        remaining = abs(distance)
        travelled = 0.0
        self.collision = False
        rad = math.radians(direction)
        while remaining > 1e-9:
            s = min(step, remaining)
            nx = self.x + math.cos(rad) * s
            ny = self.y + math.sin(rad) * s
            # SLAM noise on every sub-step
            nx += random.gauss(0.0, self.noise_std * 0.25)
            ny += random.gauss(0.0, self.noise_std * 0.25)
            if self.map.is_wall(int(round(nx)), int(round(ny))):
                self.collision = True
                break
            self.x, self.y = nx, ny
            remaining -= s
            travelled += s
        self.travel_distance += travelled
        self._dist_since_closure += travelled
        return travelled

    def teleport(self, x, y, heading=None):
        self.x = float(x)
        self.y = float(y)
        if heading is not None:
            self.heading = float(heading) % 360.0
        self.collision = False
        self._dist_since_closure = 0.0

    def loop_closure(self):
        """Simulate a SLAM loop closure: the system re-recognises a visited
        place, so the estimated uncertainty collapses."""
        self._dist_since_closure = 0.0
        self.slam_loop_closures += 1
        return self.uncertainty

    # ------------------------------------------------------------------ #
    def state(self):
        return {
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "heading": round(self.heading, 1),
            "collision": self.collision,
            "travel_distance": round(self.travel_distance, 2),
            "turns": self.turns,
            "slam": {
                "estimated": True,
                "particles": 250,                          # particle-filter style
                "noise_std": self.noise_std,
                "uncertainty": round(self.uncertainty, 3),
                "loop_closures": self.slam_loop_closures,
            },
        }
