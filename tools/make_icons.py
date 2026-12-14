"""Draw the toolbar icons. Pure Python PNG.

    py -3.10 tools/make_icons.py

A FILLED, wide red-orange cylinder (the safety zone) with a thin dark rod (the screw)
through it. Trajectories From Cylinders has an outline cylinder with an orange axis line,
so the two must not look alike: this one is solid colour, the other line art.
"""

import math
import os
import struct
import zlib

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'resources', 'SafetyCylinders_v2')
INK = (70, 40, 30, 255)
FILL = (235, 80, 40, 255)
CAP = (255, 150, 110, 255)
ROD = (40, 40, 40, 255)


def png(path, size, px):
    raw = b''.join(b'\x00' + bytes(c for p in row for c in p) for row in px)

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data
                + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n')
        fh.write(chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)))
        fh.write(chunk(b'IDAT', zlib.compress(raw, 9)))
        fh.write(chunk(b'IEND', b''))


def _seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - ax - t * vx, py - ay - t * vy)


def _ell(px, py, cx, cy, a, b, ang):
    """Ellipse 'radius' of a point: < 1 inside."""
    ca, sa = math.cos(ang), math.sin(ang)
    x, y = px - cx, py - cy
    u, v = x * ca + y * sa, -x * sa + y * ca
    return math.hypot(u / a, v / b)


def draw(size):
    ss = 4
    n = size * ss
    w = max(1.2, n / 16.0)
    c0 = (0.34 * n, 0.66 * n)          # lower-left end
    c1 = (0.66 * n, 0.34 * n)          # upper-right end (the visible cap)
    ax = math.atan2(c1[1] - c0[1], c1[0] - c0[0])
    across = ax + math.pi / 2
    a, b = 0.27 * n, 0.11 * n          # cap ellipse, its long side across the axis
    d = (math.cos(ax), math.sin(ax))
    rod0 = (c0[0] - d[0] * 0.26 * n, c0[1] - d[1] * 0.26 * n)
    rod1 = (c1[0] + d[0] * 0.26 * n, c1[1] + d[1] * 0.26 * n)
    cov = [[None] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            fx, fy = x + 0.5, y + 0.5
            # body: between the two ends, within a across the axis
            rx, ry = fx - c0[0], fy - c0[1]
            t = rx * d[0] + ry * d[1]
            s = -rx * d[1] + ry * d[0]
            L = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
            e0 = _ell(fx, fy, c0[0], c0[1], b, a, ax)
            e1 = _ell(fx, fy, c1[0], c1[1], b, a, ax)
            inside = (0 <= t <= L and abs(s) <= a) or e0 <= 1 or e1 <= 1
            if inside:
                cov[y][x] = FILL
                if e1 <= 1:
                    cov[y][x] = CAP
                # outline: body sides, far cap rim, near cap rim
                if (0 <= t <= L and abs(abs(s) - a) < w / 2.2) or (e0 <= 1 and e0 > 1 - w / (1.6 * b) and t < 0) \
                        or abs(e1 - 1) < w / (2.2 * b):
                    cov[y][x] = INK
            elif abs(e1 - 1) < w / (2.2 * b) or (abs(e0 - 1) < w / (2.2 * b) and t < 0):
                cov[y][x] = INK
            # the rod: drawn over everything, it runs through the zone
            if _seg_dist(fx, fy, rod0[0], rod0[1], rod1[0], rod1[1]) < w / 1.3:
                cov[y][x] = ROD
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(ss):
                for sx in range(ss):
                    c = cov[y * ss + sy][x * ss + sx]
                    if c:
                        acc[0] += c[0]
                        acc[1] += c[1]
                        acc[2] += c[2]
                        acc[3] += 1
            k = acc[3]
            row.append((acc[0] // k, acc[1] // k, acc[2] // k, 255 * k // (ss * ss)) if k else (0, 0, 0, 0))
        rows.append(row)
    return rows


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for s in (16, 32, 64):
        png(os.path.join(OUT, '%dx%d.png' % (s, s)), s, draw(s))
    print('icons written to', OUT)
