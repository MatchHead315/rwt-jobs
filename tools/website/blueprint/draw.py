#!/usr/bin/env python3
"""Draws one house two ways, in blueprint line style, as SVG:
  elevation() - the front elevation (for page backgrounds)
  section()   - the same house with the front wall removed (for the checklist)
All geometry is in feet (y up, 0 = grade) and converted at 16 units per foot."""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = json.load(open(os.path.join(HERE, 'hershey.json')))['rowmans']


def f(v):
    s = '%.1f' % v
    if s.endswith('.0'):
        s = s[:-2]
    return '0' if s == '-0' else s


class Dwg:
    def __init__(self, W, H, x0, gy, S=16.0):
        self.W, self.H, self.x0, self.gy, self.S = W, H, x0, gy, S
        self.g, self.keys = {}, []

    def X(self, x): return self.x0 + x * self.S
    def Y(self, y): return self.gy - y * self.S

    def add(self, grp, cls, d):
        k = (grp, cls)
        if k not in self.g:
            self.g[k] = []
            self.keys.append(k)
        self.g[k].append(d)

    def poly(self, pts, cls='k1', grp='det', close=False):
        d = 'M' + 'L'.join('%s %s' % (f(self.X(x)), f(self.Y(y))) for x, y in pts) + ('Z' if close else '')
        self.add(grp, cls, d)

    def line(self, x1, y1, x2, y2, cls='k1', grp='det'):
        self.poly([(x1, y1), (x2, y2)], cls, grp)

    def rect(self, x, y, w, h, cls='k1', grp='det'):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], cls, grp, close=True)

    def box(self, x1, y1, x2, y2, cls='k1', grp='det'):
        self.rect(x1, y1, x2 - x1, y2 - y1, cls, grp)

    def fill(self, pts, grp='poche', cls='pf'):
        self.poly(pts, cls, grp, close=True)

    def fbox(self, x1, y1, x2, y2, grp='poche', cls='pf'):
        self.fill([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], grp, cls)

    def cut(self, x1, y1, x2, y2, grp='cut'):
        """A cut-through piece of structure: tinted fill plus a heavy outline."""
        self.fbox(x1, y1, x2, y2, grp)
        self.box(x1, y1, x2, y2, 'k2', grp)

    def cutpoly(self, pts, grp='cut'):
        self.fill(pts, grp)
        self.poly(pts, 'k2', grp, close=True)

    def circle(self, cx, cy, r, cls='k1', grp='det'):
        X, Y, R = self.X(cx), self.Y(cy), r * self.S
        self.add(grp, cls, 'M%s %sa%s %s 0 1 0 %s 0a%s %s 0 1 0 %s 0Z' % (f(X - R), f(Y), f(R), f(R), f(2 * R), f(R), f(R), f(-2 * R)))

    def arc(self, cx, cy, rx, ry, a0, a1, cls='k1', grp='det', n=None, move=True):
        """Elliptical arc sampled as a polyline. Angles in degrees, counter-clockwise, 0 = +x."""
        n = n or max(4, int(abs(a1 - a0) / 9))
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.poly(pts, cls, grp)
        return pts

    def hsegs(self, y, x1, x2, holes, cls='k0', grp='tex'):
        """Horizontal line from x1 to x2 with gaps where something sits in front."""
        cur = x1
        for a, b in sorted(h for h in holes if h[1] > x1 and h[0] < x2):
            if a > cur + 0.15:
                self.line(cur, y, min(a, x2), y, cls, grp)
            cur = max(cur, b)
        if cur < x2 - 0.15:
            self.line(cur, y, x2, y, cls, grp)

    def hatch(self, x1, y1, x2, y2, step=0.5, slope=1.0, cls='k0', grp='tex'):
        """Diagonal hatch clipped to a box."""
        w, h = x2 - x1, y2 - y1
        c = -h if slope > 0 else 0
        end = w if slope > 0 else w + h
        c += step / 2
        while c < end:
            # line y = slope*(x - c) in box-local coordinates
            pts = []
            for lx in (0, w):
                ly = slope * (lx - c)
                if 0 <= ly <= h:
                    pts.append((lx, ly))
            for ly in (0, h):
                lx = ly / slope + c
                if 0 < lx < w:
                    pts.append((lx, ly))
            if len(pts) >= 2:
                pts.sort()
                self.line(x1 + pts[0][0], y1 + pts[0][1], x1 + pts[-1][0], y1 + pts[-1][1], cls, grp)
            c += step

    def text(self, x, y, txt, h=1.0, cls='kt', grp='text', anchor='start'):
        """Single-stroke drafting lettering. h = cap height in feet, y = baseline."""
        sc = h * self.S / 21.0
        width = sum(FONT['g'].get(c, FONT['g']['?'])['w'] for c in txt) * sc
        cur = self.X(x) - (width if anchor == 'end' else width / 2 if anchor == 'middle' else 0)
        by = self.Y(y)
        for c in txt:
            gl = FONT['g'].get(c, FONT['g']['?'])
            for st in gl['s']:
                self.add(grp, cls, 'M' + 'L'.join('%s %s' % (f(cur + (px - gl['l']) * sc), f(by + (py - 9) * sc)) for px, py in st))
            cur += gl['w'] * sc
        return width / self.S

    def cloud(self, cx, cy, rx, ry, bumps=9, a0=0, a1=360, cls='k1', grp='land', bulge=0.22, close=True):
        """Scalloped outline (tree canopy, shrub)."""
        pts = []
        for i in range(bumps + 1):
            a = math.radians(a0 + (a1 - a0) * i / bumps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        d = 'M%s %s' % (f(self.X(pts[0][0])), f(self.Y(pts[0][1])))
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            mx, my = (xa + xb) / 2, (ya + yb) / 2
            ox, oy = mx - cx, my - cy
            k = 1 + bulge * 2
            d += 'Q%s %s %s %s' % (f(self.X(cx + ox * k)), f(self.Y(cy + oy * k)), f(self.X(xb)), f(self.Y(yb)))
        self.add(grp, cls, d + ('Z' if close and a1 - a0 >= 360 else ''))

    def tube(self, pts, w=0.7, cls='k1', grp='det', ribs=0.45):
        """A duct or pipe drawn as two parallel lines along a path, with optional ribs."""
        left, right, acc = [], [], 0.0
        for i, (x, y) in enumerate(pts):
            x2, y2 = pts[min(i + 1, len(pts) - 1)]
            x1, y1 = pts[max(i - 1, 0)]
            dx, dy = x2 - x1, y2 - y1
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * w / 2, dx / L * w / 2
            left.append((x + nx, y + ny))
            right.append((x - nx, y - ny))
            if ribs and i:
                acc += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
                if acc >= ribs:
                    acc = 0
                    self.line(x + nx, y + ny, x - nx, y - ny, 'k0', grp)
        self.poly(left, cls, grp)
        self.poly(right, cls, grp)

    def bez(self, p0, p1, p2, p3, n=18):
        return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
                 (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]) for t in [i / n for i in range(n + 1)]]

    ATTR = {
        'k3': 'stroke-width="3.2"', 'k2': 'stroke-width="2.2"', 'k1': 'stroke-width="1.35"', 'k0': 'stroke-width=".9" stroke-opacity=".6"',
        'kd': 'stroke-width="1" stroke-opacity=".75" stroke-dasharray="5 5"', 'kt': 'stroke-width="1.25"', 'kg': 'stroke-width="1" stroke-opacity=".16"',
    }

    def svg(self, timing=None, title='', decorative=False):
        """timing: {grp: (delay_s, duration_s)} turns on the draw-in animation for that group (needs the .draw/.fade rules in SVG_CSS)."""
        acc = 'aria-hidden="true"' if decorative else 'role="img" aria-label="%s"' % title
        out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" %s fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" style="display: block; width: 100%%; height: 100%%">' % (self.W, self.H, acc)]
        for grp, c in self.keys:
            d = ''.join(self.g[(grp, c)])
            t = (timing or {}).get(grp)
            if c == 'pf':
                st = ' class="fade" style="animation-delay: %ss"' % f2(t[0] + t[1] * 0.6) if t else ''
                out.append('<path d="%s" fill="currentColor" fill-opacity=".13" stroke="none"%s></path>' % (d, st))
            elif c in ('kd', 'kg'):
                st = ' class="fade" style="animation-delay: %ss"' % f2(t[0] + t[1] * 0.6) if t else ''
                out.append('<path d="%s" %s%s></path>' % (d, self.ATTR[c], st))
            else:
                st = ' pathLength="1" class="draw" style="animation-delay: %ss; animation-duration: %ss"' % (f2(t[0]), f2(t[1])) if t else ''
                out.append('<path d="%s" %s%s></path>' % (d, self.ATTR[c], st))
        out.append('</svg>')
        return '\n'.join(out)


