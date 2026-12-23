"""Validate the runtime, remap member IDs and preserve the entire code range."""
import hashlib
import json
from pathlib import Path
import struct
import sys

from check import facts, tables


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


elf, kit, version = sys.argv[1:]
elf, kit = Path(elf), Path(kit)
abi = digest(repr((facts(elf), tables(elf)[0])).encode())
print("Runtime fingerprint", abi)
require(abi == "16fb3bb42cd49260b3063919ea6d275cf95b8ca33512140f87d34fa84489a483",
        "Runtime layout or binding tables changed")
b = bytearray(Path("original.graph").read_bytes())
control = (kit / "intcontrol.graph").read_bytes()
ids = json.loads(Path("ids.json").read_text())
base = 16384
require(b[base:base+32].hex() == "42554e414f5430316cd88c39b6674efb31865afb636c8a2af7bd9361e50d9d6f",
        "Unexpected Linux image identity")
require(control[base:base+8] == b"BUNAOT01" and
        b[base+72:base+76] == control[base+72:base+76] == struct.pack("<I", 6),
        "Expected format 6")
table = base + struct.unpack_from("<I", b, base+112+22*8)[0]
offset, count = struct.unpack_from("<II", b, table+68+61*8)
start, size = struct.unpack_from("<QQ", b, base+40)
start += base
require(b[table:table+4] == b"CYPD" and table+offset+count*4 < start
        and start+size <= len(b), "Invalid graph bounds")
raw = digest(b)
code = memoryview(b)[start:start+size]
before = digest(code)
for index in range(count):
    pos = table+offset+index*4
    value, = struct.unpack_from("<I", b, pos)
    local = ids[value & 0x3fffffff]
    require(value >> 30 in (0, 1) and local is not None, "Unsupported member")
    struct.pack_into("<I", b, pos, (value & 0xc0000000) | local)
b[base+8:base+32] = control[base+8:base+32]
require(digest(code) == before, "Compiled code changed")
result = (raw, count, size, digest(b))
print("Graph fingerprints, members and code size", result)
if version == "--inspect":
    sys.exit(0)
approved = {
    "2.1.357": ("a0df3a75b7376eb65b781cacb000c699171e1b234ee3441b9eb6413a1d219a13",
                273, 169374544,
                "2333b8e0f47dc58b3c31fd0263c48dd3f047cdd74895114738b6a50ce510aa7c"),
}
require(approved.get(version) == result, "Unreviewed version or graph")
with Path("trial.graph").open("xb") as out:
    out.write(b)
