"""
Fuente "Novedades de la Dirección General de Recursos Humanos" de Educación de
la Comunidad de Madrid. Spec 001, catálogo n.º 4.

Por qué: los listados de las listas extraordinarias de interinos (admitidos y
no admitidos), la formación de listas de interinos del curso, adjudicaciones…
se publican aquí y NO pasan por el BOCM (solo las convocatorias pasan por él).

Página: https://www.comunidad.madrid/educacion/novedades-direccion-general-recursos-humanos
Cada novedad es un `<p>` dentro de `.text-editor--content` con
"DD/MM/AAAA" + `<a>` (título y enlace a la sección de comunidad.madrid con
ancla, o a un PDF del BOCM). Hay un RSS oficial, pero solo guarda las 6
últimas; la página tiene el historial entero.

Identidad: la misma novedad se repite casi cada semana con el mismo título y
el mismo enlace ("Listas de nuevos aspirantes admitidos…": 4 veces entre
septiembre y octubre de 2026). Como el bot deduplica por (fuente, url,
título), el título lleva la fecha; si no, solo se avisaría de la primera.

Filtro: palabras del perfil en el título y fuera lo que claramente no es
(catedráticos de Música y Artes Escénicas, maestros, inspección, PAS…). La
especialidad concreta (0590-005, 0592-006) va dentro de los PDF. A la IA le llega
la página sin los enlaces, así que no puede abrirlos: en los listados de nuevos
aspirantes los abre esta fuente y le dice qué especialidades hay. En las 7
resoluciones del 28/9 al 24/11/2026 no salió ninguna de las dos.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional
from urllib.parse import urljoin

import requests

from vigia.config import normalize
from vigia.sources._pdf import extract_pdf_text
from vigia.sources.base import RawItem, Source, con_reintento

logger = logging.getLogger(__name__)

NOVEDADES_URL = (
    "https://www.comunidad.madrid/educacion/"
    "novedades-direccion-general-recursos-humanos"
)
BASE_URL = "https://www.comunidad.madrid"
ENTRADA_CSS = ".text-editor--content p"
HTTP_TIMEOUT = 30

_FECHA_RE = re.compile(r"^\s*(\d{2})/(\d{2})/(\d{4})")
_PERFIL_RE = re.compile(r"interin|extraordinari|secundaria|idiomas|traslad")
_FUERA_RE = re.compile(
    r"catedraticos de musica|artes escenicas|maestros|inspector|asesor"
    r"|administracion y servicios|libre designacion|huelga|elecciones sindicales"
)

# Listados de nuevos aspirantes de las listas extraordinarias.
_LISTADO_RE = re.compile(r"nuevos aspirantes admitidos")
_ESPECIALIDAD_RE = re.compile(r"Especialidad:\s*(\d{6})\s*-\s*([^\n]+)")
# Código, nombre y cómo reconocerla también por el nombre: las plazas bilingües
# llevan otro código (590835 es «Educación Física/Inglés»).
_DEL_PERFIL = (
    ("590005", "Geografía e Historia", "geograf"),
    ("592006", "Español para Extranjeros", "extranjeros"),
)
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre")
_RESOLUCION_RE = re.compile(
    r"resolucion de (\d{1,2}) de (" + "|".join(_MESES) + r") de (\d{4})")
# La novedad sale el día de la resolución o el siguiente.
_DIAS_HASTA_NOVEDAD = 10


class NovedadesRRHHSource(Source):
    name = "novedades_rrhh"
    probe_url = NOVEDADES_URL

    def probe_content_count(self) -> int:
        return self._probe_count_selector(NOVEDADES_URL, ENTRADA_CSS)

    def fetch(self, since_date: date) -> list[RawItem]:
        try:
            resp = requests.get(
                NOVEDADES_URL, headers=self._default_headers(), timeout=HTTP_TIMEOUT
            )
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("Novedades RRHH error: %s", exc)
            self.last_errors.append(str(exc))
            return []
        items = self._parse(resp.content, since_date)
        for item in items:
            if _LISTADO_RE.search(normalize(item.title)):
                item.text = f"{item.text}\n\n{self._especialidades(item)}"
        logger.info("Novedades RRHH: %d novedades del perfil en rango", len(items))
        return items

    def _get(self, url: str) -> bytes:
        resp = con_reintento(lambda: requests.get(
            url, headers=self._default_headers(), timeout=HTTP_TIMEOUT))
        resp.raise_for_status()
        return resp.content

    def _especialidades(self, item: RawItem) -> str:
        """Frase para la IA con las especialidades de los listados de `item`,
        leídas de sus PDF."""
        try:
            pdfs = _pdfs_del_listado(self._get(item.url), item.date)
            if not pdfs:
                raise ValueError("no se encuentran los PDF en la página")
            halladas: dict[str, str] = {}
            for url in pdfs:
                deeste = dict(_ESPECIALIDAD_RE.findall(extract_pdf_text(self._get(url))))
                if not deeste:
                    raise ValueError(f"PDF sin especialidades legibles: {url}")
                halladas.update(deeste)
        except Exception as exc:
            logger.warning("Novedades RRHH: listado sin leer (%s): %s", item.date, exc)
            self.last_errors.append(f"listado sin leer: {exc}")
            return ("NO SE HAN PODIDO LEER los listados: no se sabe si están Geografía "
                    "e Historia (590005) o Español para Extranjeros (592006).")
        logger.info("Novedades RRHH: listado del %s con %d especialidades: %s",
                    item.date, len(halladas), ", ".join(sorted(halladas)))
        veredicto = " ".join(
            f"{nombre} ({cod}) {'SÍ' if _esta(cod, clave, halladas) else 'NO'} "
            "está en los listados."
            for cod, nombre, clave in _DEL_PERFIL)
        lista = "; ".join(f"{c} {n.strip()}" for c, n in sorted(halladas.items()))
        return (f"{veredicto} Especialidades de estos listados, leídas de sus PDF "
                f"({len(halladas)}): {lista}.")

    def _parse(self, content: bytes, since_date: Optional[date]) -> list[RawItem]:
        """Página → RawItems de novedades del perfil. Sin red."""
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(content, "lxml")
        items: list[RawItem] = []
        for p in soup.select(ENTRADA_CSS):
            enlace = p.find("a", href=True)
            m = _FECHA_RE.match(p.get_text(" ", strip=True))
            if enlace is None or m is None:
                continue
            try:
                fecha = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            except ValueError:
                continue
            if since_date is not None and fecha < since_date:
                continue
            titulo = enlace.get_text(" ", strip=True)
            href = enlace["href"].strip()
            url = href if href.startswith("http") else BASE_URL + href
            texto_norm = normalize(f"{titulo} {href}")
            if not _PERFIL_RE.search(texto_norm) or _FUERA_RE.search(texto_norm):
                continue
            items.append(RawItem(
                source=self.name,
                url=url,
                title=f"{titulo} ({fecha.strftime('%d/%m/%Y')})",
                date=fecha,
                text="Novedad de la Dirección General de Recursos Humanos, "
                     "Consejería de Educación de la Comunidad de Madrid "
                     "(profesorado docente).",
            ))
        return items


def _esta(codigo: str, clave: str, halladas: dict[str, str]) -> bool:
    return codigo in halladas or any(clave in normalize(n) for n in halladas.values())


def _pdfs_del_listado(content: bytes, novedad: date) -> list[str]:
    """Los PDF de admitidos, no admitidos y condicionales de la resolución que
    anuncia una novedad del día `novedad`: la más reciente hasta ese día.

    No depende de en qué apartado esté (la última empieza arriba y pasa luego al
    histórico): cada enlace es de la última «Resolución de…» que lo precede.
    """
    from bs4 import BeautifulSoup

    grupos: dict[date, list[str]] = {}
    actual: Optional[date] = None
    for a in BeautifulSoup(content, "lxml").find_all("a", href=True):
        texto = normalize(a.get_text(" ", strip=True))
        m = _RESOLUCION_RE.search(texto)
        if m:
            actual = date(int(m.group(3)), _MESES.index(m.group(2)) + 1, int(m.group(1)))
        elif actual and re.match(r"(no )?admitidos", texto):
            urls = grupos.setdefault(actual, [])
            url = urljoin(BASE_URL, a["href"].strip())
            if url not in urls:
                urls.append(url)
    validas = [d for d in grupos if 0 <= (novedad - d).days <= _DIAS_HASTA_NOVEDAD]
    return grupos[max(validas)] if validas else []
