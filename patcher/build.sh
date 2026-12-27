#!/usr/bin/env bash
# build.sh GAME OUT.apk: build the patcher app of a game, not signed. It needs no file of the game.
# GAME is a name in games/, or a folder of another repo with game.sh, own.sh and recipe/.
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, zip, and what parts.sh needs.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(dirname "$here")
dir=$1 out=$(realpath -m "$2")
[[ $dir == */* ]] || dir=$repo/games/$dir
dir=$(realpath "$dir")
game=$(basename "$dir") recipe=$dir/recipe
tools=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar
[[ -f $recipe/recipe.txt ]] || {
    echo "build.sh: $game has no recipe: run patcher/recipe" >&2
    exit 1
}
word() { sed -n "s/^$1\t//p" "$recipe/recipe.txt" | cut -f "$2"; }
[[ $(word sources 1) == "$("$here/sources.sh" "$dir")" ]] || {
    echo "build.sh: the recipe of $game is older than its sources: run patcher/recipe" >&2
    exit 1
}
[[ ${EDITION_VERSION:-$(word version 2)} == "$(word version 2)" ]] || {
    echo "build.sh: the recipe of $game is for version $(word version 2), not $EDITION_VERSION: run patcher/recipe" >&2
    exit 1
}
EDITION_VERSION=$(word version 2)
export EDITION_VERSION # own.sh writes it into the game
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{assets/parts,assets/licenses,classes,dex}

"$here/parts.sh" "$dir" "$tmp/parts"
grep -vxE 'original.txt' < <(ls "$recipe") | sed "s,^,$recipe/," | xargs -d '\n' cp -t "$tmp/assets"
{
    sed -n 's/^file\t[^\t]*\t[^\t]*\tpart\t\([^\t]*\).*/\1/p' "$recipe/recipe.txt"
    grep $'^file\t[^\t]*\t[^\t]*\tpicture\t' "$recipe/recipe.txt" | grep -o $'\tpart\t[^\t]*' | cut -f 3 || true
} | sort -u >"$tmp/used.txt"
(cd "$tmp/parts" && xargs -d '\n' cp --parents -t "$tmp/assets/parts") <"$tmp/used.txt"
cp "$repo/LICENSE" "$tmp/assets/licenses/android-game-ports.txt"
# apksig, Google's own code for signatures, comes from the build-tools
sed '/^ *Apache License$/,$!d;/^   limitations under the License\.$/q' "$tools/NOTICE.txt" >"$tmp/assets/licenses/apksig.txt"
(cd "$tmp/classes" && jar xf "$tools/lib/apksigner.jar" com/android/apksig)

IFS=. read -r major minor patch <<<"$(word version 2)"
sed -e "s/GAME_PACKAGE/$(word package 1)/; s/GAME_NAME/$(word game 1 | sed 's/[&\\/]/\\&/g; s/&/&amp;/g')/" "$here/AndroidManifest.xml" >"$tmp/AndroidManifest.xml"
"$tools/aapt2" compile --dir "$here/res" -o "$tmp/res.zip"
"$tools/aapt2" link -o "$tmp/app.apk" -I "$jar" --manifest "$tmp/AndroidManifest.xml" -A "$tmp/assets" \
    --rename-manifest-package "port.patcher.${game//-/}" --min-sdk-version 33 --target-sdk-version 36 \
    --version-code $((major * 10000 + minor * 100 + patch)) --version-name "$(word version 2)" "$tmp/res.zip"
javac -nowarn --release 11 -Xlint:-options -cp "$jar:$tmp/classes" -d "$tmp/classes" "$here"/java/port/patcher/*.java 2> >(grep -v '^Note\|^warning\|warnings\?$' >&2)
(cd "$tmp/classes" && zip -qr ../classes.zip .)
"$tools/d8" --release --min-api 33 --lib "$jar" --output "$tmp/dex" "$tmp/classes.zip"
(cd "$tmp/dex" && zip -q ../app.apk classes.dex)
python3 -I "$here/check.py" "$tmp/app.apk" "$recipe" "$tmp/parts"
mkdir -p "$(dirname "$out")"
"$tools/zipalign" -f -P 16 4 "$tmp/app.apk" "$out"
printf '%s\n' "$out"
