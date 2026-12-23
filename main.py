"""Clearly innocent: a cat beside a mug it definitely did not knock over.

Pure standard library. Draws at 2x, box-downsamples, writes a 1024x1024
PNG to /output/entry.png (falling back to ./output locally).
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024 * S
buf = bytearray(W * H * 3)


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i:i + 3] = bytes(c)
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c, a=1.0):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    if a >= 1.0:
        row = bytes(c) * max(0, x1 - x0)
        for y in range(max(0, y0), min(H, y1)):
            i = (y * W + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                blend(x, y, c, a)


def vgrad(y0, y1, top, bot):
    for yy in range(int(y0 * S), int(y1 * S)):
        t = (yy / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        row = bytes(c) * W
        i = yy * W * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int((cx - dx) * S), int((cx + dx) * S)
        if a >= 1.0:
            row = bytes(c) * max(0, x1 - x0)
            i = (yy * W + x0) * 3
            buf[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                blend(x, yy, c, a)


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = int(xs[i] * S), int(xs[i + 1] * S)
            if a >= 1.0:
                row = bytes(c) * max(0, x1 - x0)
                j = (yy * W + x0) * 3
                buf[j:j + len(row)] = row
            else:
                for x in range(x0, x1):
                    blend(x, yy, c, a)


def line(x0, y0, x1, y1, w, c, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c, alpha)
        prev = p


def pawprint(cx, cy, scale, c, a=1.0, rot=0.0):
    ellipse(cx, cy + 12 * scale, 17 * scale, 13 * scale, c, a)
    for dx, dy in ((-24, -6), (-8, -16), (8, -16), (24, -6)):
        ellipse(cx + dx * scale, cy + dy * scale, 7.5 * scale, 10 * scale, c, a)


# palette
CREAM = (255, 243, 222)
ORANGE = (232, 135, 58)
ORANGE_D = (198, 102, 38)
ORANGE_L = (246, 168, 92)
PINK = (244, 150, 150)
DARK = (52, 36, 28)
COFFEE = (90, 50, 32)
COFFEE_L = (133, 82, 52)
TEAL = (38, 138, 140)


def draw():
    # room: warm wall, arch of morning light, wooden table
    vgrad(0, 700, (250, 222, 182), (243, 185, 138))
    ellipse(430, 430, 360, 360, (255, 236, 198), 0.75)
    ellipse(430, 430, 300, 300, (255, 244, 214), 0.8)
    # shelf with a tiny plant, top-left
    rect(60, 196, 300, 212, (150, 94, 58))
    poly([(120, 196), (132, 150), (196, 150), (208, 196)], (190, 96, 62))
    for dx, dy, r in ((-28, -52, 26), (0, -72, 30), (30, -50, 24), (-6, -38, 24)):
        ellipse(164 + dx, 150 + dy, r, r * 0.72, (84, 150, 92))
    # hanging plant, top-right
    line(905, 0, 905, 92, 4, (150, 94, 58))
    poly([(852, 92), (958, 92), (936, 158), (874, 158)], (190, 96, 62))
    for dx, dy, r in ((-52, 30, 24), (-30, 66, 20), (48, 38, 24), (26, 78, 18), (0, 26, 26)):
        ellipse(905 + dx, 120 + dy, r, r * 0.8, (74, 140, 86))
    # table
    vgrad(700, 1024, (172, 106, 62), (128, 74, 42))
    rect(0, 700, 1024, 716, (196, 128, 78))
    for y in (790, 880, 965):
        line(0, y, 1024, y, 3, (110, 64, 36), 0.55)
    for x, y in ((140, 745), (560, 835), (880, 925), (300, 930)):
        ellipse(x, y, 34, 6, (110, 64, 36), 0.35)

    # soft shadows
    ellipse(405, 888, 265, 42, (90, 50, 28), 0.35)
    ellipse(790, 862, 220, 36, (90, 50, 28), 0.35)

    # ---- the spill (drawn before the mug so the mug sits in it) ----
    for cx, cy, rx, ry in ((735, 838, 215, 52), (640, 818, 120, 38),
                           (845, 812, 110, 34), (700, 872, 150, 34),
                           (575, 848, 62, 22), (920, 845, 58, 20)):
        ellipse(cx, cy, rx, ry, COFFEE)
    for cx, cy, rx, ry in ((700, 822, 120, 18), (820, 800, 60, 12), (620, 806, 48, 10)):
        ellipse(cx, cy, rx, ry, COFFEE_L, 0.8)
    arc(690, 830, 130, 30, math.radians(195), math.radians(300), 7, (255, 240, 220), 0.5)
    arc(845, 838, 80, 20, math.radians(200), math.radians(285), 6, (255, 240, 220), 0.45)
    for cx, cy, r in ((520, 800, 13), (555, 872, 10), (955, 790, 12),
                      (975, 880, 9), (640, 905, 11), (470, 845, 8)):
        ellipse(cx, cy, r, r * 0.62, COFFEE)
    pawprint(712, 878, 1.25, (186, 130, 88), 0.95)   # evidence, in the spill

    # ---- the toppled mug, lying on its side, mouth toward the cat ----
    # handle, poking up at the back
    arc(892, 730, 58, 66, math.radians(-95), math.radians(105), 30, TEAL)
    arc(892, 730, 58, 66, math.radians(-95), math.radians(105), 14, (28, 110, 112))
    # body: a tapered cylinder seen from the side
    poly([(662, 656), (884, 678), (884, 806), (662, 834)], TEAL)
    poly([(662, 656), (884, 678), (884, 722), (662, 702)], (86, 178, 178))
    poly([(662, 786), (884, 766), (884, 806), (662, 834)], (28, 110, 112))
    # a cream stripe with dots (no lettering, just decoration)
    poly([(724, 663), (772, 667), (772, 820), (724, 825)], CREAM)
    for cy in (712, 744, 776):
        ellipse(748, cy, 11, 11, TEAL)
    # open mouth: rim, dark coffee inside, one drip escaping
    ellipse(662, 745, 40, 92, CREAM)
    ellipse(657, 745, 31, 80, COFFEE)
    ellipse(650, 706, 14, 36, COFFEE_L, 0.85)
    line(642, 826, 628, 858, 15, COFFEE)
    ellipse(626, 864, 13, 9, COFFEE)

    # ---- the cat: prim, wide-eyed, halo slightly askew ----
    # tail curling around the front, tip striped
    arc(430, 838, 235, 62, math.radians(8), math.radians(168), 46, ORANGE)
    for t in (0.25, 0.45, 0.65):
        ang = math.radians(8 + 160 * t)
        x, y = 430 + 235 * math.cos(ang), 838 + 62 * math.sin(ang)
        line(x, y - 20, x + 6, y + 20, 13, ORANGE_D, 0.8)
    # haunches and body
    ellipse(268, 782, 105, 118, ORANGE)
    ellipse(540, 782, 105, 118, ORANGE)
    ellipse(404, 668, 196, 218, ORANGE)
    ellipse(404, 716, 122, 158, CREAM)                    # belly
    for yy in (580, 632, 684):                            # flank stripes
        line(228, yy, 272, yy + 16, 13, ORANGE_D, 0.8)
        line(580, yy, 536, yy + 16, 13, ORANGE_D, 0.8)
    # front legs pressed together, paws side by side like a choirboy
    ellipse(356, 788, 44, 104, ORANGE_L)
    ellipse(452, 788, 44, 104, ORANGE_L)
    ellipse(352, 884, 52, 30, CREAM)
    ellipse(456, 884, 52, 30, CREAM)
    for px in (352, 456):
        for dx in (-18, 0, 18):
            line(px + dx, 866, px + dx, 884, 4, (210, 170, 140))
    ellipse(478, 878, 26, 16, COFFEE, 0.75)               # coffee on one paw

    # ears
    poly([(268, 322), (246, 168), (392, 238)], ORANGE)
    poly([(540, 322), (562, 168), (416, 238)], ORANGE)
    poly([(282, 292), (270, 204), (358, 246)], PINK)
    poly([(526, 292), (538, 204), (450, 246)], PINK)
    # head
    ellipse(404, 408, 192, 178, ORANGE)
    ellipse(404, 352, 170, 128, ORANGE_L, 0.55)
    for dx in (-62, 0, 62):                               # forehead stripes
        line(404 + dx, 244, 404 + dx * 1.15, 292, 15, ORANGE_D, 0.9)
    for sx in (-1, 1):                                    # cheek stripes
        for i, yy in enumerate((420, 458, 496)):
            line(404 + sx * 182, yy, 404 + sx * 138, yy + 8, 12, ORANGE_D, 0.8)
    # muzzle
    ellipse(404, 500, 118, 80, CREAM)
    poly([(384, 466), (424, 466), (404, 490)], (232, 110, 120))
    arc(382, 496, 24, 18, math.radians(15), math.radians(160), 6, DARK)
    arc(426, 496, 24, 18, math.radians(20), math.radians(165), 6, DARK)
    # enormous innocent eyes, pupils slid sideways toward the mug
    for ex in (322, 486):
        ellipse(ex, 402, 47, 58, (255, 255, 255))
        ellipse(ex + 13, 408, 30, 40, (66, 120, 64))
        ellipse(ex + 16, 410, 17, 27, DARK)
        ellipse(ex + 8, 390, 10, 13, (255, 255, 255))
        ellipse(ex + 24, 428, 6, 8, (255, 255, 255), 0.9)
        arc(ex, 402, 47, 58, math.radians(180), math.radians(360), 7, DARK, 0.85)
    # raised brows: who, me?
    arc(322, 330, 42, 26, math.radians(200), math.radians(335), 9, ORANGE_D)
    arc(486, 330, 42, 26, math.radians(205), math.radians(340), 9, ORANGE_D)
    # blush and whiskers
    ellipse(268, 492, 34, 20, PINK, 0.55)
    ellipse(540, 492, 34, 20, PINK, 0.55)
    for sx in (-1, 1):
        for dy, tilt in ((-16, -26), (2, -4), (20, 18)):
            line(404 + sx * 78, 492 + dy, 404 + sx * 218, 492 + dy + tilt,
                 4, (255, 250, 240), 0.9)
    # the halo, tilted, because of course
    arc(404, 196, 104, 26, 0, math.radians(360), 13, (250, 196, 64))
    arc(404, 196, 104, 26, math.radians(180), math.radians(330), 13, (255, 224, 130))


def save_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = "output/entry.png"
    save_png(path)


if __name__ == "__main__":
    main()
