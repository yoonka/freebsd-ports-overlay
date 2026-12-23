# Rebuilding and relinking the FreeBSD amd64 runtime

This source distribution accompanies bun-linux-aot 1.5.0 r1. It includes
the original Bun source archive, the checked-out subset of WebKit used
by the build with the layout changes applied, native dependency sources
and the build scripts. The source for Bun is MIT licensed. See its
LICENSE.md, webkit/Source/JavaScriptCore/COPYING.LIB and the individual
source notices. The linked JavaScriptCore library can be modified and
the resulting executable relinked from source.

Bun revision 9749a871ac9f4fec0bc51eea60116890314e5e37 uses WebKit
98ba5155977261a0fdb17431816ab17b7fff031b. The December 2026 FreeBSD
changes are in layout.patch and bun-local.patch. The former reserves
space in Heap and enables faulting polls. The latter selects ICU, LLD,
static unwinding and compiler path remapping on FreeBSD.

Use FreeBSD 15.1 amd64, Git, curl, Python 3.12, LLVM 23.1 with LLD and
Node 24. The build downloads the pinned bootstrap, SDK and Rust tools
and resolves build dependencies. Run the following from the unpacked
source directory, as an ordinary user. Choose a path without spaces.

```sh
mkdir work
cd work
cp ../bun.tgz ../nightly.toml .
sh ../rebuild/build.sh --configure-only
cp -R ../webkit/Source/. webkit/Source/
# Make any additional changes to webkit/Source here.
JOBS=8 sh ../rebuild/build.sh --resume
./bun-src/build/release/bun --revision
```

The initial configuration uses the pinned Git checkout. The copy step
restores the included modified engine sources over it. No precompiled
JavaScriptCore archive is linked. The build uses ICU data from the SDK.
For another relink after changing sources, move the previous output
tarball out of the work directory before using --resume again.
