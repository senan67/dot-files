"""Render the installed illustration using the workstation palette at runtime."""

import hashlib
import json
import os
import tempfile


def themed_art(home, palette):
    source = home / ".config/workstation/branding/forest-explorer.png"
    if not source.exists():
        return source
    key = hashlib.sha256(
        (
            str(source.stat().st_mtime_ns) + json.dumps(palette, sort_keys=True) + "v1"
        ).encode()
    ).hexdigest()[:24]
    folder = home / ".cache/workstation/fetch"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (key + ".png")
    if target.exists():
        return target
    import numpy as np
    from PIL import Image

    def rgb(color):
        return np.frombuffer(bytes.fromhex(color[1:]), dtype=np.uint8).astype(
            np.float32
        )

    # Preserve printed shadows within each material while exchanging its color.
    materials = np.array(
        [[211, 198, 170], [167, 192, 128], [230, 152, 117], [45, 53, 59]], np.float32
    )
    colors = np.stack(
        [rgb(palette[k]) for k in ("fg", "accent", "secondary", "surface")]
    )
    with Image.open(source) as im:
        im = im.convert("RGBA")
        im.thumbnail((720, 720), Image.Resampling.LANCZOS)
        pixels = np.array(im)
    original = pixels[:, :, :3].astype(np.float32)
    chroma = original / (np.linalg.norm(original, axis=2, keepdims=True) + 1)
    refs = materials / np.linalg.norm(materials, axis=1, keepdims=True)
    distances = ((chroma[:, :, None, :] - refs) ** 2).sum(axis=3)
    # Dark ink needs a neutral outline in every palette, including light themes.
    distances[:, :, 3] += np.maximum(0, original.mean(axis=2) - 83) / 180
    indices = distances.argmin(axis=2)
    shades = (original.sum(axis=2) + 1) / (materials[indices].sum(axis=2) + 1)
    result = colors[indices] * np.clip(shades, 0.28, 1.22)[:, :, None]
    ink = original.max(axis=2) < 44
    result[ink] = rgb(palette["fg"]) * 0.17
    pixels[:, :, :3] = np.clip(result, 0, 255).astype(np.uint8)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, suffix=".png") as f:
        Image.fromarray(pixels).save(f, format="PNG")
    os.replace(f.name, target)
    return target
