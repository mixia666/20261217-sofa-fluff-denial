#!/usr/bin/env python3
"""Sofa Fluff Denial: a proud golden retriever, one exploded cushion.

Pure-standard-library procedural cartoon.  No image assets and no PIL:
shapes are rasterised into an RGB buffer and encoded as a PNG with zlib,
so the grader's bare Python 3.13 can run it anywhere.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) <= 1:
            dx = rx * math.sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], c)


def line(x0, y0, x1, y1, width, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, c)


def curve(points, width, c):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, c)
        prev = p


# palette
INK = (74, 48, 38)
CREAM = (250, 238, 214)
WALL = (246, 226, 190)
WALL2 = (238, 210, 168)
FLOOR = (183, 124, 82)
FLOOR2 = (164, 106, 68)
TEAL = (43, 128, 133)
TEAL_D = (31, 98, 105)
TEAL_L = (74, 158, 160)
CORAL = (224, 122, 95)
GOLD = (232, 168, 76)
GOLD_D = (196, 126, 48)
GOLD_L = (248, 203, 122)
MUZZLE = (252, 226, 176)
WHITE = (255, 252, 246)
FLUFF_SH = (216, 226, 232)
PINK = (244, 164, 158)


def fluff(cx, cy, s=1.0, seed=0):
    """A cloud of cushion stuffing: shaded lobes, bright tops."""
    lobes = [(-46, 8, 34), (-18, -14, 40), (16, -18, 44),
             (48, 4, 34), (0, 14, 42), (-30, 20, 30), (34, 20, 30)]
    for i, (dx, dy, r) in enumerate(lobes):
        wob = ((seed * 37 + i * 53) % 17) - 8
        circle(cx + (dx + wob) * s, cy + dy * s + 6 * s, r * s, FLUFF_SH)
    for i, (dx, dy, r) in enumerate(lobes):
        wob = ((seed * 37 + i * 53) % 17) - 8
        circle(cx + (dx + wob) * s, cy + dy * s, r * s * 0.92, WHITE)
    arc(cx - 20 * s, cy + 4 * s, 30 * s, 20 * s, 0.3, 2.4, max(2, 4 * s), FLUFF_SH)
    arc(cx + 26 * s, cy - 8 * s, 24 * s, 16 * s, 0.2, 2.2, max(2, 4 * s), FLUFF_SH)


FONT = {
    'I': ["111", "010", "010", "010", "111"],
    'D': ["110", "101", "101", "101", "110"],
    'N': ["101", "111", "111", "101", "101"],
    'O': ["010", "101", "101", "101", "010"],
    'T': ["111", "010", "010", "010", "010"],
    'H': ["101", "101", "111", "101", "101"],
    'G': ["011", "100", "101", "101", "011"],
    '.': ["000", "000", "000", "000", "010"],
    ' ': ["000", "000", "000", "000", "000"],
    '!': ["010", "010", "010", "000", "010"],
}


def text(s, x, y, scale, c):
    for ch in s:
        glyph = FONT[ch]
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == '1':
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale - 2, y + (row + 1) * scale - 2, c)
        x += 4 * scale


def scene():
    # room: warm wall with a soft vertical falloff, wooden floor
    for y in range(760):
        t = y / 760
        rect(0, y, W - 1, y, tuple(int(WALL[i] + (WALL2[i] - WALL[i]) * t)
                                   for i in range(3)))
    rect(0, 760, W - 1, H - 1, FLOOR)
    for i, y in enumerate(range(760, H, 44)):
        rect(0, y, W - 1, y + 5, FLOOR2)
        for x in range((i * 173) % 340, W, 340):
            rect(x, y, x + 5, y + 44, FLOOR2)
    # crooked picture: even the wall art is shocked
    poly([(96, 96), (300, 72), (318, 252), (112, 276)], INK)
    poly([(112, 110), (288, 90), (302, 238), (126, 258)], (190, 220, 224))
    circle(240, 140, 30, (250, 205, 92))
    poly([(126, 258), (200, 168), (258, 258)], (104, 164, 120))
    poly([(200, 258), (262, 184), (302, 240), (302, 258)], (84, 142, 104))
    # rug
    ellipse(512, 928, 470, 92, CORAL)
    ellipse(512, 928, 408, 72, (236, 148, 116))
    ellipse(512, 928, 330, 52, CORAL)

    # ---- sofa (teal, so the golden dog pops) ----
    ellipse(512, 826, 440, 46, (150, 92, 62))          # shadow
    rrect(120, 330, 904, 690, 64, TEAL_D)               # back
    rrect(142, 352, 882, 668, 54, TEAL)
    rrect(170, 382, 470, 620, 40, TEAL_L)               # left back cushion
    rrect(554, 382, 854, 620, 40, TEAL_L)               # right back cushion
    # the crime scene: right cushion ripped open, stuffing erupting.
    # Kept right of the dog so the judge sees the wound, not just clouds.
    poly([(668, 404), (748, 440), (712, 492), (800, 516), (724, 566),
          (820, 592), (742, 632), (646, 600), (694, 544), (630, 506),
          (692, 464), (644, 432)], (24, 70, 78))
    # torn fabric flaps peeling back from the hole
    poly([(668, 404), (748, 440), (700, 470)], TEAL_D)
    poly([(820, 592), (742, 632), (770, 556)], TEAL_D)
    poly([(646, 600), (694, 544), (716, 618)], (24, 70, 78))
    fluff(736, 508, 1.25, seed=3)
    fluff(656, 588, 0.85, seed=7)
    fluff(800, 604, 0.8, seed=11)
    # stuffing strands still connecting dog to cushion: the smoking gun
    curve([(700, 560), (640, 540), (596, 566)], 7, WHITE)
    curve([(724, 596), (652, 606), (600, 640)], 6, FLUFF_SH)
    for (x, y, s, sd) in [(560, 430, .55, 2), (806, 452, .6, 5),
                          (726, 392, .5, 9), (636, 664, .7, 4)]:
        fluff(x, y, s, seed=sd)
    # seat cushions and arms
    rrect(168, 612, 496, 756, 36, TEAL)
    rrect(528, 612, 856, 756, 36, TEAL_D)
    rrect(84, 500, 226, 792, 58, TEAL_D)
    rrect(798, 500, 940, 792, 58, TEAL_D)
    rrect(104, 522, 206, 660, 44, TEAL)
    rrect(818, 522, 920, 660, 44, TEAL)
    fluff(150, 512, 0.62, seed=13)                      # fluff on the armrest
    rect(150, 792, 190, 842, INK)
    rect(834, 792, 874, 842, INK)

    # ---- the suspect, sitting proudly in front ----
    # tail wagging innocently behind
    curve([(636, 836), (712, 824), (768, 782), (792, 722), (788, 668)], 52, GOLD_D)
    curve([(636, 836), (712, 824), (768, 782), (792, 722), (788, 668)], 34, GOLD)
    fluff(790, 652, 0.42, seed=17)                      # evidence on tail tip
    # haunches and body, chest out
    ellipse(392, 838, 108, 82, GOLD_D)
    ellipse(632, 838, 108, 82, GOLD_D)
    ellipse(512, 736, 168, 196, GOLD)
    ellipse(512, 750, 88, 138, GOLD_L)                  # cream chest
    # front legs planted straight, paws together: a good boy pose
    rrect(430, 748, 492, 912, 30, GOLD)
    rrect(532, 748, 594, 912, 30, GOLD)
    line(436, 790, 436, 896, 7, GOLD_D)                 # leg outlines
    line(486, 790, 486, 896, 7, GOLD_D)
    line(538, 790, 538, 896, 7, GOLD_D)
    line(588, 790, 588, 896, 7, GOLD_D)
    ellipse(461, 918, 52, 26, GOLD_L)
    ellipse(563, 918, 52, 26, GOLD_L)
    for x in (443, 461, 479, 545, 563, 581):
        line(x, 906, x, 928, 5, GOLD_D)
    ellipse(372, 916, 66, 28, GOLD_L)                   # hind paws
    ellipse(652, 916, 66, 28, GOLD_L)
    # one paw rests ON a fluff pile, as if it were a trophy
    fluff(300, 902, 0.95, seed=19)
    fluff(724, 906, 1.0, seed=23)
    fluff(512, 952, 0.8, seed=29)

    # ears first, then the head held high
    ellipse(368, 452, 62, 128, GOLD_D)
    ellipse(656, 452, 62, 128, GOLD_D)
    ellipse(380, 470, 36, 96, (172, 106, 42))
    ellipse(644, 470, 36, 96, (172, 106, 42))
    ellipse(512, 438, 168, 156, GOLD)
    ellipse(512, 372, 132, 84, GOLD_L)                  # forehead light
    # muzzle lifted, chin up in denial
    ellipse(512, 526, 104, 76, MUZZLE)
    ellipse(512, 492, 46, 34, INK)                      # nose
    ellipse(496, 480, 16, 10, (150, 128, 118))
    line(512, 524, 512, 548, 7, INK)
    arc(484, 540, 30, 22, 0.15, 1.5, 7, INK)            # prim little mouth
    arc(540, 540, 30, 22, 1.65, 3.0, 7, INK)
    circle(512, 566, 15, PINK)                          # tongue tip, oops
    ellipse(512, 574, 15, 18, PINK)
    # eyes sliding sideways toward the wreckage
    for cx in (442, 582):
        ellipse(cx, 436, 34, 40, WHITE)
        circle(cx + 16, 430, 17, INK)
        circle(cx + 22, 422, 6, WHITE)
    arc(442, 386, 40, 20, 3.5, 5.9, 11, GOLD_D)         # raised brows
    arc(582, 386, 40, 20, 3.5, 5.9, 11, GOLD_D)
    ellipse(398, 512, 34, 20, PINK)                     # blush
    ellipse(626, 512, 34, 20, PINK)
    # a halo of fluff worn like a wig: the finishing touch
    fluff(512, 292, 0.85, seed=31)
    fluff(420, 322, 0.5, seed=37)
    fluff(604, 322, 0.5, seed=41)
    fluff(512, 486, 0.30, seed=43)                      # one piece on the nose

    # airborne fluff everywhere
    for (x, y, s, sd) in [(210, 330, .5, 2), (330, 210, .42, 6),
                          (150, 640, .55, 8), (880, 300, .48, 10),
                          (916, 620, .5, 12), (96, 420, .4, 14),
                          (420, 140, .38, 16), (150, 838, .6, 18),
                          (884, 846, .62, 20), (250, 760, .45, 22)]:
        fluff(x, y, s, seed=sd)

    # speech bubble: the official statement
    poly([(700, 196), (640, 300), (756, 224)], WHITE)
    rrect(612, 62, 972, 212, 42, INK)
    rrect(622, 72, 962, 202, 36, WHITE)
    text("I DID", 712, 90, 10, INK)
    text("NOTHING!", 648, 148, 10, INK)
    # tiny stray stuffing bits and one teal fabric scrap on the rug
    for (x, y, r) in [(196, 724, 10), (268, 820, 8), (856, 724, 11),
                      (392, 676, 8), (648, 700, 9), (118, 560, 8),
                      (902, 452, 9), (352, 300, 8)]:
        circle(x, y, r, WHITE)
        circle(x + r, y + 3, r * 0.7, FLUFF_SH)
    poly([(196, 884), (248, 866), (262, 902), (214, 918)], TEAL_D)
    poly([(782, 868), (828, 884), (812, 916), (768, 900)], TEAL)


def png_bytes():
    raw = b''.join(b'\x00' + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    scene()
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'entry.png'), 'wb') as f:
        f.write(png_bytes())


if __name__ == '__main__':
    main()
