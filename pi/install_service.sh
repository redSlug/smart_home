#!/usr/bin/env bash
# Start the button listener in the background now and on every boot.
# Usage (on the Pi, without sudo): ./pi/install_service.sh
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
UNIT="${UNIT:-/etc/systemd/system/ir-buttons.service}"

sudo tee "$UNIT" >/dev/null <<UNIT_FILE
[Unit]
Description=IR remote button listener

[Service]
User=$(id -un)
SupplementaryGroups=video
WorkingDirectory=$REPO
ExecStart=/usr/bin/python3 -u $REPO/pi/ir_buttons.py --listen
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT_FILE

sudo systemctl daemon-reload
sudo systemctl enable ir-buttons
sudo systemctl restart ir-buttons
echo "Running. Watch button presses with: journalctl -u ir-buttons -f"
