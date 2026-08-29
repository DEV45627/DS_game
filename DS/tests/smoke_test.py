import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

pygame.init()
screen = pygame.display.set_mode((1280, 800))

from core.ui import Sfx
from scenes.base import App
from scenes.hub import HubScene
from scenes.neon_chain import NeonChainScene
from scenes.ancient_grove import AncientGroveScene
from scenes.star_network import StarNetworkScene

CLICK = lambda pos: pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (int(pos[0]), int(pos[1])), "button": 1})
KEY = lambda k: pygame.event.Event(pygame.KEYDOWN, {"key": k})


def boot(scene_cls):
    app = App(screen, Sfx())
    scene = scene_cls(app)
    app.push(scene)
    return app, scene


def skip_intro(scene):
    scene.handle(CLICK((640, 700)))
    scene.update(0.016)
    assert scene.state == "play" and scene.mission is not None


def run_frames(scene, n=5):
    for _ in range(n):
        scene.update(0.016)
        scene.draw(screen)


def test_hub():
    app = App(screen, Sfx())
    hub = HubScene(app)
    app.push(hub)
    for _ in range(10):
        hub.update(0.016)
        hub.draw(screen)
    card = hub.cards[0]
    hub.handle(CLICK(card.rect.center))
    from scenes.base import Scene
    assert app.scene is not None and app.scene is not hub
    assert isinstance(app.scene, NeonChainScene)
    print("HUB ok -> card click launches NeonChain")


def test_neon_chain():
    app, sc = boot(NeonChainScene)
    skip_intro(sc)
    for attempt in range(6):
        if sc.mission is None:
            break
        m = dict(sc.mission)
        before_score = sc.score
        if m["type"] == "insert":
            pos = (sc.slot_center_x(m["index"]), 452)
        elif m["type"] == "delete":
            vis = next(v for v in sc.visuals if v["value"] == m["value"])
            pos = (vis["x"], vis["y"])
        else:
            idx = 0
            target_idx = next(i for i, v in enumerate(sc.visuals) if v["value"] == m["value"])
            while sc.mission is not None and sc.mission.get("type") == "trace" and idx <= target_idx:
                v = sc.visuals[idx]
                sc.handle(CLICK((v["x"], v["y"])))
                run_frames(sc, 2)
                idx += 1
            break
        sc.handle(CLICK(pos))
        run_frames(sc, 3)
        if sc.score > before_score and sc.model.contains(m.get("value", -999)):
            break
    run_frames(sc, 40)
    assert sc.missions_cleared >= 1 or sc.score > 0, f"no progress: {sc.missions_cleared}, {sc.score}"
    print(f"NEON CHAIN ok -> mission '{m['type']}' solved, score={sc.score}, lives={sc.lives}")


def test_ancient_grove():
    app, sc = boot(AncientGroveScene)
    skip_intro(sc)
    steps = 0
    while sc.mission is not None and steps < 24:
        seed = sc.seed_value
        cur = sc.cursor
        side = "L" if seed < cur.value else "R"
        child = cur.left if side == "L" else cur.right
        zone = None
        for z in sc.zones:
            if z["kind"] == "ghost" and z["side"] == side and child is None:
                zone = z
                break
            if z["kind"] == "orb" and child is not None and z["uid"] == child.uid:
                zone = z
                break
        assert zone is not None, f"no zone for side {side}: {sc.zones}"
        sc.handle(CLICK((zone["x"], zone["y"])))
        run_frames(sc, 2)
        steps += 1
    run_frames(sc, 60)
    assert sc.missions_cleared >= 1, "grove mission not completed"
    vals = sc.tree.inorder()
    assert vals == sorted(vals), "BST invariant broken after gameplay"
    print(f"ANCIENT GROVE ok -> seed guided, tree={vals}, score={sc.score}")


