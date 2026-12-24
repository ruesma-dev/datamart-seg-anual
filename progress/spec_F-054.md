<!-- progress/spec_F-054.md -->
# F-054 · Notas del spec-author (2026-12-16, spec rehecha)

Spec: `specs/F-054-conocimiento-de-negocio/`. Rama `feature/F-054-conocimiento-de-negocio`, worktree
`.claude/worktrees/f054`, puesta al día con `git merge --no-ff main` (`main` = `bf8eb0a`; conflictos
solo en `BACKLOG.md` y `progress/current.md`, resueltos con lo de `main`; F-054 sigue en
`spec_ready`). Sustituye a la spec del 2026-11-20 (`78b4fc4`), que nunca se aprobó.

## Qué cambia frente a la spec del 2026-11-20

- **Fuente**: el PDF de Control de Costes del 2026-12-10 (41 conceptos, versión de 10/12/2026), en
  `docs/referencia/09_glosario_terminos_ruesma.md`. `07` y `08` quedan marcados como sustituidos.
  Conversión: `markitdown` (la hizo el líder); limpieza de formato con un script del scratchpad
  (pies, cabeceras, viñetas, líneas partidas). Comprobado: **11.948 palabras iguales y en el mismo
  orden** en el Markdown de `markitdown` y en `09`. Barrido de datos sensibles: sin correos,
  teléfonos ni NIF/DNI (grep de `@`, `+34`, nueve cifras y NIF); solo códigos de obra y un importe
  genérico. El PDF no entra en el repositorio.
- **Contenido**: los 41 (+ «analítica frente a contabilidad», del humano), no 16. Todos con
  `definicion: negocio` salvo ese.
- **Vocabulario del contraste**: entra `con_nota` (lo publicable con nota) y `resuelve: NEGOCIO`
  (lo que vuelve a Juan); la lista de pendientes 14-31 desaparece (D4 viejo ya no aplica).
- **Perfiles**: cinco, no cuatro: F-171 añadió el administrativo.
- **Nombres compartidos**: el PDF da el mismo sinónimo a dos conceptos en cuatro parejas (4/39,
  5/22, 19/27, 10/18); R7 deja de prohibirlos y exige que se citen en `relacionados`.
- **Textos de D4** amplían los del D2 viejo con «lo que se factura» de `importe_oficial` (término
  17) y el mes abierto de `total_incurrido_mes` (término 13).
- Diccionario del árbol v91 (la spec vieja decía v80); `PRESUPUESTO_MAX` 39.653 (antes 37.914).

## Mediciones (Azure, SOLO LECTURA, MCP `bbdd-ruesma-azure`, 2026-12-16; solo agregados)

`contexto_bbdd()` sirve ~79.900 caracteres; diccionario PUBLICADO v85 (2026-12-16 05:17 UTC), 339
objetos: el árbol de `main` va por la v91 (la nocturna corre una imagen anterior; ver la entrada
de F-166 en `current.md`).

| Qué | Resultado | Consulta (resumen) |
|---|---|---|
| Incurrido frente a importe, Coste Real | 2026-09: CD 8,751/9,413 M€, CI 1,644/1,735, **CP 1,355/0,022**; 2026-10: CD 11,607/11,665, CI 1,825/1,887, **CP 1,556/0,031** (importe/incurrido) | `mart.fact_seguimiento_mensual` `escenario='Coste Real'`, `GROUP BY anio_mes, categoria` |
| El mes abierto | 2026-11: `total_incurrido_mes` CD −5,814 M€ frente a `importe_mes` +6,724 (CI −0,673, CP −0,067): el incurrido del mes sin cerrar no es cifra | ídem, `anio_mes='2026-11-01'` |
| Referencia PREV / IMPU en `compras.albaranes` | PREV al inicio 46.822 (29.270 sin facturar, 51,88 M€ netos); PREV con prefijo 3.832 (3.727, **−19,22 M€**); IMPU al inicio 3.277 (2.955 a 0); IMPU con prefijo 22 (15 a 0) | `upper(referencia_proveedor) LIKE ...` por marca |
| PREV/IMPU en `compras.v_pbi_albaranes_sin_facturar` (sin `R-ALBARAN-ABSURDO`) | **PREV 94.119 líneas, 239,24 M€; IMPU 16.003, 30,77 M€; resto 16.685, 21,34 M€** (total 291,35) | `JOIN compras.albaranes` por `albaran_id`, `importe_pendiente_facturar < 1e9` |
| Series de comparativo | sin prefijo 20.213, **COMINST 608**, COM 84, DPC 31, COMINSTUTE 11, VAR 7, G 1 | prefijo alfabético de `codigo_comparativo` |
| Contratos internos | 1.296 alarmas de `familia='CONTRATO'` con «INTERNO» en 1.293 contratos (1.279 de tipo 03) | `compras.documento_alarmas` |
| Logins que leen `_meta` | no medido hoy: lo comprueba T13 (R19) con los cinco | — |

