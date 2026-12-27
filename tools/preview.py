#!/usr/bin/env python3
"""Convert avatar/art.json and render one GIF per Muse state with the SDK's
make_gifs.py, using the host compiler from hostcc.py (works on Windows/MinGW).

    python tools/preview.py [out_dir] [--art ART_JSON]   (default: avatar/preview)

The art is avatar/local/art.json when it exists (personal, git-ignored), else
avatar/art.json. Its muse_pixel.c goes to a generated/ folder beside that art.json.

Needs $MUSE_SDK (set by tools/sdk.ps1 or tools/sdk.sh).
"""
import os
import pathlib
import subprocess
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import hostcc  # noqa: E402
import png2pixel  # noqa: E402


def default_art():
    local = ROOT / "avatar" / "local" / "art.json"
    return local if local.exists() else ROOT / "avatar" / "art.json"


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out_dir", nargs="?", default=str(ROOT / "avatar" / "preview"))
    ap.add_argument("--art", default=None, help="art.json (default: avatar/local/art.json, else avatar/art.json)")
    args = ap.parse_args()
    out = pathlib.Path(args.out_dir).resolve()
    art = pathlib.Path(args.art).resolve() if args.art else default_art()
    print(f"art: {art}")
    sdk = os.environ.get("MUSE_SDK")
    if not sdk or not (pathlib.Path(sdk) / "tools" / "muse" / "make_gifs.py").exists():
        sys.exit("MUSE_SDK is not set: run  . .\\tools\\sdk.ps1  (or source tools/sdk.sh) first")
    src = art.parent / "generated" / "muse_pixel.c"
    rc = png2pixel.main([str(art), "-o", str(src)])
    if rc:
        sys.exit(rc)

    sys.path.insert(0, str(pathlib.Path(sdk) / "tools" / "muse"))
    import make_gifs  # noqa: E402  (the SDK's own GIF renderer)

    cc = hostcc.host_cc()

    def run(args, **kw):
        if args and args[0] == "cc":   # make_gifs hard-codes "cc"
            args = cc + list(args[1:])
        return subprocess.run(args, **kw)

    make_gifs.subprocess = types.SimpleNamespace(run=run, check_call=subprocess.check_call,
                                                 CalledProcessError=subprocess.CalledProcessError)
    try:
        paths = make_gifs.render(str(src), str(out))
    except subprocess.CalledProcessError as e:
        sys.exit((e.stdout or "") + (e.stderr or "") + f"{src} doesn't build")
    for path, n in paths:
        print(f"{path}  ({n} frames)")


if __name__ == "__main__":
    main()
