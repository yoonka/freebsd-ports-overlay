"""Pack the FreeBSD build and its notices with stable archive metadata."""
import gzip
import io
from pathlib import Path
import sys
import tarfile

name = "bun-linux-aot-1.5.0-freebsd-amd64-r1"
source = Path(sys.argv[1]).resolve()
work = source.parent
notices = bytearray(b"""Bun Linux AOT compatibility build for FreeBSD amd64
Modified JavaScriptCore and Bun build scripts, December 2026.
This executable statically links JavaScriptCore under the GNU Library GPL.
The release includes corresponding sources and instructions for rebuilding
and relinking with a modified JavaScriptCore. See LICENSE.md and the
bun-linux-aot-1.5.0-r1-source.tar.gz asset at
https://github.com/yoonka/freebsd-ports-overlay/releases/tag/bun-linux-aot-1.5.0-r1
""")
paths = [work / "webkit/Source/JavaScriptCore/COPYING.LIB",
         work / "webkit/Source/WTF/icu/LICENSE"]
for root in [source / "vendor", source / "src/node-fallbacks",
             source / "packages/bun-usockets", source / "packages/bun-uws",
             work / "cargo/registry/src"]:
    if not root.is_dir():
        raise SystemExit(f"Missing dependency directory: {root}")
    paths.extend(sorted(p for p in root.rglob("*") if p.is_file() and
                        not p.is_symlink() and p.name.upper().startswith(
                            ("LICENSE", "NOTICE", "COPYING", "LICENCE"))))
for path in paths:
    notices.extend(f"\n----- {path.relative_to(work)} -----\n".encode())
    notices.extend(path.read_bytes())
    notices.extend(b"\n")

with open(name + ".tar.gz", "xb") as out, gzip.GzipFile(
        filename="", mode="wb", fileobj=out, mtime=0, compresslevel=6) as gz:
    with tarfile.open(fileobj=gz, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
        for member, mode, data in [
            ("bun", 0o755, (source / "build/release/bun").read_bytes()),
            ("LICENSE.md", 0o644, (source / "LICENSE.md").read_bytes()),
            ("NOTICES.txt", 0o644, notices),
        ]:
            info = tarfile.TarInfo(name + "/" + member)
            info.mode = mode
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
