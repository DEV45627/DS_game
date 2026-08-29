import os

os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from core.ui import Sfx
from game.config import W, H
from scenes.base import App
from scenes.menu import TitleScene


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 800), pygame.RESIZABLE)
    pygame.display.set_caption("DS Dungeon - Data Structures Adventure")
    app = App(screen, sfx=Sfx(), logical=(W, H))
    app.push(TitleScene(app))
    app.run()
    pygame.quit()


if __name__ == "__main__":
    main()
