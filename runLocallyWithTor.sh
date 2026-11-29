#!/usr/bin/env bash
# Runs the checker through a local Tor SOCKS proxy (localhost:9050).
# Requires tor to be installed and the script to be able to write /etc/tor/torrc.
set -euo pipefail
cd "$(dirname "$0")"

pip3 install -r requirements.txt

# Shorter circuit timeouts so that stuck Tor circuits are replaced quickly.
# Each line is appended only once, so repeated runs do not duplicate them.
TORRC=/etc/tor/torrc
touch "$TORRC"
for line in "CircuitBuildTimeout 10" "LearnCircuitBuildTimeout 0" "MaxCircuitDirtiness 10"; do
  grep -qxF "$line" "$TORRC" || echo "$line" >> "$TORRC"
done

tor &

# Wait (max ~60 s) until the SOCKS port accepts connections.
for _ in $(seq 1 60); do
  if (echo > /dev/tcp/127.0.0.1/9050) 2>/dev/null; then break; fi
  sleep 1
done

python3 runLocallyWithTor.py
