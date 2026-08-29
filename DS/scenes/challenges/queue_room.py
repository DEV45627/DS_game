import math

import pygame

from core.ui import FONTS, draw_text
from game.config import DIM_TXT, GOOD, INK, UI_BG
from game import theme
from scenes.challenges.arena_room import ArenaBase, Hotspot


class QueueRoom(ArenaBase):
    kind = "queue"
    lesson = {
        "title": "QUEUE // FIFO",
        "rule": "First In, First Out: the oldest item leaves from the front.",
        "how": "Enqueue at the rear slot; dequeue or inspect the front gate.",
        "why": "A queue models printer jobs, service lines, and breadth-first search.",
        "example": "Enqueue 10, then 20. A dequeue returns 10 before 20.",
    }

    def __init__(self, app, explore, key):
        from core.structures import Queue
        self.queue = Queue(6)
        self.model = self.queue
        self.blocks = []
        super().__init__(app, explore, key)
        for v in self.mission["init"]:
            self.queue.enqueue(v)
            self.blocks.append(v)
        self.build_hotspots()

    def _lane_y(self):
        return self.arena.centery + 20

    def _rear_slot(self):
        return self.arena.right - 130, self._lane_y()

    def _rear_door(self):
        return self.arena.right - 130, self.arena.top + 74

    def _front_gate(self):
        return self.arena.left + 130, self._lane_y()

    def _front_eye(self):
        return self.arena.left + 130, self.arena.bottom - 84

    def build_hotspots(self):
        hs = []
        st = self.step
        if st and not getattr(self, "reward_panel", None):
            if st["op"] == "enqueue":
                dx, dy = self._rear_door()
                hs.append(Hotspot("crate", dx, dy, f"TAKE {st['value']}",
                                  self.meta["accent"], icon=str(st["value"])))
                if self.carrying:
                    rx, ry = self._rear_slot()
                    hs.append(Hotspot("slot", rx, ry - 52, "JOIN REAR",
                                      self.meta["accent2"], icon="v"))
                hs.extend([
                    Hotspot("wrong_gate", self._front_gate()[0], self._front_gate()[1],
                            "DEQUEUE FRONT", theme.MAGENTA, icon="-", correct=False,
                            wrong_note="Wrong protocol: ENQUEUE joins the REAR; DEQUEUE removes the FRONT."),
                    Hotspot("wrong_eye", self._front_eye()[0], self._front_eye()[1],
                            "SEE FRONT", theme.VIOLET, icon="?", correct=False,
                            wrong_note="Wrong station: this step adds a new item to the queue."),
                ])
            elif st["op"] == "dequeue":
                fx_, fy_ = self._front_gate()
                hs.append(Hotspot("gate", fx_, fy_, "DEQUEUE FRONT", GOOD,
                                  icon="-"))
                hs.extend([
                    Hotspot("wrong_door", self._rear_door()[0], self._rear_door()[1],
                            "TAKE NEW VALUE", theme.MAGENTA, icon="+", correct=False,
                            wrong_note="Wrong protocol: DEQUEUE removes from the FRONT."),
                    Hotspot("wrong_slot", self._rear_slot()[0], self._rear_slot()[1] - 52,
                            "JOIN REAR", theme.VIOLET, icon="v", correct=False,
                            wrong_note="Wrong operation: JOIN REAR is ENQUEUE, not DEQUEUE."),
                ])
            elif st["op"] == "front":
                ex, ey = self._front_eye()
                hs.append(Hotspot("eye", ex, ey, "SEE FRONT", (140, 220, 255),
                                  icon="i"))
                hs.extend([
                    Hotspot("wrong_gate", self._front_gate()[0], self._front_gate()[1],
                            "DEQUEUE FRONT", theme.MAGENTA, icon="-", correct=False,
                            wrong_note="Wrong operation: FRONT only observes; it does not remove."),
                    Hotspot("wrong_door", self._rear_door()[0], self._rear_door()[1],
                            "TAKE NEW VALUE", theme.VIOLET, icon="+", correct=False,
                            wrong_note="Wrong station: the active protocol is FRONT."),
                ])
        self.hotspots = hs

    def on_use(self, hs):
        if self.reject_if_wrong(hs):
            return
        st = self.step
        if not st:
            return
        pos = (hs.x, hs.y)
        if st["op"] == "enqueue":
            if hs.id == "crate":
                self.carrying = {"v": st["value"]}
                self.app.sfx.pop()
                self.refresh()
            elif hs.id == "slot" and self.carrying:
                ok = self.queue.enqueue(self.carrying["v"])
                if not ok:
                    self.fail_op(pos, "The hall is FULL!")
                    return
                self.blocks.append(self.carrying["v"])
                v = self.carrying["v"]
                self.carrying = None
                self.succeed_op(pos, f"ENQUEUED {v} at the REAR")
                self.refresh()
        elif st["op"] == "dequeue" and hs.id == "gate":
            if self.queue.is_empty():
                self.fail_op(pos, "The line is empty!")
                return
            v = self.queue.dequeue()
            if self.blocks:
                self.blocks.pop(0)
            self.succeed_op(pos, f"DEQUEUED {v} - first come, first served")
            self.refresh()
        elif st["op"] == "front" and hs.id == "eye":
            v = self.queue.front()
            self.show_bubble(f"The FRONT holds {v}", pos)
            self.succeed_op(pos, f"FRONT = {v}")
            self.refresh()

    def draw_lane(self, surface):
        a = self.arena
        lane_y = self._lane_y()
        lane = pygame.Rect(a.x + 60, lane_y - 34, a.w - 120, 68)
        pygame.draw.polygon(surface, (5, 17, 29), theme.chamfer_points(lane, 12))
        pygame.draw.polygon(surface, theme.CYAN, theme.chamfer_points(lane, 12), 2)
        pygame.draw.line(surface, theme.MAGENTA, (lane.x + 18, lane.y + 7),
                         (lane.right - 18, lane.y + 7), 1)
        t = pygame.time.get_ticks() * 0.001
        n = len(self.blocks) + 1
        for k in range(n):
            ax = lane.x + 26 + k * max(40, (lane.w - 60) // max(1, n))
            al = 0.3 + 0.25 * math.sin(t * 3 + k * 0.9)
            col = tuple(int(c * al) for c in self.meta["accent"])
            pygame.draw.line(surface, col, (ax, lane_y), (ax + 24, lane_y), 3)
            pygame.draw.polygon(surface, col,
                                [(ax + 31, lane_y), (ax + 23, lane_y - 5),
                                 (ax + 23, lane_y + 5)])
        bw, bh = 86, 50
        for i, v in enumerate(self.blocks):
            bx = lane.x + 30 + i * (bw + 14)
            r = pygame.Rect(bx, lane_y - bh // 2, bw, bh)
            glow = 0.75 + 0.25 * math.sin(t * 3 + i)
            col = tuple(min(255, int(c * glow)) for c in self.meta["accent"])
            pygame.draw.polygon(surface, (9, 28, 42), theme.chamfer_points(r, 8))
            pygame.draw.polygon(surface, col, theme.chamfer_points(r, 8), 3)
            pygame.draw.line(surface, theme.CYAN_SOFT, (r.x + 12, r.y + 3),
                             (r.right - 12, r.y + 3), 1)
            draw_text(surface, str(v), FONTS.get("mono", 19, True), theme.INK,
                      r.center, "center")
            tag = "FRONT" if i == 0 else (
                "REAR" if i == len(self.blocks) - 1 else str(i))
            draw_text(surface, tag, FONTS.get("mono", 10),
                      theme.MAGENTA if i == 0 else theme.MUTED,
                      (r.centerx, r.top - 12), "center")
        fx_, fy_ = self._front_gate()
        draw_text(surface, "FRONT // DEQUEUE", FONTS.get("mono", 11), theme.CYAN_SOFT,
                  (fx_, lane_y + 44), "center")
        rx, _ry = self._rear_slot()
        draw_text(surface, "REAR // ENQUEUE", FONTS.get("mono", 11), theme.CYAN_SOFT,
                  (rx, lane_y + 44), "center")
        st = self.step
        if st and st["op"] == "enqueue" and not self.carrying:
            dx, dy = self._rear_door()
            bob = math.sin(t * 4) * 4
            r = pygame.Rect(dx - 27, dy - 22 + int(bob), 54, 44)
            pygame.draw.polygon(surface, (10, 28, 42), theme.chamfer_points(r, 8))
            pygame.draw.polygon(surface, theme.MAGENTA,
                                theme.chamfer_points(r, 8), 3)
            draw_text(surface, str(st["value"]), FONTS.get("mono", 18, True),
                      theme.INK, r.center, "center")

    def draw(self, surface):
        surface.fill(UI_BG)
        self.draw_base_layer(surface)
        self.draw_lane(surface)
        self.draw_bubble(surface)
        self.draw_lesson_overlay(surface)
        self.draw_restart_overlay(surface)
