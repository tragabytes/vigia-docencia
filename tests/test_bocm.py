"""
BOCM docente: qué ediciones se leen.

Fallos que impide: el boletín del viernes 11/12/2026 no se leyó nunca (falló el
feed RSS del que dependía saber la dirección de cada edición) y los sábados no
se miraban.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

import pytest
import requests

from vigia.sources import base
from vigia_docencia.sources import bocm
from vigia_docencia.sources.bocm import BOCMSource

XML = """<sumario><metadatos><identificador>BOCM-{ymd}</identificador></metadatos>
<diario><seccion nombre="I. COMUNIDAD DE MADRID"><organismo
 nombre="CONSEJERÍA DE EDUCACIÓN, CIENCIA Y UNIVERSIDADES"><disposicion>
  <identificador>BOCM-{ymd}-1</identificador>
  <titulo>{titulo}</titulo>
  <url_html>https://www.bocm.es/bocm-{ymd}-1</url_html>
  <url_pdf>https://www.bocm.es/1.PDF</url_pdf>
</disposicion></organismo></seccion></diario></sumario>"""


class _Hoy(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 14)  # lunes


@pytest.fixture(autouse=True)
def _entorno(monkeypatch):
    monkeypatch.setattr(base, "_ESPERAS_REINTENTO", (0, 0))
    monkeypatch.setattr(bocm, "date", _Hoy)


def _web(titulo="Concurso de traslados de Profesores de Enseñanza Secundaria", sin=()):
    """Web de mentira que, como la real, sirve la edición por la fecha."""
    pedidas = []

    def get(url, **_):
        ymd = url.split("BOCM-")[1][:8]
        pedidas.append(ymd)
        cuerpo = XML.format(ymd=ymd, titulo=titulo)
        r = MagicMock(status_code=404 if ymd in sin else 200, content=cuerpo.encode())
        r.raise_for_status = lambda: None
        return r

    return patch("vigia_docencia.sources.bocm.requests.get", side_effect=get), pedidas


def test_lee_cada_dia_de_lunes_a_sabado_con_su_fecha():
    web, pedidas = _web()
    with web:
        src = BOCMSource()
        items = src.fetch(date(2026, 12, 11))
    assert pedidas == ["20261211", "20261212", "20261214"]
    assert [i.date.day for i in items] == [11, 12, 14]
    assert src.last_errors == []


def test_el_que_no_se_pudo_leer_se_vuelve_a_pedir():
    """El jueves 24/12/2026 el BOCM no contestó en todo el día: sin esto, el lunes ya
    no se miraría (el núcleo dice cuáles faltan en `pendientes`)."""
    web, pedidas = _web()
    with web:
        src = BOCMSource()
        src.pendientes = (date(2026, 12, 3),)
        items = src.fetch(date(2026, 12, 14))
    assert pedidas == ["20261203", "20261214"] and len(items) == 2
    assert BOCMSource.por_dias


def test_un_festivo_sin_boletin_no_es_error():
    web, _ = _web(sin=("20261214",))
    with web:
        src = BOCMSource()
        assert src.fetch(date(2026, 12, 14)) == []
        assert src.last_errors == []
        assert src.probe_content_count() == 1  # mira el último que hubo


def test_un_corte_suelto_no_pierde_el_dia():
    web, _ = _web()
    with web as get:
        real = get.side_effect
        fallos = iter([requests.ConnectionError("reset")])

        def con_corte(url, **k):
            for exc in fallos:
                raise exc
            return real(url, **k)

        get.side_effect = con_corte
        src = BOCMSource()
        assert len(src.fetch(date(2026, 12, 14))) == 1
    assert src.last_errors == []


def test_si_la_web_devuelve_otra_edicion_es_error_y_no_un_cero():
    r = MagicMock(status_code=200, content=XML.format(ymd="20261211", titulo="x").encode())
    with patch("vigia_docencia.sources.bocm.requests.get", return_value=r):
        src = BOCMSource()
        assert src.fetch(date(2026, 12, 14)) == []
    assert len(src.last_errors) == 1


def test_un_pdf_que_no_se_puede_leer_queda_como_error():
    web, _ = _web(titulo="Resolución por la que se aprueba convocatoria de plazas")
    with web, patch.object(
        BOCMSource, "_extract_pdf_text", side_effect=requests.ConnectionError("reset")
    ):
        src = BOCMSource()
        assert src.fetch(date(2026, 12, 14)) == []
    assert "PDF sin leer" in src.last_errors[0]


def test_los_pdfs_se_piden_con_la_pausa_que_pide_la_web(monkeypatch):
    """robots.txt de bocm.es: `Crawl-delay: 10`. Entre PDFs, no antes del primero."""
    pausas = []
    monkeypatch.setattr(bocm.time, "sleep", pausas.append)
    uno = XML.format(ymd="20261214", titulo="Convocatoria de plazas")
    ini, fin = uno.index("<disposicion>"), uno.index("</disposicion>") + 14
    dos = uno[:fin] + uno[ini:fin].replace("-1<", "-2<") + uno[fin:]
    with patch.object(BOCMSource, "_extract_pdf_text", return_value="") as pdf:
        BOCMSource()._parse_contenido(dos.encode(), date(2026, 12, 14))
    assert pdf.call_count == 2
    assert pausas == [bocm.PAUSA_PDF_S]
