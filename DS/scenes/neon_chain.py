import math
import random

import pygame

from core.structures import LinkedList
from core.ui import (
    Button,
    FONTS,
    FloatTexts,
    Particles,
    clamp,
    draw_glow,
    draw_text,
    mix,
    panel,
    scanlines,
    vgradient,
)
from scenes.base import Scene

W, H = 1280, 800

CYAN = (0, 229, 255)
MAGENTA = (255, 43, 214)
YELLOW = (255, 214, 64)
GREEN = (60, 255, 140)
RED = (255, 70, 90)
DIM = (118, 138, 178)
PANEL_BG = (10, 12, 26)
PANEL_BORDER = (38, 48, 84)

NODE_W, NODE_H, GAP = 92, 58, 46
CHAIN_Y = 452


class NeonChainScene(Scene):
    best = {"score": 0}

    def __init__(self, app):
        super().__init__(app)
        self.canvas = pygame.Surface((W, H))
        self.particles = Particles()
        self.floats = FloatTexts()
        self.f_hud = FONTS.get("mono", 17, True)
        self.f_hud_big = FONTS.get("mono", 30, True)
        self.f_mission = FONTS.get("mono", 31, True)
        self.f_value = FONTS.get("mono", 24, True)
        self.f_small = FONTS.get("mono", 14)
        self.f_hint = FONTS.get("mono", 16)
        self.f_title = FONTS.get("mono", 74, True)
        self.f_sub = FONTS.get("mono", 20, True)
        self.f_over = FONTS.get("mono", 56, True)
        self.model = LinkedList()
        self.visuals = []
        self.dying = []
        self.anim_map = {}
        self.slots = []
        self.hover_gap = None
        self.hover_node = None
        self.state = "intro"
        self.paused = False
        self.lives = 3
        self.max_lives = 4
        self.score = 0
        self.combo = 1
        self.max_combo = 1
        self.level = 1
        self.done_in_level = 0
        self.quota = 4
        self.missions_cleared = 0
        self.hits = 0
        self.misses = 0
        self.mission = None
        self.time_left = 0.0
        self.time_total = 1.0
        self.next_mission_t = 0.0
        self.shake = 0.0
        self.flash = None
        self.flash_t = 0.0
        self.glitch_t = 0.0
        self.glitch_next = 2.0
        self.banner_text = None
        self.banner_t = 0.0
        self.retry_btn = Button((W // 2 - 190, 596, 170, 54), "RETRY", (18, 24, 48), (30, 44, 88),
                                 CYAN, kind="mono", size=20)
        self.hub_btn = Button((W // 2 + 20, 596, 170, 54), "HUB", (18, 24, 48), (30, 44, 88),
                              DIM, kind="mono", size=20)
        self.resume_btn = Button((W // 2 - 190, 430, 170, 54), "RESUME", (18, 24, 48), (30, 44, 88),
                                 CYAN, kind="mono", size=20)
        self.pause_hub_btn = Button((W // 2 + 20, 430, 170, 54), "HUB", (18, 24, 48), (30, 44, 88),
                                    DIM, kind="mono", size=20)
        for i in range(3):
            v = random.randint(10, 99)
            while self.model.contains(v):
                v = random.randint(10, 99)
            self.model.append(v)
        self.sync_visuals(initial=True)

    def enter(self):
        self.app.sfx.play("zap")

    def unique_value(self):
        v = random.randint(10, 99)
        while self.model.contains(v):
            v = random.randint(10, 99)
        return v

    def layout_left(self):
        n = self.model.size
        width = GAP * (n + 1) + n * NODE_W
        return W / 2 - width / 2

    def node_center_x(self, i):
        left = self.layout_left()
        return left + GAP + i * (NODE_W + GAP) + NODE_W / 2

    def slot_center_x(self, j):
        left = self.layout_left()
        return left + GAP + j * (NODE_W + GAP) - GAP / 2

    def sync_visuals(self, initial=False):
        nodes = self.model.nodes()
        out = []
        for i, node in enumerate(nodes):
            vis = self.anim_map.get(id(node))
            tx = self.node_center_x(i)
            if vis is None:
                start = tx if initial else self.node_center_x(max(0, i - 1))
                vis = {"x": start, "y": CHAIN_Y, "scale": 0.05 if not initial else 1.0,
                       "value": node.value}
                if not initial:
                    vis["scale"] = 0.02
            else:
                vis["value"] = node.value
            vis["tx"] = tx
            out.append(vis)
        self.visuals = out
        self.slots = []
        n = len(out)
        for j in range(n + 1):
            self.slots.append({"j": j, "cx": self.slot_center_x(j)})

    def new_mission(self):
        size = self.model.size
        roll = random.random()
        if roll < 0.42:
            idx = random.randint(0, size)
            val = self.unique_value()
            self.mission = {"type": "insert", "value": val, "index": idx}
            base = clamp(15 - self.level * 0.7, 7.5, 15)
        elif roll < 0.72:
            vals = self.model.values()
            val = random.choice(vals)
            self.mission = {"type": "delete", "value": val}
            base = clamp(13 - self.level * 0.6, 6.5, 13)
        else:
            deep = [v for i, v in enumerate(self.model.values()) if i >= max(1, size // 2)]
            val = random.choice(deep if deep else self.model.values())
            self.mission = {"type": "trace", "value": val, "cursor": -1}
            base = clamp(14 - self.level * 0.6, 8, 14) + 3
        self.time_total = base
        self.time_left = base
        self.glitch_t = 0.35

    def mission_label(self):
        m = self.mission
        if m["type"] == "insert":
            return f"INSERT {m['value']:02d} AT SLOT {m['index']}"
        if m["type"] == "delete":
            return f"PURGE PACKET {m['value']:02d}"
        return f"TRACE CHAIN -> FIND {m['value']:02d}"

    def hint_text(self):
        m = self.mission
        if m["type"] == "insert":
            return "CLICK THE SLOT WHERE THE PACKET BELONGS  //  SLOT 0 = BEFORE HEAD"
        if m["type"] == "delete":
            return "SCAN THE CHAIN AND CLICK THE TARGET PACKET"
        return "CLICK HEAD FIRST, THEN FOLLOW .next UNTIL YOU FIND IT"

    def penalty(self, msg, pos):
        self.misses += 1
        self.combo = 1
        self.lives -= 1
        self.shake = 14
        self.flash = RED
        self.flash_t = 0.35
        self.floats.spawn(pos, msg, RED, 19)
        self.app.sfx.play("bad")
        if self.lives <= 0:
            self.state = "over"
            NeonChainScene.best["score"] = max(NeonChainScene.best["score"], self.score)
            self.app.sfx.play("lose")
        else:
            self.mission = None
            self.next_mission_t = 0.9

    def success(self, pos, base_pts, extra=0):
        self.hits += 1
        mult = min(self.combo, 5)
        pts = (base_pts + extra + int(self.time_left * 12)) * mult
        self.score += pts
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        self.missions_cleared += 1
        self.done_in_level += 1
        self.floats.spawn((pos[0], pos[1] - 40), f"+{pts}", GREEN, 24)
        self.particles.spawn(pos, GREEN, count=22, speed=(60, 260), life=(0.3, 0.8))
        self.particles.spawn(pos, CYAN, count=10, speed=(30, 160), life=(0.4, 0.9))
        self.app.sfx.play("coin")
        self.flash = GREEN
        self.flash_t = 0.22
        self.mission = None
        if self.done_in_level >= self.quota:
            self.level_up()
        else:
            self.next_mission_t = 0.65

    def level_up(self):
        self.level += 1
        self.done_in_level = 0
        self.quota = 3 + self.level
        if self.lives < self.max_lives:
            self.lives += 1
        if self.model.size < 8:
            idx = random.randint(0, self.model.size)
            self.model.insert(idx, self.unique_value())
        self.banner_text = f"SECTOR {self.level} // CHAIN EXTENDED"
        self.banner_t = 2.0
        self.next_mission_t = 2.1
        self.sync_visuals()
        self.app.sfx.play("levelup")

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
                    self.app.sfx.play("click")
                    self.app.replace_with(NeonChainScene)
                elif self.hub_btn.handle_down(event):
                    self.app.sfx.play("click")
                    self.app.pop()
                return
            if self.paused:
                if self.resume_btn.handle_down(event):
                    self.paused = False
                    self.app.sfx.play("click")
                elif self.pause_hub_btn.handle_down(event):
                    self.app.sfx.play("click")
                    self.app.pop()
                return
            if self.mission is None or self.banner_t > 0:
                return
            mx, my = event.pos
            m = self.mission
            if m["type"] == "insert":
                for s in self.slots:
                    rect = pygame.Rect(0, 0, GAP + 14, NODE_H + 12)
                    rect.center = (int(s["cx"]), CHAIN_Y)
                    if rect.collidepoint(mx, my):
                        if s["j"] == m["index"]:
                            self.model.insert(s["j"], m["value"])
                            self.sync_visuals()
                            self.success((rect.centerx, rect.top), 110)
                        else:
                            self.penalty(f"SLOT {s['j']} != SLOT {m['index']}", (mx, my - 20))
                        return
            else:
                for i, vis in enumerate(self.visuals):
                    rect = pygame.Rect(0, 0, NODE_W, NODE_H)
                    rect.center = (int(vis["x"]), int(vis["y"]))
                    if rect.collidepoint(mx, my):
                        if m["type"] == "delete":
                            if vis["value"] == m["value"]:
                                dying = dict(vis)
                                dying["age"] = 0.0
                                self.dying.append(dying)
                                self.particles.spawn((vis["x"], vis["y"]), MAGENTA, count=26,
                                                     speed=(80, 320), life=(0.3, 0.85))
                                key = next((k for k, vv in self.anim_map.items() if vv is vis), None)
                                if key is not None:
                                    self.anim_map.pop(key, None)
                                self.model.delete_value(m["value"])
                                self.sync_visuals()
                                self.success((vis["x"], vis["y"]), 130)
                            else:
                                self.penalty(f"{vis['value']:02d} != TARGET {m['value']:02d}",
                                             (vis["x"], vis["y"] - 46))
                        else:
                            expected = m["cursor"] + 1
                            if i != expected:
                                self.penalty("FOLLOW THE CHAIN! USE .next", (vis["x"], vis["y"] - 46))
                            else:
                                m["cursor"] = i
                                if vis["value"] == m["value"]:
                                    depth_extra = i * 12
                                    self.success((vis["x"], vis["y"]), 150, extra=depth_extra)
                                else:
                                    self.particles.spawn((vis["x"], vis["y"]), CYAN, count=6,
                                                         speed=(20, 80), life=(0.2, 0.4))
                                    self.app.sfx.play("pop", 0.6)
                        return

    def update(self, dt):
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        active = self.state == "play" and not self.paused
        self.retry_btn.update(mouse, dt)
        self.hub_btn.update(mouse, dt)
        self.resume_btn.update(mouse, dt)
        self.pause_hub_btn.update(mouse, dt)
        self.hover_gap = None
        self.hover_node = None
        if active and self.mission is not None:
            mx, my = mouse
            if self.mission["type"] == "insert":
                for s in self.slots:
                    rect = pygame.Rect(0, 0, GAP + 14, NODE_H + 12)
                    rect.center = (int(s["cx"]), CHAIN_Y)
                    if rect.collidepoint(mx, my):
                        self.hover_gap = s["j"]
                        break
            else:
                for i, vis in enumerate(self.visuals):
                    rect = pygame.Rect(0, 0, NODE_W, NODE_H)
                    rect.center = (int(vis["x"]), int(vis["y"]))
                    if rect.collidepoint(mx, my):
                        self.hover_node = i
                        break
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 40)
        if self.flash_t > 0:
            self.flash_t -= dt
        self.glitch_next -= dt
        if self.glitch_next <= 0:
            self.glitch_t = random.uniform(0.08, 0.2)
            self.glitch_next = random.uniform(1.4, 3.4)
        if self.glitch_t > 0:
            self.glitch_t -= dt
        if self.banner_t > 0:
            self.banner_t -= dt
        for p in (self.particles, self.floats):
            p.update(dt)
        for vis in self.visuals:
            vis["x"] += (vis["tx"] - vis["x"]) * min(1, dt * 10)
            vis["scale"] = min(1.0, vis["scale"] + dt * 5.5)
        alive_dying = []
        for d in self.dying:
            d["age"] += dt
            d["scale"] = max(0.0, d["scale"] - dt * 4)
            if d["age"] < 0.45:
                alive_dying.append(d)
        self.dying = alive_dying
        if active:
            if self.mission is not None:
                self.time_left -= dt
                if self.time_left <= 0:
                    self.misses += 1
                    self.combo = 1
                    self.lives -= 1
                    self.flash = RED
                    self.flash_t = 0.4
                    self.floats.spawn((W // 2, 200), "TIMEOUT", RED, 28)
                    self.app.sfx.play("bad")
                    self.mission = None
                    if self.lives <= 0:
                        self.state = "over"
                        NeonChainScene.best["score"] = max(NeonChainScene.best["score"], self.score)
                        self.app.sfx.play("lose")
                    else:
                        self.next_mission_t = 0.8
            elif self.next_mission_t > 0:
                self.next_mission_t -= dt
                if self.next_mission_t <= 0:
                    self.new_mission()

    def glitch_text(self, surface, text, font, center, color):
        if self.glitch_t > 0 and random.random() < 0.8:
            off = random.randint(2, 5)
            c1 = font.render(text, True, CYAN)
            c2 = font.render(text, True, MAGENTA)
            r = c1.get_rect(center=center)
            surface.blit(c1, (r.x - off, r.y))
            surface.blit(c2, (r.x + off, r.y))
            main = font.render(text, True, (235, 240, 255))
            surface.blit(main, r)
        else:
            draw_text(surface, text, font, color, center, "center", shadow=(0, 0, 0))

    def draw_background(self, surface):
        vgradient(surface, surface.get_rect(), (5, 6, 16), (14, 9, 28))
        horizon_y = 700
        grid = (24, 34, 66)
        for i in range(11):
            t = i / 10
            y = horizon_y + (H - horizon_y) * t * t
            a = 90 * (1 - t)
            pygame.draw.line(surface, mix(grid, (5, 6, 16), t), (0, y), (W, y))
        for i in range(-14, 15):
            x0 = W / 2 + i * 60
            x1 = W / 2 + i * 340
            pygame.draw.line(surface, grid, (x0, horizon_y), (x1, H))
        scanlines(surface, surface.get_rect(), 4, 14)

    def draw_chain(self, surface):
        n = len(self.visuals)
        for d in self.dying:
            s = d["scale"]
            rect = pygame.Rect(0, 0, int(NODE_W * s), int(NODE_H * s))
            rect.center = (int(d["x"]), int(d["y"]))
            if rect.w > 2:
                pygame.draw.rect(surface, MAGENTA, rect, 2, border_radius=8)
        nil_x = self.slot_center_x(n) + GAP / 2 + 26
        if n > 0:
            last = self.visuals[-1]
            arrow_start = last["x"] + NODE_W / 2 + 4
            arrow_end = nil_x - 34
            pygame.draw.line(surface, (60, 76, 120), (arrow_start, CHAIN_Y), (arrow_end, CHAIN_Y), 3)
            pygame.draw.polygon(surface, (60, 76, 120),
                                [(arrow_end + 8, CHAIN_Y), (arrow_end - 2, CHAIN_Y - 6), (arrow_end - 2, CHAIN_Y + 6)])
        nil_rect = pygame.Rect(0, 0, 58, 40)
        nil_rect.center = (int(nil_x), CHAIN_Y)
        pygame.draw.rect(surface, (16, 20, 36), nil_rect, border_radius=6)
        for seg in [(nil_rect.topleft, nil_rect.topright), (nil_rect.bottomleft, nil_rect.bottomright)]:
            pygame.draw.line(surface, DIM, seg[0], seg[1], 1)
        draw_text(surface, "NIL", self.f_small, DIM, nil_rect.center, "center")
        cursor = self.mission.get("cursor", -2) if self.mission and self.mission["type"] == "trace" else -2
        for i in range(n - 1):
            a = self.visuals[i]
            b = self.visuals[i + 1]
            x0 = a["x"] + NODE_W / 2 + 4
            x1 = b["x"] - NODE_W / 2 - 6
            lit = 0 <= cursor and i <= cursor - 1
            col = GREEN if lit else MAGENTA
            pygame.draw.line(surface, col, (x0, CHAIN_Y), (x1, CHAIN_Y), 3)
            pygame.draw.polygon(surface, col, [(x1 + 8, CHAIN_Y), (x1 - 2, CHAIN_Y - 6), (x1 - 2, CHAIN_Y + 6)])
            t = (self.age * 0.9 + i * 0.37) % 1
            px = x0 + (x1 - x0) * t
            pygame.draw.circle(surface, mix(col, (255, 255, 255), 0.4), (int(px), CHAIN_Y), 3)
        head_x = self.node_center_x(0) if n > 0 else self.slot_center_x(0)
        bx = int(head_x)
        by = CHAIN_Y - NODE_H // 2 - 10
        glow_pulse = 0.5 + 0.5 * math.sin(self.age * 4)
        draw_glow(surface, (bx, by - 8), 26 + glow_pulse * 10, CYAN, 90)
        pygame.draw.lines(surface, CYAN, False, [(bx - 22, by + 12), (bx - 22, by - 6), (bx - 8, by - 6)], 3)
        pygame.draw.lines(surface, CYAN, False, [(bx + 22, by + 12), (bx + 22, by - 6), (bx + 8, by - 6)], 3)
        draw_text(surface, "HEAD", self.f_small, CYAN, (bx, by - 20), "center")
        for i, vis in enumerate(self.visuals):
            s = vis["scale"]
            w, h = max(4, int(NODE_W * s)), max(3, int(NODE_H * s))
            rect = pygame.Rect(0, 0, w, h)
            rect.center = (int(vis["x"]), int(vis["y"]))
            traced = cursor >= 0 and i <= cursor
            hovered = self.hover_node == i
            border = GREEN if traced else CYAN
            fill = mix((13, 17, 34), border, 0.22 if traced else (0.14 if hovered else 0.0))
            if hovered:
                draw_glow(surface, rect.center, NODE_W * 0.75, border, 70)
            pygame.draw.rect(surface, fill, rect, border_radius=9)
            pygame.draw.rect(surface, border, rect, 2, border_radius=9)
            port = (rect.right - 9, rect.centery)
            pygame.draw.circle(surface, MAGENTA if not traced else GREEN, port, 4)
            draw_text(surface, f"{vis['value']:02d}", self.f_value, (238, 244, 255), rect.center, "center")
        insert_mode = self.mission is not None and self.mission["type"] == "insert" and self.banner_t <= 0
        for sinfo in self.slots:
            j = sinfo["j"]
            rect = pygame.Rect(0, 0, GAP + 14, NODE_H + 12)
            rect.center = (int(sinfo["cx"]), CHAIN_Y)
            hovered = self.hover_gap == j
            label_col = DIM
            if insert_mode:
                pulse = 0.5 + 0.5 * math.sin(self.age * 5 + j * 0.9)
                label_col = mix(DIM, YELLOW, 0.55 + pulse * 0.45)
                if hovered:
                    draw_glow(surface, rect.center, 40, YELLOW, 100)
                    pygame.draw.rect(surface, (*YELLOW, ), rect, 2, border_radius=8)
                    inner = rect.inflate(-10, -10)
                    pygame.draw.rect(surface, (40, 34, 10), inner, border_radius=6)
                else:
                    pygame.draw.rect(surface, (255, 214, 64), rect, 1, border_radius=8)
            draw_text(surface, str(j), self.f_small, label_col, (rect.centerx, rect.bottom + 10), "center")

    def draw_hud(self, surface):
        pygame.draw.rect(surface, PANEL_BG, (0, 0, W, 64))
        pygame.draw.line(surface, PANEL_BORDER, (0, 64), (W, 64), 2)
        draw_glow(surface, (36, 32), 40, CYAN, 50)
        draw_text(surface, "SCORE", self.f_small, DIM, (24, 14), "topleft")
        draw_text(surface, f"{self.score:06d}", self.f_hud_big, YELLOW, (24, 28), "topleft",
                  shadow=(30, 20, 0))
        pip_w = 16
        total_pip_w = self.quota * (pip_w + 6)
        px0 = 26
        py0 = 68
        for q in range(self.quota):
            r = pygame.Rect(px0 + q * (pip_w + 6), py0, pip_w, 6)
            filled = q < self.done_in_level
            pygame.draw.rect(surface, GREEN if filled else (30, 38, 62), r, border_radius=3)
        lx = 300
        chip = pygame.Rect(lx, 14, 128, 38)
        pygame.draw.rect(surface, (12, 22, 40), chip, border_radius=8)
        pygame.draw.rect(surface, CYAN, chip, 2, border_radius=8)
        draw_text(surface, f"LVL {self.level:02d}", self.f_hud, CYAN, chip.center, "center")
        combo_chip = pygame.Rect(lx + 148, 14, 158, 38)
        active_combo = self.combo > 1
        pygame.draw.rect(surface, (30, 12, 34) if active_combo else (12, 22, 40), combo_chip, border_radius=8)
        pygame.draw.rect(surface, MAGENTA if active_combo else PANEL_BORDER, combo_chip, 2, border_radius=8)
        pop = 1 + (0.12 if active_combo and (self.age % 0.5) < 0.12 else 0)
        f_combo = FONTS.get("mono", int(17 * pop), True)
        draw_text(surface, f"COMBO x{min(self.combo, 5)}", f_combo,
                  MAGENTA if active_combo else DIM, combo_chip.center, "center")
        hearts = ""
        hx = W - 24
        for i in range(self.max_lives):
            filled = i < self.lives
            cxp = hx - i * 30
            cyp = 33
            col = MAGENTA if filled else (40, 30, 50)
            if filled:
                draw_glow(surface, (cxp, cyp), 16, MAGENTA, 60)
            pts = [(cxp, cyp - 10), (cxp + 8, cyp), (cxp, cyp + 10), (cxp - 8, cyp)]
            pygame.draw.polygon(surface, col, [(round(x), round(y)) for x, y in pts])

    def draw_mission_panel(self, surface):
        if self.state != "play" or self.mission is None:
            return
        rect = pygame.Rect(W // 2 - 330, 92, 660, 86)
        blink = "_ " if (self.age * 2) % 2 < 1.4 else " _"
        panel(surface, rect, PANEL_BG, PANEL_BORDER, radius=8, border_width=2,
              glow_color=CYAN, glow_radius=26, glow_alpha=40)
        m = self.mission
        type_col = {"insert": YELLOW, "delete": MAGENTA, "trace": CYAN}[m["type"]]
        tag = {"insert": "[+INS]", "delete": "[-DEL]", "trace": "[?TRC]"}[m["type"]]
        tag_surf = self.f_mission.render(tag, True, type_col)
        text = self.mission_label()
        tw = self.f_mission.size(text)[0]
        total_w = tag_surf.get_width() + 16 + tw
        sx = rect.centerx - total_w // 2
        surface.blit(tag_surf, (sx, rect.centery - tag_surf.get_height() // 2))
        self.glitch_text(surface, text + blink, self.f_mission,
                         (sx + tag_surf.get_width() + 16 + tw // 2, rect.centery), (238, 244, 255))
        frac = clamp(self.time_left / self.time_total, 0, 1)
        bar = pygame.Rect(rect.x + 14, rect.bottom - 12, rect.w - 28, 6)
        pygame.draw.rect(surface, (24, 30, 52), bar, border_radius=3)
        col = GREEN if frac > 0.5 else (YELLOW if frac > 0.25 else RED)
        pygame.draw.rect(surface, col, (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=3)
        corners = [
            ((rect.x - 4, rect.y - 4), (1, 0), (0, 1)),
            ((rect.right + 4, rect.y - 4), (-1, 0), (0, 1)),
            ((rect.x - 4, rect.bottom + 4), (1, 0), (0, -1)),
            ((rect.right + 4, rect.bottom + 4), (-1, 0), (0, -1)),
        ]
        for (cx, cy), hd, vd in corners:
            pygame.draw.line(surface, type_col, (cx, cy), (cx + 16 * hd[0], cy), 3)
            pygame.draw.line(surface, type_col, (cx, cy), (cx, cy + 16 * vd[1]), 3)

    def draw_footer(self, surface):
        if self.state == "play" and self.mission is not None and self.banner_t <= 0:
            draw_text(surface, "// " + self.hint_text(), self.f_hint, DIM, (W // 2, 760), "center")
        esc = "ESC PAUSE" if self.state == "play" else ""
        draw_text(surface, esc, self.f_small, (70, 82, 116), (W - 18, H - 16), "bottomright")

    def draw_intro(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((4, 5, 12, 216))
        surface.blit(veil, (0, 0))
        ty = 210
        self.glitch_t = max(self.glitch_t, 0.01) if (self.age * 1.7) % 3 < 0.4 else self.glitch_t
        self.glitch_text(surface, "NEON CHAIN", self.f_title, (W // 2, ty), CYAN)
        draw_text(surface, "// LINKED LIST PROTOCOL v2.77", self.f_sub, MAGENTA, (W // 2, ty + 62), "center")
        lines = [
            ("INSERT", YELLOW, "drop data packets into the correct SLOT"),
            ("PURGE", MAGENTA, "click the rogue packet to delete it"),
            ("TRACE", CYAN, "follow the chain from HEAD to find data"),
        ]
        yy = 400
        for word, col, desc in lines:
            draw_text(surface, f">> {word:<7}", self.f_sub, col, (W // 2 - 260, yy), "midleft")
            draw_text(surface, desc, self.f_hint, (200, 212, 240), (W // 2 - 130, yy), "midleft")
            yy += 44
        draw_text(surface, "3 LIVES  //  BEAT THE CLOCK  //  BUILD COMBOS", self.f_hint, DIM, (W // 2, yy + 16), "center")
        if (self.age * 1.4) % 1.2 < 0.8:
            draw_text(surface, "CLICK TO JACK IN_", self.f_sub, GREEN, (W // 2, 640), "center")

    def draw_pause(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((4, 5, 12, 180))
        surface.blit(veil, (0, 0))
        draw_text(surface, "PAUSED", self.f_over, CYAN, (W // 2, 330), "center")
        self.resume_btn.draw(surface)
        self.pause_hub_btn.draw(surface)

    def draw_gameover(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((10, 4, 8, 225))
        surface.blit(veil, (0, 0))
        self.glitch_text(surface, "SYSTEM BREACH", self.f_over, (W // 2, 250), RED)
        acc = 100 * self.hits // max(1, self.hits + self.misses)
        stats = [
            ("FINAL SCORE", f"{self.score:06d}", YELLOW),
            ("LEVEL REACHED", f"{self.level:02d}", CYAN),
            ("MISSIONS CLEARED", str(self.missions_cleared), GREEN),
            ("MAX COMBO", f"x{min(self.max_combo, 5)}", MAGENTA),
            ("ACCURACY", f"{acc}%", DIM),
        ]
        yy = 350
        for label, val, col in stats:
            draw_text(surface, label, self.f_hud, DIM, (W // 2 - 220, yy), "midleft")
            draw_text(surface, val, self.f_hud_big, col, (W // 2 + 220, yy), "midright")
            yy += 52
        best = NeonChainScene.best["score"]
        if best > 0:
            mark = " NEW BEST!" if self.score >= best and self.score > 0 else f"BEST {best:06d}"
            draw_text(surface, mark, self.f_sub, GREEN if mark.startswith(" NEW") else DIM,
                      (W // 2, yy + 8), "center")
        self.retry_btn.draw(surface)
        self.hub_btn.draw(surface)

    def draw_banner(self, surface):
        if self.banner_t <= 0 or self.banner_text is None:
            return
        t = clamp((2.0 - self.banner_t) / 0.25, 0, 1) if self.banner_t > 1.75 else clamp(self.banner_t / 0.3, 0, 1)
        alpha = int(235 * t)
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(120 * t)))
        surface.blit(veil, (0, 0))
        box = pygame.Rect(W // 2 - 330, 330, 660, 110)
        s = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (10, 14, 30, alpha), s.get_rect(), border_radius=10)
        pygame.draw.rect(s, (*GREEN, alpha), s.get_rect(), 2, border_radius=10)
        surface.blit(s, box.topleft)
        f = FONTS.get("mono", 34, True)
        txt = FONTS.get("mono", 15).render("// SECTOR CLEARED //", True, (*GREEN, alpha))
        tr = txt.get_rect(center=(box.centerx, box.y + 26))
        surface.blit(txt, tr)
        main = f.render(self.banner_text, True, (238, 244, 255, alpha))
        mr = main.get_rect(center=box.center)
        surface.blit(main, (mr.x, mr.y + 12))

    def draw(self, surface):
        shaking = self.shake > 0.5
        target = self.canvas if shaking else surface
        self.draw_background(target)
        self.draw_hud(target)
        self.draw_mission_panel(target)
        self.draw_chain(target)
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
            fl.fill((*self.flash, int(70 * clamp(self.flash_t / 0.35, 0, 1))))
            target.blit(fl, (0, 0))
        if shaking:
            ox = random.uniform(-self.shake, self.shake)
            oy = random.uniform(-self.shake, self.shake)
            surface.blit(self.canvas, (int(ox), int(oy)))
