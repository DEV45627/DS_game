import math
import random

import pygame

from game.config import TILE
from game import fx


class Hero:
    SPEED = 175.0
    RADIUS = 11.0

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.dir = 1
        self.moving = False
        self.anim_t = 0.0
        self.step_phase = 0.0
        self.dust = []
        self.last_step_emit = 0.0

    @property
    def pos(self):
        return self.x, self.y

    def update(self, dt, move_vec, world):
        mx, my = move_vec
        mag = math.hypot(mx, my)
        if mag > 1.0:
            mx /= mag
            my /= mag
        vx = mx * self.SPEED * dt
        vy = my * self.SPEED * dt
        r = self.RADIUS
        nx = self.x + vx
        if not (world.solid_at_px(nx - r, self.y - r * 0.6)
                or world.solid_at_px(nx + r, self.y - r * 0.6)
                or world.solid_at_px(nx - r, self.y + r * 0.4)
                or world.solid_at_px(nx + r, self.y + r * 0.4)):
            self.x = nx
        ny = self.y + vy
        if not (world.solid_at_px(self.x - r, ny - r * 0.6)
                or world.solid_at_px(self.x + r, ny - r * 0.6)
                or world.solid_at_px(self.x - r, ny + r * 0.4)
                or world.solid_at_px(self.x + r, ny + r * 0.4)):
            self.y = ny
        self.moving = mag > 0.08
        if abs(mx) > 0.15:
            self.dir = 1 if mx > 0 else -1
        if self.moving:
            self.anim_t += dt
            prev = math.sin(self.step_phase)
            self.step_phase += dt * 9.0
            if prev >= 0 > math.sin(self.step_phase):
                self.dust.append({"x": self.x - self.dir * 4,
                                  "y": self.y + 12,
                                  "age": 0.0, "life": 0.5,
                                  "vx": -self.dir * 14})
        else:
            self.anim_t += dt * 0.35
            self.step_phase *= max(0.0, 1.0 - dt * 8)
        alive = []
        for d in self.dust:
            d["age"] += dt
            if d["age"] < d["life"]:
                d["x"] += d["vx"] * dt
                d["y"] -= 6 * dt
                alive.append(d)
        self.dust = alive

    def draw(self, surf, cam, t=None):
        t = t if t is not None else pygame.time.get_ticks() * 0.001
        px = int(self.x - cam[0])
        py = int(self.y - cam[1])
        bob = math.sin(self.anim_t * (9.0 if self.moving else 2.2)) * (2.2 if self.moving else 1.0)
        fx.floor_pool(surf, (px, py + 12), 46, 16, (32, 235, 255), alpha=30)
        sh = pygame.Surface((34, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 130), sh.get_rect())
        surf.blit(sh, (px - 17, py + 6))
        for d in self.dust:
            frac = 1.0 - d["age"] / d["life"]
            a = int(70 * frac)
            s = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(s, (128, 248, 255, a), (3, 3), max(1, int(3 * frac)))
            surf.blit(s, (d["x"] - cam[0] - 3, d["y"] - cam[1] - 3))
        sway = math.sin(self.anim_t * 7.0 if self.moving else self.anim_t * 1.5) * 2.4
        tail_x = px - self.dir * 10
        cape_tail = [
            (tail_x + self.dir * 4, py - 6 + bob * 0.3),
            (tail_x - self.dir * (7 + abs(sway)), py + 4 + sway),
            (tail_x - self.dir * (9 + abs(sway)), py + 13 - abs(sway)),
            (tail_x + self.dir * 2, py + 9),
        ]
        pygame.draw.polygon(surf, (8, 20, 38), cape_tail)
        pygame.draw.line(surf, (255, 38, 208), cape_tail[0], cape_tail[2], 1)
        body = [
            (px - 9, py + 9), (px + 9, py + 9),
            (px + 11 + self.dir * sway * 0.5, py - 2),
            (px + 4, py - 15 + bob * 0.4),
            (px - 4, py - 15 + bob * 0.4),
            (px - 11 + self.dir * sway * 0.5, py - 2),
        ]
        pygame.draw.polygon(surf, (10, 35, 57), body)
        pygame.draw.polygon(surf, (19, 70, 91), [(body[2]), (body[3]), (body[4])])
        pygame.draw.polygon(surf, (32, 235, 255), body, 2)
        rim_x = px + self.dir * 8
        pygame.draw.line(surf, (128, 248, 255), (rim_x, py - 12 + bob * 0.4),
                         (rim_x + self.dir * 3, py + 2), 2)
        hood = [
            (px - 10, py - 9 + bob * 0.5),
            (px, py - 22 + bob * 0.5),
            (px + 10, py - 9 + bob * 0.5),
            (px + 4, py - 4 + bob * 0.5),
            (px - 4, py - 4 + bob * 0.5),
        ]
        pygame.draw.polygon(surf, (13, 45, 70), hood)
        pygame.draw.polygon(surf, (154, 92, 255), hood, 2)
        hx = px + self.dir * 2
        pygame.draw.line(surf, (255, 38, 208),
                         (hx - self.dir * 6, py - 17 + bob * 0.5),
                         (hx + self.dir * 6, py - 17 + bob * 0.5), 1)
        ex = px + self.dir * 3
        eye_y = py - 11 + bob * 0.5
        blink = (math.sin(t * 1.3) > 0.985)
        if not blink:
            for dx in (-2.6, 2.6):
                pygame.draw.circle(surf, (255, 155, 236), (int(ex + dx), int(eye_y)), 1)
            g = fx.glow_sprite(7, (255, 38, 208), 80, 2.6)
            surf.blit(g, (ex - 9, eye_y - 9))
        belt_y = py - 1 + bob * 0.3
        pygame.draw.rect(surf, (8, 19, 32), (px - 8, belt_y, 16, 4))
        buckle_glint = math.sin(t * 2.6) > 0.92
        pygame.draw.circle(surf, (128, 248, 255) if buckle_glint else (32, 160, 190),
                           (px, int(belt_y) + 2), 2)
        strap = [
            (px - self.dir * 7, py - 13 + bob * 0.4),
            (px + self.dir * 6, py - 1 + bob * 0.3),
        ]
        pygame.draw.line(surf, (16, 34, 52), strap[0], strap[1], 3)
        hilt_x = px - self.dir * 8
        hilt_y = py - 15 + bob * 0.5
        pygame.draw.line(surf, (181, 255, 78), (hilt_x, hilt_y),
                         (hilt_x - self.dir * 2, hilt_y - 6), 2)
        pygame.draw.circle(surf, (255, 190, 72), (int(hilt_x), int(hilt_y)), 1)
        leg_off = abs(math.sin(self.step_phase)) * 3.2 if self.moving else 0
        for sgn, off in ((-1, leg_off), (1, -leg_off)):
            bx = px + sgn * 4
            pygame.draw.line(surf, (8, 22, 38), (bx, py + 8),
                             (bx + off * 0.5, py + 13), 3)
            pygame.draw.line(surf, (14, 45, 65), (bx + off * 0.5 - 2, py + 13),
                             (bx + off * 0.5 + 3, py + 13), 2)


