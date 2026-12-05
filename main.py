#!/usr/bin/env python3
"""Draw the Cutest Puppy — make.fun entry.

Draws ONE original puppy image with code (no photos, no copied artwork,
no network) to /output/entry.png.

Pure-stdlib rasterizer: shapes are drawn onto a 2x supersampled buffer and
downsampled, then encoded as PNG with zlib. Fully deterministic (fixed seed).

Style variants (chosen by the PUPPY_STYLE env var while iterating; the
default is the tournament champion):
  portrait    — big-eyes cartoon close-up, pastel pink/peach, hearts
  meadow      — full-body sitting puppy in a flower meadow, blue sky
  watercolour — soft muted face, layered translucent washes
  pixel       — chunky pixel-art puppy face
  basket      — puppy peeking out of a woven basket, bow on head
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
BW = W * SS                 # buffer width (2048)
RNG = random.Random(20261206)

buf = bytearray(BW * BW * 3)


# ---------------------------------------------------------------- colors
def C(hexstr):
    """'#RRGGBB' -> (r, g, b)."""
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def lerp(a, b, t):
    return (round(a[0] + (b[0] - a[0]) * t),
            round(a[1] + (b[1] - a[1]) * t),
            round(a[2] + (b[2] - a[2]) * t))


def _px(x, y):
    return (y * BW + x) * 3


def _set(x, y, col, alpha=1.0):
    if 0 <= x < BW and 0 <= y < BW:
        i = _px(x, y)
        if alpha >= 1.0:
            buf[i] = col[0]
            buf[i + 1] = col[1]
            buf[i + 2] = col[2]
        else:
            buf[i] = round(buf[i] * (1 - alpha) + col[0] * alpha)
            buf[i + 1] = round(buf[i + 1] * (1 - alpha) + col[1] * alpha)
            buf[i + 2] = round(buf[i + 2] * (1 - alpha) + col[2] * alpha)


def _fill_span(y, x0, x1, col, alpha=1.0):
    """Fill one buffer row span [x0, x1] (1024-space coords already scaled)."""
    if y < 0 or y >= BW:
        return
    x0 = max(0, x0)
    x1 = min(BW - 1, x1)
    if x1 < x0:
        return
    if alpha >= 1.0:
        row = bytes(col) * (x1 - x0 + 1)
        i = _px(x0, y)
        buf[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            _set(x, y, col, alpha)


# ---------------------------------------------------------------- shapes
def ellipse(cx, cy, rx, ry, col, alpha=1.0, rot=0.0, soft=0):
    """Filled ellipse in 1024-space coords; rot in degrees. soft>0 draws the
    shape several times with tiny seeded jitter (watercolour feel)."""
    if soft:
        for _ in range(soft):
            jx = RNG.uniform(-5, 5)
            jy = RNG.uniform(-5, 5)
            ellipse(cx + jx, cy + jy, rx, ry, col, alpha * 0.45, rot)
        return
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    th = math.radians(rot)
    co, si = math.cos(th), math.sin(th)
    a = co * co / (rx * rx) + si * si / (ry * ry)
    b0 = 2 * co * si * (1.0 / (rx * rx) - 1.0 / (ry * ry))
    c0 = si * si / (rx * rx) + co * co / (ry * ry)
    y0 = max(0, int(cy - ry - 2))
    y1 = min(BW - 1, int(cy + ry + 2))
    for y in range(y0, y1 + 1):
        dy = y - cy
        b = b0 * dy
        c = c0 * dy * dy - 1.0
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        x0 = int(cx + (-b - sq) / (2 * a))
        x1 = int(cx + (-b + sq) / (2 * a))
        _fill_span(y, x0, x1, col, alpha)


def circle(cx, cy, r, col, alpha=1.0, soft=0):
    ellipse(cx, cy, r, r, col, alpha, 0.0, soft)


def poly(points, col, alpha=1.0):
    """Scanline fill of a polygon (1024-space coords)."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(BW - 1, int(max(ys)) + 1)
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                if y2p != y1p:
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _fill_span(y, int(xs[i]), int(xs[i + 1]), col, alpha)


