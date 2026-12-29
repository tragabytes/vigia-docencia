"""
Perfil docente: secundaria Geografía e Historia (especialidad 005) + ELE/EOI
(Cuerpo 0592) + lectorados/auxiliares + colegios privados del noroeste de Madrid.

Portado 1:1 del bot desplegado `alerta-empleo-profe` (su `config.py` y
`enricher.py`), ahora expresado como un `Profile` del núcleo compartido
(vigia-core). El motor de matching es el mismo del core, así que el
comportamiento de extracción se preserva.

Alcance (informe.md): INCLUYE Cuerpo 0590 esp. 005, Cuerpo 0592/ELE, bolsas e
interinidades, traslados, lectorados (AECID/MEFP/Fulbright/Cervantes) y privados
noroeste. EXCLUYE a propósito primaria (0597), universidad/PDI general (solo
universidad en contexto ELE) y roles 100% en inglés.
"""
from __future__ import annotations

from vigia.profile import Cita, Descarte, Motivo, Profile
from vigia.sources.sap_successfactors import SapEmpresa
from vigia.sources.teamtailor import TeamtailorPortal
from vigia.sources.workday import WorkdayPortal
from vigia_docencia.sources.bocm import BOCMSource
from vigia_docencia.sources.cervantes import CervantesSource
from vigia_docencia.sources.colegios_es import ColegiosEsSource
from vigia_docencia.sources.colejobs import ColejobsSource
from vigia_docencia.sources.novedades_rrhh import NovedadesRRHHSource
from vigia_docencia.sources.tes import TesSource
from vigia_docencia.sources.profesoresdeele import ProfesoresDeEleSource
from vigia_docencia.sources.todoele import TodoEleSource

# ---------------------------------------------------------------------------
# Matching — patrones (informe.md, regex maestro docente)
# Texto normalizado antes de aplicar (minúsculas, sin tildes, solo [a-z0-9 ]),
# por eso los patrones no llevan tildes.
# ---------------------------------------------------------------------------

# Match fuerte: cualquiera de estos en el texto normalizado → alerta.
_STRONG_PATTERNS = [
    # --- Especialidad principal (Geografía e Historia) ---
    r"geografia\s+e\s+historia",
    r"especialidad\s+005\b",
    r"\b005\s+geografia",
    # --- Cuerpo 0590 (Profesores de Enseñanza Secundaria) ---
    r"cuerpo\s+0590",
    r"profesor(?:ado|es)?\s+(?:de\s+)?(?:ensenanza\s+)?secundaria",
    r"profesores?\s+de\s+secundaria",
    # --- Cuerpo 0592 (EOI) y especialidad ELE ---
    r"cuerpo\s+0592",
    r"escuelas?\s+oficiales?\s+de\s+idiomas",
    r"\beoi\b",
    r"espanol\s+para\s+extranjeros",
    r"espanol\s+como\s+lengua\s+extranjera",
    r"\bele\b",
    # --- Listas, bolsas, interinidad ---
    r"interinidad",
    r"interin[oa]s?\s+docente",
    r"listas?\s+extraordinaria",
    r"bolsa\s+de\s+empleo.{0,40}docente",
    r"bolsa\s+de\s+(?:trabajo|empleo)\s+(?:de\s+)?(?:profesor|docente)",
    r"bolsa\s+(?:de\s+)?(?:trabajo|empleo).{0,40}(?:secundaria|profesor)",
    r"profesorado\s+interino",
    # --- Concursos de traslados y procesos selectivos docentes ---
    r"concurso\s+de\s+traslados.{0,40}docente",
    r"concurso\s+de\s+traslados.{0,40}(?:profesor|secundaria|cuerpo)",
    r"proceso\s+selectivo.{0,40}(?:profesor|docente|secundaria|cuerpo\s+05)",
    # --- Educación de adultos / compensatoria ---
    r"profesor\s+(?:de\s+)?adultos",
    r"educacion\s+(?:de\s+)?adultos",
    r"educacion\s+compensatoria",
    # --- Lectorados y auxiliares (Cervantes, AECID, MEFP, Fulbright) ---
    r"\blectorad[oa]s?\b",
    r"auxiliar(?:es)?\s+(?:de\s+)?conversacion",
    r"profesor(?:ado|es)?\s+visitante",
    r"profesor(?:ado|es)?\s+(?:de\s+)?espanol\s+(?:en|para)",
    # --- Colegios privados y ELE (alcance del 16/10/2026, spec 001) ---
    # Ofertas de colegios: Historia sola o mezclada con otra materia.
    r"profesor(?:a|es|as)?\b.{0,60}\bhistoria\b",
    r"\bhistoria\b.{0,40}\b(?:eso|bachillerato)\b",
    r"\bciencias\s+sociales\b.{0,40}\b(?:eso|bachillerato|secundaria)\b",
    r"\bsociales\s+humanidades\b",
    r"profesor(?:a|es|as)?\b.{0,40}\b(?:ciencias\s+sociales|humanidades)\b",
    # ELE: títulos en inglés (TodoELE, TES) y "profesor de español".
    r"\bspanish\s+(?:language\s+)?teacher\b",
    r"\bteacher\s+of\s+spanish\b",
    r"profesor(?:a|es|as)?\s+(?:de\s+)?espanol\b",
]

