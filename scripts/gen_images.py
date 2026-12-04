#!/usr/bin/env python3
"""Generate 14 original plant illustrations as SVG files into frontend/images/."""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "frontend" / "images"
W = H = 400


def svg(bg, body, bg2=None, shadow=True):
    bg2 = bg2 or bg
    shadow_el = '<ellipse cx="200" cy="352" rx="120" ry="14" fill="#000" opacity=".08"/>' if shadow else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bg}"/><stop offset="1" stop-color="{bg2}"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/>
{shadow_el}
{body}
</svg>'''


def pot(color="#c9703f", rim="#b25f33", soil="#4a3426", w=150, top=290, bottom=350):
    x0 = 200 - w / 2
    return f'''<path d="M{x0+10} {top+14} L{x0+w-10} {top+14} L{x0+w-26} {bottom} L{x0+26} {bottom} Z" fill="{color}"/>
<rect x="{x0}" y="{top}" width="{w}" height="22" rx="6" fill="{rim}"/>
<ellipse cx="200" cy="{top+4}" rx="{w/2-8}" ry="5" fill="{soil}"/>'''


def hanger(top, w=150):
    x0 = 200 - w / 2
    return (f'<circle cx="200" cy="28" r="9" fill="none" stroke="#b9996b" stroke-width="4"/>'
            f'<path d="M200 37 L{x0+4} {top+6} M200 37 L{200+w/2-4} {top+6} M200 37 L200 {top+4}" stroke="#b9996b" stroke-width="3" fill="none"/>')


def leaf(cx, cy, length, width, angle, fill, vein="#00000022"):
    """Pointed leaf from base (cx,cy) rotated by angle (deg, 0 = up)."""
    return f'''<g transform="translate({cx} {cy}) rotate({angle})">
<path d="M0 0 C{width} {-length*0.3} {width*0.8} {-length*0.8} 0 {-length} C{-width*0.8} {-length*0.8} {-width} {-length*0.3} 0 0 Z" fill="{fill}"/>
<path d="M0 -4 L0 {-length*0.9}" stroke="{vein}" stroke-width="2" fill="none"/></g>'''


def heart(cx, cy, size, angle, fill):
    s = size
    return f'''<g transform="translate({cx} {cy}) rotate({angle})">
<path d="M0 0 C{-s*0.9} {-s*0.2} {-s*0.9} {-s*1.0} {-s*0.1} {-s*0.85} C0 {-s*0.8} 0 {-s*0.8} 0 {-s*0.8} C0 {-s*0.8} 0 {-s*0.8} {s*0.1} {-s*0.85} C{s*0.9} {-s*1.0} {s*0.9} {-s*0.2} 0 0 Z" fill="{fill}"/></g>'''


def monstera():
    b = '<path d="M200 292 C198 240 196 200 200 150" stroke="#2f6b3f" stroke-width="6" fill="none"/>'
    for (x, y, s, a, c) in [(200, 250, 120, -55, "#2e7d46"), (200, 230, 130, 50, "#3a9156"), (200, 200, 120, -15, "#236b3a"), (200, 180, 110, 22, "#2e7d46")]:
        b += heart(x, y, s, a, c)
        # leaf slits (cut with background colour)
        b += f'<g transform="translate({x} {y}) rotate({a})">' + "".join(
            f'<ellipse cx="{sx}" cy="{sy}" rx="3" ry="{s*0.16}" fill="#e6f2e4" transform="rotate({r} {sx} {sy})"/>'
            for sx, sy, r in [(-s*0.38, -s*0.35, 55), (s*0.38, -s*0.35, -55), (-s*0.42, -s*0.6, 70), (s*0.42, -s*0.6, -70)]
        ) + "</g>"
    return svg("#e6f2e4", b + pot(), "#d3e8d0")


def snake_plant():
    b = ""
    blades = [(-52, 150, 22, "#2f6b3f"), (-30, 200, 26, "#3c7f4c"), (-12, 235, 28, "#2f6b3f"), (8, 215, 26, "#3c7f4c"), (26, 180, 24, "#2f6b3f"), (46, 140, 22, "#3c7f4c")]
    for ang, ln, wd, c in blades:
        b += f'<g transform="translate(200 296) rotate({ang})"><path d="M{-wd/2} 0 C{-wd*0.7} {-ln*0.5} {-wd*0.3} {-ln*0.9} 0 {-ln} C{wd*0.3} {-ln*0.9} {wd*0.7} {-ln*0.5} {wd/2} 0 Z" fill="{c}" stroke="#e8d36a" stroke-width="3"/>'
        for k in range(1, 5):
            b += f'<path d="M{-wd/2+3} {-ln*k*0.18} Q0 {-ln*k*0.18-6} {wd/2-3} {-ln*k*0.18}" stroke="#1d4a2b" stroke-width="2" fill="none" opacity=".5"/>'
        b += "</g>"
    return svg("#eef3e0", b + pot("#e7e1d3", "#d4ccb9"), "#dfe8cc")


def pothos():
    b = hanger(130) + pot("#7a8fa6", "#667a90", w=150, top=130, bottom=200)
    # vines hanging down both sides
    vines = [(150, 150, -0.15, 150), (170, 152, 0.1, 185), (230, 152, -0.1, 165), (255, 150, 0.18, 120), (205, 155, 0.02, 90)]
    for x0, y0, drift, ln in vines:
        x1 = x0 + drift * ln
        b += f'<path d="M{x0} {y0} Q{x0+drift*ln*0.2} {y0+ln*0.6} {x1} {y0+ln}" stroke="#2f7d46" stroke-width="3" fill="none"/>'
        n = int(ln / 32)
        for i in range(1, n + 1):
            t = i / (n + 0.5)
            lx = x0 + (x1 - x0) * t + (10 if i % 2 else -10)
            ly = y0 + ln * t
            col = "#6bbf59" if i % 2 else "#3f9a4f"
            b += heart(lx, ly - 2, 26, 180 + (30 if i % 2 else -30), col)
    # top leaves
    for ang in (-50, -20, 15, 45):
        b += heart(200 + ang * 0.5, 140, 40, ang, "#4cab55")
    return svg("#eaf4ea", b, "#d9ecd8", shadow=False)


def fiddle():
    b = '<path d="M200 292 C200 240 198 200 200 120" stroke="#6b4a2b" stroke-width="8" fill="none"/>'
    spots = [(200, 250, -62), (200, 235, 60), (200, 205, -50), (200, 190, 48), (200, 160, -35), (200, 148, 34), (200, 124, -10), (200, 120, 14)]
    for i, (x, y, a) in enumerate(spots):
        c = "#3b8b3f" if i % 2 else "#2f7a35"
        # violin-shaped leaf: wide top, narrow waist
        b += f'''<g transform="translate({x} {y}) rotate({a})"><path d="M0 0 C{-14} -18 {-16} -36 {-30} -52 C{-44} -70 {-12} -86 0 -80 C12 -86 44 -70 30 -52 C16 -36 14 -18 0 0 Z" fill="{c}"/>
