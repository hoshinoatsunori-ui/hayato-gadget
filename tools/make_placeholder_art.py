#!/usr/bin/env python3
"""Draw the placeholder avatar (simple shapes) into avatar/art/ and write avatar/art.json.

    python3 tools/make_placeholder_art.py [avatar_dir]

It stands in until the real character is drawn (docs/DESIGN.md M4). Replace the PNGs, not this script.
"""
import json
import pathlib
import sys

from PIL import Image, ImageDraw

OUTLINE = (43, 43, 58)
SKIN = (255, 214, 170)
HAIR = (70, 90, 160)
SHIRT = (90, 170, 220)
MOUTH = (170, 50, 60)
TONGUE = (240, 120, 130)
BLUSH = (255, 150, 160)
SWEAT = (120, 200, 255)
WHITE = (250, 250, 250)

CX, CY, R = 32, 26, 17          # head


def base(hands=None):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((18, 44, 46, 66), radius=8, fill=SHIRT, outline=OUTLINE)
    for hx, hy in hands or [(16, 56), (48, 56)]:
        d.ellipse((hx - 4, hy - 4, hx + 4, hy + 4), fill=SKIN, outline=OUTLINE)
    d.ellipse((CX - R, CY - R, CX + R, CY + R), fill=SKIN, outline=OUTLINE)
    d.chord((CX - R, CY - R, CX + R, CY + R), 180, 360, fill=HAIR, outline=OUTLINE)
    d.rectangle((CX - R + 1, CY - 2, CX + R - 1, CY - 1), fill=SKIN)
    return img, d


def eyes_open(d, dx=0, dy=0):
    for ex in (CX - 7, CX + 5):
        d.rectangle((ex + dx, CY + 2 + dy, ex + 2 + dx, CY + 5 + dy), fill=OUTLINE)
        d.point((ex + 1 + dx, CY + 2 + dy), fill=WHITE)


def eyes_closed(d):
    for ex in (CX - 7, CX + 5):
        d.line((ex - 1, CY + 4, ex + 3, CY + 4), fill=OUTLINE)


def mouth_closed(d):
    d.line((CX - 3, CY + 10, CX + 3, CY + 10), fill=OUTLINE)


def frames():
    out = {}

    img, d = base(); eyes_open(d); mouth_closed(d); out["idle"] = img
    img, d = base(); eyes_closed(d); mouth_closed(d); out["blink"] = img
    img, d = base(); eyes_open(d)
    d.ellipse((CX - 3, CY + 8, CX + 3, CY + 12), fill=MOUTH, outline=OUTLINE); out["mouth_mid"] = img
    img, d = base(); eyes_open(d)
    d.ellipse((CX - 4, CY + 7, CX + 4, CY + 14), fill=MOUTH, outline=OUTLINE)
    d.rectangle((CX - 2, CY + 11, CX + 2, CY + 13), fill=TONGUE); out["mouth_open"] = img

    img, d = base(hands=[(12, 30), (48, 56)]); eyes_open(d, dx=-1); mouth_closed(d); out["listen"] = img
    img, d = base(hands=[(16, 56), (40, 42)]); eyes_open(d, dx=1, dy=-1)
    d.line((CX - 2, CY + 10, CX + 2, CY + 9), fill=OUTLINE)
    for i, (bx, by) in enumerate([(52, 12), (56, 7), (60, 2)]):
        d.ellipse((bx - 1 - i // 2, by - 1 - i // 2, bx + 1 + i // 2, by + 1 + i // 2), fill=WHITE, outline=OUTLINE)
    out["think"] = img

    img, d = base()
    for ex in (CX - 7, CX + 5):
        d.line((ex - 1, CY + 2, ex + 3, CY + 6), fill=OUTLINE)
        d.line((ex - 1, CY + 6, ex + 3, CY + 2), fill=OUTLINE)
    d.arc((CX - 4, CY + 9, CX + 4, CY + 15), 200, 340, fill=OUTLINE)
    d.polygon([(CX + R - 2, CY - 6), (CX + R - 4, CY - 1), (CX + R, CY - 1)], fill=SWEAT, outline=OUTLINE)
    out["error"] = img

    img, d = base(hands=[(12, 46), (52, 46)])
    for ex in (CX - 7, CX + 5):
        d.line((ex - 1, CY + 5, ex + 1, CY + 3), fill=OUTLINE)
        d.line((ex + 1, CY + 3, ex + 3, CY + 5), fill=OUTLINE)
    d.chord((CX - 5, CY + 6, CX + 5, CY + 14), 0, 180, fill=MOUTH, outline=OUTLINE)
    for bx in (CX - 11, CX + 9):
        d.rectangle((bx, CY + 7, bx + 2, CY + 8), fill=BLUSH)
    out["happy"] = img

    img, d = base(hands=[(16, 56), (50, 30)]); eyes_open(d); mouth_closed(d); out["gesture_1"] = img
    img, d = base(hands=[(10, 44), (54, 44)]); eyes_open(d); mouth_closed(d); out["gesture_2"] = img
    return out


def main():
    avatar = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "avatar")
    (avatar / "art").mkdir(parents=True, exist_ok=True)
    doc = {"name": "placeholder (simple shapes; replace with your own character)", "frames": {},
           "accent": {"idle": "#5AAADC", "listening": "#81C784", "thinking": "#FFB74D",
                      "speaking": "#5AAADC", "error": "#E57373", "boot": "#5AAADC", "off": "#5AAADC"}}
    for name, img in frames().items():
        img.save(avatar / "art" / f"{name}.png")
        doc["frames"][name] = f"art/{name}.png"
    (avatar / "art.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(doc['frames'])} frames to {avatar / 'art'}")


if __name__ == "__main__":
    main()