def rrect(x, y, w, h, r, col, alpha=1.0):
    """Rounded rectangle, top-left (x, y) in 1024-space."""
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)],
         col, alpha)
    circle(x + r, y + r, r, col, alpha)
    circle(x + w - r, y + r, r, col, alpha)
    circle(x + r, y + h - r, r, col, alpha)
    circle(x + w - r, y + h - r, r, col, alpha)
    # fill the middle cross to be safe
    for yy in range(int((y + r) * SS), int((y + h - r) * SS) + 1):
        _fill_span(yy, int(x * SS), int((x + w) * SS), col, alpha)


def line(x1, y1, x2, y2, w, col, alpha=1.0):
    """Thick line by stamping circles along the segment."""
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    steps = max(1, int(length / max(1.0, w * 0.45)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + dx * t, y1 + dy * t, w / 2.0, col, alpha)


def curve(points, w, col, alpha=1.0):
    """Smooth thick curve through points (Catmull-Rom -> stamps)."""
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
        for k in range(13):
            t = k / 12.0
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            circle(x, y, w / 2.0, col, alpha)


def heart(cx, cy, s, col, alpha=1.0, rot=0.0):
    """Heart centred at (cx, cy), size s (1024-space)."""
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48.0
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t) -
             2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x, -y))
    th = math.radians(rot)
    co, si = math.cos(th), math.sin(th)
    out = []
    for x, y in pts:
        x *= s / 16.0
        y *= s / 16.0
        out.append((cx + x * co - y * si, cy + x * si + y * co))
    poly(out, col, alpha)


def paw(cx, cy, s, col, alpha=1.0):
    """Little paw print: one big pad + three toes."""
    ellipse(cx, cy, 0.34 * s, 0.26 * s, col, alpha)
    circle(cx - 0.30 * s, cy - 0.30 * s, 0.13 * s, col, alpha)
    circle(cx, cy - 0.38 * s, 0.13 * s, col, alpha)
    circle(cx + 0.30 * s, cy - 0.30 * s, 0.13 * s, col, alpha)


def sparkle(cx, cy, s, col, alpha=1.0):
    """Four-point star sparkle."""
    poly([(cx, cy - s), (cx + 0.22 * s, cy - 0.22 * s), (cx + s, cy),
          (cx + 0.22 * s, cy + 0.22 * s), (cx, cy + s),
          (cx - 0.22 * s, cy + 0.22 * s), (cx - s, cy),
          (cx - 0.22 * s, cy - 0.22 * s)], col, alpha)


def vgrad(top, bottom):
    """Vertical gradient background, fast row fills."""
    for y in range(BW):
        t = y / (BW - 1)
        col = lerp(top, bottom, t)
        _fill_span(y, 0, BW - 1, col)


def flower(cx, cy, s, petal, centre):
    for a in range(6):
        ang = math.radians(a * 60)
        ellipse(cx + math.cos(ang) * 0.55 * s, cy + math.sin(ang) * 0.55 * s,
                0.42 * s, 0.42 * s, petal)
    circle(cx, cy, 0.38 * s, centre)


# ---------------------------------------------------------------- PNG out
def write_png(path):
    # downsample 2x2 box average
    out = bytearray()
    for y in range(H):
        out.append(0)  # filter: none
        sy = y * SS
        for x in range(W):
            sx = x * SS
            r = g = b = 0
            for dy in range(SS):
                base = ((sy + dy) * BW + sx) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            out += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 6))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- the puppy
# A parametric cartoon puppy face. (cx, cy) = head centre, s = scale
# (1.0 = head ~600px wide), pal = palette dict, soft = watercolour jitter.
PAL_PORTRAIT = {
    "fur": C("#F2C078"), "fur_light": C("#FBE3B4"), "ear": C("#C98A4B"),
    "ear_in": C("#E8B48A"), "patch": C("#C98A4B"), "cream": C("#FFF6E8"),
    "nose": C("#4A2E1E"), "tongue": C("#FF8FA3"), "tongue_d": C("#E56B85"),
    "blush": C("#FF9FB2"), "iris": C("#3B2416"), "line": C("#5A3A22"),
    "collar": C("#D64545"), "gold": C("#FFC94D"),
}


