"""
Fuente BOCM del perfil docente: sumario XML del día + descarga selectiva de PDFs.

Estrategia:
  1. Pedir el XML de cada día POR LA FECHA. La web ignora el número de edición
     de la URL: con cualquiera devuelve la edición de esa fecha, y 404 si ese
     día no hubo (comprobado el 22/12/2026). Antes se sacaban las ediciones de
     `boletines.rss` y `sumarios.rss`; el segundo no enlaza ninguna y, si
     fallaba el primero, el día quedaba a cero sin leerse (9/11, 2/12 y 12/12).
     El boletín del viernes 11/12/2026 no se leyó nunca por eso.
  2. Filtrar las disposiciones cuyo título mencione profesorado, educación o los
     cuerpos docentes.
  3. Para títulos ambiguos de Consejería de Educación o universidades, descargar
     el PDF y extraer el texto.

Fuente CUSTOM del perfil docente (vigia-docencia): se registra en
`extra_sources={"bocm": BOCMSource}` del perfil y sobrescribe a la del core. No
hereda de ella a propósito: importar la del core desde el perfil la cargaría
antes de fijarlo, con las palabras clave de enfermería (regla 7 del núcleo).
"""
from __future__ import annotations

import logging
import time
from datetime import date, timedelta
from xml.etree import ElementTree as ET

import requests

from vigia.config import normalize
from vigia.sources._pdf import download_and_extract_pdf
from vigia.sources.base import RawItem, Source, con_reintento

logger = logging.getLogger(__name__)

BOCM_ULTIMO_BOLETIN = "https://www.bocm.es/ultimo-boletin.xml"

BOCM_XML_URL = (
    "https://www.bocm.es/boletin/CM_Boletin_BOCM/{year}/{month:02d}/{day:02d}/"
    "BOCM-{year}{month:02d}{day:02d}{num:03d}.xml"
)

# Segundos entre un PDF y el siguiente: lo que pide la web en su robots.txt.
PAUSA_PDF_S = 10

# Organismos que justifican descargar el PDF para inspeccionar el cuerpo
# cuando el título del sumario es ambiguo pero el contexto sugiere docencia.
EDUCATION_ORGS = [
    "consejeria de educacion",
    "consejeria de educacion ciencia",
    "direccion general de recursos humanos",
    "direccion general de educacion",
    "direccion general de bilinguismo",
    "viceconsejeria de educacion",
    # Universidades públicas Madrid
    "universidad complutense",
    "universidad autonoma de madrid",
    "universidad carlos iii",
    "universidad rey juan carlos",
    "universidad politecnica",
    # Ayuntamientos noroeste (informe.md)
    "ayuntamiento de alcobendas",
    "ayuntamiento de san sebastian",
    "ayuntamiento de tres cantos",
    "ayuntamiento de las rozas",
    "ayuntamiento de majadahonda",
    "ayuntamiento de pozuelo",
    "ayuntamiento de boadilla",
    "ayuntamiento de torrelodones",
    "ayuntamiento de collado villalba",
    "ayuntamiento de villanueva de la canada",
    "ayuntamiento de galapagar",
    "ayuntamiento de hoyo de manzanares",
]

# Palabras que disparan descarga de PDF si el organismo es relevante
PDF_TRIGGER_WORDS = [
    "concurso de meritos",
    "proceso selectivo",
    "convocatoria proceso selectivo",
    "convocatoria",
    "bolsa de empleo",
    "bolsa de trabajo",
    "lista extraordinaria",
    "listas extraordinarias",
    "interinidad",
    "interino",
]

# Para el match rápido en título antes de descargar body
TITLE_FAST_KEYWORDS = [
    "profesor",
    "docente",
    "secundaria",
    "cuerpo 0590",
    "cuerpo 0592",
    "geografia e historia",
    "interinidad",
    "interino",
    "lectorad",
    "auxiliar de conversacion",
    "espanol para extranjeros",
    " ele ",
    "escuelas oficiales de idiomas",
    "concurso de traslados",
    "educacion",
]


