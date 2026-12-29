"""La lista de lo que no encaja (`VIGIA_NO_ENCAJA`, en daily.yml) se entiende.

Un código mal escrito apaga la función entera, y solo lo diría el log.
"""
import re
from pathlib import Path

from vigia import no_encaja

DAILY = Path(__file__).parents[1] / ".github" / "workflows" / "daily.yml"


def _lista() -> str:
    texto = DAILY.read_text(encoding="utf-8")
    bloque = re.search(r"VIGIA_NO_ENCAJA: >-\n((?: {12}\S.*\n)+)", texto)
    return " ".join(bloque.group(1).split())


def test_la_lista_del_daily_se_entiende_y_separa(monkeypatch):
    monkeypatch.setenv(no_encaja.VARIABLE, _lista())
    no_encaja._codigos.cache_clear()
    assert no_encaja.motivo("Lecturer", ["Doctorado en Español"], "ele") == "piden doctorado"
    assert no_encaja.motivo("Profesor", ["Inglés C1"], "ele") == "piden inglés C1"
    assert no_encaja.motivo("Profesor", ["Máster de ELE"], "ele") is None
