#!/usr/bin/env bash
# sources.sh GAME_DIR: one number for all sources of a port. A recipe keeps it, so that an old recipe is found.
# A game in another repo names its sources in game.sh: SOURCES, seen from GAME_DIR.
set -euo pipefail
export LC_ALL=C
SOURCES=''
# shellcheck source=/dev/null
. "$1/game.sh"
cd "$1"
read -ra more <<<"${SOURCES:-../../save-kit/java ../../save-kit/manifest.xml ../../translator}"
find . "${more[@]}" -type f ! -path './recipe/*' ! -path '*/test/*' ! -path '*/__pycache__/*' ! -path '*/no-docker/*' -print0 \
    | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-64
