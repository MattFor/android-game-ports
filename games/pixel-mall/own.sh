#!/usr/bin/env bash
# own.sh OUT: compile our own code: OUT/classes.dex. Needs ANDROID_HOME (platform android-36, build-tools 36.0.0) and JDK 17.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../../save-kit
jar=$ANDROID_HOME/platforms/android-36/android.jar
mkdir -p "$1"
out=$(cd "$1" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
javac -nowarn --release 11 -cp "$jar" -d . "$here"/java/port/*.java "$kit"/java/port/saves/*.java 2> >(grep -v '^warning\|^Note\|warnings\?$' >&2)
"$ANDROID_HOME/build-tools/36.0.0/d8" --release --min-api 26 --lib "$jar" --output "$out" port/*.class port/saves/*.class
