#!/usr/bin/env python3
"""Draws the app's original artwork and writes it as SVG previews and Android vector drawables.

Usage: make_art.py <folder for SVG previews> [<Android res/drawable folder>]
Change the colors below and run it again to restyle the app.
"""
import math
import pathlib
import sys

SKY = ["#123A4A", "#2F6F78", "#F2A65A", "#FFE1A8"]
SUN, GLOW = "#FFF3CF", "#FFD98A"
FAR, MID, NEAR, GRASS = "#3F7F78", "#2E6B5E", "#1F5348", "#153D37"
WALL, WALL_SHADE, ROOF, TRIM, DOOR = "#B5482F", "#8F3724", "#4A2A27", "#FBE9C8", "#5E2419"
WOOD, WOOD_SHADE, METAL = "#F3DDB3", "#C9A877", "#E9F0EA"


def poly(points):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points) + " Z"


def rect(x, y, w, h):
    return poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])


def circle(cx, cy, r):
    return (f"M{cx - r:.1f},{cy:.1f} A{r:.1f},{r:.1f} 0 1 1 {cx + r:.1f},{cy:.1f} "
            f"A{r:.1f},{r:.1f} 0 1 1 {cx - r:.1f},{cy:.1f} Z")


def barn(x, y, s, with_side=True):
    """A gambrel-roofed barn standing on (x, y), which is the middle of its front wall."""
    p = lambda a, b: (x + a * s, y + b * s)
    r = lambda a, b, w, h: rect(*p(a, b), w * s, h * s)
    front = [p(-50, 0), p(-50, -55), p(-36, -84), p(0, -104), p(36, -84), p(50, -55), p(50, 0)]
    roof = [p(-58, -50), p(-41, -88), p(0, -112), p(41, -88), p(58, -50), p(49, -50), p(35, -81),
            p(0, -101), p(-35, -81), p(-49, -50)]
    side = [p(50, 0), p(50, -55), p(122, -55), p(122, 0)]
    side_roof = [p(58, -50), p(41, -88), p(0, -112), p(80, -112), p(112, -88), p(130, -50)]
    out = [(poly(side), WALL_SHADE), (poly(side_roof), ROOF)] if with_side else []
    out += [(poly(front), WALL), (poly(roof), TRIM if with_side else ROOF)]
    out += [(r(-24, -46, 48, 46), TRIM), (r(-20, -42, 40, 42), DOOR), (r(-1.5, -42, 3, 42), TRIM)]
    out += [(r(-10, -80, 20, 18), TRIM), (r(-7, -77, 14, 12), DOOR)]
    if with_side:
        out += [(r(72, -36, 14, 14), TRIM), (r(98, -36, 14, 14), TRIM)]
    return out


def windmill(x, y, s):
    p = lambda a, b: (x + a * s, y + b * s)
    out = []
    for side in (-1, 1):
        out.append((poly([p(side * 20, 0), p(side * 16, 0), p(side * 1, -130), p(side * 4, -130)]),
                    WOOD))
    for h, w in ((-30, 16), (-62, 12), (-94, 8)):
        out.append((rect(*p(-w, h), 2 * w * s, 3 * s), WOOD_SHADE))
    hub = p(0, -134)
    for i in range(10):
        a = math.radians(36 * i + 9)
        at = lambda d, off: (hub[0] + s * (d * math.cos(a) - off * math.sin(a)),
                             hub[1] + s * (d * math.sin(a) + off * math.cos(a)))
        out.append((poly([at(8, -2), at(36, -7), at(36, 7), at(8, 2)]), METAL))
    out.append((poly([p(6, -136), p(46, -146), p(46, -122), p(6, -132)]), WOOD_SHADE))
    out.append((circle(*hub, 6 * s), WALL))
    return out


def fence(x0, x1, y, s, gap):
    out = []
    for dy in (-34, -17):
        out.append((rect(x0, y + dy * s, x1 - x0, 6 * s), WOOD_SHADE))
    x = x0
    while x <= x1:
        out.append((poly([(x - 4 * s, y), (x - 4 * s, y - 44 * s), (x, y - 49 * s),
                          (x + 4 * s, y - 44 * s), (x + 4 * s, y)]), WOOD))
        x += gap
    return out


