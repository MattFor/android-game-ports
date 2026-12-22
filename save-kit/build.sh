#!/usr/bin/env bash
# build.sh OUT_DIR: build save-kit.dex for a game whose code is already compiled, and test-app.apk, an app with the kit
# to try it on a phone (not signed). Needs ANDROID_HOME (platform android-36, build-tools 36.0.0) and JDK 17.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)
tools=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir kit app

javac --release 11 -Xlint:-options -cp "$jar" -d kit "$here"/java/port/saves/*.java
"$tools/d8" --release --min-api 26 --lib "$jar" --output . kit/port/saves/*.class
cp classes.dex "$out/save-kit.dex"

sed -e "/<!-- KIT -->/{r $here/manifest.xml" -e 'd}' "$here/test/app/AndroidManifest.xml" \
    | sed 's/PACKAGE/com.mattfor.savekittest/g' >AndroidManifest.xml
"$tools/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o app.apk
javac --release 11 -Xlint:-options -cp "$jar" -d app "$here/test/app/java/test/app/Main.java"
"$tools/d8" --release --min-api 26 --lib "$jar" --output app app/test/app/*.class
mv app/classes.dex classes2.dex
zip -q app.apk classes.dex classes2.dex
"$tools/zipalign" -f 4 app.apk "$out/test-app.apk"
