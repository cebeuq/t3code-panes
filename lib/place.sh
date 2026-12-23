#!/usr/bin/env bash
# place.sh <built folder> <live folder>: swaps in a build under a running app.
set -euo pipefail
from=$1; live=$2
[ -s "$from/index.html" ] || { echo "STOPPED: the build has no index.html. Nothing changed."; exit 1; }
mkdir -p "$live"
# The app reloads when index.html changes, so it goes last. Old files go after it.
rsync -a --exclude=/index.html "$from/" "$live/"
rsync -a "$from/index.html" "$live/index.html"
rsync -a --delete-after "$from/" "$live/"
cat <<EOF

Done: $live

First time only, in T3 Code:
  1. View > Use Custom Frontend... (Linux: tap Alt to show the menu)
  2. Paste $live and choose Trust and Use
  3. Settings > Labs > turn on Split Workspace
To go back: View > Restore Bundled Frontend
EOF
