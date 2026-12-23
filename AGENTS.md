# Maintaining this overlay

Instructions for anyone, human or agent, updating the ports in this
overlay. Poudriere ignores everything here that is not a
`<category>/<port>` directory or `Mk/`, so this file, `CLAUDE.md`,
`UIDs`, `GIDs` and `notes/` do not affect builds.

The usual request is "update the overlay ports to the latest upstream".
To do that, check every port in the table, update the ones that are
behind by following their section below, validate each with testport,
update their notes in `notes/` where they have any, and stop before
committing.

## Ground rules

- **Never commit, push or stage without asking.** Propose a commit
  message instead, one commit per port: `category/port: update to X.Y.Z`
  with a body saying what besides the version changed and why.
- The checkout belongs to the maintainer's user, not root. Run git as
  that user, and `chown` anything you create or edit as root back to it.
  `git status` must not show root-owned files, and there must be no
  `work/` directories.
- Never leave backups (`*.orig`, `*.bak`) inside the tree.
- Validate with `poudriere testport`, not `bulk`. Only testport runs
  stage-qa and check-plist, and check-plist is what notices upstream
  adding or dropping a file. A stale pkg-plist passes `bulk` silently.
- Read the stage-qa section of the testport log even when testport
  succeeds: poudriere does not fail the build on its errors (an
  undeclared shared library went unnoticed this way).
- Don't add ports to pkglists or change saved options as part of an
  update unless asked.
- Review notes (written for FreeBSD Bugzilla submissions) are in
  `notes/`, as `<category>-<port>.txt` and sometimes further
  `<category>-<port>-*.txt` files. Not every port has them; a port
  without notes needs none for an update. When a port that has notes
  changes, update them.

## Ports

| Port | Upstream | How it is built |
|---|---|---|
| databases/oxigraph | github.com/oxigraph/oxigraph | cargo, 3 git submodules via GH_TUPLE |
| lang/bun | github.com/oven-sh/bun releases | official FreeBSD binaries, no build |
| lang/bun-linux-aot | pinned Bun and WebKit sources | experimental native amd64 runtime, GitHub Release asset, see its README |
| mail/feather | github.com/yoonka/feather | mix release; Hex deps vendored in a fetch hook |
| misc/claude-code | npm Linux x64 and a local format-6 runtime kit | Native amd64 AOT, follow misc/claude-code/README.md |
| misc/claude-code-legacy | npm @anthropic-ai/claude-code-linux-x64 | JS unpacked from the Linux binary, run on lang/bun; stays at 2.1.337, the last release with JS |
| security/zitadel | github.com/zitadel/zitadel | Go + pnpm/Angular console; buf and pnpm caches in fetch hooks |
| net/livekit-server | github.com/livekit/livekit | Go modules, CGO off |
| multimedia/livekit-ingress | github.com/livekit/ingress | Go modules + CGO GStreamer |
| multimedia/livekit-egress | github.com/livekit/egress | Go modules + CGO GStreamer, optional Chromium |
| devel/orca-ide | github.com/stablyai/orca releases | server JS and browser client from the Linux .deb on www/node24; node-pty, @parcel/watcher, the C helpers and orca-terminal-host (cargo) built here |
| devel/orca-server | github.com/stablyai/orca releases | server JS from the server-only Linux tarball on www/node24; node-pty, @parcel/watcher, the C helpers and orca-terminal-host (cargo) built here |
| sysutils/knotify | github.com/yoonka/beamports releases, `knotify/` | cargo |
| databases/duckport | github.com/yoonka/beamports releases, `duckport/` | cargo; DuckDB from the duckdb crate's bundled source |
| databases/oxiport | github.com/yoonka/beamports releases, `oxiport/` | cargo with libclang; a patch to the vendored oxigraph crate |
| databases/tantiport | github.com/yoonka/beamports releases, `tantiport/` | cargo |
| devel/beamports | github.com/yoonka/beamports releases, `beamports/` | cargo, no crates besides the in-tree protocol crate |
| www/tusd | github.com/tus/tusd releases | Go modules, CGO off; replaces the base tree's port of the same name |
| multimedia/jellyfin | the base tree's multimedia/jellyfin | temporary copy with one fix, see below; not updated here |

