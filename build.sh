#!/usr/bin/env bash
# Builds the interface from T3 Code's source plus patches/.
#   ./build.sh            the version these patches were made for
#   ./build.sh 0.1.18     another T3 Code version, if the patches still fit
# Needs git and Node 26 (https://nodejs.org).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")" && pwd)
DIR=${T3CODE_PANES_DIR:-$HOME/.t3code-panes}
version=${1:-$(cat "$ROOT/VERSION")}
SRC=$ROOT/.build/t3code-$version

command -v node >/dev/null || { echo "Install Node 26 first: https://nodejs.org"; exit 1; }
[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 26 ] || { echo "T3 Code needs Node 26, this is $(node -v)"; exit 1; }

if [ ! -d "$SRC" ]; then
  git clone --depth 1 --branch "v$version" https://github.com/pingdotgg/t3code.git "$SRC.part"
  if ! git -C "$SRC.part" -c user.name=t3code-panes -c user.email=t3code-panes@localhost am --3way "$ROOT"/patches/*.patch; then
    rm -rf "$SRC.part"
    echo "STOPPED: the patches do not fit T3 Code $version. Nothing changed."; exit 1
  fi
  mv "$SRC.part" "$SRC"
fi

cd "$SRC"
pnpm="npx --yes $(node -p 'require("./package.json").packageManager.split("+")[0]')"
$pnpm install --frozen-lockfile
(cd apps/web && APP_VERSION=$version T3CODE_WEB_SOURCEMAP=false $pnpm exec vp build)
"$ROOT/lib/place.sh" "$SRC/apps/web/dist" "$DIR/live"
