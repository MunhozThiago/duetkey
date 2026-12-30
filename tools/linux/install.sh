#!/usr/bin/env bash
# DuetKey on Linux: Wi-Fi daemon + USB bridge for Hex dictation.
set -euo pipefail
sudo apt install -y python3-websocket wl-clipboard
sudo usermod -aG input "$USER"
echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/99-duetkey-uinput.rules
sudo udevadm control --reload-rules
sudo udevadm trigger /dev/uinput || true
mkdir -p ~/.local/bin ~/.config/systemd/user
cp "$(dirname "$0")/duetkey_wifi_daemon.py" ~/.local/bin/duetkey-wifi.py
cp "$(dirname "$0")/duetkey_usb_bridge.py" ~/.local/bin/duetkey-bridge.py
for svc in duetkey-wifi duetkey-bridge; do
  script=duetkey-wifi.py; [ "$svc" = duetkey-bridge ] && script=duetkey-bridge.py
  cat > ~/.config/systemd/user/$svc.service <<UNIT
[Unit]
Description=$svc
After=network-online.target graphical-session.target
[Service]
ExecStart=/usr/bin/python3 $HOME/.local/bin/$script
Restart=always
RestartSec=3
[Install]
WantedBy=default.target
UNIT
done
systemctl --user daemon-reload
systemctl --user enable --now duetkey-wifi duetkey-bridge
echo "Done. Log out and back in once so the input group applies."
