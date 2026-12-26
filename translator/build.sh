#!/usr/bin/env bash
# build.sh WORK: build the translator from its pinned source: WORK/arm32on64-pack, WORK/bundle and WORK/bootstrap.dex.
# Needs git, make, gcc, Go, JDK 17, ANDROID_HOME (platform android-34, build-tools 36.0.0), and Docker for upstream's build steps.
# Upstream fetches its own NDK (r25c) and Dynarmic. guest-libs.sh builds the 32-bit system files of Android 6 from source.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
work=$(cd "$1" && pwd)
src=$work/arm32on64
commit=07003e007b944fb7538f285a48064e99887b08f2

[[ -d $src/.git ]] || git clone -q https://github.com/kanggu12/arm32on64 "$src"
git -C "$src" checkout -q -f "$commit"
git -C "$src" apply "$here"/patches/*.patch

if [[ ${NO_DOCKER:-} != 1 ]]; then
    docker info >/dev/null 2>&1 || {
        echo "build.sh: Docker does not run" >&2
        exit 1
    }
else
    # only for a throwaway sandbox: the same steps run in place and make links in /
    export PATH="$here/no-docker:$PATH"
    cache=$src/build/cache
    mkdir -p "$cache" /opt/boost
    # Boost: headers only, the version that upstream's container has
    if [[ ! -d $cache/boost_1_74_0/boost ]]; then
        [[ -f $cache/boost.tar.bz2 ]] || curl -fsSL -o "$cache/boost.tar.bz2" https://archives.boost.io/release/1.74.0/source/boost_1_74_0.tar.bz2
        echo "83bfc1507731a0906e387fc28b7ef5417d591429e51e788417fe9ff025e116b1  $cache/boost.tar.bz2" | sha256sum -c --quiet -
        tar -xjf "$cache/boost.tar.bz2" -C "$cache" boost_1_74_0/boost
    fi
    ln -sfn "$cache/boost_1_74_0" /opt/boost/include
fi

# an SDK without an NDK: upstream takes a newer one when it finds it, and that fails its symbol check. It fetches r25c.
unset ANDROID_NDK ANDROID_NDK_HOME ANDROID_NDK_ROOT ANDROID_SDK_ROOT
sdk=$work/sdk
mkdir -p "$sdk/build-tools"
ln -sfn "$ANDROID_HOME/platforms" "$sdk/platforms"
ln -sfn "$ANDROID_HOME/build-tools/36.0.0" "$sdk/build-tools/34.0.0" # upstream asks for that name
export ANDROID_HOME=$sdk

# the bootstrap.dex in upstream's repository is not used: this makes it from the Java source beside it
"$src/bootstrap/build.sh"
# upstream copies the 32-bit system files out of Google's emulator image: patches/no-system-image.patch removes that step
"$here/guest-libs.sh" "$work"
mkdir -p "$src/build/runtime/sysroot"
cp -R "$work/guest-libs"/{bin,lib,NOTICE.html.gz} "$src/build/runtime/sysroot/"
"$src/runtime/bundle.sh" arm64-v8a
(cd "$src" && CGO_ENABLED=0 GOFLAGS=-mod=readonly go build -trimpath -o "$work/arm32on64-pack" ./cmd/arm32on64)
rm -rf "$work/bundle"
cp -R "$src/build/runtime/bundle" "$work/bundle"
cp "$src/internal/bootstrap/bootstrap.dex" "$work/"
