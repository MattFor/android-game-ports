#!/usr/bin/env bash
# steps.sh WORK: patch WORK/input.apk, the genuine Pixel Mall 2.2, into WORK/unsigned.apk.
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, Python 3, ImageMagick, zip and APKTOOL (jar, 3.0.3).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../../save-kit
cd "$1"
# shellcheck source=/dev/null
. "$here/game.sh"
bt=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar
apktool=(java -Xmx2g -jar "${APKTOOL:?set APKTOOL to the apktool jar}")

rm -rf tree classes built.apk
mkdir classes
"${apktool[@]}" d -q -p framework -o tree input.apk
python3 -I "$here/patch.py" tree "$EDITION_VERSION" "$VERSION_CODE" "$kit"
"$here/art.sh" tree
python3 -I "$here/check-api.py" tree/smali "$jar"
javac -nowarn --release 11 -cp "$jar" -d classes "$here"/java/port/*.java "$kit"/java/port/saves/*.java 2> >(grep -v '^warning\|^Note\|warnings\?$' >&2)
"$bt/d8" --release --min-api 26 --lib "$jar" --output classes classes/port/*.class classes/port/saves/*.class
"${apktool[@]}" b -q -p framework -o built.apk tree
mv classes/classes.dex classes/classes2.dex
(cd classes && zip -q -X ../built.apk classes2.dex)
"$bt/zipalign" -P 16 -f 4 built.apk unsigned.apk