Not ported yet: livekit/rust-sdks (its liblivekit_ffi needs Google's
libwebrtc, which has no FreeBSD build).

Find the latest release of a GitHub project with
`fetch -qo - https://api.github.com/repos/OWNER/REPO/releases?per_page=5 | jq -r '.[].tag_name'`.
Use releases, not raw tags, because repos carry stray tags (feather has
a `v1.82` that is not a release). For claude-code check
`https://downloads.claude.ai/claude-code-releases/latest`.

## Building and testing

The overlay is used as a poudriere overlay: it is registered as a ports
tree (method null) and passed to builds with `-O`. Where the build host
keeps its trees, jails and sets, and the exact commands, is in the
maintainer's local notes, not in this repository; don't add host
details here.

```sh
# test one port (repeat per port)
poudriere testport -j <jail> -p <base tree> -z <set> -O <this overlay> [-O <other overlays>] <category/port>
```

- Pass every overlay the set is normally built with, in every bulk.
  Without them the repository sanity check deletes the overlay packages
  as stale. Ports here must not depend on ports from any other overlay.
- Poudriere cannot run two builds of the same jail and set at once. When
  several testports run in parallel (for example from several agents),
  serialise them with
  `lockf -k <some lock file> poudriere testport ...`.
- testport builds missing dependency packages into the repository. That
  is expected.
- If the base tree used for builds is older than a port's addition to
  FreeBSD, the port has to be copied into the overlay.

### Running make outside poudriere

For `makesum`, `cargo-crates` and similar targets, run make on the build
host like this:

```sh
make -C <category/port> PORTSDIR=<base ports tree> \
    DISTDIR=<poudriere's DISTFILES_CACHE> WRKDIRPREFIX=<scratch dir> \
    NO_DEPENDS=yes BATCH=yes makesum
```

- `WRKDIRPREFIX` keeps a root-owned `work/` out of the checkout.
- `DISTDIR` makes the files land in poudriere's distfile cache rather
  than in the base tree's `distfiles/`.
- `NO_DEPENDS` and `BATCH` stop make from trying to build toolchains
  on the host and hanging in `make config`.
- Ports with fetch hooks (feather, zitadel) also need `_USES_fetch=`,
  so that makesum doesn't run the hook on the host.

### Fetch hooks must be deterministic

Poudriere copies only the files listed in distinfo between its cache
and the builder. Anything a fetch hook generates is thrown away, so
the hook runs again, with network, on every build. Go ports also
re-download their module cache on every build. A hook that resolves
"latest" (such as `buf dep update` or `npm install` without a frozen
lockfile) will break the build later, when upstream moves. Always
install from the lockfile the build uses. Test a hook offline with
`HTTPS_PROXY=http://127.0.0.1:1`.

### Users and groups

`UIDs` and `GIDs` at the top level hold this overlay's allocations.
Ports use them with

```make
UID_FILES+=	${.CURDIR:H:H}/UIDs
GID_FILES+=	${.CURDIR:H:H}/GIDs
```

To add a user, take a number free in both these files and the base
tree's `UIDs`/`GIDs`. Check all existing ones again whenever the base
tree is updated: upstream has taken numbers we used before.

## Per-port procedures

### lang/bun-linux-aot

Keep the experimental runtime pinned independently of lang/bun. Its
[README](lang/bun-linux-aot/README.md) records the source pins, build,
archive and verification steps. A change to either runtime requires
a fresh fact comparison and paired execution tests. Bump the archive
revision and PORTREVISION for a changed distfile of the same version.
Do not add the binary, SDK or build directories to this checkout.

### lang/bun

1. Bump `DISTVERSION` and run makesum. Through `.if make(makesum)` it
   fetches both the amd64 and the aarch64 archives.
