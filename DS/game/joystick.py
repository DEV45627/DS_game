import math

import pygame

from core.ui import FONTS
from game import theme


class ActionButton:
    def __init__(self, center, radius=62, label="USE"):
        self.cx, self.cy = center
        self.radius = radius
        self.label = label
        self.pulse = 0.0

    def hit(self, pos):
        return math.hypot(pos[0] - self.cx, pos[1] - self.cy) <= self.radius + 14

    def handle(self, event):
        t = event.type
        if t in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            if self.hit(event.pos):
                self.pulse = 1.0
                return True
        return False

    def update(self, dt):
        self.pulse = max(0.0, self.pulse - dt * 4)

    def draw(self, surf, active=True, label=None):
        col = theme.CYAN if active else theme.UI_MUTED
        r = self.radius + int(self.pulse * 6)
        s = pygame.Surface((r * 2 + 16, r * 2 + 16), pygame.SRCALPHA)
        center = (r + 8, r + 8)
        points = [(center[0] + int(math.cos(i * math.pi / 4 + math.pi / 8) * r),
                   center[1] + int(math.sin(i * math.pi / 4 + math.pi / 8) * r))
                  for i in range(8)]
        pygame.draw.polygon(s, (5, 14, 28, 224), points)
        pygame.draw.polygon(s, (*col, 220), points, 3)
        inner = [(center[0] + int(math.cos(i * math.pi / 4 + math.pi / 8) * (r - 12)),
                  center[1] + int(math.sin(i * math.pi / 4 + math.pi / 8) * (r - 12)))
                 for i in range(8)]
        pygame.draw.polygon(s, (*theme.MAGENTA, 28), inner)
        pygame.draw.polygon(s, (*theme.MAGENTA, 110), inner, 1)
        for i in range(4):
            angle = i * math.pi / 2 + math.pi / 4
            x = center[0] + int(math.cos(angle) * (r - 12))
            y = center[1] + int(math.sin(angle) * (r - 12))
            pygame.draw.line(s, (*col, 130), center, (x, y), 1)
            pygame.draw.rect(s, (*col, 220), (x - 2, y - 2, 4, 4))
        surf.blit(s, (self.cx - s.get_width() // 2, self.cy - s.get_height() // 2))
        key = pygame.Rect(self.cx - 18, self.cy - 25, 36, 28)
        pygame.draw.polygon(surf, (9, 24, 42), theme.chamfer_points(key, 5))
        pygame.draw.polygon(surf, col, theme.chamfer_points(key, 5), 2)
        draw = FONTS.get("mono", 15, True).render("E", True, theme.INK)
        surf.blit(draw, draw.get_rect(center=(self.cx, self.cy - 12)))
        text = FONTS.get("mono", 10, True).render(label or self.label, True, theme.CYAN_SOFT)
        surf.blit(text, text.get_rect(center=(self.cx, self.cy + 22)))


class VirtualJoystick:
    def __init__(self, center, radius=86):
        self.cx, self.cy = center
        self.radius = radius
        self.knob = (0.0, 0.0)
        self.active_id = None
        self.value = (0.0, 0.0)

    def handle(self, event):
        if not hasattr(event, "pos") or event.pos is None:
            return False
        lx, ly = event.pos
        t = event.type
        fid = getattr(event, "finger_id", getattr(event, "touch_id", "ptr"))
        grab_zone = self.radius * 2.4
        if t in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
            if self.active_id is None and math.hypot(lx - self.cx, ly - self.cy) <= grab_zone:
                self.active_id = fid
                self._drag(lx, ly)
                return True
        elif t in (pygame.MOUSEMOTION, pygame.FINGERMOTION):
            if self.active_id == fid:
                self._drag(lx, ly)
                return True
        elif t in (pygame.MOUSEBUTTONUP, pygame.FINGERUP):
            if self.active_id == fid:
                self.release()
                return True
        return False

    def release(self):
        self.active_id = None
        self.knob = (0.0, 0.0)
        self.value = (0.0, 0.0)

    def _drag(self, lx, ly):
        dx, dy = lx - self.cx, ly - self.cy
        d = math.hypot(dx, dy)
        if d > self.radius:
            dx = dx / d * self.radius
            dy = dy / d * self.radius
        self.knob = (dx, dy)
        vx, vy = dx / self.radius, dy / self.radius
        if d < 7.0:
            vx = vy = 0.0
        self.value = (vx, vy)

    def keys(self, pressed):
        left = pressed[pygame.K_a] or pressed[pygame.K_LEFT]
        right = pressed[pygame.K_d] or pressed[pygame.K_RIGHT]
        up = pressed[pygame.K_w] or pressed[pygame.K_UP]
        down = pressed[pygame.K_s] or pressed[pygame.K_DOWN]
        return float(right) - float(left), float(down) - float(up)

    def move_vec(self, pressed):
        kx, ky = self.keys(pressed)
        jx, jy = self.value
        x = jx if abs(jx) > 0.01 else kx
        y = jy if abs(jy) > 0.01 else ky
        return x, y

    def draw(self, surf):
        base = pygame.Surface((self.radius * 2 + 8, self.radius * 2 + 8), pygame.SRCALPHA)
        center = base.get_rect().center
        points = [(int(center[0] + math.cos(i * math.pi / 4 + math.pi / 8) * self.radius),
                   int(center[1] + math.sin(i * math.pi / 4 + math.pi / 8) * self.radius))
                  for i in range(8)]
        pygame.draw.polygon(base, (5, 12, 25, 182), points)
        pygame.draw.polygon(base, (*theme.CYAN, 190), points, 2)
        pygame.draw.polygon(base, (*theme.MAGENTA, 105),
                            [(int(center[0] + math.cos(i * math.pi / 4 + math.pi / 8) * (self.radius - 11)),
                              int(center[1] + math.sin(i * math.pi / 4 + math.pi / 8) * (self.radius - 11)))
                             for i in range(8)], 1)
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            px = int(self.radius + math.cos(a) * (self.radius - 12))
            py = int(self.radius + math.sin(a) * (self.radius - 12))
            pygame.draw.line(base, (*theme.CYAN, 110), (self.radius + 4, self.radius + 4),
                             (px, py), 1)
        surf.blit(base, (self.cx - base.get_width() // 2, self.cy - base.get_height() // 2))
        kx = self.cx + self.knob[0]
        ky = self.cy + self.knob[1]
        knob = pygame.Surface((52, 52), pygame.SRCALPHA)
        kpoints = [(26 + int(math.cos(i * math.pi / 4 + math.pi / 8) * 22),
                    26 + int(math.sin(i * math.pi / 4 + math.pi / 8) * 22))
                   for i in range(8)]
        pygame.draw.polygon(knob, (15, 34, 57, 245), kpoints)
        pygame.draw.polygon(knob, (*theme.MAGENTA, 225), kpoints, 2)
        pygame.draw.circle(knob, theme.CYAN_SOFT, (26, 26), 8)
        pygame.draw.circle(knob, theme.INK, (26, 26), 3)
        surf.blit(knob, (kx - 26, ky - 26))
