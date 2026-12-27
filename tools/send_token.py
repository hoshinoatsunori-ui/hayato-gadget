#!/usr/bin/env python3
"""Send the SDK token in $HAYATO_SDK_TOKEN to a gadget's serial console (tools/send_token.ps1 runs this).

    python tools/send_token.py PORT
"""
import os, re, sys, time, serial
tok = os.environ.pop("HAYATO_SDK_TOKEN")
# The board's own check (main/identity.c, identity_sdk_token_valid): 48 characters,
# "mgst_", then letters, digits, "_" or "-", ending in one of AEIMQUYcgkosw048.
problems = []
if not tok.startswith("mgst_"): problems.append("it doesn't start with mgst_")
if len(tok) != 48: problems.append(f"it is {len(tok)} characters, not 48 (copied only part of it, or something extra?)")
if re.search(r"[^A-Za-z0-9_-]", tok[5:]): problems.append("it has characters other than letters, digits, _ and -")
if tok and tok[-1] not in "AEIMQUYcgkosw048": problems.append("its last character isn't one a token ends with")
if problems:
    print("not sent: " + "; ".join(problems)); sys.exit(2)
s = serial.Serial()
s.port, s.baudrate, s.timeout = sys.argv[1], 115200, 0.3
s.dtr = s.rts = False   # opening the port must not reset the board
try:
    s.open()
except serial.SerialException as e:
    print(f"could not open {sys.argv[1]}: {e} (is a monitor or another program using it?)"); sys.exit(3)
time.sleep(0.5)
s.reset_input_buffer()
s.write(b"\n>sdk_token=" + tok.encode() + b"\n")
end = time.time() + 15
buf = b""
while time.time() < end:
    buf += s.read(4096)
    if b"@sdk_token" in buf:
        time.sleep(0.3); buf += s.read(4096)
        break
s.close()
lines = buf.decode("utf-8", "replace").replace(tok, "mgst_***").splitlines()
line = next((l for l in lines if "@sdk_token" in l), "")
if line:
    print(line)
else:
    print("no answer from the board within 15 s; its last output:")
    for l in lines[-8:]: print("  " + l)
sys.exit(0 if "@sdk_token ok" in line else 1)
