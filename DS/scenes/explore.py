import math
import random

import pygame

from core.ui import FONTS, draw_text
from game import fx
from game import theme
from game.config import (
    H,
    ROOM_META,
    TILE,
    UI_BG,
    W,
)
from game.entities import Hero, draw_tiles
from game.hud import Hud
from game.joystick import VirtualJoystick
from game.save import load_progress, room_unlocked
from game.world import WH, WW, World
from scenes.base import Scene

PORTAL_ORDER = ("stack", "queue", "list", "bst", "graph", "boss")


class ExploreScene(Scene):
    def __init__(self, app, progress=None):
        super().__init__(app)
        self.progress = progress or load_progress()
        self.world = World()
        self.hero = Hero(*self.world.spawn)
        self.cam = [0.0, 0.0]
        self.stick = VirtualJoystick((150, H - 150), 84)
        self.hud = Hud(self.world, lambda k: room_unlocked(self.progress, k))
        self.torches = list(self.world.torches)
        self.flames = [random.uniform(0, 10) for _ in self.torches]
        self.embers = fx.Embers()
        self.dust = [(random.uniform(0, W * 3), random.uniform(0, H * 2),
                      random.uniform(6, 22)) for _ in range(46)]
        self.prompt_room = None
        self.fade = 1.0

    def unlocked_fn(self, key):
        return room_unlocked(self.progress, key)

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_e and self.prompt_room:
                self.enter_room(self.prompt_room)
            elif event.key == pygame.K_ESCAPE:
                from scenes.menu import PauseScene
                self.app.push(PauseScene(self.app, self))
            return
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP,
                          pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION,
                          pygame.MOUSEBUTTONUP):
            self.stick.handle(event)

    def enter_room(self, key):
        if not self.unlocked_fn(key):
            self.app.sfx.bad()
            return
        from scenes.challenges.room_entry import start_challenge
        self.app.sfx.zap()
        start_challenge(self.app, self, key)

    def update(self, dt):
        t = pygame.time.get_ticks() * 0.001
        pressed = pygame.key.get_pressed()
        vec = self.stick.move_vec(pressed)
        self.hero.update(dt, vec, self.world)
        tx = self.hero.x - W / 2
        ty = self.hero.y - H / 2
        world_px_w = WW * TILE
        world_px_h = WH * TILE
        self.cam[0] += (max(0, min(world_px_w - W, tx)) - self.cam[0]) * min(1, dt * 8)
        self.cam[1] += (max(0, min(world_px_h - H, ty)) - self.cam[1]) * min(1, dt * 8)
        wind = math.sin(t * 0.7) * 6
        for i, (twx, twy) in enumerate(self.torches):
            sx = twx * TILE - self.cam[0]
            sy = twy * TILE - self.cam[1]
            if -80 < sx < W + 80 and -80 < sy < H + 80:
                self.flames[i] += dt * (7 + i % 3)
                if random.random() < dt * 7:
                    self.embers.emit((sx + self.cam[0], sy + self.cam[1] - 12),
                                     count=1, rise=(24, 52))
        self.embers.update(dt, wind)
        for i in range(len(self.dust)):
            x, y, sp = self.dust[i]
            y -= sp * dt
            x += math.sin(t * 0.8 + i) * 6 * dt
            if y < self.cam[1] - 20:
                y = self.cam[1] + H + 20
                x = self.cam[0] + random.uniform(0, W)
            self.dust[i] = (x, y, sp)
        self.prompt_room = self.world.portal_here(self.hero.x, self.hero.y)
        self.fade = max(0.0, self.fade - dt * 1.4)

    def _portal_center(self, key):
        first = self.world.portal_tile_for(key)
        return ((first[0] + 0.5) * TILE, (first[1] + 0.5) * TILE) if first else None

    def _draw_portal(self, surf, key, t):
        meta = ROOM_META[key]
        acc = meta["accent"]
        acc2 = meta["accent2"]
        cleared = key in self.progress["completed"] and key != "boss"
        locked = not (self.unlocked_fn(key) or key in self.progress["completed"])
        center_w = self._portal_center(key)
        if not center_w:
            return
        cxw, cyw = center_w
        pulse = 0.55 + 0.45 * math.sin(t * (2.4 if not locked else 0.9))
        for (tx, ty), k in self.world.portals.items():
            if k != key:
                continue
            cx = tx * TILE + TILE / 2 - self.cam[0]
            cy = ty * TILE + TILE / 2 - self.cam[1]
            col = tuple(int(c * (0.4 if locked else pulse)) for c in acc)
            fx.add_glow(surf, (cx, cy), int(TILE * (1.5 if not locked else 1.0)),
                        col, alpha=64 if not locked else 30, flicker=0.9 + 0.1 * pulse)
            arch = pygame.Rect(cx - TILE * 0.42, cy - TILE * 0.95, TILE * 0.84, TILE * 1.9)
            pygame.draw.polygon(surf, (4, 12, 25), theme.chamfer_points(arch, 8))
            pygame.draw.polygon(surf, acc, theme.chamfer_points(arch, 8), 2)
            inner = tuple(min(255, int(c * (0.22 if locked else 0.85))) for c in acc2)
            if locked:
                locked_rect = arch.inflate(-10, -8)
                pygame.draw.polygon(surf, (20, 27, 48),
                                    theme.chamfer_points(locked_rect, 7))
                pygame.draw.line(surf, theme.MAGENTA, arch.midleft,
                                 arch.midright, 3)
                pygame.draw.circle(surf, theme.AMBER,
                                   (arch.centerx, arch.centery - 2), 5)
                pygame.draw.rect(surf, theme.AMBER,
                                 (arch.centerx - 3, arch.centery, 6, 9))
            else:
                pygame.draw.ellipse(surf, inner,
                                    (arch.x + 5, arch.y + 4, arch.w - 10, arch.h - 8), 3)
                core = pygame.Surface((arch.w - 14, arch.h - 14), pygame.SRCALPHA)
                for i in range(12, 0, -1):
                    frac = i / 12
                    rw = int((arch.w - 18) * frac)
                    rh = int((arch.h - 18) * frac * 0.62)
                    a = int(46 * (1 - frac) ** 1.4 * (0.6 + 0.4 * pulse))
                    pygame.draw.ellipse(core, (*acc, a),
                                         ((core.get_width() - rw) // 2,
                                          (core.get_height() - rh) // 2, rw, rh))
                surf.blit(core, (arch.x + 7, arch.y + 7))
                theme.structure_icon(surf, (arch.centerx, arch.centery), key,
                                     acc2, 0.48)
        if not locked and abs(cxw - self.hero.x) < 900:
            sx = cxw - self.cam[0]
            sy = cyw - TILE * 0.05 - self.cam[1]
            for ring in range(3):
                radius = TILE * (0.72 + ring * 0.18)
                ring_alpha = int(90 - ring * 22 + 18 * pulse)
                pygame.draw.ellipse(surf, (*acc, ring_alpha),
                                    (sx - radius, sy - radius * 0.44,
                                     radius * 2, radius * 0.88), 1)
            tick = int((t * 90 + len(key) * 18) % 360)
            angle = math.radians(tick)
            pygame.draw.line(surf, (*theme.CYAN_SOFT, 150),
                             (sx, sy),
                             (sx + math.cos(angle) * TILE * 1.18,
                              sy + math.sin(angle) * TILE * 0.52), 1)
            fx.floor_pool(surf, (sx, sy + TILE), TILE * 2.1, TILE * 0.8, acc,
                          alpha=int(34 * pulse))

    def _draw_torches(self, surf, t):
        dark = pygame.Surface((W, H), pygame.SRCALPHA)
        dark.fill((2, 7, 18, 46))
        surf.blit(dark, (0, 0))
        for i, (txw, tyw) in enumerate(self.torches):
            sx = txw * TILE - self.cam[0]
            sy = tyw * TILE - self.cam[1]
            if sx < -60 or sy < -80 or sx > W + 60 or sy > H + 60:
                continue
            col = theme.CYAN if i % 2 else theme.MAGENTA
            pygame.draw.line(surf, (20, 52, 72), (sx, sy + 12), (sx, sy - 16), 4)
            pygame.draw.line(surf, col, (sx, sy + 9), (sx, sy - 12), 1)
            pygame.draw.rect(surf, (8, 24, 40), (sx - 7, sy - 19, 14, 6))
            pygame.draw.rect(surf, col, (sx - 5, sy - 18, 10, 2))
            fx.add_glow(surf, (sx, sy - 15), 40, col, alpha=66,
                        flicker=0.85 + 0.15 * math.sin(self.flames[i] * 1.3))
            fx.floor_pool(surf, (sx, sy + 14), 44, 14, col, alpha=36)
            pygame.draw.circle(surf, (*theme.CYAN_SOFT, 80), (int(sx), int(sy - 15)),
                               10 + int(2 * math.sin(t * 3 + i)), 1)

    def draw(self, surface):
        surface.fill(theme.UI_BG)
        t = pygame.time.get_ticks() * 0.001
        draw_tiles(surface, self.world, self.cam, W, H, t)
        for x, y, sp in self.dust:
            sx = x - self.cam[0]
            sy = y - self.cam[1]
            if -8 < sx < W + 8 and -8 < sy < H + 8:
                a = 28 + int(sp * 3)
                d = pygame.Surface((3, 3), pygame.SRCALPHA)
                pygame.draw.circle(d, (*theme.CYAN_SOFT, a), (1, 1), 1)
                surface.blit(d, (sx, sy))
        for key in PORTAL_ORDER:
            self._draw_portal(surface, key, t)
        self._draw_torches(surface, t)
        self.hero.draw(surface, self.cam, t)
        self.embers.draw_world(surface, self.cam)
        self.hud.draw(surface, self.progress, self.hero.pos, self.cam, W, H)
        if self.prompt_room:
            key = self.prompt_room
            meta = ROOM_META[key]
            done = key in self.progress["completed"] and key != "boss"
            locked = not (self.unlocked_fn(key) or key in self.progress["completed"])
            if locked:
                hint = f"{meta['name']} is sealed - clear the earlier chambers"
                acc = theme.MAGENTA
            elif done:
                hint = f"{meta['name']} cleared - press E to replay"
                acc = meta["accent2"]
            else:
                hint = f"Press E / tap portal - {meta['name']}"
                acc = meta["accent"]
            panel_r = pygame.Rect(W // 2 - 260, H - 122, 520, 38)
            theme.glass_panel(surface, panel_r, acc, alpha=240, radius=7, gems=False)
            draw_text(surface, hint, FONTS.get("sans", 15, True), acc,
                      panel_r.center, "center")
        draw_text(surface, "// MENU  [ESC]", FONTS.get("mono", 13, True), theme.CYAN_SOFT,
                  (W - 24, 154), "topright")
        surface.blit(fx.vignette((W, H), 118), (0, 0))
        if self.fade > 0:
            f = pygame.Surface((W, H))
            f.fill(theme.UI_BG)
            f.set_alpha(int(self.fade * 255))
            surface.blit(f, (0, 0))
