#!/usr/bin/env python3
"""One image: rain starts the second the laundry goes out.

Pure-stdlib raster drawing (zlib/struct PNG), deterministic, no network.
Renders at 2x and box-downsamples to a 1024x1024 PNG at /output/entry.png.
"""
import math
import os
import struct
import zlib
from pathlib import Path

S = 2                 # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)

INK = (38, 44, 66)    # outline navy


def _span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0); x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    x, y, w, h = int(x * S), int(y * S), int(w * S), int(h * S)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), c)


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def outline_poly(pts, w, c=INK):
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        line(x1, y1, x2, y2, w, c)


def outline_ellipse(cx, cy, rx, ry, w, c=INK):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 48
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def drop(cx, cy, r, c=(86, 156, 214)):
    """Fat teardrop: pointed top, round bottom, white glint."""
    poly([(cx, cy - r * 1.9), (cx - r * 0.82, cy + r * 0.25),
          (cx + r * 0.82, cy + r * 0.25)], c)
    ellipse(cx, cy + r * 0.25, r * 0.85, r * 0.8, c)
    ellipse(cx - r * 0.32, cy + r * 0.05, r * 0.2, r * 0.34, (225, 243, 255))


def splash(cx, cy, r, c=(120, 190, 235)):
    arc(cx, cy, r, r * 0.34, math.pi * 0.08, math.pi * 0.92, 5, c)
    for dx, dy in ((-r, -r * 0.55), (-r * 0.45, -r * 0.85), (0, -r),
                   (r * 0.5, -r * 0.8), (r, -r * 0.5)):
        disc(cx + dx, cy + dy, 5.5, c)


def pin(x, y, c):
    rect(x - 7, y - 6, 14, 34, c)
    rect(x - 7, y - 6, 14, 8, INK)


