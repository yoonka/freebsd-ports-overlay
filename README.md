# freebsd-ports-overlay

FreeBSD ports for software that is not in the FreeBSD ports tree, and
copies of a few FreeBSD ports that are newer here or carry a fix. The
overlay is built with [poudriere](https://github.com/freebsd/poudriere)
on top of a FreeBSD ports tree.

## Using the overlay

Register the overlay as a ports tree of its own, next to the FreeBSD
ports tree you build from, and pass it with `-O`:

```sh
# register it (or -m null -M <path> for an existing checkout)
poudriere ports -c -p <overlay> -m git+https -B main \
    -U https://github.com/yoonka/freebsd-ports-overlay.git

# update it
poudriere ports -u -p <overlay>

# build or test ports with it
poudriere bulk -j <jail> -p <ports tree> -O <overlay> <category/port> ...
poudriere testport -j <jail> -p <ports tree> -O <overlay> <category/port>
```

- Pass `-O <overlay>` to every bulk of a package set that holds packages
  from the overlay. Without it, poudriere's repository sanity check
  deletes those packages as stale.
- A port here with the same origin as a port in the FreeBSD ports tree
  replaces it in every build that passes the overlay. That applies to
  `lang/bun`, `misc/claude-code`, `multimedia/jellyfin` and `www/tusd`.
- The ports here depend only on the FreeBSD ports tree and on each
  other.

## Ports

Versions are those of the current commit; each port's Makefile is
authoritative.

| Port | Version | What it is | Source |
|---|---|---|---|
| `databases/duckport` | 2.0.0 | SQL on a DuckDB database, for Erlang and Elixir ports | [yoonka/beamports](https://github.com/yoonka/beamports) (`duckport/`) |
| `databases/oxigraph` | 0.5.13 | Oxigraph graph database and SPARQL server | [oxigraph/oxigraph](https://github.com/oxigraph/oxigraph) |
| `databases/oxiport` | 2.0.0 | SPARQL on an Oxigraph RDF store, for Erlang and Elixir ports | [yoonka/beamports](https://github.com/yoonka/beamports) (`oxiport/`) |
| `databases/tantiport` | 2.0.0 | Full-text search with Tantivy, for Erlang and Elixir ports | [yoonka/beamports](https://github.com/yoonka/beamports) (`tantiport/`) |
| `devel/beamports` | 2.0.0 | Drives a program that speaks the beamports protocol from a shell, with JSON lines | [yoonka/beamports](https://github.com/yoonka/beamports) (`beamports/`) |
| `devel/orca-ide` | 1.4.292 | Orca's agent IDE server, with the browser client | [stablyai/orca](https://github.com/stablyai/orca) |
| `devel/orca-server` | 1.4.292 | Orca's agent IDE server, upstream's server-only release | [stablyai/orca](https://github.com/stablyai/orca) |
| `lang/bun` | 1.4.5 | Bun JavaScript runtime, the official FreeBSD release binaries | [oven-sh/bun](https://github.com/oven-sh/bun) |
| [`lang/bun-linux-aot`](lang/bun-linux-aot/) | 1.5.0 | Experimental native FreeBSD amd64 Bun for Linux x64 AOT format 8, GitHub Release | [Build and tests](lang/bun-linux-aot/README.md) |
| `mail/feather` | 1.2.2 | Feather Mail, an SMTP server built on Elixir | [yoonka/feather](https://github.com/yoonka/feather) |
| [`misc/claude-code`](misc/claude-code/README.md) | 2.1.357 | Experimental native amd64 AOT CLI, requires a local runtime kit | Anthropic Linux x64 npm package |
| `misc/claude-code-legacy` | 2.1.337 | Claude Code, Anthropic's coding agent, running on `lang/bun` | npm [`@anthropic-ai/claude-code-linux-x64`](https://www.npmjs.com/package/@anthropic-ai/claude-code-linux-x64); [anthropics/claude-code](https://github.com/anthropics/claude-code) |
| `multimedia/jellyfin` | 12.4 | Temporary copy of FreeBSD's port with one fix | [jellyfin/jellyfin](https://github.com/jellyfin/jellyfin), [jellyfin/jellyfin-web](https://github.com/jellyfin/jellyfin-web) |
| `multimedia/livekit-egress` | 1.15.0 | Records and streams LiveKit rooms, participants and tracks | [livekit/egress](https://github.com/livekit/egress) |
| `multimedia/livekit-ingress` | 1.6.0 | Brings RTMP, WHIP, SRT and URL streams into LiveKit rooms | [livekit/ingress](https://github.com/livekit/ingress) |
| `net/livekit-server` | 1.13.11 | LiveKit WebRTC SFU and signaling server | [livekit/livekit](https://github.com/livekit/livekit) |
| `security/zitadel` | 4.21.0 | ZITADEL identity and access management | [zitadel/zitadel](https://github.com/zitadel/zitadel) |
| `sysutils/knotify` | 2.0.0 | File system watcher reporting changes as JSON or Erlang terms | [yoonka/beamports](https://github.com/yoonka/beamports) (`knotify/`) |
| `www/tusd` | 2.10.4 | tusd, the reference server of the tus resumable upload protocol | [tus/tusd](https://github.com/tus/tusd) |

## Notes on the ports

### Erlang and Elixir ports: knotify, duckport, oxiport, tantiport, beamports

These five are programs from the
[beamports](https://github.com/yoonka/beamports) repository; the first
four are run by Erlang and Elixir applications as
[ports](https://www.erlang.org/doc/system/ports.html). A beamports tag
releases all of them at one version, so the five ports share their
version and source settings in `sysutils/knotify/Makefile.beamports` and
are updated together.

- **duckport, oxiport and tantiport** each have their database engine
  built in as a library: DuckDB 2.0, Oxigraph 0.5 with its RocksDB
  storage, and Tantivy. Started with `--etf`, each speaks the beamports
  protocol on standard input and output: Erlang terms, each after a
  4-byte length (`{packet, 4}`), with call IDs, parameters passed
  separately from the query and keeping their types, and changes
  acknowledged only once they are durable. The Elixir client for the
  protocol is the Hex package `etf_port`. Since 2.0.0 the JSON lines of
  `--jsonl` are gone from the programs. The programs do not use
  FreeBSD's `databases/duckdb` or this overlay's `databases/oxigraph`.
  tantiport links `archivers/zstd`.
- **beamports** (`devel/beamports`) drives such a program from a shell:
  `beamports jsonl -- duckport --etf --database notes.duckdb` turns each
  JSON line it reads into a call and writes each message the program
  sends as a JSON line.
- **knotify** watches files and directories and reports changes as JSON
  events, or with `--protocol etf` as Erlang terms for a port, driven by
  the Elixir library `knotify_ex`. It watches through inotify(2), so it
  needs FreeBSD 15.0 or later. Every directory it watches takes one
  inotify watch, so keep `vfs.inotify.max_user_watches` above the number
  of directories one user watches.

### databases/oxigraph

[Oxigraph](https://oxigraph.org/) is not in the FreeBSD ports tree. The
port builds its `oxigraph` command, with RocksDB from upstream's pinned
submodules, for amd64 and aarch64. The rc script `oxigraph` runs
`oxigraph serve` as user `oxigraph`, listening on `localhost:7878`
(`oxigraph_bind`), with the store in `/var/db/oxigraph`
(`oxigraph_data_dir`). A patch makes 0.5.13 build on FreeBSD: it
converted the signed `rlim_t` with `u64::from`, which upstream has fixed
since (oxigraph/oxigraph#2031). oxiport carries the same patch.

### misc/claude-code

The [AOT port](misc/claude-code/README.md) runs compiled CLI code with
a private FreeBSD format-6 runtime. The two Claude packages conflict
because both install `bin/claude`. Only the legacy package uses lang/bun.

### misc/claude-code-legacy and lang/bun

Claude Code is closed source. Anthropic distributes it as one executable
per platform, built with Bun, and none for FreeBSD. This port takes the
Linux x64 package from npm, extracts the JavaScript from its executable
(with `archivers/unhare`) and runs it on FreeBSD's own Bun, natively and
without the Linuxulator.

- The JavaScript is built for Bun, and stock Bun has every Bun API it
  uses except Anthropic's private `Bun.ant` ones. On Node.js every Bun
  API it uses needs a polyfill, and some, such as `Bun.Image` and
  `Bun.Terminal`, cannot be provided there.
- `files/bun-ant-freebsd.cjs` provides the `Bun.ant` APIs Claude Code
  needs on FreeBSD: the terminal renderer's `CellSegmenter` (the shim
  from [clawgod](https://github.com/0Chencc/clawgod), GPLv3), and the
  peer credential checks, `setDumpable` and `loginTty` through
  `bun:ffi`. `files/check-bun-api.js` stops the build when a new release
  calls a Bun API that is neither in stock Bun nor provided.
- FreeBSD's own `misc/claude-code` also extracts the JavaScript from the
  Linux executable, but runs it on Node.js with a polyfill for the Bun
  APIs (2.1.327 in November 2026). This port started from that Node.js
  version (FreeBSD bug 298047) and switched it to Bun.
- `bin/claude` turns off Claude Code's auto-updater by default (pkg
  updates it) and starts Bun with `--no-env-file --config=/dev/null`, so
  that a `.env` or `bunfig.toml` in your project does not change Claude
  Code itself.
- The `USE_CURL_USER_AGENT` option, on by default, sends a curl
  User-Agent when fetching web pages, past bot-blocking filters such as
  Anubis.
- Sessions started before a `pkg upgrade` of the port fail at their next
  load of a code file, because the file names change with every release.
  Restart them afterwards; `claude --continue` resumes the conversation.
  The install lists the claude processes still running.

`lang/bun` installs the FreeBSD binaries the Bun project publishes with
every release (for amd64 the baseline build, which runs on any x86-64
CPU, and for aarch64), instead of building Bun from source as FreeBSD's
port does. It conflicts with `lang/bun-linux`.

### lang/bun-linux-aot

The [experimental runtime](lang/bun-linux-aot/README.md) installs as
`bun-linux-aot` alongside `bun`. Its JavaScriptCore layout matches the
Linux x64 baseline build of Bun 1.5.0. Two Linux-built programs ran
with their original machine instructions after adapting the runtime
metadata. This is a CLI experiment. It does not run Claude Code 2.1.339
or 2.1.356, which use earlier AOT formats. The existing Claude port
continues to use `lang/bun`. The new port fetches a pinned
FreeBSD binary from this overlay’s GitHub Releases.

### Orca: devel/orca-ide and devel/orca-server

[Orca](https://github.com/stablyai/orca) is an IDE for running coding
agents such as Claude Code, Codex and OpenCode in parallel, each in its
own git worktree and terminals. Both ports install Orca's server,
orcad, which upstream runs for `orca serve`. It keeps projects,
worktrees, terminals and agent sessions on the FreeBSD machine, and the
UI runs in paired clients. The server's JavaScript is taken from
upstream's Linux release and runs on `www/node24`, without Electron. Its
native addons, node-pty and @parcel/watcher, and two helper programs are
built from source.

| | `devel/orca-ide` | `devel/orca-server` |
|---|---|---|
| Taken from | the desktop app's Linux `.deb` | upstream's server-only tarball |
| Clients | the desktop app (Linux, macOS, Windows), any web browser through the web client the server serves, the mobile app | the desktop app, the mobile app |
| Service | `orca_ide` | `orca_server` |

- Both install `bin/orca-ide` and listen on TCP port 6768, so they
  conflict. They share the user `orca` (home `/var/db/orca`). The server's
  profile is in the service user's home, so moving from one port to the
  other keeps the paired clients.
- `service orca_ide pair` prints a pairing link for the desktop app and
  a web client link; `service orca_server pair` prints the pairing link.
  Treat the links like passwords, and keep the port on a private network.
- `devel/orca-ide` is where the desktop app is meant to be ported later.
- Not available on FreeBSD: the listening-ports view of a workspace,
  per-terminal memory and process limits, server-side browser panes,
  speech to text, computer use, and upstream's service installer and
  self-update (use the rc script and pkg).

### LiveKit: net/livekit-server, multimedia/livekit-ingress, multimedia/livekit-egress

[LiveKit](https://livekit.com/)'s server and its two media services, as Go
ports, each with an rc script and a user of its own. Ingress and Egress
take their requests from the server through Redis, which can run on
another host and is therefore not a package dependency. All three patch
LiveKit's CPU monitor to read `kern.cp_time` on FreeBSD.

`multimedia/livekit-egress` has a `CHROME` option, off by default.
Without it, track and participant egress work, and room composites use
the built-in layouts rendered by GStreamer; the package then needs no X
server, Chromium, PulseAudio or Node.js. With `CHROME`, web egress and
custom templates render in Chromium inside Xvfb, with a private
PulseAudio started by the rc script; `www/chromium` must then be built
with its `PULSEAUDIO` option.

LiveKit's Rust SDK is not ported: its `liblivekit_ffi` needs Google's
libwebrtc, which has no FreeBSD build.

### security/zitadel

[ZITADEL](https://zitadel.com/) with its web management console, for
amd64 and aarch64. The Go and pnpm dependencies come from upstream's
pinned lockfiles. It needs PostgreSQL. The install message lists the
steps: `zitadel.yaml`, a master key in a file (`zitadel_masterkey_file`),
and `service zitadel init`, which creates the database and ZITADEL's role
once with the PostgreSQL superuser's credentials, kept in a separate file.
`service zitadel start` then runs the migrations and the server with
ZITADEL's own role, and the master key never appears on a command line.
The log is rotated by newsyslog.

### mail/feather

[Feather Mail](https://github.com/yoonka/feather), an SMTP server built
on Elixir, installed as a self-contained Erlang/OTP release with its
runtime bundled. It is configured with `server.exs` and `pipeline.exs`,
installed as samples. The service runs as user `feather`, which cannot
bind the SMTP ports 25, 465 and 587 without extra configuration; the
install message gives the mac_portacl(4) rules for the package's UID, or
running as root, and the rc script warns at start when the user cannot
bind them. The logs are rotated by newsyslog, and the console log is
written at `feather_log_level` (default info). The `RELOAD` option, on by
default, installs inotify-tools, with which feather reloads
`pipeline.exs` when it changes. The optional mail queue spools under
`/var/spool/feather`.

### www/tusd

FreeBSD's `www/tusd` has stayed at 2.0.0 (2023). This copy has the same
origin and replaces it. Releases since 2.0.0 fix security advisories in
the file storage the port uses by default, such as GHSA-4jc4-7xx3-gfcv
(fixed in 2.10.3). The binary is static, as upstream's release builds
are, and `tusd -version` reports the version, commit and date. The rc
script, the `www` user and `/var/spool/tusd` are as in FreeBSD's port.
The `EXAMPLES` option installs upstream's hook scripts. The copy will be
removed once FreeBSD's port has caught up.

### multimedia/jellyfin

A copy of FreeBSD's `multimedia/jellyfin` 12.4 with one fix, submitted
upstream as [FreeBSD PR 300750](https://bugs.freebsd.org/bugzilla/show_bug.cgi?id=300750)
and not merged yet. FreeBSD's port depends on `libunwind-devel>0`, but
`libunwind-devel`'s version (`g20261022`) sorts below `0`, so the
dependency is never satisfied and every build fails. The copy depends on
`libunwind.so.11` instead. It goes away once the fix is merged into the
FreeBSD ports tree.

## Repository layout

- `<category>/<port>/`: the ports.
- `UIDs`, `GIDs`: the users and groups these ports create, with numbers
  free in FreeBSD's own `UIDs` and `GIDs`. Ports that create a user add
  them with `UID_FILES` and `GID_FILES`.
- `notes/`: review notes for the ports, written for FreeBSD Bugzilla
  submissions.
- `AGENTS.md`: how the ports are maintained and updated, for people and
  coding agents.

Each port's Makefile states the license of the software it packages
(`LICENSE`).