def draw_face(cx, cy, s, pal, soft=0, tongue=True, collar=True, patch=True,
              bow=False):
    fur, cream = pal["fur"], pal["cream"]
    # ---- floppy ears (behind head)
    ellipse(cx - 268 * s, cy + 30 * s, 92 * s, 205 * s, pal["ear"],
            rot=24, soft=soft)
    ellipse(cx + 268 * s, cy + 30 * s, 92 * s, 205 * s, pal["ear"],
            rot=-24, soft=soft)
    ellipse(cx - 262 * s, cy + 55 * s, 52 * s, 140 * s, pal["ear_in"],
            rot=24, soft=soft)
    ellipse(cx + 262 * s, cy + 55 * s, 52 * s, 140 * s, pal["ear_in"],
            rot=-24, soft=soft)
    # ---- head (thin darker outline ring first, for a clean edge)
    ellipse(cx, cy, 308 * s, 290 * s, pal["ear"], soft=soft)
    ellipse(cx, cy, 300 * s, 282 * s, fur, soft=soft)
    ellipse(cx, cy - 60 * s, 250 * s, 200 * s, pal["fur_light"], soft=soft)
    # forehead tuft
    poly([(cx - 52 * s, cy - 258 * s), (cx - 18 * s, cy - 302 * s),
          (cx + 8 * s, cy - 258 * s)], fur, alpha=0.5 if soft else 1.0)
    poly([(cx - 6 * s, cy - 262 * s), (cx + 28 * s, cy - 306 * s),
          (cx + 56 * s, cy - 262 * s)], fur, alpha=0.5 if soft else 1.0)
    # ---- eye patch (asymmetric charm) over the left eye
    if patch:
        ellipse(cx - 108 * s, cy - 18 * s, 128 * s, 118 * s, pal["patch"],
                soft=soft)
    # ---- huge glossy eyes
    for ex in (cx - 112 * s, cx + 112 * s):
        circle(ex, cy - 6 * s, 68 * s, C("#FFFFFF"), soft=soft)
        circle(ex, cy - 2 * s, 42 * s, pal["iris"], soft=soft)
        circle(ex, cy + 2 * s, 25 * s, C("#1E120A"), soft=soft)
        circle(ex - 15 * s, cy - 20 * s, 15 * s, C("#FFFFFF"), soft=soft)
        circle(ex + 16 * s, cy + 14 * s, 7 * s, C("#FFFFFF"), soft=soft)
        # eyelashes
        for k, a in enumerate((-38, -14, 10)):
            ang = math.radians(a - 90)
            x0 = ex + math.cos(ang) * 66 * s
            y0 = cy - 6 * s + math.sin(ang) * 66 * s
            x1 = ex + math.cos(ang) * 86 * s
            y1 = cy - 6 * s + math.sin(ang) * 86 * s
            line(x0, y0, x1, y1, 7 * s, pal["line"])
    # ---- muzzle
    ellipse(cx, cy + 138 * s, 188 * s, 118 * s, cream, soft=soft)
    # ---- nose (rounded, with shine)
    poly([(cx - 58 * s, cy + 78 * s), (cx + 58 * s, cy + 78 * s),
          (cx + 30 * s, cy + 132 * s), (cx, cy + 142 * s),
          (cx - 30 * s, cy + 132 * s)], pal["nose"])
    ellipse(cx - 18 * s, cy + 92 * s, 16 * s, 10 * s, C("#FFFFFF"),
            alpha=0.55)
    # ---- philtrum + smile
    line(cx, cy + 140 * s, cx, cy + 172 * s, 7 * s, pal["line"])
    curve([(cx, cy + 170 * s), (cx - 40 * s, cy + 208 * s),
           (cx - 88 * s, cy + 196 * s), (cx - 112 * s, cy + 168 * s)],
          7 * s, pal["line"])
    curve([(cx, cy + 170 * s), (cx + 40 * s, cy + 208 * s),
           (cx + 88 * s, cy + 196 * s), (cx + 112 * s, cy + 168 * s)],
          7 * s, pal["line"])
    # ---- tongue peeking out (rounded U-shape)
    if tongue:
        rrect(cx - 50 * s, cy + 186 * s, 100 * s, 76 * s, 26 * s,
              pal["tongue"])
        circle(cx, cy + 258 * s, 50 * s, pal["tongue"])
        line(cx, cy + 206 * s, cx, cy + 286 * s, 5 * s, pal["tongue_d"])
    # ---- blush
    ellipse(cx - 196 * s, cy + 118 * s, 50 * s, 28 * s, pal["blush"],
            alpha=0.55, soft=soft)
    ellipse(cx + 196 * s, cy + 118 * s, 50 * s, 28 * s, pal["blush"],
            alpha=0.55, soft=soft)
    # ---- bow on head
    if bow:
        poly([(cx - 30 * s, cy - 250 * s), (cx - 130 * s, cy - 300 * s),
              (cx - 130 * s, cy - 200 * s)], C("#E4576B"))
        poly([(cx + 30 * s, cy - 250 * s), (cx + 130 * s, cy - 300 * s),
              (cx + 130 * s, cy - 200 * s)], C("#E4576B"))
        circle(cx, cy - 250 * s, 26 * s, C("#D64545"))
    # ---- collar + heart tag
    if collar:
        curve([(cx - 260 * s, cy + 268 * s), (cx - 130 * s, cy + 322 * s),
               (cx, cy + 336 * s), (cx + 130 * s, cy + 322 * s),
               (cx + 260 * s, cy + 268 * s)], 26 * s, pal["collar"])
        circle(cx, cy + 348 * s, 30 * s, pal["gold"])
        heart(cx, cy + 352 * s, 15, C("#D64545"))