def draw():
    # ---- sky: sunny gold left, storm grey right, diagonal split ----
    for yy in range(H):
        t = yy / H
        y = yy / S
        xb = int((615 - 105 * t) * S)          # boundary drifts left going down
        _span(yy, 0, xb, lerp((126, 199, 238), (255, 226, 158), t))
        _span(yy, xb + 1, W - 1, lerp((74, 88, 112), (128, 142, 160), t))
    # sun glow + smug sun, top-left
    ellipse(168, 158, 150, 150, (255, 240, 180))
    ellipse(168, 158, 118, 118, (255, 228, 130))
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.2
        line(168 + 96 * math.cos(a), 158 + 96 * math.sin(a),
             168 + 138 * math.cos(a), 158 + 138 * math.sin(a), 13, (250, 190, 60))
    disc(168, 158, 88, (255, 205, 66))
    outline_ellipse(168, 158, 88, 88, 6, (214, 144, 32))
    # sunglasses + smirk: the sun is fine, thanks
    rect(96, 128, 62, 40, INK); rect(178, 128, 62, 40, INK)
    line(158, 140, 178, 140, 9, INK)
    line(96, 138, 78, 128, 8, INK); line(240, 138, 258, 128, 8, INK)
    rect(106, 134, 20, 10, (150, 200, 230)); rect(188, 134, 20, 10, (150, 200, 230))
    arc(172, 182, 34, 22, math.pi * 0.15, math.pi * 0.75, 7, (160, 96, 20))

    # ---- ground: sunlit grass left, wet dark patch right ----
    for yy in range(int(800 * S), H):
        t = (yy / S - 800) / 224
        xb = int((505 + 30 * t) * S)
        _span(yy, 0, xb, lerp((122, 196, 92), (84, 160, 70), t))
        _span(yy, xb + 1, W - 1, lerp((86, 128, 84), (62, 102, 70), t))
    ellipse(770, 945, 215, 48, (92, 138, 168))          # puddle under laundry
    ellipse(770, 938, 188, 38, (116, 166, 196))
    for gx, gy in [(80, 880), (150, 960), (300, 900), (60, 990), (380, 975), (240, 845)]:
        for d in (-12, 0, 12):
            line(gx, gy, gx + d, gy - 26, 5, (70, 150, 62))
    for fx, fy, fc in [(120, 920, (255, 120, 150)), (330, 940, (255, 210, 80)),
                       (205, 995, (255, 255, 255)), (420, 890, (255, 150, 90))]:
        for i in range(5):
            a = 2 * math.pi * i / 5
            disc(fx + 11 * math.cos(a), fy + 11 * math.sin(a), 9, fc)
        disc(fx, fy, 7, (250, 190, 60))

    # ---- the cloud: one grumpy cloud, parked exactly over the line ----
    cloud = (86, 100, 128); cloud_hi = (116, 132, 160); cloud_lo = (64, 78, 104)
    for cx, cy, r in [(560, 215, 105), (680, 165, 135), (815, 185, 120),
                       (920, 235, 88), (640, 255, 110), (790, 262, 115)]:
        disc(cx, cy, r, cloud)
    rect(500, 200, 470, 105, cloud)
    for cx, cy, r in [(655, 120, 70), (790, 135, 62), (560, 175, 52)]:
        disc(cx, cy, r, cloud_hi)
    for cx, cy, r in [(565, 290, 62), (675, 308, 72), (800, 308, 72), (905, 288, 58)]:
        disc(cx, cy, r, cloud)
    # grumpy face, eyes aimed down at the laundry
    for ex in (665, 790):
        ellipse(ex, 228, 34, 26, (240, 246, 252))
        disc(ex - 6, 238, 13, INK)
        disc(ex - 10, 233, 4.5, (255, 255, 255))
        line(ex - 38, 196, ex + 34, 210, 13, INK)       # heavy slanted brow
    line(688, 282, 772, 274, 12, INK)                    # flat unimpressed mouth
    line(772, 274, 786, 286, 10, INK)                    # little smug hook

    # ---- clothesline ----
    line(70, 468, 70, 812, 16, (122, 84, 52))
    line(954, 468, 954, 812, 16, (122, 84, 52))
    line(46, 492, 94, 492, 12, (122, 84, 52))
    line(930, 492, 978, 492, 12, (122, 84, 52))
    line(70, 472, 954, 452, 6, (70, 62, 58))

    # striped towel (left, still dry in the sun)
    towel = [(118, 470), (268, 466), (262, 640), (210, 656), (160, 642), (124, 652)]
    poly(towel, (255, 244, 214)); outline_poly(towel, 6)
    for i, c in enumerate([(240, 110, 90), (250, 190, 70), (90, 180, 200), (240, 110, 90)]):
        y0 = 500 + i * 38
        poly([(121, y0), (266, y0 - 3), (265, y0 + 20), (122, y0 + 23)], c)
    pin(140, 466, (240, 110, 90)); pin(246, 462, (250, 190, 70))

    # a pair of small red socks, last dry things in the sun
    for sx in (448, 486):
        sock_s = [(sx, 458), (sx + 28, 458), (sx + 28, 522), (sx + 44, 540),
                  (sx + 44, 562), (sx + 6, 562), (sx, 540)]
        poly(sock_s, (232, 84, 76)); outline_poly(sock_s, 5)
        rect(sx, 458, 28, 14, (255, 244, 214))
    pin(462, 454, (90, 180, 200)); pin(500, 452, (240, 110, 90))

    # THE white shirt: focal point, already spotted
    shirt = [(540, 456), (606, 444), (650, 474), (694, 444), (756, 458),
             (782, 532), (728, 552), (728, 692), (568, 692), (568, 552), (516, 530)]
    poly(shirt, (252, 252, 248)); outline_poly(shirt, 7)
    arc(650, 452, 40, 24, 0, math.pi, 7, INK)
    poly([(568, 640), (728, 640), (728, 692), (568, 692)], (232, 238, 244))
    # dark wet spots blooming on the dry white
    for sx, sy, sr in [(612, 522, 24), (690, 568, 30), (630, 620, 20),
                       (708, 494, 15), (586, 576, 13), (660, 640, 12)]:
        ellipse(sx, sy, sr, sr * 0.8, (176, 202, 226))
        ellipse(sx + 3, sy + 2, sr * 0.6, sr * 0.46, (142, 176, 210))
    ellipse(690, 606, 13, 22, (158, 190, 220))           # soak trails, soft-edged
    ellipse(614, 558, 10, 17, (164, 196, 224))
    pin(572, 452, (250, 190, 70)); pin(724, 448, (90, 180, 200))

    # trousers
    pants = [(806, 452), (892, 450), (900, 668), (862, 668), (850, 540),
             (838, 668), (800, 668)]
    poly(pants, (74, 110, 178)); outline_poly(pants, 6)
    rect(806, 452, 86, 26, (58, 90, 150))
    ellipse(880, 560, 20, 30, (96, 140, 205))            # wet patch
    pin(822, 448, (240, 110, 90)); pin(876, 446, (250, 190, 70))

    # one sock, already dripping
    sock = [(918, 452), (952, 452), (952, 540), (976, 566), (976, 596),
            (928, 596), (918, 566)]
    poly(sock, (250, 196, 70)); outline_poly(sock, 6)
    rect(918, 452, 34, 18, (240, 110, 90))
    drop(950, 640, 13)
    drop(950, 700, 9)

    # ---- rain: only under the cloud, fat first drops ----
    drops = [(520, 360, 15), (585, 330, 12), (640, 392, 17), (700, 345, 13),
             (760, 400, 16), (820, 350, 12), (885, 395, 15), (935, 345, 11),
             (555, 425, 11), (905, 430, 12), (665, 300, 10), (800, 300, 10),
             (612, 468, 14), (688, 512, 15), (745, 452, 11), (850, 470, 12)]
    for dx, dy, dr in drops:
        line(dx + 11, dy - 34, dx + 4, dy - 14, 6, (150, 200, 238))
        drop(dx, dy, dr)
    splash(612, 500, 24); splash(760, 915, 44)
    splash(620, 950, 34); splash(890, 930, 38)

    # ---- owner: just hung the last pin, betrayal dawning ----
    # legs in a startled half-sprint, leaning back
    line(318, 800, 262, 920, 34, (52, 64, 96))           # back leg
    line(262, 920, 238, 968, 30, (52, 64, 96))
    line(356, 800, 430, 892, 34, (62, 76, 112))          # front leg
    line(430, 892, 492, 884, 30, (62, 76, 112))
    ellipse(228, 976, 36, 15, (240, 110, 90))             # shoes
    ellipse(502, 890, 36, 15, (240, 110, 90))
    # torso (teal tee), leaning away from the rain
    torso = [(292, 640), (392, 622), (420, 812), (300, 826)]
    poly(torso, (44, 168, 160)); outline_poly(torso, 7)
    poly([(300, 760), (414, 748), (420, 812), (300, 826)], (34, 140, 134))
    # arm still up at the last clothespin
    line(386, 648, 478, 560, 30, (44, 168, 160))
    line(478, 560, 540, 470, 26, (246, 196, 158))
    disc(546, 462, 20, (246, 196, 158))
    pin(546, 448, (240, 110, 90))
    # other arm clutching the empty basket
    line(306, 656, 238, 742, 30, (44, 168, 160))
    line(238, 742, 252, 806, 26, (246, 196, 158))
    basket = [(168, 806), (330, 806), (308, 902), (192, 902)]
    poly(basket, (196, 138, 80)); outline_poly(basket, 7)
    for i in range(4):
        y0 = 828 + i * 20
        line(176 + i * 4, y0, 322 - i * 4, y0, 6, (160, 106, 56))
    for i in range(5):
        x0 = 196 + i * 28
        line(x0, 810, x0 - 6, 898, 6, (160, 106, 56))
    arc(249, 806, 66, 44, math.pi, 2 * math.pi, 9, (160, 106, 56))
    disc(252, 800, 19, (246, 196, 158))
    # head: big, tilted up at the cloud
    disc(340, 540, 96, (246, 196, 158))
    outline_ellipse(340, 540, 96, 96, 6, (196, 140, 96))
    ellipse(252, 548, 20, 28, (246, 196, 158))           # ear
    # hair: dark bun + fringe
    disc(268, 462, 40, (58, 42, 40))
    arc(340, 528, 98, 96, math.pi * 0.98, math.pi * 2.02, 52, (58, 42, 40))
    poly([(258, 500), (300, 452), (352, 470), (404, 448), (428, 498),
          (384, 478), (340, 492), (296, 476)], (58, 42, 40))
    # betrayal face: brows up-and-angled, wide eyes up-right, open mouth
    line(292, 512, 340, 496, 11, INK)
    line(382, 494, 428, 508, 11, INK)
    for ex in (316, 404):
        ellipse(ex, 540, 27, 32, (255, 255, 255))
        outline_ellipse(ex, 540, 27, 32, 5, INK)
        disc(ex + 10, 524, 12, INK)
        disc(ex + 14, 519, 4.5, (255, 255, 255))
    line(362, 556, 374, 578, 7, (206, 150, 108))         # nose
    ellipse(362, 618, 30, 36, (122, 48, 48))             # open O mouth
    ellipse(362, 636, 19, 15, (232, 120, 130))
    outline_ellipse(362, 618, 30, 36, 6, INK)
    ellipse(282, 596, 24, 14, (248, 160, 140))           # cheeks
    ellipse(438, 590, 22, 13, (248, 160, 140))
    drop(448, 486, 12)                                   # first drop, on her forehead

    # cat sitting dry in the sun patch, smug
    ellipse(118, 846, 52, 40, (250, 160, 80))
    disc(112, 792, 38, (250, 160, 80))
    poly([(82, 768), (88, 732), (112, 758)], (250, 160, 80))
    poly([(118, 756), (142, 732), (146, 770)], (250, 160, 80))
    poly([(88, 760), (92, 742), (104, 756)], (248, 190, 170))
    poly([(126, 754), (138, 742), (140, 762)], (248, 190, 170))
    arc(94, 794, 11, 8, math.pi * 1.05, math.pi * 1.95, 6, INK)
    arc(130, 794, 11, 8, math.pi * 1.05, math.pi * 1.95, 6, INK)
    arc(112, 808, 12, 8, math.pi * 0.1, math.pi * 0.9, 5, INK)
    arc(168, 852, 34, 30, math.pi * 1.2, math.pi * 2.1, 13, (250, 160, 80))
    for sx in (96, 118, 140):
        line(sx, 822, sx, 842, 7, (224, 128, 56))


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return out


def png_bytes(rgb, w=1024, h=1024):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    out_dir = Path("/output") if Path("/output").is_dir() else Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.iterdir():            # clean contents only, never the folder
        if old.is_file():
            old.unlink()
    (out_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
