import pytest
from PIL import Image

from conftest import solid
from png2pixel import ArtError, load_art


def test_loads_minimal_set(make_art):
    art = load_art(make_art())
    assert len(art.palette) == 3
    assert art.palette[0] == (0, 0, 0)
    assert art.frames["idle"][0] == 0
    assert all(len(f) == 64 * 64 for f in art.frames.values())
    assert set(art.accent) == {"boot", "idle", "listening", "thinking", "speaking", "error", "off"}


def test_accent_defaults_to_idle(make_art):
    art = load_art(make_art(accent={"idle": "#112233", "error": "#FF0000"}))
    assert art.accent["error"] == 0xFF0000
    assert art.accent["speaking"] == 0x112233


def test_missing_required_frame(make_art):
    with pytest.raises(ArtError, match="happy"):
        load_art(make_art(overrides={"happy": None}))


def test_rejects_wrong_size(make_art):
    with pytest.raises(ArtError, match="blink.png"):
        load_art(make_art(overrides={"blink": lambda p: solid(p, size=(65, 64))}))


def test_accepts_palette_png(make_art):
    art = load_art(make_art(overrides={"think": lambda p: solid(p, mode="P")}))
    assert "think" in art.frames


def test_alpha_threshold(make_art):
    px = {(1, 1): (90, 90, 90, 127), (2, 1): (90, 90, 90, 128)}
    art = load_art(make_art(overrides={"idle": lambda p: solid(p, pixels=px)}))
    assert art.frames["idle"][1 * 64 + 1] == 0
    assert art.frames["idle"][1 * 64 + 2] != 0


def _many_colors(n):
    def write(p):
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        for i in range(n):
            img.putpixel((i, 0), (10 + i * 7, 20, 30, 255))
        img.save(p)
    return write


def test_too_many_colors(make_art):
    over = {name: _many_colors(32) for name in ["idle"]}
    with pytest.raises(ArtError, match="32"):
        load_art(make_art(overrides=over))


def test_31_colors_ok(make_art):
    ok = {name: _many_colors(31) for name in
          ["idle", "blink", "mouth_mid", "mouth_open", "listen", "think", "error", "happy"]}
    art = load_art(make_art(overrides=ok))
    assert len(art.palette) == 32


def test_warns_pure_black(make_art):
    art = load_art(make_art(overrides={"idle": lambda p: solid(p, pixels={(5, 5): (0, 0, 0, 255)})}))
    assert art.warnings
    assert art.frames["idle"][5 * 64 + 5] == 0


def test_palette_order_deterministic(make_art):
    red, green = (220, 30, 30, 255), (30, 220, 30, 255)
    art = load_art(make_art(
        overrides={"idle": lambda p: solid(p, color=red), "blink": lambda p: solid(p, color=green)},
        extra={"gesture_1": lambda p: solid(p, color=(30, 30, 220, 255))}))
    assert art.palette[1] == red[:3]
    assert art.palette[2] == green[:3]
    assert art.palette[-1] == (30, 30, 220)
    assert "gesture_1" in art.frames


def test_unknown_frame_rejected(make_art):
    with pytest.raises(ArtError, match="smile"):
        load_art(make_art(extra={"smile": lambda p: solid(p)}))
