import pygame

from core.ui import Sfx
from scenes.base import App
from scenes.hub import HubScene


def main():
    pygame.mixer.pre_init(44100, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("DS ARCADE")
    screen = pygame.display.set_mode((1280, 800))
    sfx = Sfx()
    app = App(screen, sfx)
    app.push(HubScene(app))
    app.run()
    pygame.quit()


if __name__ == "__main__":
    main()
