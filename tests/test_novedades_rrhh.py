"""
Fuente Novedades de RRHH de Educación de la Comunidad de Madrid (spec 001,
catálogo n.º 4). Offline, con entradas reales del 16/10/2026.

Fallos que impiden:
- perder la segunda y siguientes publicaciones de un listado semanal que repite
  título y enlace (dedup por url+título): la fecha va en el título;
- ruido de catedráticos de Música, maestros, PAS…;
- pérdida silenciosa si la página cambia (probe con conteo).
"""
from datetime import date
from unittest.mock import MagicMock, patch

from vigia.extractor import extract
from vigia_docencia.sources.novedades_rrhh import NovedadesRRHHSource

_P = '<p>{f}<br><a href="{h}"><strong>{t}</strong></a></p>'
_PAGINA = ("<div class='text-editor--content'>" + "".join(_P.format(f=f, h=h, t=t) for f, h, t in [
    ("06/10/2026", "/educacion/listas-extraordinarias#admision-determinadas-especialidades",
     "Listas extraordinarias de interinos permanentemente abiertas. Listas de nuevos aspirantes admitidos y no admitidos en determinadas especialidades."),
    ("29/09/2026", "/educacion/listas-extraordinarias#admision-determinadas-especialidades",
     "Listas extraordinarias de interinos permanentemente abiertas. Listas de nuevos aspirantes admitidos y no admitidos en determinadas especialidades."),
    ("14/10/2026", "/educacion/listas-extraordinarias-catedraticos-musica-artes-escenicas#admision",
     "Listas extraordinarias de interinos permanentemente abiertas en especialidades del Cuerpo de Catedráticos de Música y Artes Escénicas."),
    ("15/10/2026", "/educacion/listas-interinos-docentes-2026-2027#maestros",
     "Formación de las listas de aspirantes a desempeñar puestos docentes en régimen de interinidad durante el curso 2026-2027."),
    ("13/10/2026", "https://www.bocm.es/boletin/CM_Orden_BOCM/2026/10/13/BOCM-20261013-31.PDF",
     "Procedimiento selectivo para ingreso y accesos a los Cuerpos de Profesores de Secundaria, FP y RE. Emplazamiento."),
    ("16/10/2026", "/educacion/asesores-formacion-2026#admision",
     "Concurso de méritos para puestos de Asesor de Formación. Listados provisionales de admitidos."),
]) + "</div>").encode("utf-8")


def _parse(since=None):
    return NovedadesRRHHSource()._parse(_PAGINA, since)


def test_el_mismo_listado_en_dos_semanas_son_dos_novedades():
    listados = [i for i in _parse() if "nuevos aspirantes" in i.title]
    assert len(listados) == 2
    assert len({(i.url, i.title) for i in listados}) == 2
    assert {i.date for i in listados} == {date(2026, 10, 6), date(2026, 9, 29)}


def test_fuera_musica_maestros_y_asesores():
    titulos = " ".join(i.title for i in _parse())
    assert "Catedráticos de Música" not in titulos
    assert "Asesor de Formación" not in titulos
    assert "2026-2027" not in titulos          # la de #maestros


def test_entran_secundaria_y_listas_y_pasan_el_extractor():
    items = _parse()
    assert any("Profesores de Secundaria" in i.title for i in items)
    assert items and all(extract(i) is not None for i in items)


def test_url_absoluta_y_ventana():
    items = _parse(since=date(2026, 10, 1))
    assert all(i.date >= date(2026, 10, 1) for i in items)
    assert all(i.url.startswith("https://") for i in items)


def test_probe_da_cero_si_cambia_la_estructura():
    resp = MagicMock(status_code=200, text="<html><body><main>rediseño</main></body></html>")
    resp.raise_for_status = lambda: None
    with patch("vigia.sources.base.requests.get", return_value=resp):
        assert NovedadesRRHHSource().probe_content_count() == 0


# --- listados de nuevos aspirantes: la especialidad va dentro de los PDF ----

# Casi cada semana llegaba un aviso «relevancia probable, sin confirmar» de unos
# listados sin ninguna de las dos especialidades: la IA recibe la página sin los
# enlaces y no podía abrirlos. Enlaces y nombres reales del 22/12/2026.
_LISTAS = """
<h3>Resolución de 24 de noviembre de 2026</h3>
<a href="https://sede/res24.pdf">Resolución de 24 de noviembre de 2026</a>
<a href="https://sede/adm24.pdf">admitidos</a><a href="https://sede/no24.pdf">no admitidos</a>
<a href="https://sede/con24.pdf">admitidos condicionalmente</a>
<a href="https://sede/res16.pdf">Resolución de 16 de noviembre de 2026</a>
<a href="https://sede/adm16.pdf">admitidos</a>
<a href="https://sede/res13.pdf">Resolución de 13 de julio de 2026</a>
<a href="https://sede/mer.pdf">méritos de admitidos</a>""".encode("utf-8")


def _listado(fecha, especialidades):
    """Pasa `fetch` con esos PDF; devuelve (texto del item, PDF pedidos, errores)."""
    pagina = ("<div class='text-editor--content'>" + _P.format(
        f=fecha, h="/educacion/listas#listados",
        t="Listas extraordinarias de interinos permanentemente abiertas. Listas de "
          "nuevos aspirantes admitidos y no admitidos en determinadas especialidades.",
    ) + "</div>").encode("utf-8")
    pedidos = []

    def _get(url, **kw):
        if url.startswith("https://sede/"):
            pedidos.append(url)
            return MagicMock(content=url.encode())
        return MagicMock(content=_LISTAS if "#listados" in url else pagina)

    def _pdf(contenido):
        return "".join(f"Cuerpo: 590\nEspecialidad: {e}\nDNI\n" for e in especialidades)

    src = NovedadesRRHHSource()
    with patch("vigia_docencia.sources.novedades_rrhh.requests.get", side_effect=_get), \
         patch("vigia_docencia.sources.novedades_rrhh.extract_pdf_text", side_effect=_pdf):
        (item,) = src.fetch(date(2026, 11, 1))
    return item.text, pedidos, src.last_errors


def test_dice_que_no_estan_y_lee_solo_los_pdf_de_esa_resolucion():
    texto, pedidos, errores = _listado(
        "24/11/2026", ["590006 - MATEMÁTICAS", "592011 - INGLÉS"])
    assert "(590005) NO está" in texto and "(592006) NO está" in texto
    assert "590006 MATEMÁTICAS" in texto
    assert pedidos == [f"https://sede/{p}24.pdf" for p in ("adm", "no", "con")]
    assert errores == []
    # La novedad del 17/11 anunciaba la resolución del 16, no la última.
    assert _listado("17/11/2026", ["590006 - MATEMÁTICAS"])[1] == ["https://sede/adm16.pdf"]


def test_dice_que_si_esta_tambien_en_la_version_bilingue():
    texto, _, _ = _listado("24/11/2026", ["592006 - ESPAÑOL PARA EXTRANJEROS"])
    assert "(592006) SÍ está" in texto and "(590005) NO está" in texto
    texto, _, _ = _listado("24/11/2026", ["590899 - GEOGRAFÍA E HISTORIA/INGLÉS"])
    assert "(590005) SÍ está" in texto


def test_si_no_se_pueden_leer_lo_dice_en_vez_de_descartar():
    for fecha, especialidades in (("24/11/2026", []), ("10/12/2026", ["590006 - X"])):
        texto, _, errores = _listado(fecha, especialidades)
        assert "NO SE HAN PODIDO LEER" in texto
        assert "NO está" not in texto and errores
