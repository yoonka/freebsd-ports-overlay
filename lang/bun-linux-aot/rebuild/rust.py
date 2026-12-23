"""Install the four FreeBSD components from the verified nightly manifest."""
import hashlib
from pathlib import Path
import subprocess
import tomllib

packages = tomllib.loads(Path("nightly.toml").read_text())["pkg"]
for name in ("rustc", "rust-std", "rust-src", "cargo"):
    target = "*" if name == "rust-src" else "x86_64-unknown-freebsd"
    record = packages[name]["target"][target]
    url = record["xz_url"]
    path = Path(url.split("/")[-1])
    if not path.exists():
        subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", path], check=True)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != record["xz_hash"]:
            raise ValueError(f"Checksum mismatch: {path}")
    subprocess.run(["tar", "xf", path], check=True)
    script = Path(path.name.removesuffix(".tar.xz")) / "install.sh"
    subprocess.run(["sh", script, "--disable-ldconfig",
                    f"--prefix={Path.cwd() / 'nightly'}"], check=True)
