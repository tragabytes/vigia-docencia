"""
Spec 011 del núcleo: lo que no se pregunta a la IA, y lo que ya estaba abierto al encender
un portal.

Fallos que impide:
- el 4/11/2026 llegaron 12 concursos de traslados de otras comunidades;
- ofertas de TodoELE sin fecha de cierre, o con un día de más, teniéndola en su campo;
- TES estuvo un mes sin leerse y al volver solo miró los tres últimos días.
"""
import re
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest

from vigia.config import normalize
from vigia.plazos import fecha_de_ficha
from vigia_docencia.profile import PERFIL_DOCENCIA
from vigia_docencia.sources import tes, todoele
from vigia_docencia.sources.colegios_es import ColegiosEsSource
from vigia_docencia.sources.colejobs import ColejobsSource
from vigia_docencia.sources.tes import TesSource
from vigia_docencia.sources.todoele import TodoEleSource

HOY = date.today()
VENTANA = HOY - timedelta(days=3)
HACE_UN_MES = HOY - timedelta(days=30)


# --- traslados: Madrid y el Ministerio, como dice el alcance ----------------

def _descartado(titulo, departamento):
    return any(re.search(d.titulo, normalize(titulo))
               and re.search(d.departamento, normalize(departamento))
               for d in PERFIL_DOCENCIA.descartes)


_TRASLADOS = ("Resolución de 26 de octubre de 2026, de la Consejería de Educación, por la que se "
              "publica la convocatoria de concursos de traslados de ámbito estatal")


# Los nombres, como los escribe el BOE.
@pytest.mark.parametrize("departamento, fuera", [
    ("Comunidad Autónoma de Andalucía", True),
    ("Comunidad Autónoma de las Illes Balears", True),
    ("Comunidad de Castilla y León", True),
    ("Comunitat Valenciana", True),
    ("Comunidad Foral de Navarra", True),
    ("Comunidad de Madrid", False),
    ("Ministerio de Educación, Formación Profesional y Deportes", False),
])
def test_solo_valen_los_traslados_de_madrid_y_del_ministerio(departamento, fuera):
    assert _descartado(_TRASLADOS, departamento) is fuera
    # Valencia no escribe «concurso».
    assert _descartado("Se publica la convocatoria de traslados de ámbito estatal",
                       departamento) is fuera
    assert not _descartado("Convocatoria de lectorados de español", departamento)


# --- TodoELE: la fecha de su campo ------------------------------------------

def _fila(limite):
    return f"""<table class="views-table"><tbody><tr>
    <td class="views-field-title"><a href="/ofertas-trabajo/x">Spanish teacher</a></td>
    <td class="views-field-name-1">China</td>
    <td><time datetime="{limite}T12:00:00Z">-</time></td></tr></tbody></table>""".encode()


def test_la_fecha_del_listado_llega_a_la_ficha_aunque_no_se_abra_la_oferta():
    item, = TodoEleSource()._parse_rows(_fila("2027-01-04"))
    assert fecha_de_ficha(item.text, PERFIL_DOCENCIA.fecha_en_ficha["todoele"]) == date(2027, 1, 4)


# --- lo que ya estaba abierto -----------------------------------------------

def _tes(leidos):
    mapa = "".join(
        f"<url><loc>https://www.tes.com/jobs/vacancy/teacher-of-spanish-{lugar}</loc>"
        f"<lastmod>{f}</lastmod></url>"
        for lugar, f in (("kent-1", HOY), ("peru-2", HACE_UN_MES)))
    fuente = TesSource()
    fuente.leidos = leidos
    with patch.object(tes.requests, "get", return_value=MagicMock(text=mapa)):
        return [i.title for i in fuente.fetch(VENTANA)], fuente


def test_tes_al_volver_de_una_averia_lee_desde_la_ultima_vez():
    assert _tes({"tes": HOY - timedelta(days=1)})[0] == ["Teacher of spanish kent"]
    titulos, fuente = _tes({"tes": HACE_UN_MES})
    assert titulos == ["Teacher of spanish kent", "Teacher of spanish peru"]
    assert fuente.leidos_hoy == {"tes"}


def test_un_tes_sin_ofertas_no_se_da_por_leido():
    fuente = TesSource()
    with patch.object(tes.requests, "get", return_value=MagicMock(text="Client Challenge")):
        assert fuente.fetch(VENTANA) == [] and fuente.leidos_hoy == set()


def test_todoele_a_medias_no_se_da_por_leido():
    bien = MagicMock(content=_fila("2027-01-04"), text="", status_code=200)
    for respuestas, leido in (([bien, MagicMock(content=b"")], {"todoele"}),
                              ([bien, TimeoutError("corte")], set())):
        fuente = TodoEleSource()
        with patch.object(todoele.requests, "get", side_effect=respuestas), patch.object(
                TodoEleSource, "_fetch_fechas_alta", return_value={}):
            fuente.fetch(VENTANA)
        assert fuente.leidos_hoy == leido


@pytest.mark.parametrize("clase", [
    TesSource, TodoEleSource, ColejobsSource, ColegiosEsSource])
def test_los_portales_propios_llevan_la_cuenta(clase):
    assert clase().listados() == (clase.name,)
