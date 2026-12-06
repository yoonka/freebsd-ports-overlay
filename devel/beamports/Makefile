PORTNAME=	beamports
CATEGORIES=	devel

MAINTAINER=	ports@FreeBSD.org
COMMENT=	Drive programs speaking the beamports protocol with JSON lines

USES=		cargo

PLIST_FILES=	bin/beamports
PORTDOCS=	README.md

OPTIONS_DEFINE=	DOCS

.include "${.CURDIR:H:H}/sysutils/knotify/Makefile.beamports"

# The repository's README documents the protocol and the tool; the tool's
# directory has no README of its own.
post-install-DOCS-on:
	@${MKDIR} ${STAGEDIR}${DOCSDIR}
	${INSTALL_DATA} ${WRKSRC}/../README.md ${STAGEDIR}${DOCSDIR}

.include <bsd.port.mk>
