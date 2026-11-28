#!/usr/bin/env python3
"""Saturday 28 November 2026 - the world in one day.

Deterministic, standard-library-only renderer. Draws one 1024x1024 PNG
summing up the world news of Saturday 28 November 2026 and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png). Two runs write
identical bytes: no clock, no randomness, no network.
"""
import os
import struct
import zlib

W = 1024
H = 1024
SS = 3  # supersampling factor for smooth edges and text

# ---------------------------------------------------------------- palette
CREAM = (247, 243, 232)
PAPER = (255, 253, 247)
INK = (24, 26, 43)
NAVY = (27, 42, 82)
RED = (190, 47, 39)
TEAL = (18, 110, 102)
GOLD = (201, 150, 48)
SKY = (86, 140, 196)
GREEN = (74, 138, 74)
GREY = (110, 112, 124)
LIGHT = (231, 225, 208)
WHITE = (255, 255, 255)
BLACK = (10, 10, 16)

CERT_COLOR = {"CONFIRMED": TEAL, "OFFICIAL": NAVY, "REPORTED": GOLD}

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0 = max(0, int(x)); y0 = max(0, int(y))
        x1 = min(self.w, int(x + w)); y1 = min(self.h, int(y + h))
        row = bytes(c) * max(0, x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def circle(self, cx, cy, r, c):
        r = int(r)
        for yy in range(int(cy) - r, int(cy) + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5) if r * r >= dy * dy else -1
            if dx >= 0:
                self.rect(cx - dx, yy, dx * 2 + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(int(cy) - int(r) - 1, int(cy) + int(r) + 2):
            for xx in range(int(cx) - int(r) - 1, int(cx) + int(r) + 2):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - t <= d <= r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s / steps
            y = y0 + (y1 - y0) * s / steps
            self.rect(x - t / 2, y - t / 2, t, t, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys))); y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for yy in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if (ya <= yy < yb) or (yb <= yy < ya):
                    xs.append(xa + (yy - ya) * (xb - xa) / (yb - ya))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(xs[k], yy, xs[k + 1] - xs[k] + 1, 1, c)

    def downscale(self, ss):
        w = self.w // ss
        h = self.h // ss
        out = Canvas(w, h, (0, 0, 0))
        area = ss * ss
        for y in range(h):
            for x in range(w):
                r = g = b = 0
                for dy in range(ss):
                    base = ((y * ss + dy) * self.w + x * ss) * 3
                    for dx in range(ss):
                        i = base + dx * 3
                        r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]
                j = (y * w + x) * 3
                out.px[j] = r // area
                out.px[j + 1] = g // area
                out.px[j + 2] = b // area
        return out

    def png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))

# ---------------------------------------------------------------- font
# 5x7 bitmap glyphs, authored for this entry. '#' = ink.
G = {
"A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
"B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
"C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
"D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
"E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
"F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
"G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
"H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
"I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
"J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
"K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
"L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
"M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
"N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
"O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
"P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
"Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
"R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
"S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
"T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
"U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
"V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
"W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
"X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
"Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
"Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
"0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
"1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
"2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
"3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
"4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
"5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
"6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
"7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
"8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
"9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
" ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
";": [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."],
"'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
'"': [".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."],
"!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
"?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
"-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
"/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
"(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
"&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
"%": ["##..#", "##.#.", "....#", "...#.", "..#..", ".#...", "#..##"],
"$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
"+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
"=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
"*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
"<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
"#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
"@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".####"],
}
G["\u2013"] = G["-"]   # en dash
G["\u2014"] = G["-"]   # em dash
G["\u2019"] = G["'"]
G["\u00b7"] = G["."]
G["\u2022"] = [".....", ".....", ".###.", ".###.", ".###.", ".....", "....."]
G["\u00b0"] = [".##..", "#..#.", "#..#.", ".##..", ".....", ".....", "....."]

def text_w(s, scale, tracking=1):
    return len(s) * (5 + tracking) * scale - tracking * scale

def _glyph_pixel(cv, px, py, scale, c, bold):
    cv.rect(px, py, scale, scale, c)
    if bold:
        cv.rect(px + scale * 0.6, py, scale, scale, c)

def draw_text(cv, x, y, s, scale, c, bold=False, tracking=1):
    s = s.upper()
    cx = x
    for ch in s:
        g = G.get(ch, G["?"])
        for gy, row in enumerate(g):
            for gx, bit in enumerate(row):
                if bit == "#":
                    _glyph_pixel(cv, cx + gx * scale, y + gy * scale,
                                 scale, c, bold)
        cx += (5 + tracking) * scale
    return cx - x

def wrap(s, scale, max_w, tracking=1):
    words = s.upper().split()
    lines = []
    cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(t, scale, tracking) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_wrapped(cv, x, y, s, scale, c, max_w, leading, bold=False,
                 tracking=1, max_lines=None):
    lines = wrap(s, scale, max_w, tracking)
    if max_lines:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * leading, ln, scale, c, bold, tracking)
    return y + len(lines) * leading

