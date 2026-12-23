"""Print Bun 1.5 AOT image headers without executing the input files.

Layout and alignment checks from oven-sh/bun bun-v1.5.0
test/aot/cli/compiled-image.ts. This identifies candidates, not ABI compatibility.
"""
import mmap
import struct
import sys


def inspect(path):
    with open(path, "rb") as source, mmap.mmap(
        source.fileno(), 0, access=mmap.ACCESS_READ
    ) as data:
        at = -1
        found = False
        while (at := data.find(b"BUNAOT01", at + 1)) != -1:
            if at % 512 or at + 76 > len(data):
                continue
            size, offset, code = struct.unpack_from("<3Q", data, at + 32)
            if not 0 < offset < size <= len(data) - at:
                continue
            if size % 16384 or offset % 16384:
                continue
            version, = struct.unpack_from("<I", data, at + 72)
            print(path, hex(at), "format", version, "stamp", data[at+8:at+16].hex(),
                  "identity", data[at+16:at+32].hex(), "code bytes", code)
            found = True
        if not found:
            print(path, "no aligned BUNAOT01 image found")


if __name__ == "__main__":
    for path in sys.argv[1:]:
        inspect(path)