De la spec vieja (2026-11-20) y de F-165 (§2 de su design, 2026-11-26), sin volver a medir: la
Planif Inicial rige como plan en 55 obras y 349 obra-meses (29,9 M€); 2.354 de 20.404
comparativos con ofertas reales repiten proveedor; 9 de 14.093 ofertas OBJETIVO llevan «REV».

Leído en el árbol (no en Azure): ningún SQL de `compras/` ni `tesoreria/` filtra PREV o IMPU (solo
`15_alarmas_liquidatoria.sql` busca «PREVISION» en el texto de una alarma); `retenciones.fin_obra`
vence desde `obrctr.fecinigar`/`obr.garfecini` o la última cuatrimestral + 1 mes, con la RPO
informativa (F-095, F-110); `tesoreria.devengo_pendiente_*` parte de la ÚLTIMA versión master, no
de la fase 0; la ficha de `tipo_master` dice que la Planif Inicial cuenta como vigente; `cierre.yaml`
y `R-VENTA-COEFICIENTES` llaman a `importe_oficial` / `*_con_coeficientes` «lo que se factura»;
`postventa.v_coste_obra` es solo de facturas y sin personal; la naturaleza no viaja en las líneas
de `compras` (sí en `descompuestos.lineas.naturaleza_codigo`).

## Contraste: resumen (la tabla completa, en `design.md` §7)

- **Publicables tal cual (12 + 1)**: 5, 9, 20, 23, 24, 27, 28, 30, 32, 33, 36, 37 y
  `analitica_contabilidad`.
- **Con nota (10)**: 6, 15, 16, 19, 21, 25, 38, 39, 40, 41.
- **Difieren y los arregla otra feature (10)**: F-165 → 1, 2, 7, 10, 11, 22, 35; feature nueva de
  PREV/IMPUT (D5) → 4, 26, 34.
- **Difieren y los arregla esta feature (3)**: textos del diccionario → 8, 13, 17 (D4).
- **Contradicen y vuelven a Control de Costes (2)**: 3 (vigencia «anterior a ese mes» frente a la
  decisión D2 (b) de F-165) y 12 (vencimiento desde la RPO frente a F-095/F-110).
- **Sin representación (4)**: 14, 18, 29, 31.

## Hallazgos para el humano (fuera del alcance del glosario)

1. **PREV e IMPUT como pendiente de facturar (D5), ahora medido**: 270 de los 291 M€ que suma
   `compras.v_pbi_albaranes_sin_facturar` son previsiones (239,24) o reimputaciones (30,77). Para
   Control de Costes (términos 4, 26 y 34) no son pendiente de facturar. Entran también en
   `tesoreria.albaranes_pendientes_neto` y, por ahí, en el paso 7 de la caja de F-150. Propuesta:
   feature nueva de prioridad alta, tras confirmar con Juan la marca (pregunta 4).
2. **`total_incurrido_mes` del mes abierto** sale negativo por millones (−5,8 M€ en CD en
   noviembre): la fase sin cerrar aún no tiene «Imp. Incurrido». Lo recoge D4 en la ficha.
