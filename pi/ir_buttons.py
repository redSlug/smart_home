#!/usr/bin/env python3
"""Teach the Pi your remote's buttons, then print which one you press.

Run pi/ir_setup.sh first. Then: python3 pi/ir_buttons.py
Learned buttons are saved in buttons.json. Ctrl+C quits.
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


def main():
    device = find_receiver()
    buttons = {}
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE) as f:
            buttons = json.load(f)

    while name := input("Name a button to learn (or just Enter to listen): ").strip():
        print(f"Press {name} once.")
        buttons[name] = read_signal(device)
        with open(SAVE_FILE, "w") as f:
            json.dump(buttons, f)
        print("Saved.")

    print("Listening. Press a button.")
    while True:
        signal = read_signal(device)
        found = [n for n, saved in buttons.items() if matches(signal, saved)]
        print(found[0] if found else "unknown button", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