2. Compare the distinfo checksums with the release's `SHASUMS256.txt`.
3. Compare the binaries of `bun-freebsd-x64-baseline.zip` and
   `bun-freebsd-x64.zip`; they have been byte-identical so far. If they
   ever differ, update the Makefile comment and reconsider offering
   both.
4. Run `readelf -n` / `-V` on the binary. Note the ABI tag and the
   highest `FBSD_1.x` symbol version in `notes/lang-bun.txt`.
5. testport lang/bun first, then misc/claude-code-legacy, which builds and
   runs against it.

### misc/claude-code

Read misc/claude-code/README.md. Run the inspection on unreviewed releases
before changing distinfo or the graph allowlist. Keep the local runtime kit,
translated graphs and test homes out of Git. Test the staged CLI on amd64.

### misc/claude-code-legacy

From 2.1.339 on, releases carry no JavaScript: Anthropic compiles the
application ahead of time to machine code, so there is nothing for this
port to unpack, and it stays at 2.1.337. Don't bump it unless a release
has JavaScript again; "Releases from 2.1.339 on" in
`notes/misc-claude-code-updates.txt` says how to check, and what is left.

`notes/misc-claude-code-updates.txt` has the full procedure and a
failure table. In short:

1. Run `make find-new-version`, then makesum. Check the tarball against
   the npm `dist.integrity`.
2. Run testport. It usually fails in one of two ways:
   - **`check-bun-api.js` lists missing APIs.** The bundle calls an
     Anthropic-private `Bun.ant.*` (or `Bun.*`) API that stock Bun
     lacks. To see how each one is used, extract the port (archivers/
     unhare is needed; it can be unpacked from the repo's package
     into a scratch dir and put on PATH) and grep the chunks under
     `work/extracted-js/root`.
     - If the API is feature-detected, or only reached on Windows or
       macOS, add it to the `absent` set in `files/check-bun-api.js`,
       with the reason in the comment.
     - Otherwise implement it in `files/bun-ant-freebsd.cjs` through
       `bun:ffi`. Test it for real, not just that it loads.
   - **check-plist.** Add or remove the stable-named file in pkg-plist.
     For a new kind of content-hashed file, add a pattern to
     post-install instead.
3. Check whether the clawgod shim pin is still current:
   `https://api.github.com/repos/0Chencc/clawgod/commits?path=src/shared/bun-ant-shim.cjs`.
4. Smoke-test the TUI as described in the updates notes. It must reach
   the theme picker; a blank screen means the CellSegmenter contract
   changed.
5. Update `notes/misc-claude-code.txt`: the version, the new APIs and
   what was done with each, the embedded Bun version
   (`strings work/package/claude | grep 'Bun v'`), and the test summary.

### databases/oxigraph

1. Check the submodule pins at the new tag, using `git ls-tree <tag>`
   on `oxrocksdb-sys/rocksdb`, `oxrocksdb-sys/lz4` and
   `cli/templates/yasgui`. Update `GH_TUPLE` if they moved.
2. Bump, then `makesum`, `extract`, and
   `make cargo-crates > Makefile.crates`. Run `makesum` again.
3. Check that `files/patch-*` still applies, and whether the CLI
   subcommands changed: `_MAN1_PAGES` lists one man page per
   subcommand.

### mail/feather

1. Diff the release against the previous one. Look at `mix.exs`,
   `mix.lock`, and `config/examples/server.exs` (which
   `files/server.exs.sample` mirrors, except for the TLS paths), and
   check for any new directory the server writes to.
2. Upstream's `VERSION` file is not bumped. The port passes
   `FEATHER_VERSION=${DISTVERSION}`; check that the testport log shows
   `assembling feather-<version>`.
3. The fetch hook vendors Hex deps with network on every build (see
   above).
4. Since 1.1.0 the optional mail queue spools under
   `/var/spool/feather`, which the port creates
   (feather:feather 0700).

