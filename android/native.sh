#!/usr/bin/env bash
set -euo pipefail
work=$1
ndk="$ANDROID_HOME/ndk/28.2.13676358"
if [[ ! -x "$ndk/ndk-build" ]]; then
    sdkmanager "ndk;28.2.13676358" >/dev/null
fi
# The top-level commit pins the nested repositories via gitlinks.
ref=b6a06542a08ab274074513228b8cb59bb03411eb
git init -q "$work/jni"
cd "$work/jni"
git fetch -q --depth=1 https://github.com/heiher/hev-socks5-tunnel.git "$ref"
git checkout -q --detach "$ref"
git submodule update -q --init --recursive --depth 1
git submodule status --recursive
mkdir -p "$work/assets/licenses"
for project in . src/core third-part/{lwip,yaml,hev-task-system}; do
    license=$(find "$project" -maxdepth 1 -type f \( -iname 'license*' -o -iname 'copying*' \) | head -1)
    test -n "$license" || { echo "License missing in $project"; ls "$project"; exit 1; }
    cp "$license" "$work/assets/licenses/$(basename "$(realpath "$project")").txt"
done
cd "$work"
"$ndk/ndk-build" -j4 APP_MODULES=hev-socks5-tunnel APP_ABI="arm64-v8a x86_64" NDK_LIBS_OUT="$work/lib" >compile.log || { tail compile.log; exit 1; }
for abi in arm64-v8a x86_64; do test -s "lib/$abi/libhev-socks5-tunnel.so"; done
