"""Compare Bun x64 runtime records. Pass the two public Bun binaries first."""
import mmap
import struct
import sys


def runtime(path):
    with open(path, "rb") as source, mmap.mmap(
        source.fileno(), 0, access=mmap.ACCESS_READ
    ) as data:
        pos = data.find(b"BUNAOTHO" + struct.pack("<Q", 56))
        if pos < 0 or data[pos+56:pos+64] != b"BUNAOTRT":
            raise ValueError(f"{path}: unrecognized Bun host/runtime records")
        revision = data[pos+16:pos+56].decode("ascii")
        size, count = struct.unpack_from("<II", data, pos+64)
        if size != 32 + count * 4 or pos + 56 + size > len(data) or count < 4:
            raise ValueError(f"{path}: invalid runtime record size")
        cpu, arch, platform, form, checks, version = struct.unpack_from(
            "<Q4BI", data, pos + 72
        )
        facts = struct.unpack_from(f"<{count}I", data, pos + 88)
        print(path, revision, "format", version, "platform", platform, "facts", count)
        # The public x64 baseline ELF builds retain JSC's namesOfFacts array.
        # Each ASCIILiteral is a pointer and a length including the final NUL.
        names = []
        first = data.find(b"the schema of the intermediate representation (low word)")
        if first >= 0 and data[:4] == b"\x7fELF":
            base = 0x200000
            table = data.find(struct.pack("<Q", first + base))
            if 0 <= table <= len(data) - count * 16:
                for index in range(count):
                    address, length = struct.unpack_from("<QQ", data, table + index * 16)
                    start = address - base
                    if not (0 <= start and 1 < length <= 4096 and
                            start + length <= len(data) and data[start + length - 1] == 0):
                        names.clear()
                        break
                    names.append(data[start:start + length - 1].decode("ascii"))
        return (revision, version, cpu, arch, form, checks), facts, names


if __name__ == "__main__":
    reference = None
    for path in sys.argv[1:]:
        key, facts, names = runtime(path)
        if reference is None:
            reference = key, facts, names
        elif key == reference[0] and len(facts) == len(reference[1]):
            for index, (left, right) in enumerate(zip(reference[1], facts)):
                if left != right:
                    label = names[index] if names and names == reference[2] else ""
                    print(f"  fact {index} {label}: {left} -> {right}")
