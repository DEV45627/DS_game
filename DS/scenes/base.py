import math

import pygame


def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return t * t * (3 - 2 * t)


class Scene:
    def __init__(self, app):
        self.app = app
        self.age = 0.0

    def enter(self):
        pass

    def exit(self):
        pass

    def handle(self, event):
        pass

    def update(self, dt):
        self.age += dt

    def draw(self, surface):
        raise NotImplementedError


class App:
    def __init__(self, screen, sfx=None, logical=None):
        self.screen = screen
        self.sfx = sfx
        self.stack = []
        self.running = True
        self.clock = pygame.time.Clock()
        self.logical = tuple(logical) if logical else None
        if self.logical:
            self.canvas = pygame.Surface(self.logical)
        else:
            self.canvas = screen
        self._fit()

    def _fit(self):
        if not self.logical:
            self.scale = 1.0
            self.off = (0, 0)
            return
        sw, sh = self.screen.get_size()
        lw, lh = self.logical
        self.scale = min(sw / lw, sh / lh)
        self.off = ((sw - lw * self.scale) / 2, (sh - lh * self.scale) / 2)

    def to_logical(self, x, y):
        if not self.logical or self.scale <= 0:
            return x, y
        return ((x - self.off[0]) / self.scale, (y - self.off[1]) / self.scale)

    def mouse_pos(self):
        return self.to_logical(*pygame.mouse.get_pos())

    def _norm_event(self, ev):
        if not self.logical:
            return ev
        if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            ev.pos = self.to_logical(*ev.pos)
        elif ev.type in (pygame.FINGERMOTION, pygame.FINGERDOWN, pygame.FINGERUP):
            w, h = self.screen.get_size()
            ev.pos = self.to_logical(ev.x * w, ev.y * h)
        return ev

    @property
    def scene(self):
        return self.stack[-1] if self.stack else None

    def push(self, scene):
        self.stack.append(scene)
        scene.enter()

    def pop(self):
        if len(self.stack) > 1:
            old = self.stack.pop()
            old.exit()
            return True
        self.running = False
        return False

    def replace_with(self, scene_cls):
        if self.stack:
            old = self.stack.pop()
            old.exit()
        self.push(scene_cls(self))

    def run(self):
        while self.running and self.stack:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
                    self._fit()
                else:
                    self.scene.handle(self._norm_event(event))
            self.scene.update(dt)
            self.scene.draw(self.canvas)
            if self.canvas is not self.screen:
                sw, sh = self.screen.get_size()
                dest = pygame.Rect(0, 0, int(self.logical[0] * self.scale),
                                   int(self.logical[1] * self.scale))
                dest.center = (sw // 2, sh // 2)
                scaled = pygame.transform.smoothscale(self.canvas, dest.size)
                self.screen.fill((5, 4, 10))
                self.screen.blit(scaled, dest)
            pygame.display.flip()

    async def run_async(self):
        import asyncio

        while self.running and self.stack:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.VIDEORESIZE:
                    self.screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
                    self._fit()
                else:
                    self.scene.handle(self._norm_event(event))
            if not self.running or not self.stack:
                break
            self.scene.update(dt)
            self.scene.draw(self.canvas)
            if self.canvas is not self.screen:
                sw, sh = self.screen.get_size()
                dest = pygame.Rect(0, 0, int(self.logical[0] * self.scale),
                                   int(self.logical[1] * self.scale))
                dest.center = (sw // 2, sh // 2)
                scaled = pygame.transform.smoothscale(self.canvas, dest.size)
                self.screen.fill((5, 4, 10))
                self.screen.blit(scaled, dest)
            pygame.display.flip()
            await asyncio.sleep(0)


def star_field(count, w, h, seed=7):
    import random as _r
    rng = _r.Random(seed)
    return [(_r.uniform(0, w), _r.uniform(0, h), _r.uniform(0.4, 2.2)) for _ in range(count)]
