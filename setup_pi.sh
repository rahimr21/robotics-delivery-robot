#!/bin/bash
# setup_pi.sh - sets up a freshly flashed Pi in one go. Run it on the Mac:
#     ./setup_pi.sh            (finds deliverypi.local)
#     ./setup_pi.sh 10.0.0.5   (or give the Pi's address)
#
# It copies our code to the Pi, installs the 3 packages we need, and makes the
# app start by itself every time the Pi powers on. It asks for the Pi's
# password once (for installing). Safe to run again; it just updates things.

set -e
HOST="${1:-deliverypi.local}"
SSH="ssh -o StrictHostKeyChecking=accept-new"
# Rahim's Mac logs in with this key; everyone else uses their normal key.
[ -f "$HOME/.ssh/id_ed25519_bc" ] && SSH="$SSH -i $HOME/.ssh/id_ed25519_bc -o IdentitiesOnly=yes"
cd "$(dirname "$0")"

echo "== copying code to $HOST"
rsync -az --delete --exclude __pycache__ -e "$SSH" pi/ "rahim@$HOST:~/delivery/"

echo "== letting in the team's laptops (keys/*.pub)"
cat keys/*.pub | $SSH "rahim@$HOST" 'mkdir -p ~/.ssh && touch ~/.ssh/authorized_keys &&
  while read -r k; do [ -n "$k" ] && { grep -qxF "$k" ~/.ssh/authorized_keys || echo "$k" >> ~/.ssh/authorized_keys; }; done'

echo "== installing packages and the start-on-boot service (asks for the Pi password)"
$SSH -t "rahim@$HOST" 'sudo bash -c "
  apt-get update -qq &&
  apt-get install -y -qq python3-flask python3-serial espeak-ng avrdude &&
  cp /home/rahim/delivery/delivery.service /etc/systemd/system/delivery.service &&
  systemctl daemon-reload &&
  systemctl enable delivery &&
  systemctl restart delivery
"'

echo "== done. Open http://$HOST:5000 on the laptop."
