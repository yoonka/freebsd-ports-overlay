PORTNAME=	claude-code
DISTVERSION=	2.1.357
CATEGORIES=	misc
MASTER_SITES=	https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/-/:npm
DISTFILES=	claude-code-linux-x64-${DISTVERSION}.tgz:npm \
		${RUNTIME_KIT}

MAINTAINER=	ports@FreeBSD.org
COMMENT=	Claude Code CLI with an experimental native FreeBSD AOT runtime
WWW=		https://github.com/anthropics/claude-code

LICENSE=	Proprietary GPLv3
LICENSE_COMB=	multi
LICENSE_NAME_Proprietary=	Anthropic Proprietary License
LICENSE_FILE_Proprietary=	${FILESDIR}/LICENSE
LICENSE_PERMS_Proprietary=	auto-accept

ONLY_FOR_ARCHS=		amd64
ONLY_FOR_ARCHS_REASON=	reuses x86-64 AOT machine code with the FreeBSD format-6 runtime

RESTRICTED=	Local experimental runtime and translated proprietary image

RUN_DEPENDS=	${LOCALBASE}/bin/bash:shells/bash \
		${LOCALBASE}/bin/git:devel/git \
		${LOCALBASE}/bin/rg:textproc/ripgrep

USES=		python:3.10+,build
CONFLICTS_INSTALL=	claude-code-legacy
WRKSRC=		${WRKDIR}/package
SUB_FILES=	claude
RUNTIME_KIT=	claude-freebsd-f6-r1.tar
PLIST_FILES=	bin/claude libexec/claude-code/bun-int libexec/claude-code/trial.graph

pre-fetch:
	@if [ ! -f "${DISTDIR}/${RUNTIME_KIT}" ]; then \
		${ECHO_MSG} "Place the private ${RUNTIME_KIT} in DISTDIR first. See README.md."; \
		exit 1; \
	fi

find-new-version:
	@fetch -qo - https://downloads.claude.ai/claude-code-releases/latest
	@echo

do-build:
	cd ${WRKSRC} && PYTHON=${PYTHON_CMD} ${SH} ${FILESDIR}/integrated-upgrade.sh \
		${WRKSRC}/claude ${WRKDIR}/runtime ${DISTVERSION}

do-install:
	${MKDIR} ${STAGEDIR}${PREFIX}/libexec/claude-code
	${INSTALL_SCRIPT} ${WRKDIR}/claude ${STAGEDIR}${PREFIX}/bin/
	${INSTALL_SCRIPT} ${WRKDIR}/runtime/bun-int ${STAGEDIR}${PREFIX}/libexec/claude-code/
	${INSTALL_DATA} ${WRKSRC}/trial.graph ${STAGEDIR}${PREFIX}/libexec/claude-code/

.include <bsd.port.mk>
