"""Turn a wallpaper into a color theme for the icons."""

from __future__ import annotations

import colorsys
import hashlib
import json
from collections import Counter

from PIL import Image


def _hls(rgb):
    return colorsys.rgb_to_hls(*(v / 255 for v in rgb[:3]))


def _rgb(h, l, s):
    return tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(h % 1.0, max(0, min(1, l)), max(0, min(1, s))))


def _hue_dist(a, b):
    d = abs(a - b) % 1.0
    return min(d, 1 - d)


def hex_to_rgb(value: str):
    value = value.strip().lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


def extract_colors(image: Image.Image, count: int = 12):
    """Return [(rgb, weight)] mixing area-dominant + vivid accents.

    Night wallpapers (dark sky + small lanterns) used to quantize to blues only.
    We boost saturated mid-tone pixels so glow/accent follow the lanterns / flowers.
    """
    small = image.convert("RGB")
    small.thumbnail((280, 280))

    # Pass 1 — area palette (background mood)
    q = small.quantize(colors=count, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = q.getcolors() or []
    total = sum(n for n, _ in counts) or 1
    area = [(tuple(pal[i * 3:i * 3 + 3]), n / total) for n, i in counts]

    # Pass 2 — vivid accent sampling (lanterns, flowers, neon signs)
    accents = _vivid_accents(small)
    # Merge: accent colors get a floor weight so they can win role picking
    merged: dict[tuple, float] = {}
    for rgb, w in area:
        merged[rgb] = merged.get(rgb, 0.0) + w * 0.55
    for rgb, w in accents:
        merged[rgb] = merged.get(rgb, 0.0) + w * 0.85

    items = sorted(merged.items(), key=lambda c: c[1], reverse=True)
    s = sum(w for _, w in items) or 1.0
    return [(rgb, w / s) for rgb, w in items]


def _vivid_accents(image: Image.Image) -> list[tuple[tuple, float]]:
    """Cluster high-saturation mid-luma pixels into a few accent colors."""
    px = image.load()
    w, h = image.size
    # Hue bucket (24) + coarse luma → representative RGB
    buckets: Counter = Counter()
    reps: dict[tuple, list] = {}
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y][:3]
            hh, ll, ss = _hls((r, g, b))
            if ss < 0.38 or ll < 0.22 or ll > 0.78:
                continue
            key = (int(hh * 24) % 24, int(ll * 6))
            buckets[key] += 1
            reps.setdefault(key, []).append((r, g, b))

    if not buckets:
        return []

    total = sum(buckets.values()) or 1
    out = []
    for key, n in buckets.most_common(8):
        samples = reps[key]
        # mean RGB of the bucket
        rr = sum(c[0] for c in samples) // len(samples)
        gg = sum(c[1] for c in samples) // len(samples)
        bb = sum(c[2] for c in samples) // len(samples)
        out.append(((rr, gg, bb), n / total))
    return out


def build_theme(colors):
    """Pick roles (folder, accent, glow, ink...) from extracted colors."""
    scored = []
    for rgb, w in colors:
        h, l, s = _hls(rgb)
        # Prefer saturated mid-tones; down-weight near-black sky blobs
        luma_ok = max(0.05, 1 - abs(l - 0.48) * 1.8)
        dark_penalty = 0.25 if l < 0.2 else 1.0
        vivid = (w ** 0.45) * (s ** 1.1) * luma_ok * dark_penalty
        # Extra nudge for warm hues (lanterns / sakura) so cute packs stay warm
        if s > 0.35 and (h < 0.08 or h > 0.90):  # red / magenta
            vivid *= 1.35
        elif s > 0.35 and 0.05 <= h <= 0.16:  # orange / gold
            vivid *= 1.5
        scored.append((vivid, rgb, w, h, l, s))
    scored.sort(key=lambda x: x[0], reverse=True)

    # Primary = best vivid mid-tone; if top is still a dark navy, skip to next
    best = scored[0]
    for item in scored:
        if item[4] >= 0.22 and item[5] >= 0.28:
            best = item
            break

    ph = best[3]
    colorful = best[5] >= 0.18
    ps = min(max(best[5], 0.52), 0.78) if colorful else 0.12

    sec = None
    for item in scored:
        if item is best:
            continue
        if _hue_dist(item[3], ph) > 0.08 and item[5] > 0.25 and item[4] > 0.2:
            sec = item
            break
    if sec and colorful:
        sh, ss = sec[3], min(max(sec[5], 0.38), 0.72)
    else:
        sh, ss = (ph - 0.07) % 1.0, ps * 0.65

    substantial = [x for x in scored if x[2] > 0.02] or scored
    darkest = min(substantial, key=lambda x: x[4])
    dh, ds = darkest[3], darkest[5]

    return {
        "front": _rgb(ph, 0.47, ps),
        "back": _rgb(ph, 0.32, ps * 0.9),
        "front_hi": _rgb(ph, 0.74, ps * 0.9),
        "mark": _rgb(ph, 0.50, min(1, ps + 0.1)),
        "torii": _rgb(ph, 0.47, min(1, ps + 0.1)),
        "glow": _rgb(ph, 0.62, min(1, ps + 0.12)),
        "accent": _rgb(sh, 0.48, ss),
        "accent_light": _rgb(sh, 0.80, ss * 0.85),
        "accent_dark": _rgb(sh, 0.32, ss),
        "ink": _rgb(dh, 0.13, min(ds, 0.35)),
    }


def theme_from_image(path):
    with Image.open(path) as img:
        return build_theme(extract_colors(img))


def theme_from_hex(hex_colors):
    """Build a theme from a fixed list of hex colors (first = most important)."""
    n = len(hex_colors)
    colors = [(hex_to_rgb(h), (n - i) / (n * (n + 1) / 2)) for i, h in enumerate(hex_colors)]
    return build_theme(colors)


def theme_id(theme) -> str:
    blob = json.dumps({k: list(v) for k, v in sorted(theme.items())})
    return hashlib.sha1(blob.encode()).hexdigest()[:10]
