# SPDX-License-Identifier: MIT
"""Caught Red-Handed: The Guilty Cat.

A stdlib-only vector-style rasterizer that draws a very guilty orange
tabby sitting next to a freshly toppled coffee mug, and writes a
1024x1024 PNG to /output/entry.png (fallback: ./entry.png).

An optional output path may be given as argv[1] or via the
ENTRY_OUTPUT environment variable; the default is /output/entry.png.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
WALL = (250, 238, 214)
WALL_TILE = (238, 220, 188)
COUNTER = (176, 118, 72)
COUNTER_DARK = (150, 96, 56)
CAPTION_BG = (38, 44, 74)
CAPTION_FG = (255, 224, 130)
INK = (58, 38, 30)
ORANGE = (243, 146, 55)
ORANGE_DARK = (205, 102, 32)
ORANGE_LIGHT = (252, 178, 96)
CREAM = (255, 240, 214)
PINK = (244, 140, 150)
NOSE = (226, 92, 110)
COFFEE = (96, 52, 28)
COFFEE_LIGHT = (133, 79, 42)
MUG = (214, 48, 49)
MUG_DARK = (172, 32, 38)
TEAL = (32, 150, 150)
GOLD = (250, 190, 60)
WHITE = (255, 255, 255)
BLACK = (35, 28, 28)
SWEAT = (110, 190, 240)
SHADOW = (0, 0, 0)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _set(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                inv = 1.0 - alpha
                self.px[i] = int(self.px[i] * inv + color[0] * alpha)
                self.px[i + 1] = int(self.px[i + 1] * inv + color[1] * alpha)
                self.px[i + 2] = int(self.px[i + 2] * inv + color[2] * alpha)

    def fill_rect(self, x0, y0, x1, y1, color, alpha=1.0):
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        y0, y1 = max(0, int(y0)), min(self.h, int(y1))
        if alpha >= 1.0:
            row = bytes(color) * max(0, x1 - x0)
            for y in range(y0, y1):
                i = (y * self.w + x0) * 3
                self.px[i:i + len(row)] = row
        else:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    self._set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        reach = int(math.hypot(rx, ry)) + 2
        for y in range(int(cy - reach), int(cy + reach) + 1):
            for x in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = x - cx, y - cy
                lx = dx * cos_r + dy * sin_r
                ly = -dx * sin_r + dy * cos_r
                if (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0:
                    self._set(x, y, color, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, inner, color, rot=0.0):
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        reach = int(math.hypot(rx, ry)) + 2
        for y in range(int(cy - reach), int(cy + reach) + 1):
            for x in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = x - cx, y - cy
                lx = dx * cos_r + dy * sin_r
                ly = -dx * sin_r + dy * cos_r
                d = (lx / rx) ** 2 + (ly / ry) ** 2
                if inner * inner <= d <= 1.0:
                    self._set(x, y, color)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            nodes = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self._set(x, y, color, alpha)

    def thick_line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        r = width / 2.0
        min_x, max_x = int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 1)
        min_y, max_y = int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 1)
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1.0
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
                px_, py_ = x1 + t * dx, y1 + t * dy
                if (x - px_) ** 2 + (y - py_) ** 2 <= r * r:
                    self._set(x, y, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], width, color, alpha)

    def rounded_rect(self, cx, cy, w, h, radius, color, rot=0.0, alpha=1.0):
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        reach = int(math.hypot(w, h) / 2) + 2
        hw, hh = w / 2.0, h / 2.0
        for y in range(int(cy - reach), int(cy + reach) + 1):
            for x in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = x - cx, y - cy
                lx = dx * cos_r + dy * sin_r
                ly = -dx * sin_r + dy * cos_r
                qx = max(abs(lx) - (hw - radius), 0.0)
                qy = max(abs(ly) - (hh - radius), 0.0)
                if qx * qx + qy * qy <= radius * radius and abs(lx) <= hw and abs(ly) <= hh:
                    self._set(x, y, color, alpha)

    def text(self, s, cx, cy, scale, color):
        glyph_w = 5 * scale
        advance = 6 * scale
        total = advance * len(s) - scale
        x_start = int(cx - total / 2)
        y_start = int(cy - 7 * scale / 2)
        for idx, ch in enumerate(s):
            glyph = FONT.get(ch)
            if not glyph:
                continue
            gx = x_start + idx * advance
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "#":
                        self.fill_rect(gx + col_i * scale,
                                       y_start + row_i * scale,
                                       gx + (col_i + 1) * scale,
                                       y_start + (row_i + 1) * scale,
                                       color)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


# 5x7 bitmap font (only the glyphs the caption needs, plus a few spares)
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def paw_print(c, cx, cy, scale, color, rot=0.0):
    c.ellipse(cx, cy, 16 * scale, 13 * scale, color, rot=rot)
    for dx, dy in ((-20, -14), (-7, -20), (7, -20), (20, -14)):
        cos_r, sin_r = math.cos(rot), math.sin(rot)
        tx = cx + (dx * cos_r - dy * sin_r) * scale
        ty = cy + (dx * sin_r + dy * cos_r) * scale
        c.ellipse(tx, ty, 7 * scale, 9 * scale, color, rot=rot)


def draw():
    c = Canvas(W, H)

    # ---------------------------------------------------------- kitchen
    c.fill_rect(0, 0, W, 720, WALL)
    for x in range(0, W, 128):                      # subtle wall tiles
        c.fill_rect(x, 0, x + 3, 720, WALL_TILE)
    for y in range(0, 720, 128):
        c.fill_rect(0, y, W, y + 3, WALL_TILE)
    c.fill_rect(0, 700, W, 924, COUNTER)           # counter top
    c.fill_rect(0, 700, W, 716, COUNTER_DARK)
    for y in (770, 845):                           # wood grain lines
        c.fill_rect(0, y, W, y + 4, COUNTER_DARK, alpha=0.45)

    # framed fish picture, upper right (kept small, away from the action)
    c.rounded_rect(872, 150, 190, 150, 10, TEAL)
    c.rounded_rect(872, 150, 162, 122, 8, WHITE)
    c.ellipse(858, 150, 52, 26, ORANGE)
    c.polygon([(902, 150), (938, 122), (938, 178)], ORANGE)
    c.ellipse(832, 142, 6, 6, BLACK)

    # window light patch, upper left
    c.polygon([(40, 40), (250, 40), (330, 330), (40, 330)], WHITE, alpha=0.28)

    # ---------------------------------------------------------- shadows
    c.ellipse(385, 888, 300, 42, SHADOW, alpha=0.20)
    c.ellipse(795, 852, 210, 36, SHADOW, alpha=0.20)

    # ---------------------------------------------------------- coffee spill
    # spreading puddle from the mug mouth toward the cat
    c.ellipse(700, 838, 190, 52, COFFEE)
    c.ellipse(585, 862, 130, 40, COFFEE)
    c.ellipse(770, 812, 120, 38, COFFEE_LIGHT)
    c.ellipse(650, 822, 90, 26, COFFEE_LIGHT, alpha=0.8)
    for sx, sy, sr in ((500, 830, 13), (540, 800, 9), (905, 862, 12),
                       (935, 820, 8), (480, 878, 9), (620, 788, 8)):
        c.ellipse(sx, sy, sr, sr * 0.7, COFFEE)   # splashes
    # incriminating coffee paw prints trailing away from the puddle
    paw_print(c, 648, 902, 0.9, COFFEE_LIGHT, rot=0.5)
    paw_print(c, 562, 884, 0.8, COFFEE_LIGHT, rot=0.5)

    # ---------------------------------------------------------- tail
    c.polyline([(215, 830), (120, 845), (82, 780), (105, 700)],
               58, ORANGE)
    c.polyline([(215, 830), (120, 845), (82, 780), (105, 700)],
               58, ORANGE)
    for tx, ty in ((100, 800), (92, 748)):         # tail stripes
        c.thick_line(tx - 24, ty, tx + 24, ty - 8, 13, ORANGE_DARK)
    c.ellipse(108, 692, 30, 30, ORANGE_LIGHT)      # tail tip

    # ---------------------------------------------------------- body
    c.ellipse(385, 685, 205, 235, ORANGE)          # torso
    c.ellipse(385, 725, 128, 168, CREAM)           # belly
    for sx, sy, ex, ey in ((215, 600, 262, 618), (208, 680, 256, 694),
                           (558, 600, 512, 618)):  # side stripes
        c.thick_line(sx, sy, ex, ey, 15, ORANGE_DARK)

    # feet
    c.ellipse(272, 884, 86, 40, ORANGE)
    c.ellipse(500, 884, 86, 40, ORANGE)
    for fx in (272, 500):
        for dx in (-30, 0, 30):
            c.thick_line(fx + dx, 862, fx + dx, 884, 6, ORANGE_DARK)

    # left arm resting down, right arm still raised from the push
    c.polyline([(240, 620), (196, 740), (222, 828)], 66, ORANGE)
    c.ellipse(226, 840, 42, 34, ORANGE_LIGHT)
    c.polyline([(520, 615), (612, 560), (668, 552)], 64, ORANGE)
    c.ellipse(682, 550, 46, 42, ORANGE_LIGHT)      # raised paw
    for dx, dy in ((-24, -18), (0, -28), (24, -18)):
        c.ellipse(682 + dx, 550 + dy, 10, 13, PINK)  # toe beans
    c.ellipse(682, 562, 18, 14, PINK)              # paw pad
    c.ellipse(660, 528, 17, 12, COFFEE, alpha=0.85, rot=0.6)  # coffee on the paw!

    # ---------------------------------------------------------- ears (flattened sideways = guilty)
    c.polygon([(215, 225), (58, 300), (205, 375)], ORANGE)
    c.polygon([(200, 262), (105, 305), (198, 342)], PINK)
    c.polygon([(548, 225), (705, 300), (558, 375)], ORANGE)
    c.polygon([(562, 262), (658, 305), (565, 342)], PINK)

    # ---------------------------------------------------------- head
    c.ellipse(382, 372, 238, 202, ORANGE)
    c.ellipse(382, 300, 238, 130, ORANGE_LIGHT, alpha=0.35)
    for dx in (-72, 0, 72):                        # forehead stripes
        c.thick_line(382 + dx, 188, 382 + dx, 240, 17, ORANGE_DARK)
    for sx, sy, ex, ey in ((168, 380, 222, 392), (172, 440, 224, 442),
                           (596, 380, 542, 392), (592, 440, 540, 442)):
        c.thick_line(sx, sy, ex, ey, 13, ORANGE_DARK)  # cheek stripes

    # muzzle
    c.ellipse(382, 470, 138, 86, CREAM)
    c.polygon([(356, 436), (408, 436), (382, 466)], NOSE)
    # tiny wobbly guilty mouth
    c.polyline([(382, 466), (382, 486), (358, 500), (338, 490)], 7, INK)
    c.polyline([(382, 486), (406, 500), (426, 490)], 7, INK)

    # whiskers
    for sx, sy, ex, ey in ((262, 452, 130, 428), (258, 482, 128, 490),
                           (502, 452, 634, 428), (506, 482, 636, 490)):
        c.thick_line(sx, sy, ex, ey, 5, INK, alpha=0.65)

    # ---------------------------------------------------------- eyes, looking AWAY from the mug
    for ex in (292, 472):
        c.ellipse(ex, 362, 56, 66, WHITE)
        c.ellipse(ex, 362, 56, 66, INK, alpha=0.0)
        # iris + pupil shoved hard to the left (away from the crime scene)
        c.ellipse(ex - 26, 350, 27, 34, TEAL)
        c.ellipse(ex - 28, 350, 14, 24, BLACK)
        c.ellipse(ex - 34, 338, 7, 9, WHITE)
        # heavy upper eyelid line
        c.polyline([(ex - 54, 332), (ex - 20, 308), (ex + 24, 306),
                    (ex + 54, 330)], 9, INK)
    # worried raised eyebrows, slanted up toward the middle
    c.thick_line(238, 282, 330, 258, 13, ORANGE_DARK)
    c.thick_line(526, 282, 434, 258, 13, ORANGE_DARK)
    # blush of shame
    c.ellipse(216, 452, 40, 22, PINK, alpha=0.55)
    c.ellipse(548, 452, 40, 22, PINK, alpha=0.55)

    # nervous sweat drops flying off
    for sx, sy, s in ((150, 210, 1.0), (622, 196, 0.85), (668, 268, 0.65)):
        c.polygon([(sx, sy - 30 * s), (sx - 17 * s, sy + 12 * s),
                   (sx + 17 * s, sy + 12 * s)], SWEAT)
        c.ellipse(sx, sy + 14 * s, 17 * s, 15 * s, SWEAT)

    # collar + bell
    c.polyline([(262, 548), (330, 580), (434, 580), (502, 548)], 26, TEAL)
    c.ellipse(382, 592, 24, 24, GOLD)
    c.thick_line(366, 598, 398, 598, 6, INK)

    # ---------------------------------------------------------- toppled mug
    # body lying on its side, axis near-horizontal, mouth at lower-left
    # pouring into the puddle, base kicked up at the right
    mug_rot = math.radians(-18)
    # handle sticking up from the upper side, near the base
    c.ellipse_ring(862, 618, 60, 50, 0.56, MUG, rot=0.4)
    c.rounded_rect(822, 726, 232, 178, 40, MUG, rot=mug_rot)
    # dark band across the mug near its base
    c.rounded_rect(890, 704, 52, 176, 24, MUG_DARK, rot=mug_rot)
    # mouth opening (tall ellipse) with coffee still inside
    c.ellipse(716, 762, 34, 86, MUG_DARK, rot=mug_rot)
    c.ellipse(714, 762, 25, 70, COFFEE, rot=mug_rot)
    c.ellipse(708, 730, 10, 26, COFFEE_LIGHT, rot=mug_rot)
    # white paw emblem on the mug
    paw_print(c, 822, 722, 1.15, WHITE, rot=-0.3)
    # coffee pouring from the mouth into the puddle
    c.polyline([(706, 820), (690, 848)], 20, COFFEE)

    # ---------------------------------------------------------- caption
    c.fill_rect(0, 924, W, H, CAPTION_BG)
    c.fill_rect(0, 924, W, 930, GOLD)
    c.text("I WAS FRAMED.", W // 2, 974, 9, CAPTION_FG)

    return c


def main():
    out = None
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.environ.get("ENTRY_OUTPUT"):
        out = os.environ["ENTRY_OUTPUT"]
    canvas = draw()
    if out:
        parent = os.path.dirname(os.path.abspath(out))
        os.makedirs(parent, exist_ok=True)
        canvas.save_png(out)
        print(f"wrote {out}")
        return
    try:
        os.makedirs("/output", exist_ok=True)
        canvas.save_png("/output/entry.png")
        print("wrote /output/entry.png")
    except OSError:
        canvas.save_png("entry.png")
        print("wrote ./entry.png (fallback)")


if __name__ == "__main__":
    main()
