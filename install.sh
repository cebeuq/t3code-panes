#!/usr/bin/env bash
# Downloads the ready-made interface for your T3 Code version.
#   ./install.sh            for the installed app (macOS)
#   ./install.sh 0.1.17     for that version (Linux, or to pick one)
set -euo pipefail
REPO=cebeuq/t3code-panes
DIR=${T3CODE_PANES_DIR:-$HOME/.t3code-panes}

version=${1:-}
if [ -z "$version" ]; then
  for app in "/Applications/T3 Code.app" "/Applications/T3 Code (Beta).app" "$HOME/Applications/T3 Code.app"; do
    [ -f "$app/Contents/Info.plist" ] || continue
    version=$(/usr/bin/defaults read "$app/Contents/Info.plist" CFBundleShortVersionString)
    break
  done
fi
[ -n "$version" ] || { echo "T3 Code not found. Pass its version: ./install.sh 0.1.17"; exit 1; }

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
url="https://github.com/$REPO/releases/download/v$version/t3code-panes-$version.tar.gz"
echo "Downloading the interface for T3 Code $version"
curl -fL --progress-bar "$url" -o "$tmp/ui.tar.gz" || {
  echo "No ready-made build for $version yet. Build it yourself: ./build.sh $version"; exit 1; }
mkdir "$tmp/ui"; tar -xzf "$tmp/ui.tar.gz" -C "$tmp/ui"
"$(cd "$(dirname "$0")" && pwd)/lib/place.sh" "$tmp/ui" "$DIR/live"