### security/zitadel

1. Diff the new tag against the old one for everything the Makefile
   pins:
   - `files/packagejsons/`: copies of upstream's package.json,
     pnpm-lock.yaml and workspace files, used by the pnpm prefetch.
     Recopy any that changed.
   - `_PNPM_VER` against `packageManager` in package.json.
   - the Go tool versions against `apps/api/project.json`.
   - `files/patch-proto-buf.lock` against `proto/buf.lock`.
   - the console plugin versions against
     `console/scripts/install-proto-plugins.sh`.
   - the `go` directive in go.mod against `USES=go:`.
   - `.nvmrc` against the node version.
2. Run makesum with `_USES_fetch=` (see above). The fetch hooks build
   the buf cache from the pinned buf.lock with `buf build`. Never use
   `buf dep update`.

### LiveKit: net/livekit-server, multimedia/livekit-ingress, multimedia/livekit-egress

- Go modules ports. Bump, makesum, testport. The version is a constant
  in upstream's `version/version.go`, so it needs no ldflags.
- All three carry the same two patches to the vendored
  `github.com/livekit/protocol/utils/hwstats`: a FreeBSD CPU monitor
  reading `kern.cp_time` (`cpu_freebsd.go`), and freebsd excluded from
  the build tag of `cpu_null.go`. Keep the patches identical across the
  three ports. If livekit/protocol changes hwstats, rebase them once and
  copy them.
- ingress and egress link GStreamer through go-gst. Their Makefiles say
  which elements each `USE_GSTREAMER` component provides. When upstream
  adds an element to a pipeline, map it to the plugin port and add it.
- ingress's `files/patch-pkg_service_cmd.go` and egress's
  `files/patch-pkg_server_server__rpc.go` make the per-session re-exec use
  `%%PREFIX%%/bin/livekit-ingress` / `livekit-egress`, which post-patch
  substitutes. Upstream runs `ingress` / `egress` from PATH.
- egress has a CHROME option, **off by default**. Without it, room
  composites use the built-in layouts rendered by GStreamer
  (`enable_template_sdk: true`, which the sample config then sets), a
  placeholder fills the `go:embed` template directory, and the port must
  not depend on an X server, Chromium, PulseAudio or node; keep it that
  way, since headless servers rely on it. With CHROME, web egress and
  custom templates work through Chromium in Xvfb with a private
  PulseAudio started by the rc script. In that case a fetch hook
  prefetches `template-default`'s pnpm store from its lockfile
  (`--frozen-lockfile`, timestamps normalised), and pre-build runs
  `vite build` into `cmd/server/templates`, as upstream's Dockerfile
  does.
- egress updates: run makesum as `make makesum WITH=CHROME`, otherwise
  the pnpm distfile drops out of distinfo. Testport both variants: the
  default, and CHROME on (for example with a temporary
  `OPTIONS_DEFAULT=CHROME` that you remove afterwards). Compare
  `pnpm-lock.yaml`, `_PNPM_VER` against `packageManager`, and the patched
  files in `pkg/pipeline/source` (Xvfb flags, Chrome path and features,
  pactl path).
- egress records audio from Chromium through PulseAudio, so www/chromium
  must be built with its PULSEAUDIO option.
- The UIDs are livekit 590, livekit-egress 591 and livekit-ingress 592.

### devel/orca-ide and devel/orca-server

`orca-ide serve` runs Orca's server (orcad) on www/node24, without
Electron. Upstream releases almost daily. Both ports package the same
server and conflict with each other:

- devel/orca-ide takes it from the desktop .deb, with the browser client,
  so desktop apps and browsers pair with it. The desktop app is meant to
  be ported here later.
- devel/orca-server takes it from upstream's server-only tarball, without
  the browser client; desktop apps pair with it.

