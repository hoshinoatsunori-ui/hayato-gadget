#!/usr/bin/env bash
# Build the Muse firmware for the M5StickS3 with this repo's overlay and avatar.
#   tools/build.sh [--cjk unifont|noto|none] [--stock-avatar]
# Needs ESP-IDF v6.0.3: set IDF_PATH (its export.sh is sourced here).
# The SDK token file (~/.config/muse-gadgets/sdkconfig.sdk_token, or
# MUSE_SDK_TOKEN_FRAGMENT) is added last when it exists; without it the image
# builds and the token can be sent over serial later (SDK README, Build).
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cjk=unifont stock=
while [ $# -gt 0 ]; do
    case $1 in
        --cjk) cjk=${2:?unifont|noto|none}; shift 2 ;;
        --stock-avatar) stock=1; shift ;;
        *) echo "usage: $0 [--cjk unifont|noto|none] [--stock-avatar]" >&2; exit 2 ;;
    esac
done
case $cjk in
    unifont) cjk_overlay=";devices/sdkconfig.muse-cjk" ;;
    noto) cjk_overlay=";devices/sdkconfig.muse-cjk-noto" ;;
    none) cjk_overlay= ;;
    *) echo "--cjk must be unifont, noto or none" >&2; exit 2 ;;
esac
: "${IDF_PATH:?set IDF_PATH to an ESP-IDF v6.0.3 checkout}"
# shellcheck source=tools/sdk.sh
source "$root/tools/sdk.sh"

avatar_dst=$MUSE_SDK/components/muse/avatar/muse_pixel.c
if [ -n "$stock" ]; then
    rm -f "$avatar_dst"
    tag=$cjk-stock
else
    python3 "$root/tools/png2pixel.py" "$root/avatar/art.json" -o "$root/avatar/generated/muse_pixel.c"
    mkdir -p "$(dirname "$avatar_dst")"
    # Only a changed avatar is copied: a new timestamp alone would recompile and relink it.
    cmp -s "$root/avatar/generated/muse_pixel.c" "$avatar_dst" || cp "$root/avatar/generated/muse_pixel.c" "$avatar_dst"
    tag=$cjk
fi

# After the avatar step: export.sh switches python3 to ESP-IDF's venv (no Pillow).
# shellcheck disable=SC1091
. "$IDF_PATH/export.sh" >/dev/null
token_file=${MUSE_SDK_TOKEN_FRAGMENT-$HOME/.config/muse-gadgets/sdkconfig.sdk_token}
token_overlay=
if [ -n "$token_file" ] && [ -f "$token_file" ]; then
    case $token_file in *";"*) echo "a ';' in $token_file would split SDKCONFIG_DEFAULTS" >&2; exit 1 ;; esac
    token_overlay=";$token_file"
fi
defaults="sdkconfig.defaults;devices/sdkconfig.muse;devices/sdkconfig.muse-m5stack-sticks3$cjk_overlay;$root/config/sdkconfig.hayato$token_overlay"
build=$root/third_party/build-sticks3-$tag
umask 077   # an image built with the token holds it
cd "$MUSE_SDK"
# A stale sdkconfig would keep old settings, but regenerating it rewrites sdkconfig.h and
# recompiles everything. So it is regenerated only when the overlays (their list or any
# file's contents) differ from the ones it was made from, kept as a hash beside it.
stamp=$(IFS=';'; for f in $defaults; do case $f in /*) p=$f ;; *) p=$MUSE_SDK/$f ;; esac
        printf '%s\n' "$f"; cat "$p"; printf '\n--\n'; done | sha256sum | cut -d' ' -f1)
stamp_file=$build/hayato-overlays.sha256
if [ -f "$build/sdkconfig" ] && [ "$(cat "$stamp_file" 2>/dev/null)" = "$stamp" ]; then
    echo "sdkconfig: overlays unchanged, kept (incremental build)"
else
    echo "sdkconfig: overlays changed, regenerated (full build)"
    rm -f "$build/sdkconfig" "$stamp_file"
fi
rc=0
idf.py -B "$build" -DIDF_TARGET=esp32s3 -DSDKCONFIG="$build/sdkconfig" \
    -DSDKCONFIG_DEFAULTS="$defaults" build > "$build.log" 2>&1 || rc=$?
grep -E "Custom avatar|ERROR|error:|Project build complete" "$build.log" || true
[ "$rc" -eq 0 ] || { echo "build failed (exit $rc): see $build.log" >&2; exit 1; }
printf '%s' "$stamp" > "$stamp_file"   # the overlays this sdkconfig came from

bin=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["app_bin"])' "$build/project_description.json")
size=$(stat -c %s "$build/$bin")
limit=$((0x3E0000))
printf 'app bin: %d / 0x3E0000 (%d%%)  %s\n' "$size" $((size * 100 / limit)) "$build/$bin"
grep -E '^CONFIG_MUSE_SMALL_FULL_REPLY|^# CONFIG_MUSE_SMALL_FULL_REPLY|^CONFIG_MUSE_CJK' "$build/sdkconfig" || true
[ "$size" -le "$limit" ] || { echo "app bin is larger than the app slot" >&2; exit 1; }
