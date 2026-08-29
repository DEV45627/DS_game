import math
import random

import pygame

from core.structures import Graph
from core.ui import (
    Button,
    FONTS,
    FloatTexts,
    Particles,
    clamp,
    draw_glow,
    draw_text,
    mix,
    scanlines,
    vgradient,
)
from scenes.base import Scene

W, H = 1280, 800
PLAY_CX, PLAY_CY = 640, 440
PLAY_RX, PLAY_RY = 390, 235

CYAN2 = (90, 200, 255)
BLUE = (64, 156, 255)
GREEN = (80, 255, 170)
AMBER = (255, 210, 90)
MAGENTA = (255, 90, 180)
RED = (255, 84, 96)
DIM_TXT = (118, 148, 190)
PANEL_BG = (8, 14, 30)
PANEL_BORDER = (40, 70, 120)


class StarNetworkScene(Scene):
    best = {"score": 0}

    def __init__(self, app):
        super().__init__(app)
        self.canvas = pygame.Surface((W, H))
        self.particles = Particles()
        self.floats = FloatTexts()
        self.f_title = FONTS.get("mono", 62, True)
        self.f_sub = FONTS.get("mono", 18, True)
        self.f_obj = FONTS.get("mono", 24, True)
        self.f_obj_small = FONTS.get("mono", 15)
        self.f_hud_big = FONTS.get("mono", 28, True)
        self.f_hud = FONTS.get("mono", 16, True)
        self.f_node = FONTS.get("mono", 19, True)
        self.f_weight = FONTS.get("mono", 12, True)
        self.f_hint = FONTS.get("mono", 15)
        self.f_over = FONTS.get("mono", 52, True)
        self.level = 1
        self.graph = Graph()
        self.pos = {}
        self.generate_network()
        self.state = "intro"
        self.paused = False
        self.lives = 3
        self.max_lives = 4
        self.score = 0
        self.combo = 1
        self.max_combo = 1
        self.done_in_level = 0
        self.quota = 4
        self.missions_cleared = 0
        self.hits = 0
        self.misses = 0
        self.mission_idx = 0
        self.mission = None
        self.time_left = 1.0
        self.time_total = 1.0
        self.next_mission_t = 0.0
        self.shake = 0.0
        self.flash = None
        self.flash_t = 0.0
        self.banner_text = None
        self.banner_t = 0.0
        self.hover_node = None
        self.retry_btn = Button((W // 2 - 190, 600, 170, 54), "RECONNECT",
                                (12, 22, 44), (26, 42, 82), CYAN2, kind="mono", size=19)
        self.hub_btn = Button((W // 2 + 20, 600, 170, 54), "HUB",
                              (12, 22, 44), (26, 42, 82), DIM_TXT, kind="mono", size=19)
        self.resume_btn = Button((W // 2 - 190, 430, 170, 54), "RESUME",
                                 (12, 22, 44), (26, 42, 82), CYAN2, kind="mono", size=19)
        self.pause_hub_btn = Button((W // 2 + 20, 430, 170, 54), "HUB",
                                    (12, 22, 44), (26, 42, 82), DIM_TXT, kind="mono", size=19)

    def enter(self):
        self.app.sfx.play("sweep")

    def generate_network(self):
        rng = random.Random(4400 + self.level * 17)
        n = min(6 + self.level, 11)
        names = [chr(65 + i) for i in range(n)]
        g = Graph()
        pos = {}
        for i, nm in enumerate(names):
            a = -math.pi / 2 + i * math.tau / n + rng.uniform(-0.07, 0.07)
            rr = rng.uniform(0.86, 1.04)
            pos[nm] = (PLAY_CX + math.cos(a) * PLAY_RX * rr,
                       PLAY_CY + math.sin(a) * PLAY_RY * rr)
        for i in range(n):
            g.add_edge(names[i], names[(i + 1) % n], rng.randint(2, 9))
        chords = max(1, n // 2 - 1)
        tries = 0
        while chords > 0 and tries < 60:
            a, b = rng.sample(names, 2)
            if g.edge_weight(a, b) is None:
                g.add_edge(a, b, rng.randint(2, 9))
                chords -= 1
            tries += 1
        self.graph = g
        self.pos = pos

    def new_mission(self):
        nodes = self.graph.nodes()
        kind_idx = self.mission_idx % 3
        if kind_idx == 0:
            start = random.choice(nodes)
            order = self.graph.bfs(start)
            self.mission = {"type": "bfs", "start": start, "order": order, "progress": 0}
            base = clamp(21 - self.level * 0.8, 13, 21)
        elif kind_idx == 1:
            start = random.choice(nodes)
            order = self.graph.dfs(start)
            self.mission = {"type": "dfs", "start": start, "order": order, "progress": 0}
            base = clamp(21 - self.level * 0.8, 13, 21)
        else:
            a, b = random.sample(nodes, 2)
            dist, _ = self.graph.shortest_path(a, b)
            if dist == float("inf"):
                a, b = b, a
            self.mission = {"type": "route", "src": a, "dst": b, "path": [a]}
            base = clamp(18 - self.level * 0.7, 11, 18)
        self.time_total = base
        self.time_left = base

    def objective_lines(self):
        m = self.mission
        if m is None:
            return ["STAND BY..."]
        if m["type"] == "bfs":
            return [f"BROADCAST from {m['start']}", "click systems in BREADTH-FIRST order"]
        if m["type"] == "dfs":
            return [f"MAP from {m['start']}", "click systems in DEPTH-FIRST order"]
        cost = sum(self.graph.edge_weight(m["path"][i], m["path"][i + 1])
                   for i in range(len(m["path"]) - 1))
        return [f"ROUTE {m['path'][0]} -> {m['dst']}  COST {cost}",
                "click adjacent systems; reach target optimally"]

    def mission_label(self):
        m = self.mission
        if m is None:
            return ""
        return {"bfs": "BFS BROADCAST", "dfs": "DFS MAPPING", "route": "SHORTEST ROUTE"}[m["type"]]

    def hint_text(self):
        m = self.mission
        if m["type"] == "bfs":
            return f"EXPAND THE WAVEFRONT // VISIT ALL {len(m['order'])} SYSTEMS FROM {m['start']}"
        if m["type"] == "dfs":
            return "GO DEEP BEFORE WIDE // FOLLOW ONE BRANCH TO ITS END"
        return f"CHAIN ADJACENT LINKS // MATCH THE OPTIMAL WARP COST"

    def success(self, pos, base_pts, extra=0):
        self.hits += 1
        mult = min(self.combo, 5)
        pts = (base_pts + extra + int(self.time_left * 9)) * mult
        self.score += pts
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        self.missions_cleared += 1
        self.done_in_level += 1
        self.floats.spawn((pos[0], pos[1] - 46), f"+{pts}", GREEN, 23)
        self.particles.spawn(pos, GREEN, count=20, speed=(50, 230), life=(0.3, 0.8))
        self.particles.spawn(pos, CYAN2, count=10, speed=(30, 150), life=(0.4, 0.9))
        self.app.sfx.play("coin")
        self.flash = GREEN
        self.flash_t = 0.2
        self.mission = None
        if self.done_in_level >= self.quota:
            self.level_up()
        else:
            self.next_mission_t = 0.75

    def penalty(self, msg, pos):
        self.misses += 1
        self.combo = 1
        self.lives -= 1
        self.shake = 13
        self.flash = RED
        self.flash_t = 0.35
        self.floats.spawn(pos, msg, RED, 18, life=1.5)
        self.app.sfx.play("bad")
        if self.lives <= 0:
            self.state = "over"
            StarNetworkScene.best["score"] = max(StarNetworkScene.best["score"], self.score)
            self.app.sfx.play("lose")

    def level_up(self):
        self.level += 1
        self.done_in_level = 0
        self.quota = 3 + self.level
        if self.lives < self.max_lives:
            self.lives += 1
        self.generate_network()
        self.banner_text = f"SECTOR MAP EXPANDED // LVL {self.level}"
        self.banner_t = 2.1
        self.next_mission_t = 2.2
        self.app.sfx.play("levelup")

    def click_node(self, name, mx, my):
        m = self.mission
        pos = self.pos[name]
        if m["type"] in ("bfs", "dfs"):
            expected = m["order"][m["progress"]]
            if name != expected:
                self.penalty(f"EXPECTED {expected} // ORDER VIOLATION", (pos[0], pos[1] - 44))
                return
            m["progress"] += 1
            self.app.sfx.play("zap", 0.7)
            self.particles.spawn((pos[0], pos[1]), CYAN2, count=10, speed=(30, 130), life=(0.25, 0.5))
            if m["progress"] >= len(m["order"]):
                extra = len(m["order"]) * 8
                self.success((pos[0], pos[1]), 150, extra=extra)
        else:
            last = m["path"][-1]
            w = self.graph.edge_weight(last, name)
            if w is None:
                self.penalty("NO DIRECT LINK // OFF-GRID JUMP", (pos[0], pos[1] - 44))
                return
            if name in m["path"]:
                self.penalty("LOOP DETECTED // PATH REJECTED", (pos[0], pos[1] - 44))
                return
            m["path"].append(name)
            self.app.sfx.play("pop", 0.7)
            if name == m["dst"]:
                cost = sum(self.graph.edge_weight(m["path"][i], m["path"][i + 1])
                           for i in range(len(m["path"]) - 1))
                dist, opt = self.graph.shortest_path(m["src"], m["dst"])
                if cost == dist:
                    self.success((pos[0], pos[1]), 185, extra=max(0, (12 - len(opt)) * 5))
                else:
                    self.penalty(f"COST {cost} > OPTIMAL {int(dist)} // SUBOPTIMAL",
                                 (pos[0], pos[1] - 44))
                    m["path"] = [m["src"]]

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.state == "play":
                    self.paused = not self.paused
                    self.app.sfx.play("click")
                elif self.state == "over":
                    self.app.pop()
                return
            if event.key == pygame.K_p and self.state == "play":
                self.paused = not self.paused
                self.app.sfx.play("click")
                return
            if self.state == "intro":
                self.state = "play"
                self.new_mission()
                self.app.sfx.play("click")
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.state == "intro":
                self.state = "play"
                self.new_mission()
                self.app.sfx.play("click")
                return
            if self.state == "over":
                if self.retry_btn.handle_down(event):
                    self.app.replace_with(StarNetworkScene)
                elif self.hub_btn.handle_down(event):
                    self.app.pop()
                return
            if self.paused:
                if self.resume_btn.handle_down(event):
                    self.paused = False
                    self.app.sfx.play("click")
                elif self.pause_hub_btn.handle_down(event):
                    self.app.pop()
                return
            if self.mission is None or self.banner_t > 0:
                return
            mx, my = event.pos
            for name, (x, y) in self.pos.items():
                if (mx - x) ** 2 + (my - y) ** 2 <= 36 ** 2:
                    self.click_node(name, mx, my)
                    return

    def update(self, dt):
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        self.retry_btn.update(mouse, dt)
        self.hub_btn.update(mouse, dt)
        self.resume_btn.update(mouse, dt)
        self.pause_hub_btn.update(mouse, dt)
        self.hover_node = None
        active = self.state == "play" and not self.paused and self.mission is not None
        if active:
            mx, my = mouse
            for name, (x, y) in self.pos.items():
                if (mx - x) ** 2 + (my - y) ** 2 <= 34 ** 2:
                    self.hover_node = name
                    break
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 38)
        if self.flash_t > 0:
            self.flash_t -= dt
        if self.banner_t > 0:
            self.banner_t -= dt
        self.particles.update(dt)
        self.floats.update(dt)
        if random.random() < dt * 1.6:
            sx = random.uniform(60, W - 60)
            sy = random.uniform(100, H - 80)
            col = mix(BLUE, (200, 230, 255), random.random() * 0.5)
            self.particles.spawn((sx, sy), col, count=1, speed=(4, 18), life=(2, 4),
                                 size=(1, 2.4), gravity=-6, drag=0.995)
        if active:
            self.time_left -= dt
            if self.time_left <= 0:
                self.misses += 1
                self.combo = 1
                self.lives -= 1
                self.flash = RED
                self.flash_t = 0.4
                self.floats.spawn((PLAY_CX, 220), "LINK TIMEOUT", RED, 26)
                self.app.sfx.play("bad")
                self.mission = None
                if self.lives <= 0:
                    self.state = "over"
                    StarNetworkScene.best["score"] = max(
                        StarNetworkScene.best["score"], self.score)
                    self.app.sfx.play("lose")
                else:
                    self.next_mission_t = 0.8
        elif self.state == "play" and not self.paused and self.next_mission_t > 0:
            self.next_mission_t -= dt
            if self.next_mission_t <= 0:
                self.new_mission()

    def draw_background(self, surface):
        vgradient(surface, surface.get_rect(), (4, 8, 18), (8, 15, 32))
        grid = (18, 30, 56)
        for gx in range(0, W, 64):
            pygame.draw.line(surface, grid, (gx, 0), (gx, H), 1)
        for gy in range(0, H, 64):
            pygame.draw.line(surface, grid, (0, gy), (W, gy), 1)
        sweep_a = self.age * 0.9
        for i in range(26):
            a = sweep_a - i * 0.05
            col = mix(PANEL_BORDER, (40, 90, 150), 1 - i / 26)
            x2 = PLAY_CX + math.cos(a) * 520
            y2 = PLAY_CY + math.sin(a) * 520
            pygame.draw.line(surface, col, (PLAY_CX, PLAY_CY), (x2, y2), 1)
        ring_cols = [(30, 48, 84)] * 2 + [(24, 40, 72)]
        for ri, rr in enumerate([140, 260, 380]):
            pygame.draw.circle(surface, ring_cols[min(ri, 2)], (PLAY_CX, PLAY_CY), rr, 1)
        scanlines(surface, surface.get_rect(), 4, 10)

    def corner_brackets(self, surface, rect, color, length=18, width=3):
        x, y, w, h = rect
        pts = [
            ((x, y), (1, 1)), ((x + w, y), (-1, 1)),
            ((x, y + h), (1, -1)), ((x + w, y + h), (-1, -1)),
        ]
        for (cx, cy), (dx, dy) in pts:
            pygame.draw.line(surface, color, (cx, cy), (cx + length * dx, cy), width)
            pygame.draw.line(surface, color, (cx, cy), (cx, cy + length * dy), width)

    def draw_edges(self, surface):
        visited = set()
        path_pairs = set()
        m = self.mission
        if m is not None and m["type"] in ("bfs", "dfs"):
            visited = set(m["order"][:m["progress"]])
        if m is not None and m["type"] == "route":
            for i in range(len(m["path"]) - 1):
                a, b = tuple(sorted((m["path"][i], m["path"][i + 1])))
                path_pairs.add((a, b))
        for a, b, wgt in self.graph.edges():
            ax, ay = self.pos[a]
            bx, by = self.pos[b]
            key = tuple(sorted((a, b)))
            if key in path_pairs:
                t = (self.age * 1.6) % 1
                px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                pygame.draw.line(surface, GREEN, (ax, ay), (bx, by), 4)
                draw_glow(surface, (int(px), int(py)), 12, GREEN, 160)
                pygame.draw.circle(surface, (220, 255, 240), (int(px), int(py)), 3)
            else:
                both = a in visited and b in visited
                col = (70, 130, 205) if both else (34, 58, 98)
                pygame.draw.line(surface, col, (ax, ay), (bx, by), 3 if both else 2)
            mxp, myp = (ax + bx) / 2, (ay + by) / 2
            crect = pygame.Rect(0, 0, 22, 16)
            crect.center = (int(mxp), int(myp))
            pygame.draw.rect(surface, PANEL_BG, crect, border_radius=4)
            pygame.draw.rect(surface, (46, 78, 128), crect, 1, border_radius=4)
            draw_text(surface, str(wgt), self.f_weight, AMBER, crect.center, "center")

    def draw_nodes(self, surface):
        m = self.mission
        visited = set()
        frontier = set()
        current_expected = None
        if m is not None and m["type"] in ("bfs", "dfs"):
            visited = set(m["order"][:m["progress"]])
            current_expected = m["order"][m["progress"]] if m["progress"] < len(m["order"]) else None
            if m["type"] == "bfs":
                for vname in visited:
                    for nb in self.graph.neighbors(vname):
                        if nb not in visited:
                            frontier.add(nb)
        for name, (x, y) in self.pos.items():
            r = 26
            is_visited = name in visited
            is_frontier = name in frontier
            is_hover = self.hover_node == name
            is_start = m is not None and ((m["type"] in ("bfs", "dfs") and m["progress"] == 0 and name == m["order"][0]) or (m["type"] == "route" and name == m["src"]))
            is_target = m is not None and m["type"] == "route" and name == m["dst"]
            fill = (10, 18, 38)
            if is_visited:
                fill = mix(fill, GREEN, 0.35)
            pulse = 0.5 + 0.5 * math.sin(self.age * 4 + hash(name) % 7)
            if is_visited:
                draw_glow(surface, (int(x), int(y)), r * 1.9, GREEN, 55)
            elif is_frontier:
                draw_glow(surface, (int(x), int(y)), r * (1.5 + pulse * 0.4), BLUE, 45)
            if is_hover:
                draw_glow(surface, (int(x), int(y)), r * 2.1, CYAN2, 90)
            pygame.draw.circle(surface, fill, (int(x), int(y)), r)
            border_col = (70, 110, 170)
            if is_visited:
                border_col = GREEN
            elif is_frontier:
                border_col = mix((50, 90, 150), CYAN2, pulse)
            pygame.draw.circle(surface, border_col, (int(x), int(y)), r, 2)
            inner_r = r - 6
            pygame.draw.circle(surface, (16, 28, 54), (int(x), int(y)), inner_r, 1)
            txt_col = (210, 228, 250) if not is_visited else (215, 255, 235)
            draw_text(surface, name, self.f_node, txt_col, (int(x), int(y)), "center")
            if is_start:
                pygame.draw.circle(surface, AMBER, (int(x), int(y)), r + 6, 2)
                tri = [(x, y - r - 18), (x - 7, y - r - 29), (x + 7, y - r - 29)]
                pygame.draw.polygon(surface, AMBER, tri)
            if is_target:
                self.corner_brackets(surface, (int(x - r - 10), int(y - r - 10),
                                               2 * (r + 10), 2 * (r + 10)), MAGENTA, length=14, width=2)
            if current_expected == name and not is_visited:
                pr = r + 8 + pulse * 5
                pygame.draw.circle(surface, CYAN2, (int(x), int(y)), int(pr), 2)

    def draw_objective(self, surface):
        rect = pygame.Rect(24, 84, 360, 118)
        pygame.draw.rect(surface, (*PANEL_BG, ), rect, border_radius=8)
        pygame.draw.rect(surface, PANEL_BORDER, rect, 2, border_radius=8)
        self.corner_brackets(surface, rect, PANEL_BORDER, 12, 2)
        tag = self.mission_label() if self.mission else "STAND BY"
        tag_col = {"BFS BROADCAST": CYAN2, "DFS MAPPING": BLUE, "SHORTEST ROUTE": AMBER}.get(tag, DIM_TXT)
        draw_text(surface, "// " + tag, self.f_obj, tag_col, (rect.x + 16, rect.y + 12), "topleft")
        yy = rect.y + 48
        for line in self.objective_lines():
            draw_text(surface, line, self.f_obj_small, DIM_TXT, (rect.x + 16, yy), "topleft")
            yy += 22
        frac = clamp(self.time_left / self.time_total, 0, 1) if self.mission else 0
        bar = pygame.Rect(rect.x + 16, rect.bottom - 14, rect.w - 32, 6)
        pygame.draw.rect(surface, (20, 30, 52), bar, border_radius=3)
        col = GREEN if frac > 0.5 else (AMBER if frac > 0.25 else RED)
        pygame.draw.rect(surface, col, (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=3)

    def draw_status(self, surface):
        score_chip = pygame.Rect(W - 264, 84, 240, 64)
        pygame.draw.rect(surface, PANEL_BG, score_chip, border_radius=8)
        pygame.draw.rect(surface, AMBER, score_chip, 2, border_radius=8)
        draw_text(surface, "SCORE", self.f_obj_small, DIM_TXT, (score_chip.x + 14, score_chip.y + 8), "topleft")
        draw_text(surface, f"{self.score:06d}", self.f_hud_big, AMBER,
                  (score_chip.right - 14, score_chip.y + 8), "topright")
        lvl_chip = pygame.Rect(W - 264, 158, 114, 46)
        pygame.draw.rect(surface, PANEL_BG, lvl_chip, border_radius=8)
        pygame.draw.rect(surface, CYAN2, lvl_chip, 2, border_radius=8)
        draw_text(surface, f"LVL {self.level:02d}", self.f_hud, CYAN2, lvl_chip.center, "center")
        combo_chip = pygame.Rect(W - 138, 158, 114, 46)
        on = self.combo > 1
        pygame.draw.rect(surface, PANEL_BG, combo_chip, border_radius=8)
        pygame.draw.rect(surface, MAGENTA if on else PANEL_BORDER, combo_chip, 2, border_radius=8)
        draw_text(surface, f"x{min(self.combo, 5)}", self.f_hud, MAGENTA if on else DIM_TXT,
                  combo_chip.center, "center")
        hx = W - 30
        for i in range(self.max_lives):
            cxp = hx - i * 34
            filled = i < self.lives
            col = GREEN if filled else (26, 40, 66)
            if filled:
                draw_glow(surface, (cxp, 232), 16, GREEN, 60)
            pts = [(cxp, 222), (cxp + 11, 229), (cxp + 11, 239), (cxp, 245), (cxp - 11, 239), (cxp - 11, 229)]
            pygame.draw.polygon(surface, col, pts)
        prog_y = 262
        pip_w = 22
        total_w = self.quota * (pip_w + 6)
        px0 = W - 30 - total_w
        for q in range(self.quota):
            r = pygame.Rect(px0 + q * (pip_w + 6), prog_y, pip_w, 6)
            filled = q < self.done_in_level
            pygame.draw.rect(surface, CYAN2 if filled else (24, 38, 64), r, border_radius=3)

    def draw_footer(self, surface):
        if self.state == "play" and self.mission is not None and self.banner_t <= 0:
            draw_text(surface, "// " + self.hint_text(), self.f_hint, DIM_TXT, (PLAY_CX, 764), "center")
        draw_text(surface, "ESC PAUSE", self.f_obj_small, (60, 80, 116), (W - 18, H - 14), "bottomright")

    def draw_banner(self, surface):
        if self.banner_t <= 0 or self.banner_text is None:
            return
        t = clamp(min((2.1 - self.banner_t) / 0.25, self.banner_t / 0.3, 1.0), 0, 1)
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(115 * t)))
        surface.blit(veil, (0, 0))
        box = pygame.Rect(W // 2 - 340, 330, 680, 106)
        bs = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(bs, (*PANEL_BG, int(238 * t)), bs.get_rect(), border_radius=10)
        pygame.draw.rect(bs, (*CYAN2, int(238 * t)), bs.get_rect(), 2, border_radius=10)
        surface.blit(bs, box.topleft)
        small = FONTS.get("mono", 14).render("// UPLINK STABLE //", True, (*GREEN, int(255 * t)))
        surface.blit(small, small.get_rect(center=(box.centerx, box.y + 24)))
        main = FONTS.get("mono", 30, True).render(self.banner_text, True, (230, 240, 255, int(255 * t)))
        mr = main.get_rect(center=(box.centerx, box.centery + 12))
        surface.blit(main, mr)

    def draw_intro(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((3, 6, 14, 218))
        surface.blit(veil, (0, 0))
        self.corner_brackets(surface, (30, 30, W - 60, H - 60), PANEL_BORDER, 34, 3)
        draw_text(surface, "STAR NETWORK", self.f_title, CYAN2, (W // 2, 180), "center",
                  shadow=(0, 20, 40))
        draw_text(surface, "// GRAPH NAVIGATION SUITE //", self.f_sub, BLUE, (W // 2, 248), "center")
        lines = [
            ("BFS BROADCAST", CYAN2, "expand the wavefront — visit every system breadth-first"),
            ("DFS MAPPING", BLUE, "chart the network — go deep along one branch before turning back"),
            ("SHORTEST ROUTE", AMBER, "warp from S to T — chain adjacent links at optimal cost"),
        ]
        yy = 372
        for word, col, desc in lines:
            draw_text(surface, f"[{word}]", self.f_sub, col, (W // 2 - 330, yy), "midleft")
            draw_text(surface, desc, self.f_hint, DIM_TXT, (W // 2 - 130, yy), "midleft")
            yy += 52
        draw_text(surface, "EDGE WEIGHTS MATTER · FRONTIERS ARE MARKED · LOOPS ARE REJECTED",
                  self.f_hint, DIM_TXT, (W // 2, yy + 8), "center")
        if (self.age * 1.3) % 1.4 < 0.9:
            draw_text(surface, "CLICK TO ESTABLISH UPLINK_", self.f_sub, GREEN,
                      (W // 2, 618), "center")

    def draw_pause(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((3, 6, 14, 185))
        surface.blit(veil, (0, 0))
        draw_text(surface, "UPLINK HELD", FONTS.get("mono", 40, True), CYAN2, (W // 2, 340), "center")
        self.resume_btn.draw(surface)
        self.pause_hub_btn.draw(surface)

    def draw_gameover(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 4, 6, 224))
        surface.blit(veil, (0, 0))
        draw_text(surface, "SIGNAL LOST", self.f_over, RED, (W // 2, 230), "center",
                  shadow=(60, 10, 20))
        acc = 100 * self.hits // max(1, self.hits + self.misses)
        stats = [
            ("FINAL SCORE", f"{self.score:06d}", AMBER),
            ("SECTOR REACHED", str(self.level), CYAN2),
            ("OPS CLEARED", str(self.missions_cleared), GREEN),
            ("MAX COMBO", f"x{min(self.max_combo, 5)}", MAGENTA),
            ("ACCURACY", f"{acc}%", DIM_TXT),
        ]
        yy = 330
        for label, val, col in stats:
            draw_text(surface, label, self.f_hud, DIM_TXT, (W // 2 - 214, yy), "midleft")
            draw_text(surface, val, self.f_hud_big, col, (W // 2 + 214, yy), "midright")
            yy += 48
        best = StarNetworkScene.best["score"]
        if best > 0:
            mark = "NEW RECORD" if self.score >= best and self.score > 0 else f"BEST {best:06d}"
            draw_text(surface, mark, self.f_sub, GREEN if mark.startswith("NEW") else DIM_TXT,
                      (W // 2, yy + 6), "center")
        self.retry_btn.draw(surface)
        self.hub_btn.draw(surface)

    def draw(self, surface):
        shaking = self.shake > 0.5
        target = self.canvas if shaking else surface
        self.draw_background(target)
        self.draw_edges(target)
        self.draw_nodes(target)
        self.draw_objective(target)
        self.draw_status(target)
        self.draw_footer(target)
        self.particles.draw(target)
        self.floats.draw(target)
        if self.banner_t > 0:
            self.draw_banner(target)
        if self.state == "intro":
            self.draw_intro(target)
        elif self.paused and self.state == "play":
            self.draw_pause(target)
        elif self.state == "over":
            self.draw_gameover(target)
        if self.flash_t > 0 and self.flash is not None:
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((*self.flash, int(60 * clamp(self.flash_t / 0.35, 0, 1))))
            target.blit(fl, (0, 0))
        if shaking:
            ox = random.uniform(-self.shake, self.shake)
            oy = random.uniform(-self.shake, self.shake)
            surface.blit(self.canvas, (int(ox), int(oy)))
