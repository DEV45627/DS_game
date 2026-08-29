import math

import pygame

from core.ui import FONTS, draw_text
from game.config import (
    ROOM_META,
    TILE,
)
from game.world import WALL, WH, WW
from game.save import level_xp_needed
from game import theme


def build_minimap(world, unlocked_fn):
    scale = 2
    mini = pygame.Surface((WW * scale, WH * scale))
    mini.fill((4, 11, 24))
    for ty in range(WH):
        for tx in range(WW):
            if world.tiles[ty][tx] != WALL:
                shade = 22 + ((tx * 31 + ty * 17) % 18)
                pygame.draw.rect(mini, (shade, shade + 16, shade + 28),
                                 (tx * scale, ty * scale, scale, scale))
    for (tx, ty), key in world.portals.items():
        meta = ROOM_META[key]
        done = key == "boss" or not unlocked_fn(key)
        col = meta["accent"] if not done else (42, 68, 86)
        r = 3 if key != "boss" else 4
        pygame.draw.circle(mini, col,
                           (tx * scale + 1, ty * scale + 1), r)
    return mini


class Hud:
    def __init__(self, world, unlocked_fn):
        self.world = world
        self.mini = build_minimap(world, unlocked_fn)

    def draw_panel(self, surf, rect, alpha=170):
        theme.glass_panel(surf, rect, theme.CYAN, alpha=alpha, gems=False)

    def draw(self, surf, progress, player_pos, cam, view_w, view_h, hint=None, hint_accent=None):
        hp = max(0, int(progress["hp"]))
        mhp = max(1, int(progress["max_hp"]))
        status = pygame.Rect(22, 18, 382, 104)
        theme.glass_panel(surf, status, theme.CYAN, alpha=236, radius=16)
        theme.section_label(surf, "RUN STATUS", (status.x + 20, status.y + 14),
                            theme.CYAN_SOFT)
        level_box = pygame.Rect(status.x + 18, status.y + 38, 54, 48)
        pygame.draw.polygon(surf, (7, 24, 42), theme.chamfer_points(level_box, 8))
        pygame.draw.polygon(surf, theme.MAGENTA,
                            theme.chamfer_points(level_box, 8), 2)
        draw_text(surf, "LV", FONTS.get("mono", 10, True), theme.MUTED,
                  (level_box.centerx, level_box.y + 8), "center")
        draw_text(surf, progress["level"], FONTS.get("mono", 20, True),
                  theme.INK, (level_box.centerx, level_box.y + 29), "center")
        draw_text(surf, "VITALS", FONTS.get("mono", 10), theme.MUTED,
                  (status.x + 88, status.y + 38))
        hfrac = hp / mhp
        hcol = theme.LIME if hfrac > 0.5 else (theme.AMBER if hfrac > 0.25 else theme.MAGENTA)
        theme.progress_bar(surf, pygame.Rect(status.x + 88, status.y + 53, 270, 12),
                           hfrac, hcol, label=f"{hp} / {mhp} HP")
        need = level_xp_needed(progress["level"])
        xfrac = min(1.0, progress["xp"] / need)
        theme.progress_bar(surf, pygame.Rect(status.x + 88, status.y + 75, 270, 8),
                           xfrac, theme.MAGENTA)
        draw_text(surf, f"{progress['xp']} / {need} XP", FONTS.get("mono", 10),
                  theme.MUTED, (status.x + 88, status.y + 87))

        theme.stat_pill(surf, pygame.Rect(420, 28, 128, 56), "coins",
                        progress["coins"], theme.AMBER)
        theme.stat_pill(surf, pygame.Rect(560, 28, 128, 56), "gems",
                        progress["gems"], theme.MAGENTA)

        mini_rect = pygame.Rect(view_w - 246, 18, 224, 122)
        theme.glass_panel(surf, mini_rect, theme.MAGENTA, alpha=226, radius=16)
        theme.section_label(surf, "DUNGEON MAP", (mini_rect.x + 16, mini_rect.y + 12),
                            theme.MAGENTA)
        mscale = min(202 / self.mini.get_width(), 84 / self.mini.get_height())
        mw, mh = int(self.mini.get_width() * mscale), int(self.mini.get_height() * mscale)
        mimg = pygame.transform.smoothscale(self.mini, (mw, mh))
        ox = mini_rect.x + (mini_rect.w - mw) // 2
        oy = mini_rect.y + 31
        surf.blit(mimg, (ox, oy))
        px = ox + int(player_pos[0] / TILE / WW * mw)
        py = oy + int(player_pos[1] / TILE / WH * mh)
        pulse = 2 + int(abs(math.sin(pygame.time.get_ticks() * 0.006)) * 1.6)
        pygame.draw.circle(surf, theme.INK, (px, py), pulse + 2)
        pygame.draw.circle(surf, theme.MAGENTA, (px, py), pulse)

        if hint:
            f_hint = FONTS.get("sans", 16, True)
            tw = min(view_w - 80, f_hint.size(hint)[0] + 44)
            hrect = pygame.Rect(view_w // 2 - tw // 2, view_h - 68, tw, 42)
            acc = hint_accent or theme.CYAN
            theme.glass_panel(surf, hrect, acc, alpha=238, radius=12, gems=False)
            draw_text(surf, hint, f_hint, theme.INK, hrect.center, "center")
