# Relevo — vigia-docencia

Para arrancar una sesión: lee primero el `RELEVO.md` de vigia-core (estado común) y luego esto.

**29/12/2026: núcleo v0.29.0** (D167-D172 del núcleo; [spec 011](https://github.com/tragabytes/vigia-core/blob/main/specs/011-arquitectura/tasks.md)).
- **Traslados**: los de otras comunidades se descartan sin preguntar a la IA. El de Madrid y el del Ministerio siguen llegando.
- **Plazos de TodoELE**: manda la «Fecha límite» de su web. Se corrigen cuatro ya guardados, sin avisar.
- **Portales de empleo**: uno nuevo se mira entero, y el que vuelve de una avería, desde la última vez que se leyó. **Workday sigue apagada**, así que la bolsa del CEU aún no llega.
- **Por comprobar**, en el daily del 30/12: el log dice «Plazos corregidos con la fecha de su web: 4» y no llegan de golpe ofertas viejas.
- **Siguen sin mandarse** las 27 ofertas de TES de cuando no se leía (D96 y D171).

**29/12/2026: núcleo v0.28.0**, con dos mejoras (D161-D165 del núcleo).
- **Lo que no encaja, en una línea** ([spec 010](https://github.com/tragabytes/vigia-core/blob/main/specs/010-lo-que-no-encaja/spec.md)): las ofertas que exigen algo que quien las recibe no tiene salen al final del mensaje, con el motivo. **Encendido el 29/12.** La lista está en `VIGIA_NO_ENCAJA`, en `.github/workflows/daily.yml`, a la vista (Laureano, 29/12: sin secreto). Para cambiarla, editar esa línea; los códigos están en la spec.
- **Calendario** ([spec 009](https://github.com/tragabytes/vigia-core/blob/main/specs/009-calendario/spec.md)): el 1/9/2027 avisará de los lectores de español de Fulbright. La lista está en `calendario`, en `profile.py`.
- **Por comprobar**: el daily del 30/12. El log no debe decir «no se entiende», y si llega algo que no encaja, sale al final en una línea.
- **Pendiente**: revisar cuánto se depende de GitHub ([relevo del núcleo](https://github.com/tragabytes/vigia-core/blob/main/RELEVO.md)).
- **No se buscan** puestos de Historia enteramente en inglés (Laureano, 29/12): el alcance sigue igual.

**28/12/2026, [daily](https://github.com/tragabytes/vigia-docencia/actions/runs/52253310651) leído: bien.** Seis ofertas nuevas de español en el extranjero, y los recordatorios de los profesores visitantes (cierran hoy) y de Secundaria en la Generalitat Valenciana (mañana).
- **TES ha vuelto**: 27 ofertas leídas, y las cuatro que se han probado abren.
- **Por comprobar** en el próximo daily: que se lee el BOCM del 26/12, que hoy no contestó. Su sumario, mirado a mano, no trae nada de profesorado.

**Pendiente de analizar con Laureano** (28/12): bolsas de otras comunidades e InfoJobs. Utilidad medida en seis meses, en la [spec 007 del núcleo](https://github.com/tragabytes/vigia-core/blob/main/specs/007-proximas-mejoras/resultados.md). **Con fecha**: las bolsas, otra vez en marzo.

**29/12/2026: TES se queda** (Laureano; D160 del núcleo). El daily de hoy ha leído el BOCM del 26/12, que estaba pendiente. El del 29/12 ha fallado y se vuelve a pedir mañana.

**26/12/2026: núcleo v0.27.3** (D154-D157 del núcleo): el correo de una avería dice en el asunto qué fuente es, y no «Fuentes averiadas (1)». Ni el panel ni los avisos cambian.

**25/12/2026: núcleo v0.27.2** (D153 del núcleo): si una oferta da la misma dirección para las bases y para apuntarse, sale como «Inscribirme» en el panel y como «Inscripción» en el mensaje, no como «Bases». Son 8 ofertas abiertas de TodoELE. Las convocatorias oficiales y lo cerrado, igual que antes.
- **Daily del 25/12, leído**: ningún aviso nuevo y un recordatorio, el «Cierra en 3 días» de los profesores visitantes, el primero que llega con «¿Por qué me llega?». Las diez fuentes se leyeron sin errores, también el BOCM.
- **Daily de respaldo del 25/12 por la tarde, leído**: dos ofertas nuevas de TodoELE, Casablanca (13/1) y Texas (15/1), en un mensaje. Las diez fuentes, sin errores.
- **Lunes 28/12, qué mirar** (comprobado, arriba): «Cierra HOY» de los profesores visitantes, «Cierra mañana» de Secundaria en la Generalitat Valenciana, y que las ofertas de TES vuelven a abrir.
- **TES está cerrada por Navidad y vuelve el 27/12**: lo dice su web. Hasta entonces no abren los enlaces de sus 45 ofertas del panel.

**24/12/2026, última hora: núcleo v0.27.1** (D150-D152 del núcleo): los enlaces para apuntarse, enteros. TodoELE y el BOCM escriben recortadas las direcciones largas, y la IA copiaba la recortada, le ponía el final a ojo o no daba ninguna.
- **Eran más de los que se había dicho**: 54 avisos abiertos sin el enlace bueno (51 de TodoELE y 3 del BOCM), no 7. El de los interinos abría, pero la lista de 2021-2022, ya cerrada, en vez de la de 2026-2027.
- **Los guardados se arreglan al rehacer el panel**, sin avisar a nadie. Lo que ya se mandó por Telegram se queda como estaba: el enlace bueno está en el panel.
- **Comprobado** el 25/12 por la tarde: los dos primeros avisos nuevos de TodoELE llevan el enlace de la oferta, entero, y abre. Lo que queda por mirar de los enlaces, en «Visto de paso» de [`tasks.md`](https://github.com/tragabytes/vigia-core/blob/main/specs/006-por-que-me-llega/tasks.md).

**24/12/2026, noche: núcleo v0.27.0** (spec 006, fase 4; D145-D149 del núcleo): cada aviso de Telegram lleva una cita plegada, «¿Por qué me llega?», con el motivo a la vista. Al tocarla sale el resto y, si hay una frase guardada, «Enséñamelo en el anuncio», que la abre en el panel. Los recordatorios de cierre también la llevan.
- **No llegan más mensajes**: rehechos los de verdad desde el 20 de noviembre, 32 en vez de 34.
- **Seis de cada diez citas dan como motivo el portal** (TodoELE o TES). Es verdad, pero dice poco.
- **El panel también cambia**: «Hoy…» cuenta todo lo que se avisó (27 respuestas).
- **Comprobado** el 26/12, en un ordenador: la dirección de «Enséñamelo» abre su ficha con la frase resaltada (la de los profesores visitantes). Que la cita llegue plegada solo se ve en el teléfono.

**24/12/2026, tarde: núcleo v0.26.0** (spec 006, fase 3; D141-D144 del núcleo): en cada ficha del panel, «¿Por qué me llega?» enseña las frases del anuncio que cuentan y dice por qué llega, cuándo salió y qué hacer ahora.
- **Los motivos de este bot** están en `motivos` de `profile.py`. De las 137 abiertas, 89 se explican por el portal: 48 de TodoELE, que solo publica trabajo de español, y 41 de TES, que no se deja leer.
- **El BOCM se pide día a día**: el boletín que no conteste se nombra en «¿Se ha leído todo?» y se vuelve a pedir hasta diez días.
- **Comprobado** el 24/12: `anuncios: 30 leídos de 30 que faltaban`.

**24/12/2026: núcleo v0.25.0** (spec 006, fase 2; D131-D140 del núcleo): Vigía lee las bases de los anuncios del BOE y del BOCM, y el aviso dice qué piden: «si tienes…», «solo si ya eres…», la tasa y dónde se pide. De los 11 de este año lee 8, y de los otros dice dónde están.
- **Melilla, Geografía e Historia**: el aviso del 24/12 salió en verde y es solo para quien ya es del Cuerpo de Profesores. En el panel pasa a gris.
- `se_da_por_hecho` va vacío en el perfil: no consta qué títulos tiene quien recibe los avisos, así que se dice todo lo que pidan.
- La **v0.24.2**, de esa misma mañana, trae la fecha exacta de las subvenciones: los profesores visitantes, hasta el **28/12**.
- **Comprobado**: `bases: 2 leídas de 3`, el 24/12; y llegaron «Cierra en 4 días» esa tarde y «Cierra en 3 días» el 25.

**23/12/2026, tarde: núcleo v0.24.0** (spec 006, fase 1; D123-D129 del núcleo): cada aviso, recordatorio y ficha del panel empieza diciendo si puede apuntarse: 🟢 puedes, 🟡 no lo sé seguro, ⚪️ ya no. Lo que ya estaba cerrado al verlo va en una línea al final.
- Las ofertas nuevas de **TES** salen en 🟡: su web contesta con un error y solo se conoce el título. Contarlo al decidir en enero si se queda.
- **Comprobado** el 25/12: los avisos empiezan por su color, y los profesores visitantes salen hasta el **28/12**, la fecha buena desde la v0.24.2 (cierran a las 15:00).

**23/12/2026: núcleo v0.23.0** (D121-D122 del núcleo). Daily del 23/12 leído: 26 avisos y ningún error. Las 18 ofertas de TES rescatadas se habían quedado sin plazo, porque llegaron con la API sin saldo; el siguiente daily las resume otra vez, sin avisar.
- **Comprobado** el 25/12: las 18 enseñan su plazo en el panel.
- **En febrero**: quitar `RESCATE` y `RESUMIR_OTRA_VEZ` de `tes.py`.

**22/12/2026, noche: panel nuevo para el móvil y núcleo v0.22.3** (spec 005 y D109-D120 del núcleo). La portada enseña convocatorias y ofertas, no avisos sueltos: qué se puede pedir, cuánto queda y qué ha cambiado desde la última visita. La misma oferta en TodoELE y TES sale una vez.
- **Es el mismo código en los dos bots** y vive en el núcleo (`vigia/panel/`): un arreglo se hace allí, una vez. Lo propio de este bot (nombre, tipos y la pregunta de «¿Cuál me encaja?») está en `panel` de su perfil.
- **El panel de antes sigue entero** en [`clasico.html`](https://tragabytes.github.io/vigia-docencia/clasico.html) (`web/` de este repo) y al final de la Lista hay un enlace.
- **Republicarlo sin buscar ni avisar**: Actions → daily → Run workflow → «Solo republicar el panel».
- **Volver al de antes**: en `web/`, renombrar `clasico.html` a `index.html` y quitar del `daily.yml` el paso «Añadir el panel del núcleo».
- Los avisos de Telegram llevan un enlace más, «Ver en el panel», a su convocatoria.
- **La API de Claude estuvo sin saldo la tarde del 22/12** y ya funciona. El daily de esa tarde avisó sin resumen ni filtro; en el del 23/12 se resumieron 20 de los 21 (detalle en el relevo del núcleo).
- **Comprobado** en el daily del 23/12: 127 procesos vivos y 40 fichas escritas; quedan 4 para el siguiente. Falta que Laureano vea que «Ver en el panel» abre la convocatoria correcta.

**22/12/2026, tarde: menos ruido** (Laureano; D103-D104 del núcleo), con el núcleo v0.21.0.
- **Traslados**: solo el concurso de la Comunidad de Madrid y los del Ministerio. El 4/11 llegaron 13 de otras comunidades.
- **Listados de nuevos interinos** (Novedades de RRHH): la fuente abre sus PDF y le dice a la IA qué especialidades traen; sin Geografía e Historia (590005) ni Español para Extranjeros (592006), no se avisa. En las 7 resoluciones del 28/9 al 24/11 no salió ninguna de las dos.
- **Por comprobar** en la próxima publicación de listados: `listado del … con N especialidades` en el log. Si dice `listado sin leer`, avisa igualmente y hay que mirar la página.

**22/12/2026: núcleo v0.20.0 y mensaje claro encendido** (Laureano; D94-D97 del núcleo). Los avisos salen con el título legible, un solo bloque por proceso y el plazo arriba. Además:
- **18 ofertas de TES que cierran en enero** y nunca se avisaron (la fuente estuvo rota del 19/11 al 18/12) salen una vez, con su plazo: lista `RESCATE` en `vigia_docencia/sources/tes.py`. **Quitarla en febrero de 2027.**
- **Comprobado** el 23/12: el formato nuevo llega bien y el BOE se leyó. Las 18 llegaron sin plazo; arreglado en la v0.23.0.
- InfoJobs sigue pendiente.
- El hermano de Laureano ya sabe lo de los profesores visitantes (28/12) y lo de Dubái (3/1).

**Noche del 21 al 22/12/2026: revisión nocturna** (spec 004 y D78-D91 de vigia-core; qué decide Laureano, arriba de su `DECISIONES.md`). Con el núcleo v0.19.0:
- **BOCM**: se pide cada edición por su fecha, de lunes a sábado (antes, si fallaba el RSS se perdía el día: pasó el viernes 11/12), y los PDF de uno en uno con 10 s de pausa, como pide su `robots.txt`.
- **Plazos «N días hábiles»**: los calcula el núcleo. Hasta ahora no había ninguno estimado, así que esas convocatorias no tenían recordatorio.
- Una oferta de un «English Speaking School» ya no se descarta por el nombre del colegio.
- **Comprobado**: el recordatorio de 7 días de la oposición de la Generalitat Valenciana (cierra el 29/12) salió el 22/12, y el 25/12 el log dice `bocm 9 raw items, 0 errores`.

**21/12/2026: recordatorios solo para procesos públicos** (Laureano; núcleo v0.18.0, D70-D72). Del 16/10 al 21/12 llegaron 643 recordatorios de cierre de plazo (mediana 13 al día, máximo 71); 577 eran de ofertas de TodoELE y TES, con hasta tres por oferta. Ahora las ofertas de colegios (`privada`) y de ELE (`ele`) se avisan una vez, al salir, y solo se recuerdan oposiciones, bolsas, traslados, interinidades, lectorados y auxiliares. Un item sin clasificar sí se recuerda. **Por comprobar** en el primer daily con v0.18.0: los `Recordatorios de cierre de plazo` del log, solo de BOE, BOCM o Novedades de RRHH. **Para deshacerlo**: quitar `deadline_reminder_excluded_types` de `vigia_docencia/profile.py`.

**20/12/2026: Workday desactivada** (Laureano; D63-D64 del núcleo). Desde el 16/11, la API de Workday contestaba a cada daily con 429 en los tres portales (CEU, ISP Madrid e ISP español): la comprobación anti-robots de Cloudflare, no un límite de peticiones. El daily salía en verde y la issue de salud #55 decía «posible parser roto». Cuando funcionaba dio una oferta en cuatro semanas (un «Spanish Teacher» de ISP en Panamá). La configuración y su test de punta a punta se quedan en el repo y un test fija que no está activa. **Para reactivarla**: añadir `"workday"` a `sources_enabled` en `vigia_docencia/profile.py` y quitar ese test; solo si un run de Actions la lee (desde otros sitios puede responder bien). La issue #55 debería cerrarse sola en el primer probe sin Workday.
- **Núcleo v0.17.2 (21/12)**: un bloqueo así sale como `bloqueada por el anti-robots de Cloudflare (HTTP N)` en el log, el probe y la issue de salud, y el vigilante de detalles deja de abrir la oferta de Workday guardada.

**19/12/2026: núcleo v0.17.1.** Si Telegram tarda en contestar, cada envío se intenta 3 veces y lo que no sale se reenvía en el siguiente daily marcado «Con retraso»; antes se perdía (aquí el 18/12: la oposición de Secundaria de la Generalitat Valenciana). Si un daily sale en rojo con `Telegram no respondió: N mensajes guardados`, no se ha perdido nada. Detalle: D48-D53 en vigia-core. Trae también la v0.17.0, que a docencia no le cambia nada (D47).

**Estado (6/11/2026).** En producción con vigia-core **v0.16.2** (mira 3 días hacia atrás). Además de BOE, BOCM y ProfesoresdeELE, desde el 16/10 lee **9 fuentes nuevas** (spec 001): TodoELE, Colegios.es, Novedades de RRHH de la Comunidad, Colegios RC e Inspired (SuccessFactors), CEU e ISP (Workday, desactivada el 20/12), SEK (Teamtailor), TES e Instituto Cervantes. Colejobs, la décima, está **desactivada** desde el 6/11 (ver abajo). El alcance del perfil se amplió el 16/10 (regla 1 del `CLAUDE.md`). Detalle y medidas en [`specs/001-buscar-fuentes-docencia/`](specs/001-buscar-fuentes-docencia/).

## Por comprobar
0. **TES se lee desde su mapa de ofertas y se queda** (29/12; estuvo a prueba) (Laureano, 19/12; D56-D59 del núcleo). Del 19/11 al 19/12 TES contestó al bot con una comprobación anti-robots y dio 0 ofertas cada día con el log diciendo «0 errores». No era un bloqueo a GitHub: pasa desde cualquier sitio. Ahora se lee el mapa que TES publica para los buscadores: trae todas las de español (71 el 19/12), pero solo título (sacado de la dirección), fecha y enlace; sin colegio ni plazo, así que tampoco hay recordatorios de cierre. El primer daily (lunes 21/12) traerá una docena de golpe.
   - **Qué mirar**: en el log, `tes N raw items, 0 errores` con N > 0. Si sale `TES: el mapa de ofertas llegó sin ofertas`, el mapa también está bloqueado.
   - **Se desactiva** (quitar `"tes"` de `sources_enabled`) si el mapa se bloquea, o si algún día menos de la mitad de los avisos de TES son de verdad para el perfil (español para alumnos no nativos; «Spanish language and literature» es lengua materna y no cuenta).
1. **Primer daily real con las fuentes nuevas (lunes 19/10, run 39274370809)**: dos fuentes en error y la issue de salud #51 abierta. Lo demás (avisos del orden de lo simulado: 13 el primer día antes del enricher, luego unos 3-5 al día, sobre todo ELE en el extranjero) sigue por comprobar; cómo: `MANTENIMIENTO.md` §3 del núcleo.
   - **Workday: era el probe, no la lectura.** El probe miraba la raíz del dominio (`https://ceu.wd3.myworkdayjobs.com`), que Workday contesta con 406 a cualquiera, también desde local. La lectura usa la API y estaba bien (0 errores; desde local, también 0 ofertas del perfil esos días). Arreglado en el núcleo ([vigia-core#63](https://github.com/tragabytes/vigia-core/pull/63), v0.16.2, ya aquí): el probe mira `…/COL`. La issue #51 ya solo listaba una fuente el 23/10.
   - **Colejobs: bloquea los servidores de GitHub.** Desde local responde 200 con cualquier cabecera (también sin User-Agent); desde el runner, 403 de Cloudflare a la primera página, en la lectura y otra vez en el probe 17 min después. TodoELE, también detrás de Cloudflare, sí responde al runner. Las medidas del 16/10 se hicieron todas en local y el CI no sale a la red: el 19/10 fue la primera vez que se leyó desde GitHub. No se fuerza (nada de proxies ni de disfrazarse). **Decidido por Laureano (6/11): opción A, desactivarla.** Quitada de `sources_enabled`; la fuente, su registro en `extra_sources` y sus tests siguen en el repo, y un test fija que no está activa. Para reactivarla: añadir `"colejobs"` a `sources_enabled` en `vigia_docencia/profile.py` y quitar ese test; solo tiene sentido si Colejobs deja de bloquear a GitHub (comprobar con `curl` desde un run de Actions, no desde local).
2. **Que el enricher no descarte lo que vale**: en el dashboard, las ofertas de TodoELE, TES y colegios deberían salir como relevantes salvo las que exijan algo imposible (p. ej. universidad con plaza titular). Si descarta muchas, revisar el prompt (`_ENRICHER_SYSTEM_PROMPT`).
3. ~~**Prueba de Haiku 5.5 hasta el 30/10**~~ — **cerrada el 19/12** (D54 del núcleo): el enricher usa Haiku 5.5 y Sonnet 4.6 **de forma fija** y avisa si cualquiera de los dos dice SÍ. Haiku solo se dejaba oposiciones de Geografía e Historia; Sonnet 4.6 solo, los «Teacher of Spanish» británicos y puestos de español en universidades extranjeras. Las discrepancias siguen en el log (`Testigo:`); ya no hace falta mirarlas cada lunes.

## Pendientes
- **Decidir (Laureano): InfoJobs por su API oficial.** Es donde publican muchos colegios (p. ej. Gredos San Diego); la web bloquea. Hace falta que alguien saque una clave en developer.infojobs.net y sus condiciones prohíben guardar sus datos (el bot guardaría solo título y enlace): zona gris. Detalle en `specs/001-buscar-fuentes-docencia/catalogo.md`.
- **Decidir (Laureano): H4 de la spec 001**, lo que no se puede vigilar: recordatorio de Fulbright (no sale en el BOE; abre a mediados de septiembre), PADI, Talento ECM, bolsa de FSIE. La lista de Español en EOI (0592-006) de Madrid está abierta permanentemente.
- **Hueco que queda: ELE en Madrid y online.** Las academias pequeñas de Madrid (Aware, Expanish…) y las ofertas online solo aparecían en agregadores (Jobsora, Jooble) o LinkedIn, descartados por anti-robots, falta de clave o condiciones de uso.
- **TES solo da las 20 más recientes** (la paginación por URL no funciona). Si un día hay más, se perderían; vigilar el volumen.
- **Descartadas en el catálogo** (no volver a mirarlas sin motivo nuevo): sindicatos (van detrás de la Consejería), Nebrija, International House, Lingoda, FORMESPA, Jobsora/Jobijoba/Edutalent, Indeed, Empléate, Fomento, Talento ECM, colegios sin listado. Jooble y LinkedIn, fuera por decisión del 16/10.

Histórico del ROADMAP original en [`historico/ROADMAP.md`](historico/ROADMAP.md).
