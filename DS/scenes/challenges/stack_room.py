import math

import pygame

from core.ui import FONTS, draw_text
from game.config import DIM_TXT, GOOD, INK, UI_BG
from game.missions import gen_mission  # noqa: F401
from game import theme
from scenes.challenges.arena_room import ArenaBase, Hotspot


class StackRoom(ArenaBase):
    kind = "stack"
    lesson = {
        "title": "STACK // LIFO",
        "rule": "Last In, First Out: the newest item is always at the top.",
        "how": "Push by taking a value to the stack top; pop or peek at the top beacon.",
        "why": "A stack models undo history, browser back buttons, and nested function calls.",
        "example": "Push 10, then push 20. A pop returns 20 before 10.",
    }

    def __init__(self, app, explore, key):
        from core.structures import Stack
        self.stack = Stack(6)
        self.model = self.stack
        self.blocks = []
        super().__init__(app, explore, key)
        for v in self.mission["init"]:
            self.stack.push(v)
            self.blocks.append(v)
        self.build_hotspots()

    def _stack_pos(self):
        return self.arena.centerx + 150, self.arena.bottom - 112

    def _crate_pos(self):
        return self.arena.left + 110, self.arena.bottom - 90

    def _eye_pos(self):
        return self.arena.centerx + 150, self.arena.bottom - 80

    def build_hotspots(self):
        a = self.arena
        hs = []
        st = self.step
        if st and not getattr(self, "reward_panel", None):
            if st["op"] == "push":
                cx, cy = self._crate_pos()
                hs.append(Hotspot("crate", cx, cy, f"GRAB {st['value']}",
                                  self.meta["accent"], icon=str(st["value"])))
                sx, sy = self._stack_pos()
                if self.carrying:
                    hs.append(Hotspot("stack", sx, sy - len(self.blocks) * 0,
                                      "PUSH ON TOP", self.meta["accent2"],
                                      icon="^"))
                hs.extend([
                    Hotspot("wrong_pop", self._eye_pos()[0], self._eye_pos()[1],
                            "POP TOP", theme.MAGENTA, icon="-", correct=False,
                            wrong_note="Wrong protocol: PUSH adds a new item; POP removes one."),
                    Hotspot("wrong_peek", self.arena.left + 110,
                            self.arena.top + 122, "PEEK BUFFER", theme.VIOLET,
                            icon="?", correct=False,
                            wrong_note="Wrong station: the active protocol is PUSH, not PEEK."),
                ])
            elif st["op"] == "pop":
                sx, sy = self._stack_pos()
                hs.append(Hotspot("popzone", sx, sy, "POP TOP", GOOD, icon="-"))
                hs.extend([
                    Hotspot("wrong_crate", self._crate_pos()[0], self._crate_pos()[1],
                            "GRAB NEW VALUE", theme.MAGENTA, icon="+", correct=False,
                            wrong_note="Wrong protocol: this step removes the current TOP."),
                    Hotspot("wrong_eye", self._eye_pos()[0], self._eye_pos()[1],
                            "PEEK TOP", theme.VIOLET, icon="?", correct=False,
                            wrong_note="Wrong operation: PEEK observes; this step must POP."),
                ])
            elif st["op"] == "peek":
                ex, ey = self._eye_pos()
                hs.append(Hotspot("eye", ex, ey, "PEEK TOP", (140, 220, 255), icon="i"))
                hs.extend([
                    Hotspot("wrong_pop", self._stack_pos()[0], self._stack_pos()[1],
                            "POP TOP", theme.MAGENTA, icon="-", correct=False,
                            wrong_note="Wrong operation: PEEK must not remove the TOP."),
                    Hotspot("wrong_crate", self._crate_pos()[0], self._crate_pos()[1],
                            "GRAB NEW VALUE", theme.VIOLET, icon="+", correct=False,
                            wrong_note="Wrong station: the active protocol is PEEK."),
                ])
        self.hotspots = hs

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st:
            return
        pos = (hs.x, hs.y)
        if st["op"] == "push":
            if hs.id == "crate":
                self.carrying = {"v": st["value"]}
                self.app.sfx.pop()
                self.refresh()
            elif hs.id == "stack" and self.carrying:
                ok = self.stack.push(self.carrying["v"])
                if not ok:
                    self.fail_op(pos, "The vault is FULL!")
                    return
                self.blocks.append(self.carrying["v"])
                v = self.carrying["v"]
                self.carrying = None
                self.succeed_op(pos, f"PUSHED {v} onto the top")
                self.refresh()
        elif st["op"] == "pop" and hs.id == "popzone":
            if self.stack.is_empty():
                self.fail_op(pos, "Nothing to POP!")
                return
            v = self.stack.pop()
            if self.blocks:
                self.blocks.pop()
            self.succeed_op(pos, f"POPPED {v} - top always leaves first")
            self.refresh()
        elif st["op"] == "peek" and hs.id == "eye":
            v = self.stack.peek()
            self.show_bubble(f"The TOP holds {v}", pos)
            self.succeed_op(pos, f"TOP = {v}")
            self.refresh()

    def draw_stack_visual(self, surface):
        sx, base_y = self._stack_pos()
        base_y = self.arena.bottom - 60
        bw, bh = 96, 44
        rail = pygame.Rect(sx - bw // 2 - 16, base_y + 3, bw + 32, 16)
        pygame.draw.polygon(surface, (5, 14, 27), theme.chamfer_points(rail, 5))
        pygame.draw.polygon(surface, theme.CYAN, theme.chamfer_points(rail, 5), 2)
        pygame.draw.line(surface, theme.MAGENTA, (rail.x + 12, rail.centery),
                         (rail.right - 12, rail.centery), 1)
        for i, v in enumerate(self.blocks):
            r = pygame.Rect(sx - bw // 2,
                            int(base_y - (i + 1) * (bh + 6)), bw, bh)
            glow = 0.75 + 0.25 * math.sin(pygame.time.get_ticks() * 0.003 + i)
            col = tuple(min(255, int(c * glow)) for c in self.meta["accent"])
            pygame.draw.polygon(surface, (9, 24, 42), theme.chamfer_points(r, 8))
            pygame.draw.polygon(surface, col, theme.chamfer_points(r, 8), 3)
            pygame.draw.line(surface, theme.CYAN_SOFT, (r.x + 12, r.y + 3),
                             (r.right - 12, r.y + 3), 1)
            draw_text(surface, str(v), FONTS.get("mono", 19, True), theme.INK,
                      r.center, "center")
        top_y = base_y - len(self.blocks) * (bh + 6) - 14
        draw_text(surface, "TOP // LIFO", FONTS.get("mono", 12, True), theme.CYAN_SOFT,
                  (sx + bw // 2 + 26, top_y), "midleft")
        draw_text(surface, "BASE", FONTS.get("mono", 11), theme.MUTED,
                  (sx, base_y + 22), "center")
        st = self.step
        if st and st["op"] == "push" and not self.carrying:
            cx, cy = self._crate_pos()
            bob = math.sin(pygame.time.get_ticks() * 0.004) * 4
            r = pygame.Rect(cx - 30, cy - 24 + int(bob), 60, 48)
            pygame.draw.polygon(surface, (10, 27, 43), theme.chamfer_points(r, 8))
            pygame.draw.polygon(surface, theme.MAGENTA,
                                theme.chamfer_points(r, 8), 3)
            pygame.draw.line(surface, theme.CYAN, (r.x + 9, r.y + 3),
                             (r.right - 9, r.y + 3), 1)
            draw_text(surface, str(st["value"]), FONTS.get("mono", 20, True),
                      theme.INK, r.center, "center")

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_stack_visual(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)
