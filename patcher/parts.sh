#!/usr/bin/env bash
# parts.sh GAME_DIR OUT: the files of a port that are ours, built from source: compiled code, and the translator where the game needs it.
# The patcher app carries them. Needs what the build of the game needs, but no file of the game. WORK has the translator.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
game=$1
rm -rf "$2"
mkdir -p "$2"
out=$(cd "$2" && pwd)
if [[ -x $game/own.sh ]]; then
    exec "$game/own.sh" "$out"
fi
translator=$(realpath "${WORK:-$here/work}")/translator
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$here/translator/own.sh" "$game" "$tmp/own"
find "$tmp/own" -maxdepth 1 \( -name classes.dex -o -name libport.so \) -exec cp -t "$out" {} +
cp "$here/translator/cup.png" "$out/"
mkdir "$out/translator"
cp -R "$translator"/bundle/{arm64-v8a,arm32-agent,notices,sysroot} "$translator/bootstrap.dex" "$out/translator/"
