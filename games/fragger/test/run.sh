#!/usr/bin/env bash
# run.sh: host check of the unpacked data and its links, with the archive of the save kit. Needs JDK 17.
set -euo pipefail
r=$(dirname "$(dirname "$(realpath "$0")")")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
javac -d "$t" "$r/java/port/Data.java" "$r/../../save-kit/java/port/saves/SaveArchive.java" "$r"/test/port/{,saves/}*.java
java -Djava.io.tmpdir="$t" -cp "$t" port.DataCheck
