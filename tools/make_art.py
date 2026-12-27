#!/usr/bin/env python3
"""Generates the hero and kawaii food sprites in resources/images/.

Everything is drawn 4x oversized, shrunk, then snapped to the Pebble
64-colour palette with 1-bit transparency.

    python3 tools/make_art.py [preview.png]
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 4                      # supersample factor
W, H = 140, 112            # sprite size in watch pixels
OUT = os.path.join(os.path.dirname(__file__), "..", "resources", "images")

INK = (85, 0, 0)           # outline
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUSH = (255, 85, 170)
LINE = 3                   # outline width


def sc(v):
    return int(round(v * S))


def pts(points):
    return [(sc(x), sc(y)) for x, y in points]


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    # --- primitives (coordinates in watch pixels) ---
    def _blob(self, d, points, r, colour):
        p = pts(points)
        d.polygon(p, fill=colour)
        d.line(p + [p[0]], fill=colour, width=sc(r * 2), joint="curve")
        for x, y in p:
            d.ellipse([x - sc(r), y - sc(r), x + sc(r), y + sc(r)], fill=colour)

    def blob(self, points, r, fill, outline=INK, lw=LINE):
        """Polygon whose corners are rounded by radius r."""
        if outline:
            self._blob(self.d, points, r + lw, outline)
        self._blob(self.d, points, r, fill)

    def ellipse(self, cx, cy, rx, ry, fill, outline=INK, lw=LINE):
        if outline:
            self.d.ellipse([sc(cx - rx - lw), sc(cy - ry - lw),
                            sc(cx + rx + lw), sc(cy + ry + lw)], fill=outline)
        self.d.ellipse([sc(cx - rx), sc(cy - ry), sc(cx + rx), sc(cy + ry)], fill=fill)

    def line(self, points, colour, width, outline=INK, lw=LINE):
        if outline:
            self._stroke(points, outline, width + lw * 2)
        self._stroke(points, colour, width)

    def _stroke(self, points, colour, width):
        p = pts(points)
        self.d.line(p, fill=colour, width=sc(width), joint="curve")
        r = sc(width / 2)
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=colour)

    def arc(self, cx, cy, rx, ry, a0, a1, colour, width):
        n = 24
        self._stroke([(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                       cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
                      for i in range(n + 1)], colour, width)

    def clipped(self, shape_fn, paint_fn):
        """Paint with paint_fn(canvas), but only where shape_fn(canvas) drew."""
        mask, layer = Canvas(self.w, self.h), Canvas(self.w, self.h)
        shape_fn(mask)
        paint_fn(layer)
        alpha = Image.composite(layer.img.getchannel("A"),
                                Image.new("L", layer.img.size, 0),
                                mask.img.getchannel("A"))
        layer.img.putalpha(alpha)
        self.img.alpha_composite(layer.img)
        self.d = ImageDraw.Draw(self.img)

    # --- the face every food gets ---
    def face(self, cx, cy, k=1.0, mood="happy"):
        dx = 15 * k
        for side in (-1, 1):
            ex = cx + side * dx
            self.ellipse(ex + side * 7 * k, cy + 7 * k, 5 * k, 3 * k, BLUSH, outline=None)
            if mood == "sleepy":
                self.arc(ex, cy - 1 * k, 5 * k, 4 * k, 20, 160, BLACK, 2.4 * k)
            elif mood == "wink" and side == 1:
                self.arc(ex, cy + 3 * k, 5 * k, 4 * k, 200, 340, BLACK, 2.4 * k)
            else:
                self.ellipse(ex, cy, 4.6 * k, 5.6 * k, BLACK, outline=None)
                self.ellipse(ex - 1.4 * k, cy - 2.2 * k, 1.9 * k, 2.2 * k, WHITE, outline=None)
                self.ellipse(ex + 1.8 * k, cy + 2.4 * k, 1.0 * k, 1.0 * k, WHITE, outline=None)
        if mood == "sleepy":
            self.ellipse(cx, cy + 6 * k, 2.2 * k, 2.6 * k, INK, outline=None)
        elif mood == "yum":
            self.d.pieslice([sc(cx - 5 * k), sc(cy + 1 * k), sc(cx + 5 * k), sc(cy + 11 * k)],
                            0, 180, fill=INK)
            self.ellipse(cx, cy + 9 * k, 2.6 * k, 1.6 * k, (255, 85, 85), outline=None)
        else:
            self.arc(cx - 2.5 * k, cy + 4 * k, 2.5 * k, 3 * k, 10, 170, BLACK, 2 * k)
            self.arc(cx + 2.5 * k, cy + 4 * k, 2.5 * k, 3 * k, 10, 170, BLACK, 2 * k)

    def sparkle(self, cx, cy, r, colour=WHITE):
        q = r * 0.28
        self.blob([(cx, cy - r), (cx + q, cy - q), (cx + r, cy), (cx + q, cy + q),
                   (cx, cy + r), (cx - q, cy + q), (cx - r, cy), (cx - q, cy - q)],
                  0.3, colour, lw=2)


# ---------------------------------------------------------------- foods

def onigiri():
    c = Canvas()
    c.blob([(70, 26), (104, 82), (36, 82)], 20, WHITE)
    # nori wrap, clipped to the rice ball so it hugs the bottom edge
    rice = lambda m: m.blob([(70, 26), (104, 82), (36, 82)], 20, WHITE, outline=None)
    c.clipped(rice, lambda l: l.blob([(50, 78), (90, 78), (90, 110), (50, 110)], 2, (0, 85, 0)))
    c.line([(56, 86), (56, 98)], (0, 170, 0), 2, outline=None)
    c.face(70, 58, 1.1, "happy")
    # a few rice grains for texture
    for x, y, a in ((48, 44, 30), (92, 46, -30), (70, 22, 0), (30, 80, 60), (110, 80, -60)):
        dx, dy = 3 * math.cos(math.radians(a)), 3 * math.sin(math.radians(a))
        c.line([(x - dx, y - dy), (x + dx, y + dy)], (170, 170, 170), 2, outline=None)
    c.sparkle(122, 22, 9, (255, 255, 85))
    c.sparkle(16, 40, 6, (255, 255, 85))
    return c


def ramen():
    c = Canvas()
    # chopsticks + nori sheet poke out from behind the rim
    c.line([(96, 46), (128, 6)], (170, 85, 0), 4)
    c.line([(106, 48), (136, 12)], (170, 85, 0), 4)
    c.blob([(24, 22), (48, 16), (54, 50), (30, 52)], 2, (0, 85, 0))
    # bowl
    c.blob([(52, 100), (88, 100), (88, 106), (52, 106)], 3, (170, 0, 0))
    c.d.pieslice([sc(7), sc(-8), sc(133), sc(108)], 0, 180, fill=INK)
    c.d.pieslice([sc(10), sc(-5), sc(130), sc(105)], 0, 180, fill=(255, 0, 85))
    bowl = lambda m: m.d.pieslice([sc(10), sc(-5), sc(130), sc(105)], 0, 180, fill=WHITE)
    c.clipped(bowl, lambda l: l.arc(70, 50, 60, 44, 0, 180, WHITE, 4))
    # rim + broth
    c.ellipse(70, 50, 60, 17, (255, 255, 170))
    c.ellipse(70, 50, 53, 12, (255, 170, 0), lw=2)
    broth = lambda m: m.ellipse(70, 50, 53, 12, WHITE, outline=None)

    def noodles(l):
        for i in range(6):
            l.arc(30 + i * 14, 58, 12, 12, 180, 360, (255, 255, 85), 3)
            l.arc(37 + i * 14, 50, 12, 9, 180, 360, (255, 255, 85), 3)
    c.clipped(broth, noodles)
    # toppings: narutomaki, egg, spring onion
    c.ellipse(44, 47, 10, 8, WHITE, lw=2)
    c.arc(44, 47, 5, 4, -60, 250, (255, 85, 170), 2.2)
    c.ellipse(92, 47, 12, 9, WHITE, lw=2)
    c.ellipse(92, 47, 6, 4.5, (255, 170, 0), outline=None)
    for x, y in ((64, 44), (70, 50), (74, 43)):
        c.ellipse(x, y, 2.5, 2, (0, 170, 0), outline=None)
    c.face(70, 80, 1.1, "yum")
    # steam
    for x in (58, 78):
        c.line([(x, 30), (x - 5, 22), (x + 4, 14), (x - 2, 5)], WHITE, 3, lw=2)
    return c


def dango():
    c = Canvas()
    c.line([(14, 106), (128, 8)], (255, 170, 85), 4)
    for (x, y), colour, mood in (((40, 84), (170, 255, 85), "happy"),
                                 ((70, 58), WHITE, "wink"),
                                 ((100, 32), (255, 170, 170), "happy")):
        c.ellipse(x, y, 21, 21, colour)
        c.ellipse(x - 9, y - 11, 5, 3, WHITE, outline=None) if colour != WHITE else None
        c.face(x, y + 1, 0.72, mood)
    c.sparkle(24, 28, 9, (255, 255, 85))
    c.sparkle(118, 86, 7, (255, 255, 85))
    return c


def sushi():
    c = Canvas()
    # plate
    c.ellipse(70, 98, 62, 9, (85, 170, 255))
    # rice
    c.blob([(34, 66), (106, 66), (108, 88), (32, 88)], 10, WHITE)
    # salmon draped over the top
    fish_pts = [(22, 52), (40, 38), (100, 38), (118, 52), (116, 58), (24, 58)]
    c.blob(fish_pts, 8, (255, 85, 0))
    fish = lambda m: m.blob(fish_pts, 8, WHITE, outline=None)

    def stripes(l):
        for i in range(7):
            x = 14 + i * 18
            l.line([(x, 70), (x + 10, 46), (x + 22, 28)], (255, 170, 85), 4, outline=None)
    c.clipped(fish, stripes)
    c.ellipse(46, 40, 10, 3, (255, 170, 85), outline=None)
    c.face(70, 80, 1.0, "happy")
    # wasabi + ginger on the side
    c.ellipse(120, 88, 8, 7, (85, 170, 0), lw=2)
    c.ellipse(16, 90, 9, 6, (255, 170, 170), lw=2)
    c.sparkle(124, 24, 9, (255, 255, 85))
    return c


def purin():
    c = Canvas()
    c.ellipse(70, 96, 58, 10, WHITE)
    body = [(46, 34), (94, 34), (106, 90), (34, 90)]
    c.blob(body, 8, (255, 255, 85))
    shape = lambda m: m.blob(body, 8, WHITE, outline=None)

    def caramel(l):
        l.blob([(30, 10), (110, 10), (110, 38), (30, 38)], 2, (170, 85, 0), outline=None)
        for x, drop in ((48, 46), (66, 52), (84, 44), (98, 50)):
            l.line([(x, 36), (x, drop)], (170, 85, 0), 9, outline=None)
    c.clipped(shape, caramel)
    # whipped cream + cherry
    c.ellipse(70, 24, 13, 6, WHITE, lw=2)
    c.ellipse(70, 18, 8, 5, WHITE, lw=2)
    c.arc(76, 6, 8, 8, 180, 250, (0, 85, 0), 2)
    c.ellipse(70, 11, 6, 6, (255, 0, 0), lw=2)
    c.ellipse(68, 9, 1.6, 1.6, WHITE, outline=None)
    c.face(70, 68, 1.05, "sleepy")
    return c


# ---------------------------------------------------------------- hero

HAIR = (255, 255, 170)
SKIN = (255, 170, 170)
ORANGE = (255, 85, 0)
GAUNTLET = (85, 170, 0)
SUIT = (85, 85, 85)
SUIT_HI = (170, 170, 170)
SKIN_LO = (255, 170, 85)
HAIR_LO = (255, 255, 85)
HAIR_HI = WHITE
HERO_W, HERO_H = 120, 128


def gauntlet(c, elbow, wrist, width=15):
    """Grenade gauntlet along a forearm, with a gloved fist at the wrist end."""
    length = math.hypot(wrist[0] - elbow[0], wrist[1] - elbow[1])
    ux, uy = (wrist[0] - elbow[0]) / length, (wrist[1] - elbow[1]) / length
    along = lambda t, off=0: (elbow[0] + ux * t - uy * off, elbow[1] + uy * t + ux * off)
    c.line([elbow, wrist], ORANGE, width)                              # orange end caps
    c.d.line(pts([along(3), along(length - 3)]), fill=GAUNTLET, width=sc(width))
    for t in (3, length / 2, length - 3):                              # grenade segments
        c.d.line(pts([along(t, -width / 2), along(t, width / 2)]), fill=(0, 85, 0), width=sc(2))
    c.d.line(pts([along(3), along(length - 3)]), fill=(0, 85, 0), width=sc(2))
    fx, fy = along(length + 6)
    c.ellipse(fx, fy, 6.5, 6.5, (85, 85, 85))
    c.arc(fx, fy, 3.2, 3.2, 200, 320, (170, 170, 170), 1.6)


def star(cx, cy, r_out, r_in, n, phase=0.0):
    return [(cx + (r_out if i % 2 == 0 else r_in) * math.cos(phase + math.pi * i / n),
             cy + (r_out if i % 2 == 0 else r_in) * math.sin(phase + math.pi * i / n))
            for i in range(2 * n)]


def bakugo():
    """Semi-realistic hero: proper head-to-body ratio, cel shading, sharp face."""
    c = Canvas(HERO_W, HERO_H)
    mirror = lambda p: [(HERO_W - x, y) for x, y in p]
    both = (lambda p: p, mirror)

    # explosion flicker behind the raised fist
    c.blob(star(102, 36, 10, 4.5, 8, 0.35), 0.4, ORANGE)
    c.blob(star(102, 36, 5, 2, 8, 0.35), 0.4, (255, 255, 0), outline=None)

    # braced legs, heavy boots with orange soles
    for hip, knee, foot in (((52, 90), (45, 106), (42, 119)),
                            ((68, 90), (75, 106), (78, 119))):
        c.line([hip, knee], SUIT, 9)
        c.line([knee, foot], SUIT, 8)
        c.ellipse(foot[0] + (-2 if foot[0] < 60 else 2), 122, 8, 4, BLACK, lw=2)
        c.line([(foot[0] - 7, 124.5), (foot[0] + 7, 124.5)], ORANGE, 2, outline=None)

    # torso: broad shoulders tapering to the belt
    torso = [(38, 50), (82, 50), (76, 92), (44, 92)]
    c.blob(torso, 4, SUIT)

    # arms: left fist low and back, right fist raised
    c.line([(40, 54), (29, 70)], SUIT, 7)
    c.line([(29, 70), (25, 83)], SUIT, 6)
    c.line([(80, 54), (92, 66)], SUIT, 7)
    c.line([(92, 66), (97, 52)], SUIT, 6)

    # orange X harness clipped to the suit, collar, belt and buckle
    def cross(l):
        l.line([(42, 54), (72, 92)], ORANGE, 4, outline=None)
        l.line([(78, 54), (48, 92)], ORANGE, 4, outline=None)
    c.clipped(lambda m: m.blob(torso, 4, WHITE, outline=None), cross)
    c.line([(52, 52), (68, 52)], ORANGE, 3)
    c.line([(45, 91), (75, 91)], SUIT_HI, 2.5, lw=2)
    c.ellipse(60, 91, 2.5, 2.5, ORANGE, lw=2)

    # grenade gauntlets on both forearms
    gauntlet(c, (29, 70), (25, 83), width=11)
    gauntlet(c, (92, 66), (97, 52), width=11)

    # neck, then the fan of long spikes behind the skull
    c.line([(56, 44), (64, 44)], SKIN, 8, outline=None)
    spikes = []
    for i in range(13):
        a = math.radians(180 + i * 15)
        r = 30 if i % 2 == 0 else 21
        spikes.append((60 + r * math.cos(a), 34 + r * math.sin(a)))
    c.blob(spikes, 1, HAIR, lw=3)

    # angular face with a hard jaw
    face = [(47, 26), (73, 26), (74, 34), (68, 44), (60, 48), (52, 44), (46, 34)]
    c.blob(face, 2, SKIN, lw=3)

    # cel shadow: shaded side of the face and under the fringe
    def face_shade(l):
        l.blob([(64, 20), (80, 20), (80, 52), (62, 52)], 0, SKIN_LO, outline=None)
        l.blob([(42, 20), (80, 20), (80, 27), (42, 27)], 0, SKIN_LO, outline=None)
    c.clipped(lambda m: m.blob(face, 2, WHITE, outline=None), face_shade)

    # fringe of downward points over the brow
    fringe = [(44, 26), (46, 17), (53, 19), (60, 15), (67, 19), (74, 17), (76, 26),
              (71, 28), (67, 25), (62, 29), (57, 25), (52, 29), (48, 26)]
    c.blob(fringe, 0.8, HAIR, lw=3)

    # hair cel shading: shadow under the spikes, highlights on the crowns
    def hair_shade(l):
        l.blob([(64, 0), (100, 0), (100, 40), (64, 40)], 0, HAIR_LO, outline=None)
        for x0, y0, x1, y1 in ((50, 10, 55, 18), (60, 7, 60, 16), (70, 10, 65, 18)):
            l.line([(x0, y0), (x1, y1)], HAIR_HI, 2, outline=None)
    hair_shape = lambda m: (m.blob(spikes, 1, WHITE, outline=None),
                            m.blob(fringe, 0.8, WHITE, outline=None))
    c.clipped(hair_shape, hair_shade)

    # angry brows over narrow red eyes
    for side in both:
        c.line(side([(49, 29), (56.5, 31)]), INK, 2.5, outline=None)
        c.blob(side([(49, 31.5), (56, 32.5), (55, 35.5), (49, 34.5)]), 0.5, (255, 0, 0), outline=None)
        c.blob(side([(52.5, 32), (55.5, 32.6), (55, 35.2), (52.5, 34.8)]), 0.3, BLACK, outline=None)
        (ex, ey), = side([(50.2, 32.4)])
        c.ellipse(ex, ey, 0.8, 0.8, WHITE, outline=None)
    # nose shadow and a gritted scowl
    c.line([(60, 36.5), (61.5, 38.5)], SKIN_LO, 1.5, outline=None)
    c.blob([(52, 41), (68, 40), (66, 45.5), (54, 45.5)], 1.2, INK, outline=None)
    c.blob([(53, 41.6), (67, 40.8), (66.4, 42.6), (53.6, 43.2)], 0.4, WHITE, outline=None)
    return c


FOODS = {"onigiri": onigiri, "ramen": ramen, "dango": dango, "sushi": sushi, "purin": purin}


def pebbleize(img, scale=1.0):
    """Shrink and snap to the Pebble palette (2 bits per channel, 1-bit alpha)."""
    w, h = int(round(img.width / S * scale)), int(round(img.height / S * scale))
    small = img.resize((w, h), Image.LANCZOS)
    px = small.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = tuple(int(round(v / 85.0)) * 85 for v in (r, g, b)) + (255,)
    return small


def sticker(sprite, border=2):
    """Adds a white border, so the sprite stands out on any background colour."""
    padded = Image.new("RGBA", (sprite.width + border * 2, sprite.height + border * 2), (0, 0, 0, 0))
    padded.alpha_composite(sprite, (border, border))
    edge = padded.getchannel("A").filter(ImageFilter.MaxFilter(border * 2 + 1))
    out = Image.new("RGBA", padded.size, (255, 255, 255, 0))
    out.putalpha(edge)
    out.alpha_composite(padded)
    return out


FOOD_SCALE = 0.66
HERO_SCALE = 0.88


def main():
    os.makedirs(OUT, exist_ok=True)
    sprites = [("bakugo", sticker(pebbleize(bakugo().img, HERO_SCALE)))]
    sprites += [(name, sticker(pebbleize(fn().img, FOOD_SCALE))) for name, fn in FOODS.items()]
    for name, sprite in sprites:
        sprite.save(os.path.join(OUT, name + ".png"))
        print(name, sprite.size)
    if len(sys.argv) > 1:
        sheet = Image.new("RGBA", (sum(s.width for _, s in sprites), max(s.height for _, s in sprites)),
                          (170, 255, 255, 255))
        x = 0
        for _, sprite in sprites:
            sheet.alpha_composite(sprite, (x, 0))
            x += sprite.width
        sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
