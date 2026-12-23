import mmap
import struct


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


def tables(path):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        marker = b"BUNAOTTB" + struct.pack("<I", 24)
        pos = data.find(marker)
        if pos < 0 or data.find(marker, pos + 1) >= 0:
            raise ValueError(f"{path}: expected one built-in table description")
        hashes = struct.unpack_from("<3I", data, pos + len(marker))
        # Diagnostic only. The sorted text pool also includes property names.
        first = b"$\0$&\0$'\0"
        start = data.find(first)
        end = data.find(b"zunionstore\0", start)
        if start < 0 or end < 0 or end - start > 500000:
            return hashes, None
        return hashes, data[start:end + len(b"zunionstore")].split(b"\0")
