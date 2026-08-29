import pygame

from core.ui import FONTS, draw_text
from game import theme
from game.config import DIM_TXT, H, INK, ROOM_META, W
from scenes.base import Scene


def start_challenge(app, explore, key):
    rooms = {
        "stack": ("scenes.challenges.stack_room", "StackRoom"),
        "queue": ("scenes.challenges.queue_room", "QueueRoom"),
        "list": ("scenes.challenges.advanced_rooms", "ListRoom"),
        "bst": ("scenes.challenges.advanced_rooms", "BSTRoom"),
        "graph": ("scenes.challenges.advanced_rooms", "GraphRoom"),
        "boss": ("scenes.challenges.advanced_rooms", "BossRoom"),
    }
    module_name, class_name = rooms[key]
    module = __import__(module_name, fromlist=[class_name])
    app.push(getattr(module, class_name)(app, explore, key))


class WorkshopScene(Scene):
    def __init__(self, app, explore, key):
        super().__init__(app)
        self.explore = explore
        self.key = key
        self.meta = ROOM_META[key]
        self.return_button = theme.ThemedButton((W // 2 - 130, 622, 260, 50),
                                                "RETURN TO DUNGEON",
                                                accent=self.meta["accent"], size=16)

    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._leave()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_e:
            self._leave()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.return_button.rect.collidepoint(event.pos):
                self._leave()

    def _leave(self):
        if self.app.sfx:
            self.app.sfx.click()
        from scenes.explore import ExploreScene
        self.app.replace_with(lambda a: ExploreScene(a, self.explore.progress))

    def update(self, dt):
        self.return_button.update(self.app.mouse_pos(), dt)

    def draw(self, surface):
        t = pygame.time.get_ticks() * 0.001
        theme.background(surface, t, self.meta["accent"])
        theme.command_core(surface, (W // 2, 300), 110, t,
                           [self.meta["accent"], self.meta["accent2"],
                            theme.CYAN, theme.MAGENTA])
        panel_rect = pygame.Rect(W // 2 - 330, 130, 660, 570)
        theme.glass_panel(surface, panel_rect, self.meta["accent"], alpha=244,
                          radius=22)
        theme.structure_icon(surface, (W // 2, 238), self.key,
                             self.meta["accent2"], 2)
        draw_text(surface, "// MODULE STATUS", FONTS.get("mono", 11, True),
                  theme.CYAN_SOFT, (W // 2, 312), "center")
        draw_text(surface, self.meta["name"], FONTS.get("sans", 36, True),
                  self.meta["accent2"], (W // 2, 342), "center")
        theme.divider(surface, W // 2, 378, 310, self.meta["accent"])
        draw_text(surface, "INTERACTION MODULE // OFFLINE", FONTS.get("sans", 20, True),
                  INK, (W // 2, 420), "center")
        draw_text(surface, "This sector is queued for the next dungeon build.",
                  FONTS.get("sans", 16), theme.MUTED, (W // 2, 458), "center")
        draw_text(surface, "The portal remains available while you explore.",
                  FONTS.get("sans", 16), theme.MUTED, (W // 2, 484), "center")
        self.return_button.draw(surface)