<path d="M0 -4 L0 -74" stroke="#a8d4a0" stroke-width="2" opacity=".7"/></g>'''
    return svg("#f3eee2", b + pot("#d9d2c2", "#c4bba7"), "#e8dfcb")


def aloe():
    b = ""
    leaves = [(-75, 120), (-55, 150), (-35, 175), (-15, 190), (5, 195), (25, 185), (45, 165), (65, 140), (82, 112)]
    for i, (ang, ln) in enumerate(leaves):
        col = "#62b58f" if i % 2 else "#4fa07c"
        b += f'<g transform="translate(200 296) rotate({ang})"><path d="M-15 0 C-24 {-ln*0.4} -10 {-ln*0.9} 0 {-ln} C10 {-ln*0.9} 24 {-ln*0.4} 15 0 Z" fill="{col}"/>'
        for k in range(1, 5):
            b += f'<circle cx="{-12}" cy="{-ln*k*0.2}" r="2" fill="#d9f0e4"/><circle cx="12" cy="{-ln*k*0.2}" r="2" fill="#d9f0e4"/>'
        b += "</g>"
    return svg("#e7f5ee", b + pot("#d9926a", "#c27d55"), "#d3ebe0")


def zz():
    b = ""
    stems = [(-48, 190), (-28, 215), (-8, 235), (14, 225), (34, 200), (54, 170)]
    for ang, ln in stems:
        rad = math.radians(ang)
        ex, ey = 200 + math.sin(rad) * ln * 0.55, 296 - math.cos(rad) * ln
        b += f'<path d="M200 296 Q{200 + math.sin(rad)*ln*0.15} {296 - ln*0.6} {ex} {ey}" stroke="#2b5e3a" stroke-width="5" fill="none"/>'
        for i in range(1, 7):
            t = i / 6.2
            px = 200 + (ex - 200) * t + (t * t) * 0
            py = 296 + (ey - 296) * t
            b += f'<ellipse cx="{px + (9 if i % 2 else -9):.1f}" cy="{py:.1f}" rx="11" ry="19" fill="{"#2e7d4a" if i % 2 else "#3f9a5d"}" transform="rotate({(40 if i % 2 else -40) + ang*0.4:.1f} {px + (9 if i % 2 else -9):.1f} {py:.1f})"/>'
    return svg("#e8f1ec", b + pot("#2f3a42", "#252e35"), "#d4e4db")


def peace_lily():
    b = ""
    for ang, ln, c in [(-62, 140, "#1f5c34"), (-40, 175, "#2a7044"), (-18, 190, "#1f5c34"), (18, 190, "#2a7044"), (40, 175, "#1f5c34"), (62, 140, "#2a7044")]:
        b += leaf(200, 296, ln, 34, ang, c, "#ffffff33")
    for x, h in [(188, 175), (214, 150)]:
        b += f'<path d="M{x} 296 L{x} {h+40}" stroke="#2a7044" stroke-width="4"/>'
        b += f'<g transform="translate({x} {h+40})"><path d="M0 0 C-30 -10 -30 -62 0 -76 C30 -62 30 -10 0 0 Z" fill="#fbfbf7"/><rect x="-3" y="-48" width="6" height="40" rx="3" fill="#e8d98a"/></g>'
    return svg("#eef0f6", b + pot("#d7d9de", "#c3c6cc"), "#e0e3ec")


def jade():
    b = '<path d="M200 292 L200 235 M200 255 L165 210 M200 250 L238 205 M200 235 L200 190" stroke="#7a6b4a" stroke-width="12" stroke-linecap="round"/>'
    clusters = [(165, 205), (238, 200), (200, 185), (150, 232), (252, 228), (200, 225)]
    for cx, cy in clusters:
        for k in range(7):
            a = k * (2 * math.pi / 7)
            x, y = cx + math.cos(a) * 20, cy + math.sin(a) * 15
            b += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="15" ry="11" fill="{"#3f9a62" if k%2 else "#4eb073"}" stroke="#2c7a4b" stroke-width="1.5" transform="rotate({math.degrees(a):.0f} {x:.1f} {y:.1f})"/>'
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="13" ry="10" fill="#58bd80"/>'
    return svg("#eaf5ee", b + pot("#f0e3d2", "#dccdb7"), "#d6ebdd")


def cactus():
    g, d = "#4a9a58", "#3a7f47"
    b = f'''<rect x="170" y="110" width="60" height="190" rx="30" fill="{g}"/>
