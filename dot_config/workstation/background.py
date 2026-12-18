"""Return a stable, safe image path specific to the selected palette."""

import json
import os
import tempfile
from hashlib import sha256
from pathlib import Path

from PIL import Image


def collections(home, name):
    return [home / ".config/workstation/backgrounds" / name]


def themed(home, name):
    folder = home / "Pictures/Wallpapers/Themes" / name
    return sorted(
        p
        for p in folder.glob("*")
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    )


def closest(image, palettes):
    # Match the image's shadow and highlight colors to a readable preset.
    with Image.open(image) as im:
        im.thumbnail((64, 64))
        pixels = sorted(im.convert("RGB").getdata(), key=sum)

    def sample(fraction):
        return pixels[int(len(pixels) * fraction)]

    def distance(rgb, hexcode):
        return sum((a - b) ** 2 for a, b in zip(rgb, bytes.fromhex(hexcode[1:])))

    def score(name):
        colors = palettes[name]
        return (
            distance(sample(0.3), colors["bg"])
            + distance(sample(0.85), colors["accent"]) * 0.45
        )

    return min(palettes, key=score)


# Local photos are optional. Each palette keeps its own fallback offline.
photos = {
    "Tokyo Night": "mizuno-as-Big_Dipper.jpg",
    "Tokyo Night Storm": "vale1ntin0omf-Electric_Veins_of_the_Storm.jpg",
    "Catppuccin Mocha": "mendhak-Bluebells_Suspended_In_Time.jpg",
    "Gruvbox": "mendhak-Red_Acer.jpg",
    "Solarized Dark": "manuej-Vor.jpg",
    "Vesper": "mizuno-as-Winter_Grand_Triangle.jpg",
    "Dracula": "iryge-Anomaly.png",
    "Ristretto": "osselo-Ask_a_friend.jpg",
    "One Dark": "endycal-Flying_Boxes_Dark.png",
    "GitHub Light": "endycal-Flying_Boxes_Light.png",
}
local_art = {
    "Nord": "nordwall3.jpg",
    "Kanagawa": "solitary-peaks.jpg",
    "Jade Horse": "forest-landscape.jpg",
    "OLED Black": "abstract-dark.png",
    "Nightfox": "mountain-winter3.jpg",
    "Ayu Dark": "1-black-shores.png",
}


def image_for(home, name, bg, surface, accent, secondary, preview=False, choice=None):
    state = home / ".local/state/workstation"
    choices = state / "backgrounds.json"
    selected = (
        json.loads(choices.read_text()).get(name, "auto")
        if choices.exists()
        else "auto"
    )
    if choice is not None:
        selected = choice
    if selected == "solid":
        return None
    candidates = [] if selected == "auto" else [Path(selected)]
    candidates.extend(themed(home, name))
    if name in photos:
        candidates.append(Path("/usr/share/backgrounds") / photos[name])
    if name in local_art:
        candidates.append(home / "Pictures/Wallpapers" / local_art[name])
    cache = home / ".cache/workstation/walls"
    cache.mkdir(exist_ok=True, parents=True)
    for path in candidates:
        if (
            path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp")
            or not path.is_file()
        ):
            continue
        try:
            with Image.open(path) as im:
                im.verify()
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
        link = cache / (
            sha256(os.fsencode(path)).hexdigest()[:20] + path.suffix.lower()
        )
        if not link.is_symlink():
            link.symlink_to(path)
        return link.name
    from scenery import paint

    version = "prints-v1" if name == "Everforest" else "prints-v2"
    key = sha256(
        (version + name + bg + surface + accent + secondary).encode()
    ).hexdigest()
    target = cache / (key[:20] + ("-small" if preview else "") + ".jpg")
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
            paint(
                name, key, bg, surface, accent, secondary, 480 if preview else 2560
            ).save(f, "JPEG", quality=94, subsampling=0)
        os.replace(f.name, target)
    return target.name