`notes/devel-orca-ide.txt` has the details, and
`notes/devel-orca-server.txt` what differs. `files/orca-ide.in`,
`files/freebsd-compat.cjs`, `files/check-ps-calls.cjs`, the four
`files/extra-patch-native_*` and `Makefile.crates` are identical in
both, and `orca_server.in` is `orca_ide.in` with the names changed: update
both ports to the same release together and keep these files in step.

Since 1.4.259 the server also ships two Linux helpers, orca-provider-exec
and journal-file-lock. The ports build both from upstream's C sources in
`native/`, fetched from the release tag; each needs one of the patches
above to build on FreeBSD (provider-exec since 1.4.280). Since 1.4.309 it
also ships orca-terminal-host, a PTY host in Rust that keeps terminals
alive across restarts of orcad; orcad uses it when it finds it and falls
back to node-pty otherwise. The ports build it with cargo from
`native/orca-terminal-host` at the tag (`ORCA_TERMINAL_HOST_SRCS` lists
its files, `Makefile.crates` its crates), with two patches that add what
upstream implements only for Linux and macOS: process inspection through
the kern.proc sysctl, and the child's errno. Without them it still runs
terminals, but reports no tty, foreground process or child processes.
Keep `WITHOUT_LTO`: the framework's LTO would make panics abort, and the
host relies on catching them.

For each port:

1. Run `make find-new-version`. It sets DISTVERSION and the node-pty,
   @parcel/watcher and node-addon-api versions from the release's
   pnpm-lock.yaml, and prints the expected hash of upstream's node-pty
   patch (orca-server: also of the server tarball). It also says when
   orca-terminal-host's files at the tag or its crates differ from
   `ORCA_TERMINAL_HOST_SRCS` or `Makefile.crates`.
2. Run makesum, then check the printed hashes against distinfo. If the
   crates changed, run `make extract` and
   `make cargo-crates > Makefile.crates`, then makesum again.