def draw_paws(cx, cy, s, pal):
    for px in (cx - 130 * s, cx + 130 * s):
        ellipse(px, cy, 100 * s, 58 * s, pal["cream"])
        for k in (-1, 0, 1):
            line(px + k * 42 * s, cy - 30 * s, px + k * 42 * s, cy + 12 * s,
                 5 * s, pal["line"], alpha=0.7)


# ---------------------------------------------------------------- styles
def style_portrait():
    """Champion candidate A: big-eyes close-up on pastel pink/peach."""
    vgrad(C("#FFE7D6"), C("#FFD2DE"))
    # soft sun glow behind the head
    circle(512, 470, 380, C("#FFF3E0"), alpha=0.5)
    circle(512, 470, 300, C("#FFF8EC"), alpha=0.5)
    # floating hearts + sparkles
    for (hx, hy, hs, a) in [(150, 150, 26, 0.85), (880, 130, 20, 0.8),
                            (905, 830, 24, 0.85), (120, 850, 18, 0.8),
                            (820, 60, 14, 0.7), (210, 70, 14, 0.7)]:
        heart(hx, hy, hs, C("#FF8FA3"), alpha=a)
    for (sx, sy, ss) in [(300, 130, 14), (720, 110, 11), (940, 480, 12),
                         (90, 480, 11), (700, 880, 12), (330, 900, 10)]:
        sparkle(sx, sy, ss, C("#FFFFFF"), alpha=0.9)
    paw(140, 330, 42, C("#FFFFFF"), alpha=0.35)
    paw(895, 620, 38, C("#FFFFFF"), alpha=0.35)
    # body + paws at the bottom
    ellipse(512, 1010, 340, 190, PAL_PORTRAIT["fur"])
    ellipse(512, 990, 300, 150, PAL_PORTRAIT["fur_light"])
    draw_paws(512, 952, 1.0, PAL_PORTRAIT)
    draw_face(512, 500, 1.0, PAL_PORTRAIT)


