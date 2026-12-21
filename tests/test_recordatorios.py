"""
Recordatorios de cierre de plazo solo para procesos públicos (Laureano,
21/12/2026; D70-D72 de vigia-core).

Fallos que impiden estos tests:
- Que vuelvan los recordatorios de ofertas de colegios o de ELE (hasta 71 en
  un día en noviembre).
- Que una oposición, una bolsa, un traslado, un lectorado o unos auxiliares de
  conversación se queden sin recordatorio.
"""
from vigia_docencia.profile import PERFIL_DOCENCIA


def test_las_ofertas_no_dan_recordatorios():
    assert set(PERFIL_DOCENCIA.deadline_reminder_excluded_types) == {"privada", "ele"}


def test_los_procesos_publicos_si():
    publicos = {
        "oposicion", "bolsa", "concurso_traslados", "interinaje",
        "lectorado", "auxiliar",
    }
    assert publicos <= set(PERFIL_DOCENCIA.valid_process_types)
    assert not publicos & set(PERFIL_DOCENCIA.deadline_reminder_excluded_types)
