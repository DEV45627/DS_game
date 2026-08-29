import math
import random

import pygame

from core.ui import FONTS

_cache = {}


def glow_sprite(radius, color, alpha=110, hard=2.2):
    key = ("glow", radius, color, alpha, int(hard * 10))
    if key in _cache:
        return _cache[key]
    size = radius * 2
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    steps = max(6, radius // 3)
    for i in range(steps, 0, -1):
        frac = i / steps
        r = int(radius * frac)
        a = int(alpha * (1.0 - frac) ** hard)
        pygame.draw.circle(s, (*color, min(255, max(0, a))), (radius, radius), r)
    _cache[key] = s
    return s


def add_glow(surf, pos, radius, color, alpha=110, hard=2.2, flicker=1.0):
    r = max(4, int(radius * flicker))
    g = glow_sprite(r, color, alpha, hard)
    surf.blit(g, (int(pos[0] - r), int(pos[1] - r)))


def light_hole(dark_surf, pos, radius, strength=1.0):
    hole = glow_sprite(int(radius), (255, 255, 255), int(200 * strength), 1.7)
    dark_surf.blit(hole, (pos[0] - radius, pos[1] - radius),
                   special_flags=pygame.BLEND_RGBA_SUB)


def floor_pool(surf, pos, rx, ry, color, alpha=46):
    key = ("pool", int(rx), int(ry), color, alpha // 8)
    if key not in _cache:
        w, h = int(rx * 2), int(ry * 2)
        p = pygame.Surface((w, h), pygame.SRCALPHA)
        steps = 10
        for i in range(steps, 0, -1):
            frac = i / steps
            rw, rh = int(rx * frac), int(ry * frac)
            a = int(alpha * (1.0 - frac))
            pygame.draw.ellipse(p, (*color, a), (w // 2 - rw, h // 2 - rh, rw * 2, rh * 2))
        _cache[key] = p
    p = _cache[key]
    surf.blit(p, (int(pos[0] - p.get_width() // 2), int(pos[1] - p.get_height() // 2)))


def flame(surf, x, y, t, seed=0.0, scale=1.0):
    wob = math.sin(t * 9 + seed) * 0.35 + math.sin(t * 23 + seed * 2) * 0.15
    hgt = (16 + 5 * math.sin(t * 11 + seed)) * scale
    wid = 5.5 * scale
    tip_dx = wob * 6 * scale

    def tri(color, w_, h_, dx_):
        pygame.draw.polygon(surf, color,
                            [(x - w_, y), (x + w_, y), (x + dx_, y - h_)])
    tri((255, 128, 40), wid * 1.5, hgt * 1.25, tip_dx)
    tri((255, 190, 80), wid, hgt, tip_dx * 0.8)
    tri((255, 245, 200), wid * 0.45, hgt * 0.55, tip_dx * 0.6)


class Embers:
    def __init__(self, cap=220):
        self.ps = []
        self.cap = cap

    def emit(self, pos, color=(255, 176, 64), count=2, spread=6, rise=(26, 60)):
        for _ in range(count):
            if len(self.ps) >= self.cap:
                return
            self.ps.append({
                "x": pos[0] + random.uniform(-spread, spread),
                "y": pos[1] + random.uniform(-3, 3),
                "vx": random.uniform(-7, 7),
                "vy": -random.uniform(*rise),
                "life": random.uniform(0.7, 1.7),
                "age": 0.0,
                "col": color,
                "sz": random.uniform(1.2, 2.6),
            })

    def update(self, dt, wind=0.0):
        alive = []
        for p in self.ps:
            p["age"] += dt
            if p["age"] >= p["life"]:
                continue
            p["x"] += (p["vx"] + wind + math.sin(p["age"] * 6 + p["y"]) * 8) * dt
            p["y"] += p["vy"] * dt
            p["vy"] *= 1.0 - dt * 0.4
            alive.append(p)
        self.ps = alive

    def draw_world(self, surf, cam):
        for p in self.ps:
            sx = p["x"] - cam[0]
            sy = p["y"] - cam[1]
            if sx < -10 or sy < -10 or sx > surf.get_width() + 10 or sy > surf.get_height() + 10:
                continue
            frac = 1.0 - p["age"] / p["life"]
            col = tuple(min(255, int(c * (0.4 + 0.6 * frac))) for c in p["col"])
            sz = max(1, int(p["sz"] * frac + 0.6))
            pygame.draw.circle(surf, col, (int(sx), int(sy)), sz)


def rune_ring(surf, center, radius, t, color, count=12, seed=0, spin=0.55, alpha=150):
    f = FONTS.get("mono", int(max(11, radius * 0.22)), True)
    glyphs = "*+x<>*+x<>"
    for i in range(count):
        ang = t * spin + i * (math.pi * 2 / count) + seed
        gx = center[0] + math.cos(ang) * radius
        gy = center[1] + math.sin(ang) * radius * 0.62
        pulse = 0.55 + 0.45 * math.sin(t * 2.4 + i * 1.7 + seed)
        col = tuple(min(255, int(c * pulse)) for c in color)
        txt = f.render(glyphs[i % len(glyphs)], True, col)
        txt.set_alpha(int(alpha * pulse))
        surf.blit(txt, (gx - txt.get_width() // 2, gy - txt.get_height() // 2))


_vig_cache = {}


def vignette(size, strength=118):
    key = (size, strength)
    if key in _vig_cache:
        return _vig_cache[key]
    w, h = size
    v = pygame.Surface(size, pygame.SRCALPHA)
    steps = 12
    for i in range(steps):
        inset_x = i * max(8, w // 52)
        inset_y = i * max(6, h // 52)
        rect = pygame.Rect(inset_x, inset_y,
                           max(1, w - inset_x * 2), max(1, h - inset_y * 2))
        fade = 1.0 - i / steps
        alpha = int(strength * fade * fade * 0.32)
        width = max(2, min(w, h) // 36)
        pygame.draw.rect(v, (0, 0, 0, alpha), rect, width=width)
    _vig_cache[key] = v
    return v


def sparkle_burst(ps, pos, color, count=26, speed=(60, 260), life=(0.4, 1.0)):
    ps.spawn(pos, color, count=count, speed=speed, life=life, gravity=160)


def draw_shard(surf, pos, r, color, rot=0.0):
    pts = []
    for k in range(4):
        a = rot + k * math.pi / 2
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((pos[0] + math.cos(a) * rr, pos[1] + math.sin(a) * rr))
    pygame.draw.polygon(surf, color, pts)


def title_backdrop(w, h, t, accents):
    surf = pygame.Surface((w, h))
    top = (16, 13, 28)
    bot = (34, 22, 48)
    for y in range(h):
        frac = y / h
        c = tuple(int(top[i] + (bot[i] - top[i]) * frac) for i in range(3))
        pygame.draw.line(surf, c, (0, y), (w, y))
    beams = 3
    for b in range(beams):
        bx = (w * (b + 0.5) / beams + math.sin(t * 0.3 + b * 2) * 40) % w
        col = accents[b % len(accents)]
        beam = pygame.Surface((140, h), pygame.SRCALPHA)
        for i in range(70, 0, -1):
            frac = i / 70
            a = int(26 * (1 - abs(frac - 0.5) * 2))
            pygame.draw.rect(beam, (*col, max(0, a)), (70 - i, 0, i * 2, h))
        surf.blit(pygame.transform.smoothscale(beam, (280, h)), (bx - 140, 0),
                  special_flags=pygame.BLEND_RGB_ADD)
    for i in range(50):
        sd = (i * 97) % 1000 / 1000
        x = ((sd * w * 1.3) + math.sin(t * 0.4 + i) * 30) % w
        y = ((i * 53) % h + t * (6 + sd * 14)) % h
        br = 0.25 + 0.5 * sd
        c = tuple(min(255, int(cc * br)) for cc in (210, 205, 240))
        pygame.draw.circle(surf, c, (int(x), int(y)), 1 if sd < 0.8 else 2)
    return surf
