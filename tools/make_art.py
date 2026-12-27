#!/usr/bin/env python3
"""Generates the chibi heroes and kawaii food sprites in resources/images/.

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


# ---------------------------------------------------------------- classmates
#
# Same canvas, head scale and stance as Bakugo, so every hero sprite comes out
# the same size and sits in the same spot on the face.

def attach_head(c, head):
    img = head.img
    img = img.resize((int(img.width * HEAD_SCALE), int(img.height * HEAD_SCALE)), Image.LANCZOS)
    c.img.alpha_composite(img, ((c.img.width - img.width) // 2, sc(-1)))
    c.d = ImageDraw.Draw(c.img)


FACE = [(33, 42), (87, 42), (87, 62), (76, 78), (60, 84), (44, 78), (33, 62)]


def mirror_x(points):
    return [(HERO_W - x, y) for x, y in points]


def anime_eye(c, cx, cy, iris, rx=7, ry=8.5, lid=None):
    """Big shiny eye. lid cuts the top off (0..1) for a calm, half-closed look."""
    c.ellipse(cx, cy, rx, ry, WHITE, outline=None)
    c.ellipse(cx, cy + 1, rx * 0.72, ry * 0.8, iris, outline=None)
    c.ellipse(cx, cy + 1.5, rx * 0.35, ry * 0.42, BLACK, outline=None)
    c.ellipse(cx - rx * 0.3, cy - ry * 0.25, 1.9, 2.1, WHITE, outline=None)
    c.ellipse(cx + rx * 0.3, cy + ry * 0.45, 0.9, 0.9, WHITE, outline=None)
    top = cy - ry + (2 * ry * lid if lid else 0)
    c.d.rectangle([sc(cx - rx - 1), sc(cy - ry - 3), sc(cx + rx + 1), sc(top)], fill=SKIN)
    c.line([(cx - rx - 1, top + 0.5), (cx + rx + 1, top - 0.5)], INK, 2.2, outline=None)


def stance(c, trouser, boot, sole):
    for hip, foot in (((52, 102), (42, 120)), ((68, 102), (78, 120))):
        c.line([hip, foot], trouser, 9)
        c.ellipse(foot[0] + (-2 if foot[0] < 60 else 2), 123, 8, 4, boot, lw=2)
        c.line([(foot[0] - 7, 125.5), (foot[0] + 7, 125.5)], sole, 2, outline=None)


TORSO = [(38, 72), (82, 72), (74, 100), (46, 100)]


def fist(c, x, y, colour, r=6.5):
    c.ellipse(x, y, r, r, colour)
    c.arc(x, y, r * 0.5, r * 0.5, 200, 320, WHITE if colour != WHITE else (170, 170, 170), 1.4)


# --- Kirishima: red spikes swept up, shark grin, bare chest, hardened fists

RED = (255, 0, 0)


def kirishima_head():
    c = Canvas(HERO_W, HERO_H)
    spikes = [(26, 50), (22, 26), (34, 36), (32, 8), (46, 26), (52, 0), (60, 22), (70, 0),
              (76, 26), (88, 8), (88, 36), (100, 24), (94, 50)]
    c.blob(spikes, 0.8, RED, lw=3.5)
    for x0, y0, x1, y1 in ((40, 24, 44, 38), (56, 10, 58, 30), (72, 12, 70, 30), (84, 22, 80, 38)):
        c.line([(x0, y0), (x1, y1)], (255, 85, 85), 2, outline=None)
    c.blob(FACE, 5, SKIN, lw=3.5)
    front = [(33, 46), (34, 26), (44, 38), (46, 14), (56, 34), (60, 8), (66, 34), (74, 14),
             (77, 38), (86, 26), (87, 46), (60, 42)]
    c.blob(front, 0.6, RED, lw=3)
    for x0, y0, x1, y1 in ((46, 20, 48, 34), (60, 14, 61, 32), (74, 20, 72, 34)):
        c.line([(x0, y0), (x1, y1)], (255, 85, 85), 1.8, outline=None)
    for side in (lambda p: p, mirror_x):
        (ex, ey), = side([(47, 61)])
        c.arc(ex, ey + 2, 6.5, 4.5, 200, 340, INK, 2.6)                     # eyes closed
        c.line(side([(39, 50), (54, 53)]), INK, 2.6, outline=None)          # brows
    c.line([(42, 50), (44, 56)], INK, 1.6, outline=None)                    # scar over his right eye
    # wide grin full of shark teeth
    c.blob([(46, 72), (74, 72), (69, 80), (51, 80)], 1.5, INK, outline=None)
    teeth = [(47, 72.5)]
    for i in range(6):
        teeth += [(49.5 + i * 4.3, 76.5), (51.6 + i * 4.3, 72.5)]
    teeth[-1] = (73, 72.5)
    c.blob(teeth, 0.2, WHITE, outline=None)
    return c


def kirishima():
    c = Canvas(HERO_W, HERO_H)
    stance(c, BLACK, (170, 0, 0), (255, 170, 0))
    c.line([(40, 76), (31, 92)], SKIN, 7)                                   # arms hanging down
    c.line([(80, 76), (89, 92)], SKIN, 7)
    c.blob(TORSO, 3, SKIN)
    for y in (86, 93):                                                       # abs
        c.line([(52, y), (68, y)], (255, 85, 85), 1.4, outline=None)
    c.line([(60, 80), (60, 98)], (255, 85, 85), 1.4, outline=None)
    c.line([(46, 101), (74, 101)], RED, 3, lw=2)                           # red belt, gold buckle
    c.ellipse(60, 101, 3, 3, (255, 170, 0), lw=2)
    for x in (40, 80):                                                       # shoulder guards
        c.ellipse(x, 73, 6, 4, RED, lw=2)
    # hardened forearms: jagged grey rock, fists at his sides
    for elbow, wrist in (((31, 92), (28, 104)), ((89, 92), (92, 104))):
        c.line([elbow, wrist], (170, 170, 170), 10)
        mx, my = (elbow[0] + wrist[0]) / 2, (elbow[1] + wrist[1]) / 2
        c.line([(mx - 3, my - 2), (mx, my + 1), (mx + 3, my - 1)], (85, 85, 85), 1.4, outline=None)
        jag = star(wrist[0], wrist[1] + 4, 9, 6, 6, 0.3)
        c.blob(jag, 0.4, (170, 170, 170), lw=2.5)
        c.line([(wrist[0] - 3, wrist[1] + 2), (wrist[0] + 2, wrist[1] + 6)], (85, 85, 85), 1.4, outline=None)
    attach_head(c, kirishima_head())
    return c


# --- Shoto: hair split white and red, burn scar, ice on one side and fire on the other

def shoto_head():
    c = Canvas(HERO_W, HERO_H)
    hair = [(26, 70), (22, 50), (28, 28), (42, 16), (60, 12), (78, 16), (92, 28), (98, 50), (94, 70),
            (88, 60), (32, 60)]
    half = lambda colour, x0, x1: (lambda l: l.d.rectangle([sc(x0), 0, sc(x1), sc(HERO_H)], fill=colour))
    c.blob(hair, 1.5, WHITE, lw=3.5)
    c.clipped(lambda m: m.blob(hair, 1.5, WHITE, outline=None), half(RED, 60, HERO_W))
    c.blob(FACE, 5, SKIN, lw=3.5)
    fringe = [(28, 62), (30, 36), (60, 26), (90, 36), (92, 62), (86, 50), (80, 58), (74, 44),
              (66, 54), (61, 40), (54, 54), (46, 44), (40, 58), (34, 50)]
    c.blob(fringe, 0.6, WHITE, lw=3.5)
    c.clipped(lambda m: m.blob(fringe, 0.6, WHITE, outline=None), half(RED, 60, HERO_W))
    for x0, y0, x1, y1 in ((40, 32, 44, 44), (78, 32, 74, 44)):           # strand lines
        c.line([(x0, y0), (x1, y1)], (170, 170, 170) if x0 < 60 else (170, 0, 0), 1.4, outline=None)
    c.line([(60, 30), (60, 48)], (170, 170, 170), 1.2, outline=None)       # parting
    # burn scar around his left eye
    c.clipped(lambda m: m.blob(FACE, 5, WHITE, outline=None),
              lambda l: l.blob([(62, 50), (84, 48), (86, 66), (70, 72), (64, 64)], 3, (170, 85, 85), outline=None))
    anime_eye(c, 47, 61, (170, 170, 170), rx=6.5, ry=7.5, lid=0.32)
    anime_eye(c, 73, 61, (0, 170, 170), rx=6.5, ry=7.5, lid=0.32)
    c.line([(53, 76), (66, 75.5)], INK, 2, outline=None)                    # calm, flat mouth
    return c


ICE = (170, 255, 255)


def shoto():
    c = Canvas(HERO_W, HERO_H)
    # ice crystals rising behind his right side, flames off his left hand
    for x, h in ((6, 30), (14, 44), (22, 26)):
        c.blob([(x - 6, 110), (x, 110 - h), (x + 6, 110)], 0.5, ICE, lw=2)
        c.line([(x, 108), (x, 112 - h)], WHITE, 1.4, outline=None)
    c.blob(star(106, 62, 13, 7, 7, -0.3), 0.6, ORANGE)
    c.blob(star(106, 64, 7, 4, 7, -0.3), 0.5, (255, 255, 0), outline=None)
    stance(c, (0, 0, 85), WHITE, (0, 85, 170))
    c.line([(40, 76), (24, 88)], (0, 0, 85), 7)
    c.line([(80, 76), (96, 72)], (0, 0, 85), 7)
    c.blob(TORSO, 3, (0, 0, 85))
    harness = lambda l: (l.line([(44, 72), (58, 100)], WHITE, 3, outline=None),
                         l.line([(76, 72), (62, 100)], WHITE, 3, outline=None))
    c.clipped(lambda m: m.blob(TORSO, 3, WHITE, outline=None), harness)
    c.line([(46, 101), (74, 101)], WHITE, 3, lw=2)
    for x in (52, 68):
        c.d.rectangle([sc(x - 2.5), sc(97), sc(x + 2.5), sc(103)], fill=(170, 170, 170))
    c.line([(24, 88), (16, 100)], ICE, 6)                                    # frosted right arm
    fist(c, 14, 104, WHITE)
    c.line([(96, 72), (104, 62)], (0, 0, 85), 6)
    fist(c, 105, 60, WHITE)
    attach_head(c, shoto_head())
    return c


# --- Deku: messy green curls, freckles, green suit, red shoes, green lightning

DEKU_HAIR = (0, 85, 0)
DEKU_SUIT = (0, 85, 85)
SPARK = (0, 255, 0)


def deku_head():
    c = Canvas(HERO_W, HERO_H)
    tufts = []
    for i in range(17):
        a = math.radians(165 + i * 210 / 16)
        r = 44 if i % 2 == 0 else 33
        tufts.append((60 + r * math.cos(a), 52 + r * 0.9 * math.sin(a)))
    c.blob(tufts, 4, DEKU_HAIR, lw=3.5)
    for x0, y0, x1, y1 in ((40, 22, 44, 32), (58, 16, 58, 28), (76, 20, 72, 30)):
        c.line([(x0, y0), (x1, y1)], (0, 170, 85), 2, outline=None)
    c.blob(FACE, 5, SKIN, lw=3.5)
    fringe = [(32, 50), (34, 38), (60, 32), (86, 38), (88, 50), (80, 44), (72, 50), (64, 42),
              (56, 50), (48, 42), (40, 50)]
    c.blob(fringe, 2, DEKU_HAIR, lw=3.5)
    for side in (lambda p: p, mirror_x):
        (ex, ey), = side([(47, 62)])
        anime_eye(c, ex, ey, (0, 170, 0), rx=7.5, ry=9)
        c.line(side([(40, 51), (53, 52)]), INK, 2.2, outline=None)
        for fx, fy in side([(42, 71), (45, 73), (48, 71)]):                   # freckles
            c.ellipse(fx, fy, 0.9, 0.9, (170, 85, 85), outline=None)
    c.d.pieslice([sc(54), sc(70), sc(66), sc(80)], 0, 180, fill=INK)          # determined grin
    c.d.rectangle([sc(55), sc(75), sc(65), sc(76.5)], fill=WHITE)
    return c


def deku():
    c = Canvas(HERO_W, HERO_H)
    # One For All lightning crackling round the raised fist
    for path in (((106, 52), (102, 44), (108, 40), (104, 30)),
                 ((112, 58), (117, 52), (114, 46)),
                 ((96, 52), (90, 46), (94, 40), (88, 34)),
                 ((112, 66), (117, 70), (113, 76))):
        c.line(list(path), SPARK, 2.4, lw=1.5)
    stance(c, DEKU_SUIT, RED, WHITE)
    for x in (47, 73):
        c.ellipse(x, 111, 4, 3, BLACK, lw=1.5)                              # knee pads
    c.line([(40, 76), (24, 86)], DEKU_SUIT, 7)
    c.line([(80, 76), (95, 72)], DEKU_SUIT, 7)
    c.blob(TORSO, 3, DEKU_SUIT)
    lines = lambda l: (l.line([(60, 70), (60, 102)], (0, 170, 85), 2.5, outline=None),
                       l.line([(38, 84), (82, 84)], (0, 170, 85), 2, outline=None),
                       l.line([(44, 72), (52, 84)], BLACK, 2, outline=None),
                       l.line([(76, 72), (68, 84)], BLACK, 2, outline=None))
    c.clipped(lambda m: m.blob(TORSO, 3, WHITE, outline=None), lines)
    c.line([(46, 101), (74, 101)], (170, 170, 170), 3, lw=2)
    for x in (52, 68):
        c.d.rectangle([sc(x - 2.5), sc(97), sc(x + 2.5), sc(103)], fill=(170, 170, 0))
    c.line([(24, 86), (16, 100)], WHITE, 6)
    fist(c, 14, 104, WHITE)
    c.line([(95, 72), (102, 60)], WHITE, 6)
    fist(c, 103, 58, WHITE)
    c.line([(99, 64), (106, 60), (102, 57)], SPARK, 1.4, outline=None)     # lightning veins
    attach_head(c, deku_head())
    return c


# --- Ochako: brown bob, rosy cheeks, black and pink suit, floating

OCHAKO_HAIR = (170, 85, 0)
PINK = (255, 85, 170)


def ochako_head():
    c = Canvas(HERO_W, HERO_H)
    bob = [(30, 82), (22, 66), (24, 40), (36, 22), (60, 14), (84, 22), (96, 40), (98, 66),
           (90, 82), (84, 76), (86, 50), (34, 50), (36, 76)]
    c.blob(bob, 6, OCHAKO_HAIR, lw=3.5)
    c.blob(FACE, 5, SKIN, lw=3.5)
    fringe = [(30, 54), (32, 34), (60, 24), (88, 34), (90, 54), (84, 46), (76, 50), (70, 40),
              (60, 46), (50, 40), (44, 50), (36, 46)]
    c.blob(fringe, 1.5, OCHAKO_HAIR, lw=3.5)
    for side in (lambda p: p, mirror_x):
        c.blob(side([(30, 50), (36, 50), (38, 84), (31, 88)]), 1.5, OCHAKO_HAIR, lw=3)  # sidelocks
        (ex, ey), = side([(47, 62)])
        anime_eye(c, ex, ey, (170, 85, 0), rx=7.5, ry=9)
        (bx, by), = side([(44, 72)])
        c.ellipse(bx, by, 5, 3.5, BLUSH, outline=None)
    for x0, y0, x1, y1 in ((46, 28, 50, 38), (66, 26, 68, 36)):
        c.line([(x0, y0), (x1, y1)], (255, 170, 85), 2, outline=None)
    c.d.pieslice([sc(54), sc(71), sc(66), sc(81)], 0, 180, fill=INK)          # happy open smile
    c.ellipse(60, 78.5, 3, 1.6, (255, 85, 85), outline=None)
    return c


def ochako():
    c = Canvas(HERO_W, HERO_H)
    # zero-gravity rings round her feet, little stars floating up
    c.arc(60, 122, 26, 5, 0, 360, PINK, 1.6)
    for x, y, r in ((12, 70, 5), (104, 88, 4), (22, 52, 3), (100, 44, 4)):
        c.sparkle(x, y, r, (255, 255, 85))
    for hip, foot in (((52, 100), (44, 114)), ((68, 100), (74, 116))):
        c.line([hip, foot], BLACK, 9)
        c.ellipse(foot[0], foot[1] + 3, 7, 4.5, WHITE, lw=2)
        c.line([(foot[0] - 4, foot[1] + 1), (foot[0] + 4, foot[1] + 1)], PINK, 2, outline=None)
    c.line([(40, 76), (24, 70)], BLACK, 7)
    c.line([(80, 76), (96, 70)], BLACK, 7)
    c.blob(TORSO, 3, BLACK)
    panels = lambda l: (l.blob([(48, 72), (72, 72), (66, 86), (54, 86)], 2, PINK, outline=None),
                        l.line([(44, 96), (76, 96)], PINK, 3, outline=None))
    c.clipped(lambda m: m.blob(TORSO, 3, WHITE, outline=None), panels)
    c.line([(46, 101), (74, 101)], WHITE, 3, lw=2)
    c.ellipse(60, 101, 3, 3, PINK, lw=2)
    for elbow, hand in (((24, 70), (12, 62)), ((96, 70), (108, 62))):          # arms up, open hands
        c.line([elbow, hand], WHITE, 6)
        c.ellipse(hand[0], hand[1] - 2, 5.5, 5.5, WHITE)
        for dx in (-2.5, 0, 2.5):
            c.ellipse(hand[0] + dx, hand[1] - 6, 1.3, 1.3, PINK, outline=None)  # finger pads
    attach_head(c, ochako_head())
    return c


HEROES = {"bakugo": bakugo, "kirishima": kirishima, "shoto": shoto, "deku": deku, "ochako": ochako}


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
    sprites = [(name, sticker(pebbleize(fn().img, HERO_SCALE))) for name, fn in HEROES.items()]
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