def style_meadow():
    """Candidate B: full-body sitting puppy in a flower meadow."""
    vgrad(C("#BFE8FF"), C("#EAFBFF"))
    circle(150, 130, 62, C("#FFD94D"))
    circle(150, 130, 78, C("#FFE98A"), alpha=0.5)
    # clouds
    for (cx, cy, s) in [(330, 130, 1.0), (760, 100, 0.8), (900, 210, 0.6)]:
        circle(cx, cy, 46 * s, C("#FFFFFF"), alpha=0.95)
        circle(cx + 44 * s, cy + 8 * s, 36 * s, C("#FFFFFF"), alpha=0.95)
        circle(cx - 44 * s, cy + 10 * s, 32 * s, C("#FFFFFF"), alpha=0.95)
    # grass
    for y in range(int(760 * SS), BW):
        t = (y - 760 * SS) / (BW - 760 * SS)
        _fill_span(y, 0, BW - 1, lerp(C("#8FD97A"), C("#5CB85C"), t))
    # sitting body
    ellipse(512, 830, 235, 185, PAL_PORTRAIT["fur"])
    ellipse(512, 830, 185, 145, PAL_PORTRAIT["fur_light"])
    ellipse(300, 900, 90, 60, PAL_PORTRAIT["fur"])   # haunch
    ellipse(724, 900, 90, 60, PAL_PORTRAIT["fur"])
    draw_paws(512, 950, 0.95, PAL_PORTRAIT)
    # tail wagging out to the side
    curve([(700, 880), (800, 900), (860, 840), (850, 760)],
          34, PAL_PORTRAIT["fur"])
    circle(850, 750, 30, PAL_PORTRAIT["fur_light"])
    draw_face(512, 470, 0.78, PAL_PORTRAIT, collar=True)
    # flowers + butterfly
    for (fx, fy, pet, cen) in [(150, 830, C("#FF8FA3"), C("#FFD94D")),
                               (880, 860, C("#FFFFFF"), C("#FFD94D")),
                               (250, 950, C("#C9A7EB"), C("#FFD94D")),
                               (800, 960, C("#FF8FA3"), C("#FFFFFF")),
                               (90, 940, C("#FFFFFF"), C("#FFD94D"))]:
        flower(fx, fy, 26, pet, cen)
    poly([(690, 300), (726, 268), (724, 306)], C("#B388EB"))
    poly([(690, 300), (726, 332), (724, 296)], C("#B388EB"))
    poly([(690, 300), (654, 268), (656, 306)], C("#9575CD"))
    poly([(690, 300), (654, 332), (656, 296)], C("#9575CD"))
    circle(690, 300, 7, C("#5D4037"))


def style_watercolour():
    """Candidate C: soft muted washes on paper cream."""
    vgrad(C("#FBF3E4"), C("#F3E2C8"))
    pal = dict(PAL_PORTRAIT)
    pal.update({"fur": C("#E8C9A0"), "fur_light": C("#F4E3C2"),
                "ear": C("#C9A06B"), "ear_in": C("#DDB98C"),
                "patch": C("#C9A06B"), "cream": C("#FDF8EE")})
    # translucent wash blobs
    for (bx, by, br, bc) in [(250, 250, 260, C("#F6D9E8")),
                             (800, 750, 300, C("#D9E8F6")),
                             (800, 220, 220, C("#F6E8C9")),
                             (220, 800, 240, C("#E8D9F6"))]:
        circle(bx, by, br, bc, alpha=0.35, soft=3)
    ellipse(512, 1010, 340, 190, pal["fur"], soft=3)
    draw_paws(512, 952, 1.0, pal)
    draw_face(512, 500, 1.0, pal, soft=3, collar=False)


