"""Character transitions shared by wallpaper and landscape screensavers."""

import math
from collections import defaultdict
from functools import lru_cache

EFFECTS = ("scatter", "rain", "beams", "waves")
TRANSITION = 4.0
HOLD = 9.0
CYCLE = TRANSITION * 2 + HOLD


@lru_cache(maxsize=8)
def glyphs(font):
    return {
        chr(code): font.text_to_glyphs(0, 0, chr(code), False)[0].index
        for code in range(33, 127)
    }


def prepare(cells):
    """Cache stable particle seeds alongside the original artwork cells."""
    particles = []
    for x, y, glyph, tone in cells:
        if glyph.isspace():
            continue
        seed = (math.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1
        particles.append((x, y, glyph, tone, seed, (seed * 137.13) % 1))
    return particles


def phase(t):
    """Return the current effect and artwork visibility, or None while holding."""
    t = max(0.0, t)
    effect = EFFECTS[int(t // CYCLE) % len(EFFECTS)]
    elapsed = t % CYCLE
    if elapsed < TRANSITION:
        return effect, elapsed / TRANSITION
    if elapsed < TRANSITION + HOLD:
        return None
    return effect, (CYCLE - elapsed) / TRANSITION


def paint(ctx, w, h, cells, colors, t):
    """Animate prepared cells; preserve the caller's font.

    Return False during the hold so callers can use their normal cached renderer.
    No images, random generators or font layouts are rebuilt for each particle.
    """
    stage = phase(t)
    if stage is None:
        return False
    effect, visibility = stage
    indices = glyphs(ctx.get_scaled_font())
    batches = defaultdict(list)
    for x, y, glyph, tone, seed, other in cells:
        progress = min(1.0, max(0.0, (visibility - seed * 0.22) / 0.78))
        if progress <= 0:
            continue
        ease = 1 - (1 - progress) ** 3
        remaining = 1 - ease
        px, py = x, y
        alpha = min(1.0, progress * 3)
        if effect == "scatter":
            px += (seed - 0.5) * w * 1.6 * remaining
            py += (other - 0.5) * h * 1.6 * remaining
            px += math.sin(progress * math.tau + seed * math.tau) * w * 0.04 * remaining
        elif effect == "rain":
            py -= (h + y) * remaining
            px += math.sin(progress * math.pi + seed * math.tau) * 12 * remaining
        elif effect == "beams":
            progress = min(1.0, max(0.0, visibility * 1.3 - x / max(1, w) * 0.3))
            if progress <= 0:
                continue
            px += (w - x) * (1 - progress) ** 5
            alpha = min(1.0, progress * 4)
        else:
            px += (w / 2 - x) * remaining
            py += (
                math.sin(x / max(1, w) * math.tau * 2 + progress * math.tau)
                * h
                * 0.32
                * remaining
            )
        if not (-30 < px < w + 30 and -30 < py < h + 30):
            continue
        if progress < 0.72:
            # Brief sparks turn into the original glyph as each character settles.
            glyph = "+.*:01"[int(seed * 97 + t * 12) % 6]
        batches[tone, round(alpha * 15)].append((indices[glyph], px, py))
    # Batch equal inks instead of asking Cairo to shape every individual cell.
    for (tone, opacity), characters in batches.items():
        ctx.set_source_rgba(*colors[tone], opacity / 15)
        ctx.show_glyphs(characters)
    return True
