#!/usr/bin/env bash
# own.sh OUT: compile our own code, OUT/classes.dex, and add the cup of the support button. Needs ANDROID_HOME (platform android-36,
# build-tools 36.0.0), JDK 17 and Python 3.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../../save-kit
jar=$ANDROID_HOME/platforms/android-36/android.jar
mkdir -p "$1"
out=$(cd "$1" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir stubs own
javac -nowarn --release 11 -cp "$jar" -d stubs "$here"/stubs/port/*.java
javac -nowarn --release 11 -cp "$jar:stubs" -d own "$here"/java/port/*.java "$kit"/java/port/saves/*.java 2> >(grep -v '^warning\|^Note\|warnings\?$' >&2)
python3 -I "$here/rename.py" "$here/stubs/names.txt" own
"$ANDROID_HOME/build-tools/36.0.0/d8" --release --min-api 26 --lib "$jar" --output "$out" own/port/*.class own/port/saves/*.class
cp "$here/../../translator/cup.png" "$out/"
