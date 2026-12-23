"""Collect the pinned Bun tarball, modified WebKit sources and relink recipe."""
from pathlib import Path
import subprocess
import tarfile

root = Path("bun-linux-aot-1.5.0-r1-source")
recipe = Path(__file__).resolve().parent


def normalize(info):
    info.mtime = info.uid = info.gid = 0
    info.uname = info.gname = ""
    info.pax_headers = {}
    return info


def add(file, member):
    archive.add(file, str(root / member), recursive=False, filter=normalize)


with tarfile.open(str(root) + ".tar.gz", "x:gz", compresslevel=3) as archive:
    for file in ("bun.tgz", "nightly.toml"):
        add(Path(file).resolve(), file)
    for file in sorted(recipe.iterdir()):
        if file.suffix in (".py", ".cpp", ".c", ".patch", ".sh", ".md"):
            add(file, Path("rebuild") / file.name)
    files = subprocess.check_output(["git", "-C", "webkit", "ls-files", "-t", "-z"])
    for entry in files.split(b"\0"):
        if entry.startswith(b"H "):
            file = Path("webkit") / entry[2:].decode()
            add(file, file)
    # Include the source of the third-party native dependencies, without
    # Git metadata, build outputs, local credentials or package caches.
    for directory in ("boringssl", "highway", "lolhtml", "lsqpack", "lsquic", "rust-argon2"):
        vendor = Path("bun-src/vendor") / directory
        for file in sorted(vendor.rglob("*")):
            if ".git" not in file.parts and (file.is_file() or file.is_symlink()):
                add(file, Path("vendor") / file.relative_to(vendor.parent))
