"""
Fuente TES (tes.com/jobs): el portal británico de empleo docente. Spec 001,
catálogo n.º 9: profesor de español en colegios del Reino Unido e
internacionales (muchas piden la habilitación británica, QTS, o permiso de
trabajo: lo valora el enricher).

Desde el 19/11/2026 la búsqueda y la página de cada oferta contestan al bot con
una comprobación anti-robots («Client Challenge», pide JavaScript), venga de
GitHub o de donde sea. No se sortea. Se lee el **mapa de ofertas activas** que
TES publica para los buscadores (enlazado desde su robots.txt), que sí responde:
~8.300 ofertas, ~70 de español (19/12/2026).

Del mapa solo salen la dirección y su fecha de última modificación. El título
se saca de la dirección (`/jobs/vacancy/teacher-of-spanish-surrey-2369774` →
«Teacher of spanish surrey»); no hay colegio, ni plazo, ni texto de la oferta.
Decidido por Laureano (19/12/2026), a prueba dos semanas: ver su `RELEVO.md`.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional

import requests

from vigia.sources.base import RawItem, Source

logger = logging.getLogger(__name__)

SITEMAP_URL = "https://www.tes.com/aws-sitemap-jobs-active.xml"
HTTP_TIMEOUT = 30

_URL_RE = re.compile(
    r"<loc>\s*(https://www\.tes\.com/jobs/vacancy/([^<\s]+))\s*</loc>\s*"
    r"<lastmod>\s*([^<\s]+)\s*</lastmod>"
)
_ID_FINAL_RE = re.compile(r"-\d+$")
_TITULO_RE = re.compile(r"spanish|espanol")

# Ofertas del 19/11 al 18/12/2026 que nunca se avisaron (la fuente estaba rota) y
# cierran en enero: Laureano pidió mandarlas (22/12/2026). Salen aunque sean
# antiguas, una sola vez, con el plazo leído a mano en su página. Quitar en
# febrero de 2027.
# Llegaron el 22/12 con la API sin saldo y se resumieron sin su plazo: el núcleo
# las resume otra vez, sin avisar, si su resumen es de antes de esta hora (UTC).
RESUMIR_OTRA_VEZ = "2026-12-23T12:00"
RESCATE = {
    "2365935": ("02/01/2027", "GEMS Metropole School (Emiratos)"),
    "2362420": ("02/01/2027", "The English College Dubai (Emiratos)"),
    "2365908": ("04/01/2027", "Maida Vale School (Londres)"),
    "2368597": ("07/01/2027", "Budapest British International School (Hungría)"),
    "2365031": ("07/01/2027", "The British School Yangon (Myanmar)"),
    "2365687": ("08/01/2027", "Raffles American School (Malasia)"),
    "2366969": ("09/01/2027", "Rushmore American School (Sharjah, Emiratos)"),
    "2365505": ("10/01/2027", "Sandhill View Academy (Sunderland, Reino Unido)"),
    "2368287": ("14/01/2027", "Cardinal Heenan Catholic High School (Liverpool, Reino Unido)"),
    "2365444": ("15/01/2027", "Roedean School (Brighton, Reino Unido)"),
    "2363654": ("15/01/2027", "Nicholas Chamberlaine School (Warwickshire, Reino Unido)"),
    "2368359": ("15/01/2027", "Nicholas Chamberlaine School (Warwickshire, Reino Unido)"),
    "2368420": ("18/01/2027", "Ardingly College (West Sussex, Reino Unido)"),
    "2368464": ("23/01/2027", "Benjamin Franklin International School (Barcelona)"),
    "2349895": ("30/01/2027", "Aldar Education (Emiratos)"),
    "2346572": ("30/01/2027", "German Swiss International School (Hong Kong)"),
    "2367765": ("31/01/2027", "Duke of Kent School (Surrey, Reino Unido)"),
    "2368456": ("31/01/2027", "Island Academy (Antigua y Barbuda)"),
}


class TesSource(Source):
    name = "tes"
    probe_url = SITEMAP_URL

    def listados(self) -> tuple:
        return (self.name,)

    def probe_content_count(self) -> int:
        try:
            resp = requests.get(SITEMAP_URL, headers=self._default_headers(), timeout=HTTP_TIMEOUT)
            resp.raise_for_status()
            return len(_URL_RE.findall(resp.text))
        except Exception:
            return 0

    def fetch(self, since_date: date) -> list[RawItem]:
        try:
            resp = requests.get(SITEMAP_URL, headers=self._default_headers(), timeout=HTTP_TIMEOUT)
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("TES error: %s", exc)
            self.last_errors.append(str(exc))
            return []
        if not _URL_RE.search(resp.text):
            # Del 19/11 al 19/12/2026 la búsqueda devolvía una comprobación
            # anti-robots con «200 OK» y el log decía «0 errores» un mes entero.
            msg = "TES: el mapa de ofertas llegó sin ofertas (¿comprobación anti-robots?)"
            logger.warning(msg)
            self.last_errors.append(msg)
            return []
        items = self._parse(resp.text, self.desde(self.name, since_date))
        self.leidos_hoy.add(self.name)
        logger.info("TES: %d ofertas de español en rango", len(items))
        return items

    def _parse(self, xml: str, since_date: Optional[date]) -> list[RawItem]:
        """Mapa de ofertas → RawItems de profesor de español. Sin red."""
        from vigia.config import normalize

        out: list[RawItem] = []
        for url, slug, lastmod in _URL_RE.findall(xml or ""):
            palabras = _ID_FINAL_RE.sub("", slug).replace("-", " ").strip()
            if not palabras or not _TITULO_RE.search(normalize(palabras)):
                continue
            pub = _fecha(lastmod)
            rescate = RESCATE.get(slug.rsplit("-", 1)[-1])
            if since_date is not None and pub < since_date and not rescate:
                continue
            out.append(RawItem(
                source=self.name,
                url=url,
                title=palabras[0].upper() + palabras[1:],
                date=pub,
                text=(
                    "Oferta de profesor de español (Spanish teacher) en TES. "
                    "Solo se conocen el título y el enlace: TES no deja leer "
                    "la página de la oferta de forma automática."
                    + (f" Plazo de solicitud: hasta el {rescate[0]}. "
                       f"Centro: {rescate[1]}." if rescate else "")
                ),
                extra={"volver_a_resumir": RESUMIR_OTRA_VEZ} if rescate else {},
            ))
        return out


def _fecha(iso: Optional[str]) -> date:
    try:
        return date.fromisoformat((iso or "")[:10])
    except ValueError:
        return date.today()
