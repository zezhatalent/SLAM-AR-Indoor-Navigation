"""Module 6 - Field Testing Framework.

Measures how accurately the navigation guidance can lead a user to a
destination when the SLAM estimate is noisy.  Each trial:

  1. plans the ideal A* path;
  2. simulates a user who follows the turn-by-turn guidance perfectly, but whose
     movement is corrupted by SLAM noise (position + heading);
  3. records the trajectory and compares it with the ideal path.

Reported metrics:
  * success rate (arrived within 1.5 m of the goal),
  * mean / max path deviation,
  * distance ratio (travelled / ideal),
  * hazard alerts triggered along the way,
  * and a *baseline* comparison: the same task performed with only a compass
    heading and no map / path planning (shows the value of the guidance).
"""

from __future__ import annotations

import math
import random
import statistics

from .localization import SimulatedLocalization
from .path_planner import find_path

SUCCESS_RADIUS = 1.5


class FieldTester:
    def __init__(self, indoor_map):
        self.map = indoor_map
        self.results = None

    # ------------------------------------------------------------------ #
    def run_trial(self, start, goal, noise_std=0.2):
        """One guided navigation trial.  Returns a metrics dict + trajectory."""
        path = find_path(self.map.grid, self.map.width, self.map.height,
                         start, goal, hazards=self.map.hazards)
        if path is None:
            return None

        loc = SimulatedLocalization(self.map, x=start[0], y=start[1],
                                    heading=90.0, noise_std=noise_std)
        heading = 90.0
        trajectory = [(round(loc.x, 2), round(loc.y, 2))]
        dev_sum, dev_n, max_dev = 0.0, 0, 0.0
        hazard_hits = 0
        ideal_len = len(path) - 1

        for i in range(1, len(path)):
            tx, ty = path[i]
            target = math.degrees(math.atan2(ty - loc.y, tx - loc.x)) % 360.0
            diff = (target - heading) % 360.0
            if diff > 180.0:
                diff -= 360.0
            if abs(diff) > 1.0:
                loc.turn(diff)
                heading = loc.heading
            d = math.hypot(tx - loc.x, ty - loc.y)
            loc.move(d)
            heading = loc.heading

            trajectory.append((round(loc.x, 2), round(loc.y, 2)))
            dev = math.hypot(loc.x - path[i][0], loc.y - path[i][1])
            dev_sum += dev
            dev_n += 1
            max_dev = max(max_dev, dev)
            for hz in self.map.hazards:
                if hz.active and hz.contains(loc.x, loc.y, margin=0.5):
                    hazard_hits += 1

        final_err = math.hypot(loc.x - goal[0], loc.y - goal[1])
        return {
            "start": start,
            "goal": goal,
            "noise_std": noise_std,
            "ideal_length": ideal_len,
            "travelled": round(loc.travel_distance, 2),
            "distance_ratio": round(loc.travel_distance / max(1.0, ideal_len), 3),
            "mean_deviation": round(dev_sum / max(1, dev_n), 3),
            "max_deviation": round(max_dev, 3),
            "final_error": round(final_err, 3),
            "success": final_err <= SUCCESS_RADIUS,
            "turns": loc.turns,
            "hazard_alerts": hazard_hits,
            "trajectory": trajectory,
        }

    # ------------------------------------------------------------------ #
    def run_test(self, start, goal, trials=20, noise_levels=(0.10, 0.25, 0.50)):
        """Run several trials per SLAM-noise level and aggregate the results."""
        per_noise = {}
        for nl in noise_levels:
            trials_list = []
            for _ in range(max(1, trials)):
                t = self.run_trial(start, goal, noise_std=nl)
                if t:
                    trials_list.append(t)
            if not trials_list:
                continue
            per_noise[float(nl)] = {
                "trials": len(trials_list),
                "success_rate": round(100.0 * sum(t["success"] for t in trials_list)
                                      / len(trials_list), 1),
                "mean_final_error": round(statistics.mean(t["final_error"] for t in trials_list), 3),
                "mean_max_deviation": round(statistics.mean(t["max_deviation"] for t in trials_list), 3),
                "mean_distance_ratio": round(statistics.mean(t["distance_ratio"] for t in trials_list), 3),
                "mean_hazard_alerts": round(statistics.mean(t["hazard_alerts"] for t in trials_list), 2),
                "sample": trials_list[0],
            }
        self.results = {
            "noise_levels": per_noise,
            "trials_per_noise": trials,
        }
        return self.results

    # ------------------------------------------------------------------ #
    def run_baseline(self, start, goal, trials=100, max_steps=1500):
        """Baseline: follow the compass bearing to the goal with no map, no
        path planning, and no obstacle avoidance.  Walls stop the walker."""
        success = 0
        steps_list = []
        for _ in range(max(1, trials)):
            loc = SimulatedLocalization(self.map, x=start[0], y=start[1],
                                        heading=random.uniform(0, 360), noise_std=0.05)
            stuck = 0
            reached = False
            for s in range(max_steps):
                desired = math.degrees(math.atan2(goal[1] - loc.y, goal[0] - loc.x)) % 360.0
                diff = (desired - loc.heading) % 360.0
                if diff > 180.0:
                    diff -= 360.0
                if abs(diff) > 5.0:
                    loc.turn(diff * 0.8 + random.gauss(0.0, 12.0))
                bx, by = loc.x, loc.y
                loc.move(1.0)
                if math.hypot(loc.x - goal[0], loc.y - goal[1]) <= SUCCESS_RADIUS:
                    success += 1
                    steps_list.append(s + 1)
                    reached = True
                    break
                if abs(loc.x - bx) < 0.01 and abs(loc.y - by) < 0.01:
                    stuck += 1
                    if stuck > 20:
                        break
                    loc.turn(90.0 * random.choice([-1, 1]))
                else:
                    stuck = 0
            if reached:
                continue
        return {
            "success_rate": round(100.0 * success / max(1, trials), 1),
            "trials": trials,
            "mean_steps": round(statistics.mean(steps_list), 1) if steps_list else None,
        }