def f2(v):
    return ('%.2f' % v).rstrip('0').rstrip('.')


# ---------------------------------------------------------------- shared house geometry (feet)
FF1, C1, FF2, C2, PL = 4.0, 14.0, 15.5, 25.0, 26.0     # floors, ceilings, top of wall
MW = 30.0                                              # main block width
PITCH, RX, RT, OH = 10 / 12, 15.0, 0.977, 1.5          # main roof
GX0, GX1, GSLAB, GPL = 30.0, 48.0, 0.5, 10.5           # garage
GP, GRX, GRT, GOH = 7 / 12, 39.0, 0.81, 1.0
PART = 17.5                                            # interior wall centre line


def rtop(x): return PL + RT + PITCH * (x if x <= RX else MW - x)
def gtop(x): return GPL + GRT + GP * ((x - GX0) if x <= GRX else (GX1 - x))


def deck_and_ac(d, lattice=True):
    """Side deck with front steps, and the outdoor AC unit. Same in both drawings."""
    g = 'deck'
    d.box(-10, 3.3, 0, 4.0, 'k2', g)                              # rim
    for px in (-9.75, -5.2, -0.65):                                 # posts
        d.box(px, 0, px + 0.4, 3.3, 'k1', g)
    sx1, sx2 = -7.7, -3.5                                           # steps toward the viewer
    d.box(sx1, 0, sx2, 3.33, 'k1', g)
    for i in range(1, 5):
        d.line(sx1, i * 0.667, sx2, i * 0.667, 'k1', g)
    if lattice:
        for (a, b) in ((-9.35, sx1 - 0.1), (sx2 + 0.1, -0.65)):
            d.hatch(a, 0.25, b, 3.2, 0.62, 1.0, 'k0', 'tex')
            d.hatch(a, 0.25, b, 3.2, 0.62, -1.0, 'k0', 'tex')
    for (a, b) in ((-10, sx1), (sx2, 0)):                           # railing either side of the steps
        d.line(a, 7.0, b, 7.0, 'k2', g)
        d.line(a, 6.72, b, 6.72, 'k1', g)
        d.line(a, 4.35, b, 4.35, 'k1', g)
        x = a + 0.45
        while x < b - 0.2:
            d.line(x, 4.35, x, 6.72, 'k0', 'tex')
            x += 0.42
    for px in (-10, sx1 - 0.3, sx2, -0.3):
        d.box(px, 4.0, px + 0.3, 7.25, 'k1', g)
    # AC condenser on its pad
    d.box(-14.0, 0, -10.7, 0.25, 'k1', g)
    d.box(-13.7, 0.25, -11.0, 3.1, 'k2', g)
    d.box(-13.8, 3.1, -10.9, 3.3, 'k1', g)
    y = 0.6
    while y < 3.0:
        d.line(-13.5, y, -11.2, y, 'k0', 'tex')
        y += 0.3
    d.box(-12.0, 1.3, -11.4, 2.3, 'k1', g)                          # service panel


def chimney(d, g='roof'):
    x1, x2, top = 5.0, 7.6, 40.2
    d.poly([(x1, rtop(x1)), (x1, top), (x2, top), (x2, rtop(x2))], 'k2', g)
    d.box(x1 - 0.25, top, x2 + 0.25, top + 0.45, 'k2', g)
    d.box(x1 + 0.7, top + 0.45, x2 - 0.7, top + 0.95, 'k1', g)
    y = rtop(x2) + 0.5
    while y < top - 0.2:
        d.line(max(x1, (y - PL - RT) / PITCH) if y < rtop(x2) else x1, y, x2, y, 'k0', 'tex')
        y += 0.62


def ground(d, x1, x2, skip=()):
    d.hsegs(0, x1, x2, list(skip), 'k3', 'ground')
    x = x1 + 0.8
    while x < x2 - 1:                                               # earth hatch in loose clusters
        if not any(a - 1 < x < b + 1 for a, b in skip):
            for k in range(3):
                d.line(x + k * 0.5, -0.15, x + k * 0.5 - 0.55, -0.75, 'k0', 'tex')
        x += 3.4


