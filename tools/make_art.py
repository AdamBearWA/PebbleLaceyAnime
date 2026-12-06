#!/usr/bin/env python3
"""Generates the chibi hero and kawaii food sprites in resources/images/.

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
HERO_W, HERO_H = 120, 128


HEAD_SCALE = 0.82


def bakugo_head():
    """Head on its own canvas, so it can be shrunk onto the body."""
    c = Canvas(HERO_W, HERO_H)
    mirror = lambda points: [(HERO_W - x, y) for x, y in points]
    both = (lambda p: p, mirror)

    # back hair: a ring of spikes around the head
    spikes = []
    for i in range(22):
        a = math.radians(158 + i * 224 / 21)
        r = 54 if i % 2 == 0 else 32
        spikes.append((60 + r * math.cos(a), 50 + r * 0.95 * math.sin(a)))
    c.blob(spikes, 0.6, HAIR, lw=3.5)

    # angular face
    c.blob([(33, 44), (87, 44), (86, 62), (75, 77), (60, 82), (45, 77), (34, 62)], 5, SKIN, lw=3.5)
    # mask: flares at the sides, and a band that dips into a scowl
    for side in both:
        c.blob(side([(34, 56), (6, 42), (20, 58), (4, 70), (34, 67)]), 1, ORANGE)
        c.blob(side([(34, 59), (16, 52), (25, 60), (15, 66), (34, 65)]), 0.5, BLACK, outline=None)
    c.blob([(30, 53), (57, 62), (63, 62), (90, 53), (88, 67), (64, 70), (56, 70), (32, 67)],
           1, BLACK, outline=None)
    for side in both:
        c.blob(side([(37, 57.5), (55, 63), (54, 69), (39, 68)]), 0.8, WHITE, outline=None)
        c.blob(side([(45, 60.5), (52, 62.5), (52, 68.5), (45, 68.2)]), 0.8, (255, 0, 0), outline=None)
        (ix, iy), = side([(48.6, 65)])
        c.ellipse(ix, iy, 1.5, 1.8, BLACK, outline=None)
    # cocky open-mouthed smirk
    c.blob([(48, 75), (73, 72), (70, 80), (57, 81)], 1.5, INK, outline=None)
    c.blob([(50.5, 75.4), (71, 73.2), (70, 76.2), (51.5, 77.8)], 0.5, WHITE, outline=None)

    # fringe
    fringe = [(27, 56), (30, 34), (60, 24), (90, 34), (93, 56), (85, 45), (79, 56), (71, 44),
              (63, 57), (55, 44), (47, 56), (40, 45), (34, 54)]
    c.blob(fringe, 0.6, HAIR, lw=3.5)
    c.blob([(34, 36), (60, 22), (86, 36), (80, 40), (40, 40)], 3, HAIR, outline=None)
    for x0, y0, x1, y1 in ((44, 30, 48, 40), (60, 26, 60, 38), (76, 30, 72, 40)):
        c.line([(x0, y0), (x1, y1)], (255, 255, 85), 2, outline=None)
    return c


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
    c = Canvas(HERO_W, HERO_H)
    # explosion going off behind the raised fist
    c.blob(star(106, 56, 13, 6, 8, 0.2), 0.5, ORANGE)
    c.blob(star(106, 56, 7, 3, 8, 0.2), 0.5, (255, 255, 0), outline=None)

    # legs in a wide stance, boots
    for hip, foot in (((52, 102), (40, 120)), ((68, 102), (80, 120))):
        c.line([hip, foot], (85, 85, 85), 9)
        c.ellipse(foot[0] + (-2 if foot[0] < 60 else 2), 123, 8, 4, BLACK, lw=2)
        c.line([(foot[0] - 7, 125.5), (foot[0] + 7, 125.5)], ORANGE, 2, outline=None)
    # upper arms
    c.line([(40, 76), (24, 86)], SKIN, 7)
    c.line([(80, 76), (95, 84)], SKIN, 7)
    # torso: broad shoulders, orange X, belt
    torso = [(38, 72), (82, 72), (74, 100), (46, 100)]
    c.blob(torso, 3, BLACK)

    def cross(l):
        l.line([(40, 70), (72, 104)], ORANGE, 4, outline=None)
        l.line([(80, 70), (48, 104)], ORANGE, 4, outline=None)
    c.clipped(lambda m: m.blob(torso, 3, WHITE, outline=None), cross)
    c.line([(46, 101), (74, 101)], (170, 170, 170), 3, lw=2)
    c.ellipse(60, 101, 3, 3, (255, 0, 0), lw=2)
    c.line([(55, 69), (65, 69)], ORANGE, 5)
    # one fist low, one raised
    gauntlet(c, (24, 86), (13, 102))
    gauntlet(c, (95, 86), (104, 74))

    head = bakugo_head().img
    head = head.resize((int(head.width * HEAD_SCALE), int(head.height * HEAD_SCALE)), Image.LANCZOS)
    c.img.alpha_composite(head, ((c.img.width - head.width) // 2, sc(-1)))
    c.d = ImageDraw.Draw(c.img)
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
