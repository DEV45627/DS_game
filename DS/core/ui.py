import math
import random
from array import array

import pygame


def clamp(v, a, b):
    return max(a, min(b, v))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(round(lerp(a, b, clamp(t, 0, 1)))) for a, b in zip(c1, c2))


FONT_NAMES = {
    "mono": "consolas,dejavusansmono,liberationmono,couriernew",
    "sans": "verdana,segoeui,dejavusans,arial,helvetica",
    "serif": "georgia,palatinolinotype,dejavuserif,timesnewroman",
}


def load_font(kind, size, bold=False):
    font = pygame.font.SysFont(FONT_NAMES[kind], size, bold=bold)
    font.set_bold(bold)
    return font


class Fonts:
    def __init__(self):
        self.cache = {}

    def get(self, kind, size, bold=False):
        key = (kind, size, bold)
        if key not in self.cache:
            self.cache[key] = load_font(kind, size, bold)
        return self.cache[key]


FONTS = Fonts()

ANCHORS = {
    "topleft": "topleft",
    "midtop": "midtop",
    "topright": "topright",
    "midleft": "midleft",
    "center": "center",
    "midright": "midright",
    "bottomleft": "bottomleft",
    "midbottom": "midbottom",
    "bottomright": "bottomright",
}


def draw_text(surface, text, font, color, pos, anchor="topleft", shadow=None, shadow_offset=2):
    rendered = font.render(str(text), True, color)
    rect = rendered.get_rect(**{ANCHORS[anchor]: tuple(pos)})
    if shadow is not None:
        sh = font.render(str(text), True, shadow)
        sh_rect = sh.get_rect(**{ANCHORS[anchor]: (rect.x + shadow_offset, rect.y + shadow_offset)})
        surface.blit(sh, sh_rect)
    surface.blit(rendered, rect)
    return rect


_glow_cache = {}


