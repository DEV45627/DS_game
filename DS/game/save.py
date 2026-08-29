import json
import os

from game.config import (
    GEMS_PER_ROOM,
    UNLOCK_CHAIN,
    XP_ROOM_BASE,
    level_xp_needed,
    stars_for_mistakes,
)

SAVE_NAME = ".ds_dungeon_save.json"

DEFAULT_PROGRESS = {
    "level": 1,
    "xp": 0,
    "hp": 100,
    "max_hp": 100,
    "coins": 0,
    "gems": 0,
    "completed": {},
    "boss_defeated": False,
    "achievements": [],
}


def save_path():
    return os.path.join(os.path.expanduser("~"), SAVE_NAME)


def load_progress():
    data = dict(DEFAULT_PROGRESS)
    data["completed"] = {}
    data["achievements"] = []
    try:
        with open(save_path(), "r", encoding="utf-8") as fh:
            stored = json.load(fh)
        for key, value in stored.items():
            if key == "completed" and isinstance(value, dict):
                data[key].update(value)
            elif key in data:
                data[key] = value
    except (OSError, ValueError):
        pass
    for key in ("level", "xp", "hp", "max_hp", "coins", "gems"):
        if not isinstance(data[key], int) or isinstance(data[key], bool):
            data[key] = DEFAULT_PROGRESS[key]
    data["level"] = max(1, data["level"])
    data["max_hp"] = max(1, data["max_hp"])
    data["hp"] = max(1, min(data["hp"], data["max_hp"]))
    data["xp"] = max(0, data["xp"])
    data["coins"] = max(0, data["coins"])
    data["gems"] = max(0, data["gems"])
    if not isinstance(data["achievements"], list):
        data["achievements"] = []
    clean_completed = {}
    if isinstance(data["completed"], dict):
        for room, record in data["completed"].items():
            if isinstance(room, str) and isinstance(record, dict):
                stars = record.get("stars", 1)
                mistakes = record.get("mistakes", 0)
                if isinstance(stars, int) and isinstance(mistakes, int):
                    clean_completed[room] = {
                        "stars": max(1, min(3, stars)),
                        "mistakes": max(0, mistakes),
                    }
    data["completed"] = clean_completed
    if not isinstance(data["boss_defeated"], bool):
        data["boss_defeated"] = False
    return data


def store_progress(progress):
    try:
        with open(save_path(), "w", encoding="utf-8") as fh:
            json.dump(progress, fh)
        return True
    except OSError:
        return False


def clear_save():
    try:
        os.remove(save_path())
    except OSError:
        pass


def has_save():
    return os.path.exists(save_path())


def room_unlocked(progress, key):
    if key == "stack":
        return True
    for req in UNLOCK_CHAIN.get(key, ()):
        if req not in progress["completed"]:
            return False
    return True


def grant_xp(progress, amount):
    progress["xp"] += amount
    levels = 0
    while progress["xp"] >= level_xp_needed(progress["level"]):
        progress["xp"] -= level_xp_needed(progress["level"])
        progress["level"] += 1
        progress["max_hp"] += 20
        progress["hp"] = progress["max_hp"]
        levels += 1
    return levels


def complete_room(progress, key, mistakes, extra_xp=0):
    stars = stars_for_mistakes(mistakes)
    prev = progress["completed"].get(key)
    best_stars = max(stars, prev["stars"]) if prev else stars
    progress["completed"][key] = {"stars": best_stars, "mistakes": mistakes}
    xp = XP_ROOM_BASE + extra_xp + 15 * stars
    coins = 30 + 10 * stars
    gems = GEMS_PER_ROOM + (2 if stars == 3 else 0)
    progress["coins"] += coins
    progress["gems"] += gems
    levels = grant_xp(progress, xp)
    newly_unlocked = []
    for candidate, reqs in UNLOCK_CHAIN.items():
        if candidate not in progress["completed"] and room_unlocked(progress, candidate):
            if all(r in progress["completed"] for r in reqs) and candidate != key:
                newly_unlocked.append(candidate)
    achievements = []
    if len(progress["completed"]) == 5 and "dungeon_sage" not in progress["achievements"]:
        progress["achievements"].append("dungeon_sage")
        achievements.append("DUNGEON SAGE - all five rooms cleared!")
    return {
        "xp": xp,
        "coins": coins,
        "gems": gems,
        "levels": levels,
        "stars": stars,
        "unlocked": newly_unlocked,
        "achievements": achievements,
    }


def add_achievement(progress, title):
    if title not in progress["achievements"]:
        progress["achievements"].append(title)
        return True
    return False
