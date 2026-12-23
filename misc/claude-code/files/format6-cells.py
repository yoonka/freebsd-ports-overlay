"""Read-only census for the two recorded format-6 amd64 builds.

Arguments: source executable, its raw .bun section, comparison executable,
optional new output file for a JSON list of destination IDs (null if absent).
The emitter's 40-byte Builtin records are located by the globalThis prefix.
Qualified names are a diagnostic, never a sufficient ABI check.
"""
from collections import Counter
from functools import lru_cache
import json
import mmap
from pathlib import Path
import struct
import sys

from check import facts


def require(condition):
    if not condition:
        raise ValueError("Unexpected format-6 data or unsupported build")


def catalog(path):
    key, platform, words = facts(path)
    require(key == (6, 31, 1, 0, 0) and len(words) == 1179)
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        start = data.find(b"$\0$&\0$'\0")
        pool = data[start:data.find(b"zunionstore\0", start) + 11].split(b"\0")
        base = data.find(bytes.fromhex("00000002021f02000000000000000000ffff"))
        require(start >= 0 and base >= 0)
        count = {2: 7879, 8: 7487}[platform]
        require(len(pool) == {2: 6912, 8: 6484}[platform])
        require(data[base+40*count:base+40*count+8] == bytes(8))

        @lru_cache(None)
        def path_of(i):
            require(0 <= i < count)
            offset = base + 40*i
            require(0 < data[offset+5] <= 31)
            holder, name = struct.unpack_from("<HH", data, offset+16)
            # Non-text names use an ordinal relative to the end of the pool.
            token = pool[name].decode() if name < len(pool) else f"#{name-len(pool)}"
            return (() if holder == 65535 else path_of(holder)) + (token,)

        result = [path_of(i) for i in range(count)]
        require(result[0] == ("globalThis",) and len(set(result)) == count)
        records = [struct.unpack_from("<6BHQ9H5B", data, base+40*i) for i in range(count)]
        return result, records


def tables(graph):
    # AOTImageFormat.h, AOTProgramTables.h and AOTOperationData.h at 6b9bb889.
    with graph.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as b:
        require(struct.unpack_from("<Q", b)[0] == len(b)-8)
        image = b.find(b"BUNAOT01")
        require(image == 16384 and struct.unpack_from("<I", b, image+72)[0] == 6)
        off, size = struct.unpack_from("<II", b, image+112+22*8)
        base = image + off
        require(base+size <= len(b) and b[base:base+4] == b"CYPD")

        def rows(index):
            pos, n = struct.unpack_from("<II", b, base+68+8*index)
            require(pos+4*n <= size)
            return struct.unpack_from(f"<{n}I", b, base+pos)

        keys, indexes, members = map(rows, (59, 60, 61))
        require(all(x >> 24 <= 3 for x in keys))
        require(all(x >> 30 != 3 for x in members))  # opened-name pairs need separate decoding
        cells = [x & 0xffffff for x in keys]
        return {"cells": cells, "eager": [cells[i] for i in indexes],
                "members": [x & 0x3fffffff for x in members]}


def main(source, graph, target, map_file=None):
    src, left = catalog(source)
    dst, right = catalog(target)
    lookup = {name: i for i, name in enumerate(dst)}
    print("catalog sizes", len(src), len(dst))
    pairs = [(i, lookup[path]) for i, path in enumerate(src) if path in lookup]
    require([j for i, j in pairs] == list(range(len(dst))))
    # Check the other index spaces for consistent one-to-one correspondence.
    # This does not compare the implementations behind those indexes.
    for field in (9, 11, 13, 15):
        links = {(left[i][field], right[j][field]) for i, j in pairs}
        require(len(links) == len({x for x, y in links}) == len({y for x, y in links}))
    for i, j in pairs:
        a, b = left[i], right[j]
        for field in (8, 10, 12):  # holder, inheritsFrom, sameObjectAs
            require((None if a[field] == 65535 else src[a[field]]) ==
                    (None if b[field] == 65535 else dst[b[field]]))
        require(a[:8] == b[:8] and a[16:] == b[16:])
        if a[14] != b[14]:
            print("member count", ".".join(src[i]), a[14], b[14])
    if map_file:
        with map_file.open("x") as out:
            json.dump([lookup.get(path) for path in src], out)
            out.write("\n")
    for label, ids in {"catalog": range(len(src)), **tables(graph)}.items():
        missing = {src[i] for i in ids if src[i] not in lookup}
        same = sum(lookup.get(src[i]) == i for i in set(ids))
        print(label, "rows", len(ids), "distinct IDs", len(set(ids)),
              "same ID", same, "missing paths", len(missing))
        if label in ("eager", "members"):
            require(not missing)
        roots = Counter(".".join(p[:2]) if p[0] == "globalThis" else p[0] for p in missing)
        for root, count in sorted(roots.items()):
            print(" ", root, count)
        if label == "cells":
            for i in sorted(set(ids)):
                if src[i] not in lookup:
                    print("  missing", i, ".".join(src[i]))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
