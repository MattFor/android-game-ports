#!/usr/bin/env bash
# steps.sh WORK: patch WORK/input.apk, the genuine Tornado Gobobo 1.1, into WORK/unsigned.apk.
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, Python 3 with Pillow, zip and APKTOOL (jar, 3.0.3).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../../save-kit
cd "$1"
# shellcheck source=/dev/null
. "$here/game.sh"
bt=$ANDROID_HOME/build-tools/36.0.0
apktool=(java -Xmx2g -jar "${APKTOOL:?set APKTOOL to the apktool jar}")

rm -rf tree classes both.apk built.apk pictures.tsv
"$here/own.sh" classes
mv classes/classes.dex classes/classes2.dex
# our own code goes through apktool too: patch.py checks that it and the game fit together
cp input.apk both.apk
(cd classes && zip -q -X ../both.apk classes2.dex)
"${apktool[@]}" d -q -p framework -o tree both.apk
python3 -I "$here/patch.py" tree "$EDITION_VERSION" "$VERSION_CODE" "$kit"
python3 -I "$here/../../translator/port_run.py" tree "$here/art.py"
python3 -I "$here/../pixel-mall/check-api.py" tree "$ANDROID_HOME/platforms/android-36/android.jar"
rm -r tree/smali_classes2
"${apktool[@]}" b -q -p framework -o built.apk tree
(cd classes && zip -q -X ../built.apk classes2.dex)
"$bt/zipalign" -P 16 -f 4 built.apk unsigned.apk
