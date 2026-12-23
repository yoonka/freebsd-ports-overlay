"""Package a local format-6 build with reproducible tar headers."""
from pathlib import Path
import sys
import tarfile

base = Path(sys.argv[1])
with tarfile.open("claude-freebsd-f6-r1.tar", "x", format=tarfile.USTAR_FORMAT) as out:
    for name in ("bun-int", "bun-pristine", "intcontrol.graph", "ids.json"):
        with (base / name).open("rb") as f:
            info = tarfile.TarInfo("runtime/" + name)
            info.size = (base / name).stat().st_size
            info.mode = 0o755 if name == "bun-int" else 0o644
            out.addfile(info, f)