<path d="M190 118 L190 296 M210 118 L210 296 M200 112 L200 296" stroke="{d}" stroke-width="3"/>
<path d="M170 235 L128 235 Q112 235 112 218 L112 168" stroke="{g}" stroke-width="30" fill="none" stroke-linecap="round"/>
<path d="M230 205 L272 205 Q288 205 288 188 L288 140" stroke="{g}" stroke-width="30" fill="none" stroke-linecap="round"/>
<circle cx="214" cy="118" r="7" fill="#f2a0b8"/><circle cx="205" cy="112" r="7" fill="#f7b6c8"/><circle cx="222" cy="108" r="6" fill="#f2a0b8"/>'''
    for sx, sy in [(185, 150), (215, 170), (185, 200), (215, 225), (185, 260), (112, 190), (288, 165)]:
        b += f'<path d="M{sx-4} {sy} L{sx+4} {sy} M{sx} {sy-4} L{sx} {sy+4}" stroke="#f6efc9" stroke-width="2"/>'
    return svg("#fbf1dd", b + pot("#c9703f", "#b25f33"), "#f4e2c0")


def rubber():
    b = '<path d="M200 292 C202 240 198 190 200 130" stroke="#5a3d2e" stroke-width="8" fill="none"/>'
    spots = [(200, 255, -58), (200, 245, 58), (200, 215, -42), (200, 205, 44), (200, 175, -28), (200, 165, 30), (200, 138, -8), (200, 132, 12)]
    for i, (x, y, a) in enumerate(spots):
        b += f'''<g transform="translate({x} {y}) rotate({a})"><path d="M0 0 C-26 -14 -30 -62 0 -86 C30 -62 26 -14 0 0 Z" fill="{"#4a2b3a" if i%2 else "#2f4a35"}"/>
