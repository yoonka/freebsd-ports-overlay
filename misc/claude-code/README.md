# Claude Code on native FreeBSD amd64

This experimental CLI port uses the compiled x86-64 program from Anthropic's
`@anthropic-ai/claude-code-linux-x64` 2.1.357 npm archive. It never runs the
Linux executable. No Linuxulator, GUI or GPU is required. To keep the
JavaScript version on stock Bun, select `misc/claude-code-legacy` 2.1.337.
Both install `bin/claude`, so install only one.

## Required local runtime kit

The overlay alone cannot build this port. The maintainer must supply
`claude-freebsd-f6-r1.tar` in the distfile cache before fetching. The
published lang/bun-linux-aot prerelease uses format 8 and cannot load this
format-6 image. The local runtime is derived from Bun cce347f0 and WebKit
6b9bb889 with FreeBSD layout fixes, cell and host-call translation,
class mappings and the CellSegmenter implementation from clawgod commit
f9d2dcde3d2977f9015c9a7002b427b8453e8536. The kit is a binary prerequisite.
This directory does not contain a source bootstrap for the modified runtime.

To repack an existing matching build, run these commands in an empty
directory outside the overlay. Examples use sh. Set PORT to the absolute
path of this port and BUILD to the format-6 build directory.

```sh
python3.12 "$PORT/files/runtime-kit.py" "$BUILD"
sha256 claude-freebsd-f6-r1.tar
grep claude-freebsd-f6-r1.tar "$PORT/distinfo"
```

The tar contains bun-int (the CLI runtime), bun-pristine (catalog reference),
intcontrol.graph (native build identity) and ids.json (reference ID map).
Only bun-int and the translated Claude graph are installed with the wrapper.
A rebuilt runtime may have a different identity. Review it as a new kit
and rerun the checks before updating either hash. Keep the kit, package
and extracted graphs private. Redistribution has not been reviewed.

## Build and validate

Copy the kit to the poudriere DISTFILES_CACHE root. The npm tarball can
be fetched normally or placed alongside it. Use the same ports tree and
overlay configuration as the other ports.

```sh
poudriere testport -j "$JAIL" -p "$TREE" -z "$SET" -O "$OVERLAY" misc/claude-code
```

Review stage-qa and check-plist. On a test system check `claude --version`,
`claude --help` and `claude mcp --help`. The installed launcher retains
HOME, credentials, terminal settings and PATH, appends the local bin
directory when missing, and selects bash for shell tools. It disables
self-update and separates the GC signal from the CLI's SIGUSR1 handler.
Use a disposable account for interactive testing. The experimental runtime
prints initialization diagnostics to stderr.

To exercise the build script without a ports tree, unpack both verified
distfiles in a fresh directory on FreeBSD amd64. Set PYTHON if needed.

```sh
tar xf claude-freebsd-f6-r1.tar
tar xf claude-code-linux-x64-2.1.357.tgz
sh "$PORT/files/integrated-upgrade.sh" "$PWD/package/claude" "$PWD/runtime" 2.1.357
ln -s "$PWD/runtime/bun-int" bun-int
python3.12 "$PORT/files/integrated-mock.py"
python3.12 "$PORT/files/integrated-model.py"
```

The latter tests require a writable scratch directory, loopback, a PTY,
bash and Git. They use synthetic responses and a fresh home. They cover
streaming, Read, Bash, Git and model picker navigation without signing in.

## Reviewing another release

1. Run `make find-new-version` to print the upstream version. Verify the npm
   archive against registry integrity metadata. Extract it and the trusted
   kit into fresh scratch space. Run the following from there.

   ```sh
   sh "$PORT/files/integrated-upgrade.sh" "$PWD/package/claude" "$PWD/runtime" --inspect
   ```

2. Inspect the reports. The script reads the ELF .bun section including
   its length, checks the runtime record and binding hashes, regenerates
   the member map and compares the observed class and direct-call pairs
   against classes.map and host.map. The host scanner uses offsets for
   these exact builds. Investigate layout changes before changing offsets.
   New mappings require review against the runtime implementation. The
   scanner is heuristic and 245 direct slots are unmapped. Passing it
   cannot establish compatibility on every code path.
3. Inspection computes a candidate in memory without writing or executing
   a translated graph. For 2.1.357 the converter remaps 273 member IDs,
   preserves flag bits, substitutes 24 bytes of native image identity and
   verifies all 169374544 compiled code bytes are unchanged. Review the
   printed input and output hashes, member count and code size. Add the
   reviewed tuple to files/translate.py, update DISTVERSION and run
   `make makesum` with the kit present. Check both distinfo entries.
4. Repeat the normal build in fresh scratch space. Only an approved tuple
   reaches the offline version and help checks. Run the mock and PTY tests,
   testport, then check authenticated use separately. Keep credentials and
   generated files outside the overlay.