# ---------------------------------------------------------------- 1. FRONT ELEVATION
def elevation():
    d = Dwg(2400, 724, 960, 664)     # 150 ft wide sheet; main gable on the centre line, ground near the bottom edge
    for i in range(0, 31):                                          # faint 5 ft drafting grid (a line on each edge too, so the sheet can repeat sideways on very wide screens)
        d.add('grid', 'kg', 'M%d 0V%d' % (i * 80, d.H))
    for i in range(-0, 9):
        d.add('grid', 'kg', 'M0 %dH%d' % (664 - i * 80, d.W))
    ground(d, -60.0, 90.0)                                         # edge to edge, same reason

    # ---- main block outline
    g = 'main'
    rb = lambda x: rtop(x) - 0.78                                   # underside of the rake board
    d.poly([(0, 0), (0, rb(0))], 'k3', g)
    d.poly([(MW, GPL + GRT), (MW, rb(MW))], 'k3', g)
    d.poly([(-OH, rtop(-OH)), (RX, rtop(RX)), (MW + OH, rtop(MW + OH))], 'k3', 'roof')
    d.poly([(-OH, rb(-OH)), (RX, rb(RX)), (MW + OH, rb(MW + OH))], 'k1', 'roof')
    for s in (-1, 1):                                               # eave ends, soffit, gutter
        ex = -OH if s < 0 else MW + OH
        wx = 0 if s < 0 else MW
        d.line(ex, rtop(ex), ex, rb(ex), 'k2', 'roof')
        d.line(ex, rb(ex), wx, rb(ex), 'k1', 'roof')
        d.poly([(ex, rtop(ex) - 0.1), (ex + s * 0.5, rtop(ex) - 0.1), (ex + s * 0.5, rtop(ex) - 0.5), (ex + s * 0.3, rtop(ex) - 0.7), (ex, rtop(ex) - 0.7)], 'k1', 'roof')
    d.line(0.4, FF1, 0.4, rb(0.4), 'k1', g)                         # corner boards
    d.line(MW - 0.4, GPL + GRT + 0.6, MW - 0.4, rb(MW - 0.4), 'k1', g)
    chimney(d)

    # ---- foundation, stoop and portico
    d.line(0, FF1, MW, FF1, 'k2', g)
    d.hsegs(FF1 - 0.28, 0, MW, [(4.2, 11.2)], 'k1', g)
    d.box(12.5, 1.6, 14.1, 2.4, 'k1', 'open')                       # crawlspace vent
    for i in range(1, 4):
        d.line(12.6, 1.6 + i * 0.2, 14.0, 1.6 + i * 0.2, 'k0', 'tex')
    d.box(4.2, 3.5, 11.2, 4.0, 'k2', 'open')                        # stoop
    d.box(4.7, 0, 10.7, 3.5, 'k1', 'open')
    for i in range(1, 6):
        d.line(4.7, i * 0.583, 10.7, i * 0.583, 'k1', 'open')
    for cx in (4.5, 10.9):                                          # columns
        d.box(cx, 4.0, cx + 0.5, 12.3, 'k2', 'open')
        d.box(cx - 0.12, 4.0, cx + 0.62, 4.45, 'k1', 'open')
        d.box(cx - 0.12, 11.9, cx + 0.62, 12.3, 'k1', 'open')
    d.box(4.0, 12.3, 11.4, 13.0, 'k2', 'open')
    d.poly([(3.6, 13.0), (7.7, 15.2), (11.8, 13.0)], 'k2', 'open', close=True)
    d.poly([(4.9, 13.3), (7.7, 14.75), (10.5, 13.3)], 'k1', 'open', close=True)

    # ---- front door
    d.box(5.95, 4.0, 9.45, 11.05, 'k2', 'open')
    d.box(6.2, 4.0, 9.2, 10.8, 'k1', 'open')
    d.box(6.65, 7.7, 8.75, 10.35, 'k1', 'open')
    d.line(7.7, 7.7, 7.7, 10.35, 'k0', 'tex')
    d.line(6.65, 9.02, 8.75, 9.02, 'k0', 'tex')
    d.box(6.65, 4.5, 7.55, 7.1, 'k0', 'tex')
    d.box(7.85, 4.5, 8.75, 7.1, 'k0', 'tex')
    d.circle(8.95, 7.4, 0.11, 'k1', 'open')
    for lx in (5.45, 9.95):                                         # porch lanterns
        d.poly([(lx - 0.22, 8.6), (lx + 0.22, 8.6), (lx + 0.3, 9.3), (lx - 0.3, 9.3)], 'k1', 'open', close=True)
        d.poly([(lx - 0.3, 9.3), (lx, 9.65), (lx + 0.3, 9.3)], 'k1', 'open')

    # ---- windows (with shutters)
    def window(x1, x2, y1, y2, mull=()):
        d.box(x1 - 0.25, y1, x2 + 0.25, y2 + 0.3, 'k2', 'open')    # casing
        d.box(x1 - 0.45, y1 - 0.3, x2 + 0.45, y1, 'k1', 'open')    # sill
        d.box(x1 - 0.4, y2 + 0.3, x2 + 0.4, y2 + 0.55, 'k1', 'open')
        edges = [x1] + list(mull) + [x2]
        for a, b in zip(edges, edges[1:]):
            a2, b2 = a + (0.12 if a != x1 else 0), b - (0.12 if b != x2 else 0)
            d.box(a2 + 0.12, y1 + 0.12, b2 - 0.12, y2 - 0.12, 'k1', 'open')
            my = (y1 + y2) / 2
            d.line(a2 + 0.12, my, b2 - 0.12, my, 'k1', 'open')
            d.line((a2 + b2) / 2, y1 + 0.12, (a2 + b2) / 2, y2 - 0.12, 'k0', 'tex')
            d.line(a2 + 0.12, (my + y2 - 0.12) / 2, b2 - 0.12, (my + y2 - 0.12) / 2, 'k0', 'tex')
        for sx in (x1 - 1.55, x2 + 0.35):
            d.box(sx, y1, sx + 1.2, y2 + 0.3, 'k1', 'open')
            yy = y1 + 0.35
            while yy < y2 + 0.1:
                d.line(sx + 0.15, yy, sx + 1.05, yy, 'k0', 'tex')
                yy += 0.36
    window(5.9, 9.5, 18.0, 23.6)
    window(18.7, 22.3, 18.0, 23.6)
    window(16.5, 24.5, 6.5, 12.5, mull=(20.5,))

    # ---- gable vent
    d.circle(15, 32.3, 1.7, 'k2', 'open')
    d.circle(15, 32.3, 1.42, 'k1', 'open')
    for i in range(-3, 4):
        dy = i * 0.36
        hw = math.sqrt(1.42 ** 2 - dy ** 2)
        d.line(15 - hw, 32.3 + dy, 15 + hw, 32.3 + dy, 'k0', 'tex')

    # ---- shrubs along the foundation
    shrubs = [(17.6, 0, 2.0, 2.9), (21.3, 0, 2.5, 3.7), (25.4, 0, 2.2, 3.1), (2.0, 0, 1.5, 2.3)]
    for cx, cy, rx, ry in shrubs:
        d.cloud(cx, cy - ry * 0.25, rx, ry * 1.25, 6, 14, 166, 'k1', 'land', 0.13, close=False)

    def shrub_holes(y):
        hs = []
        for cx, cy, rx, ry in shrubs:
            if y < ry * 1.08:
                hw = rx * 1.08 * math.sqrt(max(0, 1 - (y / (ry * 1.08)) ** 2))
                hs.append((cx - hw, cx + hw))
        return hs

    # ---- siding and brick courses (broken wherever something sits in front)
    def holes(y):
        h = shrub_holes(y)
        if 17.7 <= y <= 24.2:
            h += [(4.3, 11.1), (17.1, 23.9)]
        if 6.2 <= y <= 13.1:
            h += [(14.9, 26.1)]
        if y <= 12.3:
            h += [(4.38, 5.12), (10.78, 11.52)]
            if y <= 11.05:
                h += [(5.95, 9.45)]
            if 8.6 <= y <= 9.7:
                h += [(5.1, 5.8), (9.6, 10.3)]
        if 12.3 < y <= 13.0:
            h += [(4.0, 11.4)]
        if 13.0 < y <= 15.2:
            hw = 4.1 * (1 - (y - 13.0) / 2.2)
            h += [(7.7 - hw, 7.7 + hw)]
        if abs(y - 32.3) < 1.7:
            hw = math.sqrt(1.7 ** 2 - (y - 32.3) ** 2)
            h += [(15 - hw, 15 + hw)]
        if y < 4:
            h += [(4.2, 11.2)]
            if 1.5 <= y <= 2.5:
                h += [(12.5, 14.1)]
        return h
    y = FF1 + 0.75
    while y < rb(RX) - 0.5:
        xl = 0.4 if y < rb(0.4) else (y - PL - RT + 0.78) / PITCH + 0.25
        d.hsegs(y, xl, MW - xl, holes(y))
        y += 0.75
    for i in range(1, 6):
        d.hsegs(i * 0.62, 0.1, MW - 0.1, holes(i * 0.62))

    # ---- garage
    g = 'garage'
    grb = lambda x: gtop(x) - 0.7
    d.line(GX1, 0, GX1, grb(GX1), 'k3', g)
    d.poly([(GX0, gtop(GX0)), (GRX, gtop(GRX)), (GX1 + GOH, gtop(GX1 + GOH))], 'k3', g)
    d.poly([(GX0, grb(GX0)), (GRX, grb(GRX)), (GX1 + GOH, grb(GX1 + GOH))], 'k1', g)
    d.line(GX1 + GOH, gtop(GX1 + GOH), GX1 + GOH, grb(GX1 + GOH), 'k2', g)
    d.line(GX1 + GOH, grb(GX1 + GOH), GX1, grb(GX1 + GOH), 'k1', g)
    ex = GX1 + GOH
    d.poly([(ex, gtop(ex) - 0.1), (ex + 0.5, gtop(ex) - 0.1), (ex + 0.5, gtop(ex) - 0.5), (ex + 0.3, gtop(ex) - 0.7), (ex, gtop(ex) - 0.7)], 'k1', g)
    d.line(GX1 - 0.4, GSLAB, GX1 - 0.4, grb(GX1 - 0.4), 'k1', g)
    d.line(GX0, GSLAB, GX1, GSLAB, 'k1', g)
    dx = GX1 + 0.3                                                  # downspout and splash block
    d.poly([(ex + 0.25, gtop(ex) - 0.7), (ex + 0.25, 9.3), (dx, 8.7), (dx, 1.0), (dx + 0.9, 0.4)], 'k1', g)
    d.poly([(ex + 0.5, gtop(ex) - 0.6), (ex + 0.5, 9.2), (dx + 0.25, 8.6), (dx + 0.25, 1.1), (dx + 1.1, 0.55)], 'k1', g)
    d.box(dx + 0.7, 0, dx + 2.3, 0.22, 'k1', g)
    d.box(30.65, GSLAB, 47.35, 8.4, 'k2', 'open')                   # overhead door
    d.box(31, GSLAB, 47, 8.05, 'k1', 'open')
    for i in range(1, 4):
        d.line(31, GSLAB + i * 1.89, 47, GSLAB + i * 1.89, 'k1', 'open')
    for r in range(4):
        for c in range(4):
            x1, y1 = 31 + c * 4 + 0.3, GSLAB + r * 1.89 + 0.28
            d.box(x1, y1, x1 + 3.4, y1 + 1.33, 'k0', 'tex')
            if r == 3:
                d.line(x1 + 1.7, y1, x1 + 1.7, y1 + 1.33, 'k0', 'tex')
    d.poly([(38.6, 9.9), (39, 9.9), (39, 9.45), (38.55, 9.45)], 'k1', 'open')       # barn light
    d.poly([(38.2, 9.45), (39.4, 9.45), (39.15, 9.05), (38.45, 9.05)], 'k1', 'open', close=True)
    d.box(38.2, 12.5, 39.8, 14.1, 'k1', 'open')                     # garage gable vent
    for i in range(1, 5):
        d.line(38.3, 12.5 + i * 0.32, 39.7, 12.5 + i * 0.32, 'k0', 'tex')
    y = 0.5 + 0.75
    while y < grb(GRX) - 0.4:
        hl = []
        if y <= 8.45:
            hl.append((30.65, 47.35))
        if 9.0 <= y <= 10.0:
            hl.append((38.1, 39.5))
        if 12.4 <= y <= 14.2:
            hl.append((38.2, 39.8))
        xl = GX0 + 0.1 if y < grb(GX0) else GX0 + (y - grb(GX0)) / GP + 0.3
        xr = GX1 - 0.4 if y < grb(GX1 - 0.4) else GX1 - (y - grb(GX1)) / GP - 0.3
        d.hsegs(y, xl, xr, hl)
        y += 0.75

    deck_and_ac(d)

    # ---- trees, fence, mailbox (the far ones only show on wide screens)
    def tree(x, trunk_h, rx, ry, bumps=11):
        d.poly([(x - 0.75, 0), (x - 0.45, trunk_h * 0.55), (x - 0.5, trunk_h)], 'k1', 'land')
        d.poly([(x + 0.75, 0), (x + 0.45, trunk_h * 0.55), (x + 0.5, trunk_h)], 'k1', 'land')
        cy = trunk_h + ry * 0.82
        d.cloud(x, cy, rx, ry, bumps, -62, 242, 'k1', 'land', 0.2, close=False)
        d.cloud(x - rx * 0.25, cy + ry * 0.1, rx * 0.5, ry * 0.42, 5, 20, 200, 'k0', 'tex', 0.2, close=False)
        d.cloud(x + rx * 0.35, cy - ry * 0.25, rx * 0.4, ry * 0.36, 4, -20, 150, 'k0', 'tex', 0.2, close=False)
    tree(-22.5, 8.0, 5.6, 6.0, 10)
    tree(-47, 7, 5.6, 6.2, 9)
    tree(73, 9.5, 8, 8.6, 12)
    x = -57.0                                                       # picket fence, far left
    d.hsegs(3.2, -57.2, -35.6, [(-47.6, -46.4)], 'k1', 'land')
    d.hsegs(1.2, -57.2, -35.6, [(-47.8, -46.2)], 'k1', 'land')
    while x < -35.8:
        if not (-48.2 < x < -46.2):
            d.poly([(x, 0), (x, 3.9), (x + 0.2, 4.25), (x + 0.4, 3.9), (x + 0.4, 0)], 'k0', 'tex')
        x += 0.8
    d.box(84.8, 0, 85.2, 4.2, 'k1', 'land')                         # mailbox, far right
    d.poly([(83.9, 4.2), (86.3, 4.2), (86.3, 5.0), (85.9, 5.5), (84.3, 5.5), (83.9, 5.0)], 'k1', 'land', close=True)
    d.line(86.3, 4.9, 86.9, 5.6, 'k1', 'land')

    # ---- dimensions
    g = 'dim'
    yd = -1.9
    for x in (-10, 0, 30, 48):
        d.line(x, -0.45, x, yd - 0.45, 'k0', g)
        d.line(x - 0.32, yd - 0.32, x + 0.32, yd + 0.32, 'k1', g)
    d.line(-10.6, yd, 48.6, yd, 'k0', g)
    for (a, b, t) in ((-10, 0, "10'-0\""), (0, 30, "30'-0\""), (30, 48, "18'-0\"")):
        d.text((a + b) / 2, yd + 0.38, t, 0.72, 'kt', 'text', 'middle')
    # levels
    for (yl, name, val) in ((0, 'GRADE', "0'-0\""), (FF1, '1ST FLOOR', "+4'-0\""), (FF2, '2ND FLOOR', "+15'-6\""), (PL, 'T.O. PLATE', "+26'-0\""), (rtop(RX), 'RIDGE', "+39'-6\"")):
        xs = 51.4
        d.line(32.4 if yl > 20 else 49.4 if yl > 12 else 50.9, yl, xs + 0.2, yl, 'kd', g)
        d.circle(xs + 1.1, yl, 0.62, 'k1', g)
        d.line(xs + 0.3, yl, xs + 1.9, yl, 'k1', g)
        d.line(xs + 1.1, yl - 0.8, xs + 1.1, yl + 0.8, 'k1', g)
        d.text(xs + 2.4, yl + 0.32, name, 0.66, 'kt', 'text')
        d.text(xs + 2.4, yl - 0.95, val, 0.6, 'kt', 'text')
    # roof pitch mark
    px, py = 24.2, rtop(24.2) + 1.5
    d.poly([(px, py), (px + 3, py), (px, py + 2.5)], 'k1', g, close=True)
    d.text(px + 1.5, py - 1.0, '12', 0.62, 'kt', 'text', 'middle')
    d.text(px - 0.35, py + 0.9, '10', 0.62, 'kt', 'text', 'end')
    # keyed notes, upper left
    nx = -28.6
    notes = [(32.6, 'ASPHALT SHINGLE ROOF', (3.6, rtop(3.6) - 0.25)), (29.8, 'GUTTERS + DOWNSPOUTS', (-1.9, rtop(-OH) - 0.4)), (27.0, 'LAP SIDING, PAINTED', (2.2, 21.4)), (24.2, 'WOOD DECK + RAIL', (-8.6, 7.1))]
    for (ny, txt, (tx, ty)) in notes:
        w = d.text(nx, ny, txt, 0.72, 'kt', 'text')
        d.poly([(nx + w + 0.6, ny + 0.36), (nx + w + 2.2, ny + 0.36), (tx, ty)], 'k0', g)
        d.circle(tx, ty, 0.14, 'k1', g)
    # drawing title
    d.circle(nx + 1.25, 37.6, 1.25, 'k1', g)
    d.line(nx, 37.6, nx + 2.5, 37.6, 'k1', g)
    d.text(nx + 1.25, 37.85, '1', 0.7, 'kt', 'text', 'middle')
    d.text(nx + 1.25, 36.5, 'A2', 0.6, 'kt', 'text', 'middle')
    w = d.text(nx + 3.2, 37.75, 'FRONT ELEVATION', 1.1, 'kt', 'text')
    d.line(nx + 3.2, 37.2, nx + 3.2 + w, 37.2, 'k1', g)
    d.text(nx + 3.2, 36.0, 'SCALE: 1/4" = 1\'-0"', 0.6, 'kt', 'text')
    return d


