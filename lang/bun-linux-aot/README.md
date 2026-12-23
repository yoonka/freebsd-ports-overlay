# bun-linux-aot for FreeBSD amd64

This experimental port installs **`bun-linux-aot`**, a native FreeBSD
command-line runtime for testing programs compiled ahead of time by the
Linux x64 baseline build of Bun 1.5.0. It coexists with `bun` and `bunx`.
The Linux part of the name refers to the input program's layout. The
runtime uses FreeBSD system calls and requires no Linuxulator, VM, X11 or
GPU. It is neither an ELF emulator nor a drop-in loader for arbitrary AOT
files. The tests adapt runtime metadata on copies of two known inputs.

**Result:** both Linux test programs ran with their entire machine-code
ranges unchanged. The patched runtime matched all 1,196 JavaScriptCore
runtime facts. Its operating system identifier remained FreeBSD.

**Scope:** the experiment does not run Claude Code. The overlay's
[`misc/claude-code`](../../misc/claude-code/) still uses [`lang/bun`](../bun/).
The existing `lang/bun-linux` name belongs to a different port.

## Install the tested archive

The port fetches a native binary archive from the
[GitHub prerelease](https://github.com/yoonka/freebsd-ports-overlay/releases/tag/bun-linux-aot-1.5.0-r1)
and checks it against [distinfo](distinfo). The source build runs outside
the ports framework because it downloads dependencies. The release also
includes an unsigned FreeBSD package, checksums and a source archive
with [relinking instructions](rebuild/RELINK.md).

| Item | Value |
|---|---|
| Distfile | `bun-linux-aot-1.5.0-freebsd-amd64-r1.tar.gz` |
| Bytes | 75234337 |
| SHA-256 | `88d5dba2cae43116d61876db916ca2c6bf9ffda9aff65af4a692e5182b9c49e6` |
| Executable SHA-256 | `8125c9a41aee530c711419498854276c2d8026b2c2c47595e12662691b587c07` |
| Local build label | `1.5.0-canary.1+9749a871a` |
| Tested ABI | FreeBSD 15.1 amd64, baseline x64, requires FBSD_1.8 |

Set `PORT` to the absolute path of this port and `PORTSDIR` to the
base ports checkout. Use an empty writable distfile cache to exercise
the release download.

```sh
CACHE=$(mktemp -d)
make -C "$PORT" PORTSDIR="$PORTSDIR" DISTDIR="$CACHE" fetch checksum test
make -C "$PORT" PORTSDIR="$PORTSDIR" DISTDIR="$CACHE" stage check-plist stage-qa
```

For poudriere, use the registration from the [overlay README](../../README.md).

```sh
poudriere testport -j <jail> -p <base-tree> -z <set> -O <overlay> lang/bun-linux-aot
```

The installed command reports its own revision and platform:

```sh
bun-linux-aot --revision
bun-linux-aot -e 'console.log(process.platform, process.arch)'
```

The package installs LICENSE.md and NOTICES.txt under
`share/doc/bun-linux-aot`. It does not replace the system's standard Bun
or configure Claude Code. Local ports checks passed. No poudriere result
is claimed.

## Rebuild the bundle

Use a writable, empty directory outside the overlay on FreeBSD amd64.
Run as an ordinary user. The build executes upstream build tools and
fetches third-party dependencies. Use a clean environment with Git, curl,
Node.js 24, LLVM 23.1.x including LLD, Python 3.12 and the FreeBSD base
tools. The tested system had llvm23-lite 23.1.2_1, Node 24.22.3,
CMake 3.31.12 and Go 1.27.4. Bun's local WebKit build uses its direct
build graph. [Bun's tool discovery](https://github.com/oven-sh/bun/blob/9749a871ac9f4fec0bc51eea60116890314e5e37/scripts/build/tools.ts)
accepts the LLVM 23.1 series for a local build.

```sh
# PORT is the absolute path to this port.
R="$PORT/rebuild"
mkdir build-aot
cd build-aot
sh "$R/build.sh" --configure-only
JOBS=8 sh "$R/build.sh" --resume
```

A plain `sh "$R/build.sh"` performs both steps in a fresh directory.
`--resume` reuses a prepared tree. [build.sh](rebuild/build.sh) verifies
the archives, checks out WebKit, applies both patches, and runs Bun's
release-local build with baseline code generation and both LTO modes off.
The local label includes `canary.1` because Bun defaults to that label
outside its release pipeline. The source is pinned to the 1.5.0 revision.

| Input | Pin |
|---|---|
| [Bun](https://github.com/oven-sh/bun/commit/9749a871ac9f4fec0bc51eea60116890314e5e37) | `9749a871ac9f4fec0bc51eea60116890314e5e37` |
| [WebKit](https://github.com/oven-sh/WebKit/commit/98ba5155977261a0fdb17431816ab17b7fff031b) | `98ba5155977261a0fdb17431816ab17b7fff031b` |
| [Bootstrap Bun](https://github.com/oven-sh/bun/releases/tag/bun-v1.5.0) | `bun-freebsd-x64-baseline.zip` |
| [FreeBSD WebKit SDK](https://github.com/oven-sh/WebKit/releases/tag/autobuild-98ba5155977261a0fdb17431816ab17b7fff031b) | `bun-webkit-freebsd-amd64.tar.gz`, ICU 79.1 |
| [Rust nightly](https://static.rust-lang.org/dist/2026-11-14/channel-rust-nightly.toml) | 2026-11-14, rustc, rust-std, rust-src and cargo installed locally by [rust.py](rebuild/rust.py) |

The script exposes only the SDK's ICU headers and libraries. Mixing
unpatched JavaScriptCore objects or headers with the altered heap layout
can corrupt memory. Build all of JavaScriptCore and its consumers together.

[bun-local.patch](rebuild/bun-local.patch) enables the static ICU root
on FreeBSD, remaps compiler source paths, discovers ld.lld for the
native host and links libgcc_eh.a
for _Unwind_Backtrace and _Unwind_GetIP. Without these changes the build
missed unicode/utypes.h, passed an empty --ld-path to Clang, and acquired
an extra libgcc_s.so.1 dependency. Both final executables passed Bun's
post-link checks. The stripped executable uses libc, libthr, libm, libc++
and libcxxrt. The linker warned about address significance in crt1.o.

[bundle.py](rebuild/bundle.py) packages the stripped executable and
Bun's LICENSE.md and dependency notices with fixed archive metadata.
Keep the WebKit and Cargo directories beside bun-src. To pack a tested
existing tree, run `python3.12 "$R/bundle.py" "$BUN_SOURCE"` from a fresh
output directory. It refuses to overwrite an archive. Rebuilding the
program can change its build ID, compiler paths and bytes. This recipe
does not promise byte-identical compilations. For a different archive,
use a new rN suffix in both the Makefile and bundle.py, increment
PORTREVISION for the same version, run `make makesum` with that file in
DISTDIR, and update the checksums here. Do not overwrite a released file.

## Why the layout matters

The overlay extracted JavaScript from Claude Code 2.1.337 with unhare
and ran it with native Bun and compatibility shims. [Bun documents the
switch to AOT in 2.1.339](https://bun.com/blog/bun-v1.5). A .bun_aot
section or JavaScript chunk names alone do not identify a source bundle.

The standalone ELF .bun section contains the application graph, including
a page-aligned BUNAOT01 image in the AOT builds. A separate program file
adds a [128-byte trailer](https://github.com/oven-sh/bun/blob/bun-v1.5.0/src/standalone_graph/program_file.rs).
Its build ID, runtime identity and description are distinct from the
image's compiler stamp and identity. Stock FreeBSD Bun rejected the Linux
fixtures at the trailer check. With a local trailer, both Claude graphs
failed the inner build identity check. A FreeBSD graph extracted the same
way ran. Bun 1.5.0 also declined AOT cross-compilation, so the paired
programs were compiled on their respective operating systems.

The BUNAOTRT record has a [32-byte header](https://github.com/oven-sh/WebKit/blob/98ba5155977261a0fdb17431816ab17b7fff031b/Source/JavaScriptCore/aot/image/AOTRuntimeDescription.h)
and an ordered array of 32-bit facts. Linux has platform byte 2 and
FreeBSD 8. The public format-8 x64 baseline builds differed in nine facts.

| Fact | Stock FreeBSD | Linux and rebuilt FreeBSD |
|---|---:|---:|
| sizeOfLoopPoll | 0 | 7 |
| Heap cellSpace | 14624 | 14632 |
| VM async context flag | 39434 | 39442 |
| VM targetMachinePCAfterCatch | 112024 | 112032 |
| VM targetMachinePCForThrow | 112016 | 112024 |
| VM callFrameForCatch | 112008 | 112016 |
| VM AOT state | 38552 | 38560 |
| VM ordered hash table deleted value | 40040 | 40048 |
| VM ordered hash table sentinel | 40048 | 40056 |

These offsets occur directly in generated instructions. For example,
112024 identifies a catch address in one layout and a throw address in
the other. Changing only an identity on an unmatched runtime is unsafe.
An earlier fixture-specific experiment corrected 49 and 54 displacements
respectively. Some were relative to fields within AOT state. Blind integer
replacement could alter unrelated data, so this runtime leaves code alone.

[layout.patch](rebuild/layout.patch) changes two JavaScriptCore headers.
The Linux memory-footprint API adds a counter and flag inside Heap. Their
alignment consumes eight bytes. A reserved 64-bit field in the same place
on FreeBSD keeps its existing memory accounting and aligns all eight
offsets. The second hunk enables faulting loop polls on FreeBSD amd64.
The patch paths fit flattened SDK headers. The build script maps them to
`heap/Heap.h` and `aot/image/AOTCodeSites.h` in JavaScriptCore's source.

The Linux exercise uses `45 8b 9d 00 00 f0 ff`, a seven-byte load
from -1048576(%r13). When the VM protects the poll page, the
[fault handler](https://github.com/oven-sh/WebKit/blob/98ba5155977261a0fdb17431816ab17b7fff031b/Source/JavaScriptCore/aot/image/AOTFaultTable.cpp)
uses the saved registers and fault table to transfer control to a poll
stub. [poll.c](rebuild/poll.c) checks kernel signal delivery and resumption
alone. The worker test below exercises actual JSC interruption.

## Repeat the tests

From the build directory, with R as above, download the matching Linux
runtime for inspection. It is never launched on FreeBSD.

```sh
curl -fLsS https://github.com/oven-sh/bun/releases/download/bun-v1.5.0/bun-linux-x64-baseline.zip -o linux.zip
test "$(sha256 -q linux.zip)" = 95e57eecbe15d4570b0353bad0e9eee33656c8a4e533aee867781adbe2da701d || exit 1
tar xf linux.zip
linux="$PWD/bun-linux-x64-baseline/bun"
native="$PWD/bun-src/build/release/bun"
python3.12 "$R/aot-runtime.py" bun-freebsd-x64-baseline/bun "$linux" "$native"
python3.12 "$R/check.py" sdk/bun-webkit "$linux"
cc -O2 -Wall -Wextra -Werror "$R/poll.c" -o poll
./poll
"$native" build --compile --aot bun-src/test/aot/parallel/calls/worker-terminated-inside-loop-calls.ts --outfile ./loop
env BUN_JSC_crashIfInterpreterIsUsed=1 timeout -k 2 15 ./loop
```

The header probe measures all nine differing fields before and after
patching a temporary SDK copy. The poll test passed 1,000 protected and
1,000 readable loads. The [upstream worker test](https://github.com/oven-sh/bun/blob/bun-v1.5.0/test/aot/parallel/calls/worker-terminated-inside-loop-calls.ts)
entered and terminated an allocation-free, call-free loop three times
with the interpreter forbidden.

For the cross-OS test, copy [aot-pair.sh](rebuild/aot-pair.sh) to a
writable directory on x86-64 NixOS with a nixpkgs channel. It verifies
the Linux baseline ZIP and uses the Nix glibc loader to run it. The
script contains both JavaScript sources. It uses `bun compile
--no-compile-runtime` and checks both outputs before archiving them.

```sh
nix-shell -p curl unzip coreutils gnutar gzip --run 'bash aot-pair.sh'
```

Bring aot-Linux.tar.gz back to FreeBSD and run:

```sh
python3.12 "$R/test-runtime.py" "$native" "$linux" aot-Linux.tar.gz
```

[test-runtime.py](rebuild/test-runtime.py) checks both runtime records
and pins the original two inputs by SHA-256. It compiles a native control,
copies only its stamp and identity at image bytes 8 through 31 and its
last 112 trailer bytes, and checks that the code is unchanged. The Linux
build ID stays in the file. Never treat a matching fact table as authority
to run untrusted code. A new compile may produce a different file. If the
checker rejects it, compare the sources, tool versions, image layout and
disassembly before recording a new trusted fixture hash.

| Program | Code bytes | SHA-256 of unchanged Linux code |
|---|---:|---|
| minimal | 212992 | `5254761a89375d654b87fdbdb640f8a7103465618a277fad57432e9f315891cb` |
| exercise | 311296 | `da384bced291d193baf69d8277fbc0299d69e62eee3cce2c813610e5de86ed87` |

The minimal program printed `pair x64 42`. The exercise tested exceptions,
loops, Map mutation and iteration at 12 inputs from zero to 5,000,000.
The largest printed `exercise 294118 21 104999645`. Three complete runs
passed. The execution test leaves the Linux code layout, fault sites and
branch distances intact.

## Historical Claude Code comparison

The [image inspector](rebuild/aot-image.py) follows [Bun's own header
offsets](https://github.com/oven-sh/bun/blob/bun-v1.5.0/test/aot/cli/compiled-image.ts).
Run it with `python3.12 "$R/aot-image.py" <executable> ...` on package/claude
from the corresponding @anthropic-ai/claude-code-linux-x64 npm archives.
It reads the files without executing them.

| Linux input | Format | Code bytes | Facts | FreeBSD WebKit SDK | Public Bun pin |
|---|---:|---:|---:|---|---|
| Claude 2.1.337 | no aligned image detected | — | — | — | — |
| Claude 2.1.339 | 5 | 150022828 | 1170 | [21a350ed, amd64-aot](https://github.com/oven-sh/WebKit/releases/tag/autobuild-21a350edab3cbc4a789d6515e14213a408af6868) | [00240f80](https://github.com/oven-sh/bun/blob/00240f80dbd08e125059922dcba6d7c5fd06abd9/scripts/build/deps/webkit.ts) |
| Claude 2.1.356 | 6 | 169321952 | 1179 | [6b9bb889, amd64](https://github.com/oven-sh/WebKit/releases/tag/autobuild-6b9bb889bd65b790a1c2b4ca0bad8f9f58797d92) | [cce347f0](https://github.com/oven-sh/bun/blob/cce347f0b77c9cf255c149bbfd6fdeaa9a1095b2/scripts/build/deps/webkit.ts) |

For each older pair, run check.py with that SDK's extracted bun-webkit
directory and the corresponding Linux executable. The same two header
changes matched the nine differing values in each pair. Only format 8
was fully rebuilt and executed. The WebKit revision does not identify
Anthropic's Bun host revision, private Bun.ant bindings, builtin table
or runtime identity. These results establish neither compatibility with
the Claude CLI nor portability to aarch64 or other Bun versions. The
[upstream FreeBSD CLI request](https://github.com/anthropics/claude-code/issues/81704)
covers native distribution.

## Distribution

The archive, package and sources are release assets. Run
`python3.12 "$R/source.py"` from the prepared build directory to collect
the matching source archive. Keep the sources and patches with the
binary. See [Bun's license notes](https://github.com/oven-sh/bun/blob/bun-v1.5.0/LICENSE.md)
for JavaScriptCore relinking information. The sources include the modified
WebKit files and build scripts. No Claude executable, extracted Claude
application or proprietary Anthropic API implementation is included.
