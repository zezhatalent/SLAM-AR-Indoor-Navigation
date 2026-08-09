"""Module 4 - Path Planning: A* shortest path on the grid graph.

Standard weighted A* with the Manhattan heuristic.  Hazard zones add an extra
movement cost so the planner prefers routes that keep a safe distance from wet
floors, obstacles, stairs, etc. (hazard-aware routing).
"""

from __future__ import annotations

import heapq
import math
from collections import deque


def _neighbors(x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yield x + dx, y + dy


def _walkable(grid, width, height, x, y):
    return 0 <= x < width and 0 <= y < height and grid[y][x] == 0


def _snap(grid, width, height, point):
    """Return the nearest walkable cell to ``point`` (used if a noisy SLAM
    position or a wall POI is requested)."""
    x, y = int(round(point[0])), int(round(point[1]))
    if _walkable(grid, width, height, x, y):
        return (x, y)
    seen = {(x, y)}
    q = deque([(x, y)])
    while q:
        cx, cy = q.popleft()
        for nx, ny in _neighbors(cx, cy):
            if (nx, ny) in seen:
                continue
            seen.add((nx, ny))
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            if grid[ny][nx] == 0:
                return (nx, ny)
            q.append((nx, ny))
    return (x, y)


def find_path(grid, width, height, start, goal, hazards=None, avoid_hazards=True):
    """A* shortest path from ``start`` to ``goal`` (grid cells).

    Returns a list of ``(x, y)`` cells (inclusive of start & goal) or ``None``
    when the goal is unreachable.
    """
    start = _snap(grid, width, height, start)
    goal = _snap(grid, width, height, goal)
    if start == goal:
        return [start]

    def heuristic(p):
        return abs(p[0] - goal[0]) + abs(p[1] - goal[1])

    def step_cost(p):
        cost = 1.0
        if avoid_hazards and hazards:
            for hz in hazards:
                if hz.active and math.hypot(p[0] - hz.x, p[1] - hz.y) <= hz.radius + 0.5:
                    cost += 2.0 + 1.5 * hz.severity
        return cost

    open_heap = [(heuristic(start), 0.0, start)]
    g_score = {start: 0.0}
    came_from = {}
    closed = set()

    while open_heap:
        _, gv, node = heapq.heappop(open_heap)
        if node in closed:
            continue
        closed.add(node)
        if node == goal:
            break
        x, y = node
        for nx, ny in _neighbors(x, y):
            if not _walkable(grid, width, height, nx, ny) or (nx, ny) in closed:
                continue
            ng = gv + step_cost((nx, ny))
            if ng < g_score.get((nx, ny), float("inf")):
                g_score[(nx, ny)] = ng
                came_from[(nx, ny)] = node
                heapq.heappush(open_heap, (ng + heuristic((nx, ny)), ng, (nx, ny)))

    if goal not in g_score:
        return None

    path = []
    node = goal
    while node != start:
        path.append(node)
        node = came_from[node]
    path.append(start)
    path.reverse()
    return path
