import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame

from core.ui import Sfx
from game.config import TILE, W, H
from scenes.base import App
from scenes.menu import TitleScene


def use(room, hid):
    hs = next(h for h in room.hotspots if h.id == hid)
    room.on_use(hs)


def solve_room(app, room):
    guard = 0
    while not getattr(room, "done", False) and guard < 300:
        st = room.step
        if st is None:
            break
        op = st["op"]
        if op == "push":
            use(room, "crate")
            use(room, "stack")
        elif op == "pop":
            use(room, "popzone")
        elif op == "peek":
            use(room, "eye")
        elif op == "enqueue":
            use(room, "crate")
            use(room, "slot")
        elif op == "dequeue":
            use(room, "gate")
        elif op == "front":
            use(room, "eye")
        guard += 1
    assert room.done, "mission not completed"


def main():
    pygame.init()
    screen = pygame.display.set_mode((1024, 640))
    app = App(screen, sfx=Sfx(), logical=(W, H))
    app.push(TitleScene(app))
    scene = app.scene
    scene.btn_new.rect = pygame.Rect(0, 0, 1, 1)
    scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                    pos=scene.btn_new.rect.center))
    assert type(app.scene).__name__ == "ExploreScene", type(app.scene)
    print("boot -> explore OK")

    exp = app.scene
    world = exp.world
    ptx, pty = world.portal_tile_for("stack")
    exp.hero.x = (ptx + 0.5) * TILE - 30
    exp.hero.y = (pty + 0.5) * TILE
    exp.update(0.016)
    assert exp.prompt_room == "stack", exp.prompt_room
    print("portal prompt OK")

    boss_pos = world.portal_tile_for("boss")
    exp.hero.x = (boss_pos[0] + 0.5) * TILE - 20
    exp.hero.y = (boss_pos[1] + 0.5) * TILE
    exp.update(0.016)
    assert exp.prompt_room == "boss"
    exp.enter_room("boss")
    assert type(app.scene).__name__ != "StackRoom"
    print("locked boss rejected OK")

    exp.hero.x = (ptx + 0.5) * TILE - 30
    exp.enter_room("stack")
    room = app.scene
    assert type(room).__name__ == "StackRoom", type(room)
    print("entered Stack Vault OK")

    crate = next(h for h in room.hotspots if h.id == "crate")
    room.hero.x, room.hero.y = crate.x, crate.y
    assert room.nearest_hotspot() is not None
    print("arena proximity OK")

    solve_room(app, room)
    assert room.mistakes == 0
    assert exp.progress["completed"].get("stack", {}).get("stars") == 3
    print(f"stack solved clean: {len(room.steps)} ops")

    queue_portal = world.portal_tile_for("queue")
    fin = getattr(room, "btn_finish", None)
    assert fin is not None
    app.scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                        pos=fin.rect.center))
    exp2 = app.scene
    from scenes.explore import ExploreScene
    assert isinstance(exp2, ExploreScene)
    assert exp2.unlocked_fn("queue") and exp2.unlocked_fn("list")
    assert not exp2.unlocked_fn("graph") and not exp2.unlocked_fn("bst")
    print("unlock chain OK")

    exp2.hero.x = (queue_portal[0] + 0.5) * TILE - 20
    exp2.hero.y = (queue_portal[1] + 0.5) * TILE
    exp2.update(0.016)
    assert exp2.prompt_room == "queue"
    exp2.enter_room("queue")
    qroom = app.scene
    assert type(qroom).__name__ == "QueueRoom", type(qroom)
    solve_room(app, qroom)
    assert qroom.mistakes == 0
    print("queue hall solved clean")
    app.scene.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                        pos=qroom.btn_finish.rect.center))
    assert isinstance(app.scene, ExploreScene)

    for _ in range(120):
        app.scene.update(0.016)
        surf = pygame.Surface((W, H))
        app.scene.draw(surf)
    print("render loops OK")

    from game.save import clear_save, has_save
    clear_save()
    assert not has_save()
    print("save cleanup OK")
    print("ALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    main()