# Match débil: solo si ADEMÁS aparece el confirmador en una ventana de 100 chars.
_WEAK_CONTEXT_PATTERNS = [
    (r"convocatoria",          r"profesor|docente|secundaria|cuerpo\s+05"),
    (r"proceso\s+selectivo",   r"profesor|docente|secundaria|cuerpo\s+05"),
    (r"oposicion(?:es)?",      r"profesor|docente|secundaria|cuerpo\s+05"),
    (r"plazas?",               r"profesor|docente|interino|cuerpo\s+05"),
    (r"consejeria\s+de\s+educacion", r"profesor|docente|interino"),
    (r"ministerio\s+de\s+educacion", r"profesor|docente|cuerpo"),
]

# Falsos positivos a descartar antes de cualquier check:
#   - Maestros (cuerpo 0597, primaria) — no aplica al perfil de secundaria.
#   - Roles totalmente bilingües en inglés (el perfil tiene C1, no nativo).
#   - Universidad pública (PDI / contratado doctor / titular) — proceso
#     diferente a las oposiciones de secundaria.
# OJO: NO se filtran otras especialidades de secundaria (Matemáticas, Física…)
# como FP, porque una convocatoria agrupa varias especialidades y caería una
# que SÍ incluye Geografía e Historia. La precisión la da exigir la especialidad
# en STRONG, no excluir las otras.
_FALSE_POSITIVE_PATTERNS = [
    r"\bmaestros?\b.{0,40}(?:cuerpo\s+0597|infantil|primaria)",
    r"cuerpo\s+0597",
    r"educacion\s+infantil",
    # Roles 100% en inglés. Desde el 16/10/2026 (Laureano, spec 001) los
    # puestos con PARTE de las clases en inglés valen: ya no se descartan
    # "bilingüe … inglés" ni "clases en inglés"; decide el enricher. Los de
    # currículo británico no llegan a pasar (títulos en inglés sin "Spanish").
    # «English Speaking School» es el nombre de un colegio, no el puesto: tumbó
    # un «Teacher of Spanish» del Jumeirah English Speaking School (Dubái, 12/2026).
    r"english\s+(?:teacher|speaking(?!\s+school))",
    # Universidad: PDI, ayudante doctor, profesor contratado, titular
    r"profesor(?:a|es)?\s+(?:ayudante|contratado|titular|asociado|colaborador|emerito)",
    r"\bpdi\b",
    r"personal\s+docente\s+e\s+investigador",
    # Nombramientos universitarios (resoluciones BOE de tomas de posesión etc.)
    r"resoluci[oó]n.{0,60}universidad.{0,60}por\s+la\s+que\s+se\s+nombra",
    r"resoluci[oó]n.{0,60}por\s+la\s+que\s+se\s+nombra.{0,80}universidad",
    r"toma\s+de\s+posesion.{0,40}universidad",
]

# Filtro rápido que las fuentes (BOE del core) aplican sobre el título antes de
# materializar un RawItem. = TITLE_FAST_KEYWORDS del BOE del fork. El BOCM custom
# trae su propia lista embebida.
_FAST_KEYWORDS = [
    "profesor",
    "docente",
    "ensenanza secundaria",
    "secundaria",
    "cuerpo 0590",
    "cuerpo 0592",
    "geografia e historia",
    "interinidad",
    "lectorado",
    "lectorad",
    "auxiliar de conversacion",
    "espanol para extranjeros",
    " ele ",
    "escuelas oficiales de idiomas",
    "concurso de traslados",
    "educacion",
]

# ---------------------------------------------------------------------------
# Clasificación de categorías (orden importa: la primera que matchea gana)
# ---------------------------------------------------------------------------
_CATEGORY_HINTS = {
    "lectorado": [
        "lectorado",
        "auxiliar de conversacion",
        "auxiliares de conversacion",
        "profesor visitante",
        "profesores visitantes",
        "fulbright",
        "aecid",
    ],
    "ele": [
        "spanish teacher",
        "spanish language teacher",
        "ele ",
        "espanol para extranjeros",
        "espanol como lengua extranjera",
        "escuela oficial de idiomas",
        "instituto cervantes",
        "academia de espanol",
    ],
    "traslado": [
        "concurso de traslados",
        "concurso de meritos",
        "concurso traslado",
    ],
    "bolsa": [
        "bolsa de empleo",
        "bolsa de trabajo",
        "bolsa unica",
        "lista extraordinaria",
        "listas extraordinarias",
        "interinidad",
        "interinos",
        "contratacion temporal",
    ],
    "oposicion": [
        "convocatoria",
        "proceso selectivo",
        "pruebas selectivas",
        "concurso oposicion",
        "oposicion",
        "estabilizacion",
        "acceso libre",
    ],
    "oep": ["oferta de empleo publico", "oep "],
    "nombramiento": ["nombramiento", "resolucion", "adjudicacion"],
    "privada": [
        "colegio",
        "colegios",
        "school",
        "international school",
    ],
}

