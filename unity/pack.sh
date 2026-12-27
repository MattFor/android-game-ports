#!/usr/bin/env bash
# pack.sh WORK GAME_DIR: patch WORK/input.apk, a closed 32-bit Unity game, and pack it with the translator: WORK/unsigned.apk.
# GAME_DIR has game.sh (SETTINGS of the translator, BUTTON_LOOK), patch.py and cs/, our C#: Patch.cs puts it into the game's libraries.
# Needs what translator/pack.sh needs, and also DOTNET_ROOT (the .NET SDK 10), DNLIB (dnlib.dll, version 4.5.0) and Pillow.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
game=$(cd "$2" && pwd)
translator=$(dirname "$(realpath "$1")")/translator
[[ -f $translator/bundle/bundle.json ]] || {
    echo "$(basename "$game") needs the translator: run \"build translator\" first" >&2
    exit 1
}
cd "$1"
BUTTON_LOOK=''
# shellcheck source=/dev/null
. "$game/game.sh"
export BUTTON_LOOK
tools=$ANDROID_HOME/build-tools/36.0.0
apktool=(java -Xmx1500m -jar "${APKTOOL:?set APKTOOL to the apktool jar}")
dotnet=${DOTNET_ROOT:?set DOTNET_ROOT to the .NET SDK}/dotnet
: "${DNLIB:?set DNLIB to dnlib.dll}"

rm -rf app out
mkdir -p out/cs out/java
"${apktool[@]}" d -q -f -p framework -o app input.apk
python3 -I "$here/run.py" app "$game/patch.py"

# our own C#: compiled against the game's libraries, then put into them
export DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1
managed=app/assets/bin/Data/Managed
mapfile -t found < <(printf '%s\n' "$DOTNET_ROOT"/packs/Microsoft.NETCore.App.Ref/*/ref/net* | sort -V)
net=${found[-1]}
mapfile -t found < <(printf '%s\n' "$DOTNET_ROOT"/sdk/*/Roslyn/bincore/csc.dll | sort -V)
compile() { # OUT REFS_DIR ARGS...
    local refs=() f
    for f in "$2"/*.dll; do refs+=("-r:$f"); done
    "$dotnet" "${found[-1]}" -nologo -noconfig -nostdlib -deterministic -optimize "-out:$1" "${refs[@]}" "${@:3}"
}
cp "$DNLIB" out/cs/dnlib.dll
compile out/cs/patch.dll "$net" -r:out/cs/dnlib.dll -nowarn:1701,1702 "$here/cs/Patch.cs"
printf '{"runtimeOptions":{"framework":{"name":"Microsoft.NETCore.App","version":"%s.0"}}}' "${net##*/net}" >out/cs/patch.runtimeconfig.json
"$dotnet" out/cs/patch.dll refs "$managed" out/cs/refs
python3 -I "$here/run.py" app --edition out/cs/Edition.cs
compile out/cs/Port.dll out/cs/refs -target:library -langversion:7.3 -nowarn:0436,1685,1701 ${BUTTON_LOOK:+-define:BUTTON} \
    out/cs/Edition.cs "$here"/cs/{Attributes,Port}.cs "$game"/cs/*.cs
"$dotnet" out/cs/patch.dll apply "$managed" out/cs/Port.dll
cp "$managed/Port.dll" out/

cp "$game/game.sh" "$here/java" -Rt out/java
"$here/../translator/own.sh" out/java out/own

"${apktool[@]}" b -q -p framework -o out/built.apk app
n=
while unzip -l out/built.apk "classes$n.dex" >/dev/null 2>&1; do n=$((${n:-1} + 1)); done
cp out/own/classes.dex "out/classes$n.dex"
(cd out && zip -q built.apk "classes$n.dex")

settings=()
# shellcheck disable=SC2153
for s in $SETTINGS; do settings+=(--set "$s"); done
ARM32ON64_NO_UPDATE_CHECK=1 "$translator/arm32on64-pack" --runtime "$translator/bundle" pack out/built.apk -o out/packed.apk "${settings[@]}"
"$tools/zipalign" -f -P 16 4 out/packed.apk unsigned.apk
