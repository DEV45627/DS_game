import math

import pygame

from core.ui import FONTS, Button, draw_text

CYAN = (32, 235, 255)
CYAN_SOFT = (128, 248, 255)
MAGENTA = (255, 38, 208)
VIOLET = (154, 92, 255)
LIME = (181, 255, 78)
AMBER = (255, 190, 72)
INK = (235, 247, 255)
MUTED = (122, 151, 177)
UI_BG = (7, 10, 22)
UI_PANEL = (13, 19, 38)
UI_PANEL_2 = (20, 29, 56)
UI_MUTED = (104, 130, 157)

_grad_cache = {}


def tint(color, amount):
    return tuple(max(0, min(255, int(channel + amount))) for channel in color)


def vgrad(size, top, bottom):
    key = (size, top, bottom)
    if key not in _grad_cache:
        w, h = size
        result = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(h):
            ratio = y / max(1, h - 1)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio)
                          for i in range(3))
            pygame.draw.line(result, color, (0, y), (w, y))
        _grad_cache[key] = result
    return _grad_cache[key]


def _chamfer(rect, cut=12):
    rect = pygame.Rect(rect)
    cut = min(cut, rect.w // 3, rect.h // 3)
    return [(rect.left + cut, rect.top),
            (rect.right - cut, rect.top),
            (rect.right, rect.top + cut),
            (rect.right, rect.bottom - cut),
            (rect.right - cut, rect.bottom),
            (rect.left + cut, rect.bottom),
            (rect.left, rect.bottom - cut),
            (rect.left, rect.top + cut)]


def chamfer_points(rect, cut=12):
    return _chamfer(rect, cut)


def background(surface, time, accent=CYAN):
    width, height = surface.get_size()
    surface.blit(vgrad((width, height), (4, 8, 20), (12, 11, 31)), (0, 0))
    grid = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(22, height, 42):
        pygame.draw.line(grid, (42, 91, 128, 22), (0, y), (width, y), 1)
    for x in range(-height, width + height, 96):
        pygame.draw.line(grid, (*accent, 18), (width // 2, height * 0.58),
                         (x, height), 1)
    horizon = int(height * 0.58)
    for i in range(9):
        y = horizon + int((height - horizon) * (i / 8) ** 1.7)
        pygame.draw.line(grid, (58, 96, 134, 24), (0, y), (width, y), 1)
    surface.blit(grid, (0, 0))
    skyline = pygame.Surface((width, height), pygame.SRCALPHA)
    for i in range(20):
        x = i * 72 - 20
        bw = 42 + (i * 19) % 44
        bh = 28 + (i * 37) % 120
        pygame.draw.rect(skyline, (5, 10, 21, 220),
                         (x, horizon - bh, bw, bh + 3))
        for wy in range(horizon - bh + 12, horizon - 5, 17):
            if (i + wy) % 3:
                pygame.draw.rect(skyline, (*accent, 42), (x + 8, wy, 4, 2))
                pygame.draw.rect(skyline, (*MAGENTA, 28), (x + 18, wy, 4, 2))
    surface.blit(skyline, (0, 0))
    for i in range(32):
        x = int((i * 271 + time * (5 + i % 4)) % width)
        y = int((i * 83) % max(1, horizon - 20))
        pygame.draw.rect(surface, (125, 218, 245), (x, y, 2, 1))
    scan = pygame.Surface((width, height), pygame.SRCALPHA)
    for y in range(0, height, 6):
        pygame.draw.line(scan, (0, 0, 0, 18), (0, y), (width, y), 1)
    surface.blit(scan, (0, 0))


def structure_icon(surface, center, key, color, scale=1.0):
    x, y = int(center[0]), int(center[1])
    s = max(1, int(round(scale)))
    if key == "stack":
        for i in range(3):
            r = pygame.Rect(x - 15 * s, y + (i - 1) * 11 * s,
                            30 * s, 8 * s)
            pygame.draw.rect(surface, color, r, max(1, 2 * s), border_radius=2 * s)
    elif key == "queue":
        for i in range(3):
            pygame.draw.circle(surface, color,
                               (x - 15 * s + i * 15 * s, y), 5 * s,
                               max(1, 2 * s))
        pygame.draw.line(surface, color, (x - 21 * s, y + 13 * s),
                         (x + 21 * s, y + 13 * s), max(1, 2 * s))
        pygame.draw.polygon(surface, color,
                            [(x + 23 * s, y + 13 * s),
                             (x + 14 * s, y + 8 * s),
                             (x + 14 * s, y + 18 * s)])
    elif key == "list":
        for i in range(3):
            nx = x - 22 * s + i * 22 * s
            pygame.draw.circle(surface, color, (nx, y), 6 * s,
                               max(1, 2 * s))
            if i < 2:
                pygame.draw.line(surface, color, (nx + 7 * s, y),
                                 (nx + 15 * s, y), max(1, 2 * s))
                pygame.draw.polygon(surface, color,
                                    [(nx + 19 * s, y),
                                     (nx + 13 * s, y - 4 * s),
                                     (nx + 13 * s, y + 4 * s)])
    elif key == "bst":
        pygame.draw.line(surface, color, (x, y - 17 * s),
                         (x - 18 * s, y + 5 * s), max(1, 2 * s))
        pygame.draw.line(surface, color, (x, y - 17 * s),
                         (x + 18 * s, y + 5 * s), max(1, 2 * s))
        for nx, ny, rr in ((x, y - 19 * s, 7),
                           (x - 20 * s, y + 9 * s, 6),
                           (x + 20 * s, y + 9 * s, 6)):
            pygame.draw.circle(surface, color, (nx, ny), rr * s,
                               max(1, 2 * s))
    elif key == "graph":
        nodes = [(x, y - 19 * s), (x - 21 * s, y + 12 * s),
                 (x + 21 * s, y + 12 * s), (x, y + 4 * s)]
        for a, b in ((0, 1), (0, 2), (1, 3), (2, 3)):
            pygame.draw.line(surface, color, nodes[a], nodes[b], max(1, 2 * s))
        for nx, ny in nodes:
            pygame.draw.circle(surface, (7, 15, 28), (nx, ny), 6 * s)
            pygame.draw.circle(surface, color, (nx, ny), 6 * s,
                               max(1, 2 * s))
    else:
        pygame.draw.circle(surface, color, (x, y), 18 * s, max(1, 2 * s))


def command_core(surface, center, radius, time, accents):
    x, y = int(center[0]), int(center[1])
    for rr, color in ((radius, CYAN), (radius - 14, MAGENTA),
                      (radius - 30, VIOLET)):
        points = []
        for i in range(6):
            angle = time * 0.08 + i * math.tau / 6
            points.append((x + int(math.cos(angle) * rr),
                           y + int(math.sin(angle) * rr * 0.68)))
        pygame.draw.polygon(surface, color, points, 2)
    pygame.draw.circle(surface, (8, 22, 39), (x, y), int(radius * 0.34))
    pygame.draw.circle(surface, CYAN_SOFT, (x, y), int(radius * 0.34), 2)
    pygame.draw.line(surface, MAGENTA, (x - 22, y), (x + 22, y), 2)
    pygame.draw.line(surface, CYAN, (x, y - 22), (x, y + 22), 2)
    for i, color in enumerate(accents[:5]):
        angle = -time * (0.17 + i * 0.02) + i * math.tau / 5
        nx = x + int(math.cos(angle) * radius * 1.14)
        ny = y + int(math.sin(angle) * radius * 0.66)
        pygame.draw.line(surface, (*color, 150), (x, y), (nx, ny), 1)
        pygame.draw.circle(surface, (7, 16, 29), (nx, ny), 7)
        pygame.draw.circle(surface, color, (nx, ny), 6, 2)
    draw_text(surface, "SYSTEM ONLINE", FONTS.get("mono", 10, True),
              CYAN_SOFT, (x, y + radius + 28), "center")


def route_preview(surface, rect, keys, metadata, time, active=0):
    rect = pygame.Rect(rect)
    base_y = rect.y + rect.h // 2
    left = rect.x + 24
    step = (rect.w - 48) / max(1, len(keys) - 1)
    points = [(int(left + step * i), base_y) for i in range(len(keys))]
    for i in range(len(points) - 1):
        pygame.draw.line(surface, (56, 108, 141), points[i], points[i + 1], 2)
        pygame.draw.line(surface, metadata[keys[i]]["accent"],
                         points[i], points[i + 1], 1)
    for i, (px, py) in enumerate(points):
        key = keys[i]
        color = metadata[key]["accent"]
        on = i <= active
        pygame.draw.circle(surface, (8, 17, 31), (px, py), 17)
        pygame.draw.circle(surface, color if on else (65, 91, 119),
                           (px, py), 15, 2)
        structure_icon(surface, (px, py), key,
                       metadata[key]["accent2"] if on else MUTED, 0.42)
        draw_text(surface, f"0{i + 1}", FONTS.get("mono", 9),
                  CYAN_SOFT if on else MUTED, (px, py + 25), "center")
    sweep = int(rect.x + (time * 110) % max(1, rect.w))
    pygame.draw.line(surface, (CYAN_SOFT),
                     (sweep, rect.y + 8), (sweep, rect.bottom - 8), 1)


def glass_panel(surface, rect, accent=CYAN, alpha=238, radius=14, gems=True):
    rect = pygame.Rect(rect)
    shadow = pygame.Surface((rect.w + 18, rect.h + 18), pygame.SRCALPHA)
    pygame.draw.polygon(shadow, (0, 0, 0, 150),
                        _chamfer(shadow.get_rect(), 12))
    surface.blit(shadow, (rect.x - 2, rect.y + 8))
    body = vgrad((rect.w, rect.h), UI_PANEL_2, UI_PANEL)
    mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, alpha),
                        _chamfer(mask.get_rect(), 12))
    body = body.copy()
    body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    for y in range(7, rect.h, 9):
        pygame.draw.line(body, (87, 172, 202, 13), (8, y),
                         (rect.w - 8, y), 1)
    surface.blit(body, rect.topleft)
    pygame.draw.polygon(surface, tint(accent, 24), _chamfer(rect, 12), 2)
    inner = rect.inflate(-7, -7)
    pygame.draw.polygon(surface, (37, 76, 101), _chamfer(inner, 8), 1)
    pygame.draw.line(surface, (*accent, 220),
                     (rect.left + 22, rect.top + 2),
                     (rect.left + 112, rect.top + 2), 2)
    pygame.draw.line(surface, (*MAGENTA, 160),
                     (rect.right - 112, rect.bottom - 2),
                     (rect.right - 22, rect.bottom - 2), 2)
    if gems and rect.w > 70 and rect.h > 44:
        for cx, cy in ((rect.left + 11, rect.top + 11),
                       (rect.right - 11, rect.top + 11),
                       (rect.left + 11, rect.bottom - 11),
                       (rect.right - 11, rect.bottom - 11)):
            pygame.draw.rect(surface, accent, (cx - 2, cy - 2, 4, 4))


