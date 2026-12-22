#!/usr/bin/env bash
# run.sh: host checks of the layout maths and of check-api.py. Needs ANDROID_HOME and JDK 17.
set -euo pipefail
r=$(dirname "$(dirname "$(realpath "$0")")")
jar=$ANDROID_HOME/platforms/android-36/android.jar
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
javac -nowarn -d "$t" -cp "$jar" "$r"/java/port/*.java "$r"/test/port/*.java
java -cp "$t:$jar" port.PortTest
mkdir "$t/s"
cat >"$t/s/a.smali" <<'S'
invoke-virtual {v0}, Landroid/app/Activity;->finish()V
invoke-virtual {v0}, Landroid/app/Activity;->notThere()V
invoke-static {v0}, Ljunit/framework/Assert;->assertNotNull(Ljava/lang/Object;)V
invoke-static {v0}, Landroid/gone/Away;->go()V
S
out=$(python3 -I "$r/check-api.py" "$t/s" "$jar")
if ! grep -q '3 platform references, 2 missing' <<<"$out"; then
    echo "$out"
    exit 1
fi
echo "check-api ok"
