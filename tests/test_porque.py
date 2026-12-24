"""«¿Por qué me llega?» en docencia (spec 006 del núcleo): lo que no explican sus palabras.

Los portales de español publican ofertas sin nombrar el idioma en el título, y TES no se
deja leer: ahí la razón es el portal. Y una convocatoria de Secundaria decía «Porque dice
«Secundaria»», que no explica nada.
"""
from __future__ import annotations

from datetime import date, datetime

import pytest

from vigia import procesos
from vigia.storage import Item


@pytest.mark.parametrize("fuente,titulo,porque,cita", [
    ("todoele", "Ersatzlehrkraft an einer kooperativen Gesamtschule",
     "está en TodoELE, que solo publica trabajo de español", True),
    ("todoele", "Instructor of Spanish", "está en TodoELE, que solo publica trabajo de español", True),
    ("todoele", "Teacher of Spanish", "dice «Teacher of Spanish»", True),
    # El título de TES lo escribe el bot con la dirección de la oferta: no se cita.
    ("tes", "Secondary teacher united arab emirates",
     "está en TES, donde busco ofertas para enseñar español", False),
    ("boe", "Cuerpo de Catedráticos de Enseñanza Secundaria. Geografía e Historia",
     "dice «Geografía e Historia»", True),
    ("boe", "Proceso selectivo para acceso al Cuerpo de Catedráticos de Enseñanza Secundaria",
     "es de profesorado de Secundaria", True),
])
def test_por_que_llega(fuente, titulo, porque, cita):
    item = Item(source=fuente, url="https://x.es/1", titulo=titulo, fecha=date(2026, 12, 22),
                categoria="oposicion", first_seen_at=datetime(2026, 12, 22, 9))
    item.extra = {}
    q = procesos.montar([item])["porque"]
    assert q["p"] == f"Porque {porque}." and bool(q["c"]) is cita