3. **El esquema `cierre` no es la hoja de cierre** (término 39): se llama igual y no tiene almacén
   ni amortizables. Va como nota del término; si confunde a Negocio, quizá merezca renombrar sus
   descripciones (no se propone aquí).

## Preguntas a Juan (BORRADOR para el humano, sin enviar)

> Asunto: Glosario del datamart · cinco dudas antes de publicarlo
>
> Juan, gracias por el glosario. Lo publicamos tal cual lo has escrito; donde el datamart aún no
> lo sigue, lo decimos al lado para que la IA avise. Antes, estas dudas:
>
> 1. **Versión vigente (3 y 22).** Dices «la última ABC o Cuatrimestral con fecha anterior a ese
>    mes». el 26-11 decidimos que la Cuatrimestral de febrero rige ya en febrero (el mes de su
>    nombre). ¿Lo dejamos así y ajustas el texto, o rige desde marzo?
> 2. **Referencia antes del ABC (2 frente a 3, 7, 10 y 11).** El 2 dice «hasta el ABC siempre se
>    compara contra el master de Oficina técnica»; los otros, que los indirectos y proporcionales
>    van contra el v1. ¿Pulimos el 2?
> 3. **Retención de garantía (12).** Dices que vence desde la RPO. El datamart cuenta desde el
>    inicio de garantía del contrato con el cliente y, si no lo hay, desde la última cuatrimestral
>    más un mes. ¿Esa fecha de inicio de garantía es la RPO en la práctica?
> 4. **Previsiones y reimputaciones (26 y 34).** ¿La marca es la referencia que empieza por «PREV»
>    o «IMPU»? Hay además 3.832 albaranes con PREV en medio de la referencia, casi todos en
>    negativo: ¿son anulaciones de previsiones? Hoy el datamart cuenta todo eso como pendiente de
>    facturar (unos 270 M€ de 291).
> 5. **Varios.** ¿Cómo se reconoce en Sigrid el ObjetivoRev (6) y el comparativo directo (8)? El
>    postventa provisionado es «1 %, 2 % en viviendas» en el 10 y añade «0,5 % en Ahorramas» en el
>    15. ¿Qué queda «controvertido» de la producción (20)? Y en el incurrido (13): en el coste real
>    hay dos cifras, la medición por el precio y el «Imp. Incurrido», que difieren sobre todo en los
>    proporcionales (octubre: 1,56 M€ frente a 0,03); ¿el incurrido es el «Imp. Incurrido»?
> 6. **Un concepto nuestro para que lo valides**: «Analítica frente a contabilidad»: la
>    contabilidad registra los hechos según el PGC para la sociedad; la analítica reparte el coste
>    entre obras y partidas para el margen de cada obra. Que den cifras distintas no es un error.
> 7. **Mantenimiento.** Proponemos que tú seas el dueño: cuando cambies el PDF de «Manual Sigrid»,
>    nos lo mandas; lo convertimos, el sistema marca qué conceptos han cambiado, los contrastamos
>    con el dato y los publicamos. Después revisas cómo ha quedado. ¿Te parece bien?

## Tests

Este trabajo no toca código: `docs/referencia/`, la spec y este fichero. No se ha ejecutado `bash
harness/init.sh` en el worktree (no tiene `.env`; memoria «La puerta completa, fuera del
worktree»). Se regeneró `BACKLOG.md` con `harness/backlog.py`.

Ejecutados en el worktree los 1.806 tests que leen `features.json`, `BACKLOG.md`, `spec_ready` o
`docs/referencia/` (24 min): **1.773 pasan, 32 `skip` y 1 falla**:
`test_f006_reglas.py::test_f006_r9_la_regla_de_frescura_cita_el_pipeline_real`, por el entorno
(`SigridApiSettings` exige `base_url` y `function_key` y el worktree no tiene `.env`), el mismo
fallo que se anotó el 2026-11-20. No lo causa este cambio.
