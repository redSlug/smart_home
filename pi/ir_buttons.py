#!/usr/bin/env python3
"""Teach the Pi your remote's buttons, then print which one you press.

Run pi/ir_setup.sh first. Then: python3 pi/ir_buttons.py
Learned buttons are saved in buttons.json. Ctrl+C quits.
Use --listen to skip learning, as the boot service does.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

SAVE_FILE = "buttons.json"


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


def matches(a, b):
    """Timings jitter between presses, so allow some slack."""
    return len(a) == len(b) and all(
        abs(x - y) <= max(250, 0.3 * y) for x, y in zip(a, b)
    )


MODES = {0x8: "cool", 0x9: "dry", 0xA: "fan", 0xB: "auto", 0xC: "heat"}
FANS = {0x0: "1", 0x9: "2", 0x2: "3", 0xA: "4", 0x4: "5", 0x5: "auto"}


def decode(signal):
    """Describe an LG AC signal (header, 28 bits, final pulse), or return None."""
    if len(signal) != 59 or not (2500 < signal[0] < 4000 and signal[1] > 8000):
        return None
    code = int("".join("1" if s > 1000 else "0" for s in signal[3::2]), 2)
    n = [(code >> shift) & 0xF for shift in range(24, -4, -4)]
    if code >> 20 != 0x88 or sum(n[:6]) & 0xF != n[6]:
        return None
    text = f"code {code:07X}"
    if n[3] >= 0x8:  # a settings message sent while the AC is on
        mode = MODES.get(n[3], f"unknown ({n[3]:X})")
        text += f": mode {mode}, {n[4] + 15}C, fan {FANS.get(n[5], 'unknown')}"
    return text


def guess(signal, last):
    """Name a press from what changed since the last settings message.

    Returns (name or None, settings to remember for next time).
    """
    text = decode(signal)
    if not text:
        return None, last
    code = int(text.split()[1].rstrip(":"), 16)
    mode, temp, fan = (code >> 12) & 0xF, (code >> 8) & 0xF, (code >> 4) & 0xF
    if code == 0x88C0051:
        return "power off", last
    if (code >> 16) & 0xF or mode > 0xC and mode != 0xE:
        return None, last  # some other kind of command
    if mode < 0x8:
        return "power on", (mode + 8, temp, fan)
    now = (mode, temp, fan)
    name = None
    if last and mode != last[0]:
        name = "energy saver or mode" if 0xE in (mode, last[0]) else "mode"
    elif last and temp != last[1]:
        name = "temp up" if temp > last[1] else "temp down"
    elif last and fan != last[2]:
        name = "fan speed"
    return name, now


def main():
    device = find_receiver()
    buttons = {}
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE) as f:
            buttons = json.load(f)

    learning = "--listen" not in sys.argv
    while learning and (
        name := input("Name a button to learn (or just Enter to listen): ").strip()
    ):
        print(f"Press {name} once.")
        buttons[name] = read_signal(device)
        with open(SAVE_FILE, "w") as f:
            json.dump(buttons, f)
        print("Saved.")

    print("Listening. Press a button.")
    last = None
    while True:
        signal = read_signal(device)
        found = [n for n, saved in buttons.items() if matches(signal, saved)]
        changed, last = guess(signal, last)
        name = changed or (found[0] if found else "unknown button")
        print(name, decode(signal) or "(could not decode)", sep=" | ", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
