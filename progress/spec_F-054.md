<!-- progress/spec_F-054.md -->
# F-054 · Notas del spec-author (2026-11-20)

Spec: `specs/F-054-conocimiento-de-negocio/`. Rama `feature/F-054-conocimiento-de-negocio` desde
`dev` 90d1bfd, worktree `.claude/worktrees/f054`.

## Mediciones (Azure, SOLO LECTURA, MCP `bbdd-ruesma-azure`, login `mcp_sigrid_dm_total`)

Diccionario publicado: v79 (2026-11-20 05:20 UTC). El árbol va por la v80.

| Qué | Resultado | Consulta |
|---|---|---|
| Tamaño de `contexto_bbdd()` | 79.080 caracteres (la fórmula de F-147 sobre el árbol: 37.914, `PRESUPUESTO_MAX`) | la herramienta |
| Los cuatro logins leen `_meta` | `mcp_sigrid_dm_ro`, `_restringido`, `_postventa` y `_total`: `SELECT` cierto en `_meta.diccionario_contexto` y `_meta.diccionario_reglas` | `has_table_privilege(r, '_meta.diccionario_contexto', 'SELECT')` sobre `unnest(ARRAY[...])` |
| Versiones master por tipo (ámbito 8) | ABC 82 (59 obras), Cierre mensual 1.970 (173), Cuatrimestral 424 (121), Planif Inicial 61 (60), Sin clasificar 469 (130); el 11, casi igual | `mart.master_versiones_tipadas` `GROUP BY ambito_id, tipo_master` |
| Categorías de partida | CD 293.281, CI 64.500, CP 8.448, OTRO 34.750 | `stg.partidas` `GROUP BY categoria` |
| Escenarios | Coste Real (3), Coste Planificado (8), Venta Real (7), Venta Planificada (11) | `mart.v_pbi_dim_escenario` |
| Conceptos del cierre | VENTA, GASTOS, INDIRECTOS, DIRECTOS, GENERALES («Costes Generales (Proporcionales)»), BENEFICIO | `cierre.v_pbi_dim_concepto` |
| Incurrido frente a importe, Coste Real, 2026-09 | `importe_mes` 11.749.306,28 y `total_incurrido_mes` 10.460.696,31; por categoría: CD 8,751/8,755 M, CI 1,644/1,698 M, CP 1,355 M / 21.985, OTRO 0/-14.183 | `mart.fact_seguimiento_mensual` `WHERE escenario='Coste Real' AND anio_mes='2026-09-01' GROUP BY categoria` |
| Ofertas ficticias por familia | OBJETIVO 14.093 (9 con «REV» en el nombre), OFICINA_TECNICA 7.473, PLANIFICACION 10.088 (6 con «REV»), FASE_0 852, CUATRIMESTRAL 735, ABC 370 | `compras.comparativo_ofertas` `WHERE es_ficticia GROUP BY familia_ficticia, nombre LIKE '%REV%'` |
| Ofertantes frente a ofertas | 2.354 de 20.404 comparativos con ofertas reales repiten proveedor | `count(DISTINCT proveedor_id) < count(*)` por comparativo, `NOT es_ficticia` |
| Previsiones en albaranes | `referencia_proveedor` PREV…: 46.016 albaranes, 50,34 M€ netos, 28.711 sin `facturado_sigrid`; IMPU…: 3.219 (3.218 sin facturar); «PREVISION» en la descripción: 361 | `compras.albaranes` agrupado por la marca |

Del término 3 (F-165), las cifras de su spec: 55 obras toman la Planif Inicial como plan en 349
obra-meses (29,9 M€ de coste planificado); 18 obras con ABC y sin Planif Inicial no tienen
planificado antes del ABC (`git show feature/F-165-version-vigente-master:specs/F-165-version-vigente-master/design.md`, §5).

Leído en el árbol (no en Azure): `compras.v_pbi_albaranes_sin_facturar` y
`tesoreria.albaranes_pendientes_neto` no filtran PREV ni IMPUT (ningún `PREV`/`IMPU` en
`sql/compras` ni `sql/tesoreria`); `retenciones.fin_obra` cuenta el vencimiento desde
`obrctr.fecinigar`/`obr.garfecini` o la última cuatrimestral + 1 mes y deja la recepción provisional
como INFORMATIVA (F-095, F-110); `compras.yaml` llama «coste incurrido documental» a
`v_pbi_partida_coste` y P14 de `00_global.yaml` responde «partidas con más coste incurrido» con ella.

## Hallazgos para el humano (fuera del alcance del glosario)