<path d="M0 -4 L0 -78" stroke="#d98aa0" stroke-width="2.5" opacity=".7"/></g>'''
    return svg("#f6ebee", b + pot("#e9d5c1", "#d3bba3"), "#ecd8de")


def string_pearls():
    b = hanger(130) + pot("#6e8b74", "#5a7660", w=150, top=130, bottom=200)
    for x0, ln, drift in [(145, 150, -0.1), (170, 185, 0.05), (200, 160, -0.04), (230, 190, 0.08), (255, 130, 0.12)]:
        for i in range(0, int(ln / 12)):
            t = i * 12
            x = x0 + drift * t + math.sin(t / 25) * 3
            y = 190 + t
            b += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{"#79c27a" if i%2 else "#5fae64"}" stroke="#3f8a49" stroke-width="1"/>'
        b += f'<path d="M{x0} 190 Q{x0 + drift*ln*0.5} {190+ln*0.5} {x0 + drift*ln} {190+ln}" stroke="#4b8f55" stroke-width="1.2" fill="none" opacity=".6"/>'
    return svg("#eff5e8", b, "#dfecd2", shadow=False)


def calathea():
    b = ""
    for ang, ln, wd in [(-60, 120, 46), (-36, 165, 52), (-12, 190, 54), (14, 185, 54), (38, 160, 52), (62, 118, 46)]:
        b += f'<g transform="translate(200 296) rotate({ang})"><path d="M0 0 C{wd} {-ln*0.25} {wd} {-ln*0.8} 0 {-ln} C{-wd} {-ln*0.8} {-wd} {-ln*0.25} 0 0 Z" fill="#5fb06a"/>'
        b += f'<path d="M0 0 C{wd*0.6} {-ln*0.25} {wd*0.6} {-ln*0.75} 0 {-ln*0.92} C{-wd*0.6} {-ln*0.75} {-wd*0.6} {-ln*0.25} 0 0 Z" fill="none" stroke="#2c6e3a" stroke-width="3" opacity=".55"/>'
        for k in range(1, 6):
            yy = -ln * k * 0.15
            b += f'<path d="M0 {yy} L{wd*0.7} {yy-14} M0 {yy} L{-wd*0.7} {yy-14}" stroke="#a9dcae" stroke-width="2.5" opacity=".8"/>'
        b += "</g>"
    return svg("#ecf4ee", b + pot("#2d4a3c", "#223a2f"), "#d9e9df")


def boston_fern():
    b = ""
    for ang, ln in [(-80, 130), (-62, 160), (-44, 185), (-26, 200), (-8, 208), (10, 205), (28, 195), (46, 180), (64, 155), (80, 125)]:
        rad = math.radians(ang)
        ex = 200 + math.sin(rad) * ln * 0.9
        ey = 292 - math.cos(rad) * ln * 0.95 + abs(ang) * 0.5
        cx_, cy_ = 200 + math.sin(rad) * ln * 0.35, 292 - math.cos(rad) * ln * 0.8
        b += f'<path d="M200 292 Q{cx_:.1f} {cy_:.1f} {ex:.1f} {ey:.1f}" stroke="#2f7a3a" stroke-width="3" fill="none"/>'
        for i in range(1, 12):
            t = i / 11.5
            # quadratic bezier point + tangent for pinnae
            px = (1 - t) ** 2 * 200 + 2 * (1 - t) * t * cx_ + t * t * ex
            py = (1 - t) ** 2 * 292 + 2 * (1 - t) * t * cy_ + t * t * ey
            size = 16 * (1 - t * 0.6)
            b += f'<ellipse cx="{px - size*0.6:.1f}" cy="{py:.1f}" rx="{size:.1f}" ry="3.2" fill="#4cae55" transform="rotate(-25 {px:.1f} {py:.1f})"/>'
            b += f'<ellipse cx="{px + size*0.6:.1f}" cy="{py:.1f}" rx="{size:.1f}" ry="3.2" fill="#3b9a47" transform="rotate(25 {px:.1f} {py:.1f})"/>'
    return svg("#eaf5e8", b + pot("#b78a5d", "#a0764c"), "#d8ecd5")


def spider():
    b = ""
    for ang, ln in [(-75, 150), (-52, 190), (-28, 215), (-6, 225), (18, 215), (42, 190), (68, 150)]:
        rad = math.radians(ang)
        ex = 200 + math.sin(rad) * ln * 0.95
        ey = 290 - math.cos(rad) * ln * 0.55 + (ln * 0.25)
        cx_, cy_ = 200 + math.sin(rad) * ln * 0.5, 290 - ln * 0.95 * math.cos(rad) * 0.9
        b += f'<path d="M200 292 Q{cx_:.1f} {cy_:.1f} {ex:.1f} {ey:.1f}" stroke="#5fae5a" stroke-width="16" fill="none" stroke-linecap="round"/>'
        b += f'<path d="M200 292 Q{cx_:.1f} {cy_:.1f} {ex:.1f} {ey:.1f}" stroke="#f4f7e0" stroke-width="5" fill="none" stroke-linecap="round"/>'
    return svg("#f1f6e4", b + pot("#e7a07a", "#d08965"), "#e3eecd")


DRAWERS = {
    "monstera": monstera, "snake-plant": snake_plant, "pothos": pothos, "fiddle-leaf": fiddle,
    "aloe": aloe, "zz-plant": zz, "peace-lily": peace_lily, "jade": jade, "cactus": cactus,
    "rubber-plant": rubber, "string-pearls": string_pearls, "calathea": calathea,
    "boston-fern": boston_fern, "spider-plant": spider,
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in DRAWERS.items():
        (OUT / f"{name}.svg").write_text(fn())
    print(f"Wrote {len(DRAWERS)} images to {OUT}")
