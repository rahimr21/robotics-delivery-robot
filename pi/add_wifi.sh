#!/bin/bash
# add_wifi.sh - adds another Wi-Fi network (e.g. a teammate's hotspot) to the Pi.
# The Pi remembers every network added and joins whichever one is around.
# Run it ON the Pi (setup tells you how):   bash ~/delivery/add_wifi.sh
# You type the name and password here; they're stored only on the Pi.

read -r -p "Wi-Fi / hotspot name (exactly as it shows on the phone): " SSID
read -r -s -p "Password: " PASS
echo
sudo nmcli connection add type wifi con-name "$SSID" ssid "$SSID" \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PASS" connection.autoconnect yes \
  && echo "Saved. The Pi will join \"$SSID\" whenever it's nearby."
echo "Networks the Pi knows:"
nmcli -f NAME,TYPE connection show | grep -i wifi