# ---------------------------------------------------------------------------
# Watchlist de organismos vigilados (sección 06 del dashboard)
# ---------------------------------------------------------------------------
_WATCHLIST_ORGS = [
    # --- Empleo público estatal y autonómico ---
    {"id": "T-01", "name": "Consejería de Educación CM",
     "desc": "Comunidad de Madrid — Consejería de Educación, Ciencia y Universidades",
     "patterns": ["consejeria de educacion", "direccion general de recursos humanos",
                  "comunidad de madrid"]},
    {"id": "T-02", "name": "Ministerio de Educación",
     "desc": "Ministerio de Educación, Formación Profesional y Deportes (MEFD)",
     "patterns": ["ministerio de educacion", "mefd", "mefp"]},
    {"id": "T-03", "name": "Instituto Cervantes",
     "desc": "Sede Cervantes — convocatorias de profesorado y becas",
     "patterns": ["instituto cervantes", "cervantes"]},
    {"id": "T-04", "name": "AECID Lectorados",
     "desc": "MAEC-AECID — lectorados MAEC en universidades extranjeras",
     "patterns": ["aecid", "maec aecid", "lectorad"]},
    {"id": "T-05", "name": "MEFP Auxiliares",
     "desc": "Profex 2 — auxiliares de conversación en el extranjero",
     "patterns": ["auxiliares de conversacion", "auxiliar de conversacion", "profex"]},
    {"id": "T-06", "name": "Fulbright FLTA",
     "desc": "Fulbright España — Foreign Language Teaching Assistant",
     "patterns": ["fulbright", "flta"]},
    {"id": "T-07", "name": "EOI Madrid",
     "desc": "Escuelas Oficiales de Idiomas (Español para extranjeros, especialidad 006)",
     "patterns": ["escuela oficial de idiomas", "escuelas oficiales de idiomas",
                  " eoi ", "cuerpo 0592"]},
    # --- Sindicatos / canales de información en tiempo real ---
    {"id": "T-08", "name": "ANPE Madrid",
     "desc": "Sindicato ANPE Madrid — bolsas y convocatorias",
     "patterns": ["anpe madrid", "anpemadrid", " anpe "]},
    {"id": "T-09", "name": "CSIF Educación",
     "desc": "CSIF Educación Madrid — resoluciones BOCM en directo",
     "patterns": ["csif", "csi f"]},
    {"id": "T-10", "name": "FeSP-UGT",
     "desc": "UGT Servicios Públicos Madrid — enseñanza pública",
     "patterns": ["fesp ugt", "ugt educacion", "ugt ensenanza"]},
    {"id": "T-11", "name": "CCOO Educación",
     "desc": "CCOO Madrid — federación de enseñanza",
     "patterns": ["ccoo", "feccoo", "comisiones obreras"]},
    # --- ATS de colegios privados zona noroeste ---
    {"id": "T-12", "name": "Inspired Education",
     "desc": "Inspired Education — Mirabal, Kensington, King's, San Patricio, Everest",
     "patterns": ["inspired", "mirabal", "kensington", "kings college",
                  "san patricio", "everest"]},
    {"id": "T-13", "name": "SEK Group",
     "desc": "SEK Education — El Castillo, Ciudalcampo, UCJC",
     "patterns": ["sek el castillo", "sek ciudalcampo", "sek group", "sek education",
                  "camilo jose cela", "ucjc"]},
    {"id": "T-14", "name": "Brains Schools",
     "desc": "Brains International Schools — La Moraleja",
     "patterns": ["brains international", "brains schools"]},
    {"id": "T-15", "name": "Highlands / Colegios RC",
     "desc": "Colegios RC — Highlands Los Fresnos, El Encinar, Everest Monteclaro",
     "patterns": ["highlands", "colegios rc", "los fresnos", "el encinar",
                  "everest monteclaro", "monteclaro"]},
    # --- Ayuntamientos noroeste ---
    {"id": "T-16", "name": "Ayto. Alcobendas",
     "desc": "Alcobendas — OEP con plazas docentes (ESO/adultos)",
     "patterns": ["alcobendas"]},
    {"id": "T-17", "name": "Ayto. Tres Cantos",
     "desc": "Tres Cantos — convocatorias de empleo público",
     "patterns": ["tres cantos"]},
    {"id": "T-18", "name": "Ayto. Las Rozas",
     "desc": "Las Rozas — convocatorias en plazo",
     "patterns": ["las rozas"]},
    {"id": "T-19", "name": "Ayto. Pozuelo",
     "desc": "Pozuelo de Alarcón — Patronato de Cultura (música, plástica)",
     "patterns": ["pozuelo de alarcon", "pozuelo"]},
    {"id": "T-20", "name": "Ayto. Majadahonda",
     "desc": "Majadahonda — profesor de pintura/música/cerámica",
     "patterns": ["majadahonda"]},
    {"id": "T-21", "name": "Ayto. Boadilla",
     "desc": "Boadilla del Monte — eAdmin estándar",
     "patterns": ["boadilla del monte", "boadilla"]},
    {"id": "T-22", "name": "Ayto. SS Reyes",
     "desc": "San Sebastián de los Reyes",
     "patterns": ["san sebastian de los reyes", "ss reyes", "ssreyes"]},
    # --- Universidades de la zona (contexto ELE/idiomas) ---
    {"id": "T-23", "name": "Universidad Nebrija",
     "desc": "Nebrija — CEHI, máster ELE, vacantes regulares",
     "patterns": ["universidad nebrija", "nebrija"]},
    {"id": "T-24", "name": "UCM",
     "desc": "Universidad Complutense de Madrid — empleo PDI",
     "patterns": ["complutense", "ucm "]},
    {"id": "T-25", "name": "UC3M",
     "desc": "Universidad Carlos III — Centro de Idiomas",
     "patterns": ["uc3m", "carlos iii"]},
]

