"""Small drawing toolkit on top of Pillow — soft cute chibi style.

Everything is drawn on a 256x256 design grid and rendered at higher
resolution (supersampling) so edges come out smooth after downscaling.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from PIL import Image, ImageDraw

Color = tuple

# Soft pastel skin + warm line art (like painted chibi, not hard black)
SKIN = (255, 228, 210)
SKIN_SHADOW = (242, 190, 168)
SKIN_LIGHT = (255, 242, 232)
SOFT_INK = (110, 68, 60)
WHITE = (255, 255, 255)
BLUSH = (255, 150, 168, 160)


@dataclass
class Frame:
    """Animation state passed to every character."""

    bob: float = 0.0
    sway: float = 0.0
    blink: bool = False
    phase: float = 0.0


def wave(phase: float, amp: float = 1.0, freq: float = 1.0, offset: float = 0.0) -> float:
    return amp * math.sin((phase * freq + offset) * 2 * math.pi)


def quad(p0, p1, p2, n: int = 24):
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return pts


def arc(cx, cy, rx, ry, start_deg, end_deg, n: int = 32):
    pts = []
    for i in range(n + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / n)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def mix(c1, c2, t: float):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1[:3], c2[:3]))


class Canvas:
    def __init__(self, size: int = 256, scale: int = 4, ink=SOFT_INK, line_width: float = 2.8):
        self.size = size
        self.k = scale
        self.img = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self.ink = self._c(ink)
        self.lw = line_width
        self.dx = 0.0
        self.dy = 0.0

    @staticmethod
    def _c(c):
        if c is None:
            return None
        return tuple(c) if len(c) == 4 else tuple(c) + (255,)

    def _xy(self, x, y):
        return ((x + self.dx) * self.k, (y + self.dy) * self.k)

    def _w(self, w):
        return max(1, int(round((self.lw if w is None else w) * self.k)))

    def ellipse(self, cx, cy, rx, ry, fill, line=True, w=None):
        x0, y0 = self._xy(cx - rx, cy - ry)
        x1, y1 = self._xy(cx + rx, cy + ry)
        self.d.ellipse(
            [x0, y0, x1, y1],
            fill=self._c(fill),
            outline=self.ink if line else None,
            width=self._w(w) if line else 0,
        )

    def circle(self, cx, cy, r, fill, line=True, w=None):
        self.ellipse(cx, cy, r, r, fill, line, w)

    def rrect(self, x, y, width, height, r, fill, line=True, w=None):
        x0, y0 = self._xy(x, y)
        x1, y1 = self._xy(x + width, y + height)
        self.d.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=r * self.k,
            fill=self._c(fill),
            outline=self.ink if line else None,
            width=self._w(w) if line else 0,
        )

    def poly(self, pts, fill, line=True, w=None):
        p = [self._xy(*pt) for pt in pts]
        self.d.polygon(p, fill=self._c(fill))
        if line:
            self._stroke(p + [p[0]], self.ink, self._w(w))

    def line(self, pts, color=None, w=None):
        p = [self._xy(*pt) for pt in pts]
        self._stroke(p, self.ink if color is None else self._c(color), self._w(w))

    def _stroke(self, p, color, width):
        self.d.line(p, fill=color, width=width, joint="curve")
        r = width / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def finish(self, size: int | None = None) -> Image.Image:
        s = size or self.size
        return self.img.resize((s, s), Image.LANCZOS)


# -- cute chibi face -------------------------------------------------------
def face(c: Canvas, cx, cy, dx=18, closed=False, mouth="smile", blush=True,
         eye=(12, 15), ring=None, happy=False, mouth_dy=20, iris=None):
    """Big sparkling chibi eyes, soft blush, tiny features."""
    for s in (-1, 1):
        ex = cx + s * dx
        if ring:
            c.ellipse(ex, cy, eye[0] + 5, eye[1] + 5, ring, line=False)
        if happy:
            c.line(quad((ex - 10, cy + 3), (ex, cy - 10), (ex + 10, cy + 3)), w=3.0)
        elif closed:
            c.line(quad((ex - 10, cy + 1), (ex, cy + 6), (ex + 10, cy + 1)), w=3.0)
        else:
            ir = iris or (110, 160, 120)
            light = mix(ir, WHITE, 0.45)
            dark = mix(ir, SOFT_INK, 0.35)
            # Huge soft sclera
            c.ellipse(ex, cy, eye[0], eye[1], WHITE, w=2.4)
            # Iris
            c.ellipse(ex, cy + 1.5, eye[0] * 0.82, eye[1] * 0.82, ir, line=False)
            c.ellipse(ex, cy + 4.0, eye[0] * 0.7, eye[1] * 0.42, light, line=False)
            c.ellipse(ex, cy + 2.5, eye[0] * 0.38, eye[1] * 0.42, dark, line=False)
            # Big sparkles (reference-style)
            c.circle(ex + 3.6, cy - 4.8, 4.0, WHITE, line=False)
            c.circle(ex - 3.2, cy + 4.2, 2.0, WHITE, line=False)
            c.circle(ex + 1.2, cy + 6.0, 1.2, mix(WHITE, ir, 0.25), line=False)
            # Soft upper lash
            c.line(quad((ex - eye[0] - 1, cy - 1), (ex, cy - eye[1] - 2),
                        (ex + eye[0] + 1, cy - 1)), w=2.8)
            # Tiny outer lashes
            c.line([(ex - eye[0] + 1, cy - eye[1] + 3), (ex - eye[0] - 4, cy - eye[1] - 1)], w=2.0)
            c.line([(ex + eye[0] - 1, cy - eye[1] + 3), (ex + eye[0] + 4, cy - eye[1] - 1)], w=2.0)

    if blush:
        for s in (-1, 1):
            c.ellipse(cx + s * (dx + 14), cy + 14, 10, 5, BLUSH, line=False)
            # Soft blush lines (very chibi)
            for k in (-3, 0, 3):
                c.line([(cx + s * (dx + 10), cy + 12 + k), (cx + s * (dx + 16), cy + 12 + k)],
                       color=mix((255, 150, 168), WHITE, 0.2), w=1.4)

    # Tiny dot nose
    c.ellipse(cx, cy + 11, 1.6, 1.2, mix(SOFT_INK, SKIN, 0.45), line=False)

    my = cy + mouth_dy
    if mouth == "smile":
        c.line(quad((cx - 5, my), (cx, my + 4), (cx + 5, my)), w=2.2)
    elif mouth == "open":
        c.ellipse(cx, my + 3, 5, 6, (230, 110, 120), w=2.0)
        c.ellipse(cx, my + 5, 3.2, 2.4, (255, 160, 170), line=False)
    elif mouth == "tongue":
        c.ellipse(cx, my + 3, 5.5, 6.5, (230, 110, 120), w=2.0)
        c.ellipse(cx + 1, my + 5, 3.2, 3, (255, 150, 165), line=False)
    elif mouth == "cat":
        c.line(quad((cx - 6, my), (cx - 3, my + 3), (cx, my)), w=2.0)
        c.line(quad((cx, my), (cx + 3, my + 3), (cx + 6, my)), w=2.0)
    elif mouth == "dot":
        c.ellipse(cx, my + 1, 2.0, 1.6, SOFT_INK, line=False)
    elif mouth == "smirk":
        c.line(quad((cx - 1, my + 1), (cx + 3, my + 4), (cx + 7, my)), w=2.2)


def hair_shine(c: Canvas, x, y, length=30, angle=-50, hair=None):
    """Bright anime hair streak."""
    a = math.radians(angle)
    x2 = x + length * math.cos(a)
    y2 = y + length * math.sin(a)
    mid = ((x + x2) / 2 + 4, (y + y2) / 2 - 2)
    color = mix(hair or (180, 160, 140), WHITE, 0.7)
    c.line(quad((x, y), mid, (x2, y2)), color=color, w=4.0)
    # Secondary thinner streak
    c.line(quad((x + 6, y + 4), (mid[0] + 4, mid[1] + 3), (x2 + 2, y2 + 4)),
           color=mix(color, WHITE, 0.3), w=2.2)


def soft_shade(c: Canvas, cx, cy, rx, ry, color):
    """Soft oval shadow with no outline."""
    c.ellipse(cx, cy, rx, ry, color, line=False)


def note(c: Canvas, x, y, color):
    c.circle(x, y, 5.5, color, w=2)
    c.line([(x + 4.5, y), (x + 4.5, y - 18)], w=2.4)
    c.line([(x + 4.5, y - 18), (x + 12, y - 13)], w=2.4)


def sparkle(c: Canvas, x, y, r, color):
    pts = []
    for i in range(8):
        a = math.radians(i * 45 - 90)
        rr = r if i % 2 == 0 else r * 0.36
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.poly(pts, color, w=2)
