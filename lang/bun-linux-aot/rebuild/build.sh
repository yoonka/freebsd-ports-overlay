#!/bin/sh
# Run in an empty build directory on FreeBSD amd64. The port itself only
# installs the resulting archive. No root privileges or system Rust needed.
set -eu
here=$(realpath "$(dirname "$0")")
work=$(pwd -P)
case "$work" in *[[:space:]]*) echo "Choose a path without whitespace" >&2; exit 1;; esac
[ "$(uname -sm)" = "FreeBSD amd64" ] || exit 1
export GIT_SHA=9749a871ac9f4fec0bc51eea60116890314e5e37
wk=98ba5155977261a0fdb17431816ab17b7fff031b
export BUN_WEBKIT_PATH="$work/webkit"
export BUN_ICU_ROOT="$work/icu"
export BUN_TOOLCHAIN_RUST="$work/nightly"
export CARGO_HOME="$work/cargo"
export PATH="$work/bin:$work/bun-freebsd-x64-baseline:/usr/local/llvm23/bin:$BUN_TOOLCHAIN_RUST/bin:$PATH"
download() {
    if [ ! -f "$1" ]; then
        curl -fLsS --retry 3 "$3" -o "$1.part"
        mv "$1.part" "$1"
    fi
    if [ "$(sha256 -q "$1")" != "$2" ]; then
        echo "Checksum mismatch: $1" >&2
        exit 1
    fi
}
case "${1:-}" in
    --resume) test -f .prepared ;;
    ''|--configure-only)
        for dir in bun-src webkit sdk bin nightly icu bun-freebsd-x64-baseline; do
            if [ -e "$dir" ]; then
                echo "Use an empty directory or --resume after preparation" >&2
                exit 1
            fi
        done
        download bun.tgz ce826e8ecfd6fe93712f2e09050a361e2ce5cd82e91325f2892e6b201e5b3199 \
            "https://codeload.github.com/oven-sh/bun/tar.gz/$GIT_SHA"
        download bootstrap.zip 79aae822e0083712e1f8cf428d8691744df3c80df9a7458a6d9cfc4ce2f31325 \
            https://github.com/oven-sh/bun/releases/download/bun-v1.5.0/bun-freebsd-x64-baseline.zip
        download sdk.tgz 59e569b0253b42f51643a46766e90839993d18dd2487822132b066027eb5d6b7 \
            "https://github.com/oven-sh/WebKit/releases/download/autobuild-$wk/bun-webkit-freebsd-amd64.tar.gz"
        download nightly.toml 9a25616b512f9fb59ab756dafcc7fa9fcaf4bba475024609c4f17fca506d3820 \
            https://static.rust-lang.org/dist/2026-11-14/channel-rust-nightly.toml
        mkdir -p bin bun-src sdk icu/include icu/lib
        ln -s "$(command -v python3.12)" bin/python3
        tar xf bootstrap.zip
        tar xf bun.tgz -C bun-src --strip-components 1
        tar xf sdk.tgz -C sdk
        ln -s "$work/sdk/bun-webkit/include/unicode" icu/include/unicode
        for lib in "$work"/sdk/bun-webkit/lib/libicu*.a; do ln -s "$lib" icu/lib/; done
        git clone --filter=blob:none --sparse --depth 1 --branch "autobuild-$wk" \
            https://github.com/oven-sh/WebKit.git webkit
        test "$(git -C webkit rev-parse HEAD)" = "$wk"
        git -C webkit sparse-checkout set Source/JavaScriptCore Source/WTF Source/bmalloc Source/cmake Tools/Scripts
        patch -C -d bun-src -p1 -F 0 < "$here/bun-local.patch"
        patch -d bun-src -p1 -F 0 < "$here/bun-local.patch"
        sed -e 's@/Heap.h@/heap/Heap.h@g' -e 's@/AOTCodeSites.h@/aot/image/AOTCodeSites.h@g' \
            "$here/layout.patch" | patch -d webkit/Source/JavaScriptCore -p1 -F 0
        python3 "$here/rust.py"
        touch .prepared
        ;;
    *) echo "Usage: sh build.sh [--configure-only|--resume]" >&2; exit 1 ;;
esac
cd bun-src
if [ "${1:-}" = --configure-only ]; then
    exec bun scripts/build.ts --profile=release-local --baseline=on --lto=off --rust-lto=off --configure-only
fi
bun scripts/build.ts --profile=release-local --baseline=on --lto=off --rust-lto=off -j"${JOBS:-8}"
build/release/bun --revision
cd "$work"
python3 "$here/bundle.py" bun-src
sha256 bun-linux-aot-1.5.0-freebsd-amd64-r1.tar.gz