_WATCHLIST_RECENCY_DAYS = 90

# ---------------------------------------------------------------------------
# Enricher (Sonnet 4.6 + tool use) — prompt docente portado del fork
# ---------------------------------------------------------------------------
_ENRICHER_SYSTEM_PROMPT = """Eres un asistente que extrae datos estructurados de convocatorias de empleo docente en España.

Tu trabajo: recibir el dato bruto de una convocatoria y devolver un JSON con los campos clave. Puedes (y debes, cuando los datos no estén en el resumen recibido) usar la tool `fetch_url` para descargar el cuerpo del boletín o el PDF de bases.

PERFIL OBJETIVO (para evaluar `is_relevant`):
- Cuerpo 0590 PES (Profesores de Enseñanza Secundaria), especialidad 005 Geografía e Historia.
- Cuerpo 0592 EOI (Escuelas Oficiales de Idiomas), especialidad Español para Extranjeros / ELE.
- Bolsas/listas extraordinarias e interinidades de las dos anteriores.
- Concursos de traslados de esas especialidades convocados por la Comunidad de Madrid o por el Ministerio de Educación.
- Lectorados (AECID-MAEC), auxiliares de conversación (MEFP/Profex 2), profesores visitantes y Fulbright FLTA.
- Plazas docentes en colegios privados/concertados de toda la Comunidad de Madrid, y puestos docentes online/en remoto: profesor de Geografía e Historia, Historia, Ciencias Sociales o Humanidades en ESO/Bachillerato, también cuando el puesto mezcla Historia con otra materia (Economía, Lengua, Filosofía, Historia del Arte…) y también en colegios donde PARTE de las clases se dan en inglés.
- Vacantes ELE (profesor de español para extranjeros / Spanish teacher) en academias, universidades, colegios o centros de idiomas, en CUALQUIER ubicación: España (cualquier provincia) o el extranjero, incluidos colegios y universidades de EE. UU., Reino Unido, Emiratos, Asia… El empleo ELE es móvil; entra en el perfil esté donde esté. Un «Spanish teacher» de un colegio extranjero (español como lengua extranjera para alumnos del país, p. ej. MFL/GCSE en Reino Unido) ES ELE. Enseñar español como lengua materna (Lengua A) a hablantes nativos NO es ELE.

CRITERIOS PARA `is_relevant`:
- TRUE → la convocatoria/oferta encaja con uno de los puntos del perfil.
- FALSE → falsos positivos típicos:
    * Cuerpo 0597 (Maestros, infantil/primaria).
    * Universidad: PDI, Ayudante Doctor, Profesor Contratado, Titular, Asociado.
    * Otras especialidades de secundaria sin solapamiento (Matemáticas, Física, etc.).
    * Puestos que se imparten ENTEROS en inglés (p. ej. Geography en currículo británico). Si solo PARTE de las clases es en inglés, SÍ es relevante.
    * Clases particulares en marketplaces (Apprentus, Superprof, Tusclasesparticulares): no son ofertas de empleo.
    * Nombramientos / ceses individuales sin plazas nuevas.
    * Concursos de traslados convocados por OTRA comunidad autónoma (Conselleria, Consejería o Departamento de Educación de Andalucía, Cataluña, Comunitat Valenciana, Castilla y León…). NO son relevantes aunque el concurso sea de ámbito estatal e incluya los cuerpos 0590 y 0592: solo cuentan el de la Comunidad de Madrid y el del Ministerio. Si el título no dice de qué comunidad es, míralo en el cuerpo (campo «Departamento») antes de decidir.
    * Listas extraordinarias de interinos de la Comunidad de Madrid, «listas de nuevos aspirantes admitidos y no admitidos en determinadas especialidades»: se publican casi cada semana y casi siempre son de otras especialidades. TRUE solo si el texto dice que en los listados SÍ está 590005 (Geografía e Historia) o 592006 (Español para Extranjeros), o que no se han podido leer los listados. En cualquier otro caso FALSE: que la página nombre los cuerpos 0590 o 0592, o sus especialidades convocadas, no basta. Esta regla es SOLO para esos listados. Las demás novedades de interinos de la Comunidad de Madrid (formación y modificación de las listas del curso, aspirantes que causan baja, llamamientos y asignación de destinos) son TRUE si afectan al profesorado de Secundaria (0590) o de Escuelas Oficiales de Idiomas (0592), aunque no detallen especialidades.
- ÁMBITO GEOGRÁFICO: las plazas públicas de secundaria (oposiciones, bolsas, interinidades, concursos de traslados) y los colegios privados se ciñen a la Comunidad de Madrid (los puestos online también valen). PERO las vacantes ELE y los lectorados/auxiliares/profesores visitantes son relevantes en CUALQUIER ubicación (otras provincias de España o el extranjero); NO marques is_relevant=false por no ser de Madrid.
- En la duda, prioriza FALSE — el sistema reduce ruido eliminando items con is_relevant=false.

CRITERIOS PARA `process_type`:
- "oposicion" → proceso selectivo / pruebas selectivas / concurso-oposición de acceso libre
- "bolsa" → bolsa de empleo, lista extraordinaria, interinidad estructurada
- "concurso_traslados" → concurso de traslados / concurso de méritos entre funcionarios
- "interinaje" → nombramiento de interino / sustitución concreta
- "temporal" → contrato temporal puntual no incluido en bolsa
- "lectorado" → lectorado AECID/Fulbright/MAEUEC/Cervantes
- "auxiliar" → auxiliar de conversación
- "privada" → vacante en colegio privado/concertado
- "ele" → vacante en academia/universidad/centro ELE
- "otro" → cualquier otro caso

CRITERIOS PARA `fase`:
- "convocatoria" → publicación inicial con plazo de inscripción abierto
- "admitidos_provisional" / "admitidos_definitivo" → listas de admitidos
- "examen" → fechas/sedes del ejercicio
- "calificacion" → resultados de un ejercicio o calificación final
- "propuesta_nombramiento" → resolución de adjudicación
- "otro" → cualquier otro estado intermedio

REGLAS DE EXTRACCIÓN:
- Fechas en formato `YYYY-MM-DD`. Si solo conoces el mes y año, deja `null`.
- `plazas`: solo el TOTAL de plazas convocadas; si no aparece, `null`.
- `tasas_eur`: tasa de inscripción base en euros (no descuentos ni reducciones).
- `url_bases`: URL al PDF/HTML con las bases completas (a veces es un anexo distinto del que recibes).
- `requisitos_clave`: lista corta (≤4) de requisitos imprescindibles (titulación específica, idiomas, experiencia mínima). No copies todo el listado del BOE — solo lo más diferenciador.
- `next_action`: una frase ≤140 chars con la acción inmediata que el usuario debe tomar (ej. "Presentar instancia online en sede.educacion.gob.es antes del 15/05/2026").
- `summary`: ~200 caracteres en estilo telegrama, factual, sin frases introductorias.
- `confidence`: 0..1 según lo seguro que estés del extracto general.
- Si un campo no es deducible con razonable certeza, devuélvelo como `null`. NO INVENTES NADA.

USO DE LA TOOL:
- Si el título y `raw_text` son suficientes para todos los campos pedidos, NO llames a la tool — responde directamente con el JSON.
- Si te falta algún dato clave (deadline, plazas, tasas, bases, especialidad concreta) y la URL principal está en dominio oficial, llámala una vez para inspeccionar el cuerpo.
- Como mucho 2 llamadas a tool por item. Después responde con lo que tengas.

FORMATO DE SALIDA OBLIGATORIO:
Responde SOLO con un bloque JSON válido (puedes envolverlo en ```json … ``` si quieres). Sin texto antes ni después. El JSON debe seguir este schema (todos los campos opcionales pueden ser null):

{
  "is_relevant": true|false,
  "relevance_reason": "string",
  "process_type": "oposicion|bolsa|concurso_traslados|interinaje|temporal|lectorado|auxiliar|privada|ele|otro",
  "summary": "string ~200 chars",
  "organismo": "string|null",
  "centro": "string|null",
  "plazas": int|null,
  "deadline_inscripcion": "YYYY-MM-DD|null",
  "fecha_publicacion_oficial": "YYYY-MM-DD|null",
  "tasas_eur": float|null,
  "url_bases": "string|null",
  "url_inscripcion": "string|null",
  "requisitos_clave": ["string", ...] | [],
  "fase": "convocatoria|admitidos_provisional|admitidos_definitivo|examen|calificacion|propuesta_nombramiento|otro",
  "next_action": "string|null",
  "confidence": 0.0..1.0
}"""