class BOCMSource(Source):
    name = "bocm"
    probe_url = BOCM_ULTIMO_BOLETIN

    def fetch(self, since_date: date) -> list[RawItem]:
        items: list[RawItem] = []
        for delta in range((date.today() - since_date).days + 1):
            target = since_date + timedelta(days=delta)
            if target.weekday() == 6:
                continue  # el BOCM sale de lunes a sábado
            try:
                content = self._fetch_edicion(target)
                if content is None:
                    logger.info("BOCM: sin edición para %s", target)
                    continue
                items.extend(self._parse_contenido(content, target))
            except Exception as exc:
                logger.warning("BOCM %s error: %s", target, exc)
                self.last_errors.append(f"{target}: {exc}")
        return items

    def _fetch_edicion(self, target: date) -> bytes | None:
        """XML del sumario de `target`, o None si ese día no hubo boletín."""
        url = BOCM_XML_URL.format(
            year=target.year, month=target.month, day=target.day, num=1,
        )
        resp = con_reintento(lambda: requests.get(
            url, headers=self._default_headers(), timeout=30,
        ))
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        if f"BOCM-{target:%Y%m%d}".encode() not in resp.content[:1000]:
            raise ValueError("la web devolvió otra cosa en vez del sumario de ese día")
        return resp.content

    def probe_content_count(self) -> int:
        """Anuncios de la última edición, pedida por la fecha como en `fetch`.

        Si la web dejara de servirla así, `fetch` diría «sin edición» cada día
        sin dar error; esto lo saca en el probe. Mira una semana atrás para que
        un puente no parezca una avería."""
        for dias in range(8):
            content = self._fetch_edicion(date.today() - timedelta(days=dias))
            if content is not None:
                return sum(1 for _ in ET.fromstring(content).iter("disposicion"))
        return 0

    def _parse_contenido(self, content: bytes, target: date) -> list[RawItem]:
        try:
            root = ET.fromstring(content)
        except ET.ParseError as exc:
            logger.error("BOCM: error parseando el XML de %s: %s", target, exc)
            self.last_errors.append(f"{target}: XML ilegible ({exc})")
            return []

        items: list[RawItem] = []
        seen_ids: set[str] = set()

        abiertos = 0
        for disp in root.iter("disposicion"):
            id_elem = disp.find("identificador")
            if id_elem is None:
                continue
            item_id = id_elem.text or ""
            if item_id in seen_ids:
                continue
            seen_ids.add(item_id)

            titulo_elem = disp.find("titulo")
            titulo = (titulo_elem.text or "").strip() if titulo_elem is not None else ""
            # Algunos títulos llegan con un encabezado corto antes de '•'
            if "•" in titulo or "\n" in titulo:
                titulo = titulo.replace("•", "\n").split("\n", 1)[-1].strip()

            url_html_elem = disp.find("url_html")
            url_html = (url_html_elem.text or "") if url_html_elem is not None else ""
            url_pdf_elem = disp.find("url_pdf")
            url_pdf = (url_pdf_elem.text or "") if url_pdf_elem is not None else ""

            org_name = self._find_organismo(root, item_id)
            titulo_norm = normalize(titulo)
            has_fast_kw = any(kw in titulo_norm for kw in TITLE_FAST_KEYWORDS)

            pdf_text = ""
            if not has_fast_kw and url_pdf:
                org_norm = normalize(org_name)
                is_education_org = any(kw in org_norm for kw in EDUCATION_ORGS)
                has_trigger = any(kw in titulo_norm for kw in PDF_TRIGGER_WORDS)
                if is_education_org and has_trigger:
                    if abiertos:
                        time.sleep(PAUSA_PDF_S)
                    abiertos += 1
                    try:
                        pdf_text = con_reintento(
                            lambda: self._extract_pdf_text(url_pdf)
                        )
                    except Exception as exc:
                        logger.warning("BOCM: PDF sin leer %s: %s", url_pdf, exc)
                        self.last_errors.append(f"{target}: PDF sin leer {url_pdf}")

            combined = f"{titulo} {pdf_text}"
            if not any(kw in normalize(combined) for kw in TITLE_FAST_KEYWORDS):
                continue

            items.append(
                RawItem(
                    source=self.name,
                    url=url_html or url_pdf,
                    title=titulo,
                    date=target,
                    text=pdf_text,
                )
            )

        return items

    def _find_organismo(self, root: ET.Element, item_id: str) -> str:
        """Busca el nombre del organismo para un item_id dado."""
        for org in root.iter("organismo"):
            for disp in org:
                id_e = disp.find("identificador")
                if id_e is not None and id_e.text == item_id:
                    return org.get("nombre", "")
        return ""

    def _extract_pdf_text(self, pdf_url: str) -> str:
        """Texto completo del PDF (los de una disposición pesan 200-500 KB)."""
        return download_and_extract_pdf(
            pdf_url,
            headers=self._default_headers(),
            timeout=30,
            max_pages=None,
        )
