PORTNAME=	orca-ide
DISTVERSION=	1.4.309
CATEGORIES=	devel
MASTER_SITES=	https://github.com/stablyai/orca/releases/download/v${DISTVERSION}/:deb \
		https://registry.npmjs.org/node-pty/-/:pty \
		https://registry.npmjs.org/@parcel/watcher/-/:watcher \
		https://registry.npmjs.org/node-addon-api/-/:napi \
		https://raw.githubusercontent.com/stablyai/orca/v${DISTVERSION}/:raw
DISTFILES=	orca-ide_${DISTVERSION}_amd64.deb:deb \
		node-pty-${NODE_PTY_VERSION}.tgz:pty \
		watcher-${PARCEL_WATCHER_VERSION}.tgz:watcher \
		node-addon-api-${NODE_ADDON_API_VERSION}.tgz:napi \
		LICENSE:raw \
		native/journal-file-lock/main.c:raw \
		native/provider-exec/provider-exec.c:raw \
		${ORCA_TERMINAL_HOST_SRCS:S,^,native/orca-terminal-host/,:S,$,:raw,}
# The two C programs and orca-terminal-host, in Rust, are helpers the
# server runs, built here in place of the Linux binaries in the .deb.
# Upstream builds node-pty with a patch of its own; the server's node-pty
# JavaScript in the .deb is already patched, so the addon has to be too.
PATCH_SITES=	https://raw.githubusercontent.com/stablyai/orca/v${DISTVERSION}/config/patches/
PATCHFILES=	node-pty@${NODE_PTY_VERSION}.patch:-p1
# The LICENSE and the node-pty patch keep their names from one release to
# the next while their contents may change, so each release gets its own
# directory.
DIST_SUBDIR=	${PORTNAME}/${DISTVERSION}
# post-extract lays out the rest; the crates are unpacked for cargo.
EXTRACT_ONLY=	node-pty-${NODE_PTY_VERSION}.tgz \
		${DISTFILES:M*_cargo_*:C/:.*$//}

MAINTAINER=	ports@FreeBSD.org
COMMENT=	Orca agent IDE server (orca serve) for remote desktop and web clients
WWW=		https://github.com/stablyai/orca

LICENSE=	MIT
LICENSE_FILE=	${WRKDIR}/LICENSE

BUILD_DEPENDS=	npm${NODEJS_SUFFIX}>0:www/npm${NODEJS_SUFFIX}
RUN_DEPENDS=	git:devel/git \
		lsof:sysutils/lsof \
		rg:textproc/ripgrep

USES=		cargo gmake nodejs:24,build,run python:build
USE_RC_SUBR=	orca_ide

# Both install bin/orca-ide and serve on the same port.
CONFLICTS_INSTALL=	orca-server

# The JavaScript comes from the amd64 .deb on every architecture: it is the
# same everywhere, and the native addons and helpers are built here.
ONLY_FOR_ARCHS=		aarch64 amd64
ONLY_FOR_ARCHS_REASON=	not tested elsewhere; aarch64 is expected to work but untested

# Versions of the native modules the release was built with, from its
# pnpm-lock.yaml. `make find-new-version` updates them with DISTVERSION, and
# post-extract checks node-pty against the copy in the .deb.
NODE_PTY_VERSION=	1.1.0
PARCEL_WATCHER_VERSION=	2.5.6
NODE_ADDON_API_VERSION=	7.1.1
# orca-terminal-host's sources in the release tag's native/orca-terminal-host,
# fetched one by one like the helpers'. find-new-version checks this list,
# and the crates in Makefile.crates, against the tag.
ORCA_TERMINAL_HOST_SRCS=	Cargo.lock Cargo.toml src/main.rs \
				src/process_inspect.rs src/pty_session.rs \
				src/server.rs src/unix_pty.rs src/windows_conpty.rs \
				src/wire.rs

WRKSRC=		${WRKDIR}/package
WATCHER_WRKSRC=	${WRKDIR}/watcher
# The helpers' sources, laid out by post-extract as native/<helper>/.
NATIVE_WRKSRC=	${WRKDIR}/native
CARGO_CARGOTOML=	${NATIVE_WRKSRC}/orca-terminal-host/Cargo.toml
CARGO_CARGOLOCK=	${NATIVE_WRKSRC}/orca-terminal-host/Cargo.lock
CARGO_VENDOR_DIR=	${WRKDIR}/cargo-crates
# Build with upstream's release profile, which has LTO already. The
# framework's LTO would also make panics abort, and orca-terminal-host
# catches a panic while spawning a terminal so that only that terminal fails.
WITHOUT_LTO=	yes
# The server tree assembled by post-extract from the .deb.
APPSRC=		${WRKDIR}/app
APPDIR=		${PREFIX}/lib/${PORTNAME}
NODE_GYP=	${LOCALBASE}/lib/node_modules/npm/node_modules/node-gyp/bin/node-gyp.js
NODE_ARCH=	${ARCH:S/amd64/x64/:S/aarch64/arm64/}
# node-pty includes uv.h since 1.4.280. www/node24 uses the system libuv,
# whose headers are in ${LOCALBASE}/include, which node-gyp adds only on
# OpenBSD; gyp's Makefiles take CPPFLAGS from the environment.
CPPFLAGS+=	-I${LOCALBASE}/include

USERS=		orca
GROUPS=		orca
# The orca user's home, from UIDs.
ORCA_HOME=	/var/db/orca
UID_FILES+=	${.CURDIR:H:H}/UIDs
GID_FILES+=	${.CURDIR:H:H}/GIDs

SCRIPTS_ENV+=	APPSRC=${APPSRC} DISTFILES_DIR=${_DISTDIR} \
		DISTVERSION=${DISTVERSION} NODE_PTY_VERSION=${NODE_PTY_VERSION} \
		PARCEL_WATCHER_VERSION=${PARCEL_WATCHER_VERSION} \
		NODE_ADDON_API_VERSION=${NODE_ADDON_API_VERSION} \
		NATIVE_WRKSRC=${NATIVE_WRKSRC} \
		ORCA_TERMINAL_HOST_SRCS="${ORCA_TERMINAL_HOST_SRCS}" \
		WATCHER_WRKSRC=${WATCHER_WRKSRC}

SUB_FILES=	orca-ide pkg-message
SUB_LIST=	APPDIR=${APPDIR} NODE=${LOCALBASE}/bin/node ORCA_HOME=${ORCA_HOME} \
		RCNAME=${USE_RC_SUBR}
PLIST_SUB=	NODE_ARCH=${NODE_ARCH} ORCA_HOME=${ORCA_HOME}

.include "Makefile.crates"

# Updates DISTVERSION and the native module versions to the latest release.
find-new-version:
	@${SETENV} ORCA_TERMINAL_HOST_SRCS="${ORCA_TERMINAL_HOST_SRCS}" \
		${SH} ${SCRIPTDIR}/find-new-version ${.CURDIR}/Makefile

# The helpers' sources are not under WRKSRC, where the framework applies
# patches.
post-patch:
	cd ${WRKDIR} && ${PATCH} --forward --quiet -E -p0 \
		< ${FILESDIR}/extra-patch-native_journal-file-lock_main.c
	cd ${WRKDIR} && ${PATCH} --forward --quiet -E -p0 \
		< ${FILESDIR}/extra-patch-native_provider-exec_provider-exec.c
.for f in process__inspect unix__pty
	cd ${WRKDIR} && ${PATCH} --forward --quiet -E -p0 \
		< ${FILESDIR}/extra-patch-native_orca-terminal-host_src_${f}.rs
.endfor

do-build:
	for d in ${WRKSRC} ${WATCHER_WRKSRC}; do \
		cd $${d} && ${SETENV} ${MAKE_ENV} PYTHON=${PYTHON_CMD} \
		${LOCALBASE}/bin/node ${NODE_GYP} rebuild --release \
		--nodedir=${LOCALBASE} --jobs=${MAKE_JOBS_NUMBER} || exit 1; \
	done
	# The helpers: journal-file-lock holds an SQLite database's lock while
	# orcad retires it, and orca-provider-exec supervises agent CLIs.
	${CC} ${CFLAGS} ${LDFLAGS} \
		-o ${NATIVE_WRKSRC}/journal-file-lock/journal-file-lock \
		${NATIVE_WRKSRC}/journal-file-lock/main.c
	${CC} ${CFLAGS} ${LDFLAGS} \
		-o ${NATIVE_WRKSRC}/provider-exec/orca-provider-exec \
		${NATIVE_WRKSRC}/provider-exec/provider-exec.c
	# orca-terminal-host is the PTY host orcad runs terminals in. Without
	# it orcad falls back to the node-pty addon built above.
	${CARGO_CARGO_RUN} build --manifest-path ${CARGO_CARGOTOML} \
		--verbose ${CARGO_BUILD_ARGS}
	# Fail here if a release calls ps(1) in a way freebsd-compat.cjs does not
	# rewrite.
	${LOCALBASE}/bin/node ${FILESDIR}/check-ps-calls.cjs \
		${FILESDIR}/freebsd-compat.cjs ${APPSRC}

do-install:
	@${MKDIR} ${STAGEDIR}${APPDIR}
	cd ${APPSRC} && ${COPYTREE_SHARE} . ${STAGEDIR}${APPDIR}
	@${MKDIR} ${STAGEDIR}${APPDIR}/node_modules/node-pty/build/Release
	${INSTALL_LIB} ${WRKSRC}/build/Release/pty.node \
		${STAGEDIR}${APPDIR}/node_modules/node-pty/build/Release
	${INSTALL_LIB} ${WATCHER_WRKSRC}/build/Release/watcher.node \
		${STAGEDIR}${APPDIR}/node_modules/@parcel/watcher
	# Where orcad looks for them: journal-file-lock beside pty.node, and
	# orca-provider-exec and orca-terminal-host in bin/ under its install
	# directory.
	${INSTALL_PROGRAM} ${NATIVE_WRKSRC}/journal-file-lock/journal-file-lock \
		${STAGEDIR}${APPDIR}/node_modules/node-pty/build/Release
	@${MKDIR} ${STAGEDIR}${APPDIR}/bin
	${INSTALL_PROGRAM} ${NATIVE_WRKSRC}/provider-exec/orca-provider-exec \
		${STAGEDIR}${APPDIR}/bin
	${INSTALL_PROGRAM} ${CARGO_TARGET_DIR}/release/orca-terminal-host \
		${STAGEDIR}${APPDIR}/bin
	${INSTALL_DATA} ${FILESDIR}/freebsd-compat.cjs ${STAGEDIR}${APPDIR}
	# orcad runs the rg it finds at ripgrep/<platform>-<arch>/rg in its
	# install directory; give it the system one.
	@${MKDIR} ${STAGEDIR}${APPDIR}/ripgrep/freebsd-${NODE_ARCH}
	${LN} -sf ${LOCALBASE}/bin/rg \
		${STAGEDIR}${APPDIR}/ripgrep/freebsd-${NODE_ARCH}/rg
	${INSTALL_SCRIPT} ${WRKDIR}/orca-ide ${STAGEDIR}${PREFIX}/bin
	@${MKDIR} ${STAGEDIR}${ORCA_HOME}

post-install:
	# The web client and the mobile web bundle name their assets and
	# message catalogs by content hash, so they are listed here instead of
	# in pkg-plist.
	cd ${STAGEDIR}${PREFIX} && ${FIND} -s lib/${PORTNAME}/web \
		lib/${PORTNAME}/out/mobile-web/assets \
		lib/${PORTNAME}/out/mobile-web/catalogs -type f >> ${TMPPLIST}

.include <bsd.port.mk>