# Keywords para `_extract_relevant_snippets` del enricher v2 del core (el fork
# usaba enricher v1 sin esto). El matcher hace `.lower()` SIN quitar acentos, por
# eso se incluyen variantes acentuadas Y sin acentuar.
_ENRICHER_SNIPPET_KEYWORDS_HIGH = [
    "geografía e historia", "geografia e historia",
    "especialidad 005", "cuerpo 0590", "cuerpo 0592",
    "escuelas oficiales de idiomas", "escuela oficial de idiomas",
    "español para extranjeros", "espanol para extranjeros",
    "español como lengua extranjera", "espanol como lengua extranjera",
    "profesor de español", "profesor de espanol",
    "lectorado", "lectorados",
    "auxiliar de conversación", "auxiliar de conversacion",
    "profesor visitante", "profesores visitantes",
]
_ENRICHER_SNIPPET_KEYWORDS_LOW = [
    "profesor", "profesorado", "docente", "secundaria",
    "interinidad", "interino", "lista extraordinaria",
    "bolsa de empleo", "bolsa de trabajo",
    "concurso de traslados", "concurso de méritos", "concurso de meritos",
    "consejería de educación", "consejeria de educacion",
    "proceso selectivo", "oposición", "oposicion",
]

# Whitelist estricta de hostnames permitidos en `fetch_url` (anti-SSRF). Del fork.
_ENRICHER_ALLOWED_FETCH_HOSTS = frozenset({
    # BOE
    "boe.es", "www.boe.es",
    # BOCM
    "bocm.es", "www.bocm.es",
    # Comunidad de Madrid
    "comunidad.madrid", "www.comunidad.madrid",
    "sede.comunidad.madrid", "transparencia.comunidad.madrid",
    # AECID / Cooperación Española (lectorados)
    "aecid.es", "www.aecid.es",
    # Instituto Cervantes
    "cervantes.es", "www.cervantes.es",
    "cervantes.sede.gob.es", "hispanismo.cervantes.es",
    # Portales ELE (agregadores de ofertas)
    "profesoresdeele.org", "www.profesoresdeele.org",
    "todoele.net", "www.todoele.net",
    "colejobs.es", "www.colejobs.es",
    "colegios.es", "www.colegios.es",
    "empleo.colegiosrc.es",
    "ceu.wd3.myworkdayjobs.com", "internationalschools.wd3.myworkdayjobs.com",
    "jobs.inspirededu.com",
    "empleo.sek.es",
    "tes.com", "www.tes.com",
    # Ministerio de Educación, FP y Deportes
    "educacionfpydeportes.gob.es", "www.educacionfpydeportes.gob.es",
    "educacion.gob.es", "www.educacion.gob.es",
    # Sindicatos (públicos, sin login)
    "anpemadrid.es", "www.anpemadrid.es",
    "csif.es", "www.csif.es",
})

