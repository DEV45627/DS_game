import math
import random

import pygame

from core.ui import Button, FloatTexts, FONTS, Particles, draw_text
from game import theme
from scenes.base import Scene
from game.config import (
    BAD,
    COINS_PER_OP,
    DIM_TXT,
    GOOD,
    HP_LOSS_WRONG,
    INK,
    ROOM_META,
    W,
    H,
    XP_PER_OP,
    stars_for_mistakes,
)
from game.missions import gen_mission
from game.save import add_achievement, complete_room, grant_xp, store_progress


class ChallengeBase(Scene):
    kind = None
    lesson = {
        "title": "DATA STRUCTURE LAB",
        "rule": "Every operation must preserve the structure's rule.",
        "how": "Walk to the active beacon, then execute the operation.",
        "why": "Understanding the invariant lets you predict what the next operation can do.",
        "example": "Use H / WHY whenever you want the concept explained again.",
    }

    def __init__(self, app, explore, key):
        super().__init__(app)
        self.explore = explore
        self.key = key
        self.progress = explore.progress
        self.meta = ROOM_META[key]
        tier = 1 + len(self.progress["completed"])
        self.mission = gen_mission(key, seed=random.randrange(10 ** 9), tier=tier)
        self.steps = self.mission["steps"]
        self.idx = 0
        self.mistakes = 0
        self.done = False
        self.locked_out = False
        self.btn_restart = None
        self.shake = 0.0
        self.flash = None
        self.lesson_open = False
        self.parts = Particles()
        self.floats = FloatTexts()
        self.viz = pygame.Rect(40, 150, 760, 560)
        self.check_rect = pygame.Rect(830, 150, 410, 560)
        self.btn_back = theme.ThemedButton((W - 176, 22, 146, 42), "ABORT RUN",
                                           accent=theme.MAGENTA, size=14,
                                           radius=11)
        self.btn_lesson = theme.ThemedButton((W - 322, 73, 122, 25), "H / WHY",
                                             accent=theme.MAGENTA, size=10,
                                             radius=6)

    @property
    def step(self):
        return self.steps[self.idx] if self.idx < len(self.steps) else None

    def succeed_op(self, pos, note=None, coins=COINS_PER_OP):
        self.idx += 1
        xp = XP_PER_OP
        levels = grant_xp(self.progress, xp)
        self.progress["coins"] += coins
        self.app.sfx.good()
        self.floats.spawn(pos, f"+{xp} XP", GOOD, size=20, rise=52, life=0.9)
        self.parts.spawn(pos, GOOD, count=12, speed=(40, 160), life=(0.3, 0.7))
        if note:
            self.flash = (note, GOOD, 1.6)
        if levels:
            self.app.sfx.levelup()
            self.floats.spawn((W // 2, 300), f"LEVEL UP! LV {self.progress['level']}",
                              theme.AMBER, size=34, rise=70, life=1.6)
        if self.idx >= len(self.steps) and not self.done:
            self.complete_challenge(pos)

    def fail_op(self, pos, why):
        if self.locked_out:
            return
        self.mistakes += 1
        self.progress["hp"] = max(1, self.progress["hp"] - HP_LOSS_WRONG)
        self.shake = 1.0
        self.app.sfx.bad()
        self.floats.spawn(pos, f"-{HP_LOSS_WRONG} HP", BAD, size=22, rise=48, life=0.9)
        self.flash = (why, BAD, 1.6)
        if self.mistakes >= 3:
            self.locked_out = True
            self.bubble = None
            self.btn_restart = theme.ThemedButton(
                (W // 2 - 150, H // 2 + 76, 300, 50),
                "RESTART LEVEL", accent=theme.MAGENTA, size=17)
        if self.progress["hp"] <= 1 and "iron_will" not in self.progress["achievements"]:
            add_achievement(self.progress, "iron_will")

    def restart_room(self):
        self.progress["hp"] = self.progress["max_hp"]
        self.app.sfx.click()
        self.app.replace_with(lambda a: self.__class__(a, self.explore, self.key))

    def complete_challenge(self, pos):
        self.done = True
        stars = stars_for_mistakes(self.mistakes)
        rewards = complete_room(self.progress, self.key, self.mistakes)
        store_progress(self.progress)
        self.app.sfx.levelup()
        self.reward_panel = {
            "stars": stars,
            "rewards": rewards,
            "shown_at": pygame.time.get_ticks(),
        }
        self.btn_finish = theme.ThemedButton((W // 2 - 110, H // 2 + 128, 220, 50),
                                             "RETURN TO GRID", accent=theme.CYAN,
                                             text_color=theme.INK, size=16)
        self.parts.spawn(pos, theme.AMBER, count=60, speed=(60, 320), life=(0.6, 1.4),
                         gravity=220)
        store_progress(self.progress)

    def handle_common(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                from scenes.menu import PauseScene
                self.app.push(PauseScene(self.app, self.explore))
                return True
            if event.key in (pygame.K_h, pygame.K_i):
                self.lesson_open = not self.lesson_open
                self.app.sfx.click()
                return True
            if self.locked_out:
                if event.key == pygame.K_r:
                    self.restart_room()
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.locked_out:
                if self.btn_restart and self.btn_restart.rect.collidepoint(event.pos):
                    self.restart_room()
                return True
            if self.btn_lesson.rect.collidepoint(event.pos):
                self.lesson_open = not self.lesson_open
                self.app.sfx.click()
                return True
            if self.btn_back.rect.collidepoint(event.pos):
                self.app.sfx.click()
                store_progress(self.progress)
                from scenes.explore import ExploreScene
                self.app.replace_with(lambda a: ExploreScene(a, self.progress))
                return True
        if self.lesson_open:
            return True
        return False

    def update_common(self, dt):
        mp = self.app.mouse_pos()
        self.btn_back.update(mp, dt)
        self.btn_lesson.update(mp, dt)
        if self.btn_restart:
            self.btn_restart.update(mp, dt)
        if hasattr(self, "btn_finish"):
            self.btn_finish.update(mp, dt)
        self.parts.update(dt)
        self.floats.update(dt)
        self.shake = max(0.0, self.shake - dt * 3.2)
        if self.flash and self.flash[2] > 0:
            txt, col, ttl = self.flash
            self.flash = (txt, col, ttl - dt)

    def draw_chrome(self, surface, extra_hint=None):
        t = pygame.time.get_ticks() * 0.001
        head = pygame.Rect(24, 14, W - 48, 96)
        theme.glass_panel(surface, head, self.meta["accent"], alpha=238)
        pulse = 0.7 + 0.3 * math.sin(t * 2.2)
        gcol = tuple(int(c * (0.6 + 0.4 * pulse)) for c in self.meta["accent2"])
        theme.structure_icon(surface, (head.x + 52, head.centery), self.key,
                             gcol, 1)
        theme.divider(surface, head.x + 84, head.y + 20, 40, self.meta["accent"])
        draw_text(surface, f"SECTOR // {self.key.upper()}",
                  FONTS.get("mono", 10, True), theme.CYAN_SOFT,
                  (head.x + 108, head.y + 10))
        draw_text(surface, self.meta["name"], FONTS.get("sans", 25, True),
                  self.meta["accent2"], (head.x + 108, head.y + 28))
        draw_text(surface, self.meta["tip"], FONTS.get("sans", 13),
                  theme.MUTED, (head.x + 108, head.y + 65))
        total = max(1, len(self.steps))
        frac = self.idx / total
        pr = pygame.Rect(head.right - 320, head.y + 18, 250, 12)
        theme.progress_bar(surface, pr, frac, self.meta["accent"],
                           label=f"{self.idx}/{total}")
        hp = int(self.progress["hp"])
        mhp = int(self.progress["max_hp"])
        hcol = GOOD if hp > mhp * 0.3 else BAD
        hpr = pygame.Rect(head.right - 320, head.y + 42, 250, 10)
        theme.progress_bar(surface, hpr, hp / mhp, hcol,
                           label=f"HP {hp}")
        draw_text(surface, f"ERRORS {self.mistakes}/3", FONTS.get("mono", 12),
                  theme.MUTED, (head.right - 70, head.y + 64), "topright")
        self.btn_back.draw(surface)
        self.btn_lesson.draw(surface)
        if self.step and not self.done:
            card = pygame.Rect(W // 2 - 310, 118, 620, 50)
            theme.glass_panel(surface, card, self.meta["accent"], alpha=246,
                              radius=8, gems=False)
            chip = pygame.Rect(card.x + 12, card.y + 9, 92, 32)
            theme.glass_panel(surface, chip, self.meta["accent2"], alpha=242,
                              radius=6, gems=False)
            draw_text(surface, f"{self.idx + 1}/{total}", FONTS.get("mono", 15, True),
                      theme.INK, chip.center, "center")
            label = self.step.get("label", "")
            draw_text(surface, label, FONTS.get("sans", 21, True), INK,
                      (card.centerx + 46, card.centery), "center")
        if self.flash and self.flash[2] > 0:
            txt, col, ttl = self.flash
            alpha = min(230, int(ttl * 340))
            banner = pygame.Surface((560, 42), pygame.SRCALPHA)
            pygame.draw.polygon(banner, (*theme.tint(col, -90), alpha),
                                [(12, 0), (548, 0), (560, 12), (560, 30),
                                 (548, 42), (12, 42), (0, 30), (0, 12)])
            pygame.draw.polygon(banner, (*col, min(220, alpha)),
                                [(12, 1), (548, 1), (559, 12), (559, 30),
                                 (548, 41), (12, 41), (1, 30), (1, 12)], 2)
            surface.blit(banner, (W // 2 - 280, H - 68))
            draw_text(surface, txt, FONTS.get("sans", 17, True), INK,
                      (W // 2, H - 47), "center")
        if extra_hint:
            draw_text(surface, extra_hint, FONTS.get("sans", 14), theme.CYAN_SOFT,
                      (self.viz.centerx, self.viz.y + 10), "center")

    def draw_checklist(self, surface):
        r = self.check_rect.copy()
        theme.glass_panel(surface, r, self.meta["accent"], alpha=222)
        draw_text(surface, "// ACTIVE PROTOCOLS", FONTS.get("mono", 15, True),
                  theme.CYAN,
                  (r.x + 20, r.y + 16))
        theme.divider(surface, r.x + 110, r.y + 28, 130, self.meta["accent"])
        y = r.y + 52
        f_done = FONTS.get("sans", 15)
        for i, st in enumerate(self.steps):
            col = DIM_TXT
            mark = "-"
            font = f_done
            if i < self.idx or (self.done and i <= self.idx):
                col = theme.LIME
                mark = "[OK]"
            elif i == self.idx and not self.done:
                col = self.meta["accent2"]
                mark = ">>"
                font = FONTS.get("sans", 15, True)
            elif self.done:
                col = DIM_TXT
                mark = "-"
            label = st.get("label", "?")
            while font.size(label)[0] > r.w - 64:
                label = label[:-2] + "."
            mf = FONTS.get("mono", 12, True)
            surface.blit(mf.render(mark, True, col), (r.x + 18, y))
            draw_text(surface, label, font, col, (r.x + 58, y))
            if i == self.idx and not self.done:
                cursor = pygame.time.get_ticks() * 0.004 % 1.0
                a = int(120 * abs(math.sin(cursor * math.pi)))
                cur = pygame.Surface((r.w - 36, 26), pygame.SRCALPHA)
                cur.fill((*self.meta["accent"], a // 3))
                surface.blit(cur, (r.x + 18, y - 4))
            y += 34
        theme.divider(surface, r.centerx, r.bottom - 40, r.w - 60,
                      self.meta["accent"])
        theme.section_label(surface, "CORE RULE", (r.x + 20, r.bottom - 88),
                            theme.CYAN_SOFT)
        rule_font = FONTS.get("sans", 12)
        rule = self.lesson["rule"]
        rule_lines = self._wrap(rule, rule_font, r.w - 40)
        for line_i, line in enumerate(rule_lines[:2]):
            draw_text(surface, line, rule_font, theme.MUTED,
                      (r.x + 20, r.bottom - 68 + line_i * 16))

    @staticmethod
    def _wrap(text, font, width):
        lines = []
        current = ""
        for word in str(text).split():
            trial = f"{current} {word}".strip()
            if current and font.size(trial)[0] > width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        return lines

    def draw_lesson_overlay(self, surface):
        if not self.lesson_open:
            return
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((1, 4, 12, 210))
        surface.blit(shade, (0, 0))
        r = pygame.Rect(148, 146, 984, 526)
        theme.glass_panel(surface, r, theme.MAGENTA, alpha=250, radius=18)
        draw_text(surface, "CONCEPT BRIEF // STUDY MODE",
                  FONTS.get("mono", 12, True), theme.CYAN_SOFT,
                  (r.x + 32, r.y + 24))
        draw_text(surface, self.lesson["title"],
                  FONTS.get("sans", 31, True), theme.INK,
                  (r.x + 32, r.y + 48))
        theme.divider(surface, r.x + 32, r.y + 96, r.w - 64, theme.MAGENTA)
        sections = [
            ("CORE IDEA", self.lesson["rule"], theme.CYAN),
            ("WHAT YOU DO", self.lesson["how"], theme.LIME),
            ("WHY IT WORKS", self.lesson["why"], theme.MAGENTA),
            ("EXAMPLE", self.lesson["example"], theme.AMBER),
        ]
        y = r.y + 124
        body_font = FONTS.get("sans", 17)
        for heading, text, color in sections:
            theme.section_label(surface, heading, (r.x + 34, y), color)
            y += 23
            for line in self._wrap(text, body_font, r.w - 72):
                draw_text(surface, line, body_font, theme.INK,
                          (r.x + 34, y))
                y += 24
            y += 20
        draw_text(surface, "PRESS H OR I TO CLOSE", FONTS.get("mono", 11, True),
                  theme.CYAN_SOFT, (r.centerx, r.bottom - 26), "center")

    def draw_restart_overlay(self, surface):
        if not self.locked_out:
            return
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((1, 3, 11, 220))
        surface.blit(shade, (0, 0))
        r = pygame.Rect(290, 226, 700, 332)
        theme.glass_panel(surface, r, theme.MAGENTA, alpha=252, radius=18)
        draw_text(surface, "RUN TERMINATED", FONTS.get("sans", 34, True),
                  theme.MAGENTA, (r.centerx, r.y + 52), "center")
        theme.divider(surface, r.centerx, r.y + 86, 300, theme.MAGENTA)
        draw_text(surface, "3 INVALID ACTIONS", FONTS.get("mono", 17, True),
                  theme.AMBER, (r.centerx, r.y + 116), "center")
        draw_text(surface, "The protocol was broken too many times.",
                  FONTS.get("sans", 17), theme.INK, (r.centerx, r.y + 154), "center")
        draw_text(surface, "Restart this level and read the active rule before acting.",
                  FONTS.get("sans", 15), theme.MUTED,
                  (r.centerx, r.y + 184), "center")
        draw_text(surface, "HP restored for the new attempt", FONTS.get("mono", 12, True),
                  theme.LIME, (r.centerx, r.y + 218), "center")
        if self.btn_restart:
            self.btn_restart.draw(surface)
        draw_text(surface, "PRESS R TO RESTART", FONTS.get("mono", 11, True),
                  theme.CYAN_SOFT, (r.centerx, r.bottom - 18), "center")

    def draw_reward(self, surface):
        rp = getattr(self, "reward_panel", None)
        if not rp:
            return
        from game import fx
        age = (pygame.time.get_ticks() - rp["shown_at"]) / 1000.0
        ease = 1 - (1 - min(1.0, age * 2.2)) ** 3
        w_, h_ = 540, 400
        r = pygame.Rect(W // 2 - w_ // 2,
                        int(H // 2 - h_ // 2 + (1 - ease) * 70), w_, h_)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((6, 5, 12, 150))
        surface.blit(shade, (0, 0))
        theme.glass_panel(surface, r, theme.AMBER, alpha=246, radius=20)
        draw_text(surface, "SECTOR CLEARED", FONTS.get("sans", 29, True),
                  theme.AMBER, (r.centerx, r.y + 44), "center")
        theme.divider(surface, r.centerx, r.y + 74, 300, theme.AMBER)
        for i in range(3):
            on = i < rp["stars"]
            cx = r.centerx + (i - 1) * 74
            cy = r.y + 122
            rot = pygame.time.get_ticks() * (0.002 if on else 0.0006)
            col = theme.AMBER if on else (58, 74, 101)
            rr = 26 if on else 20
            s = pygame.Surface((rr * 3, rr * 3), pygame.SRCALPHA)
            fx.draw_shard(s, (rr * 1.5, rr * 1.5), rr, col, rot)
            if on:
                fx.add_glow(s, (rr * 1.5, rr * 1.5), rr, theme.AMBER, alpha=90)
            surface.blit(s, (cx - rr * 1.5, cy - rr * 1.5))
        rew = rp["rewards"]
        rows = [
            (f"+{rew['xp']} XP", GOOD),
            (f"+{rew['coins']} coins   ·   +{rew['gems']} gems", theme.AMBER),
        ]
        if rew["levels"]:
            rows.append((f"LEVEL UP x{rew['levels']} - fully restored!", theme.AMBER))
        if rew["unlocked"]:
            names = ", ".join(ROOM_META[k]["name"] for k in rew["unlocked"])
            rows.append((f"NEW: {names}", self.meta["accent2"]))
        for a in rew["achievements"]:
            rows.append((a, theme.AMBER))
        if self.key == "graph":
            rows.append(("The seal on THE NULL CORE shatters...", BAD))
        y = r.y + 178
        for txt, col in rows:
            draw_text(surface, txt, FONTS.get("sans", 17, True), col,
                      (r.centerx, y), "center")
            y += 34
        self.btn_finish.rect = pygame.Rect(r.centerx - 110, r.bottom - 64, 220, 48)
        self.btn_finish.draw(surface)
