import math
import random

import pygame

from core.structures import BST
from core.ui import (
    Button,
    FONTS,
    FloatTexts,
    Particles,
    clamp,
    draw_glow,
    draw_text,
    mix,
    vgradient,
)
from scenes.base import Scene

W, H = 1280, 800
TREE_CX = 640
ROOT_Y = 190
DY = 84

GOLD = (232, 196, 106)
GOLD_HI = (255, 233, 160)
PARCH = (54, 46, 32)
PARCH_HI = (76, 66, 46)
PARCH_BORDER = (196, 166, 98)
BARK = (96, 122, 70)
LEAF_GREEN = (118, 204, 92)
CREAM = (242, 238, 216)
DIM_TXT = (152, 164, 130)
EMBER = (226, 104, 60)
RUST = (198, 86, 66)


class AncientGroveScene(Scene):
    best = {"score": 0}

    def __init__(self, app):
        super().__init__(app)
        self.canvas = pygame.Surface((W, H))
        self.particles = Particles()
        self.floats = FloatTexts()
        self.f_title = FONTS.get("serif", 58, True)
        self.f_sub = FONTS.get("serif", 19)
        self.f_head = FONTS.get("serif", 20, True)
        self.f_seed = FONTS.get("serif", 44, True)
        self.f_orb = FONTS.get("serif", 18, True)
        self.f_stat = FONTS.get("serif", 30, True)
        self.f_label = FONTS.get("sans", 13)
        self.f_hud = FONTS.get("sans", 17, True)
        self.f_small = FONTS.get("sans", 13)
        self.f_hint = FONTS.get("sans", 15)
        self.f_over = FONTS.get("serif", 52, True)
        self.f_oracle = FONTS.get("serif", 15)
        self.tree = BST()
        self.cursor = None
        self.phase = "plant"
        self.mission_idx = 0
        self.seed_value = 0
        self.oracle = []
        self.scales = {}
        self.pos_cache = {}
        self.depth_cache = {}
        self.parent_of = {}
        self.edges = []
        self.path_uids = set()
        self.zones = []
        self.hover_zone = None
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
        self.time_left = 1.0
        self.time_total = 1.0
        self.next_mission_t = 0.0
        self.shake = 0.0
        self.flash = None
        self.flash_t = 0.0
        self.banner_text = None
        self.banner_t = 0.0
        self.grow_uid = None
        self.return_btn = Button((TREE_CX - 110, 690, 220, 46), "RETURN TO ROOT",
                                 (40, 52, 34), (60, 78, 48), CREAM, kind="serif", size=16)
        self.retry_btn = Button((W // 2 - 190, 600, 170, 54), "RETRY",
                                (40, 52, 34), (60, 78, 48), GOLD, kind="serif", size=19)
        self.hub_btn = Button((W // 2 + 20, 600, 170, 54), "HUB",
                              (40, 52, 34), (60, 78, 48), DIM_TXT, kind="serif", size=19)
        self.resume_btn = Button((W // 2 - 190, 430, 170, 54), "RESUME",
                                 (40, 52, 34), (60, 78, 48), GOLD, kind="serif", size=19)
        self.pause_hub_btn = Button((W // 2 + 20, 430, 170, 54), "HUB",
                                    (40, 52, 34), (60, 78, 48), DIM_TXT, kind="serif", size=19)
        for _ in range(3):
            self.tree.insert_path(self.unique_seed())
        self.refresh_layout()

    def enter(self):
        self.app.sfx.play("grow")

    def unique_seed(self):
        existing = set(self.tree.inorder())
        v = random.randint(10, 99)
        while v in existing:
            v = random.randint(10, 99)
        return v

    def refresh_layout(self):
        inorder = self.tree.inorder_nodes()
        n = len(inorder)
        spacing = min(64, 840 / max(1, n))
        x0 = TREE_CX - spacing * (n - 1) / 2
        depths = {}

        def walk_depth(node, d):
            if node is None:
                return
            depths[node.uid] = d
            walk_depth(node.left, d + 1)
            walk_depth(node.right, d + 1)

        walk_depth(self.tree.root, 0)
        pos = {node.uid: (x0 + i * spacing, ROOT_Y + depths[node.uid] * DY)
               for i, node in enumerate(inorder)}
        edges = []

        def walk_edges(node):
            if node is None:
                return
            for child in (node.left, node.right):
                if child is not None:
                    edges.append((node.uid, child.uid))
                    walk_edges(child)

        walk_edges(self.tree.root)
        parent = {}
        stack = [self.tree.root] if self.tree.root else []
        seen = set()
        while stack:
            nd = stack.pop()
            if nd is None or id(nd) in seen:
                continue
            seen.add(id(nd))
            for ch in (nd.left, nd.right):
                if ch is not None:
                    parent[ch.uid] = nd.uid
                    stack.append(ch)
        self.depth_cache = depths
        self.pos_cache = pos
        self.edges = edges
        self.parent_of = parent

    def path_to_cursor(self):
        uids = set()
        cur = self.cursor.uid if self.cursor else None
        while cur is not None:
            uids.add(cur)
            cur = self.parent_of.get(cur)
        return uids

    def new_mission(self):
        values = self.tree.inorder()
        self.mission_idx += 1
        if len(values) >= 3 and self.mission_idx % 3 == 0:
            deep_nodes = []

            def collect(node, d):
                if node is None:
                    return
                if d >= 1:
                    deep_nodes.append(node.value)
                collect(node.left, d + 1)
                collect(node.right, d + 1)

            collect(self.tree.root, 0)
            self.seed_value = random.choice(deep_nodes)
            self.phase = "commune"
            base = clamp(15 - self.level * 0.5, 9, 15)
            tag = f"— SEEK seed {self.seed_value} —"
        else:
            v = random.randint(10, 99)
            while v in values:
                v = random.randint(10, 99)
            self.seed_value = v
            self.phase = "plant"
            base = clamp(17 - self.level * 0.5, 10, 17)
            tag = f"— PLANT seed {v} —"
        self.cursor = self.tree.root
        self.path_uids = self.path_to_cursor()
        self.oracle.insert(0, tag)
        del self.oracle[4:]
        self.mission = {"type": self.phase, "value": self.seed_value}
        self.time_total = base
        self.time_left = base

    def hint_text(self):
        if self.phase == "commune":
            return "Follow the oracle's comparisons to reach the hidden seed"
        return "Guide the seed: lesser lean LEFT · greater lean RIGHT"

    def choose_side(self, side):
        cur = self.cursor
        pos = self.pos_cache[cur.uid]
        less = self.seed_value < cur.value
        side_name = "LEFT" if side == "L" else "RIGHT"
        if (side == "L") != less:
            word = "<" if less else ">"
            msg = f"{self.seed_value} {word} {cur.value}: lesser seeds lean LEFT" if less else \
                  f"{self.seed_value} {word} {cur.value}: greater seeds lean RIGHT"
            self.penalty(msg, (pos[0], pos[1] - 56))
            return
        child = cur.left if side == "L" else cur.right
        self.oracle.insert(0, f"{self.seed_value} {'<' if less else '>'} {cur.value} · go {side_name}")
        del self.oracle[4:]
        if child is not None:
            self.cursor = child
            self.path_uids = self.path_to_cursor()
            self.app.sfx.play("pop", 0.5)
            if self.phase == "commune" and child.value == self.seed_value:
                depth = self.depth_cache[child.uid]
                cpos = self.pos_cache[child.uid]
                self.success(cpos, 140, extra=depth * 15)
        elif self.phase == "plant":
            inserted, path = self.tree.insert_path(self.seed_value)
            new_node = path[-1]
            self.grow_uid = new_node.uid
            self.scales[new_node.uid] = 0.02
            self.refresh_layout()
            depth = self.depth_cache[new_node.uid]
            npos = self.pos_cache[new_node.uid]
            self.success(npos, 120, extra=depth * 15)
            self.app.sfx.play("grow")
        else:
            self.penalty("The seed does not rest here", (pos[0], pos[1] - 56))

    def success(self, pos, base_pts, extra=0):
        self.hits += 1
        mult = min(self.combo, 5)
        pts = (base_pts + extra + int(self.time_left * 10)) * mult
        self.score += pts
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        self.missions_cleared += 1
        self.done_in_level += 1
        self.floats.spawn((pos[0], pos[1] - 42), f"+{pts}", GOLD_HI, 24)
        self.particles.spawn(pos, GOLD, count=22, speed=(50, 220), life=(0.4, 1.0), gravity=-30)
        self.particles.spawn(pos, LEAF_GREEN, count=12, speed=(30, 140), life=(0.5, 1.1), gravity=-20)
        self.app.sfx.play("coin")
        self.flash = LEAF_GREEN
        self.flash_t = 0.25
        self.mission = None
        if self.done_in_level >= self.quota:
            self.level_up()
        else:
            self.next_mission_t = 0.9

    def penalty(self, msg, pos):
        self.misses += 1
        self.combo = 1
        self.lives -= 1
        self.shake = 13
        self.flash = EMBER
        self.flash_t = 0.35
        self.floats.spawn(pos, msg, RUST, 18, life=1.6)
        self.app.sfx.play("bad")
        if self.lives <= 0:
            self.state = "over"
            AncientGroveScene.best["score"] = max(AncientGroveScene.best["score"], self.score)
            self.app.sfx.play("lose")

    def level_up(self):
        self.level += 1
        self.done_in_level = 0
        self.quota = 3 + self.level
        if self.lives < self.max_lives:
            self.lives += 1
        if len(self.tree.inorder()) < 15:
            _, path = self.tree.insert_path(self.unique_seed())
            self.grow_uid = path[-1].uid
            self.scales[path[-1].uid] = 0.02
        self.refresh_layout()
        self.banner_text = f"THE GROVE FLOURISHES · SECTOR {self.level}"
        self.banner_t = 2.2
        self.next_mission_t = 2.3
        self.app.sfx.play("levelup")

    def build_zones(self, mouse):
        zones = []
        active = self.state == "play" and not self.paused and self.mission is not None
        if not active:
            self.zones = zones
            self.hover_zone = None
            return
        if self.cursor is None:
            zones.append({"kind": "rootspot", "x": TREE_CX, "y": ROOT_Y})
        else:
            cpos = self.pos_cache[self.cursor.uid]
            for side, dx in (("L", -74), ("R", 74)):
                child = self.cursor.left if side == "L" else self.cursor.right
                if child is None:
                    zones.append({"kind": "ghost", "side": side, "x": cpos[0] + dx, "y": cpos[1] + 62})
            for child, side in ((self.cursor.left, "L"), (self.cursor.right, "R")):
                if child is not None and child.uid in self.pos_cache:
                    zones.append({"kind": "orb", "side": side, "uid": child.uid,
                                  "x": self.pos_cache[child.uid][0], "y": self.pos_cache[child.uid][1]})
        self.zones = zones
        self.hover_zone = None
        mx, my = mouse
        for i, z in enumerate(zones):
            r = 30 if z["kind"] != "orb" else 34
            if (mx - z["x"]) ** 2 + (my - z["y"]) ** 2 <= r * r:
                self.hover_zone = i
                break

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
                    self.app.replace_with(AncientGroveScene)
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
            if self.cursor is not None and self.cursor is not self.tree.root:
                if self.return_btn.handle_down(event):
                    self.cursor = self.tree.root
                    self.path_uids = self.path_to_cursor()
                    self.app.sfx.play("pop", 0.5)
                    return
            if self.cursor is None:
                inserted, _ = self.tree.insert_path(self.seed_value)
                self.refresh_layout()
                self.success((TREE_CX, ROOT_Y), 120)
                return
            for z in self.zones:
                r = 30 if z["kind"] != "orb" else 34
                if (mx - z["x"]) ** 2 + (my - z["y"]) ** 2 <= r * r:
                    if z["kind"] == "ghost":
                        self.choose_side(z["side"])
                    else:
                        self.choose_side(z["side"])
                    return

    def update(self, dt):
        super().update(dt)
        mouse = pygame.mouse.get_pos()
        self.retry_btn.update(mouse, dt)
        self.hub_btn.update(mouse, dt)
        self.resume_btn.update(mouse, dt)
        self.pause_hub_btn.update(mouse, dt)
        self.build_zones(mouse)
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 38)
        if self.flash_t > 0:
            self.flash_t -= dt
        if self.banner_t > 0:
            self.banner_t -= dt
        self.particles.update(dt)
        self.floats.update(dt)
        for uid, s in list(self.scales.items()):
            self.scales[uid] = min(1.0, s + dt * 4.5)
        if random.random() < dt * 2.4:
            fx = random.uniform(360, 920)
            fy = random.uniform(560, 780)
            col = mix(LEAF_GREEN, GOLD, random.random())
            self.particles.spawn((fx, fy), col, count=1, speed=(6, 26), life=(2.5, 5),
                                 size=(1.5, 3), gravity=-14, drag=0.99)
        active = self.state == "play" and not self.paused
        if active:
            if self.mission is not None:
                self.time_left -= dt
                if self.time_left <= 0:
                    self.misses += 1
                    self.combo = 1
                    self.lives -= 1
                    self.flash = EMBER
                    self.flash_t = 0.4
                    self.floats.spawn((TREE_CX, 240), "THE SEED FADED", RUST, 24)
                    self.app.sfx.play("bad")
                    self.mission = None
                    if self.lives <= 0:
                        self.state = "over"
                        AncientGroveScene.best["score"] = max(
                            AncientGroveScene.best["score"], self.score)
                        self.app.sfx.play("lose")
                    else:
                        self.next_mission_t = 0.9
            elif self.next_mission_t > 0:
                self.next_mission_t -= dt
                if self.next_mission_t <= 0:
                    self.new_mission()

    def leaf_points(self, cx, cy, s):
        raw = [(0, -s), (0.62 * s, -0.25 * s), (0, s), (-0.62 * s, -0.25 * s)]
        ca, sa = math.cos(-0.6), math.sin(-0.6)
        return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in raw]

    def draw_background(self, surface):
        vgradient(surface, surface.get_rect(), (7, 18, 11), (17, 30, 16))
        for i in range(6):
            gx = 200 + i * 180 + math.sin(self.age * 0.3 + i) * 40
            draw_glow(surface, (int(gx), 90 + (i % 3) * 60), 150, (30, 70, 40), 40)
        pygame.draw.line(surface, (36, 52, 36), (0, 720), (W, 720), 1)
        pygame.draw.line(surface, (28, 42, 30), (0, 756), (W, 756), 1)
        ground = pygame.Rect(0, 756, W, H - 756)
        pygame.draw.rect(surface, (14, 22, 14), ground)
        for gx in range(0, W, 46):
            h = 10 + (gx * 7919 % 23)
            pygame.draw.line(surface, (24, 38, 24), (gx, H), (gx + 8, H - h), 2)

    def draw_hud(self, surface):
        title_f = FONTS.get("serif", 26, True)
        tw = title_f.size("THE ANCIENT GROVE")[0]
        draw_text(surface, "THE ANCIENT GROVE", title_f, GOLD, (W // 2, 30), "center",
                  shadow=(10, 14, 8))
        pygame.draw.line(surface, GOLD, (W // 2 - tw / 2 - 90, 38), (W // 2 - tw / 2 - 20, 38), 1)
        pygame.draw.line(surface, GOLD, (W // 2 + tw / 2 + 20, 38), (W // 2 + tw / 2 + 90, 38), 1)
        chip = pygame.Rect(24, 14, 214, 58)
        pygame.draw.rect(surface, PARCH, chip, border_radius=10)
        pygame.draw.rect(surface, PARCH_BORDER, chip, 2, border_radius=10)
        draw_text(surface, "SCORE", self.f_label, DIM_TXT, (chip.x + 14, chip.y + 9), "topleft")
        draw_text(surface, f"{self.score:06d}", FONTS.get("serif", 26, True), GOLD_HI,
                  (chip.x + 14, chip.y + 24), "topleft")
        lvl_chip = pygame.Rect(250, 14, 108, 58)
        pygame.draw.rect(surface, PARCH, lvl_chip, border_radius=10)
        pygame.draw.rect(surface, PARCH_BORDER, lvl_chip, 2, border_radius=10)
        draw_text(surface, "SECTOR", self.f_label, DIM_TXT, (lvl_chip.centerx, lvl_chip.y + 9), "midtop")
        draw_text(surface, str(self.level), FONTS.get("serif", 24, True), CREAM,
                  (lvl_chip.centerx, lvl_chip.centery + 8), "center")
        pip_w = 14
        for q in range(self.quota):
            r = pygame.Rect(250 + q * (pip_w + 5), 80, pip_w, 5)
            filled = q < self.done_in_level
            pygame.draw.rect(surface, GOLD if filled else (60, 56, 40), r, border_radius=2)
        hx = W - 30
        for i in range(self.max_lives):
            cxp = hx - i * 34
            filled = i < self.lives
            col = LEAF_GREEN if filled else (52, 62, 46)
            if filled:
                draw_glow(surface, (cxp, 42), 18, LEAF_GREEN, 55)
            pts = [(round(x), round(y)) for x, y in self.leaf_points(cxp, 42, 11)]
            pygame.draw.polygon(surface, col, pts)
        combo_f = FONTS.get("serif", 22 + int(4 * abs(math.sin(self.age * 6))), True)
        if self.combo > 1:
            draw_text(surface, f"COMBO ×{min(self.combo, 5)}", combo_f, GOLD,
                      (W - 40, 92), "topright", shadow=(20, 16, 6))

    def draw_panels(self, surface):
        left = pygame.Rect(36, 110, 320, 400)
        right = pygame.Rect(924, 110, 320, 470)
        for rect in (left, right):
            pygame.draw.rect(surface, PARCH, rect, border_radius=14)
            inner = rect.inflate(-12, -12)
            pygame.draw.rect(surface, (44, 37, 26), inner, border_radius=10)
            pygame.draw.rect(surface, PARCH_BORDER, rect, 2, border_radius=14)
        draw_text(surface, "SEED OF THE CYCLE", self.f_head, GOLD,
                  (left.centerx, left.y + 18), "midtop")
        pygame.draw.line(surface, PARCH_BORDER, (left.x + 30, left.y + 48),
                         (left.right - 30, left.y + 48), 1)
        scx, scy = left.centerx, left.y + 128
        pulse = 0.5 + 0.5 * math.sin(self.age * 2.4)
        draw_glow(surface, (scx, scy), 74 + pulse * 12, GOLD, 70)
        pygame.draw.circle(surface, (30, 24, 14), (scx, scy), 52)
        pygame.draw.circle(surface, GOLD, (scx, scy), 52, 2)
        if self.mission is not None:
            draw_text(surface, str(self.seed_value), self.f_seed, GOLD_HI, (scx, scy), "center")
        else:
            draw_text(surface, "· · ·", self.f_seed, DIM_TXT, (scx, scy), "center")
        phase_col = LEAF_GREEN if self.phase == "plant" else GOLD
        phase_txt = "PHASE · PLANTING" if self.phase == "plant" else "PHASE · SEEKING"
        draw_text(surface, phase_txt, self.f_hud, phase_col, (left.centerx, scy + 84), "center")
        frac = clamp(self.time_left / self.time_total, 0, 1) if self.mission else 0
        bar = pygame.Rect(left.x + 24, left.bottom - 116, left.w - 48, 9)
        pygame.draw.rect(surface, (32, 27, 18), bar, border_radius=4)
        col = mix(EMBER, LEAF_GREEN, frac)
        pygame.draw.rect(surface, col, (bar.x, bar.y, int(bar.w * frac), bar.h), border_radius=4)
        oy = left.bottom - 88
        for i, line in enumerate(self.oracle[:4]):
            a = 255 - i * 55
            f = self.f_oracle
            txt = f.render(line, True, mix(DIM_TXT, CREAM, max(0, 1 - i * 0.3)))
            txt.set_alpha(a)
            surface.blit(txt, (left.x + 22, oy + i * 22))
        draw_text(surface, "GROVE RECORD", self.f_head, GOLD, (right.centerx, right.y + 18), "midtop")
        pygame.draw.line(surface, PARCH_BORDER, (right.x + 30, right.y + 48),
                         (right.right - 30, right.y + 48), 1)
        stats = [
            ("HEIGHT", str(self.tree.height())),
            ("SEEDS", str(len(self.tree.inorder()))),
            ("LEAST", str(self.tree.min_value() or "-")),
            ("GREATEST", str(self.tree.max_value() or "-")),
        ]
        for idx, (label, value) in enumerate(stats):
            col_i = idx % 2
            row_i = idx // 2
            cell = pygame.Rect(right.x + 18 + col_i * 146, right.y + 62 + row_i * 84, 138, 76)
            pygame.draw.rect(surface, (44, 37, 26), cell, border_radius=8)
            pygame.draw.rect(surface, PARCH_HI, cell, 1, border_radius=8)
            draw_text(surface, label, self.f_label, DIM_TXT, (cell.centerx, cell.y + 12), "midtop")
            draw_text(surface, value, self.f_stat, GOLD_HI, (cell.centerx, cell.centery + 10), "center")
        ess_y = right.y + 250
        draw_text(surface, "ESSENCE ORDER (in-order)", self.f_small, LEAF_GREEN,
                  (right.centerx, ess_y), "midtop")
        vals = self.tree.inorder()
        per_row = 5
        cw = 52
        for i, v in enumerate(vals):
            row, colm = divmod(i, per_row)
            crect = pygame.Rect(0, 0, cw, 30)
            crect.midtop = (right.x + 18 + cw / 2 + colm * (cw + 4), ess_y + 24 + row * 38)
            pygame.draw.rect(surface, (34, 28, 18), crect, border_radius=15)
            pygame.draw.rect(surface, BARK, crect, 1, border_radius=15)
            draw_text(surface, str(v), self.f_small, CREAM, crect.center, "center")
        note = "sorted ascending = valid grove"
        draw_text(surface, note, self.f_small, DIM_TXT, (right.centerx, right.bottom - 18), "midbottom")

    def dashed_circle(self, surface, color, center, radius, segments=10, width=2):
        for i in range(segments):
            a0 = i * math.tau / segments
            a1 = a0 + math.tau / segments * 0.55
            p0 = (center[0] + radius * math.cos(a0), center[1] + radius * math.sin(a0))
            p1 = (center[0] + radius * math.cos(a1), center[1] + radius * math.sin(a1))
            pygame.draw.line(surface, color, p0, p1, width)

    def draw_tree(self, surface):
        path = self.path_uids
        for puid, cuid in self.edges:
            px, py = self.pos_cache[puid]
            cxp, cyp = self.pos_cache[cuid]
            ctrl = ((px + cxp) / 2, (py + cyp) / 2 + 22)
            lit = puid in path and cuid in path
            col = GOLD if lit else BARK
            width = 4 if lit else 3
            prev = (px, py)
            for s in range(1, 13):
                t = s / 12
                mt = 1 - t
                bx = mt * mt * px + 2 * mt * t * ctrl[0] + t * t * cxp
                by = mt * mt * py + 2 * mt * t * ctrl[1] + t * t * cyp
                pygame.draw.line(surface, col, prev, (bx, by), width)
                prev = (bx, by)
        hover = self.zones[self.hover_zone] if self.hover_zone is not None else None
        for node in self.tree.inorder_nodes():
            x, y = self.pos_cache[node.uid]
            s = self.scales.get(node.uid, 1.0)
            if s >= 1.0:
                self.scales[node.uid] = 1.0
            r = (26 if node is self.tree.root else 21) * s
            if r < 2:
                continue
            on_path = node.uid in path
            glow_col = GOLD if on_path else (60, 110, 60)
            draw_glow(surface, (int(x), int(y)), r * 2.6, glow_col, 55 if on_path else 30)
            fill = mix((24, 44, 26), (44, 82, 44), 0.5 if on_path else 0.0)
            pygame.draw.circle(surface, fill, (int(x), int(y)), int(r))
            border = GOLD_HI if on_path else (104, 146, 78)
            pygame.draw.circle(surface, border, (int(x), int(y)), int(r), 2)
            draw_text(surface, str(node.value), FONTS.get("serif", int(18 * s), True), CREAM,
                      (x, y), "center")
            if node is self.cursor and self.mission is not None:
                ring_r = r + 9 + math.sin(self.age * 5) * 2.5
                arc_rect = pygame.Rect(0, 0, int(ring_r * 2), int(ring_r * 2))
                arc_rect.center = (int(x), int(y))
                start = math.radians((self.age * 140) % 360)
                pygame.draw.arc(surface, GOLD_HI, arc_rect, start, start + 2.1, 3)
                pygame.draw.arc(surface, GOLD, arc_rect, start + math.pi, start + math.pi + 2.1, 3)
        if self.mission is not None:
            for z in self.zones:
                if z["kind"] == "orb":
                    continue
                pulse = 0.5 + 0.5 * math.sin(self.age * 4)
                colr = GOLD if z["kind"] == "rootspot" else mix(BARK, LEAF_GREEN, pulse)
                hovered = hover is not None and hover is z
                if hovered:
                    colr = GOLD_HI
                    draw_glow(surface, (int(z["x"]), int(z["y"])), 40, GOLD_HI, 90)
                self.dashed_circle(surface, colr, (z["x"], z["y"]), 22)
                qf = FONTS.get("serif", 20, True)
                qt = qf.render("?", True, colr)
                qt.set_alpha(int(140 + pulse * 115))
                surface.blit(qt, qt.get_rect(center=(int(z["x"]), int(z["y"]))))

    def draw_footer(self, surface):
        if self.state == "play" and self.mission is not None and self.banner_t <= 0:
            draw_text(surface, "// " + self.hint_text(), self.f_hint, DIM_TXT,
                      (TREE_CX, 762), "center")
            esc = "ESC REST"
            draw_text(surface, esc, self.f_small, (90, 104, 84), (W - 18, H - 14), "bottomright")

    def draw_banner(self, surface):
        if self.banner_t <= 0 or self.banner_text is None:
            return
        t = clamp(min((2.2 - self.banner_t) / 0.25, self.banner_t / 0.3, 1.0), 0, 1)
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(110 * t)))
        surface.blit(veil, (0, 0))
        box = pygame.Rect(W // 2 - 330, 330, 660, 108)
        bs = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(bs, (*PARCH, int(235 * t)), bs.get_rect(), border_radius=12)
        pygame.draw.rect(bs, (*GOLD, int(235 * t)), bs.get_rect(), 2, border_radius=12)
        surface.blit(bs, box.topleft)
        small = FONTS.get("sans", 14).render("// THE GROVE ANSWERS //", True, (*LEAF_GREEN, int(255 * t)))
        surface.blit(small, small.get_rect(center=(box.centerx, box.y + 26)))
        main = FONTS.get("serif", 30, True).render(self.banner_text, True, (*CREAM, int(255 * t)))
        mr = main.get_rect(center=(box.centerx, box.centery + 12))
        surface.blit(main, mr)

    def draw_intro(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((4, 10, 6, 215))
        surface.blit(veil, (0, 0))
        m = 26
        for (cx, cy), dx, dy in [((m, m), 1, 1), ((W - m, m), -1, 1), ((m, H - m), 1, -1),
                                 ((W - m, H - m), -1, -1)]:
            pygame.draw.line(surface, GOLD, (cx, cy), (cx + 34 * dx, cy), 2)
            pygame.draw.line(surface, GOLD, (cx, cy), (cx, cy + 34 * dy), 2)
        draw_text(surface, "ANCIENT GROVE", self.f_title, GOLD, (W // 2, 190), "center",
                  shadow=(20, 16, 6))
        draw_text(surface, "// BINARY SEARCH TREE SANCTUARY //", self.f_sub, LEAF_GREEN,
                  (W // 2, 256), "center")
        lines = [
            ("PLANT", LEAF_GREEN, "guide each falling seed: lesser lean LEFT, greater lean RIGHT"),
            ("SEEK", GOLD, "follow the oracle's comparisons to find hidden seeds"),
            ("LAW", CREAM, "every node keeps LEFT < PARENT < RIGHT — never break it"),
        ]
        yy = 380
        for word, col, desc in lines:
            draw_text(surface, f"✦ {word}", FONTS.get("serif", 22, True), col,
                      (W // 2 - 300, yy), "midleft")
            draw_text(surface, desc, self.f_hint, DIM_TXT, (W // 2 - 190, yy), "midleft")
            yy += 52
        draw_text(surface, "VITALITY IS FINITE · THE ORACLE REMEMBERS EVERY COMPARISON",
                  self.f_hint, DIM_TXT, (W // 2, yy + 10), "center")
        if (self.age * 1.3) % 1.4 < 0.9:
            draw_text(surface, "CLICK TO ENTER THE GROVE_", FONTS.get("serif", 22, True),
                      LEAF_GREEN, (W // 2, 620), "center")

    def draw_pause(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((4, 10, 6, 185))
        surface.blit(veil, (0, 0))
        draw_text(surface, "RESTING...", FONTS.get("serif", 44, True), GOLD, (W // 2, 340), "center")
        self.resume_btn.draw(surface)
        self.pause_hub_btn.draw(surface)

    def draw_gameover(self, surface):
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((12, 6, 4, 222))
        surface.blit(veil, (0, 0))
        draw_text(surface, "THE GROVE WITHERS", self.f_over, RUST, (W // 2, 230), "center",
                  shadow=(30, 10, 6))
        acc = 100 * self.hits // max(1, self.hits + self.misses)
        stats = [
            ("FINAL SCORE", f"{self.score:06d}", GOLD_HI),
            ("SECTOR REACHED", str(self.level), GOLD),
            ("SEEDS GUIDED", str(self.missions_cleared), LEAF_GREEN),
            ("MAX COMBO", f"x{min(self.max_combo, 5)}", CREAM),
            ("ACCURACY", f"{acc}%", DIM_TXT),
        ]
        yy = 330
        for label, val, col in stats:
            draw_text(surface, label, self.f_hud, DIM_TXT, (W // 2 - 210, yy), "midleft")
            draw_text(surface, val, FONTS.get("serif", 26, True), col, (W // 2 + 210, yy), "midright")
            yy += 48
        best = AncientGroveScene.best["score"]
        if best > 0:
            mark = "NEW BEST!" if self.score >= best and self.score > 0 else f"BEST {best:06d}"
            draw_text(surface, mark, self.f_sub, LEAF_GREEN if mark.startswith("NEW") else DIM_TXT,
                      (W // 2, yy + 6), "center")
        self.retry_btn.draw(surface)
        self.hub_btn.draw(surface)

    def draw(self, surface):
        shaking = self.shake > 0.5
        target = self.canvas if shaking else surface
        self.draw_background(target)
        self.draw_hud(target)
        self.draw_tree(target)
        self.draw_panels(target)
        if (self.state == "play" and self.mission is not None and self.banner_t <= 0
                and self.cursor is not None and self.cursor is not self.tree.root):
            self.return_btn.visible = True
            self.return_btn.draw(target)
        else:
            self.return_btn.visible = False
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
