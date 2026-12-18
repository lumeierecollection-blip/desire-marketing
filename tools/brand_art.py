"""SVG pieces for the DESIRE rebrand concepts (all strokes use currentColor)."""
import math


def _leaf(L, w, outline=True):
    d = f"M0 0 C{w} {-.25*L:.1f} {w} {-.7*L:.1f} 0 {-L:.1f} C{-w} {-.7*L:.1f} {-w} {-.25*L:.1f} 0 0Z"
    rib = f"M0 -2 L0 {-.86*L:.1f}"
    return d, rib


def sprig(sw=2.8):
    p0, p1, p2 = (24, 196), (64, 112), (168, 44)

    def pt(t):
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        return x, y, math.atan2(dy, dx)

    out = [f'<path d="M{p0[0]} {p0[1]} Q{p1[0]} {p1[1]} {p2[0]} {p2[1]}" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linecap="round"/>']
    for i, t in enumerate([.16, .27, .38, .49, .6, .71, .82]):
        x, y, th = pt(t)
        side = 1 if i % 2 == 0 else -1
        ang = th + side * 0.95
        L = 58 - 16 * t
        d, rib = _leaf(L, 15)
        rot = math.degrees(ang) + 90
        out.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f})"><path d="{d}" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linejoin="round"/><path d="{rib}" stroke="currentColor" stroke-width="{sw*.7:.1f}" fill="none" stroke-linecap="round"/></g>')
    x, y, th = pt(1.0)
    d, rib = _leaf(70, 17)
    rot = math.degrees(th) + 90
    out.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f})"><path d="{d}" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linejoin="round"/><path d="{rib}" stroke="currentColor" stroke-width="{sw*.7:.1f}" fill="none" stroke-linecap="round"/></g>')
    for cx, cy, r in [(40, 70, 3.4), (28, 86, 2.2), (120, 140, 3.6), (136, 126, 2.6), (150, 150, 3.4), (96, 20, 3), (10, 150, 2)]:
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="currentColor"/>')
    return f'<svg viewBox="-14 -40 230 250" xmlns="http://www.w3.org/2000/svg">{"".join(out)}</svg>'


def leaf_i():
    veins = "".join(f'<path d="M20 {y} L{20+s*10} {y-10}" />' for y in (80, 58, 36) for s in (-1, 1))
    return (
        '<svg viewBox="0 0 40 122" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M20 122 L20 106 C46 86 46 30 20 0 C-6 30 -6 86 20 106Z" fill="currentColor"/>'
        f'<g stroke="var(--bg)" stroke-width="2.2" stroke-linecap="round" fill="none"><path d="M20 106 L20 14"/>{veins}</g></svg>'
    )


def seal():
    d = "M60 50 H100 C144 50 166 72 166 100 C166 128 144 150 100 150 H60 Z"
    c = "M88 134 C80 100 108 74 142 66 C152 100 124 128 88 134Z"
    return (
        '<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg">'
        '<circle cx="100" cy="100" r="95" fill="none" stroke="currentColor" stroke-width="3"/>'
        '<circle cx="100" cy="100" r="86" fill="none" stroke="currentColor" stroke-width="1"/>'
        f'<path d="{d} {c}" fill="currentColor" fill-rule="evenodd"/>'
        '<path d="M96 126 C104 106 118 92 134 80" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/>'
        '<circle cx="100" cy="16" r="3" fill="var(--acc)"/><circle cx="100" cy="184" r="3" fill="var(--acc)"/></svg>'
    )