1. **PREV e IMPUT como pendiente de facturar** (D6). Para Control de Costes no lo son; el datamart
   los cuenta en `compras.v_pbi_albaranes_sin_facturar` y en `tesoreria.albaranes_pendientes_neto`,
   y por ahí en la caja de F-150. Propuesta: feature nueva tras confirmar con Juan la marca
   (pregunta 5).
2. **La ficha de `total_incurrido`** dice que coincide con cantidad por precio «salvo céntimos»; en
   septiembre difiere en 1,29 M€, casi todo CP calculado (D2, pregunta 1).
3. **`comparativos.n_ofertas_reales`** cuenta ofertas, no ofertantes (D2).

## Tests al pasar a `spec_ready`

Pasar F-054 de `todo` a `spec_ready` no toca código. Se ejecutó `python harness/backlog.py`. No se
ha ejecutado `bash harness/init.sh` en el worktree: no tiene `.env` y la puerta completa la pasa el
líder fuera (memoria «La puerta completa, fuera del worktree»). Si algún test depende del estado de
F-054 en `features.json`, saldrá ahí; el spec-author no lo ha tocado.

Ejecutados en el worktree los 1.590 tests que leen `features.json`, `BACKLOG.md` o `spec_ready`:
1.556 pasan, 31 `skip` y 3 fallan, y ninguno de los 3 lo causa este cambio. Son del entorno:
- `test_base_de_la_puerta.py::test_en_este_repositorio_la_base_no_esta_rezagada` y
  `test_f112_r2_...`: «la base `main` se ha quedado por detrás de `dev`». Ya fallaba antes del
  cambio: se comprobó con `git stash`.
- `test_f006_reglas.py::test_f006_r9_...`: `SigridApiSettings` exige `base_url` y `function_key`, y
  el worktree no tiene `.env`.

## Preguntas a Juan (BORRADOR, sin enviar)

> Asunto: Glosario del datamart · dudas sobre los términos 1 a 13
>
> Juan, gracias por los términos. Antes de publicarlos para la IA los hemos contrastado con lo que
> calcula hoy el datamart. Tus definiciones se publican literales; donde el dato todavía no las
> sigue, lo publicamos al lado para que la IA lo avise. Nos quedan estas dudas:
>
> 1. **Incurrido.** En el coste real de Sigrid hay dos cifras: la medición por el precio y el
>    «Imp. Incurrido». En septiembre de 2026 difieren en 1,29 M€, casi todo en proporcionales
>    (1,36 M€ frente a 0,02 M€). ¿El incurrido es el «Imp. Incurrido», sin los proporcionales
>    calculados? ¿La hoja de cierre usa la otra?
> 2. **Retención de garantía.** Dices que vence desde la RPO. El datamart cuenta desde la fecha de
>    inicio del periodo de garantía del contrato con el cliente y, si no la hay, desde el último mes
>    de la última cuatrimestral más un mes. ¿Esa fecha de inicio de garantía es la RPO en la
>    práctica?
> 3. **Objetivo revisado.** ¿Cómo se reconoce en Sigrid la oferta «ObjetivoRev»? Por el nombre solo
>    encontramos 9 ofertas.
> 4. **Comparativos de instalaciones y directos.** ¿Qué serie o marca los distingue en Sigrid?
> 5. **Previsiones e imputaciones.** ¿La marca es la referencia del proveedor que empieza por
>    «PREV» o «IMPU»? Hay 46.016 albaranes PREV y 3.219 IMPU. Hoy el datamart los cuenta como
>    pendientes de facturar.
> 6. **Dos términos que escribimos nosotros**, para que los valides o los corrijas:
>    - «Valorada / cuatrimestral»: la planificación temporal (tipo Gantt) que se guarda en Sigrid,
>      primero con el ABC y luego cada cuatro meses (febrero, junio y octubre).
>    - «Analítica frente a contabilidad»: la contabilidad registra los hechos según el PGC para el
>      balance y la cuenta de resultados de la sociedad. La analítica reparte el coste entre obras y
>      partidas para conocer el margen de cada obra. Que den cifras distintas no es un error.
> 7. **Almacén.** Lo definiste en el texto del incurrido («coste incurrido sin partida asociada»),
>    pero sigue en tu lista de pendientes (14). ¿Publicamos esa definición?
> 8. **Quién mantiene el glosario.** Proponemos que Control de Costes sea el dueño del contenido.
>    Para añadir o cambiar un término, nos lo mandas por correo con el formato de siempre (qué es,
>    sinónimos, cuándo y cómo, trampas). Nosotros lo pasamos al repositorio, lo contrastamos con el
>    dato y lo publicamos. Después tú revisas cómo ha quedado. ¿Te parece bien?
