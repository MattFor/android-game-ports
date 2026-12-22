#!/usr/bin/env bash
# pack.sh WORK GAME_DIR TRANSLATOR: patch WORK/input.apk, a closed 32-bit game, and pack it with the translator that
# build.sh made in the folder TRANSLATOR: WORK/unsigned.apk.
# GAME_DIR has game.sh (SETTINGS of the translator) and patch.py, and where the game needs them assets.py, java/,
# stubs/ (the classes of the game that java/ calls) and jni/ (C code; needs ANDROID_NDK_HOME).
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, Python 3, zip, and APKTOOL (the apktool jar).
# The assets.py of Sky Gamblers also needs Pillow.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
game=$(cd "$2" && pwd)
translator=$(cd "$3" && pwd)
cd "$1"
# shellcheck source=/dev/null
. "$game/game.sh"
tools=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar
apktool=(java -Xmx1500m -jar "${APKTOOL:?set APKTOOL to the apktool jar}")

rm -rf app out
mkdir -p out/classes out/stubs out/dex
"${apktool[@]}" d -q -f -p framework -o app input.apk
for step in patch assets; do
    [[ ! -f $game/$step.py ]] || python3 -I "$here/port_run.py" app "$game/$step.py"
done

# our own native code is 32-bit like the game: it is linked to the game's library and changes it when it loads
if [[ -d $game/jni ]]; then
    libs=(app/lib/armeabi*)
    # shellcheck disable=SC2086
    "$ANDROID_NDK_HOME"/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi21-clang -Os -Wall -Werror \
        -mfloat-abi=softfp -fPIC -shared -Wl,-soname,libport.so "$game"/jni/*.c "-L${libs[0]}" $JNI_LIBS -o "${libs[0]}/libport.so"
fi

# our own Java is compiled against the stubs, and only ours goes into the package
java8() {
    javac -nowarn -encoding UTF-8 -source 8 -target 8 -classpath "$jar:out/stubs" "$@" 2>out/javac.log || {
        cat out/javac.log >&2
        exit 1
    }
}
if [[ -d $game/stubs ]]; then
    mapfile -d '' stubs < <(find "$game/stubs" -name '*.java' -print0)
    java8 -d out/stubs "${stubs[@]}"
fi
own=("$here/java" "$here/../save-kit/java")
[[ ! -d $game/java ]] || own+=("$game/java")
mapfile -d '' sources < <(find "${own[@]}" -name '*.java' -print0 | sort -z)
java8 -d out/classes "${sources[@]}"
mapfile -d '' classes < <(find out/classes -name '*.class' -print0 | sort -z)
"$tools/d8" --release --min-api 26 --lib "$jar" --classpath out/stubs --output out/dex "${classes[@]}"

"${apktool[@]}" b -q -p framework -o out/built.apk app
n=
while unzip -l out/built.apk "classes$n.dex" >/dev/null 2>&1; do n=$((${n:-1} + 1)); done
[[ -z $n ]] || mv out/dex/classes.dex "out/dex/classes$n.dex"
(cd out/dex && zip -q ../built.apk "classes$n.dex")

settings=()
# shellcheck disable=SC2153
for s in $SETTINGS; do settings+=(--set "$s"); done
ARM32ON64_NO_UPDATE_CHECK=1 "$translator/arm32on64-pack" --runtime "$translator/bundle" pack out/built.apk -o out/packed.apk "${settings[@]}"
"$tools/zipalign" -f -P 16 4 out/packed.apk unsigned.apk
