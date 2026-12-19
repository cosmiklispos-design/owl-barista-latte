#!/usr/bin/env python3
"""A sleepy owl barista, painted with pure-stdlib primitives.

Draws at 2x and box-downsamples to a 1024x1024 PNG, encoded by hand.
No dependencies, no network, deterministic.
"""
import math
import os
import random
import struct
import zlib

S = 2
N = 1024 * S
buf = bytearray(N * N * 3)


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x1, x2, c):
    y = int(round(y * S)); x1 = int(round(x1 * S)); x2 = int(round(x2 * S))
    if y < 0 or y >= N:
        return
    x1 = max(0, x1); x2 = min(N - 1, x2)
    if x2 < x1:
        return
    o = (y * N + x1) * 3
    buf[o:o + (x2 - x1 + 1) * 3] = bytes(c) * (x2 - x1 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy / S, x, x + w, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        y = yy / S
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x1, y1, x2, y2, w, c):
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d * w / 2, dx / d * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c); circle(x2, y2, w / 2, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        circle(cx, cy, r, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(12, int(abs(a1 - a0) * max(rx, ry) / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def blob(cx, cy, rx, ry, wobble, phase, c):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        k = 1 + sum(w * math.sin(f * a + phase) for f, w in wobble)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    poly(pts, c)
    return pts


# Stroke letters (unit box), only what the captions need.
LETTERS = {
    "T": [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    "A": [[(0, 1), (.5, 0), (1, 1)], [(.24, .66), (.76, .66)]],
    "D": [[(0, 0), (0, 1)], [(0, 0), (.55, 0), (.95, .3), (.95, .7), (.55, 1), (0, 1)]],
    "F": [[(1, 0), (0, 0), (0, 1)], [(0, .5), (.72, .5)]],
    "I": [[(.2, 0), (.8, 0)], [(.5, 0), (.5, 1)], [(.2, 1), (.8, 1)]],
    "R": [[(0, 1), (0, 0), (.62, 0), (.95, .24), (.62, .5), (0, .5)],
          [(.55, .5), (1, 1)]],
    "S": [[(.92, .18), (.55, 0), (.15, .18), (.15, .42), (.85, .6),
           (.85, .84), (.45, 1), (.08, .82)]],
    "Y": [[(0, 0), (.5, .45), (1, 0)], [(.5, .45), (.5, 1)]],
    "Z": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "-": [[(.15, .55), (.85, .55)]],
    "!": [[(.5, 0), (.5, .68)]],
}


def text(x, y, s, size, c, w=9):
    cx = x
    for ch in s:
        if ch == " ":
            cx += size * .55; continue
        # Unknown glyphs are skipped (keeping their advance) instead of
        # raising KeyError and losing the whole picture.
        for stroke in LETTERS.get(ch.upper(), []):
            for a, b in zip(stroke, stroke[1:]):
                line(cx + a[0] * size * .72, y + a[1] * size,
                     cx + b[0] * size * .72, y + b[1] * size, w, c)
        if ch == "!":
            circle(cx + size * .36, y + size * .95, w * .62, c)
        cx += size * .92


def write_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * N * 3; r1 = (2 * y + 1) * N * 3
        for x in range(1024):
            o = x * 6
            for ch in range(3):
                raw.append((buf[r0 + o + ch] + buf[r0 + o + 3 + ch] +
                            buf[r1 + o + ch] + buf[r1 + o + 3 + ch] + 2) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def heart(cx, cy, size, skew, c, yscale=1.0):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        x = 16 * math.sin(a) ** 3
        y = (13 * math.cos(a) - 5 * math.cos(2 * a)
             - 2 * math.cos(3 * a) - math.cos(4 * a))
        # Crooked on purpose: shear grows toward the tip, left lobe plumper.
        pts.append((cx + (x + skew * (8 - y)) * size / 16,
                    cy - y * size * yscale / 16))
    poly(pts, c)


def scene():
    rng = random.Random(20261221)
    cream = (255, 241, 214); ink = (62, 44, 38)
    # Cozy cafe wall at dawn, teal deepening downward.
    for i in range(64):
        rect(0, i * 16, 1024, 16, mix((255, 231, 196), (214, 168, 128), i / 63))
    # Arched window, first light, a moon that has not clocked out yet.
    blob(180, 250, 132, 190, [(2, .02)], .4, (110, 72, 52))
    blob(180, 250, 114, 172, [(2, .02)], .4, (255, 205, 148))
    circle(128, 168, 34, (255, 246, 214))
    circle(146, 158, 30, (255, 205, 148))
    ellipse(198, 392, 92, 46, (238, 164, 104))
    rect(172, 84, 14, 332, (110, 72, 52)); rect(70, 246, 220, 14, (110, 72, 52))
    # Menu board with chalk squiggles and a crooked heart.
    rrect(690, 76, 282, 252, 18, (74, 58, 50))
    rrect(706, 92, 250, 220, 12, (58, 74, 70))
    for i, w in enumerate([150, 196, 118, 176]):
        line(736, 138 + i * 42, 736 + w, 138 + i * 42, 9, (232, 240, 232))
        circle(736 + w + 26, 138 + i * 42, 7, (240, 196, 92))
    heart(892, 272, 34, .55, (255, 170, 150))
    # Hanging lamps.
    for x in (648,):
        line(x, 0, x, 96, 7, ink)
        poly([(x - 52, 150), (x + 52, 150), (x + 24, 94), (x - 24, 94)],
             (196, 84, 76))
        circle(x, 158, 20, (255, 224, 150))
        ellipse(x, 196, 74, 30, (255, 226, 168))
    # Clock reading just past six: far too early for an owl.
    circle(548, 138, 50, (255, 250, 238)); arc(548, 138, 45, 45, 0, math.pi * 2, 8, ink)
    line(548, 138, 548, 104, 8, ink); line(548, 138, 572, 150, 8, ink)
    circle(548, 138, 7, (196, 84, 76))
    # Shelf of cups.
    rect(56, 486, 300, 16, (110, 72, 52))
    for x, col in [(84, (224, 122, 90)), (168, (122, 178, 160)), (252, (240, 196, 92))]:
        rrect(x, 438, 62, 48, 10, col)
        arc(x + 66, 462, 16, 15, -math.pi / 2, math.pi / 2, 8, col)
    # Counter.
    rect(0, 806, 1024, 218, (146, 92, 62))
    for i in range(7):
        rect(0, 806 + i * 32, 1024, 4, (122, 74, 48))
    rect(0, 776, 1024, 34, (96, 60, 42))
    ellipse(500, 952, 360, 44, (122, 74, 48))

    # --- The owl: tiny, ruffled, one eye still negotiating. ---
    brown = (150, 102, 72); brown_d = (116, 76, 52); belly = (255, 236, 204)
    # Feet on tiptoe on a stool behind the counter.
    line(356, 806, 348, 884, 26, (240, 170, 70)); line(452, 806, 466, 884, 26, (240, 170, 70))
    for cx in (342, 472):
        for dx in (-26, 0, 26):
            line(cx, 884, cx + dx, 906, 13, (240, 170, 70))
    rrect(286, 902, 250, 26, 12, (110, 72, 52))
    line(316, 928, 300, 1000, 18, (110, 72, 52)); line(506, 928, 522, 1000, 18, (110, 72, 52))
    # Round body with scalloped belly feathers.
    blob(404, 600, 196, 238, [(2, .03), (3, .018)], .9, brown)
    blob(404, 656, 142, 172, [(2, .03)], .9, belly)
    for row in range(4):
        for col in range(4):
            x = 318 + col * 58 + (29 if row % 2 else 0); y = 596 + row * 52
            if (x - 404) ** 2 / 128 ** 2 + (y - 656) ** 2 / 158 ** 2 < 1:
                arc(x, y, 26, 18, .1 * math.pi, .9 * math.pi, 6, (232, 200, 156))
    # Cafe apron over the belly, pocket with a spoon.
    poly([(308, 560), (500, 560), (530, 806), (278, 806)], (122, 178, 160))
    poly([(308, 560), (500, 560), (508, 622), (300, 622)], (104, 158, 142))
    rrect(362, 700, 86, 72, 12, (104, 158, 142))
    line(428, 700, 446, 648, 9, (196, 204, 208)); ellipse(450, 640, 13, 18, (226, 234, 238))
    heart(404, 664, 22, .15, (255, 250, 238))
    # Ear tufts, thoroughly ruffled.
    for cx, flip in [(272, -1), (536, 1)]:
        for k in range(3):
            poly([(cx, 402 - k * 8), (cx + flip * (66 - k * 14), 322 - k * 26),
                  (cx + flip * 30, 428 - k * 6)], brown_d)
    # Face disc.
    blob(404, 452, 158, 138, [(2, .025)], 1.4, (255, 244, 220))
    # Left eye wide and hopeful; right eye half-shut, lid heavy.
    ellipse(344, 448, 42, 50, (255, 255, 255))
    ellipse(352, 452, 23, 30, ink); circle(360, 438, 9, (255, 255, 255))
    ellipse(468, 452, 42, 44, (255, 255, 255))
    ellipse(474, 466, 21, 24, ink); circle(481, 456, 7, (255, 255, 255))
    # Heavy lid sliding down over the right eye, lashes drooping.
    blob(468, 428, 47, 27, [(2, .05)], .7, brown)
    arc(468, 446, 44, 26, .05 * math.pi, .95 * math.pi, 7, brown_d)
    for dx in (-28, -9, 11, 30):
        line(468 + dx, 466, 468 + dx * 1.12, 480, 5, brown_d)
    # Raised brow over the awake eye; beak in a tiny determined 'o'.
    arc(344, 388, 38, 20, math.pi * 1.12, math.pi * 1.82, 9, brown_d)
    poly([(388, 492), (422, 492), (405, 522)], (240, 170, 70))
    ellipse(302, 512, 30, 17, (255, 164, 148)); ellipse(510, 512, 30, 17, (255, 164, 148))
    # Sleepy Z's drifting from the droopy side.
    text(572, 348, "Z", 40, (110, 130, 160), 8)
    text(618, 292, "Z", 52, (110, 130, 160), 9)
    # Tiny barista cap, slipping over one tuft.
    blob(348, 330, 92, 44, [(2, .05)], .5, (196, 84, 76))
    poly([(262, 344), (434, 330), (438, 362), (266, 376)], (168, 62, 56))

    # Left wing braced on the counter; right wing pouring.
    blob(232, 640, 52, 118, [(3, .06)], .8, brown_d)
    arc(232, 640, 34, 88, .3, math.pi * 1.5, 7, brown)
    poly([(532, 556), (648, 492), (692, 532), (578, 646), (540, 622)], brown_d)
    arc(606, 560, 52, 30, -.4, 1.5, 7, brown)  # feather sweep

    # --- The mug: enormous, foreground, the whole point. ---
    ellipse(760, 912, 216, 34, (96, 60, 42))  # saucer shadow
    ellipse(760, 896, 222, 38, (226, 234, 238))
    ellipse(760, 888, 222, 38, (255, 252, 246))
    # Mug body, cream ceramic with a teal band.
    poly([(592, 640), (928, 640), (902, 872), (618, 872)], (255, 250, 240))
    poly([(592, 640), (928, 640), (920, 716), (600, 716)], (122, 178, 160))
    arc(760, 800, 150, 78, .08 * math.pi, .92 * math.pi, 7, (232, 220, 200))
    # Handle.
    arc(946, 756, 58, 84, -math.pi * .52, math.pi * .52, 30, (255, 250, 240))
    arc(946, 756, 58, 84, -math.pi * .52, math.pi * .52, 9, (232, 220, 200))
    # Coffee surface and the crooked heart, hero of the piece.
    ellipse(760, 640, 168, 52, (96, 58, 38))
    ellipse(760, 634, 154, 44, (122, 76, 48))
    heart(756, 638, 58, .38, (255, 244, 224), yscale=.58)
    arc(706, 620, 38, 13, math.pi * 1.05, math.pi * 1.65, 6, (255, 244, 224))
    # Drips that escaped onto the saucer.
    ellipse(612, 900, 26, 9, (122, 76, 48)); ellipse(884, 906, 18, 7, (122, 76, 48))

    # Milk pitcher in the pouring wing, stream landing in the heart.
    poly([(622, 462), (744, 434), (728, 552), (646, 566)], (196, 204, 208))
    poly([(622, 462), (744, 434), (740, 470), (630, 496)], (226, 234, 238))
    poly([(744, 434), (790, 462), (742, 492)], (196, 204, 208))  # spout
    arc(626, 512, 32, 40, math.pi * .55, math.pi * 1.5, 13, (170, 180, 186))
    ellipse(684, 448, 58, 15, (255, 252, 246))  # milk surface
    blob(668, 540, 40, 34, [(3, .09)], 1.9, brown_d)  # wingtip gripping
    # The pour: a wobbling white ribbon, slightly off target, corrected.
    pts = [(784, 468), (788, 526), (776, 580), (766, 618)]
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], 11, (255, 252, 246))
    circle(764, 626, 10, (255, 252, 246))
    for x, y in [(742, 600), (792, 566), (806, 616)]:
        circle(x, y, 6, (255, 252, 246))
    # Steam curls rising off the finished heart.
    for x, y in [(676, 580), (848, 580)]:
        pts = [(x + 15 * math.sin(i / 5), y - i * 9) for i in range(10)]
        for a, b in zip(pts, pts[1:]):
            line(a[0], a[1], b[0], b[1], 8, (255, 248, 236))

    # Croissant on a plate, beans scattered like confetti.
    ellipse(150, 908, 118, 26, (255, 252, 246))
    blob(150, 876, 92, 40, [(3, .1)], .6, (222, 158, 84))
    for dx in (-52, -18, 18, 52):
        arc(150 + dx, 874, 20, 30, math.pi * .6, math.pi * 1.45, 7, (186, 116, 56))
    for _ in range(26):
        x = rng.uniform(60, 980); y = rng.uniform(830, 990)
        if (abs(x - 760) > 240 or y > 940) and not (x < 290 and y < 945) and not (280 < x < 545 and y < 945):
            ellipse(x, y, 13, 9, (96, 58, 38))
            line(x - 8, y, x + 8, y, 3, (62, 38, 26))
    # Speech bubble: pride, barely awake.
    blob(222, 142, 198, 84, [(2, .04)], .8, (255, 253, 248))
    poly([(316, 206), (386, 312), (388, 198)], (255, 253, 248))
    text(66, 114, "FIRST TRY!", 50, ink, 10)
    # Sparkles around the crooked heart.
    for x, y, r in [(560, 640, 24), (962, 600, 26), (610, 420, 18)]:
        poly([(x, y - r), (x + r * .28, y - r * .28), (x + r, y),
              (x + r * .28, y + r * .28), (x, y + r), (x - r * .28, y + r * .28),
              (x - r, y), (x - r * .28, y - r * .28)], (255, 205, 72))

def main():
    scene()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = "output/entry.png"
        size = write_png(out)
    print(f"wrote {out} (1024x1024, {size} bytes)")


if __name__ == "__main__":
    main()
