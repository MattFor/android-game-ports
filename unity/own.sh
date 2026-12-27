#!/usr/bin/env bash
# own.sh GAME_DIR OUT: the files of a Unity port that are ours. It needs no file of the game, so the patcher app gets them from a build server.
# Our C# is the exception: only the libraries of the game can compile it. patcher/recipe keeps the result as GAME_DIR/Port.dll.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
game=$(cd "$1" && pwd)
translator=$(realpath "${WORK:-$here/../work}")/translator
out=$(cd "$2" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/game"
cp "$game/game.sh" "$tmp/game/"
cp -R "$here/java" "$tmp/game/"
"$here/../translator/own.sh" "$tmp/game" "$tmp/own"
cp "$tmp/own/classes.dex" "$game/Port.dll" "$out/"
mkdir "$out/translator"
cp -R "$translator"/bundle/{arm64-v8a,arm32-agent,notices,sysroot} "$translator/bootstrap.dex" "$out/translator/"
