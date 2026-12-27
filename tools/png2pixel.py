#!/usr/bin/env python3
"""Turn 64x64 PNG frames and avatar/art.json into a Muse muse_pixel.c.

    python3 tools/png2pixel.py avatar/art.json -o avatar/generated/muse_pixel.c

See docs/DESIGN.md §5.3-5.5 for the art rules and the behaviour of the generated renderer.
"""
import argparse
import dataclasses
import json
import pathlib
import sys

from PIL import Image

SIZE = 64
MAX_COLORS = 32          # background included
ALPHA_CUTOFF = 128       # alpha below this is background
REQUIRED = ["idle", "blink", "mouth_mid", "mouth_open", "listen", "think", "error", "happy"]
OPTIONAL = ["gesture_1", "gesture_2"]
ACCENT_KEYS = ["boot", "idle", "listening", "thinking", "speaking", "error", "off"]
DEFAULT_ACCENT = 0x4FC3F7


class ArtError(Exception):
    pass


@dataclasses.dataclass
class Art:
    name: str
    palette: list          # [(r, g, b)], palette[0] == (0, 0, 0)
    frames: dict           # name -> bytes(4096) of palette indices
    accent: dict           # ACCENT_KEYS -> 0xRRGGBB
    warnings: list


def _parse_color(value, where):
    if isinstance(value, str) and len(value) == 7 and value.startswith("#"):
        try:
            return int(value[1:], 16)
        except ValueError:
            pass
    raise ArtError(f"{where}: colour must look like #RRGGBB, got {value!r}")


def _read_rgba(path):
    try:
        img = Image.open(path)
    except FileNotFoundError:
        raise ArtError(f"{path.name}: file not found ({path})")
    except OSError as e:
        raise ArtError(f"{path.name}: not a readable image ({e})")
    if img.size != (SIZE, SIZE):
        raise ArtError(f"{path.name}: must be {SIZE}x{SIZE}, is {img.size[0]}x{img.size[1]}")
    return img.convert("RGBA")


def load_art(art_json):
    art_json = pathlib.Path(art_json)
    try:
        doc = json.loads(art_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise ArtError(f"{art_json}: {e}")
    frames_doc = doc.get("frames") or {}
    unknown = sorted(set(frames_doc) - set(REQUIRED) - set(OPTIONAL))
    if unknown:
        raise ArtError(f"unknown frame name(s): {', '.join(unknown)} (allowed: {', '.join(REQUIRED + OPTIONAL)})")
    missing = [n for n in REQUIRED if n not in frames_doc]
    if missing:
        raise ArtError(f"missing required frame(s): {', '.join(missing)}")

    order = REQUIRED + [n for n in OPTIONAL if n in frames_doc]
    palette = [(0, 0, 0)]
    index = {}
    frames, warnings = {}, []
    for name in order:
        path = art_json.parent / frames_doc[name]
        img = _read_rgba(path)
        out = bytearray(SIZE * SIZE)
        black = 0
        raw = img.tobytes()
        for i in range(SIZE * SIZE):
            r, g, b, a = raw[4 * i:4 * i + 4]
            if a < ALPHA_CUTOFF:
                continue
            if (r, g, b) == (0, 0, 0):
                black += 1
                continue
            idx = index.get((r, g, b))
            if idx is None:
                idx = len(palette)
                index[(r, g, b)] = idx
                palette.append((r, g, b))
            out[i] = idx
        if black:
            warnings.append(f"{path.name}: {black} opaque pure-black pixel(s) look like background; "
                            "draw outlines in a dark colour other than #000000")
        frames[name] = bytes(out)
    if len(palette) > MAX_COLORS:
        raise ArtError(f"{len(palette) - 1} opaque colours across all frames; "
                       f"at most {MAX_COLORS - 1} are allowed ({MAX_COLORS} with the background)")

    acc_doc = doc.get("accent") or {}
    bad = sorted(set(acc_doc) - set(ACCENT_KEYS))
    if bad:
        raise ArtError(f"unknown accent key(s): {', '.join(bad)} (allowed: {', '.join(ACCENT_KEYS)})")
    idle = _parse_color(acc_doc["idle"], "accent.idle") if "idle" in acc_doc else DEFAULT_ACCENT
    accent = {k: (_parse_color(acc_doc[k], f"accent.{k}") if k in acc_doc else idle) for k in ACCENT_KEYS}
    return Art(name=str(doc.get("name", "avatar")), palette=palette, frames=frames,
               accent=accent, warnings=warnings)


TEMPLATE = pathlib.Path(__file__).resolve().parent / "templates" / "muse_pixel.c.in"


def _c_comment_safe(text):
    return "".join(ch if ch.isprintable() and ch not in "*/\\" else " " for ch in text)


def emit_c(art):
    """Render the C source for `art` from templates/muse_pixel.c.in (deterministic)."""
    names = REQUIRED + [n for n in OPTIONAL if n in art.frames]
    gestures = [i for i, n in enumerate(names) if n in OPTIONAL]
    frames = []
    for n in names:
        data = art.frames[n]
        rows = ",\n".join("        " + ",".join(str(v) for v in data[y * SIZE:(y + 1) * SIZE])
                           for y in range(SIZE))
        frames.append(f"    [FRAME_{n.upper()}] = {{ /* {n} */\n{rows}\n    }}")
    subst = {
        "@NAME@": _c_comment_safe(art.name),
        "@N_COLORS@": str(len(art.palette)),
        "@N_FRAMES@": str(len(names)),
        "@N_GESTURES@": str(len(gestures)),
        "@FRAME_ENUM@": ",\n".join(f"    FRAME_{n.upper()}" for n in names),
        "@PALETTE@": ",\n".join(f"    {{ {r}, {g}, {b} }}" for r, g, b in art.palette),
        "@FRAMES@": ",\n".join(frames),
        "@GESTURES@": ", ".join(f"FRAME_{names[i].upper()}" for i in gestures) or "0",
        "@ACCENTS@": ", ".join(f"0x{art.accent[k]:06X}" for k in ACCENT_KEYS),
    }
    out = TEMPLATE.read_text(encoding="utf-8")
    for key, value in subst.items():
        out = out.replace(key, value)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("art_json")
    ap.add_argument("-o", "--out", required=True)
    args = ap.parse_args(argv)
    try:
        art = load_art(args.art_json)
    except ArtError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for w in art.warnings:
        print(f"warning: {w}", file=sys.stderr)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(emit_c(art), encoding="utf-8", newline="\n")
    print(f"wrote {out} ({len(art.frames)} frames, {len(art.palette)} colours)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
