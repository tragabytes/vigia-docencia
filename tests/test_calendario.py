"""El calendario de este bot: lo que ninguna fuente trae (spec 009 del núcleo)."""
from datetime import date

from vigia_docencia.profile import PERFIL_DOCENCIA


def test_las_fechas_se_entienden_y_las_claves_no_se_repiten():
    citas = PERFIL_DOCENCIA.calendario
    assert "fulbright-lectores" in {c.clave for c in citas}
    assert len({c.clave for c in citas}) == len(citas)
    for c in citas:
        date.fromisoformat(f"2027-{c.dia}")
        assert c.url.startswith("https://")
