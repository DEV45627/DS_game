import math
import random

import pygame

from core.ui import FONTS, draw_text
from game import fx, theme
from game.config import DIM_TXT, H, INK, W
from game.entities import Hero
from game.joystick import ActionButton, VirtualJoystick
from scenes.challenges.base_room import ChallengeBase


class OpenWorld:
    def solid_at_px(self, x, y):
        return False


class Hotspot:
    def __init__(self, id_, x, y, label, color, icon=None, radius=46,
                 correct=True, wrong_note=None):
        self.id = id_
        self.x = x
        self.y = y
        self.label = label
        self.color = color
        self.icon = icon or "?"
        self.radius = radius
        self.correct = correct
        self.wrong_note = wrong_note


class ArenaBase(ChallengeBase):
    kind = None

    def __init__(self, app, explore, key):
        super().__init__(app, explore, key)
        self.arena = self.viz.copy()
        self.world = OpenWorld()
        self.hero = Hero(self.arena.centerx, self.arena.bottom - 70)
        self.stick = VirtualJoystick((128, H - 62), 52)
        self.action_btn = ActionButton((W - 104, H - 62), 48)
        self.hotspots = []
        self.near_id = None
        self.carrying = None
        self.bubble = None
        self.build_hotspots()

    def build_hotspots(self):
        raise NotImplementedError

    def refresh(self):
        self.build_hotspots()

    def on_use(self, hs):
        raise NotImplementedError

    def reject_if_wrong(self, hs):
        if hs.correct:
            return False
        note = hs.wrong_note or "INVALID ACTION - read the active protocol"
        self.fail_op((hs.x, hs.y), note)
        return True

    def arena_clamp(self):
        m = 26
        self.hero.x = max(self.arena.left + m, min(self.arena.right - m, self.hero.x))
        self.hero.y = max(self.arena.top + 40, min(self.arena.bottom - m, self.hero.y))

    def nearest_hotspot(self):
        best = None
        bd = 1e9
        for hs in self.hotspots:
            d = math.hypot(hs.x - self.hero.x, (hs.y - self.hero.y) * 1.4)
            if d < bd:
                bd = d
                best = hs
        if best and bd <= best.radius + 34:
            return best
        return None

    def try_interact(self):
        if getattr(self, "reward_panel", None) or self.locked_out:
            return
        hs = self.nearest_hotspot()
        if hs:
            if not hs.correct:
                self.fail_op((hs.x, hs.y),
                             hs.wrong_note or "INVALID ACTION - read the active protocol")
                return
            self.on_use(hs)

    def handle(self, event):
        if self.handle_common(event):
            return
        if self.locked_out:
            return
        if getattr(self, "reward_panel", None):
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                fin = getattr(self, "btn_finish", None)
                if fin and fin.rect.collidepoint(event.pos):
                    self.app.sfx.click()
                    from scenes.explore import ExploreScene
                    self.app.replace_with(lambda a: ExploreScene(a, self.progress))
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
            self.try_interact()
            return
        if self.action_btn.handle(event):
            self.try_interact()
            return
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP,
                          pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                          pygame.MOUSEBUTTONUP):
            self.stick.handle(event)

    def update(self, dt):
        self.update_common(dt)
        if self.locked_out:
            self.action_btn.update(dt)
            return
        if not self.lesson_open:
            pressed = pygame.key.get_pressed()
            vec = self.stick.move_vec(pressed)
            self.hero.update(dt, vec, self.world)
            self.arena_clamp()
        self.action_btn.update(dt)
        near = self.nearest_hotspot()
        self.near_id = near.id if near else None
        if self.bubble and pygame.time.get_ticks() > self.bubble[2]:
            self.bubble = None
        for hs in self.hotspots:
            pass

    def draw_arena_floor(self, surface):
        r = self.arena.copy()
        theme.glass_panel(surface, r, self.meta["accent"], alpha=255,
                          radius=18, gems=False)
        inner = r.inflate(-12, -12)
        floor = theme.vgrad(inner.size, (10, 24, 43), (4, 9, 21))
        surface.blit(floor, inner.topleft)
        grid = pygame.Surface(inner.size, pygame.SRCALPHA)
        for x in range(0, inner.w, 34):
            pygame.draw.line(grid, (*theme.CYAN, 22 if x % 68 else 42), (x, 0),
                             (x, inner.h), 1)
        for y in range(0, inner.h, 34):
            pygame.draw.line(grid, (*theme.MAGENTA, 15 if y % 68 else 31), (0, y),
                             (inner.w, y), 1)
        for x in range(-inner.h, inner.w + inner.h, 90):
            pygame.draw.line(grid, (*self.meta["accent"], 14),
                             (inner.w // 2, inner.h // 2), (x, inner.h), 1)
        for y in range(8, inner.h, 8):
            pygame.draw.line(grid, (120, 220, 240, 8), (0, y),
                             (inner.w, y), 1)
        surface.blit(grid, inner.topleft)
        pygame.draw.rect(surface, (42, 102, 131), inner, 1, border_radius=8)
        theme.corner_brackets(surface, r.inflate(-2, -2),
                              theme.CYAN, length=22)
        theme.section_label(surface, "INTERACTION GRID",
                            (inner.x + 18, inner.y + 16),
                            theme.CYAN_SOFT)
        draw_text(surface, "MOVE TO BEACON  //  E OR TAP USE",
                  FONTS.get("mono", 10), theme.MUTED,
                  (inner.right - 18, inner.y + 17), "topright")
        t = pygame.time.get_ticks() * 0.001
        ring = pygame.Surface((r.width, r.height), pygame.SRCALPHA)
        cx, cy = r.w // 2, r.h // 2
        for i in range(3):
            rad = min(cx, cy) - 34 - i * 22
            a = int(18 + 10 * math.sin(t * 1.2 + i))
            pygame.draw.ellipse(ring, (*theme.CYAN, a),
                                (cx - rad, cy - rad * 0.55,
                                 rad * 2, rad * 1.1), 2)
        sweep_x = int((t * 140) % max(1, r.w))
        pygame.draw.line(ring, (*theme.MAGENTA, 70), (sweep_x, 0),
                         (sweep_x - 40, r.h), 1)
        surface.blit(ring, r.topleft)

    def draw_hotspots(self, surface, t):
        for hs in self.hotspots:
            hov = hs.id == self.near_id
            pulse = 0.5 + 0.5 * math.sin(t * 4 + hs.x * 0.01)
            col = hs.color
            rr = int(34 * (1.0 + 0.12 * pulse if hov else 0.9))
            fx.add_glow(surface, (hs.x, hs.y), rr + 20, col,
                        alpha=80 if hov else 34, flicker=0.9 + pulse * 0.12)
            points = []
            for i in range(6):
                angle = i * math.tau / 6 + math.pi / 6
                points.append((int(hs.x + math.cos(angle) * rr),
                               int(hs.y + math.sin(angle) * rr)))
            pygame.draw.polygon(surface, (7, 18, 32), points)
            pygame.draw.polygon(surface, col, points, 3 if not hov else 5)
            pygame.draw.circle(surface, (*theme.CYAN_SOFT, 85),
                               (int(hs.x), int(hs.y)), max(4, rr - 9), 1)
            f = FONTS.get("mono", 20, True)
            ic = f.render(hs.icon, True, col)
            surface.blit(ic, ic.get_rect(center=(int(hs.x), int(hs.y))))
            lf = FONTS.get("sans", 12, True)
            lab = hs.label if hov else hs.label.split("(")[0]
            label_w = lf.size(lab)[0] + 22
            label_r = pygame.Rect(int(hs.x - label_w / 2),
                                  int(hs.y - rr - 32), label_w, 24)
            if hov:
                theme.glass_panel(surface, label_r, col, alpha=242,
                                  radius=5, gems=False)
            else:
                pygame.draw.polygon(surface, (7, 15, 29), theme.chamfer_points(label_r, 5))
                pygame.draw.polygon(surface, (42, 78, 103),
                                    theme.chamfer_points(label_r, 5), 1)
            draw_text(surface, lab, lf, col if hov else theme.MUTED,
                      label_r.center, "center")
            if hov:
                bob = math.sin(t * 6) * 3
                pygame.draw.line(surface, theme.MAGENTA,
                                 (hs.x, hs.y - rr - 8 + bob),
                                 (hs.x, hs.y - rr - 1 + bob), 2)

    def draw_carrying(self, surface):
        if not self.carrying:
            return
        hx = int(self.hero.x)
        hy = int(self.hero.y) - 44
        r = pygame.Rect(hx - 32, hy - 20, 64, 40)
        glow = 0.6 + 0.4 * math.sin(pygame.time.get_ticks() * 0.006)
        col = tuple(min(255, int(c * glow)) for c in self.meta["accent"])
        theme.glass_panel(surface, r, col, alpha=242, radius=10, gems=False)
        draw_text(surface, str(self.carrying["v"]), FONTS.get("mono", 19, True),
                  INK, r.center, "center")
        draw_text(surface, "DATA IN HAND", FONTS.get("mono", 9, True), theme.CYAN_SOFT,
                  (hx, hy - 26), "center")
        pygame.draw.line(surface, col, (hx, hy + 20), (hx, hy + 30), 2)

    def draw_bubble(self, surface):
        if not self.bubble:
            return
        text, pos, _ = self.bubble
        f = FONTS.get("sans", 17, True)
        w_ = f.size(text)[0] + 28
        r = pygame.Rect(int(pos[0]) - w_ // 2, int(pos[1]) - 74, w_, 36)
        theme.glass_panel(surface, r, theme.MAGENTA, alpha=242, radius=7, gems=False)
        draw_text(surface, text, f, INK, r.center, "center")

    def show_bubble(self, text, pos, ms=1600):
        self.bubble = (text, pos, pygame.time.get_ticks() + ms)

    def draw_base_layer(self, surface):
        t = pygame.time.get_ticks() * 0.001
        self.draw_arena_floor(surface)
        self.draw_hotspots(surface, t)
        self.hero.draw(surface, (0, 0), t)
        self.draw_carrying(surface)
        self.parts.draw(surface)
        self.floats.draw(surface)
        self.draw_chrome(surface)
        self.draw_checklist(surface)
        near = self.near_id
        if near:
            draw_text(surface, "[ E ]  EXECUTE", FONTS.get("mono", 13, True), theme.CYAN,
                      (self.viz.right - 20, self.viz.top + 34), "topright")
        self.action_btn.draw(surface, active=bool(near),
                             label="USE" if near else ". . .")
        self.stick.draw(surface)
        self.draw_reward(surface)
