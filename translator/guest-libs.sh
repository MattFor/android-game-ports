#!/usr/bin/env bash
# guest-libs.sh WORK: build the seven 32-bit system files of Android 6.0 for the translator from the source of the Android
# Open Source Project: WORK/guest-libs/bin/linker, WORK/guest-libs/lib/*.so and their notices.
# The commits are those of the tag android-6.0.0_r1. Android's own makefiles and compilers do the work.
# Needs git, make and gcc on x86-64 Linux, about 400 MB, and a network for the first run. JOBS: how many compilers at once.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
work=$(cd "$1" && pwd)
src=$work/aosp out=$work/guest-libs

check() { (cd "$out" && sha256sum -c --quiet "$here/guest-libs.sha256"); }
if [[ -f $out/NOTICE.html.gz ]] && check 2>/dev/null; then exit 0; fi

# PATH COMMIT [PATTERN...]: one commit of a project of the platform, only the files that the patterns name
fetch() {
    local dir=$src/$1 commit=$2
    if [[ $(git -C "$dir" rev-parse -q --verify HEAD 2>/dev/null) != "$commit" ]]; then
        rm -rf "${dir:?}"
        git init -q "$dir"
        git -C "$dir" config remote.origin.url "https://android.googlesource.com/platform/$1"
        git -C "$dir" config remote.origin.promisor true
        git -C "$dir" config remote.origin.partialclonefilter blob:none
        if (($# > 2)); then
            git -C "$dir" config core.sparseCheckout true
            printf '%s\n' "${@:3}" >"$dir/.git/info/sparse-checkout"
        fi
        git -C "$dir" fetch -q --depth 1 --filter=blob:none origin "$commit"
        git -C "$dir" -c advice.detachedHead=false checkout -q "$commit"
    fi
    git -C "$dir" checkout -q -f "$commit"
}
fetch build 9715d11d18cf675fdea0de6990cb0586bb8e1d44 /core/ /target/ /tools/ /libs/ '!/tools/droiddoc/'
fetch bionic 420e371107c3309bbc9f3ffda8936371e9d3f57a '/*' '!/tests/' '!/benchmarks/' '!/libc/zoneinfo/'
fetch external/compiler-rt 80515f0342bc0364f6376c845f856a41a7c2e944 '/*' '!/test/'
fetch external/jemalloc 486fa41f4ace88a9d1b96831bc36cbd2cfa4957e
fetch external/libcxx 076df933eb2d98152218b874abfa91cba660bcbd '/*' '!/test/' '!/www/'
fetch external/libcxxabi b451069aab57ccfe64c0fc7a18cfc487862fe985 '/*' '!/test/' '!/www/'
fetch external/zlib a15adad27b1a33de2f4c788809ba97cff726cf58
fetch libnativehelper b7a25286026b49f0f7d95b25f2d32c4f47f498ef /include/
fetch system/core bb0c180e62703c2068a1b2c9f8ba6d634bf1553c /include/ /base/ /libbacktrace/ /libcutils/ /liblog/ /libutils/ /libziparchive/
fetch prebuilts/clang/linux-x86/host/3.6 d29c4e28c9d3d1d885ecd91c1e830944f1ce51e7 '/*' '!/lib/clang/*/lib/' '!/bin/llvm-*'
fetch prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9 a0cb3720e4047bade36f8cfac84ea94715313a89 '/*' '!*gdb*' '!/share/'
fetch prebuilts/misc 15744cf2bbd082c27b546e9046618dd92c3591b6 /linux-x86/relocation_packer/

cd "$src"
rm -rf out tools
mkdir -p device/guest out/host/linux-x86/bin tools
echo "PRODUCT_MAKEFILES := \$(LOCAL_DIR)/guest.mk" >device/guest/AndroidProducts.mk
printf '%s\n' 'PRODUCT_NAME := guest' 'PRODUCT_DEVICE := generic' 'PRODUCT_BRAND := Android' >device/guest/guest.mk
printf '%s\n' 'VERSIONS_CHECKED := 5' 'BUILD_EMULATOR := false' >out/versions_checked.mk # no Java here
ln -s "$(command -v cp)" out/host/linux-x86/bin/acp                                      # Android's own cp
# clang asks for the ncurses of its time, and only to see if it can write in colour
gcc -shared -fPIC -w -Wl,-soname,libtinfo.so.5 -o tools/libtinfo.so.5 -x c - <<<'
int setupterm(void *a, int b, int *c) { if (c) *c = -1; return -1; }
int tigetnum(void *a) { return -1; }
void *set_curterm(void *a) { return 0; }
int del_curterm(void *a) { return 0; }'
gcc -shared -Wl,-soname,libncurses.so.5 -o tools/libncurses.so.5 -x c /dev/null
# The makefiles link objects in the order that find lists them, which is another one on each disk: this has the order of
# Google's build machine for the files where it is known, so that the code has the addresses of the original
cat >tools/find <<EOF2
#!/bin/sh
$(command -v find) "\$@" | LC_ALL=C sort >"\$0.\$\$"
grep -Fxf "\$0.\$\$" '$here/guest-libs.order'
grep -vFxf '$here/guest-libs.order' "\$0.\$\$"
rm "\$0.\$\$"
EOF2
chmod +x tools/find

goals=(out/target/product/generic/system/bin/linker)
for lib in c c++ dl log m stdc++; do goals+=("out/target/product/generic/system/lib/lib$lib.so"); done
# PWD: a path that is the same everywhere for the debug data, whose hash is the build ID. A JDK of today has no tools.jar
env -i PATH="$src/tools:$PATH" HOME="$src/tools" LC_ALL=C LD_LIBRARY_PATH="$src/tools" OUT_DIR=out \
    TARGET_PRODUCT=guest TARGET_BUILD_VARIANT=userdebug TARGET_BUILD_TYPE=release \
    ONE_SHOT_MAKEFILE="bionic/Android.mk $(printf 'external/%s/Android.mk ' compiler-rt jemalloc libcxx libcxxabi zlib) $(printf 'system/core/%s/Android.mk ' base libbacktrace libcutils liblog libutils libziparchive)" \
    make -j"${JOBS:-$(nproc)}" -f build/core/main.mk PWD=/proc/self/cwd HOST_JDK_TOOLS_JAR= "${goals[@]}" >build.log 2>&1 || {
        tail -n 40 build.log >&2
        exit 1
    }

rm -rf "$out"
mkdir -p "$out"/{bin,lib}
cp "${goals[0]}" "$out/bin/"
cp "${goals[@]:1}" "$out/lib/"
check

# the licences of what is in the seven files. zlib and compiler-rt are linked too, but nothing of them stays in
notice() { printf '\n\n---- %s\n\n' "$1" && cat "$2"; }
{
    cat <<'EOF2'
System files of Android 6.0 for 32-bit ARM

linker, libc.so, libm.so, libdl.so, libstdc++.so, liblog.so and libc++.so are built from the source of the Android Open
Source Project, tag android-6.0.0_r1: https://android.googlesource.com. The source is not changed.

The build of the translator arm32on64 then changes two of the files. In linker and libc.so, errno has a different place in
the storage of a thread. In libc.so, ten functions for memory and strings go to the translator first, and the library
libarm32compat.so is loaded with it.

Each file also holds small parts of libgcc, the run-time library of GCC. Copyright (C) Free Software Foundation, Inc.,
GNU General Public License version 3 with the GCC Runtime Library Exception version 3.1, the last text below.

The texts below name the files that hold each part.
EOF2
    notice 'all seven files: bionic, the C library (its start code is in each library)' bionic/libc/NOTICE
    notice 'libm.so: bionic, the mathematical library' bionic/libm/NOTICE
    notice 'libdl.so: bionic, libdl' bionic/libdl/NOTICE
    notice 'libstdc++.so: bionic, libstdc++' bionic/libstdc++/NOTICE
    notice 'linker: bionic, the linker' bionic/linker/NOTICE
    notice 'libc.so: jemalloc' external/jemalloc/NOTICE
    notice 'libc++.so, linker: libc++' external/libcxx/LICENSE.TXT
    notice 'libc++.so, liblog.so, linker: libc++abi and its unwinder' external/libcxxabi/NOTICE
    notice 'liblog.so, linker: liblog' system/core/liblog/NOTICE
    notice 'linker: libutils, and libziparchive (Copyright (C) 2008-2014 The Android Open Source Project) under the same licence' system/core/libutils/NOTICE
    notice 'all seven files: libgcc, the exception to its licence' prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9/COPYING.RUNTIME
} >"$out/NOTICE.txt"
{
    echo '<!DOCTYPE html><meta charset="utf-8"><title>Notices of the Android 6.0 system files</title><pre>'
    sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g' "$out/NOTICE.txt"
    echo '</pre>'
} | gzip -9n >"$out/NOTICE.html.gz"
