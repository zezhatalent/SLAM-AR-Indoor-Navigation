"""Module 1 - Indoor Map Builder.

Defines the synthetic college floor plan as a *grid graph*: every grid cell is
one square metre and is either walkable floor, a door opening, or a solid wall.
Rooms, corridors, doors, stairs and hazard zones are described explicitly so the
rest of the system (localisation, A*, hazard detection) operates on one shared
model - exactly like a floor plan would be fed into an ARCore / SLAM pipeline.
"""

from __future__ import annotations

import math


# --------------------------------------------------------------------------- #
# Hazard zone
# --------------------------------------------------------------------------- #
class HazardZone:
    """A dangerous / noteworthy region placed on the map.

    In the real ARCore system this zone would be produced live by a YOLOv8
    object detector (wet floor, chairs, pillars, stair openings, ...).  Here we
    simulate the output of that detector with pre-defined zones.
    """

    # (label, ui colour)
    TYPE_META = {
        "wet_floor":   ("Wet Floor",   "#29b6f6"),
        "obstacle":    ("Obstacle",    "#ffa726"),
        "stairs":      ("Stairs",      "#ab47bc"),
        "debris":      ("Debris",      "#8d6e63"),
        "maintenance": ("Maintenance", "#ffd54f"),
        "low_ceiling": ("Low Ceiling", "#ef5350"),
    }

    def __init__(self, hz_id, name, htype, x, y, radius, severity, description=""):
        self.id = hz_id
        self.name = name
        self.type = htype
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.severity = severity          # 1 = minor ... 3 = critical
        self.description = description or name
        self.active = True

    @property
    def type_label(self):
        return self.TYPE_META.get(self.type, (self.type, "#9e9e9e"))[0]

    @property
    def colour(self):
        return self.TYPE_META.get(self.type, (self.type, "#9e9e9e"))[1]

    def contains(self, x, y, margin=0.0):
        return math.hypot(x - self.x, y - self.y) <= self.radius + margin

    def distance(self, x, y):
        return math.hypot(x - self.x, y - self.y)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "type_label": self.type_label,
            "x": self.x,
            "y": self.y,
            "radius": self.radius,
            "severity": self.severity,
            "description": self.description,
            "active": self.active,
            "colour": self.colour,
        }


# --------------------------------------------------------------------------- #
# Room
# --------------------------------------------------------------------------- #
class Room:
    """A named rectangular room with door openings (gaps in its walls)."""

    def __init__(self, name, x0, y0, x1, y1, category="room"):
        self.name = name
        self.x0, self.y0, self.x1, self.y1 = int(x0), int(y0), int(x1), int(y1)
        self.category = category
        self.doors = []            # list of (x, y) door cells

    @property
    def center(self):
        return ((self.x0 + self.x1 + 1) / 2.0, (self.y0 + self.y1 + 1) / 2.0)

    def contains(self, x, y):
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1

    def to_dict(self):
        return {
            "name": self.name,
            "category": self.category,
            "x0": self.x0,
            "y0": self.y0,
            "x1": self.x1,
            "y1": self.y1,
            "center": self.center,
            "doors": [{"x": x, "y": y} for x, y in self.doors],
        }


