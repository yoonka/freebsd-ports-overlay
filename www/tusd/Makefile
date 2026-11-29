PORTNAME=	tusd
DISTVERSIONPREFIX=	v
DISTVERSION=	2.10.4
CATEGORIES=	www

MAINTAINER=	mm@FreeBSD.org
COMMENT=	Reference server implementation in Go of tus
WWW=		https://github.com/tus/tusd

LICENSE=	MIT
LICENSE_FILE=	${WRKSRC}/LICENSE.txt

USES=		go:1.26+,modules

USE_GITHUB=	yes
GH_ACCOUNT=	tus
GO_MODULE=	github.com/tus/tusd/v2
GO_MOD_DIST=	github
GO_TARGET=	./cmd/tusd

# Pure Go, like upstream's release builds (scripts/build_funcs.sh), which
# also stamp the version: a plain build reports "Version: n/a".
CGO_ENABLED=	0
TUSD_COMMIT=	773a31ce8c7a14275044713f2022b96cdb7a5be1
TUSD_DATE=	2026-11-26T22:07:13Z
GO_LDFLAGS=	-X ${GO_MODULE}/cmd/tusd/cli.VersionName=${DISTVERSIONFULL} \
		-X ${GO_MODULE}/cmd/tusd/cli.GitCommit=${TUSD_COMMIT} \
		-X ${GO_MODULE}/cmd/tusd/cli.BuildDate=${TUSD_DATE}

OPTIONS_DEFINE=	DOCS EXAMPLES

PORTDOCS=	*
PORTEXAMPLES=	*

USERS=		www
GROUPS=		www

TUSD_UPLOAD_DIR?=	/var/spool/tusd

USE_RC_SUBR=	tusd
SUB_FILES=	tusd
SUB_LIST=	TUSD_USER=${USERS} \
		TUSD_GROUP=${GROUPS} \
		TUSD_UPLOAD_DIR=${TUSD_UPLOAD_DIR}

PLIST_SUB+=	${SUB_LIST}

post-install:
	${MKDIR} ${STAGEDIR}${TUSD_UPLOAD_DIR}

do-install-DOCS-on:
	@${MKDIR} ${STAGEDIR}${DOCSDIR}
	${INSTALL_DATA} ${WRKSRC}/README.md ${STAGEDIR}${DOCSDIR}
	${INSTALL_DATA} ${WRKSRC}/docs/_advanced-topics/hooks.md \
		${STAGEDIR}${DOCSDIR}

do-install-EXAMPLES-on:
	@${MKDIR} ${STAGEDIR}${EXAMPLESDIR}/hooks
	${INSTALL_DATA} ${WRKSRC}/examples/apache2.conf ${STAGEDIR}${EXAMPLESDIR}
	${INSTALL_DATA} ${WRKSRC}/examples/nginx.conf ${STAGEDIR}${EXAMPLESDIR}
.for FILE in post-create post-finish post-receive post-terminate pre-create pre-finish
	${INSTALL_SCRIPT} ${WRKSRC}/examples/hooks/file/${FILE} \
		${STAGEDIR}${EXAMPLESDIR}/hooks
.endfor

.include <bsd.port.mk>
