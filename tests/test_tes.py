"""
Fuente TES (spec 001, catálogo n.º 9), leída desde su mapa de ofertas.
Offline, con un trozo del mapa real del 19/12/2026.

Fallos que impiden:
- Del 19/11 al 19/12/2026 TES contestó al bot con una comprobación anti-robots
  («Client Challenge») y el log decía «tes 0 raw items, 0 errores»: un mes sin
  ofertas sin que nadie lo viera. Un mapa sin ofertas tiene que ser un error.
- Ofertas de otras lenguas («Teacher of French») colándose.
- Avalancha el primer día (fecha del mapa → ventana).
"""
from datetime import date
from unittest.mock import MagicMock, patch

from vigia.extractor import extract
from vigia_docencia.sources import tes
from vigia_docencia.sources.tes import TesSource


def _url(slug, lastmod):
    return (f"<url><loc>https://www.tes.com/jobs/vacancy/{slug}</loc>"
            f"<lastmod>{lastmod}T08:22:27.503Z</lastmod>"
            "<changefreq>daily</changefreq><priority>0.7</priority></url>")


MAPA = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    + _url("teacher-of-spanish-surrey-2369774", "2026-12-17")
    + _url("teacher-of-french-merton-2369700", "2026-12-17")
    + _url("ms-hs-spanish-teacher-samut-prakan-2370444", "2026-12-19")
    + _url("dp-myp-spanish-teacher-singapore-2362144", "2026-11-20")
    + "</urlset>"
)

RETO_ANTIROBOTS = (
    "<html><head><title>Client Challenge</title></head><body>"
    "JavaScript is disabled in your browser.</body></html>"
)


def _respuesta(texto):
    resp = MagicMock(status_code=200, text=texto)
    resp.raise_for_status = lambda: None
    return resp


def test_solo_espanol_con_titulo_fecha_y_enlace():
    items = TesSource()._parse(MAPA, None)
    assert [i.title for i in items] == [
        "Teacher of spanish surrey",
        "Ms hs spanish teacher samut prakan",
        "Dp myp spanish teacher singapore",
    ]
    assert items[0].date == date(2026, 12, 17)
    assert items[0].url == "https://www.tes.com/jobs/vacancy/teacher-of-spanish-surrey-2369774"


def test_ventana_y_extractor():
    items = TesSource()._parse(MAPA, date(2026, 12, 16))
    assert [i.title for i in items] == [
        "Teacher of spanish surrey", "Ms hs spanish teacher samut prakan",
    ]
    assert all(extract(i) is not None for i in items)


def test_mapa_sin_ofertas_cuenta_como_error():
    src = TesSource()
    with patch.object(tes.requests, "get", return_value=_respuesta(RETO_ANTIROBOTS)):
        assert src.fetch(date(2026, 12, 16)) == []
    assert src.last_errors, "un mapa sin ofertas debe dejar un error en el log"


def test_mapa_normal_no_deja_error():
    src = TesSource()
    with patch.object(tes.requests, "get", return_value=_respuesta(MAPA)):
        assert len(src.fetch(date(2026, 12, 16))) == 2
    assert src.last_errors == []


def test_probe_cuenta_las_ofertas_del_mapa():
    with patch.object(tes.requests, "get", return_value=_respuesta(MAPA)):
        assert TesSource().probe_content_count() == 4
    with patch.object(tes.requests, "get", return_value=_respuesta(RETO_ANTIROBOTS)):
        assert TesSource().probe_content_count() == 0


def test_las_18_ofertas_rescatadas_salen_aunque_sean_antiguas_y_con_su_plazo():
    """Se publicaron del 19/11 al 18/12/2026, con la fuente rota, y cierran en
    enero. Laureano, 22/12/2026."""
    assert len(tes.RESCATE) == 18
    assert all(plazo.endswith("/01/2027") for plazo, _ in tes.RESCATE.values())
    mapa = _url("spanish-teacher-myanmar-2365031", "2026-12-02") + _url(
        "dp-myp-spanish-teacher-singapore-2362144", "2026-11-20")
    (item,) = TesSource()._parse(mapa, date(2026, 12, 21))
    assert "hasta el 07/01/2027" in item.text and "Yangon" in item.text
    assert item.extra["volver_a_resumir"] == tes.RESUMIR_OTRA_VEZ
    assert extract(item) is not None
