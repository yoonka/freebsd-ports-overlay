PORTNAME=	bun-linux-aot
DISTVERSION=	1.5.0
CATEGORIES=	lang
MASTER_SITES=	https://github.com/yoonka/freebsd-ports-overlay/releases/download/${PORTNAME}-${DISTVERSION}-r1/
DISTNAME=	${PORTNAME}-${DISTVERSION}-freebsd-amd64-r1

MAINTAINER=	ports@FreeBSD.org
COMMENT=	Experimental native FreeBSD Bun for Linux x64 AOT images
WWW=		https://github.com/yoonka/freebsd-ports-overlay/tree/main/lang/bun-linux-aot

LICENSE=	MIT LGPL20
LICENSE_COMB=	multi

ONLY_FOR_ARCHS=		amd64
ONLY_FOR_ARCHS_REASON=	layout and faulting loop polls verified only on amd64

NO_BUILD=	yes
STRIP=		# Preserve the verified runtime identity
PLIST_FILES=	bin/${PORTNAME} \
		share/doc/${PORTNAME}/LICENSE.md \
		share/doc/${PORTNAME}/NOTICES.txt

.include <bsd.port.pre.mk>

.if ${OSVERSION} < 1500000
IGNORE=		prebuilt runtime references FBSD_1.8
.endif

do-install:
	${INSTALL_PROGRAM} ${WRKSRC}/bun ${STAGEDIR}${PREFIX}/bin/${PORTNAME}
	${MKDIR} ${STAGEDIR}${PREFIX}/share/doc/${PORTNAME}
	${INSTALL_DATA} ${WRKSRC}/LICENSE.md ${WRKSRC}/NOTICES.txt ${STAGEDIR}${PREFIX}/share/doc/${PORTNAME}

do-test:
	${WRKSRC}/bun --revision
	${WRKSRC}/bun -e 'if (process.platform !== "freebsd" || process.arch !== "x64") process.exit(1)'
	@cd ${WRKDIR} && ${ECHO_CMD} 'console.log("native-aot-ok")' > smoke.js && \
		${WRKSRC}/bun compile --no-compile-runtime ./smoke.js --outfile=./smoke.aot && \
		${WRKSRC}/bun --aot-program-file ./smoke.aot | ${GREP} -qx native-aot-ok

.include <bsd.port.post.mk>
