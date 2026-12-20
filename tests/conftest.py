import json
import pathlib
import sys

import pytest
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

REQUIRED = ["idle", "blink", "mouth_mid", "mouth_open", "listen", "think", "error", "happy"]


def solid(path, color=(200, 100, 50, 255), size=(64, 64), mode="RGBA", pixels=None):
    """Write a PNG: transparent background, a filled 16x16 square of `color` at (24,24),
    plus any extra {(x, y): rgba} in `pixels`."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    for y in range(24, 40):
        for x in range(24, 40):
            if x < size[0] and y < size[1]:
                img.putpixel((x, y), color)
    for (x, y), c in (pixels or {}).items():
        img.putpixel((x, y), c)
    if mode != "RGBA":
        img = img.convert(mode)
    img.save(path)
    return path


@pytest.fixture
def make_art(tmp_path):
    """Build an art.json with every required frame; `overrides` maps frame name -> callable(path)
    that writes that frame instead, or None to leave it out. `extra` adds optional frames."""

    def build(overrides=None, extra=None, accent=None):
        overrides = overrides or {}
        art_dir = tmp_path / "art"
        art_dir.mkdir(exist_ok=True)
        frames = {}
        names = REQUIRED + list((extra or {}).keys())
        for i, name in enumerate(names):
            writer = overrides.get(name, (extra or {}).get(name, "default"))
            if writer is None:
                continue
            p = art_dir / f"{name}.png"
            if writer == "default":
                solid(p, color=(200, 100, 50, 255), pixels={(30, 30): (40, 60, 90, 255)})
            else:
                writer(p)
            frames[name] = f"art/{name}.png"
        doc = {"name": "test", "frames": frames}
        if accent is not None:
            doc["accent"] = accent
        j = tmp_path / "art.json"
        j.write_text(json.dumps(doc))
        return j

    return build
