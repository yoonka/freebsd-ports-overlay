#!/usr/bin/env bash
# x86-64 NixOS: nix-shell -p curl unzip coreutils gnutar gzip --run 'bash aot-pair.sh'
# FreeBSD amd64: bash aot-pair.sh /path/to/bun-freebsd-x64-baseline/bun
set -euo pipefail
umask 077
os=$(uname -s)
out="$PWD/aot-$os.tar.gz"
if [[ -e $out ]]; then echo "Already exists: $out" >&2; exit 1; fi
work=$(mktemp -d)
echo "Working directory: $work"
case "$os/$(uname -m)" in
  Linux/x86_64)
    glibc=$(nix-build '<nixpkgs>' -A glibc --no-out-link)
    loader="$glibc/lib/ld-linux-x86-64.so.2"
    test -x "$loader"
    cd "$work"
    curl -fLsS https://github.com/oven-sh/bun/releases/download/bun-v1.5.0/bun-linux-x64-baseline.zip -o bun.zip
    echo '95e57eecbe15d4570b0353bad0e9eee33656c8a4e533aee867781adbe2da701d  bun.zip' | sha256sum -c -
    unzip -q bun.zip
    runner=("$loader" --library-path "$glibc/lib" "$work/bun-linux-x64-baseline/bun")
    ;;
  FreeBSD/amd64)
    runner=("$(realpath "${1:?supply the FreeBSD baseline Bun path}")")
    cd "$work"
    ;;
  *) echo "Requires x86-64 NixOS or FreeBSD amd64" >&2; exit 1 ;;
esac
mkdir "$os" home
run_bun() {
  env -i HOME="$work/home" PATH=/bin:/usr/bin LANG=C "${runner[@]}" "$@"
}
run_bun --revision | tee "$os/revision.txt"
grep -q '^1\.5\.0+9749a871' "$os/revision.txt"
cd "$os"
cat > minimal.js <<'JS'
console.log("pair", process.arch, 6 * 7);
JS
cat > exercise.js <<'JS'
const limit = Number(process.argv.at(-1));
const seen = new Map();
let caught = 0;
for (let i = 0; i < limit; i++) {
  try {
    if (i % 17 === 0) throw new Error("probe");
    seen.set(i % 31, i);
    if (i % 3 === 0) seen.delete(i % 31);
  } catch (e) {
    if (e.message !== "probe") throw e;
    caught++;
  }
}
console.log("exercise", caught, seen.size, [...seen.values()].reduce((a,b) => a+b, 0));
JS
for name in minimal exercise; do
  run_bun compile --no-compile-runtime "./$name.js" --outfile="./$name.aot"
  run_bun --aot-program-file "./$name.aot" 10000 | tee "$name.txt"
done
grep -qx 'pair x64 42' minimal.txt
grep -qx 'exercise 589 20 199666' exercise.txt
cd ..
tar -czf "$out" "$os"
echo "Return $out"