def draw_centered(cv, cx, y, s, scale, c, bold=False, tracking=1):
    draw_text(cv, cx - text_w(s, scale, tracking) / 2, y, s, scale, c,
              bold, tracking)

# ---------------------------------------------------------------- icons
def icon_plane(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.poly([(cx - w * .34, cy + h * .10), (cx + w * .30, cy - h * .16),
             (cx + w * .38, cy - h * .02), (cx - w * .10, cy + h * .18)], c)
    cv.poly([(cx - w * .02, cy + h * .02), (cx - w * .16, cy - h * .30),
             (cx - w * .02, cy - h * .30), (cx + w * .10, cy - h * .02)], c)
    cv.poly([(cx - w * .30, cy + h * .08), (cx - w * .38, cy - h * .12),
             (cx - w * .26, cy - h * .12), (cx - w * .20, cy + h * .06)], c)

def icon_flame(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h * .62
    cv.poly([(cx, y + h * .08), (cx + w * .20, cy - h * .06),
             (cx + w * .26, cy + h * .16), (cx + w * .10, cy + h * .30),
             (cx - w * .12, cy + h * .30), (cx - w * .26, cy + h * .12),
             (cx - w * .14, cy - h * .08)], c)
    cv.circle(cx, cy + h * .14, w * .09, GOLD)

def icon_ballot(cv, x, y, w, h, c):
    cv.rect(x + w * .18, y + h * .42, w * .64, h * .42, c)
    cv.rect(x + w * .30, y + h * .14, w * .40, h * .34, WHITE)
    cv.frame(x + w * .30, y + h * .14, w * .40, h * .34, c, 2)
    cv.line(x + w * .38, y + h * .30, x + w * .47, y + h * .40, RED, 3)
    cv.line(x + w * .47, y + h * .40, x + w * .62, y + h * .20, RED, 3)

def icon_chart(cv, x, y, w, h, c):
    cv.line(x + w * .14, y + h * .82, x + w * .88, y + h * .82, INK, 2)
    cv.line(x + w * .14, y + h * .82, x + w * .14, y + h * .14, INK, 2)
    pts = [(x + w * .18, y + h * .66), (x + w * .38, y + h * .50),
           (x + w * .56, y + h * .58), (x + w * .80, y + h * .24)]
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, 4)
    for p in pts:
        cv.circle(p[0], p[1], 4, RED)

def icon_trophy(cv, x, y, w, h, c):
    cx = x + w / 2
    cv.poly([(cx - w * .22, y + h * .14), (cx + w * .22, y + h * .14),
             (cx + w * .16, y + h * .46), (cx - w * .16, y + h * .46)], c)
    cv.rect(cx - w * .05, y + h * .46, w * .10, h * .18, c)
    cv.rect(cx - w * .18, y + h * .64, w * .36, h * .10, c)
    cv.ring(cx - w * .26, y + h * .26, w * .09, c, 3)
    cv.ring(cx + w * .26, y + h * .26, w * .09, c, 3)

def icon_rocket(cv, x, y, w, h, c):
    cx = x + w / 2
    cv.poly([(cx, y + h * .08), (cx + w * .16, y + h * .34),
             (cx + w * .16, y + h * .62), (cx - w * .16, y + h * .62),
             (cx - w * .16, y + h * .34)], c)
    cv.circle(cx, y + h * .38, w * .07, WHITE)
    cv.poly([(cx - w * .16, y + h * .52), (cx - w * .30, y + h * .74),
             (cx - w * .16, y + h * .74)], RED)
    cv.poly([(cx + w * .16, y + h * .52), (cx + w * .30, y + h * .74),
             (cx + w * .16, y + h * .74)], RED)
    cv.poly([(cx - w * .08, y + h * .66), (cx + w * .08, y + h * .66),
             (cx, y + h * .92)], GOLD)

def icon_wave(cv, x, y, w, h, c):
    for k in range(3):
        yy = y + h * (.30 + .20 * k)
        pts = [(x + w * (.10 + .16 * i), yy + (h * .07 if i % 2 else -h * .07))
               for i in range(6)]
        for i in range(len(pts) - 1):
            cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, 4)