# ---------------------------------------------------------------- 2. SECTION (front wall removed)
SEC_ROOMS = {}


def section():
    d = Dwg(1072, 780, 262, 702)
    ground(d, -15.4, 50.0, skip=[(-0.4, 30.0), (30.0, 48.0)])
    d.line(-0.4, 0, -0.0, 0, 'k3', 'ground')

    # ---- foundation and crawlspace
    g = 'cut'
    for (a, b) in ((0, 0.67), (MW - 0.67, MW)):
        d.cut(a - 0.37, -1.55, b + 0.37, -1.0)                      # footings
        d.cut(a, -1.0, b, 2.75)
    d.line(0.67, 0, MW - 0.67, 0, 'k2', 'ground')                   # crawl floor
    d.poly([(0.67, 0.14)] + [(0.67 + i * 0.955, 0.14 + (0.07 if i % 2 else 0)) for i in range(1, 30)] + [(MW - 0.67, 0.14)], 'kd', 'tex')
    for px in (9.4, 19.6):                                          # block piers
        d.box(px - 0.55, -0.35, px + 1.75, 0, 'k1', 'det')
        d.box(px, 0, px + 1.2, 2.2, 'k2', 'det')
        for yy in (0.73, 1.47):
            d.line(px, yy, px + 1.2, yy, 'k0', 'tex')
    d.box(0.67, 2.2, MW - 0.67, 2.75, 'k1', 'det')                  # girder
    for vx in (4.2, 24.6):                                          # foundation vents, back wall
        d.box(vx, 1.0, vx + 1.5, 1.75, 'k1', 'det')
        for i in range(1, 3):
            d.line(vx + 0.1, 1.0 + i * 0.25, vx + 1.4, 1.0 + i * 0.25, 'k0', 'tex')

    # ---- floors, walls, roof (the pieces the cut passes through)
    d.cut(0, 2.75, MW, FF1)
    d.cut(0, C1, MW, FF2)
    d.cut(0, C2, MW, PL)
    for (a, b) in ((2.75, FF1), (C1, FF2), (C2, PL)):               # joists
        x = 1.33
        while x < MW - 0.5:
            d.line(x, a + 0.12, x, b - 0.12, 'k0', 'tex')
            x += 1.333
    for (a, b) in ((FF1, C1), (FF2, C2)):
        d.cut(0, a, 0.5, b)
        d.cut(MW - 0.5, a, MW, b)
        d.cut(PART - 0.2, a, PART + 0.2, b)
    rs = lambda x: rtop(x) - RT
    d.cutpoly([(-OH, rs(-OH)), (RX, rs(RX)), (RX, rtop(RX)), (-OH, rtop(-OH))])
    d.cutpoly([(MW + OH, rs(MW + OH)), (RX, rs(RX)), (RX, rtop(RX)), (MW + OH, rtop(MW + OH))])
    d.box(RX - 0.14, rs(RX) - 0.75, RX + 0.14, rtop(RX) - 0.1, 'k1', 'det')
    cy = 36.0                                                       # collar tie
    d.box((cy - PL) / PITCH + 0.1, cy, MW - (cy - PL) / PITCH - 0.1, cy + 0.42, 'k1', 'det')
    for s in (-1, 1):                                               # soffit and gutter
        ex = -OH if s < 0 else MW + OH
        wx = 0 if s < 0 else MW
        d.line(ex, rs(ex), wx, rs(ex), 'k1', 'det')
        d.poly([(ex, rtop(ex) - 0.1), (ex + s * 0.5, rtop(ex) - 0.1), (ex + s * 0.5, rtop(ex) - 0.5), (ex + s * 0.3, rtop(ex) - 0.7), (ex, rtop(ex) - 0.7)], 'k1', 'det')
    chimney(d, 'det')

    # ---- garage shell
    d.cut(GX0, 0.05, GX1, GSLAB)
    d.cut(GX1 - 0.7, -1.3, GX1, 0.05)
    d.cut(GX1 - 0.5, GSLAB, GX1, GPL)
    d.cut(GX0, GPL - 0.45, GX1 - 0.5, GPL)
    gs = lambda x: gtop(x) - GRT
    d.cutpoly([(GX0, gs(GX0)), (GRX, gs(GRX)), (GRX, gtop(GRX)), (GX0, gtop(GX0))])
    d.cutpoly([(GX1 + GOH, gs(GX1 + GOH)), (GRX, gs(GRX)), (GRX, gtop(GRX)), (GX1 + GOH, gtop(GX1 + GOH))])
    for (a, b) in (((GRX, GPL), (GRX, gs(GRX))), ((GRX, GPL), (34.5, gs(34.5))), ((GRX, GPL), (43.5, gs(43.5)))):
        d.line(a[0], a[1], b[0], b[1], 'k1', 'det')
    ex = GX1 + GOH
    d.poly([(ex, gtop(ex) - 0.1), (ex + 0.5, gtop(ex) - 0.1), (ex + 0.5, gtop(ex) - 0.5), (ex + 0.3, gtop(ex) - 0.7), (ex, gtop(ex) - 0.7)], 'k1', 'det')
    d.line(ex, gs(ex), GX1, gs(ex), 'k1', 'det')

    # ---- ATTIC: insulation, air handler, ducts, vent, boxes
    g = 'attic'
    x = 0.9
    while x < MW - 1.2:
        if not (11.6 < x < 18.9):
            d.arc(x + 0.42, PL, 0.42, 0.62, 180, 0, 'k0', 'tex', 6)
        x += 0.84
    d.box(11.9, PL, 18.9, PL + 0.3, 'k1', g)                        # platform
    d.box(12.2, PL + 0.3, 17.2, PL + 3.1, 'k2', g)                  # air handler
    d.line(13.5, PL + 0.3, 13.5, PL + 3.1, 'k1', g)
    d.box(12.5, PL + 0.5, 13.15, PL + 2.9, 'k1', g)                 # the filter slot
    d.hatch(12.5, PL + 0.5, 13.15, PL + 2.9, 0.3, 1.0, 'k0', 'tex')
    d.box(14.1, PL + 1.9, 16.6, PL + 2.7, 'k0', 'tex')
    d.circle(15.35, PL + 1.05, 0.42, 'k0', 'tex')
    d.box(17.2, PL + 0.6, 18.6, PL + 2.8, 'k1', g)                  # supply plenum
    d.tube(d.bez((18.6, PL + 2.2), (21.0, PL + 3.4), (22.6, PL + 2.6), (22.9, PL + 0.25)), 0.8, 'k1', g)
    d.tube(d.bez((18.6, PL + 1.2), (20.0, PL + 1.3), (20.2, PL + 0.9), (20.4, PL + 0.25)), 0.7, 'k1', g)
    d.tube(d.bez((12.2, PL + 1.9), (9.6, PL + 3.2), (7.8, PL + 2.4), (7.6, PL + 0.25)), 0.85, 'k1', g)
    for bx in (7.2, 20.05, 22.5):
        d.box(bx - 0.1, PL - 0.02, bx + 0.9, PL + 0.25, 'k1', g)
    d.circle(15, 33.7, 1.3, 'k1', g)                                # gable vent, back wall
    for i in range(-2, 3):
        dy = i * 0.42
        hw = math.sqrt(1.3 ** 2 - dy ** 2)
        d.line(15 - hw, 33.7 + dy, 15 + hw, 33.7 + dy, 'k0', 'tex')
    d.box(3.4, PL + 0.62, 5.3, PL + 2.0, 'k1', g)                   # storage boxes
    d.line(3.4, PL + 1.55, 5.3, PL + 1.55, 'k0', 'tex')
    d.box(23.9, PL + 0.62, 25.6, PL + 1.75, 'k1', g)
    d.line(24.75, PL + 0.62, 24.75, PL + 1.75, 'k0', 'tex')

    # ---- BEDROOM
    g = 'bed'
    d.box(2.0, 18.2, 5.2, 23.2, 'k1', g)                            # window
    d.box(2.25, 18.45, 4.95, 22.95, 'k0', 'tex')
    d.line(2.25, 20.7, 4.95, 20.7, 'k0', 'tex')
    d.line(3.6, 18.45, 3.6, 22.95, 'k0', 'tex')
    d.line(1.8, 18.2, 5.4, 18.2, 'k1', g)
    d.box(6.9, FF2, 7.25, 19.6, 'k2', g)                            # bed: headboard, mattress, footboard
    d.poly([(7.25, 16.6), (7.25, 17.75), (14.0, 17.75), (14.15, 17.6), (14.15, 16.6)], 'k2', g, close=True)
    d.box(7.25, 16.05, 14.15, 16.6, 'k1', g)
    d.box(7.4, FF2, 7.7, 16.05, 'k1', g)
    d.box(13.7, FF2, 14.0, 16.05, 'k1', g)
    d.poly([(7.45, 17.75), (7.5, 18.3), (7.9, 18.5), (9.0, 18.45), (9.25, 18.15), (9.2, 17.75)], 'k1', g)
    d.poly([(10.6, 17.75), (10.75, 16.75), (14.15, 16.75)], 'k0', 'tex')
    d.box(14.9, FF2, 17.0, 18.4, 'k1', g)                           # dresser and lamp
    for yy in (16.45, 17.4):
        d.line(14.9, yy, 17.0, yy, 'k0', 'tex')
    d.line(15.95, 18.4, 15.95, 19.2, 'k1', g)
    d.poly([(15.5, 19.2), (16.4, 19.2), (16.2, 20.1), (15.7, 20.1)], 'k1', g, close=True)
    d.box(9.2, 20.2, 12.0, 22.3, 'k1', g)                           # picture
    d.poly([(9.5, 20.5), (10.4, 21.5), (10.9, 21.0), (11.7, 21.8)], 'k0', 'tex')
    fx = 10.6                                                       # ceiling fan
    d.line(fx, C2, fx, 24.45, 'k1', g)
    d.arc(fx, 24.25, 0.5, 0.26, 0, 360, 'k1', g, 12)
    d.poly([(fx - 0.5, 24.25), (fx - 2.9, 24.4), (fx - 2.9, 24.15), (fx - 0.5, 24.12)], 'k1', g)
    d.poly([(fx + 0.5, 24.25), (fx + 2.9, 24.4), (fx + 2.9, 24.15), (fx + 0.5, 24.12)], 'k1', g)
    d.arc(fx, 23.98, 0.3, 0.3, 180, 360, 'k1', g, 6)
    d.poly([(15.1, C2), (15.1, 24.74), (16.3, 24.74), (16.3, C2)], 'k2', g)        # smoke alarm
    d.arc(15.7, 24.7, 0.55, 0.45, 205, 335, 'k0', 'tex', 5)
    d.arc(15.7, 24.7, 0.95, 0.8, 210, 330, 'k0', 'tex', 5)

    # ---- BATHROOM
    g = 'bath'
    L = PART + 0.2
    d.poly([(L, 17.25), (L + 0.25, 17.25), (L + 0.25, 17.1), (23.0, 17.1), (23.0, 17.25), (23.25, 17.25), (23.25, FF2), (L, FF2)], 'k2', g)   # tub
    d.line(L + 0.5, 15.75, 22.9, 15.75, 'k0', 'tex')
    for ty in (18.25, 19.25, 20.25, 21.25, 22.25):                  # tile
        d.line(L, ty, 22.3, ty, 'k0', 'tex')
    for tx in (18.7, 19.7, 20.7, 21.7):
        d.line(tx, 17.25, tx, 22.9, 'k0', 'tex')
    d.line(L, 22.95, 23.25, 22.95, 'k1', g)                         # curtain rod and curtain
    for i, cx in enumerate((22.45, 22.75, 23.05, 23.3)):
        d.poly([(cx, 22.95), (cx + 0.1, 21.0), (cx - 0.08, 19.0), (cx + 0.06, 17.5), (cx, 16.4)], 'k1' if i in (0, 3) else 'k0', g if i in (0, 3) else 'tex')
    d.line(22.45, 16.4, 23.3, 16.4, 'k1', g)
    d.poly([(L, 22.3), (L + 0.6, 22.3), (L + 0.85, 22.0)], 'k1', g)      # shower head
    d.poly([(L + 0.6, 22.15), (L + 1.15, 21.8), (L + 0.95, 21.55), (L + 0.55, 21.95)], 'k1', g, close=True)
    for i in range(3):
        d.line(L + 1.0 + i * 0.22, 21.5 - i * 0.05, L + 1.5 + i * 0.5, 19.9, 'kd', 'tex')
    d.box(24.45, 17.15, 25.95, 18.8, 'k2', g)                       # toilet
    d.line(24.4, 18.8, 26.0, 18.8, 'k1', g)
    d.poly([(24.35, 17.15), (26.05, 17.15), (26.0, 16.75), (25.65, 16.1), (25.55, FF2), (24.85, FF2), (24.75, 16.1), (24.4, 16.75)], 'k2', g, close=True)
    d.line(24.35, 16.98, 26.05, 16.98, 'k0', 'tex')
    d.line(24.6, 18.45, 24.95, 18.45, 'k1', g)
    d.box(26.7, FF2, 29.3, 18.45, 'k2', g)                          # vanity, mirror, light
    d.box(26.6, 18.45, 29.4, 18.62, 'k1', g)
    d.line(28.0, 15.85, 28.0, 18.2, 'k0', 'tex')
    d.box(26.9, 15.85, 29.1, 18.2, 'k0', 'tex')
    d.poly([(27.85, 18.62), (27.85, 19.15), (28.3, 19.15), (28.3, 18.95)], 'k1', g)
    d.box(27.0, 19.6, 29.0, 22.5, 'k1', g)
    d.line(27.3, 21.9, 27.9, 22.3, 'k0', 'tex')
    d.box(27.2, 22.8, 28.8, 23.05, 'k1', g)
    for bx in (27.6, 28.4):
        d.arc(bx, 22.8, 0.2, 0.22, 180, 360, 'k1', g, 6)
    d.poly([(24.3, C2), (24.3, 24.8), (26.0, 24.8), (26.0, C2)], 'k2', g)         # exhaust fan
    for i in range(1, 5):
        d.line(24.3 + i * 0.34, 24.82, 24.3 + i * 0.34, 24.98, 'k0', 'tex')
    d.line(23.75, 20.6, 25.3, 20.6, 'k1', g)                        # towel bar
    d.box(24.0, 19.35, 25.05, 20.6, 'k0', 'tex')

    # ---- KITCHEN
    g = 'kit'
    d.box(1.0, 7.0, 12.2, 7.18, 'k2', g)                            # counter
    d.poly([(1.0, 7.0), (1.0, FF1)], 'k1', g)
    d.line(1.0, 4.35, 5.2, 4.35, 'k0', 'tex')
    d.line(7.8, 4.35, 12.2, 4.35, 'k0', 'tex')
    for vx in (3.0, 5.2, 7.8, 9.2, 10.7, 12.2):
        d.line(vx, FF1, vx, 7.0, 'k1', g)
    d.line(1.0, 6.3, 3.0, 6.3, 'k0', 'tex')                         # drawer over door
    d.line(3.2, 6.45, 5.0, 6.45, 'k1', g)                           # dishwasher: handle and panel
    d.line(3.0, 6.7, 5.2, 6.7, 'k0', 'tex')
    d.box(5.2, 7.18, 7.8, 7.6, 'k1', g)                             # range
    d.box(5.5, 4.6, 7.5, 6.2, 'k1', g)
    d.line(5.45, 6.5, 7.55, 6.5, 'k1', g)
    for i in range(4):
        d.circle(5.6 + i * 0.6, 7.4, 0.11, 'k0', 'tex')
    for yy in (5.0, 5.9):
        d.line(7.8, yy, 9.2, yy, 'k0', 'tex')
    d.poly([(10.55, 7.18), (10.55, 8.3), (11.25, 8.3), (11.25, 7.9)], 'k1', g)     # faucet
    d.poly([(9.5, 7.18), (9.6, 7.3), (11.9, 7.3), (12.0, 7.18)], 'k0', 'tex')
    d.box(1.0, 8.7, 5.0, 11.8, 'k1', g)                             # upper cabinets
    d.line(3.0, 8.7, 3.0, 11.8, 'k0', 'tex')
    d.box(8.0, 8.7, 9.3, 11.8, 'k1', g)
    d.poly([(5.2, 9.3), (7.8, 9.3), (7.8, 9.6), (7.0, 10.3), (6.0, 10.3), (5.2, 9.6)], 'k2', g, close=True)   # range hood
    d.poly([(6.0, 10.3), (6.0, C1)], 'k1', g)
    d.poly([(7.0, 10.3), (7.0, C1)], 'k1', g)
    d.box(9.7, 8.5, 11.9, 11.8, 'k1', g)                            # window over the sink
    d.line(10.8, 8.5, 10.8, 11.8, 'k0', 'tex')
    d.line(9.7, 10.15, 11.9, 10.15, 'k0', 'tex')
    d.line(9.5, 8.5, 12.1, 8.5, 'k1', g)
    d.box(12.9, FF1 + 0.12, 15.9, 10.7, 'k2', g)                    # refrigerator
    d.line(12.9, 6.4, 15.9, 6.4, 'k1', g)
    d.line(14.4, 6.4, 14.4, 10.7, 'k1', g)
    d.line(14.2, 7.6, 14.2, 9.5, 'k1', g)
    d.line(14.6, 7.6, 14.6, 9.5, 'k1', g)
    d.line(13.9, 5.9, 14.9, 5.9, 'k1', g)
    d.box(12.9, 11.0, 15.9, 11.8, 'k1', g)
    d.arc(8.6, C1, 0.75, 0.42, 180, 360, 'k1', g, 8)                # ceiling light

    # ---- LAUNDRY
    g = 'laun'
    for (x1, kind) in ((19.2, 'w'), (21.75, 'd')):
        d.poly([(x1, FF1), (x1, 7.25), (x1 + 0.12, 7.4), (x1 + 2.28, 7.4), (x1 + 2.4, 7.25), (x1 + 2.4, FF1)], 'k2', g)
        d.line(x1, 6.75, x1 + 2.4, 6.75, 'k1', g)
        d.circle(x1 + 1.2, 5.35, 0.82, 'k1', g)
        d.circle(x1 + 1.2, 5.35, 0.55, 'k0', 'tex')
        d.circle(x1 + 1.95, 7.07, 0.14, 'k0', 'tex')
        d.line(x1 + 0.25, 7.07, x1 + 1.2, 7.07, 'k0', 'tex')
    d.box(20.0, 8.25, 20.8, 8.85, 'k1', g)                          # water shut-off box and hoses
    d.poly([(20.2, 8.25), (20.15, 7.4)], 'k0', 'tex')
    d.poly([(20.6, 8.25), (20.65, 7.4)], 'k0', 'tex')
    d.circle(22.95, 8.6, 0.36, 'k1', g)                             # dryer vent through the wall
    d.tube([(22.95, 7.4), (22.9, 7.7), (23.0, 8.0), (22.95, 8.25)], 0.5, 'k0', 'tex', ribs=0.2)
    d.box(19.2, 9.9, 24.15, 12.3, 'k1', g)                          # wall cabinet
    for vx in (20.85, 22.5):
        d.line(vx, 9.9, vx, 12.3, 'k0', 'tex')
    d.poly([(25.4, 7.2), (25.6, 5.9), (27.8, 5.9), (28.0, 7.2)], 'k2', g)          # utility sink
    d.line(25.3, 7.2, 28.1, 7.2, 'k2', g)
    d.line(25.75, 5.9, 25.65, FF1, 'k1', g)
    d.line(27.65, 5.9, 27.75, FF1, 'k1', g)
    d.poly([(26.7, 7.2), (26.7, 8.1), (27.25, 8.1), (27.25, 7.8)], 'k1', g)
    d.tube([(18.1, C1), (18.1, FF1)], 0.36, 'k1', g, ribs=0)        # drain stack
    d.arc(27.0, C1, 0.75, 0.42, 180, 360, 'k1', g, 8)

    # ---- crawlspace drain line
    d.tube([(18.1, 2.75), (18.1, 1.35), (18.5, 0.95), (29.33, 0.6)], 0.36, 'k1', 'det', ribs=0)
    d.box(18.6, 0.72, 19.0, 1.25, 'k0', 'tex')

    # ---- GARAGE: door overhead, opener, workbench and tools, water heater, panel
    g = 'gar'
    d.box(30.9, 9.35, 47.1, 9.6, 'k1', g)                           # door, rolled up
    d.box(30.6, 9.2, 30.95, 9.75, 'k1', g)
    d.box(47.05, 9.2, 47.4, 9.75, 'k1', g)
    d.box(38.2, 8.55, 39.8, 9.35, 'k2', g)                          # opener
    d.arc(39.0, 8.55, 0.4, 0.22, 180, 360, 'k1', g, 6)
    d.box(37.2, 3.55, 46.0, 3.85, 'k2', g)                          # workbench
    for lx in (37.5, 45.3):
        d.box(lx, GSLAB, lx + 0.4, 3.55, 'k1', g)
    d.line(37.9, 1.4, 45.3, 1.4, 'k1', g)
    d.box(38.2, 2.5, 41.0, 3.55, 'k1', g)
    d.line(39.6, 2.5, 39.6, 3.55, 'k0', 'tex')
    d.box(42.6, 1.4, 44.2, 2.5, 'k0', 'tex')                        # toolbox on the shelf
    d.box(37.6, 4.7, 45.6, 8.0, 'k1', g)                            # pegboard
    d.line(38.6, 5.2, 38.6, 7.2, 'k1', g)                           # hammer
    d.box(38.2, 7.2, 39.15, 7.55, 'k1', g)
    d.poly([(40.0, 7.5), (42.6, 7.5), (42.6, 7.2), (40.0, 6.5)], 'k1', g, close=True)   # hand saw
    d.box(39.6, 6.45, 40.0, 7.55, 'k1', g)
    d.line(43.5, 5.2, 43.5, 6.9, 'k1', g)                           # wrench
    d.arc(43.5, 7.2, 0.3, 0.3, -60, 240, 'k1', g, 8)
    d.box(40.2, 5.2, 42.9, 5.55, 'k1', g)                           # level
    d.circle(41.55, 5.375, 0.1, 'k0', 'tex')
    d.line(44.5, 5.2, 44.5, 7.4, 'k1', g)                           # screwdrivers
    d.line(45.0, 5.6, 45.0, 7.4, 'k1', g)
    d.box(31.3, GSLAB, 33.7, 1.2, 'k1', g)                          # water heater on its stand
    d.poly([(31.4, 1.2), (31.4, 6.0), (31.7, 6.35), (33.3, 6.35), (33.6, 6.0), (33.6, 1.2)], 'k2', g, close=True)
    d.line(31.4, 1.75, 33.6, 1.75, 'k0', 'tex')
    d.box(32.15, 3.2, 32.85, 4.3, 'k0', 'tex')
    d.line(32.0, 6.35, 32.0, GPL - 0.45, 'k1', g)
    d.line(33.0, 6.35, 33.0, GPL - 0.45, 'k1', g)
    d.poly([(33.6, 5.6), (33.95, 5.6), (33.95, 1.5)], 'k1', g)      # relief valve and its pipe
    d.box(35.0, 4.8, 36.4, 7.3, 'k2', g)                            # electrical panel
    d.box(35.15, 4.95, 36.25, 7.15, 'k0', 'tex')
    d.line(35.7, 7.3, 35.7, GPL - 0.45, 'k1', g)

    deck_and_ac(d, lattice=False)

    # ---- callout leaders for the three thin zones (roof, crawlspace, deck)
    lead = {'roof': ((26.6, 36.2), (22.3, rtop(22.3) - 0.3)), 'crawl': ((14.6, -2.3), (14.6, 1.1)), 'deck': ((-5.6, 10.6), (-5.6, 7.2))}
    for k, (a, b) in lead.items():
        d.line(a[0], a[1], b[0], b[1], 'k1', 'lead')
        d.circle(b[0], b[1], 0.16, 'k2', 'lead')

    # ---- drawing title, upper left
    d.circle(-13.4, 38.4, 1.25, 'k1', 'title')
    d.line(-14.65, 38.4, -12.15, 38.4, 'k1', 'title')
    d.text(-13.4, 38.65, '2', 0.7, 'kt', 'title', 'middle')
    d.text(-13.4, 37.3, 'A3', 0.6, 'kt', 'title', 'middle')
    w = d.text(-11.5, 38.55, 'BUILDING SECTION', 0.95, 'kt', 'title')
    d.line(-11.5, 38.0, -11.5 + w, 38.0, 'k1', 'title')
    d.text(-11.5, 36.9, 'FRONT WALL REMOVED', 0.56, 'kt', 'title')

    # ---- tap targets, all as percentages of the drawing's width / height:
    #      box = the part that lights up (l, t, w, h); chip = where its name sits on a wide screen (x, y, how it is anchored);
    #      dot = where its "+" marker sits on a phone (x, y)
    def pct(x, y):
        return [round(d.X(x) / d.W * 100, 3), round(d.Y(y) / d.H * 100, 3)]

    def zone(x1, y1, x2, y2, chip, anchor, dot):
        return {'box': pct(x1, y2) + [round((x2 - x1) * d.S / d.W * 100, 3), round((y2 - y1) * d.S / d.H * 100, 3)], 'chip': pct(*chip), 'anchor': anchor, 'dot': pct(*dot)}
    th, L = 1.5, math.hypot(RX + OH, (RX + OH) * PITCH)             # the two roof slopes light up as tilted bars
    yc = (rtop(RX) + rtop(-OH)) / 2 - RT / 2
    SEC_ROOMS.clear()
    SEC_ROOMS.update({
        'roof': dict(zone(MW + OH - (RX + OH) / 2 - L / 2, yc - th / 2, MW + OH - (RX + OH) / 2 + L / 2, yc + th / 2, (26.6, 36.2), 'c', (26.6, 36.2)),
                     box2=pct((RX - OH) / 2 - L / 2, yc + th / 2) + [round(L * d.S / d.W * 100, 3), round(th * d.S / d.H * 100, 3)], tilt=round(math.degrees(math.atan(PITCH)), 2)),
        'attic': zone(7.6, PL, 22.4, 32.2, (15, 30.75), 'c', (15, 30.75)),
        'bedroom': zone(0.5, FF2, PART - 0.2, C2, (1.1, C2), 'l', (13.4, 21.3)),
        'bathroom': zone(PART + 0.2, FF2, MW - 0.5, C2, (18.3, C2), 'l', (25.2, 22.2)),
        'kitchen': zone(0.5, FF1, PART - 0.2, C1, (1.1, C1), 'l', (16.3, 12.5)),
        'laundry': zone(PART + 0.2, FF1, MW - 0.5, C1, (18.9, C1), 'l', (26.7, 10.6)),
        'garage': zone(GX0, GSLAB, GX1 - 0.5, GPL - 0.45, (GRX, 12.5), 'c', (35.7, 2.7)),
        'crawl': zone(0.67, 0, MW - 0.67, 2.75, (14.6, -2.3), 'c', (14.6, -2.3)),
        'deck': zone(-14.2, 0.0, -0.3, 7.3, (-5.6, 10.6), 'c', (-5.6, 10.6)),
    })
    return d


