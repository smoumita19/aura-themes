"""Cute chibi anime folder characters (original designs).

Soft warm line art, big sparkling eyes, pastel hair — sticker-friendly
chibi style inspired by kawaii illustration (not based on any existing cast).
"""

from __future__ import annotations

import math

from .draw import (
    SKIN, SKIN_SHADOW, SKIN_LIGHT, SOFT_INK, WHITE, Canvas, Frame,
    arc, face, hair_shine, mix, note, soft_shade, sparkle, quad, wave,
)


def folder_back(c: Canvas, t):
    c.rrect(28, 58, 90, 40, 14, t["back"])
    c.rrect(18, 76, 220, 160, 26, t["back"])
    soft_shade(c, 128, 100, 90, 18, mix(t["back"], t["ink"], 0.1))


def folder_front(c: Canvas, t):
    # Soft rounded pocket
    c.rrect(12, 152, 232, 96, 26, t["front"])
    c.line([(34, 168), (222, 168)], color=mix(t["front_hi"], WHITE, 0.25), w=3.5)
    soft_shade(c, 128, 190, 88, 14, mix(t["front"], WHITE, 0.18))


def _pose(c: Canvas, f: Frame):
    c.dx = f.sway
    c.dy = f.bob


def _reset(c: Canvas):
    c.dx = 0.0
    c.dy = 0.0


def _collar(c: Canvas, t):
    c.rrect(100, 148, 56, 10, 5, mix(t["accent"], WHITE, 0.2), line=False)
    c.poly([(128, 148), (120, 158), (136, 158)], mix(t["accent"], SOFT_INK, 0.15), line=False)


def _chibi_head(c, hair, bangs, hair_back=None, side_locks=True):
    """Extra-round chibi head with soft cheek shade."""
    if hair_back:
        c.rrect(64, 58, 128, 118, 50, hair_back)
    # Head
    c.circle(128, 100, 56, SKIN)
    soft_shade(c, 128, 128, 36, 16, SKIN_SHADOW)
    soft_shade(c, 112, 88, 18, 12, SKIN_LIGHT)
    top = arc(128, 100, 60, 60, 180, 360)
    c.poly(top + bangs, hair)
    if side_locks:
        c.rrect(62, 92, 20, 72, 10, hair)
        c.rrect(174, 92, 20, 72, 10, hair)


