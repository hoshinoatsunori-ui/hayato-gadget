#!/usr/bin/env bash
# Convert avatar/art.json to avatar/generated/muse_pixel.c and render one GIF per
# Muse state with the SDK's make_gifs.py (no board needed).
#   tools/preview.sh [out_dir]          (default: avatar/preview)
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-$root/avatar/preview}
# shellcheck source=tools/sdk.sh
source "$root/tools/sdk.sh"
python3 "$root/tools/png2pixel.py" "$root/avatar/art.json" -o "$root/avatar/generated/muse_pixel.c"
(cd "$MUSE_SDK" && python3 tools/muse/make_gifs.py --src "$root/avatar/generated/muse_pixel.c" "$(realpath -m "$out")")
