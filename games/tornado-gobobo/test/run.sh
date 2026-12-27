#!/usr/bin/env bash
# run.sh: host checks of the frame clock, the touch areas and the ground. Needs ANDROID_HOME and JDK 17.
set -euo pipefail
r=$(dirname "$(dirname "$(realpath "$0")")")
jar=$ANDROID_HOME/platforms/android-36/android.jar
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
javac -nowarn -d "$t" -cp "$jar" "$r"/stubs/port/*.java "$r"/java/port/*.java "$r"/test/port/*.java
java -cp "$t:$jar" port.PortTest
