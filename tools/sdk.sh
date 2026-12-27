# shellcheck shell=bash
# Source this file: fetches the Muse Gadget SDK at the pinned commit into
# third_party/muse-gadget-sdk (once) and exports MUSE_SDK=<that>/esp32.
# Returns 1 if an existing checkout is at a different commit.
MUSE_SDK_COMMIT=8dc5508a6942bbadd88c2e8cd77f230300dc5678
_repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
_sdk_dir=$_repo_root/third_party/muse-gadget-sdk

if [ ! -d "$_sdk_dir/.git" ]; then
    mkdir -p "$_sdk_dir" &&
    git -C "$_sdk_dir" init -q &&
    git -C "$_sdk_dir" remote add origin https://github.com/facebookincubator/muse-gadget-sdk.git &&
    git -C "$_sdk_dir" fetch -q --depth 1 origin "$MUSE_SDK_COMMIT" &&
    git -C "$_sdk_dir" -c advice.detachedHead=false checkout -q FETCH_HEAD ||
        { echo "sdk.sh: could not fetch the SDK at $MUSE_SDK_COMMIT" >&2; return 1 2>/dev/null || exit 1; }
fi
_have=$(git -C "$_sdk_dir" rev-parse HEAD)
if [ "$_have" != "$MUSE_SDK_COMMIT" ]; then
    echo "sdk.sh: $_sdk_dir is at $_have, expected $MUSE_SDK_COMMIT" >&2
    return 1 2>/dev/null || exit 1
fi
# This repo's SDK patches (patches/*.patch), each applied once: one already in is left alone.
for _patch in "$_repo_root"/patches/*.patch; do
    [ -e "$_patch" ] || continue
    git -C "$_sdk_dir" apply --ignore-whitespace --reverse --check "$_patch" 2>/dev/null && continue
    git -C "$_sdk_dir" apply --ignore-whitespace "$_patch" ||
        { echo "sdk.sh: $(basename "$_patch") doesn't apply to $_sdk_dir" >&2; return 1 2>/dev/null || exit 1; }
    echo "sdk: applied $(basename "$_patch")"
done
export MUSE_SDK=$_sdk_dir/esp32
unset _repo_root _sdk_dir _have _patch
