"""Offline host-binding and x64 direct-call census for the recorded format-6 pair.

Usage: python3.12 -B format6-host.py 356 bun original.graph native.graph
The last graph is the optional direct-control.js build. No image is executed.
"""
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

cells = runpy.run_path(str(Path(__file__).with_name("format6-cells.py")))
require = cells["require"]


def host(path, linux):
    names, records = cells["catalog"](path)
    # BuiltinBindingSet, with a pointer and count for each span. These two
    # binaries place the arrays in rodata with different VA/file deltas.
    base, delta = (0x503cd0, 0x9ff000) if linux else (0x1d63d8, 0x200000)
    with path.open("rb") as f:
        f.seek(base)
        spans = struct.unpack("<11Q", f.read(88))
        counts = spans[1], spans[4], spans[6], spans[8], spans[10]
        require(counts == ((209,104,1559,435,385) if linux else (173,100,1315,435,385)))
        overloads = {}
        for name, row in zip(names, records):
            for j in range(row[16]):
                overloads[row[15]+j] = (name, j)
        tables = {}
        for index, stride, kind in [(0,32,"classes"), (3,8,"cached"), (5,32,"direct"),
                                    (7,40,"native"), (9,4,"numbers")]:
            f.seek(spans[index]-delta)
            table = {}
            prev = -1
            for _ in range(spans[index+1]):
                row = f.read(stride)
                key = struct.unpack_from("<H", row)[0]
                if key <= prev: raise ValueError((kind,key,prev,_))
                prev = key
                if kind == "classes":
                    # Class IDs are a separate numbering space.
                    table[key] = (bool(int.from_bytes(row[8:16],"little")),
                                  bool(int.from_bytes(row[16:24],"little")), row[24])
                    continue
                if kind in ("direct","cached"):
                    token = overloads[key]
                    value = row[16:26] if kind == "direct" else row[4:8]
                else:
                    token = names[key]
                    value = row[2:] if kind == "numbers" else row[16:20]+row[32:40]
                require(token not in table)
                table[token] = value
            tables[kind] = table
    return tables, dict(zip(names,records))


def sites(path, direct):
    graph = path.read_bytes()
    require(graph[16384:16392] == b"BUNAOT01" and struct.unpack_from("<I",graph,16456)[0] == 6)
    offset, size = struct.unpack_from("<QQ",graph,16424)
    code = graph[16384+offset:16384+offset+size]
    require(len(code) == size)
    # AOTStubsCallHost.cpp: load the instance table and then [rax+r10].
    pattern = bytes.fromhex("498b85b03200004a8b0410")
    stubs = [m.start() for m in re.finditer(pattern,code)]
    require(len(stubs) == 3 and stubs[1]-stubs[0] == 59 and stubs[2]-stubs[1] == 65)
    targets = {stubs[0], stubs[1], stubs[2]-52}
    require(code[stubs[2]-52:stubs[2]-48] == bytes.fromhex("554889e5"))
    # One register-shuffling tail thunk in Claude. Include calls to its entry.
    thunk = bytes.fromhex("4889fe4889c7e9")
    for m in re.finditer(thunk, code):
        if m.end()+4+struct.unpack_from("<i",code,m.end())[0] in targets:
            targets.add(m.start())
    tally = Counter()
    keys = list(direct)
    for m in re.finditer(rb"(?=\x41\xba..\x00\x00[\xe8\xe9])",code,re.S):
        i = m.start()
        immediate, rel = struct.unpack_from("<Ixi",code,i+2)
        if i+11+rel in targets:
            require(immediate % 32 == 8 and immediate//32 < len(keys))
            tally[immediate//32] += 1
    print(path, sum(tally.values()), "candidate sites,", len(tally), "slots")
    return tally


def main(source, native, graph, control=None):
    (left, x), (right, y) = host(source, True), host(native, False)
    for kind, a in left.items():
        b = right[kind]
        if kind == "classes":
            by_id = {row[11]: x[name][11] for name,row in y.items()}
            print(kind,len(a),len(b),"unresolved",[i for i in b if by_id.get(i) not in a], "different flags",[i for i in b if by_id.get(i) in a and a[by_id[i]] != b[i]])
            require(all(by_id.get(i) in a and a[by_id[i]] == b[i] for i in b))
            continue
        common = a.keys() & b.keys()
        differences = [k for k in common if a[k] != b[k]]
        print(kind, len(a), len(b), "shared",len(common),"descriptor differences",len(differences))
        require(not differences)
        for key in b.keys()-a.keys():
            print("public only",key)
    a,b = left["direct"], right["direct"]
    slots = {key:i for i,key in enumerate(b)}
    mapping = [slots.get(key) if b.get(key) == desc else None for key,desc in a.items()]
    require(len({n for n in mapping if n is not None}) == len(mapping)-mapping.count(None))
    print("unmapped direct slots",mapping.count(None))
    for i,n in sites(graph,a).most_common():
        require(mapping[i] is not None)
        print(i,"->",mapping[i],n,".".join(list(a)[i][0]))
    if control:
        found = {".".join(list(b)[i][0]) for i in sites(control,b)}
        print(sorted(found))
        require(found == {"%CompilerHelpers%.newResponseFromParts",
                          "globalThis.console.log","globalThis.Response.prototype.status"})


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