_tile_cache = {}


def _tile_variants():
    if _tile_cache:
        return _tile_cache
    from game.config import (
        MORTAR,
        STONE_FLOOR_A,
        STONE_FLOOR_B,
        STONE_WALL_FACE,
        STONE_WALL_TOP,
    )
    T = TILE
    floors = []
    for v in range(8):
        s = pygame.Surface((T, T))
        base = STONE_FLOOR_A if v % 2 == 0 else STONE_FLOOR_B
        s.fill(base)
        rnd = random.Random(100 + v)
        for _ in range(3):
            j = rnd.randint(-4, 4)
            c = tuple(max(0, min(255, b + j)) for b in base)
            rx, ry = rnd.randint(0, T - 12), rnd.randint(0, T - 12)
            pygame.draw.rect(s, c, (rx, ry, rnd.randint(8, T - rx), rnd.randint(6, T - ry)))
        pygame.draw.line(s, (3, 10, 20), (0, T - 1), (T, T - 1))
        pygame.draw.line(s, (30, 92, 116), (0, 0), (T, 0))
        if v % 4 == 3:
            x0, y0 = rnd.randint(4, T - 10), rnd.randint(4, T - 10)
            pygame.draw.line(s, (32, 128, 148), (x0, y0),
                             (x0 + 7, y0 + rnd.randint(2, 6)), 1)
        if v % 4 == 1:
            for _ in range(2):
                px_, py_ = rnd.randint(3, T - 4), rnd.randint(3, T - 4)
                pygame.draw.circle(s, (35, 110, 135), (px_, py_), 1)
        floors.append(s)
    faces = []
    for v in range(6):
        s = pygame.Surface((T, T))
        s.fill(STONE_WALL_FACE)
        rnd = random.Random(300 + v)
        bh = T // 2
        for row in range(2):
            off = (T // 4) if row % 2 else 0
            for col in range(2):
                bx = (col * T // 2 + off) % T
                jitter = rnd.randint(-6, 6)
                bc = tuple(max(0, min(255, c + jitter)) for c in STONE_WALL_FACE)
                rect = (bx, row * bh, T // 2 - 1, bh - 1)
                pygame.draw.rect(s, bc, rect)
                hi = tuple(min(255, c + 18) for c in bc)
                lo = (4, 13, 24)
                pygame.draw.line(s, hi, (rect[0], rect[1]),
                                 (rect[0] + rect[2], rect[1]))
                pygame.draw.line(s, hi, (rect[0], rect[1]),
                                 (rect[0], rect[1] + rect[3] - 1))
                pygame.draw.line(s, lo, (rect[0], rect[1] + rect[3] - 1),
                                 (rect[0] + rect[2], rect[1] + rect[3] - 1))
        if v % 3 == 2:
            mx, my = rnd.randint(2, T - 10), rnd.randint(T - 14, T - 4)
            for _ in range(4):
                pygame.draw.circle(s, (48, 137, 137),
                                   (mx + rnd.randint(0, 6), my + rnd.randint(-2, 2)), 1)
        faces.append(s)
    tops = []
    for v in range(3):
        s = pygame.Surface((T, T))
        s.fill(STONE_WALL_TOP)
        rnd = random.Random(700 + v)
        pygame.draw.line(s, (28, 82, 104), (0, T // 2), (T, T // 2))
        offx = T // 2 if v % 2 else 0
        pygame.draw.line(s, (22, 66, 90), ((offx) % T, 0), ((offx) % T, T))
        if v == 1:
            pygame.draw.circle(s, (64, 180, 202),
                               (rnd.randint(6, T - 6), rnd.randint(6, T - 6)), 2)
        tops.append(s)
    _tile_cache.update({"floor": floors, "face": faces, "top": tops})
    return _tile_cache


def draw_tiles(surf, world, cam, view_w, view_h, t):
    from game.world import WALL, WH, WW
    var = _tile_variants()
    x0 = max(0, int(cam[0] // TILE))
    y0 = max(0, int(cam[1] // TILE))
    x1 = min(WW - 1, int((cam[0] + view_w) // TILE) + 1)
    y1 = min(WH - 1, int((cam[1] + view_h) // TILE) + 1)
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            hsh = (tx * 7349 + ty * 9241) % 997
            rect = (tx * TILE - int(cam[0]), ty * TILE - int(cam[1]))
            if world.tiles[ty][tx] == WALL:
                face = ty + 1 < WH and world.tiles[ty + 1][tx] != WALL
                img = var["face"][hsh % len(var["face"])] if face else \
                    var["top"][hsh % len(var["top"])]
                surf.blit(img, rect)
                if face:
                    edge = pygame.Surface((TILE, 3))
                    edge.fill((3, 9, 19))
                    surf.blit(edge, rect)
                    lip = pygame.Surface((TILE, 2))
                    lip.fill((42, 126, 150))
                    surf.blit(lip, (rect[0], rect[1] + TILE - 2))
            else:
                surf.blit(var["floor"][hsh % len(var["floor"])], rect)
