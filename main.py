#!/usr/bin/env python3
"""Loaf Achieved - a flour-dusted robot hoists its first sourdough.

Pure stdlib raster painter: scanline shapes, soft alpha shading and a
deterministic speckle pass, encoded as a 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


def blend(i, col, a):
    if a >= 255:
        px[i], px[i + 1], px[i + 2] = col
    elif a > 0:
        inv = 255 - a
        px[i] = (col[0] * a + px[i] * inv) // 255
        px[i + 1] = (col[1] * a + px[i + 1] * inv) // 255
        px[i + 2] = (col[2] * a + px[i + 2] * inv) // 255


def put(x, y, col, a=255):
    if 0 <= x < W and 0 <= y < H:
        blend((y * W + x) * 3, col, a)


def hline(x0, x1, y, col, a=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    if a >= 255:
        px[base:base + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            blend((y * W + x) * 3, col, a)


def rect(x0, y0, x1, y1, col, a=255):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        hline(x0, x1, y, col, a)


def ellipse(cx, cy, rx, ry, col, a=255):
    y0 = max(0, int(cy - ry)); y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hline(cx - dx, cx + dx, y, col, a)


def soft_ellipse(cx, cy, rx, ry, col, a=120, steps=7):
    for s in range(steps, 0, -1):
        f = s / steps
        ellipse(cx, cy, rx * f, ry * f, col, int(a / steps) + 4)


def rot_ellipse(cx, cy, rx, ry, ang, col, a=255):
    # scanline: solve the rotated-ellipse quadratic for x on each row
    ca, sa = math.cos(ang), math.sin(ang)
    ext = math.sqrt(rx * rx + ry * ry)
    y0 = max(0, int(cy - ext)); y1 = min(H - 1, int(cy + ext))
    qa = (ca / rx) ** 2 + (sa / ry) ** 2
    for y in range(y0, y1 + 1):
        dy = y - cy
        qb = 2 * dy * ca * sa * (1 / (rx * rx) - 1 / (ry * ry))
        qc = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
        disc = qb * qb - 4 * qa * qc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        hline(cx + (-qb - root) / (2 * qa), cx + (-qb + root) / (2 * qa), y, col, a)


def polygon(pts, col, a=255):
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys))); y1 = min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]; x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i], xs[i + 1], y, col, a)


def capsule(x1, y1, x2, y2, r, col, a=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(3.0, r * 0.75)))
    for s in range(steps + 1):
        t = s / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col, a)


def arc(cx, cy, rx, ry, a0, a1, r, col, alpha=255):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    prev = None
    for s in range(steps + 1):
        t = a0 + (a1 - a0) * s / steps
        x = cx + rx * math.cos(t); y = cy + ry * math.sin(t)
        if prev:
            capsule(prev[0], prev[1], x, y, r, col, alpha)
        prev = (x, y)


def rrect(x0, y0, x1, y1, r, col, a=255):
    rect(x0 + r, y0, x1 - r, y1, col, a)
    rect(x0, y0 + r, x1, y1 - r, col, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, a)


def lerp_col(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# deterministic speckle source
_seed = [987654321]


def rnd():
    _seed[0] = (_seed[0] * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed[0] / 0x7FFFFFFF


def speckle(cx, cy, rx, ry, n, col, a, rmax=3.0):
    for _ in range(n):
        ang = rnd() * 6.28318
        rad = math.sqrt(rnd())
        x = cx + math.cos(ang) * rad * rx
        y = cy + math.sin(ang) * rad * ry
        r = 0.8 + rnd() * rmax
        aa = int(a * (0.4 + 0.6 * rnd()))
        if r < 2.0:
            put(int(x), int(y), col, aa)
            put(int(x) + 1, int(y), col, aa // 2)
        else:
            ellipse(x, y, r, r * 0.8, col, aa)


def flour_cloud(cx, cy, scale, a=200):
    white = C("fffaf0"); shade = C("e9dcc8")
    puffs = [(-52, 8, 46, 30), (-18, -16, 52, 38), (24, -10, 48, 34),
             (56, 10, 40, 26), (0, 16, 58, 30)]
    for dx, dy, rx, ry in puffs:
        soft_ellipse(cx + dx * scale, cy + dy * scale, rx * scale, ry * scale, shade, a // 2)
    for dx, dy, rx, ry in puffs:
        soft_ellipse(cx + dx * scale, cy + (dy - 6) * scale, rx * 0.92 * scale,
                     ry * 0.92 * scale, white, a)


def sparkle(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], col, 235)


def kitchen():
    top, bot = C("ffe7ba"), C("f4b57e")
    for y in range(H):
        hline(0, W - 1, y, lerp_col(top, bot, y / H))
    # warm radial glow behind the hero
    soft_ellipse(512, 500, 520, 520, C("fff3d0"), 150, steps=10)
    # wall tiles, faint
    for y in range(90, 800, 92):
        rect(0, y, W, y + 3, C("e2a06b"), 70)
    for x in range(40, W, 128):
        rect(x, 0, x + 3, 800, C("e2a06b"), 45)
    # arched morning window, left
    rrect(66, 96, 322, 540, 90, C("8a5a34"))
    rrect(84, 114, 304, 522, 76, C("ffeec4"))
    ellipse(194, 300, 104, 190, C("fff7da"))
    ellipse(150, 218, 52, 52, C("ffd76e"))
    soft_ellipse(150, 218, 92, 92, C("ffe9a0"), 160)
    polygon([(84, 430), (170, 350), (240, 420), (304, 360), (304, 522), (84, 522)], C("b9d9a8"), 200)
    rect(186, 114, 202, 522, C("8a5a34"))
    rect(84, 300, 304, 316, C("8a5a34"))
    # light shaft
    polygon([(300, 180), (760, 560), (880, 760), (330, 470)], C("fff0bc"), 46)
    # shelf with jars, right (one supporting element)
    rect(716, 252, 968, 272, C("8a5a34"))
    rect(716, 252, 968, 260, C("a9743f"))
    for jx, jh, jc in ((748, 74, "d95f43"), (812, 96, "3f8f86"), (884, 66, "e9b44c")):
        rrect(jx, 252 - jh, jx + 52, 252, 10, C(jc))
        rect(jx + 6, 252 - jh - 12, jx + 46, 252 - jh + 2, C("6e4525"))
        rect(jx + 8, 252 - jh + 14, jx + 18, 240, C("ffffff"), 70)
    # hanging herb pot
    capsule(920, 0, 920, 84, 3, C("6e4525"))
    polygon([(886, 84), (954, 84), (940, 140), (900, 140)], C("c4553b"))
    for dx, dy in ((-24, -18), (0, -34), (24, -16), (-12, -30), (14, -30)):
        ellipse(920 + dx, 84 + dy, 17, 24, C("5d9c59"))
    # counter: the tiny robot stands ON it, proudly
    rect(0, 902, W, H, C("9a6436"))
    rect(0, 902, W, 930, C("c98d4e"))
    rect(0, 966, W, 971, C("7d4f27"), 160)
    for i in range(30):
        y = 940 + rnd() * 76
        x = rnd() * W
        capsule(x, y, x + 60 + rnd() * 140, y + (rnd() - 0.5) * 8, 2, C("7d4f27"), 90)
    speckle(512, 916, 520, 22, 220, C("fff6e2"), 110, 2.4)  # flour on counter
    # tipped flour sack, lower left, on the counter
    polygon([(84, 1010), (128, 918), (228, 918), (262, 1010)], C("e8d3ac"))
    polygon([(128, 918), (228, 918), (216, 952), (140, 952)], C("f7ecd2"))
    ellipse(176, 978, 30, 22, C("c4553b"))
    ellipse(176, 978, 20, 14, C("e8d3ac"))
    flour_cloud(282, 992, 0.65, 190)
    # mixing bowl, lower right
    ellipse(866, 946, 92, 26, C("3f8f86"))
    polygon([(774, 946), (958, 946), (920, 1014), (812, 1014)], C("357a72"))
    ellipse(866, 942, 80, 19, C("fffaf0"))
    capsule(916, 918, 966, 856, 9, C("a9743f"))
    ellipse(970, 850, 20, 14, C("bd8448"))


def stool_and_shadow():
    soft_ellipse(512, 916, 270, 30, C("5e3a1c"), 160)


def arms_behind():
    teal, dark = C("3f8f86"), C("2c655e")
    # raised arms OUTSIDE the silhouette, up to the board ends
    capsule(392, 722, 264, 352, 36, dark)
    capsule(392, 722, 264, 352, 28, teal)
    capsule(632, 722, 762, 424, 36, dark)
    capsule(632, 722, 762, 424, 28, teal)
    # elbow rivets
    ellipse(320, 540, 16, 16, C("e9b44c"))
    ellipse(706, 576, 16, 16, C("e9b44c"))
    speckle(320, 500, 40, 130, 90, C("ffffff"), 180, 3)
    speckle(706, 540, 40, 120, 90, C("ffffff"), 180, 3)


def body():
    teal, dark = C("45a398"), C("2c655e")
    # torso
    polygon([(384, 690), (640, 690), (682, 876), (342, 876)], dark)
    polygon([(396, 690), (628, 690), (666, 876), (358, 876)], teal)
    ellipse(512, 700, 120, 42, teal)
    # apron
    polygon([(430, 706), (594, 706), (634, 876), (390, 876)], C("fdf3dc"))
    polygon([(438, 706), (586, 706), (596, 770), (428, 770)], C("f3e2bc"))
    capsule(452, 706, 472, 652, 10, C("fdf3dc"))
    capsule(572, 706, 552, 652, 10, C("fdf3dc"))
    # apron heart pocket + spoon
    rrect(466, 792, 558, 862, 16, C("f3d9a4"))
    capsule(540, 800, 566, 748, 7, C("a9743f"))
    ellipse(570, 740, 15, 20, C("c9ccd4"))
    ellipse(512, 826, 17, 15, C("d95f43"))
    polygon([(496, 830), (528, 830), (512, 854)], C("d95f43"))
    # flour dust all over the apron
    speckle(512, 790, 104, 88, 340, C("ffffff"), 210, 4.2)
    flour_cloud(452, 852, 0.5, 150)
    flour_cloud(586, 742, 0.42, 140)
    # legs + proud tiptoe boots on the counter
    capsule(466, 872, 454, 896, 20, dark)
    capsule(558, 872, 586, 884, 20, dark)
    ellipse(440, 900, 48, 19, C("d95f43"))            # planted boot
    rect(398, 900, 486, 914, C("a83e28"))
    rot_ellipse(608, 886, 48, 19, -0.5, C("d95f43"))  # tiptoe boot
    ellipse(644, 906, 16, 11, C("a83e28"))


def head():
    cream, shade, teal = C("fdf6e3"), C("ecd9b4"), C("3f8f86")
    # side ear caps
    ellipse(318, 566, 44, 58, C("2c655e"))
    ellipse(318, 566, 34, 48, teal)
    ellipse(318, 566, 16, 16, C("e9b44c"))
    ellipse(706, 566, 44, 58, C("2c655e"))
    ellipse(706, 566, 34, 48, teal)
    ellipse(706, 566, 16, 16, C("e9b44c"))
    # head shell with soft volume
    ellipse(512, 566, 198, 176, shade)
    ellipse(506, 556, 194, 172, cream)
    soft_ellipse(440, 470, 130, 84, C("ffffff"), 130)
    soft_ellipse(612, 668, 130, 70, C("e5c491"), 110)
    # face screen
    ellipse(512, 574, 158, 138, C("2e3a45"))
    ellipse(508, 566, 152, 132, C("3a4a58"))
    soft_ellipse(452, 500, 96, 56, C("7d97a8"), 90)
    # tiny tilted chef hat, perched on the left of the shell
    for dx, dy, r in ((-40, -20, 34), (-4, -40, 44), (32, -24, 36)):
        ellipse(362 + dx, 446 + dy, r, r * 0.82, C("fffaf0"))
    rot_ellipse(362, 452, 68, 24, -0.3, C("fdf3dc"))
    speckle(362, 422, 70, 38, 50, C("ffffff"), 220, 3)
    # hopeful brows, raised
    arc(446, 512, 40, 26, 3.55, 5.9, 8, C("ffd76e"))
    arc(586, 500, 42, 28, 3.5, 5.95, 8, C("ffd76e"))
    # left eye: proud squint (glowing arc)
    arc(448, 556, 38, 30, 0.25, 2.9, 11, C("ffb03a"))
    arc(448, 556, 38, 30, 0.25, 2.9, 5, C("ffe2a0"))
    # right eye: big, glowing, looking up at the loaf
    ellipse(588, 552, 40, 48, C("ffb03a"))
    ellipse(588, 552, 33, 41, C("ffcf6e"))
    ellipse(596, 534, 19, 25, C("4a2c14"))
    ellipse(604, 522, 8, 11, C("ffffff"))
    ellipse(584, 548, 5, 7, C("ffffff"), 220)
    # cheeks
    soft_ellipse(420, 626, 34, 20, C("ff9d7a"), 190)
    soft_ellipse(608, 626, 34, 20, C("ff9d7a"), 190)
    # open delighted smile
    ellipse(514, 634, 42, 34, C("7a3324"))
    ellipse(514, 626, 42, 26, C("3a4a58"))
    ellipse(514, 642, 30, 20, C("8a3b28"))
    ellipse(514, 652, 20, 11, C("ff8f7a"))
    arc(514, 628, 44, 32, 0.15, 2.99, 7, C("ffd76e"))
    # flour dust on face + shell
    speckle(430, 492, 70, 44, 130, C("ffffff"), 200, 3.6)
    speckle(610, 640, 56, 40, 110, C("ffffff"), 190, 3.4)
    speckle(512, 452, 150, 40, 120, C("ffffff"), 170, 3.2)
    flour_cloud(372, 640, 0.45, 150)


def board_and_loaf():
    # board, tilted down-right: the loaf is sliding that way
    ang = 0.18
    ca, sa = math.cos(ang), math.sin(ang)
    def bp(u, v):
        return (512 + u * ca - v * sa, 336 + u * sa + v * ca)
    polygon([bp(-338, -18), bp(338, -18), bp(338, 20), bp(-338, 20)], C("8a5a34"))
    polygon([bp(-338, -18), bp(338, -18), bp(338, 0), bp(-338, 0)], C("d29a58"))
    for u in (-338, 338):
        ex, ey = bp(u, 1)
        ellipse(ex, ey, 20, 19, C("a9743f"))
    for v in (-8, 9):
        x1, y1 = bp(-322, v); x2, y2 = bp(322, v)
        capsule(x1, y1, x2, y2, 2, C("7d4f27"), 130)
    # ---- the loaf: huge, lopsided, sagging off the right end ----
    crust, dark, pale = C("c97b35"), C("9a551f"), C("e8b06a")
    # drooping lobe hanging past the board edge
    rot_ellipse(748, 348, 84, 122, 0.5, dark)
    rot_ellipse(740, 338, 78, 114, 0.5, crust)
    rot_ellipse(718, 310, 52, 78, 0.5, pale)
    # main dome, leaning right, board ends left visible
    rot_ellipse(506, 222, 228, 128, 0.20, dark)
    rot_ellipse(500, 211, 224, 124, 0.20, crust)
    rot_ellipse(472, 184, 186, 94, 0.20, pale)
    rot_ellipse(428, 164, 126, 60, 0.20, C("f2c884"))
    # sagging belly where it spills over the board
    rot_ellipse(622, 318, 140, 56, 0.24, crust)
    rot_ellipse(618, 309, 130, 47, 0.24, pale)
    # hands gripping the board underside, fingers over the edge
    for hx, hy in ((258, 312), (766, 404)):
        ellipse(hx, hy, 36, 29, C("2c655e"))
        ellipse(hx, hy - 5, 30, 24, C("45a398"))
        for f in (-19, 0, 19):
            capsule(hx + f, hy - 14, hx + f * 1.15, hy - 40, 9, C("45a398"))
    # pale floury top + scoring slashes
    speckle(500, 196, 190, 72, 420, C("fff3da"), 200, 4.0)
    for sx, sy, ln in ((392, 196, 74), (500, 168, 88), (606, 188, 76)):
        capsule(sx - ln // 2, sy + 16, sx + ln // 2, sy - 16, 13, C("fff3da"))
        capsule(sx - ln // 2, sy + 16, sx + ln // 2, sy - 16, 6, C("e8d3ac"))
    # crust speckle + toast spots
    speckle(520, 250, 230, 110, 520, C("8a4a1a"), 110, 3.2)
    speckle(520, 230, 220, 100, 300, C("ffd9a0"), 120, 2.6)
    # one brave crumb escaping
    ellipse(842, 470, 20, 16, crust)
    ellipse(836, 464, 12, 9, pale)
    # flour clouds bursting around the punchline
    flour_cloud(196, 296, 0.9, 210)
    flour_cloud(852, 352, 0.8, 200)
    flour_cloud(512, 96, 0.65, 170)
    speckle(512, 250, 380, 180, 320, C("ffffff"), 200, 3.0)
    sparkle(222, 176, 26, C("ffd76e"))
    sparkle(862, 176, 30, C("ffd76e"))
    sparkle(830, 540, 20, C("ffe2a0"))


def finish():
    # gentle edge warmth only (never a centre-filling vignette)
    for i in range(26):
        a = int(70 * (1 - i / 26))
        rect(0, i, W, i, C("b46a2e"), a // 3)
        rect(0, H - 1 - i, W, H - 1 - i, C("8a4a1a"), a // 2)
        rect(i, 0, i, H, C("b46a2e"), a // 3)
        rect(W - 1 - i, 0, W - 1 - i, H, C("b46a2e"), a // 3)
    speckle(512, 512, 512, 512, 320, C("ffffff"), 26, 1.8)
    speckle(512, 512, 512, 512, 240, C("8a4a1a"), 22, 1.8)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    kitchen()
    stool_and_shadow()
    arms_behind()
    body()
    head()
    board_and_loaf()
    finish()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
