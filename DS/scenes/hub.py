import math

import pygame

from core.ui import (
    FONTS,
    Particles,
    draw_glow,
    draw_text,
    mix,
    scanlines,
    vgradient,
)
from scenes.base import Scene, star_field

W, H = 1280, 800


class ModeCard:
    def __init__(self, rect, title, subtitle, accent, accent2, kind, difficulty, scene_cls):
        self.rect = pygame.Rect(rect)
        self.home_y = rect[1]
        self.title = title
        self.subtitle = subtitle
        self.accent = accent
        self.accent2 = accent2
        self.kind = kind
        self.difficulty = difficulty
        self.scene_cls = scene_cls
        self.hovered = False
        self.lift = 0.0
        self.press = 0.0

    def update(self, mouse_pos, dt):
        was = self.hovered
        self.hovered = self.rect.collidepoint(mouse_pos)
        target = 12 if self.hovered else 0
        self.lift += (target - self.lift) * min(1, dt * 9)
        self.rect.y = int(self.home_y - self.lift)
        self.press = max(0.0, self.press - dt * 5)
        return self.hovered != was

    def handle_down(self, event, app):
        if event.button == 1 and self.rect.collidepoint(event.pos):
            self.press = 1.0
            app.sfx.play("click")
            app.replace_with(self.scene_cls)
            return True
        return False

    def _preview_chain(self, surface, age):
        area = pygame.Rect(self.rect.x + 14, self.rect.y + 14, self.rect.w - 28, 168)
        inner = area.inflate(-12, -12)
        pygame.draw.rect(surface, (8, 10, 24), inner, border_radius=10)
        cy = area.centery
        values = ["7", "42", "99"]
        node_w, node_h, gap = 62, 40, 36
        total = len(values) * node_w + (len(values) - 1) * gap
        x = area.centerx - total // 2
        pulse = 0.5 + 0.5 * math.sin(age * 3)
        centers = []
        for i, v in enumerate(values):
            r = pygame.Rect(x, cy - node_h // 2, node_w, node_h)
            glow_r = 30 + pulse * 14
            draw_glow(surface, r.center, glow_r, self.accent if i % 2 == 0 else self.accent2, 60 + int(pulse * 50))
            pygame.draw.rect(surface, (12, 16, 34), r, border_radius=9)
            pygame.draw.rect(surface, self.accent if i % 2 == 0 else self.accent2, r, 2, border_radius=9)
            draw_text(surface, v, FONTS.get("mono", 17, True), (235, 245, 255), r.center, "center")
            centers.append(r.center)
            x += node_w + gap
        for i in range(len(centers) - 1):
            sx, sy = centers[i]
            ex, ey = centers[i + 1]
            pygame.draw.line(surface, self.accent2, (sx + 33, sy), (ex - 12, ey), 3)
            pygame.draw.polygon(surface, self.accent2, [(ex - 2, ey), (ex - 14, ey - 6), (ex - 14, ey + 6)])
        draw_text(surface, "HEAD", FONTS.get("mono", 12, True), self.accent,
                  (centers[0][0], cy + 34), "center")
        scanlines(surface, area, 4, 22)

    def _preview_grove(self, surface, age):
        area = pygame.Rect(self.rect.x + 14, self.rect.y + 14, self.rect.w - 28, 168)
        inner = area.inflate(-12, -12)
        pygame.draw.rect(surface, (14, 26, 18), inner, border_radius=10)
        cx, base_y = area.centerx, area.top + 148
        pts = [
            (cx, base_y - 118),
            (cx - 44, base_y - 66),
            (cx + 44, base_y - 66),
            (cx - 68, base_y - 18),
            (cx - 20, base_y - 18),
            (cx + 20, base_y - 18),
            (cx + 68, base_y - 18),
        ]
        sway = math.sin(age * 1.4) * 3.5
        pts = [(px + sway * d, py) for (px, py), d in zip(pts, [0, 0.5, 0.5, 1, 1, 1, 1])]
        edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]
        for a, b in edges:
            ax, ay = pts[a]
            bx, by = pts[b]
            mx, my = (ax + bx) / 2, (ay + by) / 2 + 8
            pygame.draw.line(surface, (74, 122, 66), (ax, ay), (mx, my), 2)
            pygame.draw.line(surface, (74, 122, 66), (mx, my), (bx, by), 2)
        for i, (px, py) in enumerate(pts):
            pr = 9 if i == 0 else 7
            draw_glow(surface, (int(px), int(py)), pr * 3.2, (255, 208, 96), 55)
            pygame.draw.circle(surface, (46, 92, 52), (int(px), int(py)), pr + 3)
            pygame.draw.circle(surface, (232, 190, 90), (int(px), int(py)), pr)
            pygame.draw.circle(surface, (255, 236, 170), (int(px) - 2, int(py) - 2), max(1, pr // 3))
        for i in range(7):
            fx = area.left + (i * 53 + math.sin(age * 0.9 + i * 2.1) * 26) % area.w
            fy = area.top + 30 + (math.cos(age * 0.7 + i * 1.7) * 0.5 + 0.5) * 120
            tw = 0.4 + 0.6 * abs(math.sin(age * 2.4 + i))
            c = mix((220, 240, 150), (255, 250, 210), tw)
            pygame.draw.circle(surface, c, (int(fx), int(fy)), 2)

    def _preview_network(self, surface, age):
        area = pygame.Rect(self.rect.x + 14, self.rect.y + 14, self.rect.w - 28, 168)
        inner = area.inflate(-12, -12)
        pygame.draw.rect(surface, (6, 12, 26), inner, border_radius=10)
        cx, cy = area.centerx, area.centery + 4
        nodes = []
        for i in range(5):
            a = -math.pi / 2 + i * math.tau / 5
            nodes.append((cx + math.cos(a) * 62, cy + math.sin(a) * 54))
        for i in range(5):
            for j in range(i + 1, 5):
                pygame.draw.line(surface, (34, 62, 108), nodes[i], nodes[j], 1)
        for i in range(5):
            nx, ny = nodes[i]
            px, py = nodes[(i + 1) % 5]
            t = (age * 0.45 + i / 5) % 1
            tx, ty = nx + (px - nx) * t, ny + (py - ny) * t
            draw_glow(surface, (int(tx), int(ty)), 9, (120, 200, 255), 120)
            pygame.draw.circle(surface, (190, 230, 255), (int(tx), int(ty)), 3)
        for i, (nx, ny) in enumerate(nodes):
            pulse = 0.5 + 0.5 * math.sin(age * 2.2 + i * 1.3)
            draw_glow(surface, (int(nx), int(ny)), 16 + pulse * 8, self.accent, 70)
            pygame.draw.circle(surface, (10, 20, 38), (int(nx), int(ny)), 7)
            pygame.draw.circle(surface, self.accent, (int(nx), int(ny)), 7, 2)
            pygame.draw.circle(surface, (160, 220, 255), (int(nx), int(ny)), 3)

    def draw(self, surface, fonts, age):
        bg = mix((16, 18, 30), (10, 12, 22), 0.5)
        body = self.rect.copy()
        if self.press > 0:
            body.inflate_ip(-6, -6)
        if self.hovered:
            draw_glow(surface, body.center, body.w * 0.72, self.accent, 46)
        pygame.draw.rect(surface, bg, body, border_radius=18)
        pygame.draw.rect(surface, mix((40, 44, 66), self.accent, 0.25 if self.hovered else 0.08),
                         body, 2, border_radius=18)
        accent_rect = pygame.Rect(body.x + 18, body.y, body.w - 36, 4)
        pygame.draw.rect(surface, self.accent, accent_rect, border_radius=2)
        if self.kind == "chain":
            self._preview_chain(surface, age)
        elif self.kind == "grove":
            self._preview_grove(surface, age)
        else:
            self._preview_network(surface, age)
        title_font, sub_font, tiny_font = fonts
        draw_text(surface, self.title, title_font, (240, 244, 252), (body.centerx, body.y + 216), "midtop",
                  shadow=(0, 0, 0))
        draw_text(surface, self.subtitle, sub_font, self.accent2 if self.kind != "grove" else (196, 214, 130),
                  (body.centerx, body.y + 252), "midtop")
        pip_cx = body.centerx - (self.difficulty - 1) * 11
        for i in range(3):
            px, py = pip_cx + i * 22, body.y + 292
            filled = i < self.difficulty
            col = self.accent if filled else (52, 56, 76)
            pts = [(px, py - 6), (px + 6, py), (px, py + 6), (px - 6, py)]
            pygame.draw.polygon(surface, col, pts)
            if not filled:
                pygame.draw.polygon(surface, (70, 76, 100), pts, 1)
        pill = pygame.Rect(0, 0, 132, 44)
        pill.midbottom = (body.centerx, body.bottom - 18)
        pill_col = self.accent if self.hovered else mix(bg, self.accent, 0.35)
        draw_glow(surface, pill.center, 40, self.accent, 70 if self.hovered else 30)
        pygame.draw.rect(surface, pill_col, pill, border_radius=pill.h // 2)
        arrow_x = pill.centerx - 26
        pygame.draw.polygon(surface, (10, 14, 24),
                            [(arrow_x + 12, pill.centery), (arrow_x, pill.centery - 7), (arrow_x, pill.centery + 7)])
        draw_text(surface, "PLAY", tiny_font, (12, 16, 26), (pill.centerx + 12, pill.centery), "center")


class HubScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        from scenes.neon_chain import NeonChainScene
        from scenes.ancient_grove import AncientGroveScene
        from scenes.star_network import StarNetworkScene

        cw, ch, gap = 340, 430, 40
        start_x = (W - (cw * 3 + gap * 2)) // 2
        cy = 262
        self.cards = [
            ModeCard((start_x, cy, cw, ch), "NEON CHAIN", "LINKED LISTS", (0, 229, 255), (255, 43, 214),
                     "chain", 2, NeonChainScene),
            ModeCard((start_x + cw + gap, cy, cw, ch), "ANCIENT GROVE", "BINARY SEARCH TREES", (126, 204, 92),
                     (240, 200, 100), "grove", 3, AncientGroveScene),
            ModeCard((start_x + (cw + gap) * 2, cy, cw, ch), "STAR NETWORK", "GRAPHS & PATHS", (64, 156, 255),
                     (140, 220, 255), "network", 3, StarNetworkScene),
        ]
        self.stars = star_field(90, W, H)
        self.particles = Particles()
        self.blob_phase = [0.0, 2.1, 4.2]
        self.title_grad_cache = None

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            for card in self.cards:
                if card.handle_down(event, self.app):
                    break

    def update(self, dt):
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        for card in self.cards:
            just = card.update(mouse, dt)
            if just and card.hovered and self.app.sfx:
                self.app.sfx.play("hover", 0.5)
        self.particles.spawn((0, H), (90, 60, 160), count=1, speed=(20, 70), life=(3, 6), size=(1, 3),
                             gravity=-8, spread=0.7, angle=-math.pi / 2)
        self.particles.update(dt)

    def _title(self):
        font_size = 84
        font = pygame.font.SysFont(
            "verdana,segoeui,dejavusans,arial", font_size, bold=True)
        text_surf = font.render("DS ARCADE", True, (255, 255, 255))
        grad = pygame.Surface(text_surf.get_size(), pygame.SRCALPHA)
        vgradient(grad, grad.get_rect(), (0, 240, 255), (255, 60, 220))
        grad.blit(text_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return grad

    def draw(self, surface):
        vgradient(surface, surface.get_rect(), (10, 11, 22), (24, 20, 44))
        for i, phase in enumerate(self.blob_phase):
            bx = W / 2 + math.cos(self.age * 0.21 + phase) * 420
            by = 300 + math.sin(self.age * 0.17 + phase) * 180
            cols = [(30, 90, 160), (120, 40, 140), (40, 120, 90)]
            draw_glow(surface, (int(bx), int(by)), 320, cols[i], 26)
        grid_c = (30, 32, 54)
        for gx in range(0, W, 80):
            pygame.draw.line(surface, grid_c, (gx, 0), (gx, H), 1)
        for gy in range(0, H, 80):
            pygame.draw.line(surface, grid_c, (0, gy), (W, gy), 1)
        for sx, sy, ss in self.stars:
            tw = 0.35 + 0.65 * abs(math.sin(self.age * ss + sx))
            pygame.draw.circle(surface, mix((60, 66, 96), (150, 160, 200), tw), (int(sx), int(sy)), 1)
        self.particles.draw(surface)

        if self.title_grad_cache is None:
            self.title_grad_cache = self._title()
        title = self.title_grad_cache
        bob = math.sin(self.age * 1.6) * 5
        shadow = pygame.Surface(title.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 90), shadow.get_rect())
        tsurf = pygame.Surface(title.get_size(), pygame.SRCALPHA)
        tsurf.blit(shadow, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        mask = pygame.font.SysFont("verdana,segoeui,dejavusans,arial", 84, bold=True).render(
            "DS ARCADE", True, (255, 255, 255))
        surface.blit(tsurf, tsurf.get_rect(center=(W // 2 + 3, 128 + bob + 3)),
                     special_flags=0)
        surface.blit(title, title.get_rect(center=(W // 2, int(128 + bob))))
        f_small = pygame.font.SysFont("consolas,dejavusansmono,liberationmono,couriernew", 19, bold=True)
        draw_text(surface, "LINKED LISTS   ·   BINARY SEARCH TREES   ·   GRAPHS", f_small,
                  (150, 158, 190), (W // 2, 205), "center")

        fonts = (
            pygame.font.SysFont("verdana,segoeui,dejavusans,arial", 27, bold=True),
            pygame.font.SysFont("consolas,dejavusansmono,liberationmono,couriernew", 15, bold=True),
            pygame.font.SysFont("verdana,segoeui,dejavusans,arial", 17, bold=True),
        )
        for card in self.cards:
            card.draw(surface, fonts, self.age)

        foot = pygame.font.SysFont("consolas,dejavusansmono,liberationmono,couriernew", 15, bold=True)
        draw_text(surface, "LOCAL PLAY  ·  NO ACCOUNT NEEDED  ·  ESC TO QUIT", foot, (95, 102, 135),
                  (W // 2, H - 26), "center")