# --------------------------------------------------------------------------- #
# Indoor map
# --------------------------------------------------------------------------- #
class IndoorMap:
    """Grid based indoor map - a 48 x 40 m synthetic college floor plan.

    Layout (H shaped corridors):

        Block A (x=1..14) | west corridor | Block B (x=21..26) | east corridor | Block C (x=33..46)
        y=1..16  three rooms per block
        y=17     horizontal wall
        y=18..21 central corridor (full width)
        y=22     horizontal wall
        y=23..38 three rooms per block
        y=0 / y=39  outer walls (south gate = main entrance)
    """

    CELL_FLOOR = 0
    CELL_WALL = 1

    NAME = "College Main Building - Ground Floor"

    def __init__(self, width=48, height=40):
        self.width = width
        self.height = height
        self.grid = [[self.CELL_FLOOR] * width for _ in range(height)]
        self.corridor = [[False] * width for _ in range(height)]
        self.door_cells = []            # list of (x, y) open door cells
        self.rooms = []
        self.hazards = []
        self.pois = {}
        self._build()
        self._add_hazards()
        self._add_pois()

    # ------------------------------------------------------------------ #
    # construction helpers
    # ------------------------------------------------------------------ #
    def _wall_line(self, x0, y0, x1, y1, gaps=()):
        """Draw a 1-cell thick axis-aligned wall leaving ``gaps`` cells open (doors)."""
        gaps = set(int(g) for g in gaps)
        if x0 == x1:
            for y in range(int(min(y0, y1)), int(max(y0, y1)) + 1):
                if y in gaps:
                    self.door_cells.append((int(x0), y))
                    continue
                self.grid[y][int(x0)] = self.CELL_WALL
        elif y0 == y1:
            for x in range(int(min(x0, x1)), int(max(x0, x1)) + 1):
                if x in gaps:
                    self.door_cells.append((x, int(y0)))
                    continue
                self.grid[int(y0)][x] = self.CELL_WALL
        else:
            raise ValueError("walls must be axis aligned")

    def _carve(self, x0, y0, x1, y1, corridor=False):
        """Mark a rectangle of cells as walkable floor (corridors)."""
        for y in range(int(y0), int(y1) + 1):
            for x in range(int(x0), int(x1) + 1):
                self.grid[y][x] = self.CELL_FLOOR
                self.corridor[y][x] = bool(corridor)

    # ------------------------------------------------------------------ #
    # floor plan construction
    # ------------------------------------------------------------------ #
    def _build(self):
        w, h = self.width, self.height

        # --- outer walls --------------------------------------------------
        self._wall_line(0, 0, w - 1, 0, gaps=(23, 24))      # south gate (main entrance)
        self._wall_line(0, h - 1, w - 1, h - 1)             # north wall
        self._wall_line(0, 0, 0, h - 1)                     # west wall
        self._wall_line(w - 1, 0, w - 1, h - 1)             # east wall

        # --- corridors (H shape) ------------------------------------------
        self._carve(16, 1, 19, 38, corridor=True)           # west vertical corridor
        self._carve(28, 1, 31, 38, corridor=True)           # east vertical corridor
        self._carve(1, 18, 46, 21, corridor=True)           # central horizontal corridor

        # --- vertical wall columns ------------------------------------------
        # x=15 separates block A (x=1..14) from the west corridor
        self._wall_line(15, 1, 15, 16, gaps=(3, 9, 14))
        self._wall_line(15, 23, 15, 38, gaps=(26, 31, 36))
        # x=20 separates the west corridor from block B (x=21..26)
        self._wall_line(20, 1, 20, 16, gaps=(3, 9, 14))
        self._wall_line(20, 23, 20, 38, gaps=(26, 31, 36))
        # x=27 separates block B from the east corridor (x=28..31)
        self._wall_line(27, 1, 27, 16, gaps=(3, 9, 14))
        self._wall_line(27, 23, 27, 38, gaps=(26, 31, 36))
        # x=32 separates the east corridor from block C (x=33..46)
        self._wall_line(32, 1, 32, 16, gaps=(3, 9, 14))
        self._wall_line(32, 23, 32, 38, gaps=(26, 31, 36))

        # --- horizontal walls around the central corridor -------------------
        self._wall_line(1, 17, 15, 17, gaps=(8,))
        self._wall_line(20, 17, 27, 17, gaps=(23,))
        self._wall_line(32, 17, 46, 17, gaps=(39,))
        self._wall_line(1, 22, 15, 22, gaps=(8,))
        self._wall_line(20, 22, 27, 22, gaps=(23,))
        self._wall_line(32, 22, 46, 22, gaps=(39,))

        # --- interior walls inside each block --------------------------------
        # lower blocks (y=1..16) split at y=6 and y=12
        for x0, x1 in ((1, 14), (21, 26), (33, 46)):
            mid = (x0 + x1) // 2
            self._wall_line(x0, 6, x1, 6, gaps=(mid,))
            self._wall_line(x0, 12, x1, 12, gaps=(mid,))
        # upper blocks (y=23..38) split at y=29 and y=34
        for x0, x1 in ((1, 14), (21, 26), (33, 46)):
            mid = (x0 + x1) // 2
            self._wall_line(x0, 29, x1, 29, gaps=(mid,))
            self._wall_line(x0, 34, x1, 34, gaps=(mid,))

        self._register_rooms()

    def _register_rooms(self):
        specs = [
            # name, category, x0, y0, x1, y1
            ("Library",          "library",      1,  1, 14,  5),
            ("Computer Lab",     "computer_lab", 1,  7, 14, 11),
            ("Classroom 101",    "classroom",    1, 13, 14, 16),
            ("Classroom 102",    "classroom",    1, 23, 14, 28),
            ("Stairwell West",   "stairs",       1, 30, 14, 33),
            ("Restroom",         "restroom",     1, 35, 14, 38),
            ("Reception",        "entrance",    21,  1, 26,  5),
            ("Lecture Hall 2",   "lecture_hall", 21,  7, 26, 11),
            ("Laboratory",       "lab",         21, 13, 26, 16),
            ("Classroom 201",    "classroom",   21, 23, 26, 28),
            ("Staff Room",       "office",      21, 30, 26, 33),
            ("Server Room",      "service",     21, 35, 26, 38),
            ("Cafeteria",        "cafeteria",   33,  1, 46,  5),
            ("Auditorium",       "auditorium",  33,  7, 46, 11),
            ("Classroom 301",    "classroom",   33, 13, 46, 16),
            ("Classroom 302",    "classroom",   33, 23, 46, 28),
            ("Lounge",           "lounge",      33, 30, 46, 33),
            ("Admin Office",     "office",      33, 35, 46, 38),
        ]
        for (name, cat, x0, y0, x1, y1) in specs:
            room = Room(name, x0, y0, x1, y1, cat)
            room.doors = [c for c in self.door_cells if self._adjacent(room, c[0], c[1])]
            self.rooms.append(room)

    @staticmethod
    def _adjacent(room, cx, cy):
        if cx == room.x0 - 1 and room.y0 <= cy <= room.y1:
            return True
        if cx == room.x1 + 1 and room.y0 <= cy <= room.y1:
            return True
        if cy == room.y0 - 1 and room.x0 <= cx <= room.x1:
            return True
        if cy == room.y1 + 1 and room.x0 <= cx <= room.x1:
            return True
        return False

    # ------------------------------------------------------------------ #
    # hazards & points of interest
    # ------------------------------------------------------------------ #
    def _add_hazards(self):
        """Simulated YOLOv8-style detections: predefined hazard zones."""
        self.hazards = [
            HazardZone("hz_1", "Wet floor (Restroom)", "wet_floor", 17, 36, 2.5, 2,
                       "Freshly mopped floor near the restroom."),
            HazardZone("hz_2", "Debris / boxes", "obstacle", 18, 10, 2.0, 2,
                       "Stacked boxes left in the west corridor."),
            HazardZone("hz_3", "Stairwell (level change)", "stairs", 8, 31, 3.0, 3,
                       "Open stairwell - keep a safe distance."),
            HazardZone("hz_4", "Wet floor (Cafeteria)", "wet_floor", 44, 3, 2.5, 2,
                       "Slippery spill in the cafeteria."),
            HazardZone("hz_5", "Maintenance work", "maintenance", 30, 29, 2.5, 2,
                       "Maintenance work in the east corridor."),
            HazardZone("hz_6", "Low ceiling / pipe", "low_ceiling", 29, 12, 1.8, 1,
                       "Low pipe above the east corridor."),
            HazardZone("hz_7", "Loose chair", "obstacle", 25, 20, 1.5, 1,
                       "Loose chair near the central corridor."),
        ]

    def _add_pois(self):
        """Named destinations the user can navigate to."""
        self.pois = {r.name: r.center for r in self.rooms}
        self.pois["Main Entrance"] = (23.5, 1.0)

    # ------------------------------------------------------------------ #
    # queries
    # ------------------------------------------------------------------ #
    def is_wall(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return True
        return self.grid[y][x] == self.CELL_WALL

    def walkable(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height and self.grid[y][x] == self.CELL_FLOOR

    def nearest_room(self, x, y):
        best, best_d = None, float("inf")
        for r in self.rooms:
            d = (x - r.center[0]) ** 2 + (y - r.center[1]) ** 2
            if d < best_d:
                best, best_d = r, d
        return best

    def get_poi(self, name):
        if not name:
            return None
        key = name.strip().lower()
        for poi_name, (x, y) in self.pois.items():
            if poi_name.lower() == key:
                return (x, y)
        for r in self.rooms:
            if r.name.lower() == key or key in r.name.lower():
                return r.center
        return None

    def merged_walls(self):
        """Merge wall cells into larger rectangles for efficient 3D rendering."""
        visited = set()
        rects = []
        for y in range(self.height):
            for x in range(self.width):
                if self.grid[y][x] != self.CELL_WALL or (x, y) in visited:
                    continue
                x2 = x
                while (x2 + 1 < self.width and self.grid[y][x2 + 1] == self.CELL_WALL
                       and (x2 + 1, y) not in visited):
                    x2 += 1
                y2 = y
                expand = True
                while expand and y2 + 1 < self.height:
                    for xx in range(x, x2 + 1):
                        if self.grid[y2 + 1][xx] != self.CELL_WALL or (xx, y2 + 1) in visited:
                            expand = False
                            break
                    if expand:
                        y2 += 1
                for yy in range(y, y2 + 1):
                    for xx in range(x, x2 + 1):
                        visited.add((xx, yy))
                rects.append((x, y, x2, y2))
        return rects

    def to_dict(self):
        return {
            "name": self.NAME,
            "width": self.width,
            "height": self.height,
            "grid": self.grid,                                  # rows y -> [x]
            "corridor": self.corridor,                          # rows y -> [bool]
            "doors": [list(c) for c in self.door_cells],
            "walls": [list(r) for r in self.merged_walls()],    # [x0, y0, x1, y1]
            "rooms": [r.to_dict() for r in self.rooms],
            "hazards": [h.to_dict() for h in self.hazards],
            "pois": self.pois,
        }