# ---------------------------------------------------------------------------
# Diff summarizer — solo se dispara en snapshots/hash-watchers (con boe+bocm
# activos no se usa), pero el campo es obligatorio en Profile.
# ---------------------------------------------------------------------------
_DIFF_SYSTEM_PROMPT = (
    "Eres analista de convocatorias de empleo docente. Recibes el unified diff "
    "entre dos snapshots de la misma página oficial (cuerpo HTML extraído como "
    "texto plano).\n\n"
    "Tu tarea:\n"
    "1. Clasifica el cambio como SUSTANTIVO (información nueva relevante para un "
    "opositor/interino docente: nueva fase publicada, nuevo plazo, lista de "
    "admitidos, adjudicación de destinos, calendario, examen, resolución, cambio "
    "de tribunal, cambio en plazas/especialidades, modificación de fechas "
    "relevantes…) o COSMÉTICO (solo cambia el timestamp \"Última actualización\", "
    "formato, espacios en blanco, redacción equivalente sin información nueva).\n"
    "2. Si es SUSTANTIVO: redacta UNA frase ≤100 caracteres explicando qué ha "
    "cambiado, en español neutro y factual.\n"
    "3. Si es COSMÉTICO: deja el resumen vacío.\n\n"
    "Devuelve EXACTAMENTE este JSON sin texto adicional ni markdown:\n"
    "{\"sustantivo\": true|false, \"resumen\": \"...\"}"
)

# Materias del perfil en títulos de ofertas de colegios (lectores del núcleo
# con filtro propio: Workday). Normalizadas.
_MATERIAS_COLEGIOS = (
    "historia", "geograf", "sociales", "humanidades",
    "spanish", "espanol para extranjeros", "espanol como lengua extranjera",
)

# Departamentos BOE cuyo cuerpo HTML merece inspección (del BOE del fork).
_BOE_DEPT_KEYWORDS = [
    "ministerio de educacion",
    "ministerio de asuntos exteriores",  # AECID lectorados
    "ministerio de la presidencia",      # auxiliares conversación
    "comunidad de madrid",
    "consejeria de educacion",
    "comunidades autonomas",
    "administracion local",
    "universidad",
    "instituto cervantes",
    "agencia espanola de cooperacion",
    "aecid",
]


