import asyncio
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from core.ui import Sfx
from game.config import H, W
from scenes.base import App
from scenes.menu import TitleScene


async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("DS Dungeon - Data Structures Adventure")
    app = App(screen, sfx=Sfx(), logical=(W, H))
    app.push(TitleScene(app))
    await app.run_async()


if __name__ == "__main__":
    asyncio.run(main())
