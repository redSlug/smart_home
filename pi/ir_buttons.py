#!/usr/bin/env python3
"""Print which button was pressed on an LG AC remote.

Run pi/ir_setup.sh first. Then: python3 pi/ir_buttons.py
Button meanings are built in, from community reverse engineering of LG's
protocol (IRremoteESP8266, Arduino-IRremote, ESPHome). Signals that fail the
checksum are printed as ignored. Ctrl+C quits.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile


def find_receiver():
    for device in sorted(glob.glob("/dev/lirc*")):
        result = subprocess.run(
            ["ir-ctl", "-d", device, "--features"], capture_output=True, text=True
        )
        if "can receive" in result.stdout:
            return device
    sys.exit("No IR receiver found. Run pi/ir_setup.sh first.")


def parse(text):
    """Turn ir-ctl output into a list of pulse and space lengths."""
    text = re.sub(r"#.*", "", text)
    text = re.sub(r"(timeout|carrier)\s+\d+", "", text)
    return [int(n) for n in re.findall(r"\d+", text)]


def read_signal(device):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "signal")
        while True:
            subprocess.run(
                ["ir-ctl", "-d", device, f"--receive={path}", "--one-shot"], check=True
            )
            with open(path) as f:
                signal = parse(f.read())
            if len(signal) >= 10:  # skip stray blips
                return signal


MODES = {0x8: "cool", 0x9: "dry", 0xA: "fan", 0xB: "auto", 0xC: "heat"}
FANS = {0x0: "1", 0x9: "2", 0x2: "3", 0xA: "4", 0x4: "5", 0x5: "auto"}


# Third hex digit from the left, e.g. the A in 88A003C
TIMERS = {0x8: "timer on", 0x9: "timer off", 0xA: "sleep"}


def decode(signal):
    """Return the 28-bit LG code, or None if it isn't a valid one."""
    if len(signal) != 59 or not (2500 < signal[0] < 4000 and signal[1] > 8000):
        return None
    code = int("".join("1" if s > 1000 else "0" for s in signal[3::2]), 2)
    checksum = sum((code >> shift) & 0xF for shift in (4, 8, 12, 16)) + 16
    if code >> 20 != 0x88 or checksum & 0xF != code & 0xF:
        return None
    return code


def describe(code, last):
    """Name a press. Returns (name, settings to remember for next time)."""
    if code == 0x88C0051:
        return "power off", last
    kind = (code >> 16) & 0xF
    if kind == 0xB:
        return "clear", last
    if kind in TIMERS:
        return f"{TIMERS[kind]}, {(code >> 4) & 0xFFF} minutes", last
    # 4 showed up on this remote's temp down, meaning unknown
    if kind not in (0x0, 0x4):
        return "unknown command", last

    mode, temp, fan = (code >> 12) & 0xF, ((code >> 8) & 0xF) + 15, (code >> 4) & 0xF
    powered_on = mode < 0x8
    mode |= 0x8
    if powered_on:
        name = "power on"
    elif last is None:
        name = "settings"
    elif mode != last[0]:
        name = "energy saver or mode" if 0xE in (mode, last[0]) else "mode"
    elif temp != last[1]:
        name = "temp up" if temp > last[1] else "temp down"
    elif fan != last[2]:
        name = "fan speed"
    else:
        name = "same settings"
    detail = f"{MODES.get(mode, f'mode {mode:X}')}, {temp}C, fan {FANS.get(fan, '?')}"
    return f"{name} ({detail})", (mode, temp, fan)


def main():
    device = find_receiver()
    print("Listening. Press a button.", flush=True)
    last = None
    while True:
        signal = read_signal(device)
        code = decode(signal)
        if code is None:  # show it for debugging, but never act on it
            print(f"ignored ({len(signal)} values): {signal}", flush=True)
            continue
        name, last = describe(code, last)
        print(f"{name} | {code:07X}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