def scene():
    w, h = 1600, 900
    shapes = [(rect(0, 0, w, h), ("gradient", 0, 700, SKY)), (circle(1090, 560, 210), GLOW + "66"),
              (circle(1090, 560, 135), SUN)]
    for cx, cy, k in ((300, 190, 1.0), (760, 120, .7), (1400, 220, .9)):
        puffs = [circle(cx + dx * k, cy + dy * k, r * k)
                 for dx, dy, r in ((-70, 8, 26), (-30, -10, 38), (20, -4, 32), (62, 10, 22))]
        shapes.append((" ".join(puffs), "#FFF3CF4D"))
    shapes += [
        ("M0,600 C220,500 420,540 640,570 C860,600 1080,540 1300,560 C1420,571 1520,540 1600,560 "
         "L1600,900 L0,900 Z", FAR),
        ("M0,680 C300,590 620,640 900,650 C1180,660 1400,620 1600,670 L1600,900 L0,900 Z", MID)]
    shapes += windmill(1440, 730, 1.6) + barn(1150, 724, 2.0)
    shapes += [("M0,760 C340,690 760,690 1080,712 C1320,700 1480,716 1600,740 L1600,900 L0,900 Z",
                NEAR)]
    shapes += fence(-20, 1640, 830, 1.7, 118)
    shapes += [("M0,826 C400,800 900,836 1600,806 L1600,900 L0,900 Z", GRASS)]
    return w, h, shapes


def icon_background():
    return 108, 108, [(rect(0, 0, 108, 108), ("gradient", 0, 84, SKY))]


def icon_foreground():
    shapes = [(circle(54, 50, 30), GLOW + "80"), (circle(54, 50, 24), SUN)]
    shapes += [("M0,74 C24,64 60,68 108,62 L108,108 L0,108 Z", MID)]
    shapes += barn(54, 77, .37, with_side=False)
    shapes += [("M0,78 C30,71 74,72 108,75 L108,108 L0,108 Z", NEAR)]
    shapes += fence(0, 108, 88, .34, 12)
    shapes += [("M0,87 C36,83 72,88 108,84 L108,108 L0,108 Z", GRASS)]
    return 108, 108, shapes


def icon_mono():
    # One path with the door and window wound the other way, so they are cut out.
    p = lambda a, b: (54 + a * .42, 76 + b * .42)
    wall = poly([p(-50, 0), p(-58, -50), p(-41, -88), p(0, -112), p(41, -88), p(58, -50), p(50, 0)])
    hole = lambda x, y, w, h: poly([p(x, y), p(x, y + h), p(x + w, y + h), p(x + w, y)])
    return 108, 108, [(" ".join([wall, hole(-20, -42, 40, 42), hole(-9, -78, 18, 16)]), "#FFFFFF")]


def split(color):
    return color[:7], int(color[7:9], 16) / 255 if len(color) == 9 else 1


def svg(w, h, shapes):
    defs, body = [], []
    for i, (d, c) in enumerate(shapes):
        if isinstance(c, tuple):
            stops = "".join(f'<stop offset="{k / (len(c[3]) - 1):.3f}" stop-color="{x}"/>'
                            for k, x in enumerate(c[3]))
            defs.append(f'<linearGradient id="g{i}" gradientUnits="userSpaceOnUse" x1="0" '
                        f'y1="{c[1]}" x2="0" y2="{c[2]}">{stops}</linearGradient>')
            body.append(f'<path d="{d}" fill="url(#g{i})"/>')
        else:
            rgb, a = split(c)
            body.append(f'<path d="{d}" fill="{rgb}" fill-opacity="{a:.3f}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><defs>'
            + "".join(defs) + "</defs>" + "".join(body) + "</svg>\n")


def vector(w, h, shapes):
    out = ['<?xml version="1.0" encoding="utf-8"?>', "<!-- Generated by art/make_art.py -->",
           '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
           '    xmlns:aapt="http://schemas.android.com/aapt"',
           f'    android:width="{w}dp"', f'    android:height="{h}dp"',
           f'    android:viewportWidth="{w}"', f'    android:viewportHeight="{h}">']
    for d, c in shapes:
        if isinstance(c, tuple):
            out += [f'    <path android:pathData="{d}">', '        <aapt:attr name="android:fillColor">',
                    f'            <gradient android:type="linear" android:startX="0" android:endX="0" '
                    f'android:startY="{c[1]}" android:endY="{c[2]}">']
            out += [f'                <item android:offset="{k / (len(c[3]) - 1):.3f}" '
                    f'android:color="{x}"/>' for k, x in enumerate(c[3])]
            out += ["            </gradient>", "        </aapt:attr>", "    </path>"]
        else:
            rgb, a = split(c)
            alpha = "" if a == 1 else f' android:fillAlpha="{a:.3f}"'
            out.append(f'    <path android:fillColor="{rgb}"{alpha} android:pathData="{d}"/>')
    return "\n".join(out + ["</vector>", ""])


ART = {"ranch_scene": scene(), "ic_ranch_background": icon_background(),
       "ic_ranch_foreground": icon_foreground(), "ic_ranch_mono": icon_mono()}

if __name__ == "__main__":
    for folder, render, suffix in zip(sys.argv[1:], (svg, vector), (".svg", ".xml")):
        path = pathlib.Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        for name, art in ART.items():
            (path / (name + suffix)).write_text(render(*art))
