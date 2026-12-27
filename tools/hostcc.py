"""Pick the host C compiler for tests and previews.

$CC wins; otherwise the first of cc, gcc, clang on PATH. On Windows the MinGW
compatibility header (tools/compat/win_compat.h) is force-included so the SDK's
POSIX-flavoured host tools build unchanged.
"""
import os
import pathlib
import shlex
import shutil
import sys

COMPAT = pathlib.Path(__file__).resolve().parent / "compat" / "win_compat.h"


def host_cc():
    """Return the compiler command as a list: [compiler, *extra_flags]."""
    env = os.environ.get("CC")
    if env:
        cmd = shlex.split(env, posix=(os.name != "nt"))
    else:
        found = next((c for c in ("cc", "gcc", "clang") if shutil.which(c)), None)
        if not found:
            raise RuntimeError("no C compiler found: install gcc (Windows: winget install "
                               "BrechtSanders.WinLibs.POSIX.UCRT) or set CC")
        cmd = [found]
    if sys.platform == "win32":
        cmd += ["-include", str(COMPAT)]
    return cmd
