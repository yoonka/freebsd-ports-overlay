"""Test a matched FreeBSD runtime with the two known NixOS fixtures."""
import hashlib
import os
from pathlib import Path
import resource
import runpy
import struct
import subprocess
import sys
import tarfile
import tempfile

DIGESTS = {
    "minimal": "3a0ca0570aca6414ca48239b1d947c11a3dca40a48fcc74fb8d0055ac3fcf040",
    "exercise": "2a4d975b1eed4f98b61e12f3f1a8930c4740afeae70c3ccc6597693d39218372",
}


def expected(n):
    seen = {}
    for i in range(n):
        if i % 17:
            seen[i % 31] = i
            if not i % 3:
                del seen[i % 31]
    return f"exercise {(n+16)//17} {len(seen)} {sum(seen.values())}\n".encode()


def main(bun, linux_bun, archive):
    facts = runpy.run_path(str(Path(__file__).with_name("check.py")))["facts"]
    key, platform, values = facts(Path(bun))
    other, linux, target = facts(Path(linux_bun))
    if (platform, linux, key[0], len(values)) != (8, 2, 8, 1196) or key != other or values != target:
        raise ValueError("Requires a FreeBSD runtime matching all Linux baseline facts")

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(archive) as inputs:
        def run(*args):
            return subprocess.check_output([bun, *args], cwd=tmp, timeout=30,
                                           env={"HOME": tmp, "PATH": "/bin:/usr/bin"})

        Path(tmp, "control.js").write_text('console.log(process.platform)')
        run("compile", "--no-compile-runtime", "./control.js", "--outfile=./control.aot")
        if run("--aot-program-file", "./control.aot") != b"freebsd\n":
            raise ValueError("Native control failed")
        native = Path(tmp, "control.aot").read_bytes()
        pos = 0x4000
        if native[pos:pos+8] != b"BUNAOT01" or struct.unpack_from("<I", native, pos+72)[0] != 8:
            raise ValueError("Expected a format-8 control")
        for name, digest in DIGESTS.items():
            data = inputs.extractfile(f"Linux/{name}.aot").read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Unknown input")
            # Only change runtime stamp/identity and the outer runtime description.
            result = bytearray(data)
            result[pos+8:pos+32] = native[pos+8:pos+32]
            result[-112:] = native[-112:]
            offset, size = struct.unpack_from("<QQ", data, pos+40)
            code = slice(pos+offset, pos+offset+size)
            if result[code] != data[code]:
                raise ValueError("Code changed")
            Path(tmp, "linux.aot").write_bytes(result)
            limits = [10000] if name == "minimal" else [
                0, 1, 16, 17, 18, 31, 32, 100, 10000, 100000, 1000000, 5000000]
            for n in limits:
                want = b"pair x64 42\n" if name == "minimal" else expected(n)
                if run("--aot-program-file", "./linux.aot", str(n)) != want:
                    raise ValueError(f"{name} failed at {n}")
            print(name, len(limits), "passed, code SHA256", hashlib.sha256(data[code]).hexdigest())


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3])
