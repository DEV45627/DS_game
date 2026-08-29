from game.config import TILE

WALL = "#"
FLOOR = "."

WW, WH = 64, 44

HUB = (24, 16, 41, 28)

CHAMBER_RECTS = {
    "stack": (5, 5, 15, 13),
    "list": (25, 3, 35, 11),
    "queue": (45, 5, 55, 13),
    "graph": (5, 29, 15, 37),
    "bst": (45, 29, 55, 37),
    "boss": (25, 32, 35, 41),
}

PORTAL_SPOTS = {
    "stack": [(15, 9), (15, 10)],
    "list": [(29, 12), (30, 12)],
    "queue": [(44, 9), (44, 10)],
    "graph": [(15, 33), (15, 34)],
    "bst": [(44, 33), (44, 34)],
    "boss": [(29, 31), (30, 31)],
}

CORRIDORS = {
    "stack": [(15, 9, 23, 9), (23, 9, 23, 20)],
    "list": [(29, 12, 29, 16)],
    "queue": [(44, 9, 36, 9), (36, 9, 36, 20)],
    "graph": [(15, 33, 23, 33), (23, 33, 23, 24)],
    "bst": [(44, 33, 36, 33), (36, 33, 36, 24)],
    "boss": [(29, 31, 29, 28)],
}

TORCHES = [
    (25, 17), (39, 17), (25, 27), (39, 27), (32, 15),
    (14, 8), (14, 11), (45, 8), (45, 11),
    (28, 13), (31, 13),
    (14, 32), (14, 35), (45, 32), (45, 35),
    (28, 30), (31, 30),
    (7, 7), (13, 7), (7, 11), (47, 7), (53, 7), (47, 11),
    (27, 5), (33, 5),
    (7, 31), (13, 31), (7, 35), (47, 31), (53, 31), (47, 35),
    (27, 34), (33, 34), (27, 39), (33, 39),
]

PILLARS = [(27, 19), (37, 19), (27, 25), (37, 25)]


def _carve_rect(tiles, x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            tiles[y][x] = FLOOR


def _carve_line(tiles, x0, y0, x1, y1, thick=1):
    if y0 == y1:
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for dy in range(thick):
                yy = min(WH - 2, y0 + dy)
                tiles[yy][x] = FLOOR
    else:
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for dx in range(thick):
                xx = min(WW - 2, x0 + dx)
                tiles[y][xx] = FLOOR


def _rect_center(r):
    x0, y0, x1, y1 = r
    return (x0 + x1) // 2, (y0 + y1) // 2


class World:
    def __init__(self):
        self.tiles = [[WALL for _ in range(WW)] for _ in range(WH)]
        self.portals = {}
        _carve_rect(self.tiles, *HUB)
        for key, rect in CHAMBER_RECTS.items():
            _carve_rect(self.tiles, *rect)
        for segs in CORRIDORS.values():
            for x0, y0, x1, y1 in segs:
                _carve_line(self.tiles, x0, y0, x1, y1)
        for key, spot in PORTAL_SPOTS.items():
            for tx, ty in spot:
                self.tiles[ty][tx] = FLOOR
                self.portals[(tx, ty)] = key
        for px, py in PILLARS:
            self.tiles[py][px] = WALL
        self.spawn = ((HUB[0] + HUB[2]) // 2 + 0.5) * TILE, ((HUB[1] + HUB[3]) // 2 + 0.5) * TILE
        self.torches = [(tx + 0.5, ty + 0.5) for tx, ty in TORCHES]

    def solid(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= WW or ty >= WH:
            return True
        return self.tiles[ty][tx] == WALL

    def solid_at_px(self, x, y):
        return self.solid(int(x // TILE), int(y // TILE))

    def portal_here(self, x, y, radius=52.0):
        best = None
        bd = radius
        for (tx, ty), key in self.portals.items():
            cx = (tx + 0.5) * TILE
            cy = (ty + 0.5) * TILE
            d = ((cx - x) ** 2 + (cy - y) ** 2) ** 0.5
            if d < bd:
                bd = d
                best = key
        return best

    def portal_tile_for(self, key):
        for pos, k in self.portals.items():
            if k == key:
                return pos
        return None