def glow_sprite(radius, color, max_alpha=110):
    key = (int(radius), color, max_alpha)
    if key not in _glow_cache:
        size = int(radius * 2)
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        steps = max(6, int(radius // 3))
        for i in range(steps, 0, -1):
            r = radius * i / steps
            a = int(max_alpha * (1 - i / steps) ** 1.7)
            pygame.draw.circle(surf, (*color, a), (radius, radius), int(r))
        _glow_cache[key] = surf
    return _glow_cache[key]


def draw_glow(surface, pos, radius, color, max_alpha=110):
    sprite = glow_sprite(int(radius), color, max_alpha)
    surface.blit(sprite, sprite.get_rect(center=pos))


_scan_cache = {}


def scanlines(surface, rect, spacing=3, alpha=16, color=(0, 0, 0)):
    key = (rect.w, rect.h, spacing, alpha, color)
    if key not in _scan_cache:
        pat = pygame.Surface((rect.w, spacing), pygame.SRCALPHA)
        pygame.draw.line(pat, (*color, alpha), (0, 0), (rect.w, 0))
        _scan_cache[key] = pat
    pat = _scan_cache[key]
    for y in range(rect.top, rect.bottom, spacing):
        surface.blit(pat, (rect.left, y))


def vgradient(surface, rect, top, bottom):
    height = rect.h
    for y in range(height):
        t = y / max(1, height - 1)
        pygame.draw.line(surface, mix(top, bottom, t), (rect.left, rect.top + y), (rect.right - 1, rect.top + y))


def panel(surface, rect, fill, border, radius=14, border_width=2, glow_color=None, glow_radius=22, glow_alpha=70):
    if glow_color is not None:
        draw_glow(surface, rect.center, glow_radius + max(rect.w, rect.h) * 0.08, glow_color, glow_alpha)
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    pygame.draw.rect(surface, border, rect, border_width, border_radius=radius)


def arrow(surface, start, end, color, width=3, head=11, glow=False):
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    dist = math.hypot(dx, dy)
    if dist < 2:
        return
    ux, uy = dx / dist, dy / dist
    bx, by = ex - ux * head, ey - uy * head
    if glow:
        pygame.draw.line(surface, color, (sx, sy), (bx, by), width + 4)
    pygame.draw.line(surface, color, (sx, sy), (bx, by), width)
    perp_x, perp_y = -uy, ux
    pts = [
        (ex, ey),
        (bx + perp_x * head * 0.6, by + perp_y * head * 0.6),
        (bx - perp_x * head * 0.6, by - perp_y * head * 0.6),
    ]
    pygame.draw.polygon(surface, color, [(round(x), round(y)) for x, y in pts])


class Button:
    def __init__(self, rect, label, base, hover, text_color=(255, 255, 255),
                 radius=12, kind="sans", size=18, bold=True, border=None,
                 disabled_text=(120, 120, 120)):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.base = base
        self.hover = hover
        self.text_color = text_color
        self.radius = radius
        self.font = FONTS.get(kind, size, bold)
        self.border = border
        self.hovered = False
        self.press_anim = 0.0
        self.visible = True
        self.data = None

    def update(self, mouse_pos, dt=0.0):
        was = self.hovered
        self.hovered = self.visible and self.rect.collidepoint(mouse_pos)
        self.press_anim = max(0.0, self.press_anim - dt * 4)
        return self.hovered and not was

    def handle_down(self, event):
        if self.visible and event.button == 1 and self.rect.collidepoint(event.pos):
            self.press_anim = 1.0
            return True
        return False

    def draw(self, surface):
        if not self.visible:
            return
        r = self.rect.copy()
        if self.hovered:
            r.inflate_ip(4, 4)
        if self.press_anim > 0:
            r.inflate_ip(-3, -3)
        fill = self.hover if self.hovered else self.base
        if self.hovered:
            draw_glow(surface, r.center, max(r.w, r.h) * 0.45, fill, 60)
        pygame.draw.rect(surface, fill, r, border_radius=self.radius)
        hi = r.copy()
        hi.height = max(8, r.h // 3)
        hi.width -= 12
        hi.x += 6
        hi.y += 4
        pygame.draw.rect(surface, (255, 255, 255), hi, border_radius=self.radius, width=1)
        if self.hovered:
            s = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(s, (255, 255, 255, 26), s.get_rect(), border_radius=self.radius)
            surface.blit(s, r.topleft)
        pygame.draw.rect(surface, self.border or mix(fill, (255, 255, 255), 0.35), r, 2, border_radius=self.radius)
        draw_text(surface, self.label, self.font, self.text_color, r.center, "center", shadow=(0, 0, 0, 120)[:3])


class Particles:
    def __init__(self):
        self.items = []
        self._layer = None
        self._layer_size = (0, 0)

    def spawn(self, pos, color, count=14, speed=(30, 200), life=(0.35, 0.9),
              size=(2, 5), gravity=140, spread=math.tau, angle=0.0, drag=0.92):
        for _ in range(count):
            a = angle + random.uniform(-spread / 2, spread / 2)
            v = random.uniform(*speed)
            self.items.append({
                "x": pos[0], "y": pos[1],
                "vx": math.cos(a) * v, "vy": math.sin(a) * v,
                "life": random.uniform(*life), "age": 0.0,
                "size": random.uniform(*size), "color": color,
                "gravity": gravity, "drag": drag,
            })

    def update(self, dt):
        alive = []
        for p in self.items:
            p["age"] += dt
            if p["age"] >= p["life"]:
                continue
            p["vy"] += p["gravity"] * dt
            d = p["drag"] ** (dt * 60)
            p["vx"] *= d
            p["vy"] *= d
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            alive.append(p)
        self.items = alive

    def draw(self, surface):
        if not self.items:
            return
        size = surface.get_size()
        if self._layer_size != size:
            self._layer = pygame.Surface(size, pygame.SRCALPHA)
            self._layer_size = size
        self._layer.fill((0, 0, 0, 0))
        for p in self.items:
            t = p["age"] / p["life"]
            a = int(255 * (1 - t))
            r = max(1, int(p["size"] * (1 - t * 0.6)))
            c = mix(p["color"], (255, 255, 255), 0.15)
            pygame.draw.circle(self._layer, (*c[:3], a), (int(p["x"]), int(p["y"])), r)
        surface.blit(self._layer, (0, 0))


class FloatTexts:
    def __init__(self):
        self.items = []

    def spawn(self, pos, text, color, size=22, rise=46, life=1.0, kind="sans"):
        self.items.append({
            "pos": list(pos), "text": str(text), "color": color,
            "size": size, "rise": rise, "life": life, "age": 0.0, "kind": kind,
        })

    def update(self, dt):
        alive = []
        for it in self.items:
            it["age"] += dt
            if it["age"] < it["life"]:
                it["pos"][1] -= it["rise"] * dt
                alive.append(it)
        self.items = alive

    def draw(self, surface):
        for it in self.items:
            t = it["age"] / it["life"]
            a = 1 - t
            color = mix(it["color"], surface.get_at((2, 2))[:3], min(1, t * 1.15)) if False else it["color"]
            font = FONTS.get(it["kind"], it["size"], bold=True)
            rendered = font.render(it["text"], True, color)
            rendered.set_alpha(int(255 * a))
            rect = rendered.get_rect(midbottom=it["pos"])
            surface.blit(rendered, rect)


class Sfx:
    SOUND_NAMES = {
        "click", "hover", "good", "coin", "bad", "pop", "zap",
        "grow", "sweep", "lose", "levelup",
    }

    def __init__(self):
        self.ok = False
        self.sounds = {}
        self.enabled = True
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 1, 512)
            info = pygame.mixer.get_init()
            if info is None:
                return
            self.freq, _, channels = info
            self.channels = channels
            self._build_presets()
            self.ok = len(self.sounds) > 0
        except Exception:
            self.ok = False

    def _tone_buffer(self, freq, dur, vol, shape="sine", slide_to=None):
        sr = float(self.freq)
        n = int(sr * dur)
        buf = array("h")
        phase = 0.0
        for i in range(n):
            t = i / sr
            f = freq
            if slide_to is not None:
                f = freq + (slide_to - freq) * (t / dur)
            phase += 2 * math.pi * f / sr
            x = math.sin(phase)
            if shape == "square":
                x = 1.0 if x >= 0 else -1.0
            elif shape == "tri":
                x = 2 / math.pi * math.asin(math.sin(phase))
            elif shape == "noise":
                x = random.uniform(-1, 1)
            attack = min(1.0, t / 0.008)
            release = math.exp(-t * (5.5 / max(0.02, dur)))
            sample = clamp(x * attack * release * vol, -1, 1)
            buf.append(int(sample * 32000))
        if self.channels == 2:
            stereo = array("h")
            for s in buf:
                stereo.append(s)
                stereo.append(s)
            buf = stereo
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _seq(self, notes, dur, vol, shape="sine"):
        sr = float(self.freq)
        total = int(sr * dur * len(notes))
        buf = array("h")
        phase = 0.0
        for i in range(total):
            idx = int(i / (sr * dur))
            f = notes[idx]
            phase += 2 * math.pi * f / sr
            x = math.sin(phase)
            if shape == "tri":
                x = 2 / math.pi * math.asin(math.sin(phase))
            t_in_note = (i % int(sr * dur)) / sr
            env = min(1.0, t_in_note / 0.01) * math.exp(-t_in_note * 6)
            buf.append(int(clamp(x * env * vol, -1, 1) * 32000))
        if self.channels == 2:
            stereo = array("h")
            for s in buf:
                stereo.append(s)
                stereo.append(s)
            buf = stereo
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_presets(self):
        mk = self._tone_buffer
        self.sounds["click"] = mk(700, 0.06, 0.35, "square", 420)
        self.sounds["hover"] = mk(520, 0.035, 0.14, "sine")
        self.sounds["good"] = self._seq([659, 880], 0.09, 0.4)
        self.sounds["coin"] = self._seq([988, 1319], 0.07, 0.32)
        self.sounds["bad"] = mk(190, 0.28, 0.45, "saw" if False else "square", 90)
        self.sounds["pop"] = mk(300, 0.08, 0.4, "sine", 600)
        self.sounds["zap"] = mk(900, 0.12, 0.3, "square", 240)
        self.sounds["grow"] = mk(260, 0.22, 0.38, "sine", 520)
        self.sounds["sweep"] = mk(160, 0.35, 0.25, "sine", 720)
        self.sounds["lose"] = self._seq([392, 311, 233], 0.16, 0.4, "tri")
        self.sounds["levelup"] = self._seq([523, 659, 784, 1047], 0.09, 0.42)

    def play(self, name, volume=1.0):
        if not self.ok or not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.set_volume(max(0.0, min(1.0, volume)))
                snd.play()
            except pygame.error:
                pass

    def __getattr__(self, name):
        sounds = object.__getattribute__(self, "sounds") if "sounds" in self.__dict__ else {}
        if name in sounds or name in self.SOUND_NAMES:
            return lambda volume=1.0: self.play(name, volume)
        raise AttributeError(f"Sfx has no sound {name!r}")
