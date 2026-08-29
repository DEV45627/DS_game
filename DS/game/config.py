W, H = 1280, 800
TILE = 40

GOLD = (255, 190, 72)
GOLD_DIM = (164, 112, 46)
INK = (235, 247, 255)
DIM_TXT = (122, 151, 177)
UI_BG = (7, 10, 22)
UI_BG2 = (13, 19, 38)
UI_BORDER = (32, 235, 255)
GOOD = (181, 255, 78)
BAD = (255, 54, 116)

STONE_FLOOR_A = (10, 24, 39)
STONE_FLOOR_B = (7, 18, 32)
STONE_WALL_FACE = (14, 34, 52)
STONE_WALL_TOP = (20, 48, 68)
MORTAR = (3, 8, 18)

ROOM_META = {
    "stack": {
        "name": "STACK VAULT",
        "accent": (130, 77, 255),
        "accent2": (200, 178, 255),
        "glyph": "||",
        "tip": "LIFO - Last In, First Out. The top block always leaves first.",
    },
    "queue": {
        "name": "QUEUE HALL",
        "accent": (0, 231, 255),
        "accent2": (135, 255, 255),
        "glyph": ">>",
        "tip": "FIFO - First In, First Out. Elements leave from the FRONT.",
    },
    "list": {
        "name": "CHAIN GALLERY",
        "accent": (255, 38, 208),
        "accent2": (255, 155, 236),
        "glyph": "->",
        "tip": "Nodes link one to the next. Every journey starts at HEAD.",
    },
    "bst": {
        "name": "GROVE OF ORDER",
        "accent": (181, 255, 78),
        "accent2": (221, 255, 160),
        "glyph": "/\\",
        "tip": "LEFT < PARENT < RIGHT holds at every single node.",
    },
    "graph": {
        "name": "STAR CROSSING",
        "accent": (64, 132, 255),
        "accent2": (160, 215, 255),
        "glyph": "*",
        "tip": "Vertices joined by edges. BFS spreads wide, DFS dives deep.",
    },
    "boss": {
        "name": "THE NULL CORE",
        "accent": (255, 54, 116),
        "accent2": (255, 157, 190),
        "glyph": "X",
        "tip": "Every structure you mastered now attacks as one.",
    },
}

XP_PER_OP = 12
XP_ROOM_BASE = 45
COINS_PER_OP = 3
GEMS_PER_ROOM = 4
HP_LOSS_WRONG = 12
LEVEL_XP_BASE = 120

UNLOCK_CHAIN = {
    "queue": ("stack",),
    "list": ("stack",),
    "bst": ("queue", "list"),
    "graph": ("bst",),
    "boss": ("graph",),
}
DUNGEON_ORDER = ["stack", "queue", "list", "bst", "graph", "boss"]


def level_xp_needed(level):
    return LEVEL_XP_BASE + (level - 1) * 90


def stars_for_mistakes(mistakes):
    if mistakes == 0:
        return 3
    if mistakes <= 2:
        return 2
    return 1
