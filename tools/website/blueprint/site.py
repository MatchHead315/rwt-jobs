#!/usr/bin/env python3
"""Writes the two drawings the WordPress site loads from GitHub Pages (WordPress.com will not take SVG uploads):

  house-elevation.svg  background of the home page headline. Lines are already dimmed to their final grey
                       (white at 56% on black) and the sheet draws itself in once. The draw-in uses SMIL
                       <animate>, not CSS, because it has to run while the file is used as a CSS background image.
                       If a browser runs no animation at all, the finished drawing shows.
  house-elevation-still.svg  the same sheet already drawn. The page's CSS swaps to this one for visitors who have
                       "reduce motion" turned on (a media query inside an image file is not reliable for that).
  house-section.svg    the checklist house (front wall removed). White lines, no motion.

usage: site.py <output folder>"""
import os, sys
from draw import Dwg, elevation, section, ELEV_TIMING, f2

GREY = '#8f8f8f'


def anim(attr, a, b, delay, dur, spline):
    if delay <= 0:
        return '<animate attributeName="%s" values="%s;%s" keyTimes="0;1" calcMode="spline" keySplines="%s" dur="%ss" fill="freeze"/>' % (attr, a, b, spline, f2(dur))
    total = delay + dur
    return '<animate attributeName="%s" values="%s;%s;%s" keyTimes="0;%s;1" calcMode="spline" keySplines="0 0 1 1;%s" dur="%ss" fill="freeze"/>' % (
        attr, a, a, b, ('%.4f' % (delay / total)).rstrip('0').rstrip('.'), spline, f2(total))


def emit(d, timing, color, title=None):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" fill="none" stroke="currentColor" color="%s" stroke-linecap="round" stroke-linejoin="round">' % (d.W, d.H, d.W, d.H, color)]
    if title:
        out.append('<title>%s</title>' % title)
    for grp, c in d.keys:
        path = ''.join(d.g[(grp, c)])
        attrs = 'fill="currentColor" fill-opacity=".13" stroke="none"' if c == 'pf' else Dwg.ATTR[c]
        t = (timing or {}).get(grp)
        if not t:
            out.append('<path d="%s" %s/>' % (path, attrs))
        elif c in ('pf', 'kd', 'kg'):       # fills, dashed lines and the grid fade in
            out.append('<path d="%s" %s>%s</path>' % (path, attrs, anim('opacity', '0', '1', t[0] + t[1] * 0.6, 0.9, '.25 .1 .25 1')))
        else:                               # everything else is drawn, start to end
            out.append('<path d="%s" %s pathLength="1" stroke-dasharray="1 2">%s</path>' % (path, attrs, anim('stroke-dashoffset', '1.02', '0', t[0], t[1], '.45 0 .2 1')))
    out.append('</svg>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    dest = sys.argv[1]
    os.makedirs(dest, exist_ok=True)
    for name, body in (('house-elevation.svg', emit(elevation(), ELEV_TIMING, GREY)),
                       ('house-elevation-still.svg', emit(elevation(), None, GREY)),
                       ('house-section.svg', emit(section(), None, '#fff', 'A house with the front wall removed, showing each room'))):
        open(os.path.join(dest, name), 'w').write(body)
        print(name, len(body), 'bytes')
