#!/usr/bin/env bash
# steps.sh WORK: patch and build WORK/input, the pinned Reforged source, and wrap it in an Android app: WORK/unsigned.apk.
# Needs Node.js 20, ImageMagick, zip, JDK 17 and ANDROID_HOME (platform android-36, build-tools 36.0.0).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
kit=$here/../../save-kit
cd "$1"
# shellcheck source=/dev/null
. "$here/game.sh"
tools=$ANDROID_HOME/build-tools/36.0.0
jar=$ANDROID_HOME/platforms/android-36/android.jar

patch -s -d input -p1 <"$here/patches/android.patch"
cd input
printf 'VITE_API_URL=\nVITE_GOOGLE_CLIENT_ID=\n' >.env.production.local
npm ci --ignore-scripts --no-audit --no-fund
ZF_ANDROID=1 GITHUB_SHA=$INPUT_COMMIT npm run build
if grep -rqE 'workers\.dev|accounts\.google\.com|googleusercontent' dist; then
    echo 'steps.sh: an online part is left in dist' >&2
    exit 1
fi

rm -rf ../apk
apk=$(realpath -m ../apk)
mkdir -p "$apk/assets/www" "$apk/classes" "$apk/res/drawable"
# .caf, .plist and .md files are leftovers of the art extraction; no code loads them
tar -C dist --exclude=./CNAME --exclude='*.caf' --exclude='*.plist' --exclude='*.md' -c . | tar -x -C "$apk/assets/www"
cp LICENSE "$apk/assets/"
cp -R "$here/android/res" "$apk/"
cp public/icons/icon-maskable-512.png "$apk/res/drawable/icon.png"
# the themed icon: the dark lines of the original icon as one colour
magick public/icons/icon-maskable-512.png \( +clone -alpha extract \) \
    \( -clone 0 -background white -alpha remove -colorspace Gray -negate -level '25%,75%' \) \
    -delete 0 -compose Multiply -composite "$apk/lines.png"
magick -size 512x512 xc:white "$apk/lines.png" -alpha off -compose CopyOpacity -composite "$apk/res/drawable/icon_lines.png"

sed -e "/<!-- KIT -->/{r $kit/manifest.xml" -e d -e '}' "$here/android/AndroidManifest.xml" \
    | sed 's/PACKAGE/com.playforge.zombiefarm2/g' >"$apk/AndroidManifest.xml"
"$tools/aapt2" compile --dir "$apk/res" -o "$apk/res.zip"
"$tools/aapt2" link -o "$apk/base.apk" -I "$jar" --manifest "$apk/AndroidManifest.xml" \
    -A "$apk/assets" --java "$apk/gen" --min-sdk-version 33 --target-sdk-version 36 \
    --version-code "$VERSION_CODE" --version-name "$EDITION_VERSION" "$apk/res.zip"
find "$here/android/java" "$kit/java" "$apk/gen" -name '*.java' >"$apk/sources.txt"
javac -nowarn -source 8 -target 8 -bootclasspath "$jar:$tools/core-lambda-stubs.jar" -d "$apk/classes" "@$apk/sources.txt"
(cd "$apk/classes" && zip -qr ../classes.zip .)
"$tools/d8" --release --min-api 33 --lib "$jar" --output "$apk" "$apk/classes.zip"
(cd "$apk" && zip -q base.apk classes.dex)
"$tools/zipalign" -f -P 16 4 "$apk/base.apk" ../unsigned.apk
