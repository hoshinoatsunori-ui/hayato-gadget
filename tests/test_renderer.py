import os
import pathlib
import subprocess

import pytest

from conftest import ROOT, solid
from hostcc import host_cc
from png2pixel import OPTIONAL, REQUIRED, emit_c, load_art

DT = 0.04
BOOT, IDLE, LISTENING, THINKING, SPEAKING, ERROR, OFF = range(7)
def _find_sdk():
    """$MUSE_SDK, else the checkouts tools/sdk.ps1 and tools/sdk.sh make."""
    if os.environ.get("MUSE_SDK"):
        return pathlib.Path(os.environ["MUSE_SDK"])
    candidates = []
    if os.environ.get("HAYATO_SDK_DIR"):
        candidates.append(pathlib.Path(os.environ["HAYATO_SDK_DIR"]) / "esp32")
    if os.environ.get("LOCALAPPDATA"):
        candidates.append(pathlib.Path(os.environ["LOCALAPPDATA"]) / "hayato-gadget" / "muse-gadget-sdk" / "esp32")
    candidates.append(ROOT / "third_party" / "muse-gadget-sdk" / "esp32")
    return next((c for c in candidates if (c / "components" / "muse" / "muse_pixel.h").exists()), candidates[-1])


SDK = _find_sdk()


def rgb565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


@pytest.fixture
def renderer(tmp_path):
    """compile(art) -> run(poses) -> [(frame_name, color)]"""
    if not (SDK / "components" / "muse" / "muse_pixel.h").exists():
        pytest.skip(f"SDK headers not found at {SDK} (source tools/sdk.sh)")

    def compile_art(art):
        names = REQUIRED + [n for n in OPTIONAL if n in art.frames]
        src = tmp_path / "muse_pixel.c"
        src.write_text(emit_c(art))
        exe = tmp_path / "probe"
        r = subprocess.run(host_cc() + ["-O2", "-Wall", "-Wextra", "-Werror", "-I", str(SDK / "components" / "muse"),
                            str(ROOT / "tests" / "c" / "probe.c"), str(src), "-lm", "-o", str(exe)],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr

        def run(poses):
            inp = "".join(f"{m} {t:.4f} {mt:.4f} {lv:.4f} {hp:.4f} {wk}\n" for m, t, mt, lv, hp, wk in poses)
            out = subprocess.run([str(exe)], input=inp, capture_output=True, text=True, check=True).stdout
            res = []
            for line in out.splitlines():
                f, c = line.split()
                res.append((names[int(f)], int(c)))
            return res
        return run
    return compile_art


def seq(mode, seconds, level=0.0, happy=0.0, working=0, t0=0.0, mode_t0=0.0, levels=None):
    n = int(round(seconds / DT))
    out = []
    for i in range(n):
        lv = levels(i) if levels else level
        out.append((mode, t0 + i * DT, mode_t0 + i * DT, lv, happy, working))
    return out


def test_compiles_clean(make_art, renderer):
    renderer(load_art(make_art()))


def test_idle_and_blink(make_art, renderer):
    res = renderer(load_art(make_art()))(seq(IDLE, 10.0))
    frames = [f for f, _ in res]
    assert "blink" in frames
    run = longest = 0
    for f in frames:
        run = run + 1 if f == "blink" else 0
        longest = max(longest, run)
    assert longest * DT <= 0.2 + 1e-6


def test_mouth_by_level(make_art, renderer):
    run = renderer(load_art(make_art()))
    for level, want in [(0.0, "idle"), (0.2, "mouth_mid"), (0.6, "mouth_open")]:
        # a voiced start so the silent-caption fallback stays off
        poses = seq(SPEAKING, 0.3, level=0.6) + seq(SPEAKING, 0.5, level=level, t0=0.3, mode_t0=0.3)
        assert run(poses)[-1][0] == want, level


def test_mouth_hysteresis(make_art, renderer):
    run = renderer(load_art(make_art()))
    poses = seq(SPEAKING, 0.5, level=0.31) + seq(SPEAKING, 3.0, t0=0.5, mode_t0=0.5,
                                                   levels=lambda i: 0.29 if i % 2 else 0.31)
    frames = [f for f, _ in run(poses)][int(0.5 / DT):]
    changes = sum(1 for a, b in zip(frames, frames[1:]) if a != b)
    assert changes / 3.0 <= 2


def test_silent_caption_mouth(make_art, renderer):
    frames = [f for f, _ in renderer(load_art(make_art()))(seq(SPEAKING, 2.0))]
    late = frames[int(0.5 / DT):]
    assert "mouth_mid" in late and "mouth_open" in late


def test_happy_overrides(make_art, renderer):
    run = renderer(load_art(make_art()))
    assert run(seq(IDLE, 0.2, happy=0.5))[-1][0] == "happy"
    assert run(seq(LISTENING, 0.2, happy=0.5))[-1][0] == "happy"


def test_boot_fades_in(make_art, renderer):
    run = renderer(load_art(make_art()))
    assert run([(BOOT, 0.0, 0.0, 0.0, 0.0, 0)])[-1][1] == 0
    assert run(seq(BOOT, 1.0))[-1][1] == rgb565(200, 100, 50)


def test_off_fades_out(make_art, renderer):
    run = renderer(load_art(make_art()))
    assert run(seq(OFF, 1.0))[-1][1] == 0


def test_no_gestures_ok(make_art, renderer):
    frames = [f for f, _ in renderer(load_art(make_art()))(seq(SPEAKING, 5.0))]
    assert not any(f.startswith("gesture") for f in frames)


def test_gestures_used(make_art, renderer):
    art = load_art(make_art(extra={"gesture_1": lambda p: solid(p, color=(10, 200, 10, 255))}))
    frames = [f for f, _ in renderer(art)(seq(SPEAKING, 6.0))]
    assert "gesture_1" in frames


def test_thinking_working_accent(make_art, renderer):
    renderer(load_art(make_art()))(seq(THINKING, 1.0, working=1))   # runs without error


def test_output_deterministic(make_art):
    art_json = make_art()
    assert emit_c(load_art(art_json)) == emit_c(load_art(art_json))