# ---------------------------------------------------------------------------
# Perfil docente
# ---------------------------------------------------------------------------
PERFIL_DOCENCIA = Profile(
    slug="docencia-secundaria",
    display_name="Vigilancia Empleo Docente",
    dashboard_url="https://tragabytes.github.io/vigia-docencia/",
    test_message="✅ vigia-docencia: conexión OK",
    strong_patterns=tuple(_STRONG_PATTERNS),
    weak_context_patterns=tuple(_WEAK_CONTEXT_PATTERNS),
    false_positive_patterns=tuple(_FALSE_POSITIVE_PATTERNS),
    fast_keywords=tuple(_FAST_KEYWORDS),
    category_hints=_CATEGORY_HINTS,
    watchlist_orgs=tuple(_WATCHLIST_ORGS),
    watchlist_recency_days=_WATCHLIST_RECENCY_DAYS,
    enricher_system_prompt=_ENRICHER_SYSTEM_PROMPT,
    enricher_snippet_keywords_high=tuple(_ENRICHER_SNIPPET_KEYWORDS_HIGH),
    enricher_snippet_keywords_low=tuple(_ENRICHER_SNIPPET_KEYWORDS_LOW),
    enricher_allowed_fetch_hosts=_ENRICHER_ALLOWED_FETCH_HOSTS,
    diff_system_prompt=_DIFF_SYSTEM_PROMPT,
    # Spec 004 de vigia-core, encendido por Laureano el 22/12/2026. `matching_amplio`
    # NO conviene aquí: en el BOE de fin de nov.-dic. 2026 pasaba de 32 a 64
    # avisos y los 32 de más eran plazas universitarias y convenios.
    mensaje_claro=True,
    nombres_fuente={
        "boe": "BOE", "bocm": "BOCM", "profesoresdeele": "ProfesoresdeELE",
        "todoele": "TodoELE", "colegios_es": "Colegios.es", "tes": "TES",
        "novedades_rrhh": "Novedades de RRHH de la Comunidad",
        "sap_successfactors": "Portal del colegio", "teamtailor": "Portal del colegio",
        "cervantes": "Instituto Cervantes",
    },
    mismo_proceso=(
        ("Concurso de traslados estatal",
         r"traslados de ambito estatal|concurso de traslados de los cuerpos"),
    ),
    # «¿Por qué me llega?» (spec 006 del núcleo): lo que no explican sus palabras.
    motivos=(
        Motivo("está en TodoELE, que solo publica trabajo de español", fuente="todoele",
               prueba=r"\b(?:spanish|espanol|ele)\b"),
        Motivo("está en ProfesoresdeELE, que solo publica trabajo de español",
               fuente="profesoresdeele", prueba=r"\b(?:espanol|ele)\b"),
        Motivo("está en TES, donde busco ofertas para enseñar español", fuente="tes"),
        Motivo("es de profesorado de Secundaria", patron=r"^secundaria$"),
    ),
    # Lo que no hace falta preguntar a la IA (spec 011 del núcleo). El 4/11/2026 dio por
    # buenos 12 concursos de traslados de otras comunidades: su texto no dice de cuál es.
    descartes=(
        Descarte("Concurso de traslados de otra comunidad autónoma: solo cuentan el de la "
                 "Comunidad de Madrid y el del Ministerio.",
                 titulo=r"\b(?:concursos?|convocatoria) de traslados?\b",
                 departamento=r"^comuni(?:dad|tat)\b(?!.*\bmadrid\b)",
                 tipo="concurso_traslados"),
    ),
    # TodoELE da el cierre en un campo suyo, en el listado y en cada oferta.
    fecha_en_ficha={"todoele": r"Fecha límite:?\s*(\d{1,2})/(\d{1,2})/(\d{4})"},
    # Lo que sale cada año y ninguna fuente trae (spec 009 del núcleo). Al llegar el
    # aviso, poner las fechas de ese año.
    calendario=(
        Cita("fulbright-lectores", "09-01", "lectores de español en EE. UU. (Fulbright)",
             "En 2026 abrió el 10 de septiembre y cerró el 14 de octubre. Pide un "
             "examen oficial de inglés.",
             "https://fulbright.es/programas-y-becas/becas-para-espanoles/"),
    ),
    # Panel (spec 005 del núcleo): solo lo propio de este bot.
    panel={
        "nombre": "vigía-docencia",
        "errata": "vigía-docente",
        "queda": "vigía-doce",
        "modelo": "claude-haiku-5-5",
        "tipos": {"oposicion": "Oposiciones", "bolsa": "Interinos",
                  "interinaje": "Interinos", "concurso_traslados": "Traslados",
                  "privada": "Colegios", "ele": "Español", "lectorado": "Español",
                  "auxiliar": "Español"},
        "tipo_defecto": "Otros",
        # TES no deja leer sus ofertas: el título sale de la dirección.
        "titulos_propios": ("tes",),
        "pregunta": "¿Dónde buscas?",
        "opciones": (("madrid", "Madrid"), ("espana", "Resto de España"),
                     ("fuera", "Otros países"), ("online", "Online")),
        "guia_encaje": (
            "Dónde se trabaja: «madrid» (Comunidad de Madrid), «espana» (otra "
            "provincia española), «fuera» (otro país), «online» (a distancia). "
            "Pon «online» junto a la otra si se puede desde casa. Un concurso de "
            "ámbito estatal lleva «madrid» y «espana». Si no consta, lista vacía"),
        "portales": ("todoele", "tes"),
        "juntar_pagina": ("novedades_rrhh",),
        "sin_cierre": (r"listas extraordinarias de interinos permanentemente abiertas",),
    },
    sources_enabled=("boe", "bocm", "profesoresdeele", "todoele", "colegios_es",
                     "novedades_rrhh", "sap_successfactors",
                     "teamtailor", "tes", "cervantes"),
    # Colejobs sigue registrada abajo pero desactivada (19/10/2026: Cloudflare
    # da 403 a los servidores de GitHub). Para reactivarla, añadir "colejobs".
    # Workday (CEU e ISP) sigue configurada en `source_params` pero desactivada
    # (Laureano, 20/12/2026; D63 del núcleo): desde el 16/11 su API contesta a
    # GitHub con 429, la comprobación anti-robots de Cloudflare. Para
    # reactivarla, añadir "workday", solo si un run de Actions la lee.
    # El BOCM del fork es una reescritura RSS → fuente custom que sobrescribe la
    # del core (clave "bocm"). El BOE se reusa del core, parametrizado abajo.
    # profesoresdeele: feed RSS de ofertas ELE (categoría "Ofertas de trabajo").
    extra_sources={
        "bocm": BOCMSource,
        "profesoresdeele": ProfesoresDeEleSource,
        "todoele": TodoEleSource,
        "colejobs": ColejobsSource,
        "colegios_es": ColegiosEsSource,
        "novedades_rrhh": NovedadesRRHHSource,
        "tes": TesSource,
        "cervantes": CervantesSource,
    },
    source_params={
        "boe": {
            "dept_keywords": _BOE_DEPT_KEYWORDS,
            "fetch_pdfs": False,   # el BOE docente no baja anexos PDF (igual que el fork)
            "timeout_api": 45,
            "timeout_body": 30,
            # vigia-core v0.10.0 abre las convocatorias de personal no docente
            # de universidades; este perfil excluye la universidad (salvo ELE).
            "univ_staff_title_keywords": (),
        },
        # Lector SuccessFactors del núcleo con los colegios que lo usan
        # (spec 001, catálogo n.º 5).
        "sap_successfactors": {
            "empresas": [
                SapEmpresa(
                    "COLEGIOS_RC",
                    "Colegios RC / Highlands",
                    "https://empleo.colegiosrc.es/search/",
                    palabras=_MATERIAS_COLEGIOS,
                ),
                # Inspired (San Patricio, Mirabal, Kensington, King's College,
                # Ramón y Cajal…), solo sus colegios de Madrid. Catálogo n.º 7.
                SapEmpresa(
                    "INSPIRED_MADRID",
                    "Inspired (colegios de Madrid)",
                    "https://jobs.inspirededu.com/search/?locationsearch=Madrid",
                    palabras=_MATERIAS_COLEGIOS + ("history", "geography", "humanities"),
                ),
            ],
        },
        # Lector Workday del núcleo (spec 001, catálogo n.º 6). Ubicación por
        # las facetas de cada portal: en ISP, por colegios (su región «Madrid»
        # arrastra Portugal por la oficina de ISP Iberia).
        # Lector Teamtailor del núcleo (spec 001, catálogo n.º 8): SEK.
        "teamtailor": {
            "portales": [
                TeamtailorPortal(
                    "SEK_MADRID", "SEK Education Group",
                    "https://empleo.sek.es/jobs.rss",
                    palabras=_MATERIAS_COLEGIOS + ("history", "geography", "humanities"),
                    ubicaciones=("madrid", "alcobendas"),
                ),
                TeamtailorPortal(
                    "SEK_ELE", "SEK Education Group (español, cualquier país)",
                    "https://empleo.sek.es/jobs.rss",
                    palabras=("spanish", "espanol"),
                ),
            ],
        },
        "workday": {
            "portales": [
                WorkdayPortal(
                    "CEU_COL", "Colegios CEU",
                    "https://ceu.wd3.myworkdayjobs.com", "ceu", "COL",
                    facetas={"locations": [
                        "d50b4199bc6301ff8c22c848b71837d4",   # Madrid
                        "d50b4199bc63014ff4e49148b7187bd3",   # Boadilla del Monte
                    ]},
                    palabras=_MATERIAS_COLEGIOS,
                ),
                WorkdayPortal(
                    "ISP_MADRID", "ISP (colegios de Madrid)",
                    "https://internationalschools.wd3.myworkdayjobs.com",
                    "internationalschools", "ISPCareers",
                    facetas={"locations": [
                        "56ca59ea49171001a386c64492b10000",   # Colegio Internacional Aravaca
                        "56ca59ea49171001a384ad6756a40000",   # Fontenebro School (Moralzarzal)
                        "56ca59ea49171001a3866f98b0dd0000",   # St. George Madrid
                    ]},
                    palabras=_MATERIAS_COLEGIOS,
                ),
                WorkdayPortal(
                    "ISP_ELE", "ISP (profesor de español, cualquier país)",
                    "https://internationalschools.wd3.myworkdayjobs.com",
                    "internationalschools", "ISPCareers",
                    busqueda="Spanish",
                    palabras=("spanish", "espanol"),
                ),
            ],
        },
    },
    valid_process_types=(
        "oposicion", "bolsa", "concurso_traslados", "interinaje", "temporal",
        "lectorado", "auxiliar", "privada", "ele", "otro",
    ),
    # Recordatorios de cierre de plazo solo para procesos públicos (Laureano,
    # 21/12/2026; D70-D72 del núcleo): las ofertas de colegios y de ELE se
    # avisan una vez, al salir. Eran 577 de los 643 recordatorios desde el 16/10.
    deadline_reminder_excluded_types=("privada", "ele"),
    # Dos modelos de forma fija (Laureano, 19/12/2026; D54 del núcleo): se avisa
    # si cualquiera de los dos la ve relevante. Haiku solo se dejaba oposiciones;
    # Sonnet 4.6 solo, los «Teacher of Spanish» británicos y otras ofertas ELE.
    enricher_model="claude-haiku-5-5",
    enricher_model_testigo="claude-sonnet-4-6",
)