3. Run testport. It stops loudly when something moved:
   - post-extract: the layout of the .deb or the tarball, the version,
     the node-pty version, or the list of Linux binaries it replaces;
   - the node-pty patch or the addon build;
   - the patches or builds of the helpers and orca-terminal-host;
   - `check-ps-calls.cjs`: a ps(1) call that `freebsd-compat.cjs` does
     not rewrite (FreeBSD's ps reads `-o a=,b=` as one column);
   - check-plist.
4. Smoke test in a throwaway jail: the log shows "PTY self-test passed",
   the terminals' shells run under orca-terminal-host, `service orca_ide
   pair` prints both links (`service orca_server pair` the pairing
   link), and closing a terminal leaves no background jobs behind.

Both use the orca user, UID/GID 593, home /var/db/orca.

### sysutils/knotify

A file watcher (the notify crate, inotify on FreeBSD, so FreeBSD 15.0 or
later) that Elixir
programs run as a port through the knotify_ex library. The library is
not ported: applications compile it in and depend on this port for the
binary. `notes/sysutils-knotify.txt` has the details.

knotify, the three database ports and devel/beamports below build from
the beamports repository, one directory each (`WRKSRC_SUBDIR`). A
beamports tag releases all of its projects at one version, so the five
ports share their version and source settings in
`sysutils/knotify/Makefile.beamports` and move to a new tag together,
even when a program did not change.

1. Change `DISTVERSION` in `Makefile.beamports`, which moves all five
   ports. Then, in each of them, run makesum, `make extract` and
   `make cargo-crates > Makefile.crates`, and makesum again
   (devel/beamports has no crates and no Makefile.crates).
2. Run `make test` with the flags from "Running make outside
   poudriere", in all five ports. testport does not run upstream's
   tests, and they cover the ETF protocol that knotify_ex speaks and,
   since 2.0.0, the beamports protocol of the other four.
3. Run testport, then a short check of both modes: JSON events for a
   create, modify and remove, and an ETF `ready` and `paths` batch from
   an Erlang port (`{packet, 4}`, a credit sent after `ready`).

### databases/duckport, databases/oxiport, databases/tantiport, devel/beamports

Database engines (DuckDB, Oxigraph, Tantivy) that Erlang and Elixir
applications run as ports. Like knotify, each is one directory of the
beamports repository and takes its version from
`sysutils/knotify/Makefile.beamports`: update them together with
knotify. Since 2.0.0 they speak the beamports protocol (`--etf`,
Erlang terms over `{packet, 4}`), implemented by the repository's
`etf/` crate, which they use by path from the same distfile. Their
Elixir client, etf_port, is not ported. devel/beamports is the shell
tool for that protocol (`beamports jsonl -- <program> --etf ...`).
`notes/databases-<port>.txt` and `notes/devel-beamports.txt` have the
details.

1. After the version change in `Makefile.beamports`, run makesum,
   `make extract` and `make cargo-crates > Makefile.crates`, and
   makesum again.
2. oxiport: `files/patch-cargo-crates_oxigraph-*` makes the vendored
   oxigraph 0.5.13 build on FreeBSD (`u64::from` on the signed
   `rlim_t`, fixed upstream by oxigraph/oxigraph#2031). When
   Cargo.lock moves to another oxigraph, drop the patch if that release
   has the fix, or remake it for the new version (`make makepatch`).
   The port uses upstream's Cargo.lock as it is, which is stable since
   1.2.0 (yoonka/beamports#8). After each update, check the build log
   after "Updating Cargo.lock" for Updating or Removing lines; if the
   lock moves again, the notes describe the CARGO_UPDATE_ARGS and
   CARGO_INSTALL_ARGS that 1.1.0 needed.
3. Run testport. duckport and oxiport compile DuckDB and RocksDB from
   C++ source and take much longer than tantiport.
4. Check each database program through the staged `beamports` binary:
   a change and a read with `beamports jsonl -- <program> --etf ...`.

### www/tusd

The reference server of the tus resumable upload protocol. FreeBSD has
this port, but it stayed at 2.0.0 (2023). This copy has the same
origin, so it replaces the base tree's port in every build that passes
this overlay. `notes/www-tusd.txt` (written for a Bugzilla update of
FreeBSD's port) lists what differs. Remove the copy once FreeBSD's port
has reached the version here.

A plain build reports `Version: n/a`. Like upstream's release builds,
the port stamps the version, commit and date through `GO_LDFLAGS`, and
applications that bundle the binary may check them.

1. Bump `DISTVERSION`, and set `TUSD_COMMIT` and `TUSD_DATE` to the
   tag's commit and its date:
   `fetch -qo - https://api.github.com/repos/tus/tusd/commits/vX.Y.Z | jq -r '.sha, .commit.committer.date'`.
   Check the `go` directive in go.mod against `USES=go:`.
2. Run makesum. The GitHub tarball names its commit in its header
   (`gzip -dc <distfile> | head -c 1024 | strings | grep comment`); it
   must be `TUSD_COMMIT`.
3. Run testport. Check that the files the DOCS and EXAMPLES options
   install still exist upstream, and that the staged binary's
   `tusd -version` prints the new version, commit and date.

### multimedia/jellyfin (temporary)

A copy of the base tree's port at 12.4 with the patch from FreeBSD PR
300750: libunwind-devel moves from `RUN_DEPENDS` (`libunwind-devel>0`)
to `LIB_DEPENDS` (`libunwind.so.11`). libunwind-devel's version,
`g20261022`, sorts below `0` (`pkg version -t g20261022 0` prints `<`),
so the original dependency is never satisfied and every build fails in
run-depends. Nothing else differs from the base tree's port.

It is not maintained here. When the base tree is updated, check the
PR: once the fix is committed, delete this copy. If the base tree's
jellyfin changed but the fix is not in yet, copy the port again and
apply the PR's patch again.

## Before handing back

- Every changed port has passed testport. Give the log paths.
- `git status` (run as the maintainer's user) shows only the intended
  files. Nothing is owned by root, and there is no `work/`.
- The notes of every changed port that has notes are updated.
- Write a proposed commit message per port, and list anything left
  open.