def icon_virus(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.circle(cx, cy, w * .22, c)
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7),
                   (.7, -.7), (-.7, -.7)]:
        cv.line(cx + dx * w * .20, cy + dy * h * .20,
                cx + dx * w * .34, cy + dy * h * .34, c, 3)
        cv.circle(cx + dx * w * .36, cy + dy * h * .36, 4, c)
    cv.circle(cx - w * .07, cy - h * .05, 4, WHITE)
    cv.circle(cx + w * .08, cy + h * .06, 3, WHITE)

def icon_coin(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.circle(cx, cy, w * .30, GOLD)
    cv.ring(cx, cy, w * .22, c, 3)
    draw_centered(cv, cx, cy - 8, "$", 2.4, c, True)

def icon_ball(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.circle(cx, cy, w * .30, WHITE)
    cv.ring(cx, cy, w * .30, c, 3)
    cv.poly([(cx, cy - h * .12), (cx + w * .11, cy - h * .04),
             (cx + w * .07, cy + h * .10), (cx - w * .07, cy + h * .10),
             (cx - w * .11, cy - h * .04)], c)

def icon_shield(cv, x, y, w, h, c):
    cx = x + w / 2
    cv.poly([(cx - w * .24, y + h * .14), (cx + w * .24, y + h * .14),
             (cx + w * .24, y + h * .44), (cx, y + h * .86),
             (cx - w * .24, y + h * .44)], c)
    cv.line(cx - w * .11, y + h * .40, cx - w * .02, y + h * .52, WHITE, 4)
    cv.line(cx - w * .02, y + h * .52, cx + w * .13, y + h * .28, WHITE, 4)

def icon_thermo(cv, x, y, w, h, c):
    cx = x + w / 2
    cv.rect(cx - w * .06, y + h * .12, w * .12, h * .52, WHITE)
    cv.frame(cx - w * .06, y + h * .12, w * .12, h * .52, c, 2)
    cv.circle(cx, y + h * .76, w * .13, RED)
    cv.rect(cx - w * .03, y + h * .30, w * .06, h * .40, RED)

def icon_train(cv, x, y, w, h, c):
    cv.rect(x + w * .16, y + h * .18, w * .68, h * .46, c)
    cv.rect(x + w * .24, y + h * .28, w * .52, h * .16, WHITE)
    cv.circle(x + w * .30, y + h * .72, 5, INK)
    cv.circle(x + w * .70, y + h * .72, 5, INK)
    cv.line(x + w * .10, y + h * .82, x + w * .90, y + h * .82, INK, 3)

def icon_mic(cv, x, y, w, h, c):
    cx = x + w / 2
    cv.rect(cx - w * .09, y + h * .10, w * .18, h * .36, c)
    cv.ring(cx, y + h * .30, w * .20, c, 3)
    cv.line(cx, y + h * .50, cx, y + h * .74, c, 4)
    cv.line(cx - w * .16, y + h * .80, cx + w * .16, y + h * .80, c, 4)

def icon_globe(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.circle(cx, cy, w * .30, SKY)
    cv.ring(cx, cy, w * .30, c, 3)
    cv.line(cx - w * .30, cy, cx + w * .30, cy, c, 2)
    cv.line(cx, cy - h * .30, cx, cy + h * .30, c, 2)

def icon_sun(cv, x, y, w, h, c):
    cx, cy = x + w / 2, y + h / 2
    cv.circle(cx, cy, w * .18, GOLD)
    for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7),
                   (.7, -.7), (-.7, -.7)]:
        cv.line(cx + dx * w * .24, cy + dy * h * .24,
                cx + dx * w * .36, cy + dy * h * .36, c, 3)

ICONS = {
    "plane": icon_plane, "flame": icon_flame, "ballot": icon_ballot,
    "chart": icon_chart, "trophy": icon_trophy, "rocket": icon_rocket,
    "wave": icon_wave, "virus": icon_virus, "coin": icon_coin,
    "ball": icon_ball, "shield": icon_shield, "thermo": icon_thermo,
    "train": icon_train, "mic": icon_mic, "globe": icon_globe,
    "sun": icon_sun,
}

# ---------------------------------------------------------------- map
# Coarse continent outlines in a 100x52 equirectangular box, authored here.
LAND = [
    # North America
    [(4, 12), (10, 7), (18, 6), (24, 9), (27, 13), (25, 18), (21, 21),
     (20, 25), (17, 27), (15, 24), (11, 23), (8, 19), (5, 16)],
    # South America
    [(20, 29), (25, 28), (28, 32), (27, 38), (24, 44), (22, 46), (21, 38),
     (19, 33)],
    # Europe
    [(45, 12), (49, 8), (54, 8), (56, 12), (53, 16), (50, 18), (47, 17),
     (45, 15)],
    # Africa
    [(46, 20), (53, 19), (58, 22), (59, 28), (56, 36), (52, 40), (49, 36),
     (46, 28)],
    # Asia
    [(56, 10), (66, 6), (78, 7), (86, 11), (84, 16), (79, 20), (76, 26),
     (72, 24), (68, 27), (66, 22), (60, 18), (57, 14)],
    # SE Asia islands
    [(74, 29), (78, 29), (79, 32), (75, 32)],
    # Australia
    [(80, 34), (87, 33), (89, 38), (84, 41), (80, 39)],
    # Japan-ish
    [(84, 15), (86, 13), (87, 16), (85, 18)],
]

def draw_map(cv, x, y, w, h, pins):
    cv.rect(x, y, w, h, (214, 230, 240))
    cv.frame(x, y, w, h, NAVY, 2)
    for land in LAND:
        pts = [(x + px / 100 * w, y + py / 52 * h) for px, py in land]
        cv.poly(pts, (168, 196, 160))
    for num, px, py in pins:
        cx = x + px / 100 * w
        cy = y + py / 52 * h
        cv.circle(cx, cy, 11, RED)
        s = str(num)
        draw_text(cv, cx - text_w(s, 1.6) / 2, cy - 5.6, s, 1.6, WHITE, True)

# ---------------------------------------------------------------- stories
# n, region, certainty, headline, body, source, icon, big number, map pin
LEADS = [
    (1, "AFGHANISTAN", "CONFIRMED",
     "BLAST BESIDE SCHOOL KILLS 10 STUDENTS",
     "A mining-explosives depot beside a school in Asadabad "
     "exploded, wounding about 110.",
     "BBC / AP", "flame", "10 DEAD", (63, 17)),
    (2, "UKRAINE", "REPORTED",
     "RUSSIA SAYS 1,246 DRONES DOWNED; 9 KILLED",
     "Russia claimed a near-record interception. Ukraine "
     "reported nine civilians killed.",
     "AP / REUTERS", "shield", "1,246", (53, 13)),
    (3, "TAIWAN", "CONFIRMED",
     "OPPOSITION HOLDS TAIPEI, RULING PARTY GAINS",
     "Local votes in 22 cities and counties. The DPP nearly "
     "doubled its local areas.",
     "REUTERS", "ballot", "22 VOTES", (79, 18)),
]
MEDIUM = [
    (4, "MYANMAR", "REPORTED",
     "AIRSTRIKE ON WEDDING VENUE KILLS ABOUT 20",
     "21 killed, five children, 40+ wounded.",
     "AFP", "flame", "21", (73, 21)),
    (5, "SAUDI", "REPORTED",
     "MISSILE AIMED AT RIYADH INTERCEPTED",
     "Sanaa strike wounded 13+, Houthi media said.",
     "AP", "shield", "1", (59, 20)),
    (6, "AUSTRALIA", "CONFIRMED",
     "CONSERVATIVES END 12 YEARS OF LABOR",
     "Jess Wilson to be premier of Victoria.",
     "AAP", "ballot", "12 YRS", (85, 38)),
    (7, "FALKLANDS", "OFFICIAL",
     "TRIBUNAL REJECTS BID TO HALT DRILLING",
     "18-3 vote on the Sea Lion oil project.",
     "UN NEWS", "globe", "18-3", (24, 44)),
    (8, "KENYA", "CONFIRMED",
     "CULT LEADER GUILTY OVER 123 DEATHS",
     "Mackenzie convicted over Shakahola deaths.",
     "BBC", "shield", "123", (54, 31)),
    (9, "DR CONGO", "OFFICIAL",
     "EBOLA CASES PASS 12,000, UN SAYS",
     "Figures reported Saturday: 12,000+ confirmed cases and "
     "5,904 deaths in the epidemic.",
     "UN", "virus", "12,000", (52, 32)),
    (10, "PERU", "CONFIRMED",
     "HELICOPTER CRASH KILLS EIGHT",
     "Pilot the sole survivor in VRAEM valley.",
     "BBC", "plane", "8 DEAD", (21, 35)),
    (11, "ECUADOR", "REPORTED",
     "EL NINO RAINS FLOOD CITIES",
     "34 dead since August; 47,000 affected.",
     "GUARDIAN", "wave", "34", (20, 32)),
    (12, "EUROPE", "OFFICIAL",
     "EU DELAYS HYBRID EMISSIONS RULE TO 2030",
     "Commission postpones the plug-in hybrid rating change "
     "planned for Sunday.",
     "REUTERS", "sun", "2030", (48, 12)),
    (13, "USA", "REPORTED",
     "BLACK FRIDAY ONLINE HITS $13.1BN",
     "Up 11.1%, Adobe reported Saturday.",
     "REUTERS", "coin", "13.1BN", (14, 15)),
]
ALSO = [
    ("ISRAEL", "Netanyahu offers Eisenkot first turn as PM"),
    ("GAZA", "MSF condemns strike that killed 2 staff"),
    ("ALBANIA", "Tirana protests turn violent; 30 injured"),
    ("FRANCE", "44,500 march; turnout sharply down"),
    ("PALESTINE", "8 countries urge PA elections by 2027"),
    ("CANADA", "Top court upholds Quebec symbols ban"),
    ("BRITAIN", "Pensions department confirms cyber-attack"),
    ("USA", "Air Force cloud intrusion reported, denied"),
    ("USA", "Magnitude 5 quake off Los Angeles coast"),
    ("RUSSIA", "Magnitude 6.7 quake in Kamchatka"),
    ("CANARY IS.", "At least 8 bodies found on migrant boat"),
    ("GREECE", "Migrants reach Gavdos; 2 die, 41 rescued"),
    ("HEALTH", "WHO: measles progress has stalled"),
    ("UN", "Hunger to deepen in 16 countries, FAO/WFP"),
    ("FRANCE", "S&P cuts outlook to negative, keeps A+"),
    ("CHINA", "Shanghai stocks jump 3.7%"),
    ("ENERGY", "Brent crude near $91 a barrel"),
    ("SKATING", "Malinin wins NHK Trophy, 305.31 points"),
    ("FOOTBALL", "Sima scores 5 in 38 minutes for Lens"),
    ("RUGBY", "Wales beat Japan 40-10 at Twickenham"),
    ("FOOTBALL", "Palmeiras win 4th Copa Libertadores"),
    ("FOOTBALL", "Brentford win 4-0 at Man United"),
]
DATE_CHECK = [
    ("SPAIN ELECTION", "voting is Sunday 29 Nov"),
    ("US BANK FAILURE", "closed Friday 27 Nov"),
    ("ARGENTINA PRINTING BAN", "voted Thursday"),
    ("MYANMAR SCHOOL STRIKE", "happened Thursday"),
    ("GERMANY BUDGET", "passed Friday 27 Nov"),
]
BIG_NUMBERS = [
    ("1,246", "DRONES RUSSIA SAYS DOWNED"),
    ("10", "STUDENTS KILLED IN KUNAR"),
    ("$13.1BN", "BLACK FRIDAY ONLINE"),
    ("123", "DEATHS IN KENYA VERDICT"),
]
SOURCES_LINE = "SOURCES: REUTERS - AP - AFP - BBC - AAP - UN NEWS - GUARDIAN"

# ---------------------------------------------------------------- layout
def S(v):
    return v * SS

def story_head(cv, x, y, st, w, head_scale, body_scale, body_lines):
    n, region, cert, head, body, src, icon, bignum, pin = st
    draw_text(cv, S(x), S(y), str(n), 2.2 * SS, RED, True)
    tx = x + 10 + len(str(n)) * 8
    draw_text(cv, S(tx), S(y + 1), region, 1.35 * SS, NAVY, True)
    cw = text_w(cert, 1.15 * SS) + S(10)
    cx = x + w - cw / SS
    cv.rect(S(cx), S(y), cw, S(11), CERT_COLOR[cert])
    draw_text(cv, S(cx) + S(5), S(y + 2), cert, 1.15 * SS, WHITE, True)
    yy = draw_wrapped(cv, S(x), S(y + 15), head, head_scale * SS, INK,
                      S(w), S(head_scale * 8.6), True, max_lines=2)
    yy = draw_wrapped(cv, S(x), yy + S(2), body, body_scale * SS,
                      (52, 54, 72), S(w), S(body_scale * 8.4),
                      max_lines=body_lines)
    draw_text(cv, S(x), yy + S(1), src, 1.25 * SS, GREY, False)

def illustration(cv, x, y, w, h, st):
    n, region, cert, head, body, src, icon, bignum, pin = st
    cv.rect(S(x), S(y), S(w), S(h), (240, 236, 222))
    cv.frame(S(x), S(y), S(w), S(h), NAVY, S(1.2))
    ICONS[icon](cv, S(x + w * .04), S(y + h * .04), S(w * .50), S(h * .92),
                NAVY)
    if bignum:
        words = bignum.split()
        longest = max(len(wd) for wd in words)
        scale = min(3.0, (w * .40) / (longest * 6.0))
        yy = y + (h * .12 if len(words) > 1 else h * .24)
        for wd in words:
            draw_text(cv, S(x + w * .58), S(yy), wd, scale * SS, RED, True)
            yy += scale * 8.2

def render():
    cv = Canvas(W * SS, H * SS, CREAM)
    M = 26
    # ---- masthead
    draw_centered(cv, S(W / 2), S(16),
                  "THE WORLD IN ONE DAY  -  EVERY STORY DATED SATURDAY",
                  1.7 * SS, NAVY, True, tracking=2)
    draw_centered(cv, S(W / 2), S(34), "SATURDAY", 7.5 * SS, INK, True,
                  tracking=3)
    draw_centered(cv, S(W / 2), S(92), "28 NOVEMBER 2026", 6.4 * SS, RED,
                  True, tracking=2)
    cv.rect(S(M), S(142), S(W - 2 * M), S(3), INK)
    total = len(LEADS) + len(MEDIUM) + len(ALSO)
    strip = "%d STORIES  -  %d ILLUSTRATED  -  6 REGIONS  -  1 DAY" % (
        total, len(LEADS) + len(MEDIUM))
    draw_centered(cv, S(W / 2), S(150), strip, 2.0 * SS, NAVY, True,
                  tracking=1)
    # ---- big numbers strip
    y = 172
    bw = (W - 2 * M) / 4
    for i, (val, lab) in enumerate(BIG_NUMBERS[:4]):
        x = M + i * bw
        cv.rect(S(x + 3), S(y), S(bw - 6), S(40), NAVY)
        draw_centered(cv, S(x + bw / 2), S(y + 5), val, 2.6 * SS, WHITE,
                      True)
        draw_centered(cv, S(x + bw / 2), S(y + 26), lab, 1.25 * SS, GOLD,
                      True)
    # ---- lead stories
    y = 224
    colw = (W - 2 * M - 24) / 3
    for i, st in enumerate(LEADS[:3]):
        x = M + i * (colw + 12)
        illustration(cv, x, y, colw, 80, st)
        story_head(cv, x, y + 88, st, colw, 2.3, 1.45, 3)
    # ---- medium stories, 2 rows of 5
    y = 430
    mw = (W - 2 * M - 32) / 5
    for r in range(2):
        for cix in range(5):
            idx = r * 5 + cix
            if idx >= len(MEDIUM):
                break
            st = MEDIUM[idx]
            x = M + cix * (mw + 8)
            yy = y + r * 130
            illustration(cv, x, yy, mw, 46, st)
            story_head(cv, x, yy + 52, st, mw, 1.8, 1.25, 2)
    # ---- map + date check
    y = 698
    pins = [(st[0], st[8][0], st[8][1]) for st in LEADS + MEDIUM if st[8]]
    draw_map(cv, S(M), S(y), S(600), S(120), pins)
    draw_text(cv, S(M + 8), S(y + 106), "PINS = STORY NUMBERS", 1.2 * SS,
              NAVY, True)
    dx = M + 616
    dw = W - M - dx
    cv.rect(S(dx), S(y), S(dw), S(138), (250, 244, 224))
    cv.frame(S(dx), S(y), S(dw), S(138), GOLD, S(1.5))
    draw_text(cv, S(dx + 10), S(y + 8), "DATE CHECK", 2.2 * SS, RED, True)
    yy = y + 28
    for item, why in DATE_CHECK:
        yy = draw_wrapped(cv, S(dx + 10), S(yy), "- " + item + ": " + why,
                          1.3 * SS, INK, S(dw - 20), S(11), max_lines=2) / SS + 3
    # ---- also on saturday
    y = 832
    draw_text(cv, S(M), S(y), "ALSO ON SATURDAY", 2.4 * SS, NAVY, True)
    cv.rect(S(M), S(y + 20), S(W - 2 * M), S(2), INK)
    half = (len(ALSO) + 1) // 2
    base = len(LEADS) + len(MEDIUM)
    for i, (region, line) in enumerate(ALSO):
        col = 0 if i < half else 1
        row = i if i < half else i - half
        x = M + col * ((W - 2 * M) / 2 + 6)
        yy = y + 28 + row * 12.2
        draw_text(cv, S(x), S(yy), str(base + i + 1), 1.3 * SS, RED, True)
        draw_wrapped(cv, S(x + 26), S(yy),
                     region + " - " + line, 1.3 * SS, INK,
                     S((W - 2 * M) / 2 - 34), S(11), max_lines=1)
    # ---- footer
    y = 1006
    cv.rect(S(M), S(y - 6), S(W - 2 * M), S(2), INK)
    draw_text(cv, S(M), S(y), SOURCES_LINE, 1.25 * SS, GREY, False)
    leg = "LEGEND: TEAL CONFIRMED - NAVY OFFICIAL - GOLD REPORTED"
    draw_text(cv, S(W - M) - text_w(leg, 1.25 * SS), S(y), leg, 1.25 * SS,
              GREY, False)
    return cv.downscale(SS)

def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    data = render().png()
    with open(os.path.join(out, "entry.png"), "wb") as f:
        f.write(data)

if __name__ == "__main__":
    main()
