# Run on a factory M5StickS3 (UiFlow2, USB mode) once, before the first flash:
#   .venv\Scripts\mpremote.exe connect COMx run tools\sticks3_usb_serial.py
# Turns the ESP32-S3's USB serial/JTAG port back on so esptool can see it
# (from the Muse SDK's devices/README.md, StickS3 section). The REPL stops
# answering afterwards: unplug the USB cable and plug it back in, then use the
# new USB JTAG/serial COM port with tools\flash.ps1 -Backup.
import machine

m = machine.mem32
m[0x600C001C] = m[0x600C001C] | (1 << 10)                 # USB serial clock on
m[0x600C0024] = m[0x600C0024] & ~(1 << 10)                # and out of reset
m[0x60038018] = 0x4200                                    # its pads on
m[0x60008120] = (m[0x60008120] | (1 << 20)) & ~(1 << 19)  # give it the USB pins
