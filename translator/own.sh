#!/usr/bin/env bash
# own.sh GAME_DIR OUT: compile our own code for a game in the translator: OUT/classes.dex and, for a game with jni/, OUT/libport.so.
# It needs no file of the game, so the patcher app gets the same code from a build server.
# Needs ANDROID_HOME (platform android-36, build-tools 36.0.0), JDK 17, and ANDROID_NDK_HOME for jni/.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
game=$(cd "$1" && pwd)
rm -rf "$2"
mkdir -p "$2"/{classes,stubs}
cd "$2"
JNI_LIBS=''
# shellcheck source=/dev/null
. "$game/game.sh"
tools=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar

# our own native code is 32-bit like the game: it is linked to the game's library and changes it when it loads
if [[ -d $game/jni ]]; then
    cc=$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi21-clang
    ndk=$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/arm-linux-androideabi/21
    for lib in $JNI_LIBS; do
        lib=lib${lib#-l}.so # a library of the game: its name is enough to link
        [[ -f $ndk/$lib ]] || "$cc" -shared -nostdlib "-Wl,-soname,$lib" -x c /dev/null -o "stubs/$lib"
    done
    # shellcheck disable=SC2086
    "$cc" -Os -Wall -Werror -mfloat-abi=softfp -fPIC -shared -Wl,-soname,libport.so "$game"/jni/*.c -Lstubs $JNI_LIBS -o libport.so
fi

# our own Java is compiled against the stubs, and only ours goes into the package
java8() {
    javac -nowarn -encoding UTF-8 -source 8 -target 8 -classpath "$jar:stubs" "$@" 2>javac.log || {
        cat javac.log >&2
        exit 1
    }
}
if [[ -d $game/stubs ]]; then
    mapfile -d '' stubs < <(find "$game/stubs" -name '*.java' -print0)
    java8 -d stubs "${stubs[@]}"
fi
own=("$here/java" "$here/../save-kit/java")
[[ ! -d $game/java ]] || own+=("$game/java")
mapfile -d '' sources < <(find "${own[@]}" -name '*.java' -print0 | sort -z)
java8 -d classes "${sources[@]}"
mapfile -d '' classes < <(find classes -name '*.class' -print0 | sort -z)
"$tools/d8" --release --min-api 26 --lib "$jar" --classpath stubs --output . "${classes[@]}"
