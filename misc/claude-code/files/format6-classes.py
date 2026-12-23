"""Read format-6 PropertiesOfHeirsData from the recorded Linux CLI graph."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

tools = runpy.run_path(str(Path(__file__).with_name("format6-cells.py")))
require = tools["require"]


def properties(b):
    require(b[16384:16392] == b"BUNAOT01" and struct.unpack_from("<I", b, 16456)[0] == 6)
    t, size = struct.unpack_from("<II", b, 16384+112+22*8)
    t += 16384
    require(t+size <= len(b))

    def word(x):
        require(0 <= x <= size-4)
        return struct.unpack_from("<I", b, t+x)[0]

    require(word(0) == 0x44505943)
    groups = (word(36)+31)//32*2
    offset, count = word(68+3*8), word(72+3*8)
    require(groups <= count and offset+count*4 <= size)
    for rank in range(groups, count):
        layout = word(offset+4*rank)
        flags = word(layout)
        # LayoutData::classData() steps over the optional prefixes.
        record = layout-56-4*((flags >> 28) & 1)-16*((flags >> 29) & 1)
        props = word(record+32)
        if props:
            require(props+8+word(props+4)*4 <= size)
            yield t+props, word(props) & 0x7fffffff


def main(linux, native, graph):
    catalog = tools["catalog"]
    names, rows = catalog(linux)
    paths, local = catalog(native)
    source = dict(zip(names, rows))
    ids = {}
    labels = {}
    for path, row in zip(paths, local):
        old = source[path][11]
        if old != 65535:
            require(ids.setdefault(old, row[11]) == row[11])
            labels.setdefault(old, ".".join(path))
    counts = Counter(i for _, i in properties(graph.read_bytes()))
    print(sum(counts.values()), "records,", len(counts), "distinct base classes")
    for i, n in counts.most_common():
        print(i, "->", ids.get(i), n, labels.get(i, "unmapped"))
    require(all(i in ids and ids[i] != 65535 for i in counts))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