SVG_CSS = """@keyframes bpdraw{to{stroke-dashoffset:0}}
@keyframes bpfade{to{opacity:1}}
.draw{stroke-dasharray:1 2;stroke-dashoffset:1.02;animation:bpdraw 1.6s cubic-bezier(.45,0,.2,1) forwards}
.fade{opacity:0;animation:bpfade .9s ease forwards}
@media (prefers-reduced-motion:reduce){.draw{animation:none;stroke-dasharray:none;stroke-dashoffset:0}.fade{animation:none;opacity:1}}
"""

ELEV_TIMING = {'grid': (0, 0.4), 'ground': (0, 0.9), 'main': (0.25, 1.3), 'roof': (0.55, 1.4), 'garage': (0.8, 1.4), 'deck': (1.0, 1.3), 'open': (1.3, 1.9),
               'land': (1.6, 1.8), 'tex': (2.0, 2.4), 'dim': (2.7, 1.2), 'text': (3.0, 1.8)}

if __name__ == '__main__':
    e, s = elevation(), section()
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    for name, dw, timing in (('elevation', e, ELEV_TIMING), ('section', s, None)):
        body = dw.svg(timing, title=name).replace('stroke-linejoin="round" style=', 'stroke-linejoin="round" color="#fff" style=', 1)
        if timing:
            body = body.replace('>\n', '>\n<style>%s</style>\n' % SVG_CSS, 1)
        open(os.path.join(HERE, 'out', name + '.svg'), 'w').write(body)
        print(name, len(body), 'bytes', len(dw.keys), 'paths')