# -- cast ------------------------------------------------------------------
def keeper(c: Canvas, t, f: Frame):
    hair = (72, 52, 96)          # soft purple
    iris = (140, 110, 190)
    folder_back(c, t)
    _pose(c, f)
    bangs = [(190, 108), (180, 78), (168, 64), (154, 84), (140, 60),
             (128, 76), (116, 60), (102, 84), (88, 64), (76, 80), (66, 108)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    hair_shine(c, 106, 54, 28, -48, hair)
    rf = wave(f.phase, 4, 1.4)
    c.poly([(158, 50), (178 + rf, 36), (174, 62)], mix(t["accent"], WHITE, 0.15))
    c.poly([(158, 50), (144 - rf * 0.4, 34), (140, 58)], mix(t["accent"], WHITE, 0.15))
    c.circle(158, 50, 6, t["accent"])
    face(c, 128, 108, closed=f.blink, iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    tip = wave(f.phase, 3, 1)
    sy = tip * 0.35
    c.rrect(86, 178 + sy, 84, 40, 8, (255, 248, 230))
    c.line([(100, 190 + sy), (154, 190 + sy)], color=mix(t["accent"], WHITE, 0.2), w=3)
    c.line([(100, 200 + sy), (148, 200 + sy)], color=mix(SOFT_INK, WHITE, 0.55), w=2.4)
    c.line([(100, 208 + sy), (144, 208 + sy)], color=mix(SOFT_INK, WHITE, 0.55), w=2.4)
    c.rrect(74, 172 + sy, 16, 52, 8, (186, 140, 100))
    c.rrect(166, 172 + sy, 16, 52, 8, (186, 140, 100))
    c.circle(82, 172 + sy, 10, SKIN)
    c.circle(174, 172 + sy, 10, SKIN)


def lantern(c: Canvas, t, f: Frame):
    hair = (255, 158, 178)       # pastel pink
    dark = (230, 110, 140)
    iris = (120, 180, 150)       # soft green like the reference vibe
    pulse = 0.5 + 0.5 * wave(f.phase, 1, 1.2)
    paper = mix(mix(t["glow"], (255, 245, 220), 0.55), WHITE, 0.25 * pulse)
    folder_back(c, t)
    ly, lx = wave(f.phase, 6, 1.1), wave(f.phase, 3, 0.7, 0.25)
    c.line(quad((114 + lx, 42 + ly), (128 + lx, 16 + ly * 0.5), (142 + lx, 42 + ly)), w=3.5)
    c.ellipse(128 + lx, 56 + ly, 22 + pulse, 20 + pulse, paper)
    c.rrect(116 + lx, 38 + ly, 24, 9, 4, (160, 120, 90))
    sparkle(c, 150 + lx, 66 + ly, 5 + 2 * pulse, mix(t["glow"], WHITE, 0.5))
    _pose(c, f)
    bangs = [(190, 108), (182, 76), (168, 60), (154, 80), (140, 56),
             (128, 72), (116, 56), (102, 80), (88, 60), (74, 78), (66, 108)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    hair_shine(c, 108, 52, 26, -46, hair)
    # Soft twin-tail tips
    c.ellipse(70, 158, 16, 22, hair)
    c.ellipse(186, 158, 16, 22, hair)
    soft_shade(c, 70, 165, 10, 8, dark)
    soft_shade(c, 186, 165, 10, 8, dark)
    aw = wave(f.phase, 5, 1.8)
    c.line(quad((122, 50), (114 + aw, 26), (128, 36)), color=dark, w=4)
    # Tiny flower clip
    c.circle(168, 72, 6, mix(t["accent_light"], WHITE, 0.3))
    c.circle(168, 72, 2.5, t["accent"], line=False)
    face(c, 128, 108, closed=f.blink, mouth="tongue", iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    by = abs(wave(f.phase, 4.5, 2))
    c.rrect(100, 172 + by, 56, 42, 8, (222, 170, 120))
    c.line([(128, 174 + by), (128, 212 + by)], color=(255, 236, 200), w=3.5)
    c.line([(102, 192 + by), (154, 192 + by)], color=(255, 236, 200), w=3.5)
    c.line([(128, 216), (128, 238)], color=mix(t["front_hi"], WHITE, 0.2), w=7)
    c.line([(116, 226), (128, 238), (140, 226)], color=mix(t["front_hi"], WHITE, 0.2), w=7)
    c.circle(98, 180 + by, 10, SKIN)
    c.circle(158, 180 + by, 10, SKIN)


def tanuki(c: Canvas, t, f: Frame):
    hair = (196, 140, 96)
    iris = (150, 110, 70)
    folder_back(c, t)
    for nx0, ny0, col, spd, ph in (
        (42, 52, mix(t["glow"], WHITE, 0.2), 1.0, 0.0),
        (206, 38, t["accent_light"], 1.3, 0.35),
        (64, 30, mix(t["glow"], WHITE, 0.4), 0.85, 0.7),
    ):
        note(c, nx0 + wave(f.phase, 7, spd, ph), ny0 + wave(f.phase, 11, spd, ph + 0.25), col)
    c.dx, c.dy = f.sway, f.bob + wave(f.phase, 2, 2)
    bangs = [(190, 106), (178, 74), (164, 62), (150, 82), (138, 58),
             (126, 76), (114, 58), (100, 76), (84, 86), (66, 106)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    hair_shine(c, 108, 52, 24, -50, hair)
    lw = wave(f.phase, 2.5, 1.4)
    c.poly([(114, 48), (124 + lw, 28), (140 + lw, 22), (144, 38), (130, 50)], (140, 200, 120))
    c.poly([(76, 76), (68, 36), (106, 64)], hair)
    c.poly([(180, 76), (188, 36), (150, 64)], hair)
    soft_shade(c, 82, 58, 8, 10, mix(hair, WHITE, 0.25))
    face(c, 128, 108, closed=f.blink, mouth="cat", iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    strum = wave(f.phase, 6, 2)
    c.line([(150, 188), (210 + strum * 0.25, 92 - strum * 0.3)], color=(140, 96, 70), w=8)
    c.rrect(96, 176, 54, 48, 14, (255, 244, 220))
    soft_shade(c, 123, 200, 18, 12, (255, 250, 236))
    c.circle(192 + strum * 0.4, 120, 10, SKIN)
    c.circle(102, 198, 10, SKIN)


def cat(c: Canvas, t, f: Frame):
    hair = (255, 236, 214)       # cream blonde like reference
    tip = (255, 170, 120)
    iris = (110, 170, 120)       # soft green
    folder_back(c, t)
    _pose(c, f)
    tw = wave(f.phase, 3.5, 1.5)
    c.poly([(72, 84), (76 - tw, 24), (118, 60)], hair)
    c.poly([(184, 84), (180 + tw, 24), (138, 60)], tip)
    soft_shade(c, 90, 52, 8, 10, (255, 190, 200))
    soft_shade(c, 166, 52, 8, 10, (255, 190, 200))
    bangs = [(190, 108), (178, 80), (164, 64), (150, 84), (138, 58),
             (126, 78), (114, 58), (98, 82), (82, 78), (66, 108)]
    _chibi_head(c, hair, bangs)
    soft_shade(c, 156, 80, 14, 10, tip)
    hair_shine(c, 106, 50, 26, -44, hair)
    # Flower clips
    c.circle(78, 88, 7, mix(t["accent_light"], WHITE, 0.2))
    c.circle(78, 88, 3, t["accent"], line=False)
    c.circle(178, 88, 7, (255, 190, 140))
    c.circle(178, 88, 3, tip, line=False)
    face(c, 128, 108, happy=True, mouth="cat", iris=iris, mouth_dy=18)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    sway = wave(f.phase, 14, 1) + wave(f.phase, 3, 2, 0.25)
    hy = wave(f.phase, 2.5, 1, 0.5)
    cx, cy, r = 128, 224 + hy, 50
    fan = [(cx, cy)] + arc(cx, cy, r, r, 208 + sway, 332 + sway, 24)
    c.poly(fan, mix(t["accent_light"], WHITE, 0.25))
    for i in range(1, 6):
        a = math.radians(208 + sway + i * 124 / 6)
        c.line([(cx, cy), (cx + (r - 3) * math.cos(a), cy + (r - 3) * math.sin(a))],
               color=mix(t["accent"], WHITE, 0.15), w=1.6)
    c.poly([(118, 180 + hy * 0.4), (118, 200 + hy * 0.4), (138, 190 + hy * 0.4)],
           WHITE, w=2)
    c.circle(108, 220 + hy, 10, SKIN)
    c.circle(148, 220 + hy, 10, SKIN)


def kitsune(c: Canvas, t, f: Frame):
    hair = (255, 250, 246)
    mark = mix(t["mark"], (255, 140, 150), 0.25)
    iris = (210, 110, 130)
    folder_back(c, t)
    sway = wave(f.phase, 9, 1) + wave(f.phase, 2.5, 2, 0.3)
    lift = wave(f.phase, 4, 1, 0.25)
    c.ellipse(208 + sway, 110 + lift, 26, 42, hair)
    c.ellipse(214 + sway * 1.3, 72 + lift * 0.7, 14, 12, mark)
    _pose(c, f)
    ew = wave(f.phase, 2, 1.3)
    c.poly([(72, 84), (74 - ew, 18), (118, 56)], hair)
    c.poly([(184, 84), (182 + ew, 18), (138, 56)], hair)
    soft_shade(c, 90, 48, 10, 12, mark)
    soft_shade(c, 166, 48, 10, 12, mark)
    bangs = [(190, 108), (176, 76), (160, 64), (146, 84), (132, 58),
             (118, 84), (104, 64), (88, 78), (66, 108)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    c.poly([(128, 62), (136, 76), (128, 86), (120, 76)], mark, line=False)
    hair_shine(c, 112, 48, 24, -46, hair)
    face(c, 128, 108, closed=f.blink, mouth="cat", iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    dip = abs(wave(f.phase, 3.5, 1))
    flash = max(0.0, wave(f.phase, 1, 1))
    cam = (70, 78, 98)
    c.rrect(112, 166 + dip, 28, 14, 5, cam)
    c.rrect(90, 174 + dip, 76, 48, 12, cam)
    lens = mix(t["glow"], (40, 40, 55), 0.2)
    if flash > 0.85:
        lens = mix(lens, WHITE, 0.65)
        sparkle(c, 128, 162 + dip, 14, WHITE)
    c.circle(128, 198 + dip, 18, (130, 138, 155))
    c.circle(128, 198 + dip, 11, lens, line=False)
    c.circle(133, 192 + dip, 3.5, WHITE, line=False)
    sparkle(c, 190 + wave(f.phase, 3, 1.2), 152, 8 + 4 * abs(wave(f.phase, 1, 1.4)),
            mix(t["glow"], WHITE, 0.3))
    c.circle(90, 186 + dip, 10, SKIN)
    c.circle(166, 186 + dip, 10, SKIN)


def ninja(c: Canvas, t, f: Frame):
    hair = (70, 68, 110)
    iris = (100, 140, 230)
    folder_back(c, t)
    _pose(c, f)
    w = f.phase * 2 * math.pi
    for k, dy0 in ((0, 0), (1, 10)):
        pts = [(172 + i * 7, 78 + dy0 + 6 * math.sin(w * 1.2 + i * 0.85 + k))
               for i in range(8)]
        c.line(pts, color=mix(t["accent"], WHITE, 0.15 * k), w=7 - k)
    bangs = [(190, 106), (180, 72), (166, 58), (152, 78), (140, 56),
             (128, 74), (116, 56), (102, 74), (86, 84), (66, 106)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    hair_shine(c, 110, 50, 22, -48, hair)
    c.rrect(72, 84, 112, 15, 7, mix(t["accent"], WHITE, 0.1))
    c.rrect(110, 86, 36, 11, 4, (230, 234, 245))
    c.line([(118, 91), (138, 91)], w=2)
    c.rrect(94, 126, 68, 16, 9, mix(hair, SKIN, 0.25), line=False)
    face(c, 128, 106, closed=f.blink, mouth="none", iris=iris, eye=(11, 14), blush=True)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    tilt = wave(f.phase, 3.5, 1.5)
    mash = 0.5 + 0.5 * wave(f.phase, 1, 4)
    c.rrect(80 + tilt * 0.25, 176 + abs(tilt) * 0.25, 96, 44, 20, (90, 96, 120))
    c.rrect(98, 194, 20, 7, 2, WHITE, line=False)
    c.rrect(104.5, 187.5, 7, 20, 2, WHITE, line=False)
    c.circle(152, 190, 5 + mash, mix(t["glow"], WHITE, 0.2), w=2)
    c.circle(164, 200, 5, t["accent_light"], w=2)
    c.circle(146, 202, 5, (140, 220, 235), w=2)
    c.circle(86, 200, 10, SKIN)
    c.circle(170, 200, 10, SKIN)


def owl(c: Canvas, t, f: Frame):
    hair = (130, 96, 72)
    iris = (90, 150, 180)
    folder_back(c, t)
    _pose(c, f)
    bangs = [(190, 108), (176, 74), (160, 62), (146, 82), (132, 58),
             (118, 82), (104, 62), (88, 76), (66, 108)]
    _chibi_head(c, hair, bangs, hair_back=hair)
    hair_shine(c, 108, 52, 22, -48, hair)
    for s in (-1, 1):
        c.circle(128 + s * 18, 106, 16, mix(WHITE, (210, 230, 245), 0.4), w=2.4)
    c.line([(110, 106), (146, 106)], w=2.2)
    if wave(f.phase, 1, 1, 0.15) > 0.75:
        c.line([(142, 98), (152, 102)], color=WHITE, w=2.2)
    drop = (f.phase * 16) % 16
    c.poly(quad((186, 66 + drop), (196, 80 + drop), (186, 84 + drop)) +
           quad((186, 84 + drop), (176, 80 + drop), (186, 66 + drop))[1:],
           (170, 220, 245), w=2)
    face(c, 128, 108, closed=f.blink, mouth="dot", iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    c.rrect(88, 176, 80, 48, 8, (255, 250, 240))
    write = wave(f.phase, 8, 1)
    c.line(quad((102, 208), (116 + write * 0.25, 184), (132, 200)), w=4)
    c.line(quad((132, 200), (142, 210), (150, 190)), color=mix(t["accent"], WHITE, 0.15), w=4)
    bx, by = wave(f.phase, 7, 1), wave(f.phase, 8, 1, 0.25)
    c.line([(156 + bx * 0.2, 162), (182 + bx, 204 + by)], color=(170, 130, 90), w=5.5)
    c.circle(88, 188, 10, SKIN)
    c.circle(174 + bx * 0.3, 190, 10, SKIN)


def carpenter(c: Canvas, t, f: Frame):
    hair = (170, 110, 70)
    iris = (80, 160, 130)
    folder_back(c, t)
    _pose(c, f)
    top = arc(128, 100, 60, 60, 180, 360)
    spikes = [(190, 100), (182, 80), (174, 56), (162, 74), (150, 50), (138, 72),
              (126, 48), (114, 72), (102, 52), (90, 76), (76, 72), (66, 100)]
    c.circle(128, 100, 56, SKIN)
    soft_shade(c, 128, 128, 36, 16, SKIN_SHADOW)
    c.poly(top + spikes, hair)
    c.rrect(62, 92, 20, 68, 10, hair)
    c.rrect(174, 92, 20, 68, 10, hair)
    hair_shine(c, 116, 52, 22, -40, hair)
    bf = wave(f.phase, 4, 1.5)
    c.rrect(70, 72, 116, 14, 7, mix(t["accent"], WHITE, 0.12))
    c.poly([(74, 80), (54 - bf, 66), (60, 86)], mix(t["accent"], WHITE, 0.12))
    face(c, 128, 110, closed=f.blink, mouth="open", iris=iris)
    _collar(c, t)
    _reset(c)
    folder_front(c, t)
    swing = wave(f.phase, 1, 1)
    strike = swing * abs(swing)
    hx, hy = 9 * strike, 11 * strike
    impact = max(0.0, -swing)
    shake = impact * wave(f.phase, 2, 8)
    c.rrect(80 + shake, 172, 96, 64, 10, (255, 248, 235))
    torii = mix(t["torii"], WHITE, 0.05)
    c.rrect(104 + shake, 190, 10, 36, 3, torii, w=2)
    c.rrect(142 + shake, 190, 10, 36, 3, torii, w=2)
    c.rrect(98 + shake, 196, 60, 7, 3, torii, w=2)
    c.poly([(90 + shake, 178), (166 + shake, 178), (160 + shake, 190), (96 + shake, 190)],
           torii, w=2)
    if impact > 0.7:
        sparkle(c, 188, 160, 6 + 3 * impact, mix(t["glow"], WHITE, 0.4))
    c.line([(190, 216), (188 + hx, 162 + hy)], color=(170, 125, 85), w=6)
    c.rrect(172 + hx, 150 + hy, 32, 15, 4, (170, 178, 195))
    c.circle(188 + hx * 0.4, 190, 10, SKIN)
    c.circle(84 + shake, 198, 10, SKIN)


def folder(c: Canvas, t, f: Frame):
    """Placeholder — hybrid generic folder is drawn via sprites in styles.py."""
    pass


CHARACTERS = {
    "keeper": keeper,
    "lantern": lantern,
    "tanuki": tanuki,
    "cat": cat,
    "kitsune": kitsune,
    "ninja": ninja,
    "owl": owl,
    "carpenter": carpenter,
    "folder": folder,  # shared theme for custom / other folders
}

DESCRIPTIONS = {
    "keeper": "Cute chibi scholar with a scroll (Documents)",
    "lantern": "Cute chibi lantern girl with a parcel (Downloads)",
    "tanuki": "Cute chibi musician with a shamisen (Music)",
    "cat": "Cute chibi viewer with a fan (Videos)",
    "kitsune": "Cute chibi fox girl with a camera (Pictures)",
    "ninja": "Cute chibi gamer-ninja with a controller (Games)",
    "owl": "Cute chibi scholar with glasses (Work)",
    "carpenter": "Cute chibi craftsperson with a torii (Projects)",
    "folder": "Shared cute folder theme for any custom folder",
}

DEFAULT_LABELS = {
    "keeper": "Documents",
    "lantern": "Downloads",
    "tanuki": "Music",
    "cat": "Videos",
    "kitsune": "Pictures",
    "ninja": "Games",
    "owl": "Work",
    "carpenter": "Projects",
    "folder": "Folder",
}