def divider(surface, cx, y, width, accent=CYAN):
    half = max(1, width // 2)
    for i in range(half):
        fade = 1.0 - i / half
        pixel = pygame.Surface((2, 2), pygame.SRCALPHA)
        pixel.fill((*tint(accent, -60 * (1 - fade)), int(210 * fade)))
        surface.blit(pixel, (cx - i, y))
        surface.blit(pixel, (cx + i, y))
    pygame.draw.rect(surface, MAGENTA, (cx - 3, y - 3, 6, 6))


def progress_bar(surface, rect, fraction, color, label=None):
    rect = pygame.Rect(rect)
    fraction = max(0.0, min(1.0, fraction))
    pygame.draw.rect(surface, (5, 10, 22), rect)
    pygame.draw.rect(surface, (50, 94, 122), rect, 1)
    fill_width = int((rect.w - 4) * fraction)
    if fill_width > 2:
        fill_rect = pygame.Rect(rect.x + 2, rect.y + 2,
                                fill_width, max(2, rect.h - 4))
        surface.blit(vgrad(fill_rect.size, tint(color, 48), tint(color, -36)),
                     fill_rect.topleft)
        for x in range(fill_rect.left + 12, fill_rect.right, 18):
            pygame.draw.line(surface, (*CYAN_SOFT, 75),
                             (x, fill_rect.top + 2),
                             (x, fill_rect.bottom - 2), 1)
    if label:
        draw_text(surface, label, FONTS.get("mono", max(10, rect.h - 2)),
                  INK, rect.center, "center")


def stat_pill(surface, rect, label, value, accent):
    rect = pygame.Rect(rect)
    glass_panel(surface, rect, accent, alpha=242, radius=10, gems=False)
    draw_text(surface, label.upper(), FONTS.get("mono", 10, True), MUTED,
              (rect.x + 12, rect.y + 8))
    draw_text(surface, str(value), FONTS.get("mono", 17, True),
              INK, (rect.right - 12, rect.y + 6), "topright")


def logo_text(surface, text, center, size, accent=CYAN):
    font = FONTS.get("sans", size, True)
    mask = font.render(text, True, (255, 255, 255))
    gradient = vgrad(mask.get_size(), tint(accent, 75), tint(MAGENTA, -15))
    gradient = gradient.copy()
    gradient.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    rect = mask.get_rect(center=(int(center[0]), int(center[1])))
    shadow = font.render(text, True, (0, 2, 10))
    surface.blit(shadow, (rect.x + 7, rect.y + 7))
    surface.blit(font.render(text, True, MAGENTA), (rect.x - 3, rect.y))
    surface.blit(font.render(text, True, CYAN), (rect.x + 2, rect.y))
    surface.blit(gradient, rect.topleft)


class ThemedButton(Button):
    def __init__(self, rect, label, accent=CYAN,
                 text_color=INK, size=19, radius=12, kind="sans"):
        super().__init__(rect, label, (10, 19, 39), (24, 43, 70),
                         text_color, radius, kind, size)
        self.accent = accent
        self.anim_time = 0.0

    def update(self, mouse_pos, dt=0.0):
        self.anim_time += dt
        return super().update(mouse_pos, dt)

    def draw(self, surface):
        if not self.visible:
            return
        rect = self.rect.copy()
        if self.hovered:
            rect.inflate_ip(4, 4)
        glass_panel(surface, rect, self.accent, alpha=248,
                    radius=self.radius, gems=False)
        if self.hovered:
            y = int(rect.top + 8 + (self.anim_time * 70) % max(1, rect.h - 12))
            pygame.draw.line(surface, (*CYAN_SOFT, 180),
                             (rect.left + 10, y), (rect.right - 10, y), 1)
        draw_text(surface, self.label,
                  FONTS.get("sans", max(12, self.font.get_height() - 3), True),
                  self.text_color, rect.center, "center")


def section_label(surface, text, pos, accent=CYAN):
    draw_text(surface, text.upper(), FONTS.get("mono", 11, True), accent, pos)


def corner_brackets(surface, rect, color, length=18):
    r = pygame.Rect(rect)
    lines = [((r.left, r.top + length), (r.left, r.top)),
             ((r.left, r.top), (r.left + length, r.top)),
             ((r.right - length, r.top), (r.right, r.top)),
             ((r.right, r.top), (r.right, r.top + length)),
             ((r.left, r.bottom - length), (r.left, r.bottom)),
             ((r.left, r.bottom), (r.left + length, r.bottom)),
             ((r.right - length, r.bottom), (r.right, r.bottom)),
             ((r.right, r.bottom), (r.right, r.bottom - length))]
    for start, end in lines:
        pygame.draw.line(surface, color, start, end, 2)