def test_star_network():
    app, sc = boot(StarNetworkScene)
    skip_intro(sc)
    for attempt in range(8):
        if sc.mission is None:
            break
        m = dict(sc.mission)
        if m["type"] in ("bfs", "dfs"):
            name = m["order"][sc.mission["progress"]]
            pos = sc.pos[name]
        else:
            path = sc.graph.shortest_path(m["src"], m["dst"])[1]
            nxt_i = len(sc.mission["path"])
            if nxt_i >= len(path):
                break
            name = path[nxt_i]
            pos = sc.pos[name]
        before = sc.score
        sc.handle(CLICK(pos))
        run_frames(sc, 2)
        if sc.score > before:
            break
    run_frames(sc, 50)
    assert sc.missions_cleared >= 1, "network op not completed"
    order_check = sc.graph.connected()
    assert order_check, "generated graph not connected"
    print(f"STAR NETWORK ok -> op '{m['type']}' cleared, score={sc.score}, nodes={len(sc.pos)}")


def test_pause_and_return():
    app, sc = boot(NeonChainScene)
    skip_intro(sc)
    sc.handle(KEY(pygame.K_ESCAPE))
    assert sc.paused
    sc.handle(KEY(pygame.K_ESCAPE))
    assert not sc.paused
    app.pop()
    assert app.running is False
    print("PAUSE/HUB RETURN ok")


def solve_neon_step(sc):
    m = sc.mission
    if m is None:
        return False
    if m["type"] == "insert":
        pos = (sc.slot_center_x(m["index"]), 452)
    elif m["type"] == "delete":
        vis = next(v for v in sc.visuals if v["value"] == m["value"])
        pos = (vis["x"], vis["y"])
    else:
        target_idx = next(i for i, v in enumerate(sc.visuals) if v["value"] == m["value"])
        idx = sc.mission.get("cursor", -1) + 1
        v = sc.visuals[idx]
        assert idx <= target_idx
        pos = (v["x"], v["y"])
    sc.handle(CLICK(pos))
    return True


def solve_grove_step(sc):
    if sc.mission is None:
        return False
    cur = sc.cursor
    side = "L" if sc.seed_value < cur.value else "R"
    child = cur.left if side == "L" else cur.right
    zone = next((z for z in sc.zones if (z["kind"] == "ghost" and child is None and z["side"] == side)
                 or (z["kind"] == "orb" and child is not None and z["uid"] == child.uid)), None)
    assert zone is not None, f"zones missing for {side}: {sc.zones}"
    sc.handle(CLICK((zone["x"], zone["y"])))
    return True


def solve_network_step(sc):
    m = sc.mission
    if m is None:
        return False
    if m["type"] in ("bfs", "dfs"):
        name = m["order"][m["progress"]]
    else:
        path = sc.graph.shortest_path(m["src"], m["dst"])[1]
        name = path[len(m["path"])]
    sc.handle(CLICK(sc.pos[name]))
    return True


def grind(scene_cls, solver, missions=7):
    app, sc = boot(scene_cls)
    skip_intro(sc)
    cleared_start = 0
    idle_frames = 0
    while sc.missions_cleared < missions:
        assert sc.state == "play" and sc.lives > 0, \
            f"{scene_cls.__name__} died: lives={sc.lives}, cleared={sc.missions_cleared}"
        acted = solver(sc)
        if acted:
            idle_frames = 0
            run_frames(sc, 3)
        else:
            run_frames(sc, 10)
            idle_frames += 10
            if idle_frames > 400:
                raise AssertionError(f"{scene_cls.__name__} stalled, cleared={sc.missions_cleared}")
    run_frames(sc, 160)
    print(f"{scene_cls.__name__} GRIND ok -> {sc.missions_cleared} missions, "
          f"L{sc.level}, score={sc.score}, lives={sc.lives}, acc={100*sc.hits//(sc.hits+sc.misses)}%")


def test_multi_missions():
    random.seed(7)
    grind(NeonChainScene, solve_neon_step)
    grind(AncientGroveScene, solve_grove_step)
    grind(StarNetworkScene, solve_network_step)


if __name__ == "__main__":
    random.seed(42)
    test_hub()
    test_neon_chain()
    test_ancient_grove()
    test_star_network()
    test_pause_and_return()
    test_multi_missions()
    print("\nALL GAMEPLAY SMOKE TESTS PASSED")