PIXEL_MAP = [
    "............................",
    "....EE................EE....",
    "....EEE..............EEE....",
    "....EEEE............EEEE....",
    "....EEEEE..........EEEEE....",
    ".....EEEEE........EEEEE.....",
    "......FFFFFFFFFFFFFFFFFF....",
    "....FFFFFFFFFFFFFFFFFFFFFF..",
    "...FFFFFFFFFFFFFFFFFFFFFFFF.",
    "...FFWWWWFFFFFFFFFFWWWWFF...",
    "...FWWWWWWFFFFFFFFWWWWWWF...",
    "...FWWKKWWFFFFFFFFWWKKWWF...",
    "...FWWKWWKFFFFFFFFWKWWKWF...",
    "...FWWWWWWFFFFFFFFWWWWWWF...",
    "...FFWWWWFFFFFFFFFFWWWWFF...",
    "....FFFFFFFFFFFFFFFFFFFF....",
    "....FFFPPFFFFFFFFFFPPFFF....",
    "....FFFFCCCCCCCCCCCCFFFF....",
    "....FFFCCCCCCCCCCCCCCFFF....",
    ".....FFCCCNNNNNNNCCCFF......",
    ".....FFCCNNNNNNNNNCCFF......",
    "......FFCCNNNNNNNCCFF.......",
    "......FFFCCNNNNNCCFFF.......",
    ".......FFFCCCCCCFFF.........",
    "........FFFCCCCFFF..........",
    ".........FFCCTTTCFF.........",
    ".........FFTTTTTTFF.........",
    "..........FFTTTFF...........",
    "...........FFFFF............",
    "............................",
]


def style_pixel():
    """Candidate D: chunky pixel-art puppy on a soft sky."""
    vgrad(C("#D6F0FF"), C("#FFF1D6"))
    heart(140, 140, 22, C("#FF8FA3"), alpha=0.8)
    heart(890, 130, 18, C("#FF8FA3"), alpha=0.8)
    sparkle(820, 880, 14, C("#FFFFFF"), alpha=0.9)
    sparkle(180, 880, 12, C("#FFFFFF"), alpha=0.9)
    cols = {"F": C("#F2C078"), "E": C("#C98A4B"), "W": C("#FFFFFF"),
            "K": C("#2A1A10"), "P": C("#FF9FB2"), "C": C("#FFF6E8"),
            "N": C("#4A2E1E"), "T": C("#FF8FA3")}
    n = len(PIXEL_MAP)
    cell = 30
    ox = (W - n * cell) // 2
    oy = (H - n * cell) // 2 - 20
    for r, row in enumerate(PIXEL_MAP):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = cols[ch]
            x0, y0 = ox + c * cell, oy + r * cell
            for yy in range(int(y0 * SS), int((y0 + cell) * SS)):
                _fill_span(yy, int(x0 * SS), int((x0 + cell - 2) * SS), col)


def style_basket():
    """Candidate E: puppy peeking out of a woven basket, bow on head."""
    vgrad(C("#FFE7D6"), C("#FFD2DE"))
    for (hx, hy, hs) in [(150, 140, 24), (880, 130, 20), (905, 480, 16)]:
        heart(hx, hy, hs, C("#FF8FA3"), alpha=0.85)
    draw_face(512, 430, 0.86, PAL_PORTRAIT, bow=True, collar=False)
    # woven basket
    poly([(180, 780), (844, 780), (800, 1000), (224, 1000)], C("#B07A3E"))
    for y in (820, 870, 920, 970):
        line(200, y, 824, y, 8, C("#8A5A28"))
    for x in range(240, 800, 56):
        line(x, 780, x - 18, 1000, 8, C("#8A5A28"))
    ellipse(512, 782, 340, 34, C("#C98A4B"))
    ellipse(512, 782, 300, 22, C("#D99A55"))
    # paws draped over the rim
    ellipse(380, 790, 82, 42, PAL_PORTRAIT["cream"])
    ellipse(644, 790, 82, 42, PAL_PORTRAIT["cream"])


STYLES = {"portrait": style_portrait, "meadow": style_meadow,
          "watercolour": style_watercolour, "pixel": style_pixel,
          "basket": style_basket}

# Tournament champion (default). Updated after rendering all candidates
# and judging them against the RULES.txt rubric.
CHAMPION = "portrait"


def main():
    style = os.environ.get("PUPPY_STYLE", CHAMPION)
    if style not in STYLES:
        raise SystemExit(f"unknown style {style!r}")
    STYLES[style]()
    out = os.environ.get("OUT", "/output/entry.png")
    size = write_png(out)
    print(f"style={style} wrote {out} ({size} bytes)")


if __name__ == "__main__":
    main()
