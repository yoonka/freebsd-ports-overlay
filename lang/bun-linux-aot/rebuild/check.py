"""Compare an extracted FreeBSD bun-webkit SDK to a Linux x64 executable."""
import mmap
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def facts(path):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        p = -1
        while (p := data.find(b"BUNAOTRT", p + 1)) >= 0:
            size, n, cpu, arch, os, form, checks, version = struct.unpack_from(
                "<IIQ4BI", data, p + 8)
            if size == 32 + 4*n and 1000 < n < 1500 and p + size <= len(data):
                return (version, cpu, arch, form, checks), os, struct.unpack_from(
                    f"<{n}I", data, p + 32)
    raise ValueError(f"No supported AOT runtime record in {path}")


def measure(inc):
    flags = ["-std=c++23", "-O1", "-DNDEBUG", "-fno-exceptions", "-fno-rtti",
             "-DHAVE_CONFIG_H", "-DBUILDING_JSCONLY__", "-DBUILDING_WITH_CMAKE",
             "-DUSE_MIMALLOC=1", "-DUSE_EXTERNAL_MIMALLOC=1", "-DPAS_BMALLOC=1",
             "-include", "cmakeconfig.h", "-include", "wtf/Platform.h",
             "-include", "wtf/Compiler.h", "-Wno-invalid-offsetof"]
    for folder in (inc, inc / "JavaScriptCore", inc / "bmalloc"):
        flags.extend(["-isystem", str(folder)])
    ir = subprocess.check_output(["clang++", *flags, "-S", "-emit-llvm",
                                  str(HERE / "layout.cpp"), "-o", "-"], text=True)
    line = next(s for s in ir.splitlines() if s.startswith("@layout ="))
    return [int(x) for x in re.findall(r"i32 (\d+)", line)]


def main(sdk, exe):
    key, platform, stock = facts(sdk / "lib/libJavaScriptCore.a")
    target, linux, wanted = facts(exe)
    if (key != target or platform != 8 or linux != 2 or key[2] != 1
            or len(stock) != len(wanted)):
        raise ValueError("Expected matched FreeBSD and Linux x64 runtime records")
    diff = [i for i, (a, b) in enumerate(zip(stock, wanted)) if a != b]
    if len(diff) != 9:
        raise ValueError(f"Unexpected differing facts {diff}")
    print(exe, "format", key[0], len(stock), "facts, differing indices", diff, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        inc = Path(tmp) / "include"
        shutil.copytree(sdk / "include", inc)
        before = measure(inc)
        subprocess.run(["patch", "-s", "-F", "0", "-p1", "-i", str(HERE / "layout.patch")],
                       cwd=inc / "JavaScriptCore", check=True)
        after = measure(inc)
    print("stock", before, "patched", after)
    if before != [stock[i] for i in diff] or after != [wanted[i] for i in diff]:
        raise ValueError("Layout mismatch")
    print("All nine measured fields match the target")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
