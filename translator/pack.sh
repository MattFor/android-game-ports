#!/usr/bin/env bash
# pack.sh WORK GAME_DIR TRANSLATOR: patch WORK/input.apk, a closed 32-bit game, and pack it with the translator that
# build.sh made in the folder TRANSLATOR: WORK/unsigned.apk.
# GAME_DIR has game.sh (SETTINGS of the translator) and patch.py, and where the game needs them assets.py, java/,
# stubs/ (the classes of the game that java/ calls) and jni/ (C code; needs ANDROID_NDK_HOME): own.sh compiles them.
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, Python 3, zip, and APKTOOL (the apktool jar).
# An assets.py that makes pictures also needs Pillow.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
game=$(cd "$2" && pwd)
translator=$(cd "$3" && pwd)
cd "$1"
# shellcheck source=/dev/null
. "$game/game.sh"
tools=$ANDROID_HOME/build-tools/36.0.0
apktool=(java -Xmx1500m -jar "${APKTOOL:?set APKTOOL to the apktool jar}")

rm -rf app out pictures.tsv
mkdir out
"${apktool[@]}" d -q -f -p framework -o app input.apk
for step in patch assets; do
    [[ ! -f $game/$step.py ]] || python3 -I "$here/port_run.py" app "$game/$step.py"
done

"$here/own.sh" "$game" out/own
if [[ -f out/own/libport.so ]]; then
    libs=(app/lib/armeabi*)
    cp out/own/libport.so "${libs[0]}/"
fi

"${apktool[@]}" b -q -p framework -o out/built.apk app
n=
while unzip -l out/built.apk "classes$n.dex" >/dev/null 2>&1; do n=$((${n:-1} + 1)); done
cp out/own/classes.dex "out/classes$n.dex"
(cd out && zip -q built.apk "classes$n.dex")

settings=()
# shellcheck disable=SC2153
for s in $SETTINGS; do settings+=(--set "$s"); done
ARM32ON64_NO_UPDATE_CHECK=1 "$translator/arm32on64-pack" --runtime "$translator/bundle" pack out/built.apk -o out/packed.apk "${settings[@]}"
"$tools/zipalign" -f -P 16 4 out/packed.apk unsigned.apk
