import math
import random

import pygame

from core.ui import FONTS, Particles, draw_text
from game import theme
from game import fx
from game.config import H, ROOM_META, W
from game.save import clear_save, has_save, load_progress, store_progress
from scenes.base import Scene, star_field


class TitleScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.stars = star_field(70, W, H, seed=3)
        self.parts = Particles()
        self.t = 0.0
        self.show_help = False
        cx = W // 2
        self.btn_continue = theme.ThemedButton((795, 480, 350, 56),
                                               "CONTINUE RUN", accent=theme.CYAN,
                                               size=21)
        self.btn_new = theme.ThemedButton((795, 548, 350, 56), "NEW GAME",
                                          accent=theme.MAGENTA, size=21)
        self.btn_help = theme.ThemedButton((795, 616, 350, 48),
                                            "HOW TO PLAY", accent=theme.VIOLET,
                                            size=16)
        self.help_close = theme.ThemedButton((W // 2 - 110, H - 92, 220, 50),
                                             "BACK", accent=theme.CYAN,
                                             text_color=theme.INK, size=17)

    def enter(self):
        self.btn_continue.visible = has_save()
        self.saved_progress = load_progress() if self.btn_continue.visible else {"completed": {}}

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.show_help:
                self.show_help = False
            else:
                self.app.running = False
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.show_help:
                if self.help_close.rect.collidepoint(event.pos):
                    self.show_help = False
                    self.app.sfx.click()
                return
            if self.btn_continue.visible and self.btn_continue.rect.collidepoint(event.pos):
                self.app.sfx.click()
                from scenes.explore import ExploreScene
                self.app.replace_with(lambda a: ExploreScene(a, load_progress()))
            elif self.btn_new.rect.collidepoint(event.pos):
                self.app.sfx.click()
                if has_save():
                    clear_save()
                from scenes.explore import ExploreScene
                self.app.replace_with(lambda a: ExploreScene(a, load_progress()))
            elif self.btn_help.rect.collidepoint(event.pos):
                self.app.sfx.hover()
                self.show_help = True

    def update(self, dt):
        self.t += dt
        if random.random() < dt * 8:
            meta = random.choice(list(ROOM_META.values()))
            self.parts.spawn((random.uniform(60, W - 60), H + 10), meta["accent"],
                             count=2, speed=(10, 26), life=(2.5, 4.5),
                             size=(1.4, 2.6), gravity=2, angle=-math.pi / 2,
                             spread=0.5)
        self.parts.update(dt)
        for b in (self.btn_continue, self.btn_new, self.btn_help):
            b.update(self.app.mouse_pos(), dt)

    def draw(self, surface):
        theme.background(surface, self.t, theme.CYAN)
        accents = [ROOM_META[k]["accent"] for k in
                   ("stack", "queue", "list", "bst", "graph")]
        theme.command_core(surface, (616, 322), 92, self.t, accents)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.rect(shade, (4, 8, 18, 78), (0, 0, 620, H))
        surface.blit(shade, (0, 0))
        self.parts.draw(surface)
        draw_text(surface, "DS / DUNGEON", FONTS.get("mono", 13, True),
                  theme.CYAN_SOFT, (78, 54))
        draw_text(surface, "LOCAL ADVENTURE  //  RUN 01", FONTS.get("mono", 12),
                  theme.MUTED, (W - 78, 54), "topright")
        theme.logo_text(surface, "DS DUNGEON", (318, 202), 78, theme.CYAN)
        draw_text(surface, "WALK IN. THINK FAST. MASTER THE STRUCTURE.",
                  FONTS.get("sans", 17, True), theme.INK, (318, 278), "center")
        draw_text(surface, "A tactile data structures adventure", FONTS.get("sans", 18),
                  theme.MUTED, (318, 314), "center")
        theme.divider(surface, 318, 346, 470, theme.CYAN)
        cards = [("01", "STACK", "LIFO", "stack"),
                 ("02", "QUEUE", "FIFO", "queue"),
                 ("03", "LINKED", "NEXT", "list"),
                 ("04", "TREE", "ORDER", "bst"),
                 ("05", "GRAPH", "ROUTE", "graph")]
        for i, (number, title, sub, key) in enumerate(cards):
            x = 70 + i * 98
            r = pygame.Rect(x, 386, 82, 76)
            theme.glass_panel(surface, r, ROOM_META[key]["accent"], alpha=190,
                              radius=10, gems=False)
            draw_text(surface, number, FONTS.get("mono", 10), theme.MUTED,
                      (r.x + 10, r.y + 9))
            theme.structure_icon(surface, (r.centerx, r.y + 38), key,
                                 ROOM_META[key]["accent2"], 0.55)
            draw_text(surface, title, FONTS.get("mono", 10, True),
                      ROOM_META[key]["accent2"], (r.centerx, r.y + 61), "center")
            draw_text(surface, sub, FONTS.get("mono", 9), theme.MUTED,
                      (r.centerx, r.bottom - 5), "center")
        card = pygame.Rect(710, 138, 480, 536)
        theme.glass_panel(surface, card, theme.MAGENTA, alpha=242, radius=22)
        draw_text(surface, "YOUR NEXT RUN", FONTS.get("mono", 12, True),
                  theme.MAGENTA, (card.x + 34, card.y + 30))
        draw_text(surface, "ENTER THE DUNGEON", FONTS.get("sans", 30, True),
                  theme.INK, (card.x + 34, card.y + 62))
        draw_text(surface, "Explore a living dungeon where every room is a", FONTS.get("sans", 14),
                  theme.MUTED, (card.x + 34, card.y + 116))
        draw_text(surface, "physical data-structure puzzle.", FONTS.get("sans", 14),
                  theme.MUTED, (card.x + 34, card.y + 138))
        completed = len(self.saved_progress.get("completed", {}))
        draw_text(surface, f"CHAMBERS CLEARED     {completed} / 5", FONTS.get("mono", 12, True),
                  theme.CYAN_SOFT, (card.x + 34, card.y + 192))
        theme.progress_bar(surface, pygame.Rect(card.x + 34, card.y + 218, 410, 8),
                           completed / 5, theme.CYAN)
        theme.section_label(surface, "RUN PATH", (card.x + 34, card.y + 254),
                             theme.CYAN_SOFT)
        theme.route_preview(surface, pygame.Rect(card.x + 34, card.y + 270, 410, 58),
                            ["stack", "queue", "list", "bst", "graph"],
                            ROOM_META, self.t, min(4, completed))
        if not self.show_help:
            if self.btn_continue.visible:
                self.btn_continue.draw(surface)
            self.btn_new.draw(surface)
            self.btn_help.draw(surface)
            draw_text(surface,
                      "Android-ready controls  ·  keyboard WASD/E also supported",
                      FONTS.get("mono", 13), theme.MUTED,
                      (W // 2, H - 34), "center")
        else:
            self._draw_help(surface)

    def _draw_help(self, surface):
        r = pygame.Rect(W // 2 - 420, 340, 840, 400)
        theme.glass_panel(surface, r, theme.MAGENTA, alpha=240, radius=18)
        draw_text(surface, "HOW TO PLAY", FONTS.get("sans", 26, True), theme.MAGENTA,
                  (r.centerx, r.y + 34), "center")
        lines = [
            "Explore the dungeon with the joystick (or WASD / arrows).",
            "Walk into a glowing portal and press E / tap it to enter.",
            "Each chamber teaches one structure through real operations.",
            "Follow the mission checklist - wrong moves cost HP.",
            "Press H / WHY inside a chamber for a clear concept brief.",
            "Clear all five chambers to break the seal on the Null Core.",
            "Progress saves automatically after every chamber.",
        ]
        y = r.y + 78
        for ln in lines:
            draw_text(surface, ln, FONTS.get("sans", 17), theme.INK, (r.centerx, y), "center")
            y += 40
        self.help_close.draw(surface)


class PauseScene(Scene):
    def __init__(self, app, explore):
        super().__init__(app)
        self.explore = explore
        cx = W // 2
        self.btn_resume = theme.ThemedButton((cx - 140, 316, 280, 52), "RESUME",
                                             accent=theme.CYAN,
                                             text_color=theme.INK, size=19)
        self.btn_title = theme.ThemedButton((cx - 140, 382, 280, 52),
                                             "SAVE & TITLE",
                                             accent=theme.MAGENTA, size=19)
        self.btn_reset = theme.ThemedButton((cx - 140, 448, 280, 46),
                                            "ERASE SAVE", accent=theme.MAGENTA,
                                            size=15)

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            store_progress(self.explore.progress)
            self.app.pop()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_resume.rect.collidepoint(event.pos):
                self.app.sfx.click()
                self.app.pop()
            elif self.btn_title.rect.collidepoint(event.pos):
                self.app.sfx.click()
                store_progress(self.explore.progress)
                self.app.pop()
                self.app.replace_with(TitleScene)
            elif self.btn_reset.rect.collidepoint(event.pos):
                self.app.sfx.bad()
                clear_save()
                self.explore.progress = load_progress()
                self.explore.hud = __import__("game.hud", fromlist=["Hud"]).Hud(
                    self.explore.world, lambda k: False)
                self.app.pop()

    def update(self, dt):
        mp = self.app.mouse_pos()
        for b in (self.btn_resume, self.btn_title, self.btn_reset):
            b.update(mp, dt)

    def draw(self, surface):
        self.explore.draw(surface)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((2, 5, 14, 210))
        surface.blit(shade, (0, 0))
        card = pygame.Rect(W // 2 - 220, 210, 440, 330)
        theme.glass_panel(surface, card, theme.CYAN, alpha=244, radius=20)
        draw_text(surface, "PAUSED", FONTS.get("sans", 42, True), theme.INK,
                  (W // 2, 252), "center")
        theme.divider(surface, W // 2, 292, 260, theme.CYAN)
        pr = self.explore.progress
        draw_text(surface,
                  f"LV {pr['level']}   ·   {len(pr['completed'])}/5 chambers cleared",
                  FONTS.get("mono", 16), theme.CYAN_SOFT, (W // 2, 310), "center")
        self.btn_resume.draw(surface)
        self.btn_title.draw(surface)
        self.btn_reset.draw(surface)
