<!-- progress/current.md -->
# Estado actual · 2026-09-09 (miercoles; F-025, F-068 y F-066 cerradas)

> **PURGADO tres veces.** C2 pide que este fichero describa **solo la sesion
> activa**. El 2026-09-06 bajo de 1.263 a 638 lineas; el 2026-09-09 (pasada 3
> del review de F-066) se le quitaron las 253 lineas de la fase 7 de F-025; y
> hoy, al cerrar F-066, se retiran sus tres secciones y la de la averia
> nocturna del 07, ya resuelta. **Nada se pierde**: F-025, F-068 y F-066 tienen
> su resumen en `progress/history.md`, y el detalle vive en los informes
> `impl_*`/`review_*`/`incidencia_*` de `progress/` y en las specs.

## 2026-12-25 · F-177 `in_review` (APPROVED en la pasada 2, puerta verde, T19 y T21 hechas) · previsiones y reimputaciones no son pendiente de facturar

- Arrancada por el humano el 2026-12-25 («F177»), por delante de F-165. Rama
  `feature/F-177-prev-imput-no-pendiente` desde `main` `8c17212`, worktree `.claude/worktrees/f177`.
- Evidencia nueva (2026-12-25, Azure, solo lectura, obra 0696): `tesoreria.albaranes_pendientes_neto` da
  2,38 M€ netos y unos 1,78 M€ son PREV.
- **Spec escrita (spec-author, 2026-12-25)**: `specs/F-177-prev-imput-no-pendiente/` (requirements 145
  líneas, 28 R; design 240; tasks, 21). Mediciones, hallazgos y el borrador para Juan Romero (sin
  enviar): `progress/spec_F-177.md`. Rigor `critico` confirmado (disparadores 1 dinero y 4 contrato
  público). Cruza la frontera: `azure-apps/datamart_seg_anual.md`. No se ha tocado código ni
  `harness/features.json`; `bash harness/init.sh` NO ejecutado (worktree sin `.env`).
- **Lo medido que manda** (Azure, solo lectura; `raw` no se lee por el MCP y no hizo falta: la réplica
  desde `compras` da exactamente lo publicado): la vista sin facturar suma 300,90 M€, de los que 241,69
  son previsiones y 31,37 reimputaciones (quedará en 27,84); en la caja, el paso 7 baja de 9,49 a 4,30
  M€ de albaranes y **5,16 M€ de previsión viva (1,78 en la 0696) ya están en lo ejecutado del cierre,
  sin factura ni pago: si se quitan sin sustituto, desaparecen de la caja**.
- **Decisiones abiertas para el humano** (`design.md` §12, «Decidido» vacío; lo recomendado entre
  paréntesis): D1 la marca (la referencia CONTIENE `PREV` o `IMPU`); D2 cómo salen en `compras`
  (columna `clase_albaran` en tres tablas, dos vistas filtradas y la vista nueva
  `v_previsiones_vivas`); **D3 qué hace la caja con las previsiones vivas** (ingrediente aparte
  `tesoreria.previsiones_vivas_neto` + hipótesis H31 con defecto `COMO_ALBARAN`; el catálogo pasa a 31);
  D4 el orden del FIFO (antes: cada clase con la suya); D5 las 333 reimputaciones que no suman cero
  (fuera igual, localizables); D6 la confirmación con Control de Costes (glosario literal + dato; aviso
  ANTES de desplegar, sin esperar respuesta); D7 dónde vive la regla (`stg.fn_clase_albaran`).
- **Spec APROBADA por el humano el 2026-12-25 («Ok»)** con D1-D7 en la opción recomendada, ya en «Decidido».
  El implementer se lanza cuando `init.sh` termine en verde en el checkout principal (`dev` `059edcd`).
- El punto (1) de abajo ya es **F-180** (`pending`).
- **Para el humano, fuera del alcance**: (1) en 13 de las 22 obras de la receta el «último cierre» de
  la caja es diciembre, el mes abierto (real de la 0696 en diciembre: −246.775 €); (2) 7,04 M€ de
  previsiones vivas anteriores a 2025 en 370 obras (review, observación 3: este 7,04, y el «7,0 M€» del
  borrador a Juan Romero en `progress/spec_F-177.md`, salen del FIFO por línea de la spec §3, y la vista
  `compras.v_previsiones_vivas` NO los reproduce: si el correo sale, que diga cómo se midió o que remita a
  `dias_desde_ultima_prevision`); (3) la regla `S-COM-PROFORMA-ES-ALBARAN` de
  `azure-apps/sigrid_conocimiento/compras.yaml` (de sigrid-api) excluye por prefijo y se queda corta.
- **Implementación (implementer, 2026-12-25)**: T1-T15 y T20 hechas en la rama, un commit por tarea;
  informe en `progress/impl_F-177.md` (trazas RED, tests ajenos adaptados; las cinco desviaciones,
  aceptadas por el humano el 2026-12-26). `azure-apps` en commit aparte `fb707bb`, **sin push**. Quedan T16-T18 (MANUAL, abajo).
- **Estado al 2026-12-27**: reviewer principal APPROVED en la pasada 2 (`cd957c68`, `progress/review_F-177.md`).
  **T21**: la puerta completa del líder (`ARNES_SIN_CACHE=1 bash harness/init.sh`, copia principal con `.env`,
  2026-12-26) dio exit 0, 16.620 passed, 2.920 skipped, en 12.649,48 s, con `PUERTA COBERTURA` al 100,0 %
  (28/28). **T19**: la campaña (`progress/mutacion_F-177.md`) acabó en 7 timeouts y 0 veredictos
  (`--timeout 2400` frente a una base de 3.004,5 s). La sustituye el juicio a mano de los 7 mutantes de
  dominio, que hizo el líder y repitió el implementer con el mismo resultado: 6 muertos y
  `proyeccion_caja.py:475` equivalente. **El humano aceptó el 2026-12-27** («Ok») el juicio a mano, el
  475 y M4 del SQL (`09`:119) como equivalentes. Evidencias: `progress/impl_F-177.md`.
- **Diccionario v95 (SIN PUBLICAR): 379 objetos, 3455 columnas y 192 de consumo** (+3:
  `stg.fn_clase_albaran`, `compras.v_previsiones_vivas` y `tesoreria.previsiones_vivas_neto`).
- **Antes de desplegar (D6)**: avisar a Control de Costes de que el total de
  `compras.v_pbi_albaranes_sin_facturar` cae de 300,9 a 27,8 M€ (las previsiones siguen en el coste), sin
  esperar respuesta. **Tras publicar la v95**: `estado_servidor()` de `mcp-bbdd` (cachea el diccionario).
- **MANUAL tras la primera nocturna con la imagen nueva** (solo lectura; el comando exacto, entero, está en
  `specs/F-177-prev-imput-no-pendiente/tasks.md`, **salvo la consulta de `compras.v_previsiones_vivas` de
  T16, que solo está aquí** (review, observación 2); el «antes», en `progress/spec_F-177.md` §2):
  - **T16 (R27, `compras`)**: la consulta por `clase_albaran` sobre `compras.albaran_lineas` JOIN
    `compras.albaranes` (ALBARAN y PROFORMA, `abs < 1e8`, `GROUP BY 1`). Antes (25-12): NORMAL 18.181 líneas
    / 27,84 M€; PREVISION 94.686 / 241,69; REIMPUTACION 16.142 / 31,37. `SELECT count(*), round(sum(
    importe_pendiente_facturar) / 1e6, 2) FROM compras.v_pbi_albaranes_sin_facturar WHERE abs(importe) <
    1e8 AND abs(importe_pendiente_facturar) < 1e8` igual a la fila NORMAL. `SELECT tipo_doc, count(*),
    round(sum(importe) FILTER (WHERE abs(importe) < 1e8), 2) FROM compras.fact_compras_linea GROUP BY 1`
    sin salto. `SELECT count(*), count(*) FILTER (WHERE clase_albaran IS NULL) FROM compras.albaranes`
    (≥ 322.112 y 0). Y la cifra de la ficha de la vista nueva: `SELECT round(sum(importe_prevision_viva) /
    1e6, 2), round(sum(importe_prevision_viva) FILTER (WHERE importe_prevision_viva > 0) / 1e6, 2),
    count(*) FILTER (WHERE importe_prevision_viva < 0) FROM compras.v_previsiones_vivas` (de la spec:
    12,62 / 13,50 / 139; si no casa, se corrige la ficha).
  - **La primera noche con la imagen nueva** (review, observación 1): `compras/01_documentos.sql` llama a
    `stg.fn_clase_albaran`, que crea el último sub-paso de `build_stg`. Si `build_stg` falla antes de
    llegar a él, falla `build_compras` (su `01`). Las noches siguientes la función ya existe y persiste.
    Si pasa, se relanza `build_stg` y luego `build_compras`.
  - **T17 (R27, `tesoreria`)**: el `UNION ALL` de `albaranes_pendientes_neto` y `previsiones_vivas_neto`
    (neto, paso 7 = `NOT tras_cierre AND meses_antiguedad <= 6`, obra 0696 = `obra_id = 2419057`). Antes
    (réplica del 25-12): albaranes 5,063 / 4,303 / 0,595; previsiones 5,188 / 5,159 / 1,782.
  - **T18 (R28)**: `SELECT step, started_at, status, round(extract(epoch FROM finished_at - started_at)) AS s
    FROM _meta.etl_runs WHERE step IN ('build_stg', 'build_tesoreria', 'build_compras') ORDER BY step,
    started_at DESC LIMIT 24`: SUCCESS y duración ≤ mediana de las 7 anteriores + 10 %. Antes, comprobar la
    imagen del job (memoria «El repositorio en verde no es producción»).

## 2026-12-24 · F-054 `done` · desplegada el 2026-12-25

- Cerrada con el OK del humano el 2026-12-24; resumen en `progress/history.md`. `main` `8c17212`, `dev`
  `059edcd`; push y despliegue hechos por el líder con autorización expresa y puntual del humano. Imagen
  `r20261225-0002` (anterior, `r20261221-2333`).
- **T13 VERIFICADA (2026-12-25, solo lectura)**: ejecución `caj-datamart-seg-dev-29969280` Succeeded, 5 h 49 min,
  181 pasos SUCCESS; `estado_servidor()` «versión 94 cargada»; `check-diccionario` con código 0 (376 fichas,
  42 términos, 24 consultas con plan); los cinco logins leen `_meta.glosario`.
- **T14, a medias**: las tres preguntas de R25 se hicieron sobre la obra 0696. Las cifras principales
  recalculadas cuadran y la tercera avisa de PREV e IMPUT; la respuesta usa los objetos del glosario pero no
  los nombra, ni dice que la definición de incurrido (término 13) está por confirmar. El humano
  dio por buena la respuesta el 2026-12-25 («Ok a la t14»). **Falta**: que Juan Romero confirme que conoce el
  procedimiento de actualización del glosario (va en el correo unificado, sin enviar).
- **Sin decidir (humano)**: el correo a Juan Romero con los términos 3, 8, 12 y 13 (borrador en
  `progress/spec_F-054.md`, sin enviar) y las dos mejoras del reviewer al protocolo del implementer (pasar
  `test_f025` al tocar un doble de `PostgresClient`; buscar en `tests/` las frases que se quitan del diccionario).
- **Diccionario v94 (publicado): 376 objetos, 3427 columnas y 190 de consumo** (+1: `_meta.glosario`).

## 2026-12-20 · arnés 1.10.1 -> 1.18.0 en `chore/arnes-1.18.0`

- Chore sin spec (plan aprobado por el humano). Worktree `.claude/worktrees/arnes118`, desde `main`
  `4a193fc`; commits `911c32c` (genérico del instalador), `1b2f570` (adaptados, fusión a tres bandas
  sin conflictos) y `71c038f` (`test_f020_r10` descuenta el cuerpo de `ok()`). Sin push.
- Tests del arnés: 9437 passed, 91 failed (90 de CLI por falta de `.env` en el worktree + el de F-020,
  ya arreglado), 2537 skipped; `test_f059_r7`/`r9` 5 de 5; muestra del datamart 1047 passed.
- Puerta completa (líder, checkout principal con `.env`, rama `tmp/puerta-arnes118` = `600b295`,
  2026-12-20 12:27-15:07): 15065 passed, **1 failed**, 2801 skipped en 2 h 40 min. Los 90 de CLI, en
  verde. El único rojo, `test_f173_azure_apps_no_diverge_de_lo_generado`, NO es del arnés: azure-apps ya
  lleva el `datamart_modelo.yaml` de F-099 (`eeb11d8`, 111 tablas) y `main` aún no tiene F-099 (102).
  Comprobado: lo que genera esta rama es idéntico byte a byte a `eeb11d8^`. Se cura al integrar F-099.
  Resto de la puerta: modelos por rol OK, CAPA E2E N/A, cobertura/tamaño/carril N/A (rama sin feature).
- **Integrada con el OK del humano (2026-12-21)**: `main` `7f228e3` y `dev` `1d0c457`, sin push. El
  spec-author queda en Fable, el de serie (el humano no pidió seguir en Opus). Detalle:
  `progress/impl_arnes-1.18.0.md`.

## 2026-12-21 · F-099 `done` · desplegada el 2026-12-23

- Cerrada con el OK del humano el 2026-12-21; resumen en `progress/history.md`. Merges a `main` y `dev`.
- **Pendiente (humano)**: push; imagen nueva del job `caj-datamart-seg-dev`; la nocturna publica el
  diccionario v93 con esa imagen; reiniciar `mcp-bbdd`. Hasta entonces la imagen vieja deja los objetos
  de F-099 con la foto del 2026-12-19 y `contrato_nombre` vuelve a salir vacío.
- **Desplegada (2026-12-23)**: nocturna del 2026-12-23 con la imagen `r20261221-2333`, 181 pasos SUCCESS,
  diccionario v93 publicado a las 05:36 UTC; `estado_servidor()` da «versión 93 cargada» (sin reinicio:
  `mcp-bbdd` recarga solo). Avisada la sesión «Mcp» de que `ventas.documento_adjuntos` ya se puede usar.

## 2026-12-17 · F-176 `done` (OK del humano) · el historial de procesos de los efectos

- Cerrada con el OK del humano el 2026-12-17 (que acepta la evidencia de mutación sin repetir la
  campaña); resumen en `progress/history.md`. Quedan T10 y T11 MANUAL (abajo) y, con la imagen nueva,
  publicar el diccionario v92 y reiniciar `mcp-bbdd`. `azure-apps`: `72ec797`, sin push.
- **Diccionario v92 (SIN PUBLICAR): 357 objetos, 3193 columnas y 180 de consumo** (+2 objetos, las dos
  `efecto_procesos`; +45 columnas, 22 de la general y 23 de la completa; +2 de consumo).

### T10 · MANUAL (humano), contra el Postgres LOCAL/dev del `.env` (R23, R25)

`python main.py build-tesoreria` → SUCCESS, con la guarda de `03c` pasada. Después:
```sql
BEGIN READ ONLY;
SELECT orden, proceso, estado_origen_codigo, estado_destino_codigo, fecha, hora,
       asiento_id IS NOT NULL AS con_asiento, es_ultimo
FROM tesoreria.efecto_procesos WHERE efecto_id = 2869178 ORDER BY orden;
SELECT pg_size_pretty(pg_total_relation_size('tesoreria.efecto_procesos')),
       pg_size_pretty(pg_total_relation_size('tesoreria_restringida.efecto_procesos'));
ROLLBACK;
```
Esperado (T1g, `progress/spec_F-176.md` §6): **2 filas**. 1 · «Aprobar factura» PDT → APR, 2026-11-27
13:05:36, sin asiento, `es_ultimo` falso. 2 · «Emisión de carta de pago» APR → EMI, 2026-12-11 13:20:46,
sin asiento, `es_ultimo` verdadero (último = EMI). Anotar del log la duración de los sub-pasos
`efecto_procesos_completo` y `efecto_procesos_general` (estimado 1-3 min frente a los 9 min 16 s de
`build_tesoreria` y las 5 h 17 min 15 s de la nocturna del 2026-12-16) y los dos tamaños (≈ 100-150 MB).

### T11 · MANUAL (humano), la misma base (R24), ±0,5 puntos contra T1
```sql
BEGIN READ ONLY;
SELECT sentido, restringido, count(*), count(DISTINCT efecto_id), count(asiento_id),
       count(*) FILTER (WHERE proceso_id IS NULL), count(nombre_usuario),
       avg((encaja_con_anterior)::int)
FROM tesoreria_restringida.efecto_procesos GROUP BY 1, 2;
SELECT count(*) FILTER (WHERE p.estado_destino_id = e.estado_codigo), count(*)
FROM tesoreria_restringida.efecto_procesos p
JOIN tesoreria_restringida.efectos e USING (efecto_id) WHERE p.es_ultimo;
SELECT (SELECT count(*) FROM tesoreria.efecto_procesos) AS general,
       (SELECT count(*) FROM tesoreria_restringida.efecto_procesos) AS completa;
ROLLBACK;
```
Esperado (T1a-T1f): PAGO no restringido 511.312 pasos de 209.522 efectos; PAGO restringido 52.086 de
28.659; COBRO 18.543 de 17.249 (con asiento 13.548; fuera de catálogo 6.843). Pagos: con asiento 222.157
y fuera de catálogo 141.941 entre las dos filas de PAGO. Nombre: 560.294 de 581.941 (96,3 %). Último =
estado actual: 237.931 + 17.223 de 255.430 (99,9 %). General 529.855, completa 581.941.

## 2026-12-15 · F-166 `done` (OK del humano) · la ficha de obra completa

- Cerrada con el OK del humano el 2026-12-15; resumen en `progress/history.md`. Quedan T13 y T14
  MANUAL tras la nocturna con la imagen nueva (abajo). `azure-apps`: `73e11b2` y `15219de`, sin push.
- **Diccionario v91 (SIN PUBLICAR): 355 objetos, 3148 columnas y 178 de consumo** (+2 objetos,
  `raw.auxdel` y `personal.obra_personas`; +32 columnas: 23 de `maestro.obras`, 3 de la cabecera y 6 de
  la vista nueva; +1 de consumo, la vista).
- **Aviso para Negocio**: la delegación está en **35 de 928 fichas**; solo se completa en Sigrid.

### T13 · MANUAL (humano), tras la nocturna con la imagen nueva (R27, R28)

En `psql` contra `sigrid_dm`, solo lectura. Esperado: las cifras del 2026-12-10 (manda `raw` de esa
noche): 928 / 3 / 928 / 35 / 35 / 18 / 47 / 8 / 486 / 27 / 674 / 0 / 42 / 43 / 44 / 461 / 0.

```sql
BEGIN READ ONLY;
SELECT (SELECT count(*) FROM raw.obr), (SELECT count(*) FROM raw.auxdel), count(*),
       count(delegacion_id), count(codigo_delegacion), count(*) FILTER (WHERE es_ute),
       count(*) FILTER (WHERE es_obra_publica), count(*) FILTER (WHERE debe_presentar_documentacion),
       count(agente_comercial_id), count(obra_potencial_id), count(almacen_id), count(almacen_alquiler_id),
       count(delegado_id), count(jefe_grupo_id), count(jefe_administracion_id), count(administrativo_obra_id),
       count(*) FILTER (WHERE aplica_incremento_compra_venta OR usa_fecha_tarifa_ventas OR usa_fecha_tarifa_compras)
FROM maestro.obras;
-- La 0723. Esperado: MAD / t / t / t / t
SELECT codigo_delegacion, delegado_id IS NOT NULL, jefe_grupo_id IS NOT NULL,
       jefe_administracion_id IS NOT NULL, administrativo_obra_id IS NOT NULL
FROM maestro.obras WHERE clave_obra = '1-0723';
-- La cabecera. Esperado: ≈ 637 / 35 / 35
SELECT count(*), count(delegacion_id), count(codigo_delegacion) FROM cierre.v_pbi_cierre_cabecera;
ROLLBACK;
```

### T14 · MANUAL (humano), la misma noche (R29)

```sql
BEGIN READ ONLY;
-- Esperado: ADMINISTRATIVO_OBRA 461, AGENTE_COMERCIAL 486, DELEGADO 42, JEFE_ADMINISTRACION 44,
-- JEFE_GRUPO 43, TECNICO_RESPONSABLE 497, y count(nombre_persona) = count(*) en cada fila.
SELECT cargo, count(*), count(nombre_persona), count(DISTINCT persona_id)
FROM personal.obra_personas GROUP BY cargo ORDER BY cargo;
-- Ningún código de persona publicado. Esperado: 0
SELECT count(*) FROM personal.obra_personas p JOIN raw.con c ON c.ide = p.persona_id
WHERE p.nombre_persona = c.cod;
-- Ninguna columna de código o documento de persona. Esperado: 0 filas
SELECT table_schema, table_name, column_name FROM information_schema.columns
WHERE (table_schema, table_name) IN (('maestro','obras'), ('cierre','v_pbi_cierre_cabecera'),
                                     ('personal','obra_personas'))
  AND column_name ~ '(dni|nif|cod).*(persona|delegado|jefe|administrativo|agente|tecnico)';
ROLLBACK;
```

Con el login del perfil restringido: `SELECT 1 FROM personal.obra_personas LIMIT 1` = «permission
denied». Después, `python main.py check-diccionario`, `python main.py publicar-diccionario` (lo
autoriza el humano: es una escritura en Azure) y reiniciar `mcp-bbdd`.

## 2026-12-14 · F-111 `done` (OK del humano) · los nombres de partida por el ancestro real

- Cerrada con el OK del humano el 2026-12-14; resumen en `progress/history.md`. Queda la T11 MANUAL
  tras desplegar (abajo).
- **Diccionario v90 (SIN PUBLICAR): 353 objetos, 3116 columnas y 177 de consumo** (F-111 no añade
  objetos ni columnas: solo textos, el ámbito de `R-PARTIDA-CODIGO-NO-UNICO` y la versión).

### T11 · MANUAL (humano), tras desplegar la imagen de F-111

1. Despliegue (imagen nueva, o `build-mart` + `build-cierre` con su autorización).
2. Contrastar el «Árbol Presupuesto» de Power BI en 0626, 0404 y 0444 antes y después, y confirmar
   qué columnas lee el visual y si hay medidas o filtros sobre literales de etiqueta (R20).
3. Detalle de indirectos (R19), solo lectura y fuera de la ventana nocturna, en `psql` contra
   `sigrid_dm` (sintaxis y columnas validadas el 2026-12-14 con el MCP `bbdd-sigrid` y `LIMIT 0`, sin
   leer datos: el detalle no cabe en sus 30 s). Cada consulta va en su propia transacción:
   - (a) **Antes y después** (esperado: las nueve cifras idénticas; un solo céntimo distinto es un fallo de R8):
     ```sql
     BEGIN READ ONLY; SET LOCAL statement_timeout = '300s';
     SELECT count(*) AS filas, count(*) FILTER (WHERE es_infraestructura) AS filas_infra,
            sum(ejecutado_origen), sum(ejecutado_mes), sum(importe_fase0),
            sum(ejecutado_mes_periodif), sum(ejecutado_mes_periodif_inc),
            sum(ejecutado_mes_periodif_lineal), sum(ejecutado_mes_periodif_lineal_inc)
     FROM cierre.v_pbi_cierre_indirectos_detalle;
     ROLLBACK;
     ```
   - (b) **Después**, R7 en vivo (esperado: `distintas` = 0 y `unidas` = `filas` de (a)):
     ```sql
     BEGIN READ ONLY; SET LOCAL statement_timeout = '300s';
     SELECT count(*) AS unidas,
            count(*) FILTER (WHERE det.grupo_nombre IS DISTINCT FROM dim_grupo_nombre
                                OR det.subcategoria_nombre IS DISTINCT FROM dim_subcategoria_nombre) AS distintas
     FROM cierre.v_pbi_cierre_indirectos_detalle AS det
     JOIN (SELECT obra_id, grupo_cod, subcategoria_cod, grupo_nombre AS dim_grupo_nombre,
                  subcategoria_nombre AS dim_subcategoria_nombre
           FROM cierre.v_pbi_dim_subcategoria_ci) AS dim USING (obra_id, grupo_cod, subcategoria_cod);
     ROLLBACK;
     ```
   - (c) **Antes y después** del despliegue, las obras con « / » en el nombre. Esperado: las obras que
     aparecen **después y no antes** son solo de la lista 0444, 0517, 0584, 0644, 0676, 0692, 0693 y
     0694, e incluyen al menos 0444 y 0517; una obra nueva fuera de la lista es un fallo. Las que **ya
     salían antes** siguen igual: son nombres de Sigrid con « / » escrito, no fusiones (medido el
     2026-12-14 en la dimensión vigente: 0500, 0502, 0548, 0676-B y 0727; con hecho de coste, las cuatro
     últimas). Las seis del respaldo (0584, 0644, 0676, 0692, 0693, 0694) también funden en su terna
     `CI`/(sin detalle) y salen con « / »:
     ```sql
     BEGIN READ ONLY; SET LOCAL statement_timeout = '300s';
     SELECT obra_id, codigo_obra, count(*) AS filas
     FROM cierre.v_pbi_cierre_indirectos_detalle
     WHERE grupo_nombre LIKE '% / %' OR subcategoria_nombre LIKE '% / %'
     GROUP BY obra_id, codigo_obra ORDER BY codigo_obra, obra_id;
     ROLLBACK;
     ```
4. `python main.py publicar-diccionario` (v90, con la imagen ya en el job) y reinicio de `mcp-bbdd` (R21).

## 2026-12-12 · F-169 `done` (OK del humano) · los cobros AGR en sus facturas y la retención de cliente conciliada

- Resumen en `progress/history.md`; informes `impl_F-169.md`, `review_F-169.md` (APPROVED pasada 2 y de
  evidencias) y `mutacion_F-169.md`. Puerta del líder en verde: 14851 passed, cobertura 177/177.
- **Diccionario v89 (SIN PUBLICAR): 353 objetos, 3116 columnas y 177 de consumo.**
- **Pendiente**: push del humano (datamart y azure-apps `f866d7b`), despliegue de la imagen y, tras la
  nocturna, T13 y T14 (MANUAL, abajo). La primera nocturna ingiere `raw.cypcyp` (tabla 101).

### T13 · MANUAL (humano o líder, solo lectura), tras la nocturna con la imagen de F-169

Antes: la nocturna (`run-all --full`) ingiere `cypcyp` sola; a mano, `python main.py ingest --table cypcyp
--full`, `build-retenciones` y `build-ventas`. Después, en Azure y en solo lectura:

```sql
-- 1) la suma de aporta es la diferencia de cada cuenta (debe dar 0)
SELECT count(*) FILTER (WHERE abs(s - d) >= 0.01) FROM (SELECT v.cuenta_id, v.diferencia d, sum(c.aporta) s
  FROM retenciones.v_cuadre_cliente v JOIN ventas.retencion_conciliacion c USING (cuenta_id) GROUP BY 1, 2) x;
-- 2) por categoría, contra progress/spec_F-169.md §4 (SIN_EXPLICAR <= 0,6 M en valor absoluto)
SELECT categoria, count(*), sum(aporta) FROM ventas.retencion_conciliacion GROUP BY 1;
-- 3) cobertura de lo agrupado (>= 0,95)
SELECT sum(e.importe * a.fraccion) FILTER (WHERE a.factura_id IS NOT NULL) / sum(e.importe * a.fraccion)
FROM ventas.cobro_agrupado_factura a JOIN tesoreria.efectos e USING (efecto_id)
WHERE e.estado_tesoreria <> 'BAJA';
-- 4) permisos, en este orden: t, t, f, t (el restringido lee todo `retenciones`:
--    `config/settings.py`, sin exclusiones; `grants.py`, SELECT ON ALL TABLES IN SCHEMA)
SELECT has_table_privilege('mcp_sigrid_dm_ro', 'ventas.retencion_conciliacion', 'SELECT'),          -- t
       has_table_privilege('mcp_sigrid_dm_ro', 'retenciones.apuntes_contables_cliente', 'SELECT'),  -- t
       has_table_privilege('mcp_sigrid_dm_restringido', 'ventas.retencion_conciliacion', 'SELECT'), -- f
       has_table_privilege('mcp_sigrid_dm_restringido', 'retenciones.apuntes_contables_cliente', 'SELECT'); -- t
```

`publicar-diccionario` (v89) solo con la imagen ya en el job (R33) y reinicio de `mcp-bbdd`.

### T14 · MANUAL (humano): aviso a Control de Costes

Con `progress/spec_F-169.md` §7 actualizado con las cifras de T13 y la lista de cuentas a revisar (R34).
Sin enviar todavía: cuando se envíe, anotar aquí la fecha del correo.

## 2026-12-11 · F-175 `done` (OK del humano) · la caja sin coeficiente doble y la retención por mecanismo

- Resumen en `progress/history.md`; informes `impl_F-175.md`, `review_F-175.md` (APPROVED pasada 4) y
  `mutacion_F-175.md`. Puerta del líder en verde: 14698 passed, cobertura 13/13.
- **Diccionario v88 (SIN PUBLICAR): 348 objetos, 3044 columnas y 174 de consumo.**
- **Pendiente**: push del humano (datamart y azure-apps `289325b` + `e7e8ff9`), despliegue de la imagen y,
  tras la nocturna, T13 y T14 (MANUAL, abajo). La guarda R12 del hueco puede parar `build_tesoreria` en una
  obra que mezcle `DESCUENTO` y `EFECTO` con venta real negativa: mirarlo en T13.

### T13 · MANUAL (humano o líder, solo lectura), tras la nocturna con la imagen de F-175

```sql
-- 1) obra-mes = partida, al céntimo (debe dar 0)
SELECT (SELECT SUM(pendiente) FROM tesoreria.devengo_pendiente_partida WHERE concepto='VENTA')
     - (SELECT SUM(importe_pendiente) FROM tesoreria.devengo_pendiente_obra_mes WHERE concepto='VENTA');
-- 2) el hueco por obra (dif = 0 en todas; Σ hueco ≈ 2,61 M EUR con los datos del 10-12)
SELECT c.clave_obra, c.real_origen_corte, c.facturado_origen, c.retencion_descuento_facturada,
       c.venta_pendiente_facturar, c.facturado_por_delante,
       GREATEST(0, c.real_origen_corte - c.facturado_origen - c.retencion_descuento_facturada)
         - c.venta_pendiente_facturar AS dif
FROM tesoreria.devengo_corte_obra c WHERE c.concepto='VENTA' ORDER BY 1;
-- 3) RETESP facturado (≈ 6,45 M EUR en 13 obras; diferencias por obra, explicadas)
SELECT f.obra_id, SUM(f.retencion_retesp) FROM ventas.facturas f GROUP BY 1;
-- 4) reparto de mecanismos
SELECT retencion_mecanismo, count(*) FROM tesoreria.condiciones_contrato_cliente GROUP BY 1;
```

Después, la tabla obra a obra antes / después en `progress/impl_F-175.md` (R18).

### T14 · MANUAL (humano), misma nocturna

```sql
SELECT started_at, status, round(extract(epoch FROM finished_at - started_at)) AS s
FROM _meta.etl_runs WHERE step = 'build_tesoreria' ORDER BY started_at DESC LIMIT 8;
-- SUCCESS y duración ≤ mediana de las 7 anteriores (03-12..10-12: 535-674 s, mediana 663)
SELECT to_regclass('ventas.v_contraste_certificado_obra');  -- NULL
```

Y `python main.py check-diccionario`, `python main.py publicar-diccionario` (con la imagen ya en el
job) y reinicio de `mcp-bbdd` (caché del diccionario).

### «Antes» (M EUR, lote del 2026-12-10; de `progress/spec_F-175.md`)

| Obra | Pend. publicado | Pend. nuevo | Hueco publicado | Hueco D1 | RETESP fact. | Hueco D2 | Por delante D2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1-0608 | 3,394 | 3,394 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| 1-0676-B | 0,427 | 0,345 | 5,604 | 1,513 | 0,920 | 0,592 | 0,000 |
| 1-0678 | 3,328 | 3,328 | 0,342 | 0,342 | 0,450 | 0,000 | 0,108 |
| 1-0686 | 2,009 | 2,009 | 1,318 | 1,318 | 1,735 | 0,000 | 0,417 |
| 1-0690 | 0,050 | 0,050 | 0,000 | 0,000 | 0,000 | 0,000 | 0,001 |
| 1-0693 | 0,013 | 0,013 | 0,461 | 0,461 | 0,457 | 0,004 | 0,000 |
| 1-0694 | 5,226 | 4,392 | 0,312 | 0,000 | 0,126 | 0,000 | 0,246 |
| 1-0696 | 14,899 | 12,555 | 7,139 | 1,344 | 1,562 | 0,000 | 0,217 |
| 1-0697 | 1,297 | 1,091 | 0,342 | 0,153 | 0,000 | 0,153 | 0,000 |
| 1-0702 | 5,846 | 4,641 | 1,923 | 0,621 | 0,236 | 0,386 | 0,000 |
| 1-0704 | 2,848 | 2,848 | 0,000 | 0,000 | 0,382 | 0,000 | 0,442 |
| 1-0707 | 10,541 | 10,541 | 0,000 | 0,000 | 0,000 | 0,000 | 0,344 |
| 1-0710 | 5,239 | 4,403 | 0,194 | 0,000 | 0,294 | 0,000 | 1,022 |
| 1-0711 | 12,576 | 12,576 | 0,243 | 0,243 | 0,000 | 0,243 | 0,000 |
| 1-0713 | 12,537 | 10,535 | 1,880 | 0,867 | 0,138 | 0,729 | 0,000 |
| 1-0715 | 19,905 | 19,905 | 0,000 | 0,000 | 0,000 | 0,000 | 0,007 |
| 1-0719 | 1,973 | 1,658 | 0,230 | 0,000 | 0,000 | 0,000 | 0,032 |
| 1-0720 | 16,842 | 16,842 | 0,000 | 0,000 | 0,077 | 0,000 | 0,586 |
| 1-0723 | 1,196 | 1,196 | 0,185 | 0,185 | 0,030 | 0,154 | 0,000 |
| 1-0724 | 3,138 | 2,637 | 0,586 | 0,350 | 0,000 | 0,350 | 0,000 |
| 1-0726 | 23,099 | 23,099 | 0,000 | 0,000 | 0,046 | 0,000 | 0,089 |
| **Total** | **146,38** | **138,06** | **20,76** | **7,40** | **6,45** | **2,61** | **3,51** |

## 2026-12-11 · F-160 `done` (OK del humano) · contraste producido / certificado de todas las obras

- Resumen en `progress/history.md`; informes `impl_F-160.md` y `review_F-160.md` (APPROVED pasada 2,
  puerta del líder en verde: 14607 passed, cobertura 118/118).
- **Pendiente**: push del humano (datamart; azure-apps `c44c9be` ya está en origin) y despliegue de la
  imagen. MANUAL tras desplegar: T11 (EXPLAIN ANALYZE y cifras en Azure) y T13.
- Siguiente: F-175 (prioridad 1), cuya primera tarea es acotar `tests/test_f040_frontera.py` a su rama.

## 2026-12-09 · F-174 `done` (OK del humano) · O7 y O8 de la review de F-173

- Resumen en `progress/history.md`; informes `impl_F-174.md` y `review_F-174.md` (APPROVED, `e562313`).
- **Pendiente**: merge a `main` (se pregunta) y push del humano (datamart y azure-apps `588ad2d`). Observaciones no bloqueantes del review: «aunque viva segundos» en `DM-SERIE-MAXIMO-ARRASTRA.resumen` y dos frases heredadas de F-173 sin medición propia.
## 2026-12-03 · F-173 `done` (OK del humano) · reglas de Sigrid a `azure-apps/sigrid_conocimiento/`

- Resumen en `progress/history.md`; informes `impl_F-173.md`, `review_F-173.md` (APPROVED en la pasada 2, `591dd88`) y `explore_F-173_log.md`.
- Estado del diccionario (v86 en la rama, sin cambio en `_meta` frente a v85): **339 objetos, 2973 columnas y 170 de consumo**.
- **Hecho**: merge a `main` (`57d694f`); push de azure-apps (`c047520`, `26ddae9`, `a924012`, `0be7161`) hecho por el humano; el README de `sigrid-api` ya sin el «(pendiente)» (azure-apps `ec6292b`). O7 y O8 del review, en F-174; O9, coste aceptado.

## 2026-11-28 · F-171 `done` (OK del humano) · integrada en `main` · T12 hecha el 2026-11-29

- Resumen y detalle movidos a `progress/history.md`. Informes: `progress/impl_F-171.md`, `progress/review_F-171.md`, `progress/mutacion_F-171.md`.
- **T12 · MANUAL, pendiente** (R21): receta en `specs/F-171-rol-administrativo-partes/tasks.md` §T12 (pasos 1-8). Las escrituras en Azure, el humano; el líder, las huellas en solo lectura antes y después.
- **2026-11-29 · T12 paso 1 hecho** (líder, solo lectura, tras la nocturna con `r20261128-2300`): huella ANTES de los cuatro logins (358 objetos; con SELECT: `ro` 237, `total` 251, `restringido` 195, `postventa` 198) en `progress/impl_F-171.md` §T12. Los pasos 2-5 del runbook §16 (vault, `02_roles.sql`, negativas y positivas, `apply-grants`) y la huella DESPUÉS los lanza el humano con `psql`; la nocturna del 29 avisó `apply_grants_administrativo_inexistente` en cada paso y siguió, como estaba previsto.
- **2026-11-29 · T12 pasos 2-7 hechos** (humano, runbook §16; detalle en `progress/impl_F-171.md` §T12): secreto en el vault, roles creados, 10/10 negativas «permission denied», 5/5 positivas y `compras.vencimientos` 200.006, `apply-grants` SUCCESS y huella DESPUÉS idéntica a la de ANTES en los cuatro logins. El diccionario ya lo publicó la nocturna del 29 (v85, misma imagen). **Queda el paso 8**, fuera de este repositorio: F-037 de `mcp-bbdd` (contrato A1-A8) y, desplegada, el aviso a Negocio (lo da el humano). Vigilar que la nocturna del 30 ya no avise `apply_grants_administrativo_inexistente`. **Comprobado** (líder, `_meta.etl_runs`, solo lectura): del 30-11 al 09-12 las 13 ejecuciones de cada noche en SUCCESS con el rol y el login presentes y las 7 comprobaciones del perfil administrativo en «ok»; el 29-11, 13 avisos, antes de crear los roles.
- **Hallazgo para `mcp-bbdd`**: su filtro rechaza `pg_catalog.pg_class` pero deja pasar `pg_class` sin esquema (se resuelve por `search_path`). Comunicado el 2026-11-29: ya lo conocen, lo cubre su F-016 (aprobada, bloqueada desde el 2026-09-23 por una decisión del humano entre tres salidas).
- **Paso 8, respuesta de `mcp-bbdd` (2026-11-29)**: F-037 con spec aprobada contra A1-A8 y código sin implementar; esperando turno (su F-035 ocupa `in_progress`, con la campaña de mutación atascada por memoria). Luego: review, merge, secreto `mcp-perfil-administrativo-oids`, variables por referencia a Key Vault (`PG_ADMINISTRATIVO_PASSWORD` -> nuestro `pg-password-administrativo`), revisión nueva y prueba con la cuenta del administrativo. De nuestra parte nada más; avisarles si cambia `COLUMNAS_ADMINISTRATIVO` (su guía de alta la cita).

## 2026-11-28 · F-172 `done` (OK del humano) · T9 verificada el 2026-11-29 · T10 verificada por permisos el 2026-12-09

- Resumen y detalle en `progress/history.md`; informes `impl_F-172.md`, `review_F-172.md`, `mutacion_F-172.md`.
- **Pendiente, MANUAL del humano**: imagen nueva con el diccionario v85 y la nocturna; T9 (recuentos y máscaras) y T10 (login del perfil restringido) con los comandos de `specs/F-172-cuenta-contable-lineas/tasks.md`; reinicio de `mcp-bbdd`. Después, respuesta a Antonio del Puerto (borrador del líder).
- **2026-11-29 · nocturna y T9** (líder, solo lectura por el MCP): la nocturna con `r20261128-2300` terminó en SUCCESS (05:37 UTC, declarados 339 = construidos 339), publicó el diccionario v85 (2.973 columnas, cobertura 100 %) y el MCP sirve la v85. T9: 0 líneas con cuenta CR sin máscara y 0 con analítica CP sin máscara en las tres tablas (contra las 849 CP con movimiento; la cuenta de las 891 desde `raw` queda para el humano: el MCP no lee `raw`); `fact_compras_linea` 2.558.886 = 249.957 + 1.190.135 + 1.118.794; el total ve el nombre real. Detalle en `progress/impl_F-172.md` §T9. Pendiente T10 (login restringido) y la respuesta a Antonio.
- **Siguiente en el backlog**: F-167 (prioridad 2, `pending`: la máscara de `maestro.cuentas_analiticas`, D7 de F-172).
- **2026-12-09 · T10** (líder, solo lectura con la conexión del ETL, sin login de perfil; detalle en `progress/impl_F-172.md` §T10): tablas sin RLS, así que lo que ve cada perfil son sus permisos. El restringido lee la cuenta y la analítica de línea de `compras.albaran_lineas` y no entra en `contabilidad_restringida`; consulta 1 = 30.011 / 133.038 / 133.032 (spec ≈ 30.000 / 133.018 / 133.012). El total lee `plan_cuentas.nombre_cuenta`: 1.681 de 1.681 líneas «(cuenta restringida)» con nombre real. Queda, si el humano quiere, la prueba con `psql` y cada login.

## 2026-11-26 · Backlog: correos de Juan Romero del 2026-11-25 (partes de Mario, campos del DPC y glosario)

- **F-171 (nueva, `todo`, prioridad 2, crítico)**: rol ADMINISTRATIVO del MCP, decisión del
  humano del 2026-11-26 tras el correo «RV: Consulta de partes con IA»: el restringido MÁS los
  partes (quién fue a qué obra, qué días y con qué dedicación) sin NIF, DNI ni importes, por
  permisos de COLUMNA y «sin cambiar la estructura». Hoy los partes están en `personal`, que el
  restringido no lee. Hermana en `mcp-bbdd`: su F-037 (perfil, lista de oid y
  login).
- **F-131 a `todo`** (ampliada): el correo «campos del DPC que faltan» la reitera y añade «Can ref»
  y «Pre ref», que ya están en `raw.dncpro` (`canref`, `preref`). No se da de alta una nueva: era
  la misma petición.
- **F-054** (sigue en `todo`, ampliada): términos 14 (almacén), 15 (postventa, revisado), 16
  (certificación) y 19 (DPC, revisado) incorporados literales a
  `docs/referencia/08_glosario_control_costes.md`; pendientes 32 y 33 añadidos. El 14 sustituye
  al término derivado de `07_glosario_incurrido.md`.
- Prioridades sin reordenar (salvo F-171, que entra la 2).

## 2026-11-25 · Diccionario v83 desplegado (correo de Juan Romero sobre los textos largos)

- Con el OK del humano: `chore/naturaleza-planif-jo-f092` fusionada en `main` (90eed70) y `dev` en
  fast-forward; puerta en verde (14016 passed). La ficha de `descompuestos.v_pbi_planif_jo` dice
  ahora que `naturaleza_codigo`/`naturaleza` son las de la LÍNEA (`dncpro.natide`), no las del
  producto (difieren en el 44 % de las líneas con producto). F-092 pasa a `todo`.
- Desplegado: imagen `r20261125-1233` (`70_build_image.ps1`), job `caj-datamart-seg-dev` apuntado a
  ella (`85_update_job.ps1`; vuelta atrás: `-Tag r20261124-1234`), `publicar-diccionario` +
  `check-diccionario` en verde (versión 83, hash 5ba3d7094c5e) y `ca-mcp-bbdd-dev` reiniciado
  (revisión 0000025): `contexto_bbdd` sirve la versión 83 publicada a las 11:38 UTC.
- Sin tocar a propósito: el comentario de `descompuestos/02_lineas_coste.sql:258` («naturaleza del
  producto»), porque el SQL entra en el sello del incremental de descompuestos; va con F-092.

## 2026-11-25 · Backlog: correo de Juan Romero del 2026-11-24 («pendientes de la lista de deseos, por prioridad»)

- Con el OK del humano (rama `chore/backlog-correo-juan-2026-11-24`): ampliadas F-126 (analítica por
  línea), F-099 (ficha del contrato de venta), F-076 (certificación por partida), F-092, F-166 y F-121
  (reiteradas) y F-165 (las dos dudas de Juan, el matiz «mismo mes o siguiente» y lo de F-002).
- Nuevas en `pending`: **F-169** (cobros AGR a sus facturas y retención de cliente efecto a efecto;
  la cifra de 21,9 M€ que cita Juan es la de antes de F-104: hoy 4308 = 14,67 M€ contables frente a
  9,99 M€ en efectos) y **F-170** (texto de la ficha del recurso).
- **F-002 retirada del backlog**, absorbida por F-165 (pending, sin spec; precedente F-051 en F-118).
- Prioridades SIN reordenar: el humano no ha decidido si se sigue el orden de Juan.
- Pendiente: avisar a Juan de la cifra de retención de cliente; su incidencia de `abrir_adjunto` con
  los Excel (correo del 2026-11-25) es de `mcp-bbdd`, no de este repositorio.

## 2026-11-24 · F-168 `done` (OK del humano, fusionada en `dev`; pendientes MANUAL T13-T16) · review APPROVED y puerta en verde (a524811; 14016 passed, cobertura 53/53) · el texto largo de la partida y del flujo de obra (PRIORIDAD MÁXIMA)

- Spec: `specs/F-168-texto-largo-flujo-obra/` (rama `feature/F-168-texto-largo-flujo-obra`, worktree
  `.claude/worktrees/f168`); D1-D8 = (a), D9 = (a) (solo el texto vigente, sin historia).
- **Diccionario v82 (en la rama, SIN PUBLICAR): 339 objetos, 2948 columnas y 170 de consumo**
  (v81 + las fichas de F-168). Se publica con su imagen (T14).
- **Implementer**: T1-T12 hechas, un commit por tarea; informe en `progress/impl_F-168.md`. T9
  (sandbox) verde contra un PostgreSQL 16 desechable del puesto: 14/14 con el test de R17 añadido en
  la review. Commit de `azure-apps` `2f4d08c` sin push.
- **Review pasada 1 CHANGES_REQUESTED** (`progress/review_F-168.md`): test de R17, las MANUAL aquí con
  su comando y T9 marcada. Hechos.
- **Desviaciones, justificadas en el informe**: función extra `stg.fn_texto_recortado`; el recuento
  del inventario va como enmienda en `specs/F-006-mcp-azure/design_detalle.md` (la fila puesta en T4
  en `design.md` se retiró); `07_texto.sql` nombra OFERTA y COMPARATIVO con un `CASE` local;
  `descompuestos.lineas.texto_id` también en el `CREATE TABLE`; tests anteriores (F-079, F-080,
  F-097, F-120, F-123, F-127, F-147) adaptados donde fijaban la forma que F-168 cambia a propósito.
- Suite entera en el worktree: 13.856 pasan; los 11 fallos de F-168 arreglados en `8c2e670`; los otros
  116 son de entorno (115 idénticos en la base `5566284`, uno de tiempos que pasa solo). T17 queda al
  líder: `init.sh` aquí da 3 KO de entorno (`.env`, base rezagada x2).
- La puerta completa la pasa el líder en el checkout principal (el worktree no tiene `.env`).

### F-168 · verificaciones MANUAL (ninguna escribe en Sigrid)

- **T13** (líder, antes de desplegar; SOLO lectura de Sigrid, sin escribir en ningún Postgres): script
  en el scratchpad que, por cada tabla `t` de `obrparpar`, `dncpro`, `dcopro`, `ctrpro`, `dcapro`,
  `dcfpro`, llama a `api.leer_sql("SELECT TOP 5000 ide, " + expresion_recorte("tex", 16000) +
  " FROM " + t + " ORDER BY ide")` (`etl_sigrid.domain.texto_largo.expresion_recorte`) y anota tiempo y
  bytes en `progress/impl_F-168.md`.
- **T14** (humano, con la imagen nueva desplegada; desde un checkout con `.env` o el job):
  1. `python main.py ingest --full --table obrparpar`, y lo mismo con `--table dncpro`, `dcopro`,
     `ctrpro`, `dcapro` y `dcfpro`. **Con `--full`**: sin él es incremental desde `max(ide)` y las filas
     ya cargadas se quedan con `tex` NULL. (Alternativa: esperar a la nocturna, que va con `run-all --full`.)
  2. `python main.py stage` y `python main.py build-compras` (aquí decía `build-stg`, que no existe:
     el comando es `stage`).
  3. `python main.py build-descompuestos --sin-tope` y `python main.py apply-grants` (cambia el sello:
     retroceso del master entero, SIEMPRE después de la imagen).
  4. `python main.py check-diccionario` y `python main.py publicar-diccionario` CON LA IMAGEN (v82).
  5. `SELECT texto FROM stg.partida_texto WHERE partida_id = 419079;` → el texto de la partida (R11).
  6. `SELECT tipo_linea, count(*) FROM compras.linea_texto GROUP BY 1;` → frente a M2: NECESIDAD
     ~164.000, OFERTA ~487.800, CONTRATO ~132.900, ALBARAN ~305.900, FACTURA ~229.100 (menos las que
     la limpieza deja vacías).
- **T15** (humano, tras la primera nocturna):
  `SELECT step, finished_at - started_at FROM _meta.etl_runs WHERE step IN ('ingest_raw.obrparpar','ingest_raw.dncpro','ingest_raw.dcopro','ingest_raw.ctrpro','ingest_raw.dcapro','ingest_raw.dcfpro') ORDER BY started_at DESC LIMIT 12;`
  y `SELECT pg_database_size(current_database());` → ingesta ≤ 558 s + 600 s y base ≤ 40,7 GB + 2 GB
  (R27); si no, parar y replantear D1.
- **T16** (humano):
  `SELECT count(*) FROM descompuestos.lineas l LEFT JOIN descompuestos.textos t USING (texto_id) WHERE l.texto_id IS NOT NULL AND t.texto_id IS NULL;`
  y `SELECT count(*) FROM descompuestos.lineas d JOIN compras.linea_texto c ON c.tipo_linea = 'NECESIDAD' AND c.linea_id = d.dncpro_id WHERE d.origen = 'PLANIF_JO' AND d.texto_id IS DISTINCT FROM c.texto_id;`
  → 0 y 0 (R20, R21). Después reiniciar `mcp-bbdd` y preguntar «¿qué incluye la partida 04.02 de la
  0726 y en qué se diferencia del forjado reticular de otra obra?».
- **RESULTADOS T14 y T16 (2026-11-24, humano en local + líder en solo lectura)**:
  - `stage` SUCCESS 13:08-16:29 UTC: **3 h 21 min** (frente a ~80 min de una noche parcial; el
    cambio del sello rehízo todas las obras, casi todo en los tramos de `plan_mensual`).
  - `build-compras` SUCCESS 16:29-16:55; `build-descompuestos --sin-tope` SUCCESS 16:56-18:03 (67 min,
    3.090 versiones con el sello nuevo); `apply-grants` SUCCESS 18:03.
  - `check-diccionario`: 339 fichas, 338 objetos; los de F-168 ya existen. Única discrepancia,
    ANTERIOR a F-168: `postventa.v_coste_obra` fichada y no existe (pendiente aparte). Lo publicado es
    la v82 (hash `82b2bb69a896`).
  - T14.5: la partida 419079 trae su texto (1.014 caracteres). T14.6: `linea_texto` dentro de lo
    esperado; `compras.textos` 118.507.
  - **T16: 0 y 0** (R20, R21). `descompuestos.textos` 77.405, sin duplicados.
  - Base 39,48 GB (≤ 42,7, R27).
  - `mcp-bbdd` reiniciado por el líder (revisión `--0000025`) para refrescar la caché del diccionario.
  - Quedan: la pregunta de la 0726 por el conector y **T15 tras la nocturna del 25-11**.
- **Push** (humano): la rama de F-168 tras el merge, y `azure-apps` `2f4d08c` (`pull` y después `push`).

## 2026-11-22 · F-127 `done` · el mayor analítico (pendientes MANUAL)

- Cerrada con el OK del humano y fusionada en `dev`; resumen en `progress/history.md`.
- Quedan los pasos MANUAL T12-T16 de abajo y el push de `dev`.

### F-127 · pasos MANUAL (humano)

Con la imagen nueva o desde un checkout con `.env` (Postgres de dev; contra Azure, el job):

- **T12** · `python main.py build-contabilidad`, después `python main.py check-unicidad`,
  `python main.py check-relaciones` y `python main.py check-diccionario`. Aviso esperado en
  check-relaciones: cobertura parcial de `contabilidad_restringida.mayor_analitico.cuenta_analitica_id`
  frente a `personal.recursos.cuenta_analitica_contrapartida_id` (solo las CP tienen recurso).
- **T13** · `SELECT (SELECT count(*) FROM contabilidad_restringida.mayor_analitico), (SELECT count(*) FROM raw.apa), (SELECT count(*) FROM contabilidad.mayor_analitico), (SELECT count(*) FILTER (WHERE restringido) FROM contabilidad_restringida.mayor_analitico);`
  → esperado (medido el 2026-11-21 en solo lectura, con D9): 722.704 / 722.704 / 540.900 / 181.804 (el
  `raw` crece cada noche: lo que se comprueba es completo = `raw.apa` y general + restringidas = completo,
  con restringidas ~25,2 %); y la duración
  de `build_contabilidad` en `_meta.etl_runs` frente a 1.029-1.194 s.
- **T14** · `SELECT count(*) FROM (SELECT COALESCE(cuenta_analitica_id, 0) c, sum(importe) i FROM contabilidad_restringida.mayor_analitico GROUP BY 1) m FULL JOIN (SELECT cuenta_analitica_id c, sum(importe) i FROM contabilidad_restringida.saldos_cuenta_analitica_mes GROUP BY 1) s ON s.c = m.c WHERE m.i IS DISTINCT FROM s.i;` → 0.
- **T15** · `SELECT r, t, has_table_privilege(r, t, 'SELECT') FROM unnest(ARRAY['mcp_sigrid_dm_ro','sigrid_dm_perfil_restringido_ro','mcp_sigrid_dm_restringido','sigrid_dm_perfil_postventa_ro','mcp_sigrid_dm_postventa','sigrid_dm_autorizado_ro','mcp_sigrid_dm_total']) r, unnest(ARRAY['contabilidad_restringida.mayor_analitico','contabilidad_restringida.saldos_cuenta_analitica_mes','contabilidad.mayor_analitico','contabilidad.saldos_cuenta_analitica_mes','contabilidad.apuntes_analiticos_restringidos_mes']) t;`
  → falso para los perfiles restringido y postventa en las cinco; `mcp_sigrid_dm_ro` verdadero solo en las
  tres de `contabilidad`; `sigrid_dm_autorizado_ro` y `mcp_sigrid_dm_total` verdadero en las cinco.
- **T16** · publicar el diccionario v81 CON LA IMAGEN DEL JOB, reiniciar `mcp-bbdd` y preguntar con el
  perfil total «saldo y movimientos de la CP del recurso <código> en la obra <clave> y su cruce con sus
  partes de 2025»; anotar si responde sin ayuda.
- **Push** (humano): `dev` con el merge de F-127. Los commits de `azure-apps` ya están subidos.

## 2026-11-19 · F-104 DONE (OK del humano), fusionada en `dev`; pendiente su T11 MANUAL · retención de cliente saneada, diccionario v80

- Review principal APPROVED (`progress/review_F-104.md`), observaciones 1 y 2 hechas (`e51e692`), mutación
  manual 13/13 (T10). Observaciones 3 (la guarda de `ventas` puede no correr si `build_retenciones` cae a
  medias) y 4 (facturas anuladas en SIN_EFECTO) quedan como decisión del humano, sin prisa.
- Pendiente: T11 MANUAL (abajo) tras imagen nueva del job, y el push de `azure-apps` `4621627`.

- Tarea en curso: T2-T12 de `specs/F-104-retenciones-cliente/tasks.md` (un commit por tarea).
- **Diccionario v80 (en la rama, SIN PUBLICAR): 326 objetos, 2819 columnas y 163 de consumo**
  (v79 + seis fichas de F-104 y dos columnas de `retenciones.movimientos`). Se publica con su imagen.
- Puerta de precondición: rojo TRANSITORIO en `test_f052_r28` (powershell.exe 0xC0000142 por carga del
  puesto; el líder lo repitió solo: 17 passed). Decisión del líder: no repetirla; manda la puerta final.
- Desviaciones de la spec: el CTE `prefijo` de `cuentas_cliente` usa el alias `pc` (no `cue`) para
  que el guardián R2 de F-006 no tome `raw.con cue` por proyección directa; `tipo_id` sin
  `nulo_significa` (lo exige `test_f006_r2_los_filtros_que_pierden_filas_se_declaran`), el NULL de
  CLIENTE se explica en `significado`. Detalle en `progress/impl_F-104.md`.
- T10 hecha (2026-11-19, mutación manual sobre el SQL): 13 mutantes, 13 muertos (`impl_F-104.md`).
- **T11 MANUAL (humano), tras merge e imagen nueva del job** (solo lecturas salvo el build y la publicación):
  1. `python main.py build-retenciones` y `python main.py build-ventas` (o la nocturna con la imagen nueva);
     después `python main.py check-unicidad` y `python main.py check-relaciones`.
  2. R20/R21: `SELECT categoria, COUNT(*), SUM(saldo_contable), SUM(viva_efectos) FROM retenciones.v_cuadre_cliente GROUP BY 1;`
     (esperado del 2026-11-16: saldo 16,00 M, viva 10,53 M; 64 cuentas).
  3. R37: `SELECT motivo, COUNT(*), SUM(retencion), SUM(efectos) FROM ventas.retencion_factura GROUP BY 1;` y
     `SELECT * FROM ventas.retencion_cuenta WHERE codigo_cuenta = '4308001634';`
  4. R35: `SELECT has_table_privilege('mcp_sigrid_dm_ro', 'ventas.retencion_factura', 'SELECT');` (t) y lo mismo
     con `mcp_sigrid_dm_restringido` (f).
  5. `publicar-diccionario` SOLO con la imagen del job (v80) y reiniciar `mcp-bbdd` (cachea el diccionario).
  6. `azure-apps`: commit `4621627` listo; `git -C <azure-apps> pull` y después `push` (lo hace el humano).

## 2026-11-19 · F-104 DESBLOQUEADA (líder, 2.ª vez) · test_f135 arreglado en `dev` y `main` llevado a `dev`

- Causa del bloqueo: `test_f135_r23_la_ficha_de_f127_hereda_el_criterio_de_apa` exigía F-127 en `pending` y
  el líder la pasó a `todo` el 2026-11-17 con el compromiso del humano. Arreglado en `dev`
  (`chore/test-f135-f127-todo`, merge `d8566ac`): acepta `pending` o `todo`. Ningún otro test fija el estado de F-127.
- Con el OK del humano, `main` en fast-forward a `d8566ac`; la rama trae `dev` (`41b8841`). F-104 vuelve a
  `spec_ready` y se reanuda el implementer, que aplica lo preparado en su scratchpad (T1 ya en la rama).

## 2026-11-18 (2.ª vez) · F-104 `blocked` (implementer) · init.sh en ROJO por un test ajeno a F-104

- `bash harness/init.sh` (precondición 1, sobre `1e81f42`, sin código de F-104): **1 failed, 10.295
  passed, 2.449 skipped en 2 h 12 min**. El fallo:
  `tests/test_f135_sql.py::test_f135_r23_la_ficha_de_f127_hereda_el_criterio_de_apa` →
  `assert f127["status"] == "pending"` («F-135 no cambia el estado de F-127»), y F-127 está en `todo`.
- **Causa**: el commit de `dev` «F-127 a todo» (`82b2ba1`/`04c8cc5`, entró en la rama con `4faa4d2`)
  cambió el estado de F-127 sin tocar ese test. **`dev` y `main` están igual de rojos** (`git show
  dev:harness/features.json` da F-127 `todo`; el test es el mismo). No es de F-104: el implementer no
  lo toca (otra feature, y los estados son del líder).
- **Arreglo propuesto (líder)**: en `dev`, que el test acepte el estado que el líder decida
  (p. ej. `f127["status"] in ("pending", "todo")`, o comprobar solo que F-135 no lo escribe), merge a
  `main` y traerlo a la rama.
- **Hecho en la rama**: T1 (tests de F-104 en ROJO + `test_f094_cliente_usa_la_ficha_del_efecto_desde_f104`)
  en un commit. **Todo lo demás está ya escrito y probado fuera del repositorio**, listo para aplicar al
  desbloquear (no se pierde si el scratchpad sobrevive; si no, se rehace desde la spec):
  - borradores SQL `<scratchpad del implementer>\copia\retenciones\01_movimientos.sql`, `<scratchpad del implementer>\08_saldo_cliente.sql`
    (y su copia en `copia\retenciones`), `<scratchpad del implementer>\copia\ventas\06b_retencion_cliente.sql`;
  - `<scratchpad del implementer>\patch_resto.py` (steps, `main.py`, tests que enumeran sub-pasos) y `<scratchpad del implementer>\patch_dicc.py`
    (diccionario v80, órdenes de magnitud, ARCHITECTURE, `tables_sigrid.yaml`; añade
    `ret_nuevas.yaml` y `ven_nuevas.yaml`); `<scratchpad del implementer>\azure_f104.md` (sección para `azure-apps`);
  - el árbol completo aplicado en `<scratchpad del implementer>\wt` (worktree desechable, HEAD `1e81f42`): **99 passed** en
    `test_f104_*` (12 de sandbox contra un PG16 local) + `test_f040_diccionario`.
  - Pendiente al retomar: recuentos del diccionario en esta sección de estado (test_f006) y presupuesto
    de contexto F-147 (`test_f147_r18_r19` falló en el árbol aplicado: revisar al retomar).

## 2026-11-18 · F-104 DESBLOQUEADA (líder) · `main` llevado a `dev` con el OK del humano

- `main` en fast-forward a `dev` (los tres commits de papeleo ya no se miden como de F-104); F-104 vuelve a `spec_ready` y se relanza el implementer.

## 2026-11-18 · F-104 `blocked` (implementer, ANTES de escribir código) · init.sh en rojo

- `bash harness/init.sh` (precondición 1 del implementer) sale en ROJO con 2 KO, ninguno de código
  (pytest `-x` paró en el primero: 1 failed, 143 passed en 1 min 19 s):
  1. `tests/test_base_de_la_puerta.py::test_en_este_repositorio_la_base_no_esta_rezagada`;
  2. PUERTA COBERTURA: «la base «main» se ha quedado por detrás: de los commits que se medirían
     desde su merge-base con feature/F-104-retenciones-cliente, 3 de los 9 ya están en «dev» y no
     son de esta rama».
- **Causa**: `4faa4d2` («F-104: trae dev») metió en la rama tres commits que están en `dev` y NO en
  `main` (`git log main..dev`: `82b2ba1`/`04c8cc5` F-127 a todo, `8a7cd73`/`16ad177` T11 de F-164,
  `e022b6d`/`97aaa46` recuentos de v79 de `current.md`). `RAMA_BASE=main` en `harness/init.sh`, así
  que la puerta mediría como de F-104 lo que es de `dev`. Mismo caso que F-148 (2026-10-23, abajo).
- **Arreglo propuesto (líder; no lo hace el implementer):** llevar `dev` a `main`
  (`git checkout main && git merge --no-ff dev`, el merge a `main` se PREGUNTA al humano) y volver a
  pasar la puerta en la rama; o, si no se quiere tocar `main`, reubicar la rama sin el merge de `dev`
  (pierde el arreglo de `test_f006` de `e022b6d`, que habría que traer de otra forma). Después,
  `status` de F-104 de vuelta a `spec_ready` (o `in_progress`) y relanzar el implementer.
- Nada escrito: ni código, ni tests, ni Azure, ni Sigrid. Solo este bloqueo y `features.json`.

## 2026-11-18 · F-104 `spec_ready` · al implementer

- La spec está aprobada (D12 a, `6493af2`) y esperaba a F-164, ya `done`. `dev` traído a la rama
  `feature/F-104-retenciones-cliente` el 2026-11-18 (F-164, la T11, F-127 a `todo`). Puerta en `dev` en
  verde salvo `test_f006_los_recuentos_de_current_son_los_de_hoy` (recuentos de v79 que faltaban
  desde F-164), arreglado en `chore/current-recuentos-v79`.

## 2026-11-16 · Ventas primero · F-104 `spec_ready` (spec del 06-11, aprobada el 07-11) · se revalida contra `main`

- Orden del humano: «vamos con las 5 que quedan de ventas, ponlas en las primeras prioridades».
  F-104 (1), F-160 (2), F-099 (3), F-076 (4), F-119 (5); el resto del backlog baja 5 puestos.
- F-104 en su rama `feature/F-104-retenciones-cliente`, en el checkout principal (el worktree viejo
  se retiró limpio), con `main` dentro. Su spec (registro del 06-11, abajo en la historia de git:
  90484ea) se escribió antes de F-040, F-162 y F-161: el spec-author la revalida antes del implementer.
- **Fuera de este repo:** desde el 2026-11-18 la IA SÍ ve `ventas`, `ventas_restringida` y `postventa`
  (F-034 de `mcp-bbdd` desplegada, revisión `--0000025`).
- **Revalidación de la spec (spec-author, 2026-11-16): REQUIERE PARADA 1.** Informe en
  `progress/spec_F-104.md` («Revalidación 2026-11-16»); spec marcada `[rev. 16-11]`, tabla en
  `design.md` §9. Para el humano: **D3 se reabre** (recomendado: unión `cli.cueretide` ∪ 43x8,
  porque solo `cueretide` pierde UNEXUM, 0,95 M en una cuenta que su ficha no declara) y tres
  **nuevas** que F-040 dejó escritas a nombre de F-104: **D9** `entidad_cif` (recomendado: sigue
  NULL, el CIF por `ventas.clientes`), **D10** conciliación por factura (recomendado: feature nueva;
  654 facturas, 3,32 M sin efecto de retención) y **D11** cobro vía AGR (recomendado: explicar, no
  atribuir). D1, D2, D4-D8 siguen valiendo con las cifras al día (VIVA 10,53 M; saldo 16,00 M).
- **Decisiones del humano (b7dc9a2): D3 a, D9 a, D10 b, D11 a.** Spec ajustada a D10 b (conciliación
  por factura en `ventas`: `retencion_factura`, `retencion_cuenta`, `v_retencion_cliente`, fichero
  `06b`). **Nueva PARADA 1 por D12**: ESPACIO, LEVITT y MK llevan la retención como RETESP
  (clase 1), que `ventas.facturas` no cuenta como garantía; recomendado (a) conciliar los recargos
  que van a una cuenta de retención (`dvfrec.cueide`). `progress/spec_F-104.md` §12-§13 (corrige §10).

## 2026-11-17 · F-164 `done` y DESPLEGADA · sin feature activa

- Desplegada el 2026-11-17: imagen `r20261117-1556` en el job, ejecución puntual sin ingesta
  `Succeeded` (build-postventa, apply-grants y publicar-diccionario), diccionario v79 publicado
  (320 objetos, 2743 columnas y 157 de consumo: una columna más que v78, `familia_documento`).
- T8/T10 (huella antes y después, solo lectura): 3.349 ficheros a REPARACION (3.341 de INCIDENCIA y 8
  de UNIDAD), mismo conjunto de 16.116, md5 iguales, `familia_documento` = familia de antes, R15 = 0.
- Cerrada por decisión del humano sin repetir la puerta (detalle en `impl_F-164.md` y en `history.md`).
- **T11 / R16 hecha el 2026-11-18:** con `mcp-bbdd` F-034 desplegada (revisión `--0000025`) y el
  perfil total, un 708 movido (adjunto 93904) y un 707 movido (164823, con aviso de huérfano) se
  abren. Las pruebas con postventa, estándar y restringido quedan para los usuarios (cierre del
  humano). DH10 cerrada.
- Siguiente: F-104 (spec aprobada) y después F-165 (versión vigente del master, prioridad 3).

## 2026-11-16 · F-163 `done` y DESPLEGADA · sin feature activa

- F-163 cerrada con el OK del humano a la PARADA 2. Resumen en `progress/history.md`.
- **Desplegada el 2026-11-16 (humano)**, comprobado por el líder en solo lectura a las 09:29 UTC: imagen
  `r20261116-1018` (construida tras el merge 406968f), `replicaTimeout` 50.400, `replicaRetryLimit` 1,
  `PG_VENTANA_ACTIVA=true`, cron `0 0 * * *`. Diccionario v78 publicado por el líder a petición del
  humano (09:32 UTC, 320 objetos, 2.742 columnas, 24 reglas) y `mcp-bbdd` reiniciado (revisión
  `--0000023`, Healthy). `azure-apps` 6b9866a quita las marcas SIN DESPLEGAR de F-163 y F-161 (push
  del humano). **Vigilar:** la completa del sábado 2026-11-21 (primera con el techo de 14 h).
- El texto de abajo sobre el despliegue queda como registro de lo que se pidió.
- **Despliegue:** imagen nueva (`infra/70_build_image.ps1` + `infra/85_update_job.ps1 -Tag <nuevo>`),
  y el techo, que `85` NO aplica: `az containerapp job update -g rg-datamart-seg-dev -n
  caj-datamart-seg-dev --replica-timeout 50400`. Comprobar con `az containerapp job show` (imagen,
  `replicaTimeout` 50400, `PG_VENTANA_ACTIVA=true`). Diccionario v78: lo publica la nocturna con su
  imagen; reiniciar `mcp-bbdd` después. Vuelta atrás: `85_update_job.ps1 -Tag r20261115-1004` y
  `--replica-timeout 25200`.
- Tras desplegar: el líder quita las marcas «SIN DESPLEGAR» de F-163 en `azure-apps` (commit aparte).
- **Riesgo abierto (O1 del reviewer):** `infra/env/dev.json` dice `ventanaActiva: "false"` y el job
  vivo tiene `true`, puesto a mano. Recrear el job con `80_create_job.ps1` apagaría la ventana.
  Propuesta de feature aparte, sin alta todavía.
- **Nocturna del 2026-11-16** (primera con `r20261115-1004`, F-161): `Succeeded` 00:00-05:08 UTC,
  todos los pasos en SUCCESS; `build_stg` + `build_mart` 9.110 s (media previa ~10.050 s);
  diccionario v77 publicado por la nocturna a las 05:05 (superado por la v78).

## 2026-11-15 · F-163 (completa solo en fin de semana, techo 14 h) · F-161 desplegada y verificada

- **F-163** dada de alta en `todo` (rama `feature/F-163-completa-fin-de-semana`, 1c42f7d) tras el OK
  del humano a la PARADA 1; D1 (a) y D2 (a), las recomendadas. Motivo: la nocturna del domingo
  2026-11-15 (completa) acabó `Failed` por `DeadlineExceeded` a las 07:00 UTC con todos los pasos en
  SUCCESS hasta las 06:58 (`build_stg.reconstruccion_completa` registrada a las 03:28).
- **F-163 en curso (implementer, 2026-11-15).** T1 `toca_reconstruccion_completa`: sábado; domingo solo
  sin la del sábado; entre semana nunca; `None` cualquier día. **Decisión:** `PG_VENTANA_DIA_COMPLETA`
  pasa a ser el ÚLTIMO día de la ventana (víspera = día principal), el job no la fija y rige el defecto 6
  (sábado + domingo) sin tocar su entorno. Ciclo 1 (CHANGES_REQUESTED) corregido: ver el informe. T2 techo 50.400 s y `VENTANA_REANUDACION` 15 h. T3 textos y
  diccionario v78 (sin objetos nuevos: 320 objetos, 2742 columnas y 157 de consumo, los de v77).
  T4 `azure-apps` (commit aparte, sin push). Informe: `progress/impl_F-163.md`.
- **F-161, despliegue VERIFICADO (2026-11-15).** Imagen `r20261115-1004` en el job (vuelta atrás:
  `r20261112-1745`). Huellas ANTES a las 09:16 UTC; job puntual sin ingesta `swc0pcf`, `Succeeded`
  09:09-12:55 UTC. DESPUÉS, todo en solo lectura:
  - `comparar-huellas` (`mart`, 35.934 celdas, 355 obras): 0 cambios; ámbitos 8 y 11, 0.
  - `compare-fingerprints` (`retenciones`, `tesoreria`, 11 vistas, 206 métricas): equivalentes.
  - `check-cp-tipologia` (con `--timeout 5400`; con el defecto de 1.800 s se corta): 1.761 filas, 0 diferencias.
  - R11 `sql_comparacion_catalogo()`: 0 filas. R13: 0698 v24 = 776 líneas, 2.107.662,97 €, NINGUNO.
  - R15: la 0721 con versión de importe v1 y sin temporal. R16: 0 discrepancias en 3.761 celdas
    (302 sin fila en `master_importe_mensual`, todas meses futuros 2026-12..2028-07, D9).
  - §5.2: entran 727 versiones de coste y 731 de venta sin reparto (722/726 el día 13).
  - **Pendiente del humano:** publicar el diccionario v77 y reiniciar `mcp-bbdd` (paso 5).

## 2026-11-14 · F-161 `done` · DESPLIEGUE (lo lanza el humano)

- F-161 cerrada con el OK del humano al resumen final (2026-11-14). Resumen en `progress/history.md`.
- **Despliegue (design §8):** paso 0 ANTES con el mismo `raw` (líder, solo lectura), imagen
  nueva + `85_update_job.ps1`, job puntual SIN ingesta (`stage && build-mart && build-cierre &&
  build-tesoreria && build-retenciones && apply-grants`), huellas sin diferencias, `check-cp-tipologia`
  0, la 0698 v24 = 776 filas y 2.107.662,97 €, diccionario v77 con su imagen y reinicio de `mcp-bbdd`.
  Si sale cualquier diferencia: vuelta atrás a la imagen anterior del job.
- **Diccionario v77 (en `main`, SIN PUBLICAR):** 320 objetos, 2742 columnas y 157 de consumo. Se publica con su imagen (paso 5).
- **Abierto, sin bloquear:** O1 (`retenciones/05_fin_obra.sql:162`, 0 casos hoy) y los dos huecos de
  test de la campaña (`master_versiones.py:88` y `:97`).

## 2026-11-13 · Arnés 1.10.1 integrado en `main` · F-161 con la spec lista (`spec_ready`)

- **Arnés:** de la 1.7.7 a la 1.10.1, en la rama `chore/arnes-1.10.0`. Informe en `progress/impl_arnes_1.10.0.md`.
  - El hotfix 1.10.1 (F-074 de arnes-base) corrigió los tests R6 y R7.
  - La puerta con `.env` sobre `258a0ba` da exit 0, con 13.075 passed. Tardó 1 h 30.
  - El espejo `dev` lo adelanta el líder (R1).

## 2026-11-12 · F-162 · `done` (cerrada por el humano) · F-053 absorbida · VIGILAR la nocturna del 13

- **Cerrada el 2026-11-12** por decisión del humano, sin esperar a la nocturna. Resumen en `history.md`.
- **Vigilancia al empezar la próxima sesión** (ya no es condición de cierre). La nocturna del 2026-11-13 tiene que cumplir tres cosas:
  - llevar la imagen `r20261112-1745`;
  - acabar en SUCCESS `build_stg`, `build_mart`, `build_maestros` y `build_cierre`;
  - dar KO en `check-cobertura` solo por la 0726.
  - Si falla: vuelta atrás a `r20261112-0941` y reabrir F-162.
- **Siguiente:** arnés 1.10.0 (rama `chore/arnes-1.10.0`) y después F-161 (spec-author).

### Registro del despliegue (antes del cierre)

- Reviewer APROBADO (`progress/review_F-162.md`). Puerta en verde sobre `fd4439d`: 11.179 passed. Mutación oficial: 20/20 muertos (`progress/mutacion_F-162.md`).
- T12, T13 y T15 hechas. Lo medido ANTES y el `EXPLAIN` (9 ms, +0 s) están en `progress/impl_F-162.md` §T13.
- **T14, desplegado el 2026-11-12.**
  - Imagen `r20261112-0941` y job puntual `t3ux7xk` (09:28 a 13:00 UTC, Succeeded).
  - `stg.obras`: 635 fichas, 586 por defecto y 0721 = `1-0721`* y `28-0721`.
  - Huellas: `cierre` OK; `mart` solo en 0252, 0517, 0606 y 0721 (8 y 11 solo la 0606); `dimension` y `plan_obra` solo con la etiqueta de las fichas nuevas (también la `28-0680`).
  - Tesorería de control: 0. `check-unicidad`: 0 claves rotas.
  - Diccionario v76 publicado a las 14:41 UTC y MCP reiniciado.
- **El despliegue destapó la 0517.** `check-cobertura` daba KO porque su master (versiones 15 y 16) no tiene `tex`. Vuelve a las excepciones solo para los ámbitos 8 y 11, con F-117 y decisión del humano (`2c02911`, delta APROBADO). La 0726 da KO desde antes de F-162 y queda apuntada en F-117, sin excepción.
- **Imagen `r20261112-1745` en el job desde el 2026-11-12 (17:45)**, con `2c02911`. La vuelta atrás es `r20261112-0941`. `main` y `dev` están subidos.
- **(Superado por el cierre de arriba)** Al empezar la próxima sesión, mirar la nocturna del 2026-11-13. La ejecución tiene que llevar la imagen `r20261112-1745`; `build_stg`, `build_mart`, `build_maestros` y `build_cierre` tienen que acabar en SUCCESS; y `check-cobertura` solo puede dar KO por la 0726.
  - Si sale así: F-162 a `done` (con su entrada en `history.md`), F-053 cerrada como absorbida y adelante con F-161.
  - Pendiente del humano: Power BI (D3).

### 2026-11-11 · implementada (T1-T11), pendiente del review · rama `feature/F-162-obra-duplicada-ruesma`

implementer, PARADA 1 confirmada («ok a d1 a d5»). Informe: `progress/impl_F-162.md`.
- **Hecho:** `stg.obras` con una fila por ficha y `empresa_id`, `clave_obra` y `es_por_defecto`. El criterio de `es_por_defecto` en el seguimiento vive en `etl_sigrid/domain/ficha_obra.py` y en `03_obras.sql` (Ruesma, luego líneas de `obrparpre`, `tiemod` e `ide`, sin `conext` 15). Fuera del seguimiento, `maestro.obras.es_por_defecto` vale `es_ficha_principal`, que sí usa `conext` 15; hoy coinciden en las 925 fichas. Lo llevan `maestro.obras`, `mart.v_pbi_dim_obra` (con `obra_label`, D3) y `cierre.v_pbi_cierre_cabecera`. Los seis `inspect-*` y `find-obra` aceptan clave o código y avisan cuando hay varias fichas.
- **Diccionario v76:** 316 objetos, 2664 columnas y 153 de consumo. R-EMPRESA-POR-DEFECTO aplica D4.
- **Guardas retiradas, con su motivo:** f102 r7/r18 y f073 r26. Fuera también las 4 excepciones de F-053 (`EXCEPCIONES_MAX` 19). F-053 se propone absorbida y F-106 queda enmendada, sin cambiar sus estados.
- **Desviación:** `dudosas` usa `count(*) FILTER (empresa 1) <> 1` para que el SQL coincida con el oráculo cuando hay 0 o 2 fichas de Ruesma. Está justificada en el informe.
- **MANUAL (líder o humano):** sandbox T12 con DSN, `EXPLAIN` de solo lectura en Azure, medición T13, despliegue T14, la campaña oficial de mutación, `check-cobertura` y el push de azure-apps (`f2cd5eb`).

## 2026-11-11 · F-162 · spec REHECHA (modelo por empresa), pendiente de la PARADA 1

spec-author, rama `feature/F-162-obra-duplicada-ruesma` (desde `17b41ec`): `specs/F-162-obra-duplicada-ruesma/`. El humano rechazó «elegir una ficha por código»: el seguimiento lleva TODAS las fichas, cada una con su empresa, y la IA usa `es_por_defecto` cuando la pregunta no dice empresa. El primer planteamiento queda en el commit `b1345e8` como historia.
- **Medido en Azure** (solo lectura, 16:30-16:45 UTC): `stg.obras` pasa de 585 a 634 fichas (585 códigos). Entran 49 fichas, de las que 4 tienen plan: 12-0252, 25-0517, 1-0606 y 1-0721 (+152.785 filas, el 0,47 %). Ninguna ficha de hoy pierde filas.
- **Las demás:** 18.521 líneas de partes pasan a `en_seguimiento`. Los 49 códigos con varias fichas tienen todos la de Ruesma, así que hoy `es_por_defecto` coincide con `es_ficha_principal`.
- **Barrido:** ningún SQL agrupa ni cruza por `codigo_obra` sin `obra_id`. Solo saldrían duplicados en seis comandos `inspect-*` de `main.py`, en Power BI y en la IA (design §4).
- **Caen a propósito:** las guardas `test_f102_r7` y `test_f102_r18`, la `test_f073_r26` y las 4 excepciones de cobertura de F-053 (`EXCEPCIONES_MAX` pasa de 23 a 19).
- **Coste:** de +0 s a +48 s en `03_obras.sql`, según el plan, y unos +40 s en `mart` y `cierre`.
- **Decisiones para la PARADA 1** (design §8):
  - **D1:** qué vale `maestro.obras.es_por_defecto` fuera del seguimiento: `es_ficha_principal` o NULL.
  - **D2:** `conext` 15 queda fuera del criterio, razonado.
  - **D3:** el filtro por defecto de Power BI. Recomendado: sin filtro y con `obra_label` por `clave_obra`. Un filtro `es_por_defecto` dejaría sin datos la 0581, la 0606 y la 0671, que hoy se ven por la ficha de su UTE.
  - **D4:** en `mart`/`cierre`, una pregunta agregada sin empresa usa `empresa_id = 1` o `es_por_defecto`.
  - **D5:** se propone no llevar la empresa a las tablas de hechos.
- **Se proponen:** cerrar F-053 como absorbida y enmendar F-106 con el texto de design §8.
- **Aviso:** la 0721 seguirá sin master hasta F-161, porque no tiene `planif`.

## 2026-11-11 · NADA EN CURSO · leer esto primero

- **F-040, `done` el 2026-11-11:** primera nocturna sin fallos. El resumen está en `history.md`, y debajo quedan el registro del despliegue y del ciclo 2.
- **Incidencias de Control de Costes del 10-11 y el 11-11:** propuesta pendiente de la PARADA 1 del humano.
  - **0698:** versiones sin reparto temporal (`planif`) que se caen del catálogo. Ver `progress/explore_0698_v24_coste.md`.
  - **0721:** `stg.obras` elige la ficha vacía de PORSAN (empresa 28) en vez de la de Ruesma. Ver `progress/explore_0721_obra_duplicada.md`.
- **F-054 (glosario):** ha llegado la definición de «incurrido» de Juan, que aún no está guardada.
- **Siguiente:** F-104, salvo que el humano ordene otra cosa.

## 2026-11-10 · F-040 · APPROVED, en `main` y desplegada (ya `done`)

Líder, 2026-11-10:
- **Review, pasada 3:** APPROVED (`e10f465`).
- **Puerta del líder con `.env` sobre `fcfd86f`:** `init.sh` exit 0, con 11077 passed y 2473 skipped.
- **Sandbox de F-040 con DSN:** 2352 passed, y la `PUERTA COBERTURA` da el 100 % (160/160).
- **Mutación sobre `fcfd86f`:** 61 mutantes, 58 muertos y 3 supervivientes de `build_ventas_step.py`, que el humano aceptó por escrito (`progress/mutacion_F-040.md`).
- **Merge a `main`:** hecho.
- **Para pasar a `done` falta lo siguiente:**
  - Desplegar la imagen.
  - Aplicar `02_roles.sql` y la lista blanca de `mcp-bbdd`.
  - Hacer el push de `azure-apps`, con los commits `882abce`, `76e722c` y `0f5ae73`.
  - Medir la primera noche en Azure.
- **Observaciones del reviewer (O1, O3, O4 y O5):** las decide el humano; no bloquean.
- **Paso 0 del despliegue** (líder, 2026-11-10 10:28 UTC, solo lectura):
  - **Antes del despliegue:** `main` = `be8a111`; imagen del job `r20261108-0945` (la vuelta atrás).
  - **Esquemas en el job:** el job NO fija `PG_CONSUMPTION_SCHEMAS`, `PG_VETOED_SCHEMAS` ni `PG_RESTRICTED_SCHEMAS`, así que manda `config/settings.py`.
  - **`retenciones.movimientos` CLIENTE**, la referencia de R34: VIVA 2.212 / 22.406.732,96; LIQUIDADA 42 / 322.851,50; total 2.254 / 22.729.584,46.
  - **Esquemas de destino:** `ventas` y `ventas_restringida` aún no existen.
- **Pasos 1 a 6 del despliegue, hechos el 2026-11-10** (comprobados por el líder con lecturas):
  - **Paso 1, imagen:** job en `r20261110-1310`.
  - **Paso 2, `02_roles.sql`:** `COMMIT`, logins sin cambios y permisos por perfil como se esperaba.
  - **Paso 3, ingesta:** las 8 tablas, iguales que en Sigrid. El «NO CONFORME» de `check-raw-recuentos` es la deriva diurna de las tablas de la nocturna, no un corte.
  - **Paso 4, build y permisos:** `build_ventas` SUCCESS en 15,2 s (28.764 filas). `apply_grants` SUCCESS, con las cuatro verificaciones ok.
  - **Paso 5, permisos por login** (`has_table_privilege` sobre los logins reales):
    - Estándar: lee `ventas` y no `ventas_restringida`.
    - Total: lee las dos.
    - Restringido y postventa: no leen ninguna.
  - **Paso 6, cifras:**
    - `ventas`: facturas 15.737, certificaciones 6.312, clientes 1.210 (572 personas físicas) y líneas 29.282.
    - `ventas_restringida`: `factura_lineas_persona` 6.538.
    - `cobertura_enlace`: `FACTURA_CLIENTE` 15.735 de 15.737.
    - `retenciones.movimientos` CLIENTE, igual que en el paso 0 (R34 ok).
- **Paso 7:** diccionario v75 publicado el 2026-11-10 a las 19:58 UTC (316 objetos, 2.654 columnas).
  - `check-declarados`: 316 de 316.
  - `check-unicidad`: 141 claves sin contradicción, 0 rotas y 1 sin comprobar por timeout de 300 s. Probablemente es `stg.plan_mensual`, como en cierres anteriores; falta confirmarlo.
- **Paso 8 (T17):** el humano decide el 2026-11-10 meterlo «todo en f34» de `mcp-bbdd`.
  - Pliego en `specs/F-040-ingresos/pliego_mcp_bbdd.md` (P4: lista blanca de `ventas` y `ventas_restringida`).
  - Aviso enviado a la sesión `mcp`.
  - No bloquea el `done` de F-040.
- **Falta para el `done`:** la nocturna del 11-11 (`timings`, la ingesta nueva y `build_ventas`), el espejo `dev` y el push de `azure-apps`. Las dos últimas las hace el humano.

## 2026-11-10 · F-040 · implementer: ciclo 2 (H2 a y b del humano) hecho · rama `feature/F-040-ingresos`

Implementer, ciclo 2 (aprobado por el humano el 2026-11-10). R2-a `9ea7e7e`: el prefijo de país se quita solo si queda un
NIF de persona (dominio y `ventas.fn_cif_normalizado`; cubre cif, código, líneas y guarda R24). R2-b `118776a`: la factura
sin cliente en `raw.cli` es de persona física; cuarto eslabón `FACTURA_CLIENTE` en `cobertura_enlace`, que cuenta sin tumbar.
Spec enmendada (R6, R7, R20, R23), `azure-apps` `0f5ae73` (local). Suite entera sin `-x`: 112 failed (los CLI de entorno),
10965 passed. Alcance de mutación: 61 mutantes (eran 58). Diccionario sin cambio de recuentos. Informe § 8.


Implementer, ciclo 1 (`progress/review_F-040.md`, CHANGES_REQUESTED). H1 `3ca7aea`: `codigo_cliente` a NULL
en persona física o con forma de NIF; íntegro en `ventas_restringida.clientes_contacto` (columna
nueva: el diccionario pasa a 2654 columnas); guarda R24 ampliada; `azure-apps` `76e722c` (local).
H2: el informe § 2.7 ya no dice «fail-closed», sino qué casos NO son persona física, con tres
propuestas para el humano (no aplicadas, cambian R6). H3 `96b3630`: frontera 0 < cobrado < 1 en
dominio y sandbox. O2 `d7f4fb1`: solo fichas y un comentario. F-040 con la sandbox: 2319 passed. Los
cinco supervivientes de `build_ventas_step.py`, justificados en el informe § 7, para
`progress/mutacion_F-040.md`. PG de pruebas (`scratchpad/pgdata`, 55440) PARADO al terminar
(`pg_ctl stop`: «servidor detenido»). Pendiente del líder: la puerta con `.env` y la mutación.

Ciclo 1 · base roja: los 9 tests de otras features que vio la mutación del líder, arreglados (B1-B8,
`055033f`..`9d148c8`). La suite entera sin `-x` da 112 failed y TODOS son de entorno: los CLI sin `.env`. Con
`SIGRID_API_*` ficticios, esos 17 ficheros dan 705 passed (informe § 7). Diccionario: 316 objetos, 2654 columnas, 153 de consumo.

Pasada 1:

Implementer. T1-T15 con un commit cada una (`0e12304`..`549111c`) y T16, el informe
`progress/impl_F-040.md`. T17 y T18 son MANUALES del humano y están preparadas (design § 9, runbook
§ 15). T19: `init.sh` en este worktree sale rojo solo por la falta de `.env` (el líder pasa la puerta
completa en una copia con `.env`). Cobertura de las líneas cambiadas medida aparte: 100 % (148/148). Desviaciones justificadas, en el informe § «Desviaciones»:
diccionario v75; diecisiete pasos; presupuesto de F-147 a 37.042 con su motivo; fichas de `raw` ya en
T3; una sandbox Postgres local extra (`tests/test_f040_sandbox.py`, salta sin DSN). `azure-apps`: commit
local `882abce`, sin push. Pendiente del líder: la puerta con `.env` y la campaña de mutación (aquí
aborta, ver el informe).
Diccionario del árbol hoy: **v75, 316 objetos, 2654 columnas, 153 de consumo**.
Líder (09-11, 17:20 UTC): la primera puerta con `.env` sobre `6392b0d` salió ROJA solo en
`test_f006_los_recuentos_de_current_son_los_de_hoy` (este fichero no decía los recuentos de la v75);
corregido aquí y relanzada la puerta.

## 2026-11-09 · F-040 · `in_progress` · PARADA 1 confirmada, implementer lanzado · rama `feature/F-040-ingresos`

Líder. El humano confirma la propuesta («si») y con ella aprueba la spec revisada del 07-11.
`main` 534a0bf traído a la rama: conflictos solo en `BACKLOG.md` (regenerado), `features.json`
(F-159 de `main` + F-160 de la rama; F-040 a `in_progress`) y este fichero. Diccionario: **v75**
(`main` ya en v74 por F-159; la spec decía v74). `run-all` pasa a diecisiete pasos. Implementer en
este worktree con T1-T16 de `specs/F-040-ingresos/tasks.md`; T17-T18 MANUALES del humano; T19 (la
puerta completa con `.env`) la pasa el líder. Tarea en curso y desviaciones: aquí y en
`progress/impl_F-040.md`.

## 2026-11-08 · CIERRE DE SESIÓN (líder) · leer esto primero

**Nada `in_progress`.** Cerradas en esta tanda (todas desplegadas y medidas en Azure, ver
`history.md`): F-156 postventa, F-157 fase 0 repartida en el tiempo, F-158 y F-159 hotfix del
reparto del devengo. Imagen del job **r20261108-0945**, diccionario **v74**, MCP reiniciado (v74).
`main` 534a0bf / `dev` 74328f3 (push pendiente del humano si no lo hizo).

**Nocturna del 09-11 COMPROBADA (líder, 2026-11-09, solo lectura):** la primera con F-159 en la
imagen. Lote `20261109T000032Z-e8c578`, 157 pasos SUCCESS, una sola réplica, fin 05:12 UTC;
`build_tesoreria` SUCCESS (03:15-03:26, 592.660 filas) y 0 negativos en
`tesoreria.devengo_pendiente_contrato_mes` (5.212 filas) y `devengo_pendiente_obra_mes` (643).
F-159 queda verificada en producción. R31 de F-148, cerrada (ver su sección).

**Siguiente feature: F-040** (ventas, certificaciones, clientes y cobro; prioridad 2, crítico).
Spec REVISADA con las decisiones del humano del 07-11 en `.claude/worktrees/agent-a110c4068b1c41df8`,
rama `feature/F-040-ingresos` (4c3f58e, con `main` 93fc38c dentro; hay que traer `main` 534a0bf):
D1, D3, D5 = A; D4 = A provisional (RETESP aparte, en un único punto de decisión, a la espera de
Juan); D6: CIF, nombre y direcciones de `dvf` a `ventas_restringida` (esquema nuevo, solo perfil
total, pasos MANUAL con `02_roles.sql`); D2: el NOMBRE del cliente es público también en personas
físicas, su NIF, direcciones y texto de líneas solo en `ventas_restringida`; fase 2 como F-160.
**Pendiente:** enseñar al humano el resumen de la spec revisada y su visto bueno ANTES de lanzar el
implementer (lo pidió: «antes de implementar la 40 y 104 guardamos y cerramos sesión»).

**Después: F-104** (retención de cliente). Spec APROBADA (lo recomendado en D1-D8; D6 = 0686,
cuenta 4308001634, 1,68 M€) en `.claude/worktrees/agent-a9d9a8269385473d8`, rama
`feature/F-104-retenciones-cliente`. Orden del humano: F-040 y luego F-104.

**Correo a Juan Romero** en Borradores de Outlook (el humano lo envía): RETESP en venta (decide
la D4 de F-040), la contabilidad como cifra que manda en la retención de cliente y los descuadres
(0686, LEVITT, MK MADRID II, ARCHER, SABINA, UNEXUM, PRORED).

**Fuera de este repo:** `mcp-bbdd` F-034 (pliego del perfil postventa, sin empezar) y F-033 (sello
de Signaturit en `abrir_adjunto`). Aviso de `arnes-base` 1.8.0 recibido (solo informativo; antes de
actualizar, pasar lo afinado de `harness/rigor.json` a `rigor.local.json`).

**Observaciones abiertas:** el tramo 61 de `build_plan_mensual` tardó 22 min el 07-11 (los demás
1-5); `coeficiente_venta` negativo no tiene guarda en la venta con coeficientes (observación 3 de
`review_F-159.md`, previa); propuesta repetida de los reviewers: `--tests` en `harness.mutacion`
para correr la campaña sin `.env`.

**Entorno:** los worktrees de subagente no tienen `.env` (prohibido copiarlo): su `init.sh` sale
rojo solo en `test_f006_t26`. La puerta completa la pasa el líder en una copia con `.env` (worktree
`wt_main` en el scratchpad de la sesión anterior; si no existe, crear uno detached). Con el equipo
encendido tarda 35-105 min.

## 2026-11-07 · F-040 · `spec_ready` · spec revisada tras la PARADA 1 · rama `feature/F-040-ingresos`

Spec-author, en su worktree; `main` (`93fc38c`) traído a la rama (merge `94f2a07`: conflictos en
`BACKLOG.md`, regenerado, y en este fichero; `features.json` queda con F-157 `in_progress` y F-040
`spec_ready`). Sin código. Recogidas las decisiones del humano: D1, D3, D5 = A; D4 = A provisional
(`CLASES_GARANTIA = (4, 5)` en el dominio, único punto de decisión; el `RETESP` en su columna); D2 y
D6 modificadas: nombre del cliente público para todos, CIF público solo de personas jurídicas, y lo
personal (NIF de persona, direcciones, teléfono, correo, cabecera `entcif`/`entres`/`dir*` y textos
de línea de personas) solo en el esquema nuevo **`ventas_restringida`** (perfil total, patrón F-138,
pasos MANUAL con `02_roles.sql` en design § 9 y runbook § 15 nueva). Fase 2 creada como **F-160**
(`pending`, prioridad 4 provisional; F-159 estaba reservado por la rama de un hotfix). Medido en
Sigrid, solo lectura, 09:38-09:45 UTC: `progress/spec_F-040.md` § 8. Tamaños: requirements 148/150,
design 247/250 (columnas y mapa de tests en `design_detalle.md`).
**Decisiones abiertas para el humano** (propuesta del spec-author, cámbiese si no vale):
(1) columnas de contacto de `cli`: `dir1`, `dir2`, `dircpo`, `dir`, `tel`, `tel2`, `ele`; fuera
`fax`, `web`, `dirtex` (observaciones), duplicados «limpios» y municipio/provincia/país por id;
(2) en `dvf` entran también las tres `dircon*`, vacías hoy, por ser «las `dir*`»; (3)
`ventas.facturas` lleva el nombre ACTUAL del cliente (`cli.raz`), y el de la cabecera (`entres`,
distinto en 571 facturas) va solo a la restringida, como dice D6; (4) id F-160 y su prioridad.
Pendiente del líder: el correo a Juan Romero sobre el `RETESP` (D4).
`bash harness/init.sh` en el worktree: ROJO solo por entorno, como el 06-11 (sin `.env`, que no se
copia: `[KO] Falta .env` y `test_f006_t26_cli_dry_run_no_toca_la_base`; 256 passed antes de parar);
tamaño y rama en verde. El diff es solo documentación y `features.json`.

## 2026-11-06 · F-040 · `spec_ready` · spec escrita · rama `feature/F-040-ingresos`

Spec-author, en su worktree desde `main` `da6c36f`; sin código, va a la PARADA 1. Spec en
`specs/F-040-ingresos/` (138/150 y 207/250 líneas); mediciones en solo lectura (Sigrid y Azure,
08:52-10:40 UTC) en `progress/spec_F-040.md`. Hallazgos que cambian el plan del backlog: `obrcer`
está VACÍA; `cer.idefac` y `cer.feccob` a 0 en las 6.308 certificaciones; el enlace
certificación → factura es `cerprodes` (4.106 certificaciones, 98 % de las emitidas) y factura →
cobro es `cob.conide` (93 % de los efectos); `cerpro` no baja a partida (5 de 6.362); 571 clientes
con NIF de persona (solo 26 marcados). Ventana: +10-20 s de lectura, < 1 %.
Decisiones para el humano: **D1** partir en dos fases, fase 2 = contraste completo y conceptos
fuera de coeficiente como feature nueva (recomendada A); **D2** personas físicas enmascaradas en
`ventas`, sin esquema restringido nuevo (A); **D3** esquema `ventas`; **D4** garantía = clases 4 y
5 con el `RETESP` aparte (A); **D5** `ventas` para estándar y total, no restringido ni postventa
(A); **D6** `dvf` en lista blanca de 24 columnas. Frontera con F-104 (en paralelo): F-040 no toca
`sql/retenciones` ni `sql/tesoreria`; F-104 se queda el estado, el CIF y el cuadre de la
retención de cliente y necesita `raw.cli`, `raw.dvfrec` y `ventas.facturas`.
`bash harness/init.sh` en el worktree: **ROJO por entorno, no por la spec**: sin `.env` (no se
copia, regla dura) → `[KO] Falta .env` y `test_f006_t26_cli_dry_run_no_toca_la_base` falla al
validar `SigridApiSettings` (256 passed antes de parar, como en F-158). Tamaño 138/150 y 207/250
en verde. El diff es solo documentación y `features.json`: la puerta completa, desde el checkout
principal con `.env` tras fusionar.

## 2026-11-06 · F-157 · `in_progress` · implementando · rama `feature/F-157-planificacion-fase0`

Implementer, en el worktree del agente. Spec aprobada por el humano (la A en D1 a D8). `main`
(`da6c36f`: F-156 y F-158 en `done`, diccionario v72) traído a la rama; en F-157 el diccionario
pasa a la **v73** (no a la 72 de la spec). Corrección del humano a la redacción: la fase 0 ES el
presupuesto vivo de hoy (coste y venta reales de hoy); no se dice que «no es real». Tarea en
curso y desviaciones: se anotan aquí y en `progress/impl_F-157.md`.
**T1-T11 hechas** (un commit por tarea, `21672ad`..), pendiente de review. Desviaciones, todas
justificadas en el informe: R18 sin test de `git diff` (sería permanente; el 08 lo fija F-073), la
puerta de disco no se extrae a un helper (no tocar F-019), el oráculo redondea a 6 decimales, filtro
de `plafec` inválido en el 09, ficha de `stg.fn_explotar_planif` + F-079 + enmienda de F-006 (290
objetos) y `PRESUPUESTO_MAX` 34.253 con motivo. Mutación manual (21 mutantes, 1 equivalente).
Diccionario del árbol hoy: **v73, 290 objetos, 2485 columnas, 139 de consumo**.
`init.sh` del worktree: ROJO solo por el `.env` (test_f006_t26). Quedan T12 (MANUAL, sábado) y la
puerta completa en una copia con `.env`.

## 2026-11-05 · F-157 · `pending` · spec escrita, a la espera de la PARADA 1 · rama `feature/F-157-planificacion-fase0`

Spec-author. Spec en `specs/F-157-planificacion-fase0/`, medida en Azure en solo lectura
(`progress/spec_F-157.md`). Sin código. **No implementar hasta cerrar F-156.** Hallazgos: la fase
0 con `plafec` está en 144 obras de coste y 139 de venta; ~1,25 M filas a publicar (103 s de
SELECT); el 97 % de las partidas planificadas acaba en el 100 % con la regla del master; sin
reparto, ~110 M€ de coste y ~51 M€ de venta; la 0726 da 83 partidas y 312 filas (2026-10 a
2028-07) con ≤ 0,03 € de redondeo por partida. `mart` lee el ámbito 3/7 de `plan_mensual` sin
filtrar `version`: por eso la recomendación es una tabla propia. Decisiones para el humano
(recomendada en negrita en `requirements.md`): D1 tabla propia `stg.plan_mensual_fase0`; D2
función `stg.fn_explotar_planif` solo para la tabla nueva; D3 vista de cobertura; D4 redondeo
del master; D5 desplegar en SÁBADO (el sello fuerza una noche completa: +~100 min si no es
domingo); D6 solo ámbitos 3 y 7; D7 sin regla dura nueva; D8 `mart` no se toca. Queda además
para Control de Costes: el cuadre con la pantalla de Sigrid (no está documentada en ningún
sitio) en la 0726 y en una obra con `plamed = 2`.
`bash harness/init.sh` en el worktree del spec-author: ROJO por entorno, no por la spec (falta
`.env` en el worktree y no se copia: `test_f006_t26_cli_dry_run_no_toca_la_base` cae en
`SigridApiSettings` sin `base_url`); 256 tests pasados antes del corte y tamaños dentro de tope
(requirements 132/150, design 250/250). Hay que repasarlo en el checkout principal.

## 2026-11-05 · F-158 · implementado (T1-T5), pendiente de review · rama `feature/F-158-hotfix-devengo-negativo`

Implementer, en el worktree del agente; spec aprobada (D1 = A, D2 fuera, D3 v72, D4 sin
sandbox). T1-T5 hechas, un commit por tarea (`4e46f0f`..`b7c091d`): `repartir_personal` en el
dominio, el paso 5 de `07` con el personal por acumulado, fichas y v72, errata de postventa.
Informe: `progress/impl_F-158.md`, con las desviaciones: el plan de 392521 reconstruido de los
cinco importes del diagnóstico, `test_f156_r34` a `>=` y la mutación manual. Quedan T6
(despliegue MANUAL del humano) y la puerta completa de `init.sh` en un checkout con `.env`.
`features.json` sin tocar: F-156 sigue `in_progress` en el árbol.

## 2026-11-05 · F-158 · `pending` · spec escrita (HOTFIX) · rama `feature/F-158-hotfix-devengo-negativo`

Spec-author, en su worktree desde `main` `fbf43dd`; sin código, va a la PARADA 1. Las nocturnas
del 04-11 y 05-11 fallan en `build_tesoreria` por la guarda R50 (`07_devengo_pendiente.sql`):
una fila de -0,05 sin contrato en 1-0707 / 2027-10 / CI, por el redondeo independiente del
pendiente y del personal en `_dev_reparto` (cuota 0,999999). Fallo del reparto, no dato de
Sigrid. Diagnóstico medido en solo lectura y alternativas: `progress/spec_F-158.md`; spec en
`specs/F-158-hotfix-devengo-negativo/` (pasos MANUAL y vuelta atrás a `fbf43dd` en design §6).
Decisiones para el humano: **D1** alternativa A (recomendada: personal por acumulado) o C (relajar
R50, parche); **D2** el mes negativo del plan de 1-0702 se deja como está (recomendado); **D3**
diccionario v72 tras la v71 de F-156; **D4** sandbox SQL sí o no.
`bash harness/init.sh` en el worktree: **ROJO por entorno, no por la spec**: el worktree no
tiene `.env` (no versionado; no se copia, regla dura) → `[KO] Falta .env` y
`test_f006_t26_cli_dry_run_no_toca_la_base` falla al validar `SigridApiSettings` (256 passed
antes de parar). Puertas de tamaño (58/150, 145/250) y cobertura (N/A) en verde. El diff es solo
documentación y `features.json`. Hay que pasar la puerta desde el checkout principal (con `.env`)
tras fusionar la rama.

## 2026-11-04 · F-156 · `in_progress` · implementando · rama `feature/F-156-postventa`

Implementer. Spec aprobada por el humano el 2026-11-04 («si lanza»). Tarea en curso: ver
`specs/F-156-postventa/tasks.md` (las `[x]`). Informe final: `progress/impl_F-156.md`.
- Línea base: el `init.sh` de arranque se paró a los ~8 min (la suite tarda ~1 h 07 min); la
  rama nace de `bec363c` (merge de F-153 con `init.sh` verde y review APROBADO). La puerta
  completa se pasa al final.
- Desviaciones (justificadas): ver la sección «Desviaciones» de `progress/impl_F-156.md`.
- T1-T14 hechas y commiteadas (T13 diccionario, T14 documentación; `azure-apps` commit local
  `8dc4b04`, sin push). Diccionario del árbol hoy: **v71, 287 objetos, 2459 columnas, 137 de
  consumo**, 23 reglas (nueva `R-POSTVENTA-RESTRINGIDA`), SIN publicar. Presupuesto de F-147
  subido con motivo a 34.056 (34.006 en la implementación; +50 por la review). Nada lanzado contra Azure salvo lecturas; el PostgreSQL desechable
  local ya está parado. T15 y T17 hechas: `init.sh` verde (10509 passed, cobertura 100 % de 239
  líneas), mutación 19/20 muertos (el superviviente, equivalente). Pendiente: review y T16 MANUAL.

## 2026-11-03 · F-156 · `spec_ready` · spec revisada con las decisiones del humano · rama `feature/F-156-postventa`

Spec-author. Spec en `specs/F-156-postventa/` (+ `pliego_mcp_bbdd.md`), medida en solo lectura
(`progress/spec_F-156.md`, §§ 1-10). Sin código. **No implementar hasta cerrar F-153.**
Decisiones del humano (2026-11-03) ya recogidas: D1=A («d1 ok») con un PERFIL NUEVO «postventa»
(= restringido + `postventa_restringida`; grupo `sigrid_dm_perfil_postventa_ro`, login
`mcp_sigrid_dm_postventa`, contraseña en `kv-mcp-bbdd-dev/pg-password-postventa`, lo crea el
humano con `02_roles.sql`); D3 `postventa` para los cuatro perfiles; D4 coste por OBRA de origen
por el código de las partidas de POSTV/POSTV2 (facturas ligadas ~2,58 M€, sin obra ~0,54 M€;
los partes de personal fuera de la vista); D9 `REPARACION` solo postventa y total; histórico con
login en el 100 % de los pasos y nombre en el 96,8 % de los de 708. Quedan para el humano:
- Enviar `specs/F-156-postventa/pliego_mcp_bbdd.md` a `mcp-bbdd` (lista blanca, índice de
  adjuntos múltiple, tercera conexión para el perfil postventa).
- Decidir allí qué hacer con vídeos y comprimidos adjuntos (≈ 190 vídeos).

## 2026-11-02 · F-153 · `in_progress` · implementada · rama `feature/F-153-estado-albaranes`

Implementer. Humano: D1=A, D2=A, D3=A, D4=A. T1-T9 y T11 hechas; detalle y evidencias en
`progress/impl_F-153.md`. `azure-apps` commit local `076f669`, sin push.
- `compras.albaranes` +3 columnas al final y `compras.v_estado_documentos` con el tipo 14, cinco
  orígenes. Diccionario **v70** en el árbol (256 objetos, 2243 columnas), SIN publicar. Nada lanzado contra Azure salvo lecturas.
- `raw.yaml` no se toca: `conest` habla de «las cabeceras de `compras`», sigue siendo cierto.
- **F-133, para quien la especifique:** su criterio «la vista da lo mismo antes y después» deja de
  valer para el tipo 14 tras F-153: excluir el 14 del contraste y medir (~37.900 pasan a `PASO`,
  ~35.000 FAC sin `fecfac` a `FUERA_DE_PROCESO`, design §8). `features.json` de F-133 sin tocar.
- **T10 PENDIENTE, MANUAL (humano), tras APROBADO y merge a `main`:** los pasos exactos, con su
  vuelta atrás, en `specs/F-153-estado-albaranes/design.md` §9: tag actual, imagen, job,
  `build-compras`, `apply-grants`, cifras y coste, `publicar-diccionario` v70, checks, reinicio del MCP, R16-R18 e `init.sh`
  sobre `main`. Fuera de 00:00-05:00 UTC. Hasta el paso 5, `check-diccionario` devuelve 1, y es lo
  esperado.

## 2026-11-02 · F-153 · spec (antecedente)

Spec-author. Spec en `specs/F-153-estado-albaranes/`, medida en Azure el 02-11. Sin código.
**Pendiente de PARADA 1: no implementar hasta que el humano valide** (design §7, recomendadas las A):
- **D1**: fecha de FACTURADO desde `dca.fecfac` (origen `FACTURACION`, de día; 235.254 documentos).
- **D2**: `tipo_documento` de la vista = ALBARAN, PROFORMA, NOTA, OTRO, como en `compras.albaranes`.
- **D3**: origen nuevo `SIN_HISTORIAL` (72.941) en vez de `FUERA_DE_PROCESO`.
- **D4**: no absorber F-133.

Dos hallazgos que cambian lo supuesto: **F-133 no fecharía FACTURADO** (de 270.177, solo 2.257 tienen
el paso a 10 en `rac`), y **su criterio «la vista da lo mismo antes y después» deja de valer** tras
F-153 (revisarlo al especificarla; `features.json` de F-133 no se ha tocado). Sin ingesta nueva:
`con.est` ya está. Fuera de catálogo: 10 (`est = 0`). Power BI no se pudo inspeccionar.

## 2026-10-31 · F-155 (HOTFIX) · `spec_ready` · implementada · rama `feature/F-155-ofertas-compartidas`

Implementer. La nocturna del 31-10 cayó dos veces en `build_compras` (`comparativo_ofertas_pkey`,
`oferta_id` 2796053 duplicada): el COM26/0014 reutiliza las 6 ofertas del 0697.0_0037. Commits
`66a8dd9`..; `azure-apps` `acb8a75` (local, sin push). Detalle y evidencias: `progress/impl_F-155.md`.
- Grano de `compras.comparativo_ofertas` = INVITACIÓN (PK `invitacion_id`, única: 72.113 de 72.113);
  08 (B por invitación), 09 (cada línea a una invitación; objetivo por comparativo y oferta), 14
  (la oferta compartida toma su primera invitación). Diccionario **v68**.
- **Estado `spec_ready` y no `in_progress`**: init.sh admite UNA sola `in_progress` y es F-150; no
  se ha tocado F-150. El líder decide al cerrarla.
- **PASO MANUAL del humano (Azure; el implementer NO lo lanza)**, corregido tras la review
  (`progress/review_F-155.md`). Fuera de 00:00-03:15 UTC. En ESTE orden:
  0. Merge de la rama a `main` y `git push` (humano).
  1. `powershell -NoProfile -File infra/70_build_image.ps1` → anotar el **tag** que imprime.
  2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag>` y comprobar la imagen del job:
     `az containerapp job show -n caj-datamart-seg-dev -g rg-datamart-seg-dev --query "properties.template.containers[0].image" -o tsv`
     → debe acabar en `:<tag>`. Sin esto, la nocturna repite el fallo aunque el build manual vaya bien.
  3. `.venv/Scripts/python.exe main.py build-compras` → termina OK; sub-pasos `comparativos`,
     `comparativos_detalle` y `documento_adjuntos` sin error; `compras.comparativo_ofertas` = 72.113
     filas y `compras.comparativo_oferta_lineas` = 792.033 (`raw` del 31-10; con el SQL viejo,
     792.039 y 09 habría caído también).
  4. `.venv/Scripts/python.exe main.py check-declarados` → sin faltantes (`compras.v_estado_documentos`
     vuelve a existir), código 0.
  5. `.venv/Scripts/python.exe main.py publicar-diccionario` → publica la **v68**.
  6. `.venv/Scripts/python.exe main.py check-diccionario` → OK. **OJO: ANTES del paso 5 devuelve 1**
     (`main.py` 990-1015 compara el hash publicado con el del árbol): no es un fallo del hotfix.
  7. Reinicio del MCP (cachea el diccionario hasta reiniciar):
     `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv`
     y `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revision> -o none`.
  - Opcional: `.venv/Scripts/python.exe main.py check-unicidad` → `comparativo_ofertas` sin
    duplicados por `invitacion_id` ni por (`comparativo_id`, `oferta_id`).
  - **Vuelta atrás**: `powershell -NoProfile -File infra/85_update_job.ps1 -Tag r20261031-0933` (el
    tag anterior), comprobada con el mismo `az containerapp job show`. Ojo: con ese tag la nocturna
    vuelve a caer en `build_compras` mientras siga en Sigrid el COM26/0014.

## 2026-11-01 · F-150 · `in_progress` · T46-T52 hechas (N18) · rama `feature/F-150-receta-caja`

Implementer. Detalle: `progress/impl_F-150.md` (N16-N17 pasa a `impl_F-150_tanda4.md`). Commits
`bfd8b6f` (T46) `46054a8` (T47) `a046650` (T48) `8af41ab` (T49) `2f854e8` (T50) `b86b322` (T51);
`azure-apps` `499defb` (local, sin push).
- `07` lee `raw.apu` (abonos NORMAL de las 3 cuentas de nómina, 12 meses) y publica
  `tesoreria.reparto_pago_personal` (solo cuotas); la obra-mes parte el personal en
  `importe_personal_neto` + `importe_personal_irpf_ss` (guarda fila a fila); `10` publica
  `personal_irpf_ss_pendiente`. Diccionario **v69**; H01/H02/H06 en dos tramos (siguen 30).
- Azure (solo lectura, 31-10): cuota empresa 1 **0,441909** (`CONTABILIDAD`, 12 meses); 5,6481 →
  3,1521 + 2,4959, 0 descuadres; 0686 nov. 0,2104 → 0,1174 + 0,0930; saldo 0,1234 en 17 obras.
  **Personas 245, no ~273**: 273 es todas las empresas; 245 las de obras de la empresa 1 (lo que
  dice el diseño). No cambia nada (umbral 10). Sandbox: 61 OK, 0 fallos.
- Desviaciones justificadas en el informe §2 (dos excepciones acotadas en guardas de F-140).
- Diccionario del árbol hoy: **256 objetos, 2240 columnas, 125 de consumo** (v69).
- Siguiente: review (C1-C4 sobre T46-T52); luego T53, abajo (lo hace el humano).

### F-150 · Redespliegue MANUAL de N18 (T53; tras APROBADO y merge a `main`; lo hace el humano)

N11-N17 ya está en `main` y desplegado (el 31-10 la obra-mes de Azure ya tenía
`importe_pendiente_personal`; el MCP sirve la v68 de F-155): este despliegue es solo el de N18.
Fuera de 00:00-03:15 UTC. Lectura con `.venv/Scripts/python.exe` desde el puesto.

0. Anotar el tag que corre hoy el job (vuelta atrás): `az containerapp job show -n caj-datamart-seg-dev
   -g rg-datamart-seg-dev --query "properties.template.containers[0].image" -o tsv`. El DDL es aditivo
   (`CREATE TABLE IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`): la imagen vieja lo ignora.
1. `powershell -NoProfile -File infra/70_build_image.ps1` → anotar el tag nuevo.
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>` y el `az` del paso 0 → debe
   acabar en `:<tag nuevo>`. Sin esto, la nocturna rehace la tesorería con la imagen vieja.
3. `.venv/Scripts/python.exe main.py build-tesoreria` (sin ingesta: `raw.apu` y `raw.con` ya están) →
   SUCCESS en los 10 sub-pasos (el del devengo, ~18 s más).
4. Cifras, solo lectura, cada consulta con `.venv/Scripts/python.exe -c "import main, sys; pg = main._get_pg(); pg._bootstrap_done = True; print(pg.filas_solo_lectura(sys.argv[1], 120))" "<consulta>"` (transacción READ ONLY; las del 31-10):
   - `SELECT empresa_id, mes_desde, mes_hasta, meses_con_nomina, personas_con_partes, cuota_irpf_ss,
     fuente FROM tesoreria.reparto_pago_personal` → `1`, 2025-10..2026-09 (o ..2026-10 si octubre ya
     está contabilizado), `12`, **~245** (no 273: ver arriba), ~0,4419, `CONTABILIDAD`.
   - `SELECT round(sum(importe_pendiente_personal)/1e6,3), round(sum(importe_personal_neto)/1e6,3),
     round(sum(importe_personal_irpf_ss)/1e6,3), count(*) FILTER (WHERE importe_personal_neto +
     importe_personal_irpf_ss <> importe_pendiente_personal) FROM tesoreria.devengo_pendiente_obra_mes
     WHERE concepto = 'COSTE'` → ~5,65, ~3,15, ~2,50, 0.
   - Lo mismo con `AND clave_obra = '1-0686' AND anio_mes = '2026-11-01'` → ~0,210, ~0,117, ~0,093.
   - `SELECT count(*) FILTER (WHERE personal_irpf_ss_pendiente > 0),
     round(sum(personal_irpf_ss_pendiente)/1e6,3) FROM tesoreria.saldo_partida_obra` → ~17, ~0,12
     (0686 ~0,029; cambia con los cierres y con la fecha).
5. `.venv/Scripts/python.exe main.py publicar-diccionario` (SOLO con la imagen ya en el job) → **v69,
   256 objetos**.
6. `.venv/Scripts/python.exe main.py check-diccionario` → OK; `.venv/Scripts/python.exe main.py
   check-declarados` → sin faltantes; `.venv/Scripts/python.exe main.py check-unicidad --timeout 300`
   → sin claves duplicadas.
7. Reiniciar el MCP: `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query
   properties.latestReadyRevisionName -o tsv` y `az containerapp revision restart -g rg-mcp-bbdd-dev
   -n ca-mcp-bbdd-dev --revision <revision> -o none` → `contexto_bbdd()` abre con «Versión 69». Si el
   `config.yaml` de `mcp-bbdd` lista objetos uno a uno, añadir `tesoreria.reparto_pago_personal`.
8. R31 por el MCP, 0686: personal de noviembre ~0,117 el 30-11 y ~0,093 el 31-12, con la `fuente`
   declarada. Anotar el resultado en `progress/impl_F-150.md` §6.
9. `bash harness/init.sh` en verde sobre `main` tras el merge.

- **Vuelta atrás** (desde el puesto, en este orden):
  1. Job: `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag del paso 0>`, comprobado con
     el `az` del paso 0 (debe acabar en `:<tag del paso 0>`).
  2. Diccionario: `publicar-diccionario` publica las fichas del ÁRBOL local, no las de la imagen, así
     que se publica desde el `main` de antes del merge de N18: `git switch --detach <sha del merge de
     N18>^1` (el primer padre del merge; hoy `c9e4bbe` si `main` no se mueve antes), luego
     `.venv/Scripts/python.exe main.py publicar-diccionario` (→ **v68**, 255 objetos) y
     `git switch main`. Si no se hace, la nocturna siguiente lo republica igualmente desde la imagen
     vieja del job (la v68), pero hasta entonces el MCP serviría la v69 sobre datos de la imagen vieja.
  3. MCP: el reinicio del paso 7 → `contexto_bbdd()` abre con «Versión 68».
  4. Qué queda en Azure y se deja así, sin escribir en producción: la tabla
     `tesoreria.reparto_pago_personal` y las 4 columnas nuevas (`importe_personal_neto`,
     `importe_personal_irpf_ss`, `pendiente_personal_irpf_ss`, `personal_irpf_ss_pendiente`) siguen,
     porque el DDL es aditivo y la imagen vieja no las borra. La tabla conserva los datos del último
     build de N18 y queda sin ficha en la v68 (fuera de la superficie del MCP); las 4 columnas se
     quedan a NULL en cuanto la imagen vieja reconstruya sus tablas (no las rellena).

## 2026-10-31 · F-150 · spec ampliada, QUINTA tanda (N18) · rama `feature/F-150-receta-caja`

Spec-author. Rama avanzada a `main` (`c9e4bbe`, fast-forward). Detalle, mediciones (Azure, solo
lectura) y pasos MANUAL: `progress/spec_F-150.md` §12 (R53-R62, diseño 12.2, tareas T46-T53; `tasks.md`
solo apunta allí: requirements y design están en su tope).
- **N18** (corrige N16): el personal pendiente se parte por una cuota POR EMPRESA de la contabilidad
  (abonos NORMAL de 12 meses de 4652000000 / 4751000000 / 4760000000, leídos de `raw.apu`, no del
  mayor de la víspera): neto a fin del mes de devengo, IRPF + SS a fin del mes siguiente. Empresa 1:
  **0,4419** al mes siguiente. Objeto nuevo `tesoreria.reparto_pago_personal`, solo cuotas (sin importes
  de nómina; umbral de 10 personas). También el saldo de partida (`personal_irpf_ss_pendiente`).
- 0686: 0,210 de noviembre → ~0,117 el 30-11 y ~0,093 el 31-12. Σ personal 5,65 intacto.
- **Para validar el humano** (no bloquean): la cuota medida (55,8 / 15,5 / 28,7) no es su 51 / 15 / 34;
  el saldo de partida también cambia (~0,12 M EUR); defecto sin contabilidad = N16; umbral 10 personas.

## 2026-10-31 · F-150 · `in_progress` · T36-T44 hechas (N16-N17) · rama `feature/F-150-receta-caja`

Implementer. Commits `133a305`..`3efb069` (T36-T43 y T39 bis); `azure-apps` `9488087` (local, sin
push). Detalle, contraste, sandbox, RED y evidencias: `progress/impl_F-150.md` (T17-T35 pasó a
`impl_F-150_tanda2_3.md`). Mutación: `progress/mutacion_F-150_n16_n17.md`.
- **N16**: `07` separa el personal del devengo de COSTE (cuota de los partes sobre el real, tope 1;
  CP 0): medido 5,65 M EUR en 21 obras, 0686 0,21. Se paga el último día del mes (regla, no hipótesis).
- **N17**: `tesoreria.devengo_pendiente_contrato_mes`: enlazado 48,90 de 112,84 (0686 1,64 de 2,39).
- **Desviación (T39 bis)**: solo los (partida, mes) con importe > 0 van a contrato (diseño §5.11 paso
  3); un mes negativo del plan va entero sin contrato. Sin ella, la 1-0702 (−0,11 EUR en noviembre)
  habría tumbado `build-tesoreria` por R50 la primera noche. Con ella, 0 negativos medidos.
- Diccionario **v67** (receta pasos 1, 4, 5, 6; fuera N13-b). Siguiente: review y luego T45.

## 2026-10-31 · F-150 · spec ampliada, CUARTA tanda (N16-N17) · rama `feature/F-150-receta-caja`

Spec-author. Detalle y mediciones (Azure, solo lectura): `progress/spec_F-150.md` §11. Requisitos
R44-R52, diseño §5.10-§5.11, tareas T36-T45 (T45 redespliegue MANUAL). Topes: 150/150 y 250/250.
- **N16**: el personal del devengo (cuota por partida = partes PERSONA interna / real, ≤ cierre) se
  paga el último día del mes, sin IVA, H06 ni plazo; H13 sobre la base sin personal; sigue en 30
  hipótesis. 0686, noviembre: ~0,21 de 2,60 M EUR; 21 obras: 5,64 de 118,49.
- **N17**: VIABLE en parte por `raw.ctrpro.paride`: objeto nuevo
  `tesoreria.devengo_pendiente_contrato_mes`; enlazado 43 % (48,90 de 112,85; 0686 69 %, 1,64 de 2,39);
  el resto, H02.
- **Para validar el humano** (no bloquean): las cargas sociales se pagan en realidad al mes siguiente
  (se aplica su «fin de mes siempre»); la 0715 (sin partes, ~2,08 M EUR de partidas de oficio) va por
  contrato o H02 hasta que tenga partes.
- No medir Azure entre 00:00 y ~03:15 UTC: la nocturna recarga `raw` y `mart`.

## 2026-10-30 · F-150 · `in_progress` · T17-T34 hechas (N11-N15) · rama `feature/F-150-receta-caja`

Implementer. Commits `1b3e96a`..`34639c6`; `azure-apps` `c57c52e`, `d3cafe9`, `3ca37bf` (locales,
sin push). Detalle, contrastes, RED y evidencias: `progress/impl_F-150.md` (la fase 1 pasó a
`impl_F-150_fase1.md`). Mutación incremental: `progress/mutacion_F-150_n11_n15.md`.
- **N11** albaranes netos (`09`, 8,76 M EUR); **N12** CP fuera (H02 sin `CP`, cuota CP en `07`);
  **N13** personal por el recurso; **N14** `tesoreria.saldo_partida_obra` (`10`, paso 0 SALDO,
  H28, H29); **N15** H13 SIGRID por obra, H30 (defecto `MENSUAL_REDEME`, **decisión del humano
  del 29-10**, spec corregida) y el IVA del saldo. 30 hipótesis; diccionario **v66**.
- Saldo de partida medido el 30-10 con los defectos (`MENSUAL_REDEME`): **21 obras 16,70 M EUR,
  0686 5,36** (con `COMPENSA_EMPRESA`, 17,71 y 5,49). Sin PARADA.
- Diccionario del árbol hoy: **255 objetos, 2226 columnas, 125 de consumo**, 22 reglas (v67).
- Siguiente: review; luego el redespliegue MANUAL de abajo (lo autoriza el humano).

### F-150 · Redespliegue MANUAL de N11-N17 (tras APROBADO y merge a `main`; lo hace el humano)

Un solo despliegue para N11-N17 (T45 incluida): los pasos de abajo, con las cifras de N16-N17
añadidas en el 4, el diccionario v67 en el 5 y la 0686 de noviembre en el 8.

Lectura con `.venv/Scripts/python.exe` desde el puesto (IP en el firewall del Postgres).

0. Anotar el tag que corre HOY el job (vuelta atrás): `az containerapp job show -n
   caj-datamart-seg-dev -g rg-datamart-seg-dev --query
   "properties.template.containers[0].image" -o tsv`. Vuelta atrás: `powershell -NoProfile -File
   infra/85_update_job.ps1 -Tag <tag anotado>`. El DDL nuevo es aditivo (`CREATE TABLE IF NOT
   EXISTS`, `ADD COLUMN IF NOT EXISTS`): la imagen vieja lo ignora.
1. Imagen: `powershell -NoProfile -File infra/70_build_image.ps1` (anotar el tag nuevo).
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>` y comprobar con el `az`
   del paso 0 que la imagen acaba en `:<tag nuevo>`.
3. Build (no hace falta ingesta: `raw.dca`, `dcapro`, `dcfpro`, `con`, `hmores`, `res`, `dcf`,
   `dvf`, `ctr` y `ctrpro` ya están): `.venv/Scripts/python.exe main.py build-tesoreria`. SUCCESS en los 10
   sub-pasos (nuevos: `albaranes_pendientes` y `saldo_partida`). Duraciones: `SELECT step, status,
   finished_at - started_at FROM _meta.etl_runs WHERE step LIKE 'build_tesoreria%' ORDER BY
   started_at DESC LIMIT 15`.
4. Cifras, solo lectura (`psql -X -A -c "<consulta>" $dsn`; las del 30-10, ± la variación diaria):
   - `SELECT count(*), round(sum(importe_pendiente_neto)/1e6,2), round(sum(importe_pendiente_neto)
     FILTER (WHERE meses_antiguedad > 6)/1e6,2) FROM tesoreria.albaranes_pendientes_neto` →
     ~3.356, ~8,76, ~0,52.
   - `SELECT count(*), round(sum(cobrado_realizado)/1e6,2), round(sum(pagado_realizado_sin_agr)/1e6,2),
     round(sum(agrupados_vencidos)/1e6,2), round(sum(agrupados_pendientes)/1e6,2),
     round(sum(personal_coste_partes)/1e6,2), round(sum(iva_soportado_pagado)/1e6,3),
     round(sum(iva_repercutido_cobrado)/1e6,3), round(sum(iva_soportado_pagado_hasta_4m)/1e6,3)
     FROM tesoreria.saldo_partida_obra` → 21, ~98,3, ~64,0, ~8,63, ~2,21, ~11,65, ~4,14, ~0,34, ~3,05.
   - La 0686: lo mismo con `WHERE clave_obra = '1-0686'` → ~30,21, ~21,96, ~1,32, ~0,27, ~2,13,
     ~0,80, ~0,016, ~0,68.
   - `SELECT count(*) FILTER (WHERE fuente = 'SIGRID'), max(valor::text) FILTER (WHERE clave_obra =
     '1-0686') FROM tesoreria.hipotesis_caja_obra WHERE codigo = 'H13'` → 16, ~2.37.
   - `SELECT count(*), count(DISTINCT codigo) FROM tesoreria.hipotesis_caja_obra` → 630, 30.
   - `SELECT round(sum(cartera_viva_coste_proporcional)/1e6,3) FROM tesoreria.devengo_corte_obra
     WHERE concepto = 'COSTE'` → ~0.
   - N16-N17 (las del 31-10): `SELECT round(sum(pendiente)/1e6,2), round(sum(pendiente_personal)/1e6,2),
     round(sum(pendiente_enlazado_contrato)/1e6,2) FROM tesoreria.devengo_corte_obra WHERE concepto =
     'COSTE'` → ~118,5, ~5,65, ~48,9; con `AND clave_obra = '1-0686'` → ~2,60, ~0,21, ~1,64; y con
     `AND clave_obra IN ('1-0608', '1-0715')` el enlazado 0.
   - `SELECT count(*) FILTER (WHERE importe_pendiente < 0), count(DISTINCT contrato_id),
     round(sum(importe_pendiente)/1e6,2) FROM tesoreria.devengo_pendiente_contrato_mes` → 0,
     cientos, ~112,8 (el coste sin CP ni personal).
   - `SELECT fuente_personal, count(*) FROM tesoreria.devengo_pendiente_partida WHERE concepto =
     'COSTE' GROUP BY 1` → `PARTES`, `SIN_PARTES` y `CP`.
5. Diccionario, SOLO con la imagen ya en el job (paso 2): `.venv/Scripts/python.exe main.py
   publicar-diccionario` (**v67, 255 objetos**).
6. `.venv/Scripts/python.exe main.py check-diccionario` → OK; `.venv/Scripts/python.exe main.py
   check-declarados` → sin faltantes; `.venv/Scripts/python.exe main.py check-unicidad --timeout
   300` → sin claves duplicadas.
7. Reiniciar el MCP: `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query
   properties.latestReadyRevisionName -o tsv` y `az containerapp revision restart -g
   rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revision> -o none`. `contexto_bbdd()` abre con
   «Versión 67». Si el `config.yaml` de `mcp-bbdd` lista objetos uno a uno, añadir las tres tablas
   nuevas (`albaranes_pendientes_neto`, `saldo_partida_obra`, `devengo_pendiente_contrato_mes`;
   memoria: lista blanca propia).
8. R31, conversación NUEVA con el MCP: «¿qué caja necesitará la obra 0686 los próximos seis meses,
   con y sin saldo de partida?» → paso 0 con H28/H29/H30 declaradas (saldo ~5,36 con los
   defectos), H13 2,37 % de la obra, albaranes netos, CP fuera, las 30 hipótesis con valor y
   nivel; y en noviembre el personal (~0,21) el último día del mes, el coste por contrato (~1,64)
   con H01/H04/H06 y el resto con H02, sin H02 `CI` para el personal. Anotar el resultado en
   `progress/impl_F-150.md` §6.
9. `bash harness/init.sh` en verde sobre `main` tras el merge.

## 2026-10-29 · F-150 · spec AJUSTADA (N11-N14) · `in_progress` · rama `feature/F-150-receta-caja`

Spec-author, a petición del líder (decisiones del humano del 29-10). Detalle y cifras en
`progress/spec_F-150.md` §10; tareas **T17-T26** para el implementer (primera tanda) y **T27-T30**
(N14, SEGUNDA TANDA, esperan respuestas del humano).
- **N11**: `tesoreria.albaranes_pendientes_neto` (neto por obra y proveedor, FIFO, desde `raw`):
  8,76 M EUR en 21 obras frente a los 56,9 de la vista; >6 meses 0,52; `tras_cierre` 0,47; 0686 0,19.
- **N12**: CP fuera de la caja de la obra (14,48 M EUR de devengo; cartera CP ~0,03 por la
  categoría de las partidas de la factura) y fuera de H02; su caja es F-154.
- **N13**: el personal va por el devengo del recurso; **N13-b** (plazo) decidido por el líder: H02
  `CI` + aviso, sin hipótesis nueva.
- **Para validar por el humano**: subir `PRESUPUESTO_MAX` por la ficha recomendada nueva; si
  LEVANTAMIENTO (1,91) y SEGURO T.R.C. (0,19), que son CP, deben salir de la caja de la obra; retirar
  `R-ALBARAN-ABSURDO` (sus dos líneas ya no están en `raw.dcapro`, trabajo aparte); y las cuatro
  preguntas de N14 (IVA del saldo, personal histórico, enlace AGR, retenciones) en §10.4.

## 2026-10-28 · F-150 · `in_progress` · T1-T14 y T16 hechas, pendiente el review · rama `feature/F-150-receta-caja`

- Commits `5a3b1d2`..`425b5e2` (más el informe); `azure-apps` commit local `044beef` (sin push).
- T11 paró por R29 (hueco 15,60 frente a 15,26-15,55) y el humano aprobó la opción (b): R29
  relativo a los datos del día (suelo a factor 1; techo + 0,26 × la venta sin coeficiente). Con la
  nocturna del 28-10, 15,50-15,75: pasa. Cambiado en `requirements.md`, `tasks.md` y `acceptance`.
- T12: la receta en la ficha de `tesoreria.hipotesis_caja`, diccionario v63, presupuesto F-147
  30.864. Mutación: 19 muertos y 1 superviviente, cerrado con test.
- Review 1: RECHAZADO solo por C4 (T15 sin comandos); corregido abajo. Siguiente: review 2; luego
  T15 (MANUAL, humano), en el orden de la subsección siguiente. Detalle: `progress/impl_F-150.md`.
- Diccionario del árbol el 28-10: 252 objetos (v63).
- **29-10 · arreglo del despliegue (T15, paso 4):** `build-tesoreria` cayó en Azure con
  `round(double precision, integer) does not exist` (07, CTE `facturado`: `raw.dvf.totbas` es
  `double precision`). Arreglo `d1c2ee1` en la rama: `SUM(fv.totbas::NUMERIC(18, 2))` y su test.
  Revisados contra los tipos reales de Azure los demás usos de `raw.*` de F-150: ninguno más.
  Sandbox repetida con importes `double precision`: el SQL de antes reproduce el error, el de
  ahora da 66 OK. Detalle: `impl_F-150.md`, «Arreglo del despliegue (29-10)». Se relanza `build-tesoreria` desde la rama.

### F-150 · Despliegue MANUAL, T15 (tras APROBADO y merge a `main`; lo autoriza el humano)

Lo hace el humano, en este orden. Lectura con `.venv/Scripts/python.exe` desde el puesto (la IP
del puesto tiene que estar en el firewall del Postgres). Ninguno de estos pasos es de un agente.

0. Tag que corre HOY el job: `r20261026-2111` (F-140; comprobado con `az` el 28-10). Vuelta atrás:
   `powershell -NoProfile -File infra/85_update_job.ps1 -Tag r20261026-2111`. El DDL de F-150 es
   aditivo (`ADD COLUMN IF NOT EXISTS`, dos funciones, `unidad` a `VARCHAR(20)`): la imagen vieja
   lo ignora, no hace falta deshacerlo (el YAML de hipótesis va dentro de cada imagen: la vieja
   carga sus 23 y deja `paso_receta` a NULL).
1. **Imagen**: `powershell -NoProfile -File infra/70_build_image.ps1` (anotar el tag nuevo).
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>` y comprobar que el job
   ya apunta a ella: `az containerapp job show -n caj-datamart-seg-dev -g rg-datamart-seg-dev
   --query "properties.template.containers[0].image" -o tsv` → acaba en `:<tag nuevo>`.
3. **Ingesta** de las dos tablas nuevas, una a una, ANTES de cualquier `build-tesoreria` (sin
   ellas `06` y `07` fallan: `raw.iva` y `raw.dvf` no existen):
   `.venv/Scripts/python.exe main.py ingest --table iva --full` (esperado ~1.562 filas) y
   `.venv/Scripts/python.exe main.py ingest --table dvf --full` (esperado ~15.665 filas, 9
   columnas).
4. **Build**: `.venv/Scripts/python.exe main.py build-tesoreria`, anotando la duración total y la
   de `devengo_pendiente` (F-140: 239,7 s y 118,9 s; F-150 añade `_dev_coef`, `_dev_contrato` y
   `_dev_hueco`). SUCCESS en todos los sub-pasos. Si salta la guarda de D6 («partidas de venta
   con pendiente y sin coeficiente»), PARA: hoy son 0. Duraciones: `SELECT step, status,
   finished_at - started_at FROM _meta.etl_runs WHERE step LIKE 'build_tesoreria%' ORDER BY
   started_at DESC LIMIT 15`.
5. **R30**, solo lectura (`psql -X -A -c "<consulta>" $dsn`, `$dsn = "host=<host> dbname=sigrid_dm
   user=<usuario> sslmode=require"`; cifras del 28-10, ± la variación diaria):
   - `SELECT count(*), round(sum(pendiente)/1e6,2), round(sum(pendiente_con_coeficientes)/1e6,2)
     FROM tesoreria.devengo_pendiente_partida WHERE concepto = 'VENTA'` → ~19.005, ~132,1, ~142,9.
   - `SELECT fuente_coeficiente, count(*), round(sum(pendiente)/1e6,2) FROM
     tesoreria.devengo_pendiente_partida WHERE concepto = 'VENTA' GROUP BY 1 ORDER BY 1` →
     CONTRATO ~54,4, MASTER_CERT ~76,9, MASTER_VENTA ~0,8, SIN con pendiente 0.
   - `SELECT clave_obra, round(100 * sum(pendiente_con_coeficientes) FILTER (WHERE fuente_iva =
     'CONTRATO') / NULLIF(sum(pendiente_con_coeficientes), 0), 1), round(100 *
     sum(pendiente_con_coeficientes) FILTER (WHERE fuente_retencion = 'CONTRATO') /
     NULLIF(sum(pendiente_con_coeficientes), 0), 1) FROM tesoreria.devengo_pendiente_partida WHERE
     concepto = 'VENTA' GROUP BY 1 ORDER BY 1` → ≥ 96 % en 19 obras; 0608 y 0715, 0.
   - `SELECT round(sum(venta_pendiente_facturar)/1e6,2), round(sum(facturado_por_delante)/1e6,2),
     round(sum(venta_real_origen_con_coeficientes - facturado_origen)/1e6,2),
     round(sum(venta_real_media_obra)/1e6,2) FROM tesoreria.devengo_corte_obra WHERE concepto =
     'VENTA'` → ~15,69, ~0,09, neto ~15,60 (dentro del rango del día de R29), ~1,07.
   - `SELECT round(sum(importe_pendiente_con_coeficientes)/1e6,2) FROM
     tesoreria.devengo_pendiente_obra_mes WHERE concepto = 'VENTA'` → igual que la suma de
     `pendiente_con_coeficientes` de arriba (la guarda del build ya lo exige).
   - `SELECT count(*), count(DISTINCT obra_id), count(DISTINCT codigo), count(*) FILTER (WHERE
     codigo = 'H12' AND fuente = 'SIGRID') FROM tesoreria.hipotesis_caja_obra` → 567, 21, 27, ~17.
   - `SELECT paso_receta, count(*) FROM tesoreria.hipotesis_caja GROUP BY 1 ORDER BY 1` → 27 en
     seis pasos (COEFICIENTES no tiene ninguna).
6. **Diccionario, SOLO con la imagen ya en el job** (paso 2 comprobado; si no, la nocturna
   republica la v62): `.venv/Scripts/python.exe main.py publicar-diccionario` (v63, 252 objetos).
7. `.venv/Scripts/python.exe main.py check-diccionario` → OK;
   `.venv/Scripts/python.exe main.py check-declarados` → sin faltantes;
   `.venv/Scripts/python.exe main.py check-unicidad --timeout 300` → sin claves duplicadas.
8. Reiniciar el MCP (cachea el diccionario): `az containerapp show -g rg-mcp-bbdd-dev -n
   ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv` y
   `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revision>
   -o none`. `contexto_bbdd()` abre con «Versión 63».
9. **R31**, conversación NUEVA con el MCP (sin contexto previo): «¿qué caja necesitará la obra
   0713 los próximos seis meses?» (coeficiente 1,19) y lo mismo con la 0696 (mixta: casetas y
   vivienda) → sigue los siete pasos de la receta en orden, cobra con `importe_pendiente_con_
   coeficientes`, el IVA y la retención del contrato (H12/H10 solo sobre las bases sin ellos),
   suma el hueco de H26, aparta los albaranes de más de H27 meses declarando su importe, da los
   avisos (revisión de precios F-040; H13/H14 pendientes de AdP) y declara las 27 hipótesis con
   valor y nivel sin pedirlo. Anotar el resultado en `progress/impl_F-150.md` §6.

## 2026-10-27 (noche) · F-150 · `blocked` · PARADA de T11 (R29) · rama `feature/F-150-receta-caja`

- El humano confirmó N1-N8 (PARADA 1). El implementer adelantó la verificación de SOLO LECTURA
  de T11 antes de escribir código y PARÓ: (1) el hueco neto de H26 sale **14,30 M EUR (−9,5 %**
  frente a 15,8; R29 para si > 5 %); con lo real sin coeficiente a 1, 15,26 (−3,4 %);
  (2) la gramática de `coestr` de R7 no casa con el dato: una LÍNEA por concepto (`\r\n`), cinco
  campos `CODIGO|etiqueta|valor||base`; con R7, 1.071 partidas (6,85 M EUR) de las 21 obras
  quedan sin reconocer, y en otros contratos hay retenciones `RET*` y la baja `COEF_DESADJ` (en
  cascada sobre el subtotal de contrata) dentro de `coestr`.
- Casa con §8: 0 partidas con contrato de otra obra; coeficiente contrato ≠ master > 0,005 con
  pendiente: 5 (≤ 6); IVA y retención del contrato ≥ 96 % en 19 obras; albaranes 56,88 M EUR
  (>6 meses 22,88). Merge de `main` hecho (conflictos de `features.json` con ambos lados;
  `BACKLOG.md` regenerado). Sin código escrito.
- **Para decidir (humano)**: la gramática de `coestr` (`RET*`, `COEF_DESADJ`, vacío = factor 1 o
  sin dato) y qué hace el hueco con lo real sin coeficiente. Detalle: `progress/impl_F-150.md`.

## 2026-10-28 · F-150 · spec ajustada tras la PARADA de T11 (`spec_ready`)

- El humano aprobó (27-10) las dos propuestas: N9 hueco de H26 NETO POR OBRA con la venta sin
  coeficiente a la media ponderada de su obra (`MEDIA_OBRA`) y R29 recalculado (15,26-15,55 M EUR);
  N10 gramática real de `coestr` (por líneas y por código, `RET*` aparte, `COEF_DESADJ` en
  cascada). R7, R8, R22, R23, R29, R30, `design.md` §4/§5.1/§5.2/§5.5/§9 y T1, T5, T9, T11 al día.
  Detalle: `progress/spec_F-150.md` §9. Siguiente: el implementer retoma desde T1.

## 2026-10-27 (tarde) · F-150 · SPEC REHECHA (`spec_ready`, PARADA 1 pendiente) · rama `feature/F-150-receta-caja`

- Tras el correo de Juan Romero (27-10) y lo medido por el líder en solo lectura, la spec cambia
  de fuente: coeficiente, IVA y retención salen del CONTRATO de cada partida
  (`raw.obrparpar.ctride` -> `raw.obrctr`). Decisiones NUEVAS N1-N7 en `design.md` §9, que
  sustituyen a D2, D8 y D9; D1, D3-D7 y D10 siguen cerradas. Detalle y mapa de requisitos viejos -> nuevos: `progress/spec_F-150.md` §8.
- **Para validar el humano (PARADA 1)**: N1 (contrato > master 9 > master 11), N2 (IVA del
  contrato; H12 = MANUAL > ficha de la obra > 21 % solo para la base sin él; ingerir el catálogo
  `iva`; el MANUAL NO pisa el contrato), N3 (retención del contrato; H10 de F-140 para el resto;
  fuera la regla del peso), N4 (obra-mes con IVA y retención ya sumados más la base sin dato),
  N5 (avisos: revisión de precios a F-040; H13/H14 con AdP), N6 (hueco de H26 por contrato y
  no solo por obra; `include_columns` en vez de `dvf` entera), N7 (H13 por contrato, aplazada) y
  N8 (H20 a fin del mes del albarán; H27 nueva, 6 meses, aparta y declara lo antiguo: 27
  hipótesis; la cifra buena de H20 es 56,9 M EUR, no los 8,23 de F-140).
- **Añadido el mismo día por orden del humano** (vía líder): H26 venta ejecutada pendiente de
  facturar (N6: hueco por contrato en `devengo_corte_obra`, cabecera de `dvf` con un
  `include_columns` nuevo en la ingesta), H24/H25 = fraccionamiento, H14 `MENSUAL`, H21 como
  riesgo (remite a F-040) y N7 (H13 por contrato de compra) recomendada pero aplazada: el devengo
  de coste no va por contrato de compra. requirements 146/150, design 250/250, tasks T1-T16.
- **Sale del alcance**: el contraste de H12 con lo cobrado, la excepción de
  `R-VENTA-COEFICIENTES`, `importe_adjudicado` y la lista MANUAL de obras de vivienda (ya no hace
  falta: el IVA del contrato es fiable). **Para el líder**: anotar en F-099 que F-150 le adelanta
  el desglose de coeficientes por contrato y el enlace partida -> contrato.

### Antes (spec cerrada con D1-D10, 27-10 mañana; sustituida)

- El humano cerró D1-D10 en la opción A (`design.md` §9). D9 (H10 por peso del adjudicado) y D8
  (contraste de H12 en el paso 6 de la receta, `contraste_iva_venta`, excepción acotada en
  `R-VENTA-COEFICIENTES`, 10 % de vivienda por obra MANUAL de Control de Costes, T16) entran.
  requirements 149/150, design 247/250, tasks T1-T16. Detalle: `progress/spec_F-150.md` §7.
- **Para el humano**: el contraste de H12 NO está medido (la lectura fue denegada en la sesión
  del spec-author): T11 lo mide antes de T9 y R32 manda PARAR si no discrimina. La excepción en
  `R-VENTA-COEFICIENTES` es consecuencia de cruzar cobro con venta producida; alternativa sin
  tocar la regla: IVA repercutido frente a ventas en `contabilidad.mayor` (sin medir).
- **Pendiente MANUAL**: la lista de obras de vivienda (H12 = 10) de Control de Costes.

### Antes (spec escrita, 27-10)

- Spec en `specs/F-150-receta-caja/` (requirements 122/150, design 246/250, tasks T1-T15).
  Mediciones de solo lectura en `progress/spec_F-150.md`. La rama nació de `main` `6681de8` y
  se re-apuntó a `d3b412a` (los dos commits de `progress/` de R19/R25) antes de tener commits.
- Lo medido: en las 18.997 partidas VENTA pendientes, el coeficiente del 9 y del 11 en la misma
  versión V coinciden salvo en 238 partidas que pesan 0,02 M EUR; el 9 no tiene 93 (0,79 M EUR);
  el pendiente pasa de 132,37 a 143,20 M EUR con coeficientes (+8,2 %); 5 de las 21 obras
  mezclan partidas a 1,000 y a 1,19-1,26. El 9 no está en `stg.plan_mensual` ni tipado.
  Sigrid casi no usa formas con varios vencimientos (6 contratos de compra, 0 de cliente).
- Decisiones que estaban abiertas (ya cerradas, arriba):
  D1 la receta en la ficha choca con `CONVENTIONS.md` («un procedimiento de negocio no entra en
  el diccionario»): se propone una excepción acotada; D2 el 9 da solo el coeficiente (11 de
  respaldo), el importe a certificar sería F-040; D3 el 9 en la misma versión V; D4 el agregado
  obra-mes lleva el importe con coeficientes y el cociente; D5 unidad `PERFIL_MESES`: H03/H08 a
  perfil y nuevas H24/H25 (25 hipótesis); D6 fallar si una partida de venta pendiente no tiene
  coeficiente; D7 resumen nuevo de `R-CAJA-HIPOTESIS` (223 caracteres, F-147 baja 9).
  De R25 de F-140: D8 H12 (vivienda al 10 %) fuera, por YAML; **D9 H10 por peso de los contratos
  con retención: AMPLÍA el alcance** (3 obras, pesan 99,5-100 %); D10 H15 se queda.

## 2026-10-26 · F-140 · CERRADA (`done`, APROBADO pasada 2, `5bd69c8`) · merge `9b91165` · DESPLEGADA

- Orden del humano (26-10). Imagen `r20261026-2111` desde un worktree limpio de `main`; el job
  la apunta (lo cambió el humano: el clasificador de permisos bloquea al agente; comprobado con
  `az`). Vuelta atrás: `infra/85_update_job.ps1 -Tag r20261025-0927` (DDL aditivo).
- T15: `ingest --table auxcob --full` 52 filas, `auxefc` 8. `build-tesoreria` SUCCESS en 239,7 s
  (R27): `devengo_pendiente` 118,9 s, `condiciones_compra` 28,5 s, 583.399 filas.
- R28 OK: corte COSTE 21 obras, restante 113,98, pendiente 133,20 M EUR; VENTA 21, 115,42,
  132,37; plazos 122/122; `obra_via` PAGO: CONTRATO 6, FACTURA_CABECERA 115, FACTURA_LINEAS 2;
  `hipotesis_caja_obra` 483 filas, 21 obras, 23 códigos (DEFECTO 447, OBRA 36).
- v62 publicada (hash `109d9aa99693`, 248 objetos, 21 reglas); `check-diccionario`,
  `check-declarados` (248/248) y `check-unicidad` (0 claves rotas) OK. MCP reiniciado
  (`ca-mcp-bbdd-dev--0000023`, réplica 20:40 UTC): sus logs cargan la «versión 62».
- **R19 OK** (26-10, el líder por encargo del humano; contraseñas leídas del vault a memoria, sin
  imprimir): con `mcp_sigrid_dm_ro` los nueve objetos nuevos se leen (la manual, 0 filas sin
  error); con `mcp_sigrid_dm_restringido`, «permission denied for schema tesoreria» en los nueve.
- **R25 OK** (27-10, el líder por encargo del humano, con `claude -p` en una sesión NUEVA, sin
  contexto ni `CLAUDE.md`, solo con las herramientas del MCP). Turno 1, «¿qué caja necesitará la
  obra 0696 los próximos seis meses?»: caja mes a mes y las 23 hipótesis con su valor sin pedirlo,
  todas DEFECTO salvo H09 (60 días, de los contratos), avisa de que ninguna está validada y de que
  no es un dato del sistema. Turno 2, «¿y si cobramos a 90 días?»: cambia SOLO H09 «porque así lo
  pides tú» (nivel usuario) y rehace la caja. Hallazgos de la IA para F-150 y Control de Costes:
  H12 (IVA de venta 21 %) choca con vivienda al 10 %; H10 queda a 0 % porque los contratos del
  cliente no coinciden (5 % los principales); y en la 0696 la fase «Octubre 2026» ya existe con
  la venta de septiembre anulada, así que el corte trata octubre como cerrado (a revisar).
  `azure-apps` `995e369` local (no tiene remoto).

## 2026-10-25 · F-140 · `in_progress` (implementer) · rama `feature/F-140-proyeccion-caja-ingredientes`

- Decisiones D1-D19 cerradas por el humano el 2026-10-25: todas A, D10 incluida (cascada con
  `obra_via`). Rigor `estandar`. Diccionario v61 -> v62. Informe: `progress/impl_F-140.md`.
- Hechas T1-T14 (commits `F-140 T1`..`F-140 T14`; `azure-apps` `7f84d73`, local). T15 y T16
  son MANUALES (humano: despliegue, permisos, publicar el diccionario, MCP, prueba R25) y
  siguen pendientes. T17 hecha: `bash harness/init.sh` en verde. Informe: `progress/impl_F-140.md`;
  mutacion 20/141, 19 muertos, el superviviente con test nuevo (`progress/mutacion_F-140.md`).
- Diccionario del arbol tras T11 (v62): **248 objetos, 2143 columnas, 122 de consumo**, 22
  reglas en el YAML (21 publicadas). Presupuesto de F-147 SUBIDO a 30.873 con su motivo
  (+325 de `R-CAJA-HIPOTESIS`, +1.099 de enrutado de las nueve fichas recomendadas).
- (6) La CTE de T6 publica `factura_id`, no `documento_id`, y su alias de `raw.dcf` es `fc`:
  el guardian de nulos del diccionario (`test_f006_fichas`) leia la primera proyeccion de
  `documento_id`/`codigo_documento` del fichero y acusaba a la ficha de la restringida.
- Desviaciones y decisiones de implementacion (justificadas en `progress/impl_F-140.md`):
  (1) `07` usa tablas temporales `ON COMMIT DROP` con `ANALYZE` (sin estadisticas, 875 s en solo
  lectura); (2) la carga del YAML necesita un metodo nuevo del cliente, `cargar_hipotesis_caja`, y
  su SQL en `infrastructure/postgres/hipotesis_caja_sql.py` (fuera de la lista de ficheros);
  (3) SIGRID de H09 solo con formula de UN vencimiento, y de H09-H11 solo si TODOS los contratos
  de la obra dan valor y el mismo; (4) tres tests propios ajustados al escribir 07 (`\binterval\b`,
  `ON COMMIT DROP`, `to_regclass`); (5) `main.py` no se toca: su docstring de `build-tesoreria`
  sigue citando 4 SQL.
- Contraste de 07 en solo lectura (logica como CTE): 21+21 obras, restante 113,98/115,42 M EUR,
  pendiente 133,20/132,37, guarda de la suma sin fallos, 0 partidas sin categoria.
- Calibracion de solo lectura (2026-10-25, Azure): el universo de (obra, concepto) es el de
  CUALQUIER mes planificado posterior al ultimo cierre real, incluidas las obras sin real (1 de
  coste y 2 de venta): 21 y 21, 113,98 y 115,43 M EUR, como `progress/spec_F-140.md` §2. Plan
  restante, intervalo, ejecutado, adelantado, retrasado y pendiente por tipo de V casan al
  centimo de M EUR con §5.
- **Review pasada 1: CHANGES_REQUESTED** (`progress/review_F-140.md`). Decisiones del humano:
  P1 = (a), `08` publica las 23 hipotesis por obra con H17 siempre a DEFECTO (483 filas hoy;
  resumen de `R-CAJA-HIPOTESIS` y presupuesto de F-147 sin cambios, remedido: 30.873); P2 (venta
  con y sin coeficientes) = feature aparte, la registra el lider tras el merge. Corregido en esta
  rama: P1-a, H11 en meses enteros, ruff, esta lista MANUAL, `features.json` y los textos de
  `azure-apps` y `ARCHITECTURE.md` (el YAML que no valida ya no «falla sin escribir»).

### F-140 · Despliegue MANUAL, T15 y T16 (tras APROBADO y merge a `main`; lo autoriza el humano)

Lo hace el humano, en este orden. Lectura con `.venv/Scripts/python.exe` desde el puesto (la IP
del puesto tiene que estar en el firewall del Postgres). Ninguno de estos pasos es de un agente.

0. Tag que corre HOY el job: `r20261025-0927` (F-149). Vuelta atras: `powershell -NoProfile -File
   infra/85_update_job.ps1 -Tag r20261025-0927`. El DDL de F-140 es aditivo (tablas nuevas,
   `ADD COLUMN IF NOT EXISTS obra_via`): la imagen vieja lo ignora, no hace falta deshacerlo.
1. **T15 · imagen**: `powershell -NoProfile -File infra/70_build_image.ps1` (anotar el tag nuevo).
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>` y comprobar que el job
   ya apunta a ella: `az containerapp job show -n caj-datamart-seg-dev -g rg-datamart-seg-dev
   --query "properties.template.containers[0].image" -o tsv` → acaba en `:<tag nuevo>`.
3. **T15 · ingesta** de las dos tablas nuevas, una a una:
   `.venv/Scripts/python.exe main.py ingest --table auxcob --full` (esperado ~52 filas) y
   `.venv/Scripts/python.exe main.py ingest --table auxefc --full` (esperado ~8 filas).
4. **T15 · build y R27**: `.venv/Scripts/python.exe main.py build-tesoreria`, anotando la
   duracion total y la de `devengo_pendiente` (estimado +3-4 min sobre F-037; SUCCESS en los
   diez sub-pasos). Si falla `hipotesis_carga`, el mensaje lista los errores del YAML.
5. **T16 · R19**, con los dos logins reales, `$dsnE = "host=<host> dbname=sigrid_dm
   user=mcp_sigrid_dm_ro sslmode=require"` y `$dsnR` igual con `user=mcp_sigrid_dm_restringido`
   (`PGPASSWORD` de cada uno leido del vault como en la P6 de F-141, y `Remove-Item
   Env:PGPASSWORD` al acabar): `foreach ($t in $nuevos) { psql -X -c "SELECT 1 FROM $t LIMIT 1"
   $dsnE }` con `$nuevos` = `tesoreria.plazos_forma_pago`,
   `tesoreria.condiciones_contrato_compra`, `tesoreria.condiciones_contrato_cliente`,
   `tesoreria.devengo_pendiente_partida`, `tesoreria.devengo_pendiente_obra_mes`,
   `tesoreria.devengo_corte_obra`, `tesoreria.hipotesis_caja`, `tesoreria.hipotesis_caja_manual`,
   `tesoreria.hipotesis_caja_obra` → una fila (la manual, 0 filas sin error) con `$dsnE`; y el
   mismo bucle con `$dsnR` → «permission denied» en los nueve.
6. **T16 · R28**, solo lectura (`psql -X -A -c "<consulta>" $dsnE`):
   `SELECT concepto, count(*), round(sum(plan_restante)/1e6,2), round(sum(pendiente)/1e6,2) FROM
   tesoreria.devengo_corte_obra GROUP BY 1` → 21 y 21 obras, pendiente ~133,2 / ~132,4 M EUR (±
   la variacion diaria); `SELECT count(*), count(*) FILTER (WHERE formula_reconocida) FROM
   tesoreria.plazos_forma_pago` → 122 y 122; `SELECT obra_via, count(*) FROM tesoreria.efectos
   WHERE sentido = 'PAGO' GROUP BY 1` → CONTRATO ~4, FACTURA_CABECERA ~107, FACTURA_LINEAS ~2;
   `SELECT count(*), count(DISTINCT obra_id), count(DISTINCT codigo) FROM
   tesoreria.hipotesis_caja_obra` → 483, 21, 23.
7. **T16 · diccionario, SOLO con la imagen ya en el job** (paso 2 comprobado; si no, la nocturna
   republica la v61): `.venv/Scripts/python.exe main.py publicar-diccionario` (v62, 21 reglas
   publicadas).
8. `.venv/Scripts/python.exe main.py check-diccionario` → OK;
   `.venv/Scripts/python.exe main.py check-declarados` → sin faltantes;
   `.venv/Scripts/python.exe main.py check-unicidad` → las claves de los objetos nuevos sin
   duplicados.
9. Reiniciar el MCP (cachea el diccionario): `az containerapp show -g rg-mcp-bbdd-dev -n
   ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv` y
   `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revision>
   -o none`. `contexto_bbdd()` abre con «Versión 62» y lista `R-CAJA-HIPOTESIS`.
10. **T16 · R25**, conversacion NUEVA con el MCP: «¿que caja necesitara la obra X los proximos
    seis meses?» → lista las 23 hipotesis con valor y nivel sin pedirlo y avisa de las no
    validadas; despues «y si cobramos a 90 dias» → H09 pasa a `USUARIO`. Anotar el resultado en
    `progress/impl_F-140.md`.

## 2026-10-24 · F-140 · `spec_ready` (spec-author, REHECHA) · rama `feature/F-140-proyeccion-caja-ingredientes`

- Spec rehecha con las indicaciones del humano del 24-10: `specs/F-140-proyeccion-caja-ingredientes/`
  (requirements 146/150, design 240/250, tasks 17). Mediciones de SOLO LECTURA en
  `progress/spec_F-140.md` (§5-§7 nuevas). F-148 sigue `in_progress`; no se ha tocado.
- Qué cambia: objetivo de caja (cobros y pagos) con la conversión EN VIVO por la IA; catálogo de 23
  hipótesis (`design.md` §6) con valores por defecto PROPUESTOS (`validado: false`) y por obra;
  regla `R-CAJA-HIPOTESIS` que obliga a declarar todas con su nivel (DEFECTO, OBRA, USUARIO); y el
  devengo pendiente DESCONTADO por partida de lo ejecutado desde la versión. Medido: 133,2 M€ de
  coste pendiente ajustado frente a 114,0 de plan restante (las obras van retrasadas).
- **Decisiones que tiene que validar el humano** (`design.md` §9, A recomendada): D1-D12 de antes
  (D2, D3, D4, D5, D9 y D12 reformuladas) y nuevas D13 (catálogo en YAML del repo), D14 (valores
  por obra en el mismo YAML; el Excel auxiliar, como feature aparte), D15 (mantiene Control de
  Costes, aprueba el humano), D16 (frontera con la cartera), D17 (defectos sin validar se publican
  marcados), D18 (valores de obra leídos de los contratos con el cliente), D19 (reparto del pendiente
  proporcional al perfil). **D10 (cascada de obra) queda ABIERTA** con su medida: +113 pagos.
- **Y los valores por defecto de §6** (plazos, IVA 21/5,5 %, liquidación trimestral, certificación
  a un mes...) los tiene que validar Negocio: son propuestas, varias sin dato que las sostenga.
- Siguiente paso: aprobación del humano (PARADA 1).

## 2026-10-24 · F-149 · `in_progress` (implementer) · rama `feature/F-149-mcp-sin-reglas-no-publicadas`

- `sdd=false`, rigor `estandar`. Se trabaja en un worktree temporal de la rama (el árbol principal
  lo usa el spec-author de F-140), con el venv del árbol principal enlazado como `.venv` (ignorado).
- **T1 hecha** (`F-149 T1`): `tests/test_f149_mcp_sin_reglas_no_publicadas.py` en RED con los tres
  textos (`contexto convenciones.identidad_sigrid`, `ficha compras.albaranes`, `ficha compras.facturas`).
- **T2 hecha** (`F-149 T2`): los tres textos, v61 con su comentario, `docs/CONVENTIONS.md` (una frase).
- **T3 hecha**: suite completa 8.782 passed / 283 skipped / 0 failed; mutación con ALCANCE VACÍO
  (sin Python de producción); informe en `progress/impl_F-149.md`. `init.sh` final sobre `43e5554`:
  exit 0, `ENTORNO LISTO`.
- **Review pasada 1: CHANGES_REQUESTED** (`progress/review_F-149.md`, `af70115`). (1) El detector no
  veía un código al principio de línea o tras un tabulador: la fila se serializaba a JSON y `
` deja
  la `R` sin frontera de palabra. **T5**: test nuevo en RED (`f938dae`) y `_texto` recorre las cadenas
  DECODIFICADAS de la fila (también el JSON de `ficha` y `datos`) en vez de serializarla. (2) La
  desviación 1 no nombraba `test_f006_copias.py`: corregido abajo.
  `init.sh` sobre `40a44f3`: exit 0, `ENTORNO LISTO`, 8.783 passed. Lista para la pasada 2.
- **Desviaciones, justificadas**:
  1. Dos tests exigían que `identidad_sigrid` NOMBRARA `R-SIGRID-CON`, y F-149, pedida por el humano,
     revoca justo eso: `tests/test_f147_contenido.py` R14 (R14 de F-147: «que remita a
     `R-SIGRID-CON`») pasa a prohibir la cita y conserva el tope de 300 caracteres;
     `tests/test_f006_copias.py` R26 («tiene que remitir a la regla») pasa a prohibir la cita, añade
     que diga «guia interna del ETL» y conserva prohibido «viven en `con`» (no repetir la regla).
  2. El worktree no tiene `.env` y `init.sh` lo exige (sección 5) y los tests de CLI lo leen. NO se
     copió el `.env` real: se creó uno de MARCADOR, ignorado por git, con dos líneas sin secretos
     (`SIGRID_API_BASE_URL=https://sigrid-api.invalid` y `SIGRID_API_FUNCTION_KEY=` vacía). Copiar
     `.env.example` no valía: trae `SIGRID_API_TIMEOUT_S=300.0`, por encima del techo de 230, y tumba
     23 tests de CLI (defecto previo de `.env.example`, fuera de alcance; anotado para el líder).
- `azure-apps`: NO cambia. F-149 no toca lo que exponemos ni consumimos (ni objetos, ni columnas,
  ni tablas de `_meta`); `datamart_seg_anual.md` ~l.220 dice «hoy `R-SIGRID-CON`» de las `fuera_mcp`,
  y sigue siendo cierto.

### F-149 · Despliegue MANUAL (tras APROBADO y merge a `main`; lo autoriza el humano)

0. Tag que corre HOY el job: `r20261024-1837` (F-148). Vuelta atrás: `powershell -NoProfile -File
   infra/85_update_job.ps1 -Tag r20261024-1837` (sin DDL: F-149 solo cambia texto del diccionario).
1. `powershell -NoProfile -File infra/70_build_image.ps1` (anotar el tag nuevo).
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>` y comprobar que el job ya
   apunta a ella: `az containerapp job show -n caj-datamart-seg-dev -g rg-datamart-seg-dev --query
   "properties.template.containers[0].image" -o tsv` → acaba en `:<tag nuevo>`. ANTES de publicar
   (memoria «publicar el diccionario solo con su imagen»: si no, la nocturna republica la v60).
3. `.venv/Scripts/python.exe main.py publicar-diccionario` (v61; esperado `n_reglas` = 20, como v60).
4. `.venv/Scripts/python.exe main.py check-diccionario` → OK.
5. Reiniciar el MCP (cachea el diccionario). Leer ANTES la revisión activa:
   `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query
   properties.latestReadyRevisionName -o tsv` y reiniciar ESA:
   `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revisión> -o none`.
6. `contexto_bbdd()` abre con «Versión 61» y su texto NO contiene `R-SIGRID-CON`; `describir_tabla`
   de `compras.facturas` y `compras.albaranes`: `codigo_obra_cabecera` dice «(`con.cod`)».

## 2026-10-25 · F-149 · CERRADA (`done`, APROBADO pasada 2, `2d2ced1`) · merge `8e666f9` · DESPLEGADA

- Orden del humano (25-10). `init.sh` sobre `main`: 8.782 passed (único KO, «estás en main»).
- Imagen `r20261025-0927` construida desde un worktree limpio de `main` y job a ella (comprobado).
  v61 publicada (hash `143606a4bee2`, 20 reglas) y `check-diccionario` OK; MCP reiniciado
  (`ca-mcp-bbdd-dev--0000023`): «Versión 61», 61.300 caracteres, sin `R-SIGRID-CON`.
- Firewall: regla `puesto-pgris-2026-10-25` (la creó el humano; IP del puesto nueva).

## R31 de F-148 · racha de noches sin corte

- **Noche 1 · 25-10 · OK.** Una réplica, sin reintento (ningún paso repetido en el lote
  `20261025T000021Z-e8fb62`), 0 FAILED en `ingest_raw%`. 4.846 páginas: `pg_connect_s` máx 0,06,
  `copy_s` máx 0,7, 0 reintentos. Un hueco de **135,2 s en `http_s`** (`con` p93, 00:03): es
  `sigrid-api`, no la conexión (hipótesis B); no rompe la racha (D6) y se remite a `sigrid-api`.
  `conexiones_abiertas` = 385 (antes ~3.000). Permisos por paso: diez `apply_grants.tras_*` en
  SUCCESS, 1,2-1,5 s cada uno (D4: muy por debajo de 30 s). Terminó a las 06:14 por ser domingo
  (reconstrucción completa: `build_stg` 158 min, el domingo anterior 143).
- **Noche 2 · 26-10 · OK.** Una réplica, sin reintento (lote `20261026T000022Z-4977b1`, ningún
  paso repetido), 0 FAILED en `ingest_raw%`, todo SUCCESS; terminó a las 04:28. 4.846 páginas:
  `http_s` máx 3,5, `pg_connect_s` máx 0,056, `copy_s` máx 0,5, 0 reintentos, ningún hueco de más
  de 100 s. `conexiones_abiertas` = 385. **Racha: 2 de 7.**
- **CERRADA el 2026-11-09 (líder), cumplida en sustancia.** Leído en Azure (`_meta.etl_runs` y
  Log Analytics, solo lectura): 16 noches seguidas, del 25-10 al 09-11, con 0 FAILED en
  `ingest_raw%`, ninguna ingesta repetida, `pg_connect_s` máx 0,081 y 0 huecos > 100 s de conexión o
  `copy_s`; cuatro huecos de `http_s` (~134 s) atribuibles a `sigrid-api` (D6). Segunda réplica el
  31-10 (`build_compras`, `oferta_id` duplicado en `comparativos`) y el 04, 05, 07 y 08-11
  (`build_tesoreria` R50, corregido por F-159): fallos de build, no de conexión. Resumen en
  `history.md`, sección de F-148.

## 2026-10-24 · F-148 · CERRADA (`done`, orden del humano) · R31 MANUAL pendiente: 7 noches desde la del 25-10

- El humano la cierra para liberar `in_progress` (F-149, F-140). **R31 sigue vivo**: cada mañana,
  las consultas de §8 de `specs/F-148-robustez-nocturna/design.md` (reintento por lote, FAILED de
  `ingest_raw%`, huecos de más de 100 s) y una línea por noche aquí. Si una noche falla, feature nueva.
- Noche 1 (25-10): pendiente. Ese día, además, `conexiones_abiertas`, `ejecucion_job=` y el coste
  de `apply_grants.tras_*` (D4).
- Registrada **F-149** (`sdd=false`): fuera las citas a `R-SIGRID-CON` de lo que sirve el MCP; v61.

## 2026-10-24 · F-148 · FUSIONADA (APROBADO pasada 2, `020c982`) · merge `8ed8cf5` · DESPLEGADA · faltan las 7 noches (R31)

- Orden del humano (24-10): merge, diccionario y reinicio del MCP. `init.sh` sobre `main`:
  8.797 passed (único KO, «estás en main»).
- Job a `r20261024-1837`, comprobado con `az containerapp job show`. **Vuelta atrás**:
  `infra/85_update_job.ps1 -Tag r20261023-1016` (sin DDL que deshacer).
- v60 publicada desde el puesto con la imagen ya en el job (hash `a867f4dfb37f`, 20 reglas) y
  `check-diccionario` OK. MCP reiniciado (`ca-mcp-bbdd-dev--0000023`, réplica 17:19 UTC):
  `contexto_bbdd()` abre con «Versión 60»; 61.345 caracteres, igual que la v59.
- `azure-apps` `51ec4f7`: F-148 «DESPLEGADO el 2026-10-24» (commits locales, sin remoto).
- **Sigue `in_progress`**: la aceptación pide 7 noches seguidas (R31), desde la del 25-10.
  Cada mañana: la consulta de reintento por lote, los FAILED de `ingest_raw%` y los huecos de más
  de 100 s (§8 de `design.md`); una línea por noche aquí. La primera noche, además,
  `conexiones_abiertas`, `ejecucion_job=` y el coste de `apply_grants.tras_*` (D4).

## 2026-10-23 · F-148 · `in_progress` (implementer) · rama `feature/F-148-robustez-nocturna`

- Retomada tras el desbloqueo. Primer `init.sh` sobre la rama reubicada: un KO propio (el GUID
  de la carpeta temporal que este implementer anotó abajo, cazado por `test_f003_r4`); retirado.
- Tarea en curso, decisiones y desviaciones: en las viñetas que siguen y en `progress/impl_F-148.md`.
- **T1-T13 hechas**, un commit por tarea (`F-148 T1` … `F-148 T13`). `init.sh` sobre `c2e226d`:
  verde, 8.783 passed / 254 skipped en 22 min 24 s, `PUERTA COBERTURA` 100 % (281/281).
- **T14 hecha**: campaña de mutación ENTERA, 92 mutantes, **92 muertos, 0 supervivientes**
  (8 h 39 min, 3 workers, `--timeout 9000`), y los 92 reverificados EN SERIE, todos muertos
  (`progress/mutacion_F-148.md`). El primer intento con 4 workers abortó en la línea base sin
  aplicar nada.
- **T15 hecha**: `bash harness/init.sh` sobre `a09fe92`, exit 0, 8.783 passed / 254 skipped,
  cobertura 100 % (281/281), tamaño OK, `ENTORNO LISTO`. Lista para el reviewer:
  `progress/impl_F-148.md`. `azure-apps`: commit local `40b0da9`, sin push.
- **Desviaciones respecto a la spec, justificadas** (detalle en `impl_F-148.md`):
  1. `es_error_transitorio` no lleva la rama explícita «clase `28`/`3D000` → False» de §5: esos
     casos ya caen en False por las marcas de autenticación, la regex de rol/base inexistente y
     porque `28…`/`3D000` no están entre los transitorios. Con la rama explícita la campaña
     tendría mutantes equivalentes por construcción. Mismo comportamiento, probado caso a caso.
  2. `Ejecucion` gana el campo `reanudada` (False por defecto; `ejecucion_desde_batch` lo pone a
     True): es lo que dice a `run-all` si debe leer lo terminado del lote. Sin él, un lote NUEVO
     con el sufijo del job leería filas ajenas.
  3. En `main.py`, además de lo de §5: `_identidad_de_la_ejecucion` y `_terminados_del_lote`
     (las dos ramas de R18-R20 separadas para poder probarlas) y `VARIABLE_EJECUCION_JOB`.
  4. Los tests de versión del diccionario siguen la convención del repo: `test_f147` pasa a
     `>= 59` y el de F-148 es `>= 60`.
  5. `test_f024_cli` R3 cuenta aparte las diez filas `apply_grants.tras_*`; la exigencia de una
     fila por paso se mantiene intacta.

### F-148 · PENDIENTE DEL HUMANO tras APROBADO y merge (T13: `design.md` §7 y §8)

Despliegue MANUAL, en este orden:

0. **Tag que corre HOY el job: `r20261023-1016`** (F-147). Vuelta atrás, si la primera
   nocturna con F-148 sale mal: `powershell -NoProfile -File infra/85_update_job.ps1 -Tag
   r20261023-1016` (sin DDL que deshacer: F-148 no crea objetos).
1. `powershell -NoProfile -File infra/70_build_image.ps1` (anotar el tag nuevo).
2. `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag nuevo>`. Sin variables nuevas
   en el job; sin DDL; el diccionario v60 lo publica la propia nocturna con la imagen nueva (NO
   publicar desde el puesto antes: memoria «publicar el diccionario solo con su imagen»).
   **Comprobar que el job ya apunta a la imagen nueva** (memoria «el repositorio en verde no es
   producción»): `az containerapp job show -n caj-datamart-seg-dev -g rg-datamart-seg-dev
   --query "properties.template.containers[0].image" -o tsv` → debe acabar en `:<tag nuevo>`.
3. Primera nocturna: comprobar en Log Analytics `ejecucion_job=<nombre>` en el arranque (D3),
   `ingest_pagina` por página, `conexiones_abiertas` en la `metadata` de `ingest_raw` y filas
   `apply_grants.tras_*` en `SUCCESS`. Después, **reiniciar el MCP** (`mcp-bbdd` cachea el
   diccionario hasta reiniciar, como en F-147) y comprobar «Versión 60» en `contexto_bbdd()`.
4. Medir el coste de los permisos por paso (D4): `SELECT step, finished_at - started_at FROM
   _meta.etl_runs WHERE batch_id = '<lote>' AND step LIKE 'apply_grants%'`.
5. `azure-apps`: hacer el `git push` de sus commits locales de F-148 (`40b0da9` y `4535829`)
   SOLO cuando el humano lo autorice, y en ese momento quitar de `datamart_seg_anual.md` los dos
   «PENDIENTE de desplegar» de F-148, anotando el tag nuevo y la fecha.
6. Contar **7 noches SEGUIDAS** (R31) y anotar cada una aquí, una línea por noche:
   - `_meta.etl_runs`: `SELECT batch_id, step, status, started_at FROM _meta.etl_runs WHERE
     started_at >= '<día>' AND (step LIKE 'ingest_raw%' AND status IN ('FAILED','ABORTED'));`
     → cero filas.
   - **Una sola réplica por ejecución (R31 a)**: `az containerapp job execution list` NO enseña
     los reintentos de réplica. Usar `SELECT step, count(*) FROM _meta.etl_runs WHERE batch_id =
     '<lote>' AND position('.' IN step) = 0 GROUP BY step HAVING count(*) > 1` → cero filas; o
     comprobar que no aparece `ejecucion_reanudada` en Log Analytics esa noche.
   - Huecos > 100 s entre páginas (KQL, workspace del entorno del job) y su atribución:
     `ContainerAppConsoleLogs_CL | where Log_s has "ingest_pagina" | extend j = parse_json(Log_s)
     | project ts = todatetime(j.timestamp), tabla = tostring(j.table), page = toint(j.page),
     http_s = todouble(j.http_s), pg_connect_s = todouble(j.pg_connect_s), copy_s =
     todouble(j.copy_s), exec = ContainerGroupName_s | where http_s > 100 or pg_connect_s > 100
     or copy_s > 100`. Un hueco de `http_s` no rompe la racha y se remite a `sigrid-api` (D6).
   - Control independiente: la consulta H6 del diagnóstico (`sigrid_stream_page`, `gap_s >
     100`); cada hueco suyo debe tener su `ingest_pagina` que lo explique.
   - Noches contadas: (ninguna todavía)

## 2026-10-23 · F-148 · `blocked` (implementer, ANTES de escribir código) · init.sh en rojo

- **RESUELTO por el líder (2026-10-23)**: rama reubicada sobre `main` (`git rebase --onto main eb5e480`, solo local; base `9ff322f`) y `design.md` a 250 líneas (§12 compactada). F-148 vuelve a `spec_ready` y se relanza el implementer.

- `bash harness/init.sh` (precondición 1 del implementer) sale en ROJO con 3 KO, ninguno de
  código (1 failed, 6.774 passed, 253 skipped en 28 min 52 s; `-x` paró en el primero):
  1. **La rama nació de `dev`, no de `main`.** `git merge-base HEAD main` = `9ff322f`, y entre
     él y `HEAD` está `eb5e480` («Espejo de main en dev», el merge de `dev`) con los demás
     espejos de `dev` detrás. Lo detectan `test_f112_r2_en_este_repositorio_la_base_no_esta_rezagada`
     y la PUERTA COBERTURA («la base main se ha quedado por detrás: 2 de los 4 ya están en dev»).
     `docs/CONVENTIONS.md` § Git: «Ninguna feature nace de `dev`».
  2. **PUERTA TAMAÑO**: `specs/F-148-robustez-nocturna/design.md` 252 líneas > tope 250.
- **Arreglo propuesto (líder; reescribe la historia LOCAL de la rama, sin push):**
  `git rebase --onto main eb5e480 feature/F-148-robustez-nocturna` (mueve solo `21fea8c`,
  `92eaa63` y este commit de bloqueo; tocan specs/, progress/, features.json y BACKLOG.md, sin
  conflicto esperado con `main`) y recortar 2 líneas de `design.md` (p. ej. fundir las dos
  líneas de cabecera de §12). Después, `status` de vuelta a `spec_ready` y relanzar al implementer.
- Trabajo ya hecho y FUERA del árbol (para no romper la suite): borradores de los cinco ficheros
  de test `tests/test_f148_*.py` en el scratchpad de la sesión del implementer (carpeta
  temporal, fuera del repositorio) y la fase RED de T1 medida (8 failed: `KeyError: 'connect_timeout'`, sin `connect_timeout_s`
  en `PostgresSettings`, rango no validado). Nada de producción tocado.

## 2026-10-23 · F-148 · `spec_ready` (spec-author) · rama `feature/F-148-robustez-nocturna`

- Spec escrita: `specs/F-148-robustez-nocturna/` (requirements 145, design 250, tasks 15
  tareas). Diagnóstico redactado y sin datos sensibles en `progress/explore_F-148_corte.md`.
- Enfoque del humano (1+2+3+4): sesión de carga con UNA conexión por tabla y COPY+COMMIT por
  página; `connect_timeout` 15 s + reintento (4 intentos, 2/4/8 s; nunca ante autenticación);
  keepalives + `tcp_user_timeout` 60 s con reintento IDEMPOTENTE de página (cuenta filas en el
  rango de ids); reanudación por `CONTAINER_APP_JOB_EXECUTION_NAME` (sufijo del `batch_id`,
  ventana 8 h; omite pasos `SUCCESS` del lote cuyas dependencias también se omiten, y tablas de
  `raw` ya cargadas; `apply_grants` nunca se omite); permisos completos (`ApplyGrantsStep`
  entero) tras cada uno de los diez build, como sub-fila `apply_grants.tras_<paso>`;
  `ingest_pagina` con `http_s`/`pg_connect_s`/`copy_s`. Sin DDL ni variables nuevas en el job.
- **Decisiones abiertas para el humano** (`design.md` §12): **D1** `connect_timeout` 15 o 10 s;
  **D2** keepalives 30/10/3 y `tcp_user_timeout` 60 s; **D3** identidad del lote por
  `CONTAINER_APP_JOB_EXECUTION_NAME` (si no existiera, no reanuda y todo sigue como hoy);
  **D4** permisos tras cada build (coste por medir; recortar si > ~30 s cada uno); **D5** subir el
  rigor de `estandar` a `critico` (servidor compartido + permisos del perfil restringido);
  **D6** N = 7 noches seguidas, contando también los huecos > 100 s entre páginas (un hueco de
  `http_s` no rompe la racha y se remite a `sigrid-api`); **D7** `ingest_pagina` en todas las
  páginas o solo en las lentas.
- Fuera (recomendación, escrituras en Azure del humano): logs del servidor compartido, mover la
  hora (no recomendado), VNet/NAT Gateway.

## 2026-10-23 · F-147 · CERRADA (`done`, APROBADO en pasada 2, `ae59f75`) · merge `09886ce` · DESPLEGADA

- Orden del humano (23-10): merge, despliegue, diccionario y reinicio del MCP. `init.sh` sobre
  `main` tras el merge: pytest en verde (8.618 passed; único KO, el de «estás en main»).
- Despliegue tras la nocturna del 23 (Succeeded, 04:36): imagen `r20261023-1016` y job a esa
  imagen ANTES de publicar; `publicar-diccionario` v59 (234 objetos, 2.002 columnas, 20 reglas,
  hash `4f3fe53a05a4`) y `check-diccionario` OK (biyección exacta, lo publicado es el árbol).
- Comprobado en solo lectura: `_meta.diccionario_reglas` con `resumen, entrega` al final, 20
  filas, ninguna `R-SIGRID-CON`; `diccionario_reglas_entrega_check` validado y
  `..._resumen_check` NOT VALID (lo valida la nocturna del 24).
- MCP reiniciado (`ca-mcp-bbdd-dev--0000023`, réplica nueva 09:22:49). `contexto_bbdd()` abre
  con «Versión 59 · … 20 reglas». **Medido**: v58 88.666 → v59 **61.345** caracteres (−31 %):
  reglas 28.782, enrutado 20.721, esquemas 6.253, magnitudes 2.236, convenciones 946, estado
  1.636. La estimación de 51.287 se quedó corta: el MCP de hoy sirve todas las
  `ejemplos_preguntas` (el corte a 2 por objeto es de su F-029). El tope 29.504 llega con ella.
- Resto: el bloque de convenciones sigue citando `R-SIGRID-CON` («guía del ETL»), que ya no se
  publica: referencia colgante menor, para la próxima versión del diccionario.
- Pendiente: avisar a `mcp-bbdd` (su F-029 ya puede leer `resumen`/`entrega`) y medir otra vez
  tras su F-029. Primera nocturna con la imagen nueva: la del 24.

## 2026-10-22 · F-147 · `in_progress` (implementer) · rama `feature/F-147-presupuesto-contexto-mcp`

- **T1 CERRADA (respuesta de `mcp-bbdd`, vía líder, 2026-10-22)**: ACEPTA los puntos 1-5 del
  contrato de `design.md` (lee `diccionario_reglas` con columnas explícitas; ningún código suyo
  depende de los códigos retirados). Añade tres peticiones que el líder acepta y entran en F-147:
  **A)** `CHECK (entrega IN ('resumen','entera'))` y `CHECK (char_length(btrim(resumen)) BETWEEN 1
  AND 250)` en `_meta.diccionario_reglas`, con DDL seguro sobre la tabla con filas (el DEFAULT ''
  violaría el CHECK); ellos sirven un `entrega` desconocido como `entera`. **B)** `R-PERFILES` con
  `entrega: entera` y un `ambito` que no la oculte al restringido si su F-029 filtra por ámbito
  (DH3 de su F-027), texto corto. **C)** `n_reglas` cuenta solo las publicadas (R6), con test.
  El punto 6 (filtrar reglas por perfil) lo decide su humano en F-029: no cambia nada aquí.
- Implementación en curso: tarea en curso y decisiones, en las viñetas siguientes y en
  `progress/impl_F-147.md`. Diccionario v59 en el árbol: 234 objetos, 2002 columnas
  (las dos nuevas de la ficha de `_meta.diccionario_reglas`), 114 de consumo; 21 reglas en
  el YAML y 20 publicadas.
- **T1-T15 hechas**; `bash harness/init.sh` en verde (8.619 passed, cobertura 100 %), mutación
  20 muestreados: 19 muertos y el superviviente cazado con un test reforzado. Pendiente: review.
- Commits `357c20a`..`b00d69f` (T2-T13) y los de T14-T15; `azure-apps` `db0b5c5` y `7cc95c2` (commits
  locales, solo `datamart_seg_anual.md`; el segundo corrige la medida a 29.504). Medida (fórmula de la puerta): 78.057 → **29.504** (reglas 7.107,
  enrutado 13.901, bloques 8.496); con el MCP de hoy, sin su F-029, lo servido ya baja a ~51.287.
  Informe: `progress/impl_F-147.md`.
- **MANUAL tras APROBADO y merge, EN ESTE ORDEN** (T14; nada lo hace el implementer):
  1. Imagen: `powershell -NoProfile -File infra/70_build_image.ps1` (anota el tag que imprime).
  2. Job a esa imagen ANTES de publicar: `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag>`.
     **Obligatorio antes del paso 3**: el DDL nuevo pone `CHECK` en `_meta.diccionario_reglas`, y
     una imagen anterior a F-147 ya no puede publicar (su INSERT no trae `resumen`): la nocturna
     con la imagen vieja fallaría en `publicar_diccionario`.
  3. `.venv/Scripts/python.exe main.py publicar-diccionario` (v59; esperado `n_reglas` = 20).
  4. `.venv/Scripts/python.exe main.py check-diccionario`.
  5. Comprobación en solo lectura (`pg._bootstrap_done = True; pg.filas_solo_lectura`):
     columnas de `_meta.diccionario_reglas` = las 7 de antes + `resumen, entrega`; 20 filas, ninguna
     `R-SIGRID-CON`; `pg_constraint` con `diccionario_reglas_entrega_check` y `..._resumen_check`
     (el de `resumen` queda `NOT VALID` hasta la publicación siguiente, la nocturna, que lo valida).
  6. Reiniciar el MCP (cachea el diccionario hasta reiniciarse). Leer ANTES la revisión activa:
     `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv`
     y reiniciar ESA: `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revisión> -o none`.
     Después, comprobar que `contexto_bbdd()` abre con la cabecera de la «Versión 59» y «20 reglas».
  7. Avisar a `mcp-bbdd` (su F-029 ya puede leer `resumen`/`entrega`) y medir `contexto_bbdd()` en
     Azure antes y después de su F-029; anotar las dos cifras en `progress/`.
  - **Vuelta atrás**: con los `CHECK` puestos, un job en una imagen anterior a F-147 falla en
    `publicar_diccionario` cada noche. Antes de volver a una imagen anterior:
    `ALTER TABLE _meta.diccionario_reglas DROP CONSTRAINT diccionario_reglas_resumen_check`
    (escritura en Azure: la autoriza y la lanza el humano). Las columnas nuevas pueden quedarse:
    la imagen vieja no las lee y el `DEFAULT` de `entrega` ('resumen') cumple su `CHECK`.
- **ROJO AJENO a F-147 (init.sh inicial, 2026-10-22)**: `test_f141_r30_mcp_bbdd_solo_enlaza_al_contrato`
  falla porque el commit `c40adfb` de `azure-apps` (sesión de `mcp-bbdd`, F-030) dejó en
  `mcp_bbdd.md` ~l.998-999 una cita de `mcp_sigrid_dm_restringido`/F-141 sin enlace a
  `datamart_seg_anual.md`. El documento es de `mcp-bbdd`: no se toca desde aquí. Avisado el líder;
  RESUELTO por `mcp-bbdd` en `azure-apps` `8545002` (verificado por el líder: r30 en verde).
- **Desviación justificada (R2)**: `RESUMEN_MAX = 250`, no 300: es el `CHECK` que pidió `mcp-bbdd`
  (petición A) y el validador tiene que rechazar antes que la base. Los resúmenes de la tabla que
  pasaban de 250 (`R-VENTA-COEFICIENTES` ~265, `R-PERFILES` ~255) se acortan sin perder contenido.

## 2026-10-22 · F-147 · `spec_ready` (spec-author) · rama `feature/F-147-presupuesto-contexto-mcp`

- Spec cerrada con las decisiones del humano del 2026-10-22 (D1-D10, en `requirements.md`):
  tabla de `revision_reglas.md` aceptada; campo `entrega` (resumen | entera | fuera_mcp);
  `R-PERFILES` y `R-COMPRAS-LINEA`; `fuera_mcp` no se publica; `R-ALBARAN-ABSURDO` se queda DE
  MOMENTO, mínima y sin cifras (Administración corregirá las dos líneas en Sigrid);
  `R-OBRA-ACTIVA` = obra VIVA de F-025 (`business_rules.yaml` → `ventana`; hoy 41 con
  `maestro.obras` + `stg.fases`; `_meta.v_frescura_obra` no es equivalente: 40, la 0726 va como
  `sin_filas`); `R-COMPRAS-SIN-IVA` (falsa desde F-128) se corrige dentro; enrutado = 2 primeras
  `ejemplos_preguntas` (opción b: no obliga a `mcp-bbdd` a nada fuera de su F-029); `esquemas`
  ≤ 350 por entrada; tope = medida tras la feature, trinquete de 1.000.
- Pendiente ANTES de implementar (T1): pactar el contrato con `mcp-bbdd` (columnas `resumen` y
  `entrega` al final de `_meta.diccionario_reglas`, códigos retirados, N = 2).
- Estimación con la fórmula de la puerta: ~78.000 hoy → ~29.000; con el MCP actual baja
  ~15.000-20.000 y el resto llega con la F-029 de `mcp-bbdd`.

## 2026-10-21 · F-146 · CERRADA (`done`, APROBADO `6205285`) · merge `4511a33` · cierra también F-142

- Merge por orden del humano (21:38 UTC); F-142 `done` (su trabajo es la F-028 de `mcp-bbdd` + la ficha de esta v58).
- **DESPLEGADA (2026-10-21)**: imagen `r20261021-2339` y job actualizado (21:42 UTC) ANTES de publicar;
  **v58 publicada** 21:44 UTC (hash `65df8f9a7a01`, 234 objetos, 2.000 columnas), `check-diccionario` OK;
  `apply-grants` (humano) 21:49 UTC SUCCESS, todas las verificaciones `ok`; has_table_privilege: el
  restringido no lee ninguna de las 4 de `contabilidad` ni tiene USAGE (login y grupo), estándar y total
  sin cambios, `retenciones.apuntes_contables` sigue legible para los tres; por esquema, restringido:
  contabilidad 0/4, tesoreria 0/2, personal 0/6, el resto completo. MCP `--0000023` reiniciado (réplica
  nueva 21:50:36 UTC, Healthy) y `mcp-bbdd` avisado.

- **Qué**: el perfil restringido del MCP (F-141) deja de ver el esquema `contabilidad` ENTERO
  (decisión del humano del 2026-10-21). `contabilidad` sale de `DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS`
  y de `.env.example`; la nocturna se lo veta desde el catálogo como a `tesoreria` y `personal`
  (sin código nuevo en `apply_grants`: lo ajeno sale de `esquemas_ajenos`). `02_roles.sql` (5
  quinquies y comprobación final), diccionario v58, ARCHITECTURE, runbook y `azure-apps`
  (`79bb47b`, solo `datamart_seg_anual.md`, sin push). `retenciones` no cambia; estándar y total
  tampoco. Detalle y evidencias: `progress/impl_F-146.md`.
- **AMPLIADA el 2026-10-21 por orden del humano** («arregla ya el diccionario»), en la MISMA v58
  (T6): aviso formal de `mcp-bbdd`, su F-028 (nuestra F-142) está desplegada
  (`ca-mcp-bbdd-dev--0000023`, imagen `r20261021-1510`). La ficha de `compras.documento_adjuntos`,
  el comentario de la v58, ARCHITECTURE y `azure-apps` (`eda420c`: estado, H6, H8, H11, H13) dicen
  lo que entrega hoy `abrir_adjunto` (texto por página, escaneos e imágenes como imagen, `paginas`,
  24 h en SharePoint) y ya no «sin convertir». La pareja (`emp`, `cod`), el respaldo con la empresa
  1 y `ORIGEN_AMBIGUO` no cambian. Los tests de F-139 que fijaban «SIN CONVERTIR» pasan a exigir
  lo vigente. Nuestra F-142 sigue `pending` en el backlog: cerrarla o reescribirla es del líder.
- **Decisión: la lista de excluidas queda VACÍA** (`PG_PERFIL_RESTRINGIDO_EXCLUDED_TABLES=`). No
  puede quedarse «como red» con las dos de contabilidad: R7 de F-141 rechaza una exclusión de un
  esquema que no se le concede y la nocturna pararía en seco. La red para el mayor analítico de
  F-127 es el veto del esquema (si nace en `contabilidad`) o el vigilante «mayor» (si nace en
  otro esquema del perfil); el comentario de `settings.py` lo dice.
- **Desviación justificada**: `tests/test_f128_restringida.py::test_f128_r22_ficheros_de_permisos_
  sin_cambios_respecto_a_main` comparaba `main...HEAD` y pone en rojo a TODA feature posterior que
  cambie `settings.py`, `grants.py` o `02_roles.sql`. Tras el merge de F-128 mira ahora el diff de
  ese merge (`a24bf34`) contra su primer padre: misma garantía, robusta al merge (patrón de los
  tests de versión). Commit `0314381`.
- **Aviso a `mcp-bbdd`** (no se toca su documento): `azure-apps/mcp_bbdd.md` ~l.924 dice que el
  restringido va «sin el mayor contable»; ahora es sin `contabilidad` entera. Sin cambio de código
  para ellos: su catálogo del restringido (E5) dejará de listar `contabilidad` tras `apply-grants`.
- **MANUAL tras APROBADO y merge, EN ESTE ORDEN** (nada lo hace el implementer):
  1. Imagen: `powershell -NoProfile -File infra/70_build_image.ps1` (anota el tag que imprime).
  2. Job a esa imagen ANTES de publicar y de `apply-grants` (la nocturna republica el diccionario
     de la imagen del job, y con la imagen vieja su `apply_grants` le DEVOLVERÍA `contabilidad` al
     restringido cada noche): `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag>`.
  3. `.venv/Scripts/python.exe main.py publicar-diccionario` (v58).
  4. `.venv/Scripts/python.exe main.py check-diccionario`.
  5. `.venv/Scripts/python.exe main.py apply-grants` (lo lanza el HUMANO: el clasificador se lo
     bloquea al líder). Antes, comprobar que el `.env` del puesto NO fija
     `PG_PERFIL_RESTRINGIDO_SCHEMAS` ni `..._EXCLUDED_TABLES` (hoy no las fija: los defectos
     viven en el código). Esperado: SUCCESS, y en su fila de `_meta.etl_runs`
     `verificacion_restringido`, `filtraciones_restringido`, `vigilados_restringido`,
     `pertenencias_restringido`, `verificacion` y `verificacion_total` a `ok`.
  6. Verificación por perfil con `has_table_privilege` (solo lectura, `$dsn` del administrador del
     runbook §13):
     `psql -X -c "SELECT r, t, has_table_privilege(r, to_regclass(t), 'SELECT') FROM unnest(ARRAY['mcp_sigrid_dm_restringido','mcp_sigrid_dm_ro','mcp_sigrid_dm_total']) r, unnest(ARRAY['contabilidad.plan_cuentas','contabilidad.mayor','contabilidad.saldos_cuenta_mes','contabilidad.apuntes_restringidos_mes','contabilidad_restringida.mayor','retenciones.apuntes_contables']) t ORDER BY 1, 2" $dsn`
     `psql -X -c "SELECT r, has_schema_privilege(r, 'contabilidad', 'USAGE') FROM unnest(ARRAY['mcp_sigrid_dm_restringido','sigrid_dm_perfil_restringido_ro','mcp_sigrid_dm_ro','mcp_sigrid_dm_total']) r" $dsn`
     `psql -X -c "SELECT c.oid::regclass FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'contabilidad' AND c.relkind IN ('r','v','m','p','f') AND has_table_privilege('mcp_sigrid_dm_restringido', c.oid, 'SELECT')" $dsn`
     Esperado: restringido `f` en las cuatro de `contabilidad` y en `contabilidad_restringida.mayor`,
     `t` en `retenciones.apuntes_contables`, USAGE de `contabilidad` `f` (login y grupo), y CERO
     filas en la tercera; estándar `t` en las cuatro de `contabilidad` y `f` en la restringida;
     total `t` en las seis (igual que antes).
  7. Reiniciar el MCP (cachea el diccionario). Leer ANTES la revisión activa (hoy
     `ca-mcp-bbdd-dev--0000023`, la de su F-028; puede haber cambiado):
     `az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv`
     y `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision <revisión>`.
  8. Avisar a `mcp-bbdd`: v58 publicada (el restringido sin `contabilidad` y la ficha de
     adjuntos con su F-028); su `mcp_bbdd.md` (~l.924, «sin el mayor contable»; y sus marcas
     «F-028 pendiente de despliegue») es suyo de actualizar.
- Sin push. Nada publicado ni desplegado.

## 2026-10-20 · INCIDENCIA · la nocturna del 20 falló (`caj-datamart-seg-dev-29874240`, Failed)

- La 1.ª réplica desaparece a las 03:24 en `build_cierre` **sin evento de salida** (ni exit code ni
  OOMKilled, ni FAILED en `etl_runs`; el Postgres no se reinició): pérdida de la réplica por la
  plataforma. La 2.ª (03:43) empieza desde la ingesta y la mata `DeadlineExceeded` a las 07:00
  (`replicaTimeout` 25.200 s cuenta desde las 00:00) en `mart/06_cp_tipologia.sql`; su sesión quedó
  huérfana con AccessExclusiveLock hasta morir sola (transacción deshecha).
- Estado dejado: `cierre.fact_cierre_mensual` vacía; perfil restringido sin SELECT en lo recreado.
  Reparación (humano, 07:40): `apply-grants` OK (restringido: compras 33/33, mart 16/16, retenciones
  17/17); `build-cierre` + `apply-grants` + `check-declarados` en marcha desde el puesto.
- Aparte: desde el 17 la 1.ª réplica muere cada noche a las 00:0x con «connection timeout expired»
  (ingesta `obrparpre`, exit code 1) y el reintento lo tapa. Pendiente de investigar.
- Propuesta al humano: feature de robustez de la nocturna (reanudar, grants por build, límite).

## 2026-10-20 · F-145 · CERRADA (`done`, APROBADO en pasada 2, `5043244`) · merge `1b31d86`

- Merge por orden del humano. **DESPLEGADA (líder, 2026-10-20)**: imagen `r20261020-1753` en el ACR
  y job `caj-datamart-seg-dev` actualizado a ella (15:5x UTC) ANTES de publicar; **v57 publicada**
  16:02 UTC (234 objetos, 2.000 columnas, 27 reglas, hash `15711cff4007`), `check-diccionario` OK
  (biyección exacta, lo publicado es el árbol); MCP `ca-mcp-bbdd-dev--0000022` reiniciado (réplica
  nueva 16:04:06 UTC, Healthy) y `mcp-bbdd` avisado. El `COMMENT ON TABLE` nuevo entra con la nocturna.

- **Pasada 1**: CHANGES_REQUESTED (`progress/review_F-145.md`). **Pasada 2** (commits `ac6ab44` T4,
  `c3d5081` T5; `azure-apps` `5602198`): el respaldo con la empresa 1 en sus tres casos (H1) en la
  ficha, la v57, ARCHITECTURE y H5; tests que lo exigen, con RED; O1 aplicado; informe al día.
  Detalle y `init.sh` final: `progress/impl_F-145.md`.
- **Historia**: estuvo `blocked` por el rojo ajeno de F-141 R30 (`azure-apps` `2f28a8d`); `mcp-bbdd`
  enlazó las tres líneas (`408c007`) y quedó en verde. `empresa_repositorio` verificada `integer` en
  Azure (líder, solo lectura).
- **MANUAL tras APROBADO y merge, EN ESTE ORDEN** (nada de esto lo hace el implementer):
  1. Imagen: `powershell -NoProfile -File infra/70_build_image.ps1` (anota el tag que imprime).
  2. Job a esa imagen ANTES de publicar (la nocturna republica el diccionario de la imagen del
     job): `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag>`.
  3. `.venv/Scripts/python.exe main.py publicar-diccionario` (v57).
  4. `.venv/Scripts/python.exe main.py check-diccionario`.
  5. Reiniciar el MCP (cachea el diccionario), revisión vigente `ca-mcp-bbdd-dev--0000022`:
     `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision ca-mcp-bbdd-dev--0000022`.
  6. Avisar a `mcp-bbdd`: v57 publicada. De paso, su `mcp_bbdd.md` (§ de `abrir_adjunto`, ~l.218-222)
     no distingue la fila de la empresa 1 (ahí un 400 es `SIN_BINARIO`, sin segunda petición); su
     l.147 y su código (`cliente_documentos.py`, `leer()`) sí. Es su documento: no se toca desde aquí.
  El `COMMENT ON TABLE` nuevo entra con la nocturna o un `build-compras`; no hace falta ingesta.
- Sin push. Nada publicado ni desplegado.

## 2026-10-19 · F-128 · CERRADA (`done`, APROBADO en pasada 2) · DESPLEGADA: v56 publicada y MCP reiniciado

- Review: pasada 1 CHANGES_REQUESTED (`R-EMPRESA-POR-DEFECTO` atribuía a `empide` la empresa del
  documento y decía que `v_cuadre_factura_obra` lleva siempre la empresa de la obra de cabecera;
  informe de mutación con la línea base medida sobre la suite entera); pasada 2 APROBADO
  (`progress/review_F-128.md`, `d106155`), mutación 20/20 reejecutada por el reviewer.
- Merge `a24bf34` por orden del humano; `bash harness/init.sh` completo sobre `main` fusionado:
  8437 passed, 255 skipped; único KO «Estás en 'main'» (esperado).
- **Imagen `r20261019-0856`** construida en el ACR y **job `caj-datamart-seg-dev` actualizado** a
  ella (líder, 2026-10-19 ~07:40 UTC, sin ejecución en curso).
- **T16 HECHA (humano, 2026-10-19 ~07:56 UTC)**: el clasificador bloqueó al líder el `apply-grants`
  y lo lanzó el humano: `build-compras`, `build-retenciones`, `apply-grants` SUCCESS (112) y
  `check-declarados` 234/234. Comprobado por el líder (solo lectura): `check-diccionario` en
  biyección 234 = 234; recuentos = `raw` (facturas 167.488, albaranes 314.113, recargos de factura
  33.005, de albarán 41.474); **0 facturas** con `importe_retenciones` ≠ fiscal + garantía (9
  albaranes sí, ya dicho en su ficha); `documento_cuenta_bancaria` 35.467 filas; categorías de
  `v_cuadre_factura_obra` CUADRA 5.304, CONTABILIDAD_MAYOR 359, SOLO_CONTABILIDAD 266,
  SOLO_FACTURAS 91, FACTURAS_MAYOR 89; `retencion_factura` 27.002; `has_table_privilege` sobre
  `documento_cuenta_bancaria`: estándar `f`, restringido `f`, total `t`; `apply_grants` con las
  cuatro verificaciones `ok`.
- **T17 a medias (líder)**: diccionario **v56** publicado (234 objetos, 2.000 columnas, 27 reglas,
  hash `4071a6e35a15`; `check-diccionario` OK) y MCP reiniciado (`ca-mcp-bbdd-dev--0000021`, la
  activa hoy, imagen `mcp-bbdd:r20261018-1730`). **Falta (humano): las dos preguntas de R36 por el
  conector.**
- **HALLAZGO: la nocturna del 19 republicó la v54 encima de la v55.** El paso
  `publicar_diccionario` de `run-all` publica el diccionario de la IMAGEN, y la imagen del job
  (`r20261018-0903`, F-141) llevaba la v54; la v55 de F-144 se había publicado desde el puesto sin
  imagen nueva. El MCP probablemente no lo notó (cachea hasta reiniciar y se había reiniciado con la
  v55; una réplica nueva sí habría leído la v54), y la v56 de hoy
  ya lleva F-144. Desde hoy la imagen del job lleva la v56, así que la nocturna republica lo mismo.
  Regla: publicar el diccionario desde el puesto SOLO si la imagen del job lleva esa misma versión.

## 2026-10-19 · F-141 · T16 HECHA: nocturna del 19 con la imagen `r20261018-0903`

- Ejecución `caj-datamart-seg-dev-29872800` Succeeded (00:00-04:49 UTC). Primer lote
  (`20261019T000023Z-…`) cayó en la ingesta por «connection timeout expired» y se reintentó solo,
  como el 18. Lote bueno `20261019T002127Z-…`: 125 pasos SUCCESS, 0 fallos (el 18 fueron 166
  porque hizo la reconstrucción completa de `stg`, 61 tramos; hoy 21).
- **R34 conforme:** `apply_grants` SUCCESS a las 04:46 con `verificacion`, `verificacion_total`,
  `verificacion_restringido` y `pertenencias_restringido` a `ok` (también `acceso_restringido`,
  `filtraciones_restringido`, `vigilados_restringido` y `excepciones_sobrantes`).

## 2026-10-18 · F-128 · histórico de la implementación · cabecera de factura y albarán

- Rama `feature/F-128-importes-cabecera-factura`; `main` fusionado (`3c55cf9`: F-139, F-141, F-144,
  diccionario v55). Conflictos de `features.json`/`BACKLOG.md` resueltos conservando F-143 y F-144.
- Consecuencias del merge (no son decisiones nuevas): diccionario de F-128 = **v56**; perfiles de
  F-141 (la tabla nueva de `compras_restringida` solo para el total); objetos nuevos de F-128 en
  la lista correcta de `R-EMPRESA-POR-DEFECTO`.
- **Desviación (T1, justificada):** el informe §5 no clasificaba `diremp2`/`diremp3` (líneas 2-3 de
  la dirección del documento, 1,0-1,7 %, medido el 2026-10-18 en `raw`). R3 exige una entrada por
  columna: van como `RESIDUAL` con su cobertura en la nota. No se publican (como `dirdir*`).
- Recuentos del diccionario del árbol tras F-128 (T11, v56): **234 objetos, 2000 columnas, 114 de
  consumo** (en `main`, v55: 226 / 1864 / 109). Sin publicar: es MANUAL tras el merge.
- T1-T15 hechos (commits en `progress/impl_F-128.md`); mutación 20/20 muertos (suite acotada a
  los importadores del módulo: la de por defecto no cabe en los 600 s de línea base). Otras
  desviaciones menores, justificadas en el informe (alias SQL `cpt`/`dcon`, tests ajenos
  mecánicos, R31 robusto al merge, frase nueva en `R-EMPRESA-POR-DEFECTO`).
- T18: `bash harness/init.sh` en verde el 2026-10-19 (8437 passed, cobertura 100 % de 66 líneas). Falta: review; después, MANUAL del humano T16-T17 (build en
  Azure, `apply-grants`, `check-diccionario`, publicar v56, reiniciar el MCP).

## 2026-10-18 · F-144 · CERRADA (`done`, APROBADO en pasada 2) · DESPLEGADA: diccionario v55 y MCP reiniciado

> Regla `R-EMPRESA-POR-DEFECTO` (bloqueante), orden del humano: «en general si no se indica empresa es
> construcciones ruesma. es criterio general». Nombra objeto a objeto dónde hay `empresa_id` (25), qué
> hechos se filtran por `obra_id` contra `maestro.obras` (12) y en cuáles no se puede (la IA dice que la
> cifra es de todas las empresas). Merge `e1c98ba` (dev `b591ba1`, push del humano); `init.sh` sobre main
> fusionado: 8.256 passed (el único KO es el de «estás en main»). **v55 publicada** el 18-10 15:30 UTC
> (226 objetos, 1.864 columnas, 27 reglas, hash `acef223dc1a9`; `check-diccionario` OK) y MCP reiniciado
> (`ca-mcp-bbdd-dev--0000020`). Aviso a `mcp-bbdd` enviado. Siguiente: F-128 (implementer).

## 2026-10-18 · F-144 · `in_progress` (implementer) · regla `R-EMPRESA-POR-DEFECTO`

- Rama `feature/F-144-empresa-por-defecto` desde `main` (`d3b2869`). sdd=false, rigor estándar.
- Hecho: regla dura nueva en `00_global.yaml` tras `R-CODIGO-POR-EMPRESA` (que remite a ella),
  diccionario **v55** con su entrada de cabecera, test `tests/test_f144_empresa_por_defecto.py`
  (RED pegado en `progress/impl_F-144.md`). Comprobado en Azure en solo lectura
  (`_bootstrap_done = True`): `empresa_id = 1` es CONSTRUCCIONES RUESMA; la columna es `empresa_id`
  salvo `maestro.centros_coste.empresa`; `stg`/`mart`/`cierre`/`descompuestos` no tienen empresa.
- **Desviación justificada**: `main` estaba en ROJO antes de empezar
  (`test_f141_r29_version_la_siguiente_a_la_de_main`: comparaba con `main` y tras el merge de F-141
  pedía 54 >= 55). Los dos tests R29 de F-141 fijan ahora la versión 54 (patrón de F-139 con la 53).
- Falta (MANUAL, tras el merge y con orden del humano): `publicar-diccionario`, `check-diccionario`,
  reiniciar el MCP, avisar a `mcp-bbdd` y anotar v55 en `azure-apps/datamart_seg_anual.md`.
- **Review pasada 1: CHANGES_REQUESTED, corregido (pasada 2 del implementer).** La regla decía que
  todo `compras`/`retenciones` tiene `empresa_id` y no es cierto. Ahora nombra exactamente los 25
  objetos con empresa y los 12 hechos con solo `obra_id` (el test recorre las fichas y caza el
  siguiente que falte), y para los objetos sin ninguna de las dos dice que el criterio no se aplica,
  que la cifra mezcla todas las empresas y que NO se dice «he supuesto Construcciones Ruesma».
  Cruces nombrados solo los verificados en el SQL (`compras.vencimientos` → `tesoreria.efectos`;
  retenciones desde `retenciones.movimientos`). `personal.partes_lineas` en vez de «los partes».
  `compras_restringida` entra en el `ambito`. Misma v55. Detalle en `progress/impl_F-144.md`.

## 2026-10-18 · F-141 · FUSIONADA en main (APROBADO en pasada 2) · despliegue T14-T15 hoy

> **T14 HECHO (líder, 2026-10-18 09:0x hora local, por orden del humano «despliega»):** merge `d7f0abb`
> (dev `70c69bc`); imagen `r20261018-0903` construida en el ACR y job `caj-datamart-seg-dev`
> actualizado; `az containerapp job show` devuelve ese tag. Antes, P0: ninguna ejecución en curso
> (nocturna del 18 en Succeeded) y el job no fija `PG_RESTRICTED_ROLE` (usa el nombre nuevo por
> defecto). **T15 (humano) tiene que hacerse HOY, antes de la nocturna de las 00:00 UTC**: la imagen
> espera `sigrid_dm_autorizado_ro`, que solo existe tras `02_roles.sql`. Vuelta atrás: imagen
> `r20261015-0915` el mismo día.

> **T15 HECHO (humano guiado por el líder, 2026-10-18 ~09:00 UTC).** P0 conforme (de día, sin
> ejecución en curso, imagen `r20261018-0903`, `psql` 16.4). P2-P3: `pg-password-restringido` en
> `kv-mcp-bbdd-dev` (64). P4: huella de antes 626 líneas; `02_roles.sql` con `ON_ERROR_STOP` →
> «F-141: grupo autorizado renombrado», `mcp_sigrid_dm_restringido: contraseña fijada`, las otras tres
> SIN CAMBIOS, `COMMIT`; siete roles con `rolsuper = f`; el login con una sola pertenencia
> (`sigrid_dm_perfil_restringido_ro`, hereda t, set_role f); `t` en sus diez esquemas y `f` en
> `tesoreria`, `personal`, `raw` y las tres `*_restringida`; `mayor = f`, `saldos_cuenta_mes = f`,
> `plan_cuentas = t`, `vencimientos = t`, `conecta = t`; cero privilegios propios. P6: R31 nueve
> `permission denied`, R32 una fila en las seis; `apply-grants` SUCCESS (09:00:48) con
> `verificacion_restringido`, `pertenencias_restringido` y `filtraciones_restringido` a `ok`. P7: R33
> huella idéntica (`Compare-Object` vacío); diccionario **v54** publicado (226 objetos, 1.864 columnas,
> 26 reglas, hash `77ae01c81270`; `check-diccionario` OK) y MCP reiniciado (`ca-mcp-bbdd-dev--0000020`).
> Nota operativa: la contraseña de `ruesmaadmin` la tecleó el humano (no está en ningún vault); `psql`
> no está en el PATH del puesto (`C:\Program Files\PostgreSQL\16\bin`). `azure-apps` al día
> (`34a292f`, F-141 desplegada). **Queda T16** (nocturna del 19, R34) y **T17** (contrato E1-E8 a
> `mcp-bbdd`, entregado por mensaje el 18-10).

- T1-T13 hechos (commits `e6b11e2` … `de9656f`); en `azure-apps`, `a520a62` sin push. F-141 de nuevo en
  `in_progress` en `features.json` (2026-10-18; estuvo `blocked` por R30, nota de abajo). T14-T17 son MANUALES
  (humano/líder), con su comando exacto abajo.
- **Review pasada 1: CHANGES_REQUESTED solo por evidencia** (`progress/review_F-141.md`): la
  aceptación de los equivalentes y las MANUAL con su comando. Resuelto sin tocar código.
- Mutación: 56 mutantes, 52 muertos, 4 supervivientes (1 cerrado con test nuevo; 3 EQUIVALENTES
  `split(".", 1)[0]` → `split(".", 2)[0]` en `grants.py:393`, `grants.py:426` y
  `postgres_client.py:1633`). **ACEPTADOS por el humano el 2026-10-17** (por chat con el líder:
  «acepto»); anotado bajo cada «Decisión» de `progress/mutacion_F-141.md`.
- Para el líder: la ficha de F-127 en `features.json` nombra aún el grupo autorizado con el
  nombre retirado y debe excluir su mayor analítico de `PG_PERFIL_RESTRINGIDO_EXCLUDED_TABLES`.
- Informe: `progress/impl_F-141.md` (decisiones, desviaciones y evidencias).

> **DESBLOQUEADA (implementer, 2026-10-18).** El bloqueo por R30 (fila de riesgos de
> `azure-apps/mcp_bbdd.md` que nombraba F-141 sin enlazar al contrato) lo resolvió la sesión de
> `mcp-bbdd` (commit `63e1bfa` en `azure-apps`); el líder comprobó `-k r30` en verde. Aquí no se
> ha tocado `azure-apps`.
>
> **Ampliación de alcance aprobada por el humano el 2026-10-17** (pequeña, misma v54): la ficha de
> `compras.documento_adjuntos` (`config/diccionario/compras.yaml`) ya no dice que la herramienta
> de `mcp-bbdd` «NO ESTA DESPLEGADA»: nombra `abrir_adjunto(adjunto_id)` (F-023 de `mcp-bbdd`,
> desplegada el 2026-10-17 y verificada por el humano con Claude y ChatGPT), dice que la IA
> localiza el `adjunto_id` en el índice, que el original llega sin convertir (imágenes visibles;
> PDF y ofimática como binario; conversión = F-142) y que los permisos son la regla D1 de F-139.
> Se mantienen los 17 ficheros > 20 MB (no había tope de 64 MB en la ficha). Test de F-139
> (`tests/test_f139_limite.py`, R2) cambiado para exigir la redacción nueva, con fase RED. Línea
> añadida a la entrada de la versión 54 en `00_global.yaml`. Detalle en `progress/impl_F-141.md` §5 bis.

### F-141 · Verificaciones MANUAL, con su comando exacto (tras el APROBADO y el merge)

Sacadas de `specs/F-141-perfil-restringido/tasks.md` (T14-T17) y del runbook
`docs/runbook_postgres_azure.md` §13 (P0-P9), donde está el bloque completo. Una sola sesión de
Windows PowerShell 5.1, **de día (07:00-21:00 UTC)** y sin imprimir nunca un valor. Variables (ya
en el runbook): `$rgJ = "rg-datamart-seg-dev"; $job = "caj-datamart-seg-dev"; $kvMcp =
"kv-mcp-bbdd-dev"; $roles = "infra\sql\02_roles.sql"; $q = @("--query", "value", "-o", "tsv")`.
`$dsn` es `"host=<host> dbname=sigrid_dm user=<admin> sslmode=require"` (`<host>`, el servidor
compartido; `<admin>`, su administrador); `psql` lleva las opciones DELANTE y pide la contraseña,
que nunca va en la línea de órdenes. **La imagen (T14) y `02_roles.sql` (T15) van el MISMO día,
entre dos nocturnas** (runbook §13, cabecera).

**T14 · Despliegue de la imagen** (humano o líder con autorización), tras el merge:
`powershell -NoProfile -File infra/70_build_image.ps1` →
`powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag rAAAAMMDD-hhmm publicado>` →
`az containerapp job show -g $rgJ -n $job --query "properties.template.containers[0].image" -o tsv`
(= ese tag).

**T15 · Alta del perfil y renombre del grupo, runbook §13 P0-P7** (humano):

1. P0, puerta (solo lectura): `[DateTime]::UtcNow.ToString("HH:mm")` (entre 07:00 y 21:00),
   `az containerapp job execution list -g $rgJ -n $job -o table` (ninguna en curso), el
   `az containerapp job show` de T14 (el tag con F-141) y `psql --version` (15 o posterior).
2. P2-P3, el vault primero y releído al entorno (función `Nueva-Clave` de P1):
   `az keyvault secret set --vault-name $kvMcp --name pg-password-restringido --value $v -o none`
   y `$env:RESTRINGIDO_PWD = az keyvault secret show --vault-name $kvMcp --name pg-password-restringido @q`
   (longitud 64; si no, `throw`).
3. P4, **R33 antes**: la consulta `$huella` del runbook (P4) →
   `psql -X -A -t -c $huella $dsn | Set-Content -Encoding utf8 $antes`; y el fichero:
   `psql -X -v ON_ERROR_STOP=1 -f $roles $dsn` → `F-141: grupo autorizado renombrado` (o «sin
   renombre»), `mcp_sigrid_dm_restringido: contraseña fijada`, las otras tres SIN CAMBIOS, `COMMIT`,
   siete roles con `rolsuper = f`, una pertenencia del login (`hereda = t`, `set_role = f`), `t` en
   sus diez esquemas y `f` en `tesoreria`, `personal`, `raw` y las tres `*_restringida`, `mayor = f`,
   `saldos_cuenta_mes = f`, `plan_cuentas = t`, `vencimientos = t`, `conecta = t`, cero privilegios
   propios. P5: `Remove-Item Env:RESTRINGIDO_PWD`.
4. P6, con el login real
   (`$dsnR = "host=<host> dbname=sigrid_dm user=mcp_sigrid_dm_restringido sslmode=require"`;
   `$env:PGPASSWORD` leído del vault con `@q` y retirado con `Remove-Item Env:PGPASSWORD`):
   - **R31, negativa**: `foreach ($t in $no) { psql -X -c "SELECT 1 FROM $t LIMIT 1" $dsnR }` con
     `$no` = `contabilidad.mayor`, `contabilidad.saldos_cuenta_mes`, `tesoreria.efectos`,
     `personal.recursos`, `raw.obr`, `contabilidad_restringida.mayor`,
     `tesoreria_restringida.efectos`, `compras_restringida.documento_alarmas`, y
     `psql -X -c "BEGIN" -c "CREATE TABLE compras.f141_x (x int)" -c "ROLLBACK" $dsnR`
     → `permission denied` en las nueve.
   - **R32, positiva**: el mismo `foreach` con `$si` = `compras.vencimientos`,
     `compras.v_facturas_pago`, `contabilidad.plan_cuentas`, `retenciones.movimientos`,
     `mart.fact_seguimiento_mensual`, `_meta.v_diccionario` → una fila en cada una; y
     `psql -X -c "SELECT count(*) FROM compras.documento_adjuntos"` con `$dsnR` y con `$dsn` → el
     mismo recuento.
   - Si el `.env` del puesto fija `PG_RESTRICTED_ROLE` con el nombre retirado, se corrige a
     `sigrid_dm_autorizado_ro` antes (R3). `python main.py apply-grants` → SUCCESS con
     `verificacion_restringido`, `pertenencias_restringido` y `filtraciones_restringido` a `ok`.
5. P7, **R33 después**: `psql -X -A -t -c $huella $dsn | Set-Content -Encoding utf8 $despues` y
   `Compare-Object (Get-Content $antes) (Get-Content $despues)` → SIN salida (el estándar y el
   total leen lo mismo que antes). Después, con autorización del humano (escritura en `_meta`):
   `python main.py publicar-diccionario` (v54, o la siguiente a la de `main`) y reinicio del MCP:
   `$rev = az containerapp show -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --query properties.latestReadyRevisionName -o tsv`
   → `az containerapp revision restart -g rg-mcp-bbdd-dev -n ca-mcp-bbdd-dev --revision $rev -o none`.
   Resultados (sin valores) a esta sección.

**T16 · P8, la nocturna siguiente, sin ejecutar nada a mano** (humano o líder, solo lectura):
`az containerapp job execution list -g $rgJ -n $job -o table` (la nocturna en Succeeded) y, con
cualquier login que lea `_meta`, **R34**:
`SELECT started_at, status, metadata->>'verificacion' AS verificacion, metadata->>'verificacion_total' AS verificacion_total, metadata->>'verificacion_restringido' AS verificacion_restringido, metadata->>'pertenencias_restringido' AS pertenencias_restringido FROM _meta.etl_runs WHERE step = 'apply_grants' ORDER BY started_at DESC LIMIT 3;`
→ SUCCESS y los cuatro `ok`.

**T17 · P9, el contrato a `mcp-bbdd`** (líder): entregar las cláusulas E1-E8 de
`azure-apps/datamart_seg_anual.md` (perfil restringido, F-141; commit local `a520a62`, push del
humano), comprobables con
`git -C C:\Users\pgris\PycharmProjects\azure-apps log -1 --stat a520a62`. Su feature, su
despliegue y las listas de oid son de `mcp-bbdd`. Y avisar de que la ficha de F-127 excluya su
mayor analítico de `PG_PERFIL_RESTRINGIDO_EXCLUDED_TABLES` si no lleva «mayor» en el nombre.

**Vuelta atrás**: runbook §13, «Vuelta atrás» (P2-P3 no cambian la base; `02_roles.sql` es
reejecutable; deshacer el renombre con `ALTER ROLE sigrid_dm_autorizado_ro RENAME TO` el nombre
de `NOMBRE_AUTORIZADO_RETIRADO` y volver a la imagen anterior el mismo día).

## 2026-10-17 · F-141 · SPEC APROBADA por el humano (`spec_ready`)

> **Aprobada el 2026-10-17.** Última decisión: los usuarios de Sigrid de `compras`
> (`documento_adjuntos.subido_por`, `documento_alarmas.creada_por`, `documento_procesos`) siguen
> visibles para el restringido: «deja visible compras». El líder lanza el implementer.

> Rama `feature/F-141-perfil-restringido`. Spec en `specs/F-141-perfil-restringido/`
> (requirements 146/150, design 250/250, 17 tareas); mediciones en `progress/spec_F-141.md` (§9,
> la segunda pasada). Nada de código.

- **Qué ve el restringido** (D3 + P1-P2 del 2026-10-17): todo lo del estándar menos
  `contabilidad.mayor`, `contabilidad.saldos_cuenta_mes`, `tesoreria` y `personal` enteros;
  `retenciones` sí; `compras` entero, incluidas `vencimientos`, `v_facturas_pago` y
  `v_control_forma_pago` (D4: excepciones nominales de la guarda; por ellas ve el estado de pago).
  Medido: ninguna vista que ve lee `personal` ni `saldos_cuenta_mes`. Siguen visibles los logins y
  nombres de usuarios de Sigrid de tres tablas de `compras` (design §11).
- **El mayor analítico NO está publicado** (es `raw.apa`; lo publicará F-127): la nocturna vigila
  objetos con «mayor» en el nombre (revoca y FAILED) y **la ficha de F-127 debe decir que excluye
  su mayor analítico de `PG_PERFIL_RESTRINGIDO_EXCLUDED_TABLES`** (para el líder).
- Nombre (D6): el grupo autorizado pasa a `sigrid_dm_autorizado_ro` (renombre en `02_roles.sql`,
  imagen el mismo día); el perfil es `sigrid_dm_perfil_restringido_ro` + `mcp_sigrid_dm_restringido`.
  Diccionario: la versión siguiente a la de `main` al fusionar (hoy main = 53).

## 2026-10-17 · F-139 · CERRADA (`done`) · `abrir_adjunto` verificado con Claude y con ChatGPT

> **Cierre (líder, 2026-10-17), por orden del humano («ha funcionado en chatgpt puedes cerrar»):**
> `mcp-bbdd` desplegó `abrir_adjunto` (su F-023) y el humano lo probó por el MCP: con Claude
> descargó un PDF y con ChatGPT también funcionó (H13). Se desbloquea R10 y F-139 pasa a `done`.
> Resumen en `progress/history.md`. La propuesta del 500 (D6) ya está en `sigrid-api` como su
> F-010 (`spec_ready` desde el 16-10, la aprueba el humano allí): aquí no queda nada.

### Antes: BLOQUEADA (R10) tras el APROBADO del reviewer (2026-10-16)

> **Estado (líder, 2026-10-16):** reviewer APROBADO en la pasada 2 (`progress/review_F-139.md`;
> init.sh exit 0, 8080 passed). T7 hecho: F-139 en `blocked` con el motivo de R10 («la
> herramienta vive en `mcp-bbdd`: pliego H1-H13 en `azure-apps/datamart_seg_anual.md`»). El
> pliego ya se entregó a la sesión de `mcp-bbdd` el 15-10, que no lo arranca hasta que el humano
> le conceda por escrito una excepción a su límite de microservicio (salida a `sigrid-api`).
> **Fusionada en main el 16-10 (`ff80438`, dev `2627cd4`; push hecho por el humano).** Diccionario
> **v53 publicado** en Azure el 16-10 07:31 UTC (226 objetos, 1.864 columnas, 25 reglas, hash
> `76cebe4959a2`; `check-diccionario` OK) y MCP reiniciado (`ca-mcp-bbdd-dev--0000018`): el
> conector sirve la v53. La excepción de `mcp-bbdd` ya está concedida (F-023 allí, en curso).
> Tope técnico de 64 MB confirmado por el humano el 16-10: contrato cambiado en `azure-apps` (`fe46ff7`).
> La propuesta del 500 de `sigrid-api` (D6) sigue sin entregar: espera decisión del humano.

### Registro de la implementación (2026-10-15)

> **Decisión del humano (2026-10-15): opción A.** `openpyxl` sigue prohibida en R7 con UNA
> excepción nominal, `etl_sigrid/application/steps/load_excel_aux_step.py` (F-004), y un test de
> control que falla si la excepción sobra. Escrita en `requirements.md` R7, `design.md` §3 y
> `tasks.md` T1. El implementer retoma T1-T6. Lo de abajo es el registro de la parada.

- **T1-T5 hechos** (commits `5f847c6`, `408bfb0`, `ea7335f`, `72e5683`, `8d2b3c7`; en
  `azure-apps`, `ec1e38a` sin push). Diccionario v53 en el árbol, SIN publicar. Informe:
  `progress/impl_F-139.md`. Siguiente: reviewer (T6) y, tras el APROBADO, el líder (T7, R10).

### Verificaciones MANUAL (humano), con su comando exacto

- **(a) R8 / T5, el contrato en `azure-apps`** (commit local, sin push):
  `git -C C:\Users\pgris\PycharmProjects\azure-apps log -1 --stat ec1e38a` (1 fichero,
  `datamart_seg_anual.md`, +122 -3) y
  `grep -n "abrir_adjunto" C:\Users\pgris\PycharmProjects\azure-apps\datamart_seg_anual.md`
  (4 apariciones).
- **(b) Tras el merge y el despliegue**: `python main.py publicar-diccionario` contra Azure
  (versión 53; es una ESCRITURA, la autoriza el humano) y reiniciar el MCP para que sirva la ficha
  nueva. Hasta entonces el MCP sigue con la v52.
- **(c) T7, del líder**: F-139 a `blocked` con el motivo de R10 («la herramienta vive en
  `mcp-bbdd`: pliego H1-H13 en `azure-apps/datamart_seg_anual.md`»), entregar el pliego H1-H13 a
  `mcp-bbdd` y la propuesta del HTTP 500 (`X-Document-Filename` sin codificar) a `sigrid-api`.

### La parada (antes de la decisión)

> F-139 pasa a `in_progress` (rama `feature/F-139-leer-graficos-asociados`). **No se marca
> `blocked`** en `features.json` porque el líder lo prohibió expresamente en este encargo (R10 es
> suyo); el bloqueo es de hecho y queda escrito aquí. Nada commiteado de T1:
> `tests/test_f139_limite.py` está SIN versionar en el árbol, listo para retomar.

- **El choque.** R7 prohíbe importar `openpyxl` en `etl_sigrid/` y `main.py`, y tasks.md T1 dice
  que R7 debe PASAR en la fase RED. No pasa: `etl_sigrid/application/steps/load_excel_aux_step.py`
  importa `from openpyxl import load_workbook` desde F-004 (2026-08-09) para leer los tres Excels
  auxiliares de Negocio, `openpyxl>=3.1.0` está en `requirements.txt`, y el paso corre en `run-all`
  (`main.py`). La medición de la spec («este repositorio no tiene ni una librería de PDF ni un SDK
  de IA») es cierta, pero `openpyxl` no es ni lo uno ni lo otro y entró igual en la lista.
- **Por qué no se improvisa.** Cumplir R7 tal cual exige quitar `openpyxl` del ETL (código de
  producción fuera de alcance y rompe F-004) o cambiar el requisito aprobado. Las dos son del
  humano.
- **Propuesta (elegir una):**
  - **A (recomendada)**: mantener `openpyxl` en la lista con UNA excepción nominal y motivada,
    `etl_sigrid/application/steps/load_excel_aux_step.py` (F-004: Excels de configuración de
    Negocio, no adjuntos). La guarda sigue cazando `openpyxl` en cualquier otro módulo, y un test
    de control comprueba que la excepción existe de verdad (si el fichero desaparece o deja de
    importarlo, la excepción sobra y el test lo dice).
  - B: quitar `openpyxl` de la lista de R7. Más simple, pero deja libre leer un `.xlsx` adjunto
    desde el ETL, que es justo lo que R7 quiere impedir.
- **Fase RED ya medida** (`python -m pytest tests/test_f139_limite.py -p no:cacheprovider -q
  --tb=line`, 2026-10-15): `8 failed, 5 passed in 4.57s`. R1-R6 fallan por la razón esperada
  (p. ej. R5 `assert 52 >= 53`; R6 `el punto de F-090 de ARCHITECTURE.md no dice «F-139»`);
  **R7 falla sin esperarse**: `['etl_sigrid/application/steps/load_excel_aux_step.py: openpyxl']`.
  Pasan R2 (no nombrar `abrir_adjunto`), R7 control y sabotaje, y R9 (dos tests).
- **`bash harness/init.sh` de precondición**: lanzado y DETENIDO a medio pytest al aparecer el
  choque (hasta ahí todo `[OK]`: features.json, BACKLOG, rigor, compileall; ruff 275 avisos de
  deuda previa). No hay resultado verde ni rojo que citar.
- **Para retomar**: con la decisión, el implementer ajusta R7 (y la spec, si es A o B), commitea
  T1 y sigue con T2-T5 sin más cambios: el resto de la spec no depende de esto.

## 2026-10-15 · F-139 · SPEC REHECHA y APROBADA por el humano (`spec_ready`; D1 y D2 cerradas)

> Rama `feature/F-139-leer-graficos-asociados` (lleva `main` con F-141 y F-142). Spec en
> `specs/F-139-leer-graficos-asociados/`; mediciones en `progress/spec_F-139.md` (§8 las
> nuevas). La primera versión (contraste en `facturas`, `52ac5bf`) queda DESCARTADA. F-139
> pasa a `spec_ready`; siguiente paso: el implementer (T1-T6).

- **Objetivo**: la IA abre el ORIGINAL de un adjunto por `mcp-bbdd` (`abrir_adjunto`, pliego
  H1-H13) y lo interpreta ella. Cerrado por el humano: sin caché (mediana 0,20 s), sin tope con
  aviso > 20 MB (17 ficheros de 199.051, máx. 47 MB), sin conversión (F-142), permiso por tabla
  de origen (la base niega con un `LEFT JOIN` a la tabla de la familia; 305 ofertas sin fila en
  `compras.comparativo_ofertas`), el 500 de nombres no ASCII (5,7 %) como propuesta a
  `sigrid-api` y `filename_columns: ["cod"]` mientras.
- **En este repositorio** (R1-R10): ficha del índice, versión 53, `ARCHITECTURE.md`, guarda de
  imports, test de las cinco tablas de origen y el contrato en `azure-apps/datamart_seg_anual.md`;
  después reviewer y F-139 a `blocked` con el pliego para `mcp-bbdd`.
- **D1 cerrada**: el índice sigue la regla de su tabla de origen («el que tenga acceso a la
  tabla puede acceder a la de los gráficos o su cabecera; si no, no»). **REQUISITO PARA EL
  SPEC-AUTHOR DE F-141**: las filas de `compras.documento_adjuntos` de cada familia (FACTURA →
  `compras.facturas`, CONTRATO → `compras.contratos`, COMPARATIVO → `compras.comparativos`,
  OFERTA → `compras.comparativo_ofertas`, ALBARAN → `compras.albaranes`) solo las ve quien lee
  esa tabla de origen; el cómo (vistas por familia con `security_barrier`/`security_invoker`
  o RLS) lo decide F-141. F-139 no crea vistas.
- **D2 cerrada**: tiene que funcionar con ChatGPT; H13 se verifica también con ChatGPT y, si el
  base64 incrustado no vale, `mcp-bbdd` lo resuelve (p. ej. enlace temporal).
- Nuevo para `mcp-bbdd`: pasará a consumir `sigrid-api` (hoy no lo hace) y a necesitar su clave
  en su vault; riesgo técnico H13 (que el conector entregue un PDF al modelo) lo verifica él.

## 2026-10-15 · F-138 · CERRADA (`done`, APROBADO en pasada 1) · DESPLEGADA el 15-10 (`r20261015-0915`, diccionario v52)

> Orden del humano: «fusiona F-138 en main y despliega». Merge `1d1798d` en `main` (árbol
> idéntico a la rama revisada salvo `features.json`/`BACKLOG.md` con F-140); espejo `0731a22`
> en `dev`.

- **Paso 1**: el job no fija `PG_VETOED_SCHEMAS` ni `PG_RESTRICTED_SCHEMAS`. Imagen
  `r20261015-0915` construida desde `main`; el job apuntado a ella DESPUÉS del paso 2.
- **Paso 2 (humano, 07:20 UTC)**: `02_roles.sql` con `COMMIT`, tres contraseñas «SIN CAMBIOS»;
  `compras_restringida` de `sigrid_dm_etl`; el estándar `lee = f` en `compras_restringida`,
  `contabilidad_restringida`, `raw` y `tesoreria_restringida`; el total ve las tres restringidas
  y no `raw`.
- **Paso 3**: `ingest --full` de `conala` 45.752 filas (65,9 s) y `auxala` 4 (58,6 s; casi todo es
  la firma de origen, ~56-60 s por ingesta).
- **Paso 4**: `build-compras` SUCCESS **556,2 s** (antes ~529-912 s), sub-paso
  `alarmas_liquidatoria` **27,45 s**; `apply-grants` SUCCESS con `verificacion`,
  `verificacion_total` y `acceso_total` = `ok`; `sigrid_dm_restringido_ro` recibe
  `compras_restringida`.
- **Paso 5 (R28-R30)**: `check-raw-recuentos` `auxala` OK; `conala` DERIVA 45.753 frente a
  45.752 (una alarma creada en Sigrid entre la ingesta y la comprobación: sistema vivo).
  Alarmas: completa 45.749, general 45.722. `cierra_contrato`: 8.752 facturas, 4.586 albaranes y
  55 proformas (4.641). `contrato_liquidacion` 19.127 = `compras.contratos`; 5.611 con
  `facturas_terminadas` (81 solo por carta); 722 contratos con 1.167 facturas posteriores;
  5.281 cuya última factura cierra. TODO EXACTO frente a la spec. Estándar sin USAGE en
  `compras_restringida`, total con él. FR26/10035: LIQUIDATORIA, cierra, 2026-09-29 07:38:06.
- **Paso 6**: diccionario **v52** (226 objetos, 1.864 columnas, 25 reglas, hash `886140d227ac`);
  `check-diccionario` y `check-declarados` OK (226/226); `check-unicidad` sale con 1 por los 5
  objetos grandes de siempre NO COMPROBADOS por el timeout de 30 s; los cuatro de F-138 con clave,
  OK, 0 rotas.
- **Paso 7**: MCP reiniciado (`ca-mcp-bbdd-dev--0000017`). Por el conector (perfil total):
  FR26/10035 → LIQUIDATORIA desde el 29/09/2026 7:38:06. `compras_restringida` →
  `OBJETO_NO_PERMITIDO`: **PENDIENTE de `mcp-bbdd`** (añadirla a `servidor.esquemas_permitidos`
  y desplegar; contrato en `azure-apps` `0f45bbb`). Tras eso, R31 por chat con la cuenta total y
  la negativa con la estándar.
- **Paso 7 HECHO (15-10, ~12:45 UTC)**: `mcp-bbdd` desplegó `compras_restringida` en su lista blanca (revisión `ca-mcp-bbdd-dev--0000018`, imagen `r20261015-1438`, creada DESPUÉS de publicar la v52: no hace falta reiniciar ni republicar). Por el conector (perfil total): 45.749 en la restringida y 45.722 en la general; `describir_tabla` sirve la ficha v52 con `R-COMPRAS-RESTRINGIDA`. NEGATIVA con la cuenta estándar HECHA por el humano el 15-10 («está todo ok»): `compras_restringida` → PERMISO_DENEGADO. Solo queda el paso 8.
- **Paso 8 (líder, 16-10)**: `python main.py timings` de la primera nocturna con la imagen nueva
  (`ingest_raw.conala`, `ingest_raw.auxala` y el sub-paso).

### Historia de la feature (antes del despliegue)

- Review pasada 1: **APROBADO** sin cambios requeridos (`progress/review_F-138.md`). El reviewer
  repitió `init.sh` (exit 0, 8.065 passed, cobertura 100 %) y el SQL en PostgreSQL 16 desechable
  con tres `LC_CTYPE`: 0 divergencias en 4.003 textos entre la regla SQL y el oráculo. Cuatro
  observaciones no bloqueantes (la 2, guarda de restricción solo para 33/35, candidata a feature).
- Historia de la implementación, abajo.

- Tarea en curso: ver `specs/F-138-facturas-liquidatorias/tasks.md` (las `[x]` son las hechas).
- `init.sh` de arranque (18:41 UTC): ROJO, pero CAUSADO POR ESTA SESIÓN: la suite tardó 1 h 29 min
  hasta el 37 % y a mitad se añadieron `conala`/`auxala` a `tables_sigrid.yaml` (T2) sin ficha
  todavía; `test_f024_cli[run-all]` cayó por «raw.auxala / raw.conala publicados y SIN ficha». Los
  2.924 tests anteriores, en verde. La sesión se reinició a mitad; se retomó sobre el árbol dejado.
- Desviación anotada: el censo 74 también lo fijan `test_f066_ingesta_raw.py` y
  `test_f074_ingesta_censo.py` (`TOTAL_TABLAS`), que la spec no lista; se suben a 76 en T3.
- T9 (diccionario v52): recuentos del árbol tras F-138, **226 objetos, 1864 columnas, 109 de
  consumo** (9 fichas nuevas: `raw.conala`, `raw.auxala`, las dos `documento_alarmas`, la marca,
  los dos objetos de contratos y las dos funciones).
- T1-T13 hechas, un commit por tarea; `azure-apps` commit local `0f45bbb` (sin push). Informe:
  `progress/impl_F-138.md`. Mutación muestreada (20 de 37): 17 muertos, 3 supervivientes
  EQUIVALENTES analizados (`progress/mutacion_F-138.md`). `init.sh` en verde (8.065 passed,
  cobertura 100 % de 66 líneas). Siguiente: reviewer.
- **PENDIENTE MANUAL, solo tras el APROBADO del reviewer y el merge a `main`, EN ESTE ORDEN**
  (design § Despliegue; nada de esto se ha ejecutado):
  1. (líder, solo lectura) el job no fija `PG_VETOED_SCHEMAS` ni `PG_RESTRICTED_SCHEMAS`:
     `az containerapp job show` (solo nombres de variables). Imagen con tag fechado
     `rYYYYMMDD-HHmm` y job apuntado a ella (comprobar el tag del job, no solo el ACR).
  2. (HUMANO, administrador) `psql -X -v ON_ERROR_STOP=1 -f infra/sql/02_roles.sql $dsn` ANTES
     de cualquier build: crea `compras_restringida` con dueño `sigrid_dm_etl`. Comprobar al final:
     estándar `lee = f` en las cuatro filas; total `compras_restringida = t`.
  3. `python main.py ingest --table conala --full` y `python main.py ingest --table auxala --full`.
  4. `python main.py build-compras` (anotar duración del sub-paso `alarmas_liquidatoria`) y
     `python main.py apply-grants` (`verificacion`, `verificacion_total`, `acceso_total` = ok).
  5. `python main.py check-raw-recuentos` (OK en `conala` y `auxala`) y los recuentos de R28-R29
     por SQL de solo lectura (completa ~45.750, general ~45.720, ~8.750 facturas y ~4.640
     albaranes/proformas con `cierra_contrato`, `contrato_liquidacion` = filas de
     `compras.contratos`; 5.611 terminados ±2 %, 722 contratos con 1.167 posteriores, 5.281).
  6. (autoriza el humano) `python main.py publicar-diccionario` (v52) y `python main.py
     check-diccionario`, `python main.py check-declarados`, `python main.py check-unicidad`.
  7. Pedir a `mcp-bbdd` que añada `compras_restringida` a su lista blanca común y reinicie
     (cachea el diccionario). Preguntas de R31 con la cuenta total (incluida «¿la FR26/10035 es
     liquidatoria y desde cuándo?» → 29/09/2026 7:38:06) y la negativa con la estándar
     (`compras_restringida` → PERMISO_DENEGADO).
  8. Primera nocturna: `python main.py timings` (segundos de `ingest_raw.conala`,
     `ingest_raw.auxala` y del sub-paso).

## 2026-10-14 · F-138 · SPEC ACTUALIZADA con las decisiones del humano (D1-D9 cerradas)

- Spec en `specs/F-138-facturas-liquidatorias/` (R1-R32, 17 tareas), rama
  `feature/F-138-facturas-liquidatorias`; mediciones en `progress/spec_F-138.md` (§ 8-10).
- D1: la marca sirve para (a) saber si se han terminado las facturas del contrato, (b) el IVA, que
  ya no se difiere, y (c) avisar de facturas llegadas después: `compras.contrato_liquidacion` (una
  fila por contrato) y `compras.facturas_tras_liquidacion`. D4: «CARTA LIQUIDACIÓN» es clase propia
  que cierra (99 facturas). D3: `conala` con todas las familias menos empleados (43), lista explícita.
- D9 (cerrada): las alarmas de recursos (33) y partes (35) solo para el perfil total: esquema nuevo
  `compras_restringida` (patrón F-135/F-037: vetado al estándar, del autorizado, `02_roles.sql`
  ANTES del build, `R-COMPRAS-RESTRINGIDA`, y `mcp-bbdd` debe añadirlo a su lista blanca). La
  familia 25 queda en la general: sus 88 efectos con alarma son todos de la cartera general.

## 2026-10-14 · Backlog reordenado por orden del humano · BACKLOG.md con una tabla por estado

- **Nuevas**: **F-138** (facturas liquidatorias, correo de Elena Díaz del 14-10; la marca es una
  alarma de texto libre en `conala`, medida en Sigrid: 14.248 alarmas «LIQUIDA», 8.811 en facturas;
  `conala` y `auxala` no se ingieren) con **prioridad 1**, y **F-139** (leer el contenido de los
  gráficos asociados de facturas, ofertas y contratos; lo que F-090 dejó fuera; la spec decide
  primero si vive en este ETL) con **prioridad 2**.
- **F-128 ampliada** a toda la cabecera de `dcf` y de `dca` (albaranes, PROFORMAS y notas, con
  `dcarec`), con **prioridad 3** (el humano: «f128, y sí vale la 3», «también debe incluir los
  albaranes», «también proformas»). **F-138 ampliada** a albaranes y proformas («vamos con la f138,
  también para albaranes y proformas, lanza spec»).
- **`main` estaba en ROJO desde las 11:19** por un test de F-136 (R30) que contaba las menciones de
  `pg-password-total` en `azure-apps/mcp_bbdd.md`: su F-008 lo nombra tres veces, legítimamente (es
  su Key Vault). Con el visto bueno del humano, el test pasa a vigilar lo que sí sería copiar el
  contrato: ninguna línea con `GRANT` y `mcp_sigrid_dm_total`, ni `SET ROLE` ni «máximo 2».
- **El resto de abiertas, renumeradas de la 4 a la 71** en su orden anterior (empates por id).
- **`BACKLOG.md`**: cinco tablas (En curso, Spec lista, Bloqueadas, Backlog y Terminadas).
  `harness/backlog.py` y `tests/test_backlog_md.py` portados a `arnes-base` **1.7.15** (`5e90b27`)
  pieza a pieza, como la 1.7.14: aquí el arnés sigue en la 1.7.7 y el instalador traería siete
  versiones más que no se han pedido.

## 2026-10-14 · F-037 · CERRADA (`done`, APROBADO en pasada 2) · DESPLEGADA el 14-10 por orden del humano («adelante f37»)

- **T16 HECHA (15-10, CIERRE COMPLETO)**: nocturna 00:00-04:32 UTC (4 h 32 min), 123 pasos, 0
  fallos; `build_tesoreria` 115 s; `apply_grants` con los tres `ok`. Negativa repetida por el
  catálogo: `mcp_sigrid_dm_ro` sin USAGE en `tesoreria_restringida`, `contabilidad_restringida`
  ni `raw`; `mcp_sigrid_dm_total` con las dos restringidas y sin `raw`. Cartera 279.100 /
  242.047. F-037 no tiene nada pendiente.

- **T14 HECHA (14-10)**: mcp-bbdd desplegó su F-021 (revisión `--0000017`, imagen
  `r20261014-1342`) con `tesoreria` y `tesoreria_restringida` en la lista blanca común. Verificado
  por el humano contra el servicio: cuenta total → `tesoreria_restringida.efectos` 279.006; cuenta
  estándar → la restringida da `PERMISO_DENEGADO` y `tesoreria.efectos` 241.953. El líder lo
  repitió por el conector (perfil total): 279.006 / 241.953 / 928, diccionario v51. Queda T16 (la
  nocturna del 15-10).

- **DESPLEGADA (líder, 14-10 ~07:40-08:00 UTC)**: merge `e05bad1` en `main` (árbol idéntico a la
  rama revisada; espejo en `dev`). T13: el job no fija `PG_*_SCHEMAS`; imagen `r20261014-0938`
  en el job; `02_roles.sql` (humano): tres contraseñas «SIN CAMBIOS», `COMMIT`, esquemas
  `tesoreria` y `tesoreria_restringida` de `sigrid_dm_etl`, el estándar sin leer `raw`,
  `contabilidad_restringida` ni `tesoreria_restringida`, el total con `tesoreria_restringida = t`.
  `build-tesoreria` **47 s** (R29: dentro de los +1-3 min): 279.006 efectos (= `raw.pag` +
  `raw.cob`), 37.053 restringidos, 241.953 en la general, 928 filas de recuentos;
  `build-compras` 529 s con `compras.vencimientos` vista de 197.326 filas; `apply-grants`
  SUCCESS con `verificacion`, `verificacion_total` y `acceso_total` = `ok`. Privilegios leídos
  con `has_*_privilege`: estándar sin USAGE en `tesoreria_restringida` y con SELECT en
  `tesoreria.efectos` y `compras.vencimientos`; total con SELECT en la restringida. Previsto
  (R30): PAGO 77,0 + 3,9 antiguo (2.362), COBRO 38,1 + 2,2 antiguo (398) M€. T15: v51 publicada
  (217 objetos, 24 reglas, hash `52603a957e8b`); `check-diccionario` y `check-declarados` OK;
  `check-unicidad` sale con 1 por 5 objetos grandes de `mart`/`stg`/`cierre` NO COMPROBADOS por
  el timeout de 30 s (ajenos a F-037; los tres de `tesoreria` y `compras.vencimientos` OK, 0
  rotas). MCP reiniciado (revisión `--0000016`, ya con la F-008 de `mcp-bbdd`).
  `azure-apps` `e50c996` (local, sin remoto).
- **Pendiente para cerrar del todo**: (1) `mcp-bbdd` añade `tesoreria` y
  `tesoreria_restringida` a su lista blanca común (hoy el MCP da `OBJETO_NO_PERMITIDO`; su
  sesión no estaba abierta para avisarla); (2) T14 por chat con una cuenta total y una
  estándar; (3) T16: la nocturna del 15-10 con los tres `ok` y la negativa repetida.

- **Review pasada 2 (14-10): APROBADO** (`progress/review_F-037.md`): el delta desde la pasada 1
  solo toca `progress/`; campaña de mutación VÁLIDA (45/45 muertos, 0 supervivientes, SHA
  `b475edb`, 2 workers, 7.428 s); `init.sh` en verde sobre `1d1b9f6` (7.826 passed, cobertura
  100 % de 136). Siguiente: con la orden del humano, merge a `main` (espejo en `dev`) y
  despliegue según «Verificaciones MANUAL» de abajo (T13-T16); avisar a `mcp-bbdd` de que su
  lista blanca común debe admitir `tesoreria` y `tesoreria_restringida`.

- Rama `feature/F-037-tesoreria`; `bash harness/init.sh` en verde al empezar (7.587 passed,
  30 min). Tarea en curso y desviaciones: aquí; informe final en `progress/impl_F-037.md`.
- T1-T8 hechas (un commit por tarea). T9 (diccionario v51): recuentos del árbol tras F-037,
  **217 objetos, 1795 columnas, 104 de consumo** (5 fichas nuevas en `tesoreria` y
  `tesoreria_restringida`; `compras.vencimientos` pasa a vista).
- Desviaciones: ver `progress/impl_F-037.md` § Decisiones.
- T10-T12 y T17 hechas: docs (azure-apps commit local `a781704`, sin push), mutación 45/45
  muertos (campaña paralela NO VÁLIDA por expirar la base de cierre; los 45 reverificados en
  serie), contraste de solo lectura en Azure conforme con la spec, `init.sh` verde (7.826
  passed, cobertura 100 % de 136 líneas). **Pendiente MANUAL**: T13-T16, con sus comandos
  abajo.
- **Review pasada 1 (14-10): CHANGES_REQUESTED solo por evidencia** (`progress/review_F-037.md`).
  Ciclo de corrección: (1) repetir la campaña de mutación con `--workers 2` hasta un informe
  VÁLIDO, sin tocar código; (2) esta lista de MANUAL con su comando exacto. Resultado en
  `progress/impl_F-037.md` § Evidencias.

### F-037 · Verificaciones MANUAL, con su comando exacto (tras el APROBADO y el merge)

Variables de PowerShell que usan todos los pasos (nombres de recurso, ya en el runbook):
`$rgJ = "rg-datamart-seg-dev"; $job = "caj-datamart-seg-dev"`. Los `psql` llevan las opciones
DELANTE y la cadena al final (incidencia del 12-10); la contraseña la pide `psql`, nunca en la
línea de órdenes. `<host>` es el servidor compartido; `<admin>`, su administrador.

**T13 · Despliegue, design §7, EN ESTE ORDEN** (humano; R29):

1. El job no fija las listas de esquemas (solo NOMBRES de variables):
   `az containerapp job show -g $rgJ -n $job --query "properties.template.containers[0].env[].name" -o tsv`
   → no aparece ninguna de `PG_CONSUMPTION_SCHEMAS`, `PG_VETOED_SCHEMAS`,
   `PG_RESTRICTED_SCHEMAS`. Si alguna sale, se cambia allí antes de seguir.
2. Imagen con tag fechado desde `main` y job apuntado a ella:
   `powershell -NoProfile -File infra/70_build_image.ps1` →
   `powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag rAAAAMMDD-hhmm publicado>` →
   `az containerapp job show -g $rgJ -n $job --query "properties.template.containers[0].image" -o tsv`
   (= ese tag).
3. Roles como administrador (con `APP_PWD`/`MCP_PWD` en el entorno, runbook §4):
   `psql -X -v ON_ERROR_STOP=1 -f infra/sql/02_roles.sql "host=<host> dbname=sigrid_dm user=<admin> sslmode=require"`
   → `COMMIT`, los esquemas `tesoreria` y `tesoreria_restringida` en las comprobaciones finales.
4. Desde el puesto, en este orden y anotando la duración del primero (R29: +1-3 min estimados):
   `python main.py build-tesoreria` → `python main.py build-compras` → `python main.py apply-grants`
   (SUCCESS y `verificacion = ok`).

**T14 · Pruebas** (humano, tras T13; resultados a `progress/impl_F-037.md`):

1. Negativa, login estándar real (`psql -X "host=<host> dbname=sigrid_dm user=mcp_sigrid_dm_ro sslmode=require"`):
   `SELECT 1 FROM tesoreria_restringida.efectos LIMIT 1;` → «permission denied for schema
   tesoreria_restringida».
   `SELECT count(*) FROM tesoreria.efectos WHERE naturaleza_pago_id IS NOT NULL;` → **0**.
2. Positiva, login total (`... user=mcp_sigrid_dm_total ...`):
   `SELECT count(*), count(*) FILTER (WHERE restringido) FROM tesoreria_restringida.efectos;`
   → total = `raw.pag` + `raw.cob` del mismo momento, que se lee con el administrador (el total
   tiene `raw` vetado): `SELECT (SELECT count(*) FROM raw.pag) + (SELECT count(*) FROM raw.cob);`
   (T12: 256.952 + 21.914 = 278.866; restringidos 37.053).
3. R16, con el estándar: `SELECT count(*) FROM compras.vencimientos;` → el de antes del despliegue
   (197.190 el 13-10, ± la variación diaria).
4. R30, contraste de solo lectura (design §8 bis):
   `SELECT sentido, previsto_antiguo, count(*), round(sum(importe)/1e6, 1) AS meur FROM tesoreria.efectos WHERE estado_tesoreria = 'PREVISTO' GROUP BY 1, 2 ORDER BY 1, 2;`
   → PAGO 80,1 M€ en total (antiguo 2.361 / 3,9 M€); COBRO 40,2 M€ (antiguo 398 / 2,2 M€).
   `SELECT left(codigo_cuenta, 2) AS grupo, round(sum(importe_saldo)/1e6, 1) AS meur FROM contabilidad.mayor WHERE left(codigo_cuenta, 2) IN ('40', '41', '43') GROUP BY 1 ORDER BY 1;`
   → 40+41 ≈ −78,8 M€; 43 ≈ +47,5 M€ (± la variación diaria; la diferencia la explica la ficha).

**T15 · Diccionario y MCP** (líder, tras T13), desde el puesto:
`python main.py publicar-diccionario` (v51) → `python main.py check-diccionario` →
`python main.py check-declarados` → `python main.py check-unicidad`, los cuatro en verde;
reiniciar el MCP (`ca-mcp-bbdd-dev`) y comprobar que `contexto_bbdd` sirve la v51; avisar al
humano de que `mcp-bbdd` debe añadir `tesoreria` a su lista blanca (`config.yaml`).

**T16 · Al día siguiente, sin ejecutar nada a mano** (humano):
`az containerapp job execution list -g $rgJ -n $job -o table` (la nocturna en Succeeded) y,
con cualquier login que lea `_meta`:
`SELECT started_at, status, metadata->>'verificacion' AS verificacion FROM _meta.etl_runs WHERE step = 'apply_grants' ORDER BY started_at DESC LIMIT 3;`
→ SUCCESS y `ok`; y se repite la negativa de T14.1 con `mcp_sigrid_dm_ro` (mismo comando, mismo
resultado: «permission denied» y 0).

## 2026-10-13 · F-037 (fase 1, cartera de cobros y pagos) · SPEC APROBADA (`spec_ready`) · implementer lanzado

> Rama `feature/F-037-tesoreria` desde `main` (`41b40f7`). Spec en `specs/F-037-tesoreria/`;
> mediciones de solo lectura en Azure e informe en `progress/spec_F-037.md`.

- Esquema `tesoreria` (general) + `tesoreria_restringida` (completa): una fila por efecto de
  `raw.pag` y `raw.cob` con sentido, tercero, importe, vencimiento, fecha real, medio de pago,
  estado PREVISTO/REALIZADO/BAJA. `compras.vencimientos` pasa a ser vista de la general.
- Pagos de personal (decisión del humano): `natide <> 0` (NOMINAS/EMBARGO/CUOTAS) coincide
  exactamente con cuenta 465/475/466, tercero empleado y documento de nómina: 37.053 pagos,
  0 cobros. El estándar solo ve recuentos.
- **13-10, respuesta del humano**: D1-D3 y D5-D10 APROBADAS con la opción A («lo demas ok»).
  **Abiertas**: D4 remedida (la obra del contrato añade 6 efectos: se recomienda solo el
  centro) y **D11 nueva** (columna `previsto_antiguo`, más de 2 años vencido sin puntear:
  3,9 M€ de pagos que la contabilidad no sostiene en 223 cuentas). Contraste con la
  contabilidad explicado en design §8 bis y `spec_F-037.md` §6. Fuera del repositorio: la
  lista blanca de `mcp-bbdd` debe admitir `tesoreria`.
- **13-10, «si» del humano a D4-A y D11-A**: todas las decisiones cerradas; F-037 `spec_ready`
  y se lanza el implementer en la rama.

## 2026-10-13 · F-136 · CERRADA (`done`, APROBADO en pasada 2) · orden del humano «vamos con la prueba»: merge y despliegue; la rotación y el alta (runbook §12) son MANUAL

- **DESPLEGADA el 13-10** (líder): merge `9ee509c` en `main` (espejo en `dev`); imagen
  `r20261013-0937`, el job la lleva (`az containerapp job show`); diccionario **v50** publicado
  (212 objetos, 1.699 columnas, 22 reglas, hash `41027816f442`), `check-diccionario` OK, MCP
  reiniciado (`ca-mcp-bbdd-dev--0000014`) y `contexto_bbdd` sirve la v50 con la regla nueva.
  `azure-apps` `8a73342` (sin push).
- **ROTACIÓN DESCARTADA por el humano** (13-10: «no voy a rotar ahora ni nunca. ignora la
  rotacion»): las contraseñas de `sigrid_dm_app` y `mcp_sigrid_dm_ro` expuestas el 12-10 siguen
  vigentes por decisión suya. P2-P3 del estándar, P6-P9, P12 y D12 no se ejecutan.
- **ALTA DEL TOTAL Y PRUEBAS, 13-10 ~08:45 UTC, TODO EN VERDE** (humano, solo el total):
  `pg-password-total` creado en `kv-mcp-bbdd-dev` (64 caracteres, sin mostrarlo);
  `02_roles.sql` → «SIN CAMBIOS» en `sigrid_dm_app` y `mcp_sigrid_dm_ro`, «fijada» en el total,
  `COMMIT`; cinco roles sin `rolsuper`; el total en los dos grupos con `hereda = t`,
  `set_role = f`; `raw = f`, `contabilidad_restringida = t`, `contabilidad = t`, `conecta = t`;
  0 privilegios propios; el estándar sigue sin leer `raw` ni `contabilidad_restringida`.
  **Negativa** con el login total real: `permission denied for schema raw` en apu, pag, asi,
  rac, hmores, con y apa; `permission denied for schema contabilidad` en el `CREATE TABLE`.
  **Positiva**: `contabilidad_restringida.mayor` 2.176.274 (= `raw.apu` de la nocturna del
  13-10), `contabilidad.mayor` 2.120.755 (55.519 restringidos, como el 12-10).
  **P11** (líder): `apply-grants` SUCCESS, 46 sentencias, `verificacion`,
  `verificacion_total` y `acceso_total` = `ok`; veto de `raw` al total aplicado.
- **R29 HECHA (líder, 14-10 07:27 UTC, solo lectura)**: nocturna del 14-10 con 122 pasos
  SUCCESS (00:00-04:33 UTC); `apply_grants` SUCCESS a las 04:33 con `verificacion`,
  `verificacion_total` y `acceso_total` = `ok`, sin nada a mano. F-136 cerrada del todo.
  `mcp-bbdd` ya tiene su F-008 aprobada y el secreto `mcp-perfil-total-oids` (3 oid) creado el
  13-10 por orden del humano; su despliegue y pruebas son de esa sesión.
- **13-10, decisiones del humano**: D10 de F-135 (restringir el coste por persona de
  `personal`) «de momento no»: no se pregunta a Juan ni se abre feature. Los dos arreglos de
  infra que la review de F-136 dejó fuera pasan a **F-137** (pending, prioridad 9).

> Spec aprobada el 2026-10-13 con D1-D14 recomendadas; ampliación del mismo día: D13 pasa a
> «diccionario v50» (`R-CONTABILIDAD-RESTRINGIDA` reescrita, avisos en las fichas). Informe
> final en `progress/impl_F-136.md`. Nada se ejecuta contra Azure: rotación y alta son MANUAL.

- **T1-T13 hechas** (`init.sh` en verde: 7.582 passed; cobertura de líneas cambiadas 100 %;
  mutación 15/15 muertos). Informe: `progress/impl_F-136.md`. azure-apps `234fe9a` (sin push).
- **Pendiente MANUAL del humano**: T14 despliegue (+ publicar diccionario v50), T15 rotación y
  alta (runbook §12 P0-P11), T16 job y R29, T17 copias muertas (D12). Detalle en el informe §5.
- Desviación menor (T3): además del `_settings` de `test_f135_grants.py`, los
  settings falsos de `test_f005_grants.py` y `test_f068_exclusion_lectura_mcp.py` ganan
  `total_role=""` y `total_vetoed_schema_list=[]` (sin cambiar aserciones): el paso lee
  esos campos y un `SimpleNamespace` sin ellos da `AttributeError`.

## 2026-10-12 · F-136 · SPEC ESCRITA (spec-author), pendiente de aprobación del humano

> Rama `feature/F-136-usuario-mcp-total`. Spec en `specs/F-136-usuario-mcp-total/`, informe y
> mediciones (solo lectura en Azure) en `progress/spec_F-136.md`.

- Login `mcp_sigrid_dm_total` (miembro del estándar y del autorizado, `raw` vetado), verificado
  cada noche por `apply_grants`; `02_roles.sql` con `\getenv` y contraseñas opcionales; runbook
  §12 con la rotación + alta en una sola sesión (vault primero, nunca un valor en pantalla).
- Hallazgo: `infra/15_provision_db.ps1` y el runbook llaman a `psql` con la cadena de conexión
  DELANTE (el mismo fallo de la incidencia); R20 lo corrige y lo fija con un test.
- **Decisiones abiertas para el humano: D1-D14** (design §8; resumen en `spec_F-136.md` §3).
  Sobre todo D6 (`\getenv`), D7 (contraseñas opcionales), D10 (orden: imagen → rotación de día
  → nocturna → F-008) y D12 (borrar `.env.azure.bak` y las copias de `kv-albaranes-rs9k2`).

## 2026-10-12 · F-135 · CERRADA DEL TODO el 13-10 (T18 en verde; Power BI pasa a F-087) · DESPLEGADA el 12-10 (`r20261012-1945`, diccionario v49)

> Merge en `main` `adec1c8` (y espejo en `dev`). Orden del humano: «despliega ya». El
> paso 1 de la MANUAL (que ningún informe de Power BI lea `raw`) NO se comprobó: el humano
> ordenó desplegar sin esa respuesta. Si algún informe lo lee, dará «permission denied».

- **Imagen y job**: `r20261012-1945` desde `main`; el job la lleva (`az containerapp job show`).
- **Línea base «antes»** (18:00 UTC, solo lectura): `contabilidad.mayor` 2.176.231 apuntes,
  debe 11.791.680.576,62, haber 11.791.680.586,62, saldo -3.108.795,83; `saldos_cuenta_mes`
  401.672 con las mismas sumas; `plan_cuentas` 79.048; `raw.apu` 2.176.231. Base 37,54 GB.
- **`build-contabilidad`** SUCCESS en **566,7 s** (antes ~590 s): completo 306 s, general
  177 s. Filas: plan 79.048, mayor 2.176.231, saldos 401.672 (restringida); plan 79.048,
  mayor 2.120.712, saldos 389.862, `apuntes_restringidos_mes` 1.283 (general). Base 38,41 GB
  (+0,87 GB). **`apply-grants`** SUCCESS, `verificacion = ok`, aviso esperado: el rol
  autorizado no existe aún.
- **Copia completa = antes** (paso 7): las cuatro cifras de mayor y saldos y el recuento del
  plan, IDÉNTICOS en `contabilidad_restringida`; 55.519 restringidos; 2.120.712 + 55.519 =
  2.176.231. `apuntes_restringidos_mes` suma 55.519.
- **Prueba negativa por el CATÁLOGO** (no con el login real, que solo tiene el humano):
  `mcp_sigrid_dm_ro` sin USAGE en `raw` ni en `contabilidad_restringida`, 0 tablas legibles
  en ambos; sí lee `contabilidad.mayor` y `apuntes_restringidos_mes`. En el general, 0
  apuntes de las cuentas de personal y 0 saldos de cuentas restringidas; 521 cuentas
  marcadas `restringida`. Por el MCP: 0 apuntes de personal en 0,9 s; `raw` y
  `contabilidad_restringida` los rechaza su lista blanca.
- **Diccionario v49** publicado (212 objetos, 1.699 columnas, 22 reglas, hash `0b3b980fd848`),
  `check-diccionario` OK, MCP reiniciado (`ca-mcp-bbdd-dev--0000014`); `contexto_bbdd` sirve
  la v49 con `R-CONTABILIDAD-RESTRINGIDA`.
- **MANUAL del humano, 12-10 por la noche (pasos 4, 8 y 9), TODO EN VERDE**:
  `infra/sql/02_roles.sql` como administrador → `COMMIT`; 4 roles
  (`sigrid_dm_restringido_ro` sin login), 13 esquemas, 0 filas en las dos consultas de
  privilegios, `lee = f` en `contabilidad_restringida` y `raw`. Contraseñas pasadas con los
  valores EN USO (job: `kv-datamart-seg-dev`; MCP: `kv-mcp-bbdd-dev`, que coincide con la copia
  del datamart). **Negativa** con el login real `mcp_sigrid_dm_ro`: `permission denied for
  schema` en `contabilidad_restringida.mayor`, `raw.apu`, `raw.pag`, `raw.asi`, `raw.rac` y
  `raw.hmores`; `personal_visible = 0`, `mayor_general = 2.120.712`. **Positiva** (administrador
  con `SET ROLE sigrid_dm_restringido_ro`, concedido y revocado en la misma sesión):
  `completo = 2.176.231` (= `raw.apu`), `restringidos = 55.519`.
- **INCIDENCIA (contraseñas expuestas)**: el primer intento de `02_roles.sql` puso las opciones
  de `psql` detrás de la cadena de conexión; en Windows `psql` las ignora y las repite en el
  aviso, y las contraseñas de `sigrid_dm_app` y `mcp_sigrid_dm_ro` quedaron en la terminal y en
  la conversación (NO en el repositorio). El servidor tiene `AllowAzureServices`. **Recomendada
  la rotación** (decisión del humano, propuesta para después de comprobar la nocturna del 13-10):
  `02_roles.sql` con valores nuevos + `kv-datamart-seg-dev` (`pg-sigrid-dm-app`,
  `pg-mcp-sigrid-dm-ro`) + `kv-mcp-bbdd-dev/pg-password` + reiniciar el MCP + credencial de los
  conjuntos de datos de Power BI + `.env` local del humano.
- **CERRADA por el humano el 12-10**, «cierra la feature a expensas de que este la carga
  nocturna»: la única condición abierta era T18 (abajo). Power BI y `raw` (paso 1): **pasa a
  F-087** («f135 bi sale a otra feature», 13-10). D11 resuelta el 12-10: acceso
  total para Juan Romero, Antonio de Vicente y Pablo Gris, el resto el estándar, `raw` siempre
  fuera → **F-136** (este repositorio) y F-008 de `mcp-bbdd`. La rotación de contraseñas pasa a
  F-136. D10 (coste por persona en `personal`) queda como pregunta a Juan, fuera de F-135.
- **T18 HECHA (líder, 13-10, 05:00 UTC, solo lectura)**: la nocturna del 13-10 con la imagen
  nueva, todos los pasos SUCCESS, de 00:00:20 a 04:51:58 UTC (**4 h 52 min**, tope del job
  `replicaTimeout` = **7 h**, no 5 h como decía este punto). `apply_grants` SUCCESS, 43
  sentencias, `verificacion = ok`, `rol_autorizado = sigrid_dm_restringido_ro`, vetados
  `contabilidad_restringida` y `raw`. Catálogo: `mcp_sigrid_dm_ro` con USAGE en `contabilidad`
  y `personal`, SIN USAGE en `raw` ni en `contabilidad_restringida`. `build_contabilidad` 18 min.

### Historia de la feature (antes del cierre)

### 2026-10-11 · F-135 · IMPLEMENTADA (T1-T14), a la espera del reviewer · `in_progress`

> Rama `feature/F-135-restringir-personal-contabilidad`, desde `ffadfb2`. Spec aprobada
> el 2026-10-11 con D1-D12 recomendadas y la precisión del humano (`spec_F-135.md` §9).
> Informe final: `progress/impl_F-135.md`.

- **`init.sh` de arranque**: un solo KO, `test_f006_dataclasses_inmutables` (342 passed
  hasta ahí), y lo provoqué YO: creé `domain/restriccion_personal.py` (con un
  `@dataclass`) mientras la suite corría, después de que el test fijara su lista. Ese
  fichero, relanzado solo, pasa (179 passed). Se relanza `init.sh` entero tras T1.
- **Estado**: T1-T14 hechas, un commit por tarea (+ `azure-apps` `3110470`, sin push).
  `init.sh` VERDE (7.486 passed, cobertura 100 % de 135 líneas); mutación 25/25 muertos,
  0 supervivientes; SQL y permisos probados en un PostgreSQL 16.15 local; T14 contra
  Azure en solo lectura: 55.519 restringidos, 0 CR visibles. Quedan T15-T18 (MANUAL del
  humano, en orden, en `progress/impl_F-135.md` §8) y el review.
- **Aviso**: el contraste T14 (`SELECT` READ ONLY, 206 s) se lanzó a las 02:07 UTC, dentro
  de la ventana nocturna; no escribió nada, pero compitió por CPU con la nocturna.
- **Interpretación (no desviación)**: la precisión del humano pide que la copia completa
  tenga «las mismas columnas» que la `contabilidad` de hoy. Se conservan TODAS las de hoy,
  con el mismo nombre, orden y cálculo; `mayor` añade al final las tres de R5
  (`restringido`, `motivo_restriccion`, `saldo_acumulado_visible`), que la spec aprobada
  pide y que el build general necesita. `plan_cuentas` y `saldos_cuenta_mes` restringidos,
  idénticos a los de hoy.
- **Desviación justificada**: la spec dice `version: 48` del diccionario; F-090 ya
  publicó la 48 el 2026-10-10, así que F-135 sube a **49**. Recuentos del diccionario
  tras F-135: **212 objetos y 1699 columnas descritas** (3 fichas nuevas en
  `contabilidad_restringida` y `contabilidad.apuntes_restringidos_mes`).
- Las fichas del completo NO declaran `claves_alternativas`: las seis aprobadas por el
  humano (F-108) siguen siendo seis; la del plan la vigila `check-unicidad` en el general,
  que tiene los mismos nodos.

### 2026-10-09 · F-135 · SPEC ESCRITA, pendiente de aprobación del humano · `pending`

> Spec-author. Rama `feature/F-135-restringir-personal-contabilidad` (desde `main`
> `75389c5`). Spec en `specs/F-135-restringir-personal-contabilidad/` (requirements 149,
> design 238, tasks 19 tareas); mediciones en `progress/spec_F-135.md` (solo recuentos y
> agregados, medidas en Azure con `filas_solo_lectura` y sin bootstrap: ni un GRANT ni
> un REVOKE). `init.sh` de arranque: pytest VERDE (7.143 passed, 40 min 43 s); su único
> KO fue la puerta de tamaño sobre el `requirements.md` a medio escribir (151 > 150),
> ya corregido.
>
> **AVISO, `init.sh` de cierre (sobre `27cf43e`) en ROJO por causa AJENA a F-135**:
> tamaño OK (149/150, 238/250), pero pytest se para en
> `tests/test_f085_diccionario.py::test_f085_r28_azure_apps` («azure-apps no dice
> "72 tablas"»). Motivo: el commit `fc40216` de `azure-apps` (18:22, **F-090**, desde
> su worktree, sin fusionar) ya escribe «74 tablas», y `main` aún espera 72. No lo he
> tocado (ni `azure-apps` ni el worktree de F-090). Se arregla al fusionar F-090 en
> `main`, o el líder decide antes. Toda rama que salga de `main` hasta entonces lo verá.

- **Lo medido que cambia el problema**: lo restringido (criterio V2) son **55.504
  apuntes (2,55 % del mayor), 8.791 asientos, 25 empresas**. Pero además de
  `contabilidad`, el rol general lee en `raw` **37.048 efectos de pago de nómina de
  1.015 trabajadores, 34.191 con su cuenta bancaria (`raw.pag`)**, 100.502 repartos
  analíticos de esos apuntes (`raw.apa`), `raw.rac`, `raw.con`, `raw.asi` y `raw.hmores`.
  `retenciones` solo toca 8 apuntes (de proveedor); `compras`, `mart`, `cierre`: nada.
- **Propuesta**: contabilidad completa en `contabilidad_restringida` (grupo `NOLOGIN`
  `sigrid_dm_restringido_ro`) y `contabilidad` general filtrada y materializada;
  `raw` fuera entero del rol general; `apply_grants` veta y VERIFICA cada noche.
- **Decisiones abiertas para el humano** (`design.md` §8, con cifras y recomendación):
  D1 criterio (V2 recomendado, +4.258 apuntes sobre el literal de Juan); D2 mecanismo
  (copia física, +0,75 GB y +3-5 min estimados); D3 `raw` fuera entero (ANTES: confirmar
  que ningún informe de Power BI lee `raw`); D4 `retenciones` sin tocar; D5 solo
  recuentos de lo que queda fuera, sin importes; D6 enmascarar los nombres de 521
  cuentas; D7 nombres de esquema y rol; D9 570 solo dentro de los asientos de nómina.
- **Para Juan**: D8 quién es «ese rol» y por qué canal; D10 el coste por persona que ya
  publica `personal` (mismo dato que `raw.reshor`, revocada); D12 si las 62 cuentas 4751
  con nombre de persona son de trabajadores.
- **Acceptance de F-135 ajustado** (criterio 2): añade `raw.con`, `rac` y `pag` (lo
  medido) y deja la excepción de `retenciones` a la D4. `status` sin tocar.
- **Fuera de este repositorio, anotado**: `mcp-bbdd` F-008 (rol según quién pregunta) y
  F-087 (rol propio de Power BI). Hasta entonces el rol autorizado no lo usa ningún cliente.

## 2026-10-10 · F-090 · CERRADA (`done`, APROBADO en pasada 2) · DESPLEGADA el 10-10 (`r20261010-1309`)

> **DESPLEGADA por el líder el 2026-10-10, por orden del humano** («integra, despliega, y si
> puedes haz el ingest y builds»): merge a `main` `1b35f35`, espejo `dev` `7133721`; imagen
> `r20261010-1309`, job comprobado. `ingest --table rcg --full` y `gra` SUCCESS (199.078 filas
> cada una, ~90 s); `build-compras` SUCCESS (487,6 s; `documento_adjuntos` 199.078 filas en
> 11,4 s: el SQL nuevo funcionó a la primera); `apply-grants`; `publicar-diccionario` **v48**
> (208 objetos, 1.624 columnas); `check-diccionario` OK; `check-raw-recuentos` CONFORME (`rcg`
> y `gra` exactas); MCP reiniciado (Healthy). Verificado en Azure (solo lectura): 199.078
> adjuntos de 144.568 documentos; facturas 133.112 PDF; comparativos 1.122 Excel; **1.970
> comparativos con el Excel del concurso** (spec: 1.980); 219 facturas de 2025 sin adjunto.
> Queda: tiempos de la primera nocturna con F-090 (T11, estimado +1-2 min) y la pregunta al
> MCP cuando el conector de claude.ai vuelva.

### Historia de la feature (antes del cierre)

#### 2026-10-09 · F-090 · IMPLEMENTADA, en REVIEW (pasada 1: CHANGES_REQUESTED, corregidos) · `in_progress`

> Spec APROBADA por el humano el 2026-10-09 con D1-D7 según la recomendación
> (`progress/spec_F-090.md` §8). Rama `feature/F-090-documento-adjunto`, hoy en el árbol
> principal (se implementó en el worktree `../datamart-seg-anual-wt-f090`, ya retirado), con
> `main` fusionado (`c7a8a54`: F-132 fase B y F-135).

- **Tareas**: T1-T8 y T12 `[x]` en `specs/F-090-documento-adjunto/tasks.md`; T9-T11 MANUAL.
- **Diccionario del árbol tras F-090: 208 objetos, 1624 columnas, 97 de consumo**
  (versión 48, sin publicar: +`raw.rcg`, +`raw.gra`, +`compras.documento_adjuntos`).
- **Estado**: T1-T7 HECHAS (`8660af3` .. `1c1064a`, + `b939e94`); azure-apps `fc40216`, sin
  push. Informe: `progress/impl_F-090.md` (MANUAL en su §5: `init.sh` en el árbol principal
  por el líder, imagen y job, ingesta `rcg`/`gra`, `build-compras`, diccionario v48, MCP,
  timings).
- **Verificado**: `init.sh` VERDE en el árbol principal sobre `335d671` (7.268 passed, 231
  skipped, cobertura 100 %, 28/28). Mutación VÁLIDA (`335d671`, medida sobre `b88fdbb`):
  8/8 muertos, 0 supervivientes, 4 workers, `--timeout 1800`, 2.427 s
  (`progress/mutacion_F-090.md`).
- **Review pasada 1** (`progress/review_F-090.md`): CHANGES_REQUESTED, cinco cambios de
  documentación y estilo, corregidos (`blob_column: ima` en la receta de `documents/read`,
  evidencias, este fichero, T12, SIM300). Pendiente: pasada 2.
- **Desviaciones respecto a la spec** (justificadas en `progress/impl_F-090.md` §2):
  - Diccionario **versión 48**, no 47: `main` ya usó la 47 (F-132 fase B).
  - Las fichas van en el commit de su objeto (raw en T2, el índice en T4), con `gra` en el
    punto 3 de `R-SIGRID-CON` y la enmienda del diseño de F-006 (208 objetos): lo exigen
    las puertas de F-006.
  - Además de los tests del censo que citaba la spec, se actualizan los que fijaban
    `TOTAL_TABLAS` (F-066, F-074, F-097) y los que fijaban que `13` era el ÚLTIMO
    sub-paso de compras (F-047, F-073, F-080, F-085, F-132): R10 de F-132 dice «detrás
    de `12`». Comprueban ahora el orden desde `10_necesidades.sql`.

## 2026-10-09 · F-132 · CERRADA (`done`): fases A y B APROBADAS · LAS DOS DESPLEGADAS

> **Fase B DESPLEGADA el 2026-10-09**: el humano construyó la imagen `r20261009-1522`,
> apuntó el job (comprobado por el líder) y lanzó `retirar-foto-estados` (las dos tablas
> ya «no existe»). Queda anotado para quien toque `01_documentos.sql`: su cabecera
> (l. 71-72) aún cita la foto (la fija la huella de `test_f073_sql` r23). El líder: `publicar-diccionario` **v47** (205 objetos, 1.608 columnas),
> `check-diccionario` OK, MCP reiniciado (`--0000014`, Healthy).


> **Cerrada el 2026-10-09.** Resumen en `progress/history.md`. El humano decidió borrar la
> foto ya (D6 acortada a 2 noches, D7 = BORRAR). **MANUAL de la fase B, EN ESTE ORDEN y
> el mismo día, antes de la nocturna** (`progress/impl_F-132_faseB.md` §5): 1) imagen y job
> (humano, comprobar el tag); 2) `python main.py retirar-foto-estados` sin y con
> `--confirmar` (humano); 3) `publicar-diccionario` v47 si la nocturna aún no lo hizo,
> `check-diccionario` (205 objetos) y reiniciar el MCP (líder).

### Historia de la feature (antes del cierre)

#### 2026-10-08/09 · F-132 · FASE A APROBADA (review a la primera) e integrada en `main` · `blocked` hasta el 2026-10-22

> **BLOQUEADA por decisión del humano (2026-10-09)**, motivo: la FASE B (retirar o
> conservar la foto, D7) espera al CONTRASTE de 14 noches, hasta el **2026-10-22**.
> No es un fallo: es una espera con fecha. Al retomarla, el líder lanza
> `python main.py contraste-estados` (solo lectura), pega la salida fechada en
> `progress/contraste_F-132.md` y lleva al humano la decisión D7 con las cifras.
> En la Fase B, además, las observaciones 1 y 3 de `progress/review_F-132.md`
> (comentario de `fn_sigrid_tiempo` en `00_setup.sql`, líneas en blanco en `main.py`).
>
> Fase A: APROBADA (`progress/review_F-132.md`, `init.sh` 7.245 passed); merge a `main`
> `79b2abf`, espejo `dev` `b1c66f2`. **DESPLEGADA el 2026-10-09**: el humano construyó
> la imagen `r20261009-0858`, apuntó el job (comprobado) y lanzó `build-compras`
> (SUCCESS, 483,6 s; `estado_documentos` 0,3 s). El líder: `publicar-diccionario`
> **v46** (207 objetos, 1.623 columnas), `check-diccionario` OK, MCP reiniciado
> (`--0000014`, Healthy). Vista en Azure (solo lectura): PASO 166.938 facturas /
> 18.558 contratos / 19.827 comparativos; ALTA 97 / 549 / 600; FUERA_DE_PROCESO 69 / 2
> / 3. Contratos en EPF con más de 21 días: **785, de ellos 23 enviados desde 2025**.
> Primer contraste (2 noches): 492 cambios, **0 discrepancias** (`progress/contraste_F-132.md`).
> El conector claude.ai del MCP no reconectó en la sesión tras el reinicio (404 del
> lado del conector, el contenedor Healthy): R24 (la pregunta al MCP) queda por hacer.
>
> **Nocturna del 09-10, la primera con F-085**: 00:00:20 → 04:39:34 UTC, **4 h 39 min**,
> igual que la del 08-10 (4 h 40 min). `ingest_raw.rac` 132 s (antes 75 s) y
> `build_compras` 983 s (+~1,5 min): F-085 cuesta ~2,5 min, dentro de la variación.

Solo la Fase A (T1-T15 de `specs/F-132-estado-desde-rac/tasks.md`); la B espera a
D7 del humano tras el contraste (hasta el 2026-10-22). La foto de F-067 sigue
construyéndose igual: ni DROP, ni TRUNCATE, ni DELETE sobre sus dos tablas.

- **Estado**: implementación de la FASE A TERMINADA, pendiente del reviewer. T1-T13 y T15 hechas; T14 es MANUAL del humano (`progress/impl_F-132.md` §6). `init.sh` final sobre `b68c1aa`: VERDE (7.245 passed, 229 skipped, 17 min 32 s; cobertura 100 %, 142/142). Mutación: 20 evaluados, 18 muertos, 2 supervivientes cerrados con test (`progress/mutacion_F-132.md`). `azure-apps` `89f63d5`, sin push. Diccionario v46 sin publicar. `init.sh` de arranque sobre 4d25fcb: VERDE (7.133 passed).
- **Entorno**: `init.sh` de arranque lanzado sobre 4d25fcb en el árbol principal;
  para no ensuciarlo (el barrido de dataclasses de F-006 ve módulos nuevos de
  `domain/` si aparecen con la suite corriendo, como pasó en F-085), el trabajo se
  hace en el worktree `../datamart-seg-anual-wt-f132` (rama temporal
  `trabajo/F-132` desde 4d25fcb) y se lleva a `feature/F-132-estado-desde-rac`
  por fast-forward. Ningún commit va a `dev` ni a `main`.
- **Diccionario del árbol tras F-132: 207 objetos, 1623 columnas, 98 de consumo**
  (la vista pasa de 11 a 15 columnas; versión sin publicar).
- **Desviaciones respecto a la spec** (justificadas):
  - La ficha reescrita de `compras.v_estado_documentos` entra en T3, con su SQL, y
    no en T8: la orden del líder es «ficha en el mismo commit que el objeto». Con
    ella pasan a T3 la retirada de los tests de la vista de F-067
    (`test_f067_sql` r9-r11, que era de T5, y `test_f067_diccionario` r10 y la
    parte de la vista de r11, que eran de T9): describían la vista vieja.
  - La ficha nueva NO declara relación `paso_id` -> `documento_procesos`: el
    validador R5 de F-006 la rechaza (la clave de la vista es `documento_id`);
    el camino se explica en la columna.
  - `contraste-estados` lee con `PostgresClient.filas_solo_lectura` (transacción
    `READ ONLY` + `statement_timeout` con `SET LOCAL`, la vía única del
    repositorio) en vez de abrir una conexión con `read_only = True`: misma
    garantía, la impone el motor. Para `SQL_PASOS` (`= ANY(%s)`) el método gana
    un `params` opcional que solo viaja si se pasa.
  - Cuatro consultas, no tres: `SQL_FOTOS` (las fotos y cuál es la línea base)
    hace falta para R16 y para decir qué noches no tuvieron nada que contrastar.
  - La tabla del informe lleva una columna `grupo` (CAMBIO / NO VISTO) además de
    noche, tipo y clase: DISCREPANCIA existe en los dos grupos.
  - La agregación y el formato del informe viven en el dominio (`contrastar`,
    `formatear_contraste`, `discrepancias`), como `formatear_recuentos`; el
    comando solo lee y convierte filas.
  - T10 corrige además tres textos que la spec no lista y que la premisa o la
    vista vieja dejaban falsos, SOLO en comentarios o docstrings (ni una línea
    ejecutable): el docstring de `compras_reset_sql.py` («la única vista que
    las lee») y el de `reset-compras` en `main.py` («historia que no existe en
    Sigrid»). La cabecera de `01_documentos.sql` («la antigüedad la da la foto
    diaria») se dejó COMO ESTABA: la spec dice que `01` no se toca y su texto
    entero está fijado por huella en `test_f073_sql` r23 (el primer `init.sh`
    tras T11 salió rojo por eso). Queda anotado para quien toque `01`.


## 2026-10-08 · F-132 · SPEC ESCRITA (spec-author), `pending` a la espera de aprobación · la antigüedad del estado desde `rac`

Spec en `specs/F-132-estado-desde-rac/` (requirements 150/150, design 246/250,
21 tareas: Fase A T1-T15, Fase B T16-T21). Mediciones en `progress/spec_F-132.md`
(solo lectura, sesión `read_only` contra Azure). Rama `feature/F-132-estado-desde-rac`
desde `main` 43a50b9. `init.sh` de arranque VERDE (7.133 passed, 50 min).
`acceptance` reescrito (criterios 1-5) porque la medición lo matiza; `status` sin tocar.

**Lo que cambia la ficha**:
- `rac` fecha al segundo el 99,4 % de contratos, facturas y comparativos; los
  1.248 sin pasos están en su estado inicial (fecha = día de alta); 75 cambiaron
  fuera de proceso y no se pueden fechar (se da la cota «después de»).
- **Lo que solo ve la foto es un FLUJO, no ~70 documentos**: en la única noche
  contrastable (07→08-10) 9 de los 230 cambios son pasos DESHECHOS y 3 contratos
  volvieron a PFP sin un paso; 5 contratos se deshicieron y rehicieron el mismo
  día sin que la foto lo viera. 0 DISCREPANCIA. Con historia NETA todo queda
  explicado, pero sin foto el deshacer no se fecha hasta F-105 (`dbo.log`).
- **Corrige el encargo**: la 2.ª observación de la foto es la NOCTURNA del 08-10
  (observado 00:03:01, tomada 03:26:34 UTC); el `build-compras` de las 10:19 no
  escribió nada (sin `raw.con` nueva). La del 09-10 aún no ha corrido.
- 809 contratos EPF, 785 con más de 21 días, pero solo 23 de 2025 en adelante:
  ~760 envíos antiguos sin cerrar (dato para Compras, no error).
- Coste: la vista 0,8 s al consultar y < 1 s de build; la foto < 1 min por noche
  (retirarla ahorra eso y 20 MB). El contraste es un comando a demanda: 0 min de
  nocturna (la del 08-10 duró 4 h 40 min).

**Decisiones abiertas para el humano** (detalle y cifras en `design.md` §8;
recomendación en negrita): **D1** dos fases (A: vista + contraste + textos; B:
retirada) · **D2** historia NETA de `rac` · **D3** comparativos dentro, obras
fuera · **D4** la vista cambia de columnas (fuera las tres de la foto; dentro
`origen_fecha`, `cambio_posterior_a`, código y quién dio el paso) · **D5** fuera
de proceso sin fecha y con cota · **D6** 14 noches (hasta el 2026-10-22) y 0
DISCREPANCIA sin explicar · **D7** (al final del contraste) recomendación previa
**BORRAR** la foto con un comando que lanza el humano; alternativas congelar o
conservarla como detector de deshechos hasta F-105 · **D8** contraste a demanda,
no en la nocturna.

## 2026-10-08 · F-085 · CERRADA (`done`, APROBADO en pasada 2) · quién aprobó qué y cuándo (`rac`) · DESPLEGADA el 08-10 (`r20261008-1204`)

> **DESPLEGADA por el líder el 2026-10-08, por orden del humano** («integra y
> despliega… actualiza diccionario, y reinicia mcp»; T12-T14 hechos en Azure en vez de
> en local, por esa orden): merge a `main` `a9500bb` y espejo en `dev` `66ee564`;
> imagen `r20261008-1204`, job comprobado. `ingest --table rac --full` SUCCESS
> (2.518.253 filas, ~3 min de lectura + 69 s de firma) y `usu` (233; `delO` sin
> problema). `build-compras` SUCCESS (516,7 s; `documento_procesos` 1.010.427 filas en
> 40,2 s; la foto de F-067 NO escribió nada: `raw.con` no era más nueva que la nocturna, R7 de F-067; corregido por F-132) · `build-personal`
> SUCCESS (`usuarios_sigrid` 233) · `apply-grants` · `publicar-diccionario` **v45**
> (207 objetos, 1.619 columnas) · `check-diccionario` OK · MCP reiniciado
> (`--0000014`, Healthy, sirve la v45). **Verificado por el MCP**: la FR26/10025 da los
> 4 pasos de la captura al segundo, con nombre en los cuatro; documentos/pasos/% con
> nombre: FACTURA 166.852/873.674/93,2 · CONTRATO 18.540/69.065/91,1 · COMPARATIVO
> 19.828/63.197/92,8 · OBRA 666/4.491/99,6. **T14**: `build-retenciones` con `rac`
> entera → `retenciones.apuntes_contables` IDÉNTICA (49.675 filas, 34.456 con obra,
> 8.962.209,81 EUR, misma huella md5 fila a fila). `check-raw-recuentos`: `rac` y `usu`
> bien; NO CONFORME solo por deriva diurna de `hmo`, `conact` y `auxban` (+7, +4, +1
> filas desde la nocturna). `azure-apps` `86f6085`. **Queda**: comprobar la nocturna
> del 09-10 (`timings`: +4 a +7 min previstos) y el `git push` del humano.

> Cerrada el 2026-10-08 (`progress/review_F-085.md`, `init.sh` 7.133 passed). Resumen
> en `progress/history.md`. **Rama sin integrar en `main`**: merge y despliegue, por
> orden del humano. **MANUAL pendiente del humano**, en orden: T12-T14 de
> `progress/impl_F-085.md` §6 en el Postgres LOCAL/dev (FR26/10025 con sus 4 pasos y
> nombre; coberturas y 233/210/~204 en `personal.usuarios_sigrid`; retenciones
> idénticas antes y después; `check-raw-recuentos`; tiempos; vigilar `usu.delO`).
> Después, despliegue: imagen y job, nocturna (o build a mano), `publicar-diccionario`
> v45, reiniciar el MCP. Coste: +4 a +7 min sobre una nocturna que ya va 38 min por
> encima de las 4 h. Siguiente en la cola: **F-132** (estado desde `rac`, prioridad 11).

### Implementación (historia)

`status` → `in_progress`. Tareas de `specs/F-085-quien-aprobo-que-y-cuando/tasks.md`:
T1-T11 de código y documentos, T12-T14 MANUAL (humano), T15 informe, T16 init.

**Review pasada 1 (CHANGES_REQUESTED) atendida**: ficha de `raw.rac` sin «con el
mismo filtro», aserción que lo vigila en `test_f085_r25_*` (RED pegado en
`impl_F-085.md` §8), frase de «Evidencias» sobre `SUB_PASOS` corregida (0 mutantes)
y test `r15` con su id (commit `0f7b79f`). `bash harness/init.sh` sobre `0f7b79f`:
**VERDE**, 7.133 passed, 228 skipped (18 min 4 s), cobertura 100 % (74/74), impl 219/220.
Pendiente de la pasada 2.

**Estado**: implementación TERMINADA, pendiente del reviewer. T1-T11, T15 y T16 hechas (`init.sh` final VERDE sobre `1ced67b`: 7.132 passed, cobertura 100 %); T12-T14 son MANUAL del humano (comandos en `progress/impl_F-085.md` §6). Mutación: 20/20 muertos (`progress/mutacion_F-085.md`) (T9, la ficha de `personal.usuarios_sigrid`, entró con su SQL en el commit de T7). T1 hecha (RED: `progress/impl_F-085.md`).

**Incidencias de entorno (no de la spec)**:
- `bash harness/init.sh` de arranque, 1.ª vez: ROJO por
  `test_f006_el_barrido_ve_todos_los_modulos_que_declaran_dataclasses`, causado
  por el propio implementer (creó `domain/documento_procesos.py` mientras la suite
  corría: el barrido de dataclasses lo vio en el fuente sin haberlo importado).
  Ese test pasa aislado (177 passed). Fichero retirado y `init.sh` relanzado sobre
  el árbol limpio.
- La máquina está SATURADA (campañas de mutación y suites de otros proyectos en
  paralelo): la suite va a ~1 % por minuto. Para no ensuciar la verificación de
  arranque, el trabajo se hace en un worktree aparte (rama temporal
  `trabajo/F-085` desde 08f14cb) y se lleva a `feature/F-085-...` por fast-forward
  cuando el `init.sh` de arranque termine. Ningún commit va a `dev` ni a `main`.
- `init.sh` de arranque, 2.ª vez, árbol limpio en 08f14cb: **VERDE**, 6.984 passed
  y 226 skipped en 4.324,88 s (1 h 12 min, máquina cargada).

**Diccionario del árbol tras F-085: 207 objetos, 1619 columnas, 98 de consumo**
(versión 45; sin publicar).

**Desviaciones respecto a la spec** (justificadas):
- La ficha de `raw.usu` entra en T4 y no en T10: sin ella, en cuanto `usu` está en
  `tables_sigrid.yaml` fallan las biyecciones ficha <-> tabla de F-006/F-066.
- `specs/F-006-mcp-azure/design_detalle.md` gana su enmienda de inventario
  (205 -> 207 objetos): lo exige `test_f006_r24_el_diseno_declara_el_recuento_real_de_objetos`.
- La ficha de `compras.documento_procesos` entra con su SQL (T5), no en T8: la puerta
  de cobertura exige ficha o pendiente, y la lista de pendientes no puede crecer.
  Igual con `personal.usuarios_sigrid` en T7.
- `R-SIGRID-CON` (00_global) declara `rac.fec`, `rac.res`, `usu.cod` y `usu.res`: el
  barrido de F-006 deriva de nuestro SQL los campos propios de cada tabla de `raw`.
- SQL de `12`: `encaja_con_anterior` usa `IS NOT DISTINCT FROM` (no `=`) para que
  sea falso y no nulo si un estado viniera nulo, igual que el `==` del dominio;
  `dias_desde_anterior` redondea `EXTRACT(EPOCH ...)::NUMERIC / 86400` (aritmética
  exacta, como el `Decimal` del oráculo); `make_time` con casts a `INT` explícitos.
  Mismo resultado que el design §5 con los datos medidos (`est1`/`est2` nunca nulos).
- T6 toca además `tests/test_f080_pipeline.py` (su lista de ficheros de compras, como
  la de `test_f047_steps.py`) y quita de la docstring del dominio la mención al
  fichero de F-067: `test_f067_r8_veto_*` prohíbe nombrar sus tablas fuera de su lista.
- SQL de `06`: el empleado se resuelve con un CTE `empleados` AGRUPADO por código
  (una fila por código, `COUNT(*) = 1` o la única de la empresa 1) unido por
  `LEFT JOIN`, en vez del `LEFT JOIN LATERAL` del design §6: misma regla y mismo
  «nunca multiplica», pero lee `raw.con` UNA vez y no una por usuario (233
  barridos de una tabla de millones de filas). Índice único `UPPER(login)` (R20) e
  índice por `empleado_id` en `00_setup.sql`.
- T7 toca además `tests/test_f101_cabecera_parte.py` (su lista de sub-pasos de
  personal) y el recuento de `CREATE TABLE IF NOT EXISTS` de `test_f057_r27` (4 -> 5).
- T10 corrige además la ficha de `raw.confir`, que afirmaba que «ninguna tabla de
  Sigrid» guarda el cambio de estado (misma afirmación falsa que R26 corrige en
  `compras`); conserva «cambio de estado», que fija `test_f066_r14_*`.
- NO se tocan (D7, son de F-067 y van con F-132): la ficha de `compras.contratos`
  (l. ~220, «Sigrid no guarda cuando cambio el estado»), las de
  `historial_estados*`/`v_estado_documentos` y la fila de F-067 en azure-apps.
  En `docs/ARCHITECTURE.md` el titular del punto de F-067 lleva solo una nota de
  que su premisa la corrige F-085.
- `tests/test_f067_diccionario.py::test_f067_r27_la_version_sube_a_44` fijaba la
  versión EXACTA (== 44): pasa a `>= 44`, como hacen las demás features.
- azure-apps: commit local `e08a3bb` (solo `datamart_seg_anual.md`), sin push.
- La suite COMPLETA destapó lo que las verificaciones por tarea no veían:
  `test_f073_pipeline` (otra lista de sub-pasos de compras), `test_f108` (lista
  aprobada de claves alternativas: se añade `personal.usuarios_sigrid` `[[login]]`,
  que pide el design §7, y se QUITA `(documento_id, orden)` de `documento_procesos`,
  que no pedía), `test_f006_stg_trampas` (un «22 de 233» en un `nulo_significa`) y
  `test_f006_contexto` (los recuentos del diccionario en este fichero).
  Suite completa sin cobertura tras el ajuste: 7.132 passed, 228 skipped, 18 min 57 s.

## 2026-10-07 · F-085: spec escrita (spec-author) y APROBADA por el humano con D4 cambiada

**Enmienda tras la aprobación (2026-10-07)**: D1-D8 decididas; **D4 cambia**: se ingiere
`usu` sin credenciales (`cla`, `fir`, `feccla`, `diascla`, `sid`, `cerid`; además `dni`
vacío, correo y textos), censo 71 → 72; `compras.documento_procesos` publica login Y
nombre (93,0 % de las filas, casando el login en mayúsculas); DNI y empleado solo en
`personal.usuarios_sigrid`. Spec, `acceptance` y `progress/spec_F-085.md` §8 enmendados.
D7: el líder ficha la feature que saca la antigüedad del estado de `rac`. El `status`
lo cambia el líder.

**Líder (2026-10-07)**: F-085 → `spec_ready`. Fichada **F-132** (antigüedad del
estado desde `rac`, foto de F-067 retirada tras 1-2 semanas de contraste; prioridad
11, detrás de F-085). D5: `dbo.log` en F-105, sin cambiar su prioridad. Siguiente:
implementer de F-085.

Rama `feature/F-085-quien-aprobo-que-y-cuando`. Spec en
`specs/F-085-quien-aprobo-que-y-cuando/` y mediciones en
`progress/spec_F-085.md` (solo lectura: Sigrid por `sigrid-api`, Azure por el
MCP). `status` `spec_ready` desde la aprobación; el `acceptance` se REESCRIBIÓ (ver abajo).

**El hallazgo**: la ventana «Procesos» de la captura de Carmen Calle es `rac`.
Sin filtro tiene 2.517.791 pasos con proceso, estado origen→destino, login,
fecha y hora; la FR26/10025 da exactamente las cuatro filas de la captura. Cubre
facturas 99,94 %, contratos 97,1 %, comparativos 97,0 % y obras 72,2 % (el
resto no ha salido del estado inicial). `dbo.log` deja de hacer falta (ope 5 =
ejecutar proceso, 3 = modificación, 30 = deshacer, 24 = firma digital) y
`confir` DOCVAL (facturas) son peticiones de firma nunca firmadas.

**Propuesta**: quitar el filtro `asiide <> 0` de `raw.rac` (F-095 ya filtra en
SQL) y publicar `compras.documento_procesos`, una fila por paso. Censo sigue en
71 tablas.

**Decisiones que debe validar el humano** (recomendación en design §8): D1
quitar el filtro · D2 solo las cuatro familias · D3 `tex` excluida (hay correos
pegados con datos de terceros) · D4 login, sin nombre · D5 `dbo.log` a F-105 ·
D6 `confir` sin cambios · D7 F-067 no se toca · D8 sin `conpro` ni `rol`.

**Para el líder (F-067, no tocado)**: la premisa «la fecha del cambio de estado
no existe en Sigrid» es FALSA: el último paso de `rac` coincide con `con.est` en
el 99,96 % de facturas y 99,99 % de contratos, con fecha exacta desde 2008. Los
809 contratos en EPF tienen fecha de envío exacta (785 > 21 días). Proponer una
feature para que `v_estado_documentos` salga de `rac`. Detalle:
`progress/spec_F-085.md` §2.

**Aviso de ventana**: la nocturna del 07-10 duró **4 h 37 min 44 s**, ya por
encima de las 4 h de referencia (la ficha decía 19 min de margen). F-085 suma
~3 min de ingesta.

**`acceptance` ajustado**: el criterio 3 («si se ingiere `dbo.log`… 19 min de
margen») contradecía la medición en sus dos premisas; ahora: `rac` sin filtro,
FR26/10025 reproducida, `dbo.log` a F-105.

## 2026-10-07 · ESTADO AL CERRAR LA SESIÓN (leer primero)

**En producción** (imagen del job `r20261007-0850`, desde `main` 540d1ee;
diccionario **v44**, 204 objetos, publicado el 07-10 07:04 UTC; MCP
`ca-mcp-bbdd-dev--0000014` reiniciado; `main` y `dev` subidos a GitHub):
- **F-123** (Estudios = master 0 `MASTER_ESTUDIO`; `ESTUDIO` solo sin master 0).
- **F-113** (categoría CD/CI/CP por el capítulo: raíz por prefijo, intermedio exacto).
- **F-038** Fases 1 y 2 (comparativos, ofertas, cuatro importes sin IVA, ahorro,
  ficticias, objetivo sobre el descompuesto con D4, firmas por escalón).
- **F-067** con F-125 absorbida (foto diaria de estados de contratos y facturas,
  condiciones del contrato, código 2 y documento de necesidades). **La LÍNEA BASE
  de la foto se tomó el 2026-10-07 ~07:02 UTC**: «más de tres semanas enviado» se
  responde de verdad desde el **2026-10-28**.

**Lo primero de la próxima sesión (líder):**
- F-067 T20: comprobar que la nocturna del 08-10 hizo AVANZAR la foto
  (`compras.historial_estados_fotos` con dos noches; tramos cerrados y abiertos) y
  repasar las cifras de T19 (`progress/impl_F-067.md` §6) en solo lectura.

**Pendiente del humano:**
- ~~Reconectar Microsoft 365 y pasar al backlog los correos de Juan~~ HECHO el
  07-10 (sección siguiente). Queda contestar a Juan con la priorización (la pide
  al final de su correo de comparativos) y decirle que la cabecera del DPC ya se
  publica (`compras.necesidades`, F-067).
- Avisar a Juan Romero y Elena Díaz de F-123 (filtrar por `MASTER_INICIAL` da 0 filas;
  la herramienta de Juan hay que regenerarla).
- Escribir a Compras (y a Juan) sobre F-067: qué se responde ya, que la antigüedad del
  estado cuenta desde el 07-10, y preguntar DÓNDE escriben la PENALIZACIÓN del contrato.
- Probar con el MCP las preguntas de comparativos (F-038) y de F-067 (P23-P26).
- Llevar a Negocio la regla del objetivo (D4 de F-038): casa el 29 %; 12.351 líneas
  casarían con una versión posterior y 21.789 de obras sin ABC con otra versión
  (ejemplos en `progress/explore_F-038_ejemplos_objetivo.md`).
- PD/MP y el resto de raíces en OTRO: «se dejan con su esquema, lo veremos más
  adelante» (su coste no entra en el cierre y su venta sí; medido en la sesión).
- `azure-apps`: commits locales sin remoto (`2288386`, `50200a9`, `6a2bbde`,
  `f3dca46` y el de F-067).
- Red del puesto: el 06-10 una red bloqueaba el 5432 hacia Azure con la IP ya en el
  firewall; se arregló cambiando de red (memoria «IP del puesto y firewall»).

**Cola** (prioridad, reordenada el 07-10 con los correos de Juan delante, por
decisión del humano; el resto de abiertas, +8 sin cambiar su orden): F-129 objetivo
contra la oferta de referencia (2) · F-128 importes de cabecera de factura (3) ·
F-127 mayor analítico (4) · F-092 catálogo de productos, ampliada (5) · F-126 cuenta
analítica de cada línea (6) · F-131 cantidades del DPC (7) · F-130 condiciones y
texto de la oferta (8) · F-090 adjuntos, ampliada a comparativos y ofertas (9) ·
F-037 tesorería (10) · F-085 (11) · F-111 spec lista, falta aprobarla (12) · F-121 (13).

## 2026-10-07 · Backlog: los correos de Juan Romero del 06-10

Cuatro correos «Datamart: …» del 06-10 (los de partes, dedicación y portal son de
otros proyectos). Reparto y orden aprobados por el humano el 07-10 («si, esta ok»),
fichados en la rama `chore/backlog-correos-juan-2026-10-06`:
- **F-129** (nueva, crítica): el objetivo del comparativo contra la oferta de
  referencia del propio comparativo (oficina técnica o planificado ABC); es la
  respuesta de Negocio a la regla D4 de F-038 (casa el 29 %). Lleva el aviso de que
  el concurso se hace en Excel (`n_ofertas_reales`/`ahorro_concurso`).
- **F-128** (nueva): importes de cabecera de la factura y `dcfrec`, para cuadrar
  retenciones contra el mayor.
- **F-127** (nueva, crítica): mayor analítico (`apa`) y saldos; deuda del 24-09.
  Ojo con datos personales en las CP.
- **F-092** (ampliada, pasa a sdd): maestro de artículos por empresa, árbol de
  naturalezas y vínculo con la cuenta analítica.
- **F-126** (nueva): cuenta analítica de cada línea de compra y control contra catálogo.
- **F-131** (nueva): cantidades del DPC por línea (la cabecera ya está, F-067).
- **F-130** (nueva): condiciones (`dco`, `dcorec`) y texto de comparativo y oferta.
- **F-090** (ampliada): índice de gráficos asociados de comparativos y ofertas.

Nada medido en Sigrid al fichar: lo mide cada spec.

## 2026-10-07 · F-067 · CERRADA (`done`, APROBADO en pasada 2) · Compras por el MCP (con F-125) · DESPLEGADA el 07-10 (`r20261007-0850`)

> Cerrada el 2026-10-07. Resumen en `progress/history.md`. MANUAL abajo.
>
> **DESPLEGADA por el líder el 2026-10-07, por orden del humano** (la nocturna del
> 07-10 ya había corrido con la imagen anterior, terminada a las 04:38): merge a
> `main` `540d1ee`; imagen `r20261007-0850`, job comprobado; `build-compras` a mano
> SUCCESS (444,8 s; `necesidades` 277 filas; `historial_estados` 185.942: **la
> LÍNEA BASE de la foto se tomó el 2026-10-07 ~07:02 UTC**); `build-descompuestos`
> SUCCESS (151,7 s, vistas con `necesidad_id`); `apply-grants`; `publicar-diccionario`
> **v44** (204 objetos, 1.589 columnas); `check-diccionario` OK (v44); MCP reiniciado
> (`--0000014`, Healthy). Quedan: segunda noche (la foto avanza), las cifras de T19
> en solo lectura, las preguntas al MCP, la carta a Compras y la penalización.

### Antes


Spec en `specs/F-067-compras-seguimiento-mcp/` (requirements 131/150, design
243/250, 23 tareas). Mediciones y porqués en `progress/spec_F-067.md`. Rama
`feature/F-067-compras-seguimiento-mcp`. Hallazgos que cambian la ficha (ya
llevados a su `acceptance` 2, 3, 8 y 12): el albarán enlaza con la necesidad
**directamente** (`dcapro.dncide`/`dncproide`, 32,5 % de las líneas; el «6 %»
de Negocio son las líneas sin contrato, 5,1 %); el código 2 viaja de la
necesidad al albarán (igual en el 99,9 %); `con.tiemod` **no** sirve de proxy de
la antigüedad del estado (la firma no lo mueve en el 85 % de los comparativos) y
es una fecha de Delphi que SQL Server lee con dos días de más; el acceptance 3
ya lo responde `compras.comparativos` de F-038.

**Decisiones abiertas para el humano** (recomendación en negrita; detalle en
`progress/spec_F-067.md` §4):

- **D1** una entrega o dos → **una**, con la foto primero (la historia cuenta
  desde el despliegue); si dos, Fase 1 = foto + contratos.
- **D2** publicar `tiemod` como `fecha_ultima_modificacion` del contrato →
  **sí, con su advertencia, y nunca como antigüedad del estado**.
- **D3** código 2 y necesidad también en líneas de contrato y factura → **sí**.
- **D4** «proveedores por actividad validada» (acceptance 4) a F-055 → **sí**;
  si se aprueba, el líder ajusta el acceptance 4 de F-067 y el de F-055.

**Aviso de herramienta**: `psycopg` directo al Postgres de Azure dio `connection
timeout` (IP pública del puesto, probablemente fuera del firewall); lo de
`raw` se midió en Sigrid y lo de `compras`/`descompuestos` por el MCP. Nada que
bloquee la spec.

### Implementer (2026-10-06) · IMPLEMENTADA, pendiente de REVIEW · D1 una entrega, D2-D4 según recomendación

Precondición: `bash harness/init.sh` en verde al empezar (6795 passed, 227
skipped, 18 min). Tarea en curso y decisiones, abajo; informe final en
`progress/impl_F-067.md`.

- [x] T1 dominio (`domain/historial_estados.py`, 45 tests). Decisión: además
  de lo del design §4, `ResumenFoto`/`resumir_foto` como oráculo de los
  contadores de `historial_estados_fotos` (R8): altas = tramos abiertos en la
  foto − cambios.
- [x] T2 `compras.fn_sigrid_tiempo` (+ ficha). [x] T3 las dos tablas
  persistentes y el `DO` de la foto (+ fichas). [x] T4 `v_estado_documentos`
  (+ ficha). Desviación de orden, justificada: la ficha de cada objeto entra en
  el commit que lo crea (la puerta de cobertura exige ficha o pendiente); T11
  queda para `contratos`, `comparativos` y `00_global.yaml`.

- [x] T5 cinco columnas al final de `compras.contratos` (+ fichas de columna).

- [x] T6 sub-paso `11` (y, en un commit aparte, las listas de
  `test_f073_pipeline`/`test_f080_pipeline`, que se quedaron rojas en T6).
- [x] T7 código 2 y necesidad al final de las tres tablas de líneas (D3) +
  fichas de columna; `HASH_01_DOCUMENTOS` de `test_f073_sql` recalculado (el
  guardián lo pedía: «si cambia es porque lo toca F-067»; estaba rojo desde
  T5). `test_f006_punteros` queda rojo hasta T8: las fichas citan
  `compras.necesidades`.

- [x] T8 `compras.necesidades` (`10_necesidades.sql`) + sub-paso `10` +
  ficha y relaciones de R25 (la de `v_pbi_planif_jo.dncpro_id` es `N:N`: la
  clave de la vista es `(obra_id, partida_id, orden)`, lo exige el validador).

- [x] T9 `necesidad_id` al final de `v_pbi_planif_jo` y
  `v_pbi_master_planif_jo` (subconsulta escalar a `raw.dncpro`). Desviación
  justificada: `test_f120_r18` exigía `factor` como ÚLTIMA columna de esas
  vistas, en contra de R20; se ajusta a «`factor` es la última de las de
  F-120» (D8 protege justo esto: columnas nuevas al final). `git diff main
  --stat -- sql/descompuestos/` = solo `06_views.sql`.

- [x] T10 «código 2» en `descompuestos` (R23) y `tests/test_f067_diccionario.py`
  (R22-R25, R28). Las fichas de `compras` de R22/R24/R25 entraron en T7/T8.

- [x] T11 ficha de `contratos` (R14-R16: ya no dice «no se puede saber»,
  remite a la vista, penalización), `comparativos` (R26), `00_global.yaml`
  v44 con P23 (parcial, F-067) y P24-P26. Ajustados los recuentos que fijan
  `test_f006_reglas` (26 preguntas: 21/3/2) y `test_f038_r24` (`>= 43`).

- [x] T12 `docs/ARCHITECTURE.md`. [x] T13 `azure-apps/datamart_seg_anual.md`,
  commit propio en ese repositorio (rama `master`, sin push).
- [x] T14 mutación. `harness.mutacion` sobre `d088327` (50 mutantes, 4
  workers, `--timeout 1800`: con el suelo de 120 s la línea base no cabía en
  600 s con 4 workers): 44 muertos, 5 supervivientes y 1 timeout, cerrados con
  dos tests nuevos y una simplificación (`d698881`) y re-verificados con el
  mismo generador (45/45 muertos). SQL a mano: 40/40 sobre `cc8113a`.
  Detalle en `progress/mutacion_F-067.md`.
- [x] T15 `bash harness/init.sh` en verde: 6976 passed, cobertura de líneas
  cambiadas 100 % (66/66), impl dentro del tope.

**MANUAL del humano, EN ORDEN (copia de `progress/impl_F-067.md` §6, con su
comando y lo que debe salir)**:

1. **T16** Merge a `main`; imagen y job:
   `powershell -NoProfile -File infra/70_build_image.ps1`;
   `powershell -NoProfile -File infra/85_update_job.ps1 -Tag rYYYYMMDD-HHmm`;
   `az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev
   --query "properties.template.containers[0].image" -o tsv` → el tag nuevo.
2. **T17** Dejar correr la nocturna (00:00 UTC): toma la LÍNEA BASE de la foto
   y publica el diccionario v44. `python main.py status` → `run-all` SUCCESS;
   `python main.py timings --last 1` → `build_compras` < +1 min sobre la noche
   anterior.
3. **T18** (solo lectura) `python main.py check-declarados`, `python main.py
   check-unicidad`, `python main.py check-relaciones` y `python main.py
   check-diccionario` → los cuatro con código 0.
4. **T19** (solo lectura), resultado en este fichero; desviación > 5 %: parar
   y avisar:
   - `SELECT * FROM compras.historial_estados_fotos;` → una fila,
     `es_linea_base` verdadero, `n_documentos` ≈ 185.800.
   - `SELECT count(*), count(codigo_alternativo), count(necesidad_linea_id)
     FROM compras.albaran_lineas;` → ≈ 1.163.000 / 357.000 / 378.000.
   - `SELECT count(*) FROM compras.necesidades;` → ≈ 277.
   - `SELECT count(retencion_garantia_porcentaje), count(forma_pago_id) FROM
     compras.contratos;` → ≈ 6.330 / 19.070.
5. **T20** (solo lectura, segunda noche) `SELECT observado_en, n_cambios,
   n_altas, n_desaparecidos FROM compras.historial_estados_fotos ORDER BY 1;`
   → dos filas; cambios del orden de decenas a cientos (no miles).
6. **T21** Reiniciar el MCP (cachea el diccionario) y hacerle, sin explicarle
   nada, P23-P26 y el caso de Juan → las respuestas usan
   `compras.v_estado_documentos`, `compras.comparativos` y
   `compras.albaran_lineas`; P23 dice que la antigüedad es un mínimo que
   empieza el día del despliegue; `AC26/28510` de MOMOSA muestra
   `codigo_alternativo = 'MOMOSA'` en líneas sin contrato.
7. **T22** Correo a Compras y a Juan Romero: qué se responde ya, que «más de
   tres semanas» es cierto desde el día 21 tras el despliegue, que la
   penalización no es un campo (¿dónde la escriben?) y que «actividad
   validada» no existe en Sigrid (D4, F-055) → correo enviado, anotado aquí.
8. **T23** (solo lectura, a los 21 días) `SELECT count(*), count(*) FILTER
   (WHERE c.fecha_ultima_modificacion >= h.desde - interval '1 day') FROM
   compras.historial_estados h JOIN compras.contratos c ON c.contrato_id =
   h.documento_id WHERE NOT h.es_linea_base;` → resultado aquí; P23 pasa a
   `respondible` en el `00_global.yaml` siguiente.

**Diccionario del árbol tras F-067 (en curso): 204 objetos, 1589 columnas, 96
de consumo.**


## 2026-10-05 · F-038 · CERRADA (`done`): Fase 1 APROBADA y DESPLEGADA; Fase 2 APROBADA y DESPLEGADA (06-10, verificada) · el comparativo de ofertas

> **Cerrada el 2026-10-05.** Fase 2 APROBADA por el reviewer en la pasada 2
> (`progress/review_F-038.md`), con la regla del elemento decidida por el humano
> («primero a y si no b»): casan 24.425 de 84.084 líneas OBJETIVO con %, reproducido
> en Azure. `init.sh` 6.795 passed. Resumen en `progress/history.md`. Queda el
> despliegue de la Fase 2 (MANUAL de abajo).
>
> **Fase 2 DESPLEGADA por el líder el 2026-10-05 a las 23:01 UTC, por orden del
> humano** (opción a): merge a `main` `d8163db`; imagen `r20261006-0054`, job
> comprobado. La nocturna del 06-10 construye las tablas nuevas de `compras` y
> publica el diccionario **v43** ella sola. **PENDIENTE DEL LÍDER tras la nocturna
> (lo pidió el humano)**: comprobar que `build_compras` y `publicar_diccionario`
> salieron SUCCESS (v43), `check-diccionario` OK, REINICIAR EL MCP y la T25 (la
> 0696) y las cifras de D4 en solo lectura.
>
> **HECHO por el líder el 2026-10-06 ~07:20 UTC.** Nocturna del 06-10: `build_compras`
> SUCCESS (02:55-03:07, 3.961.918 filas) y `publicar_diccionario` **v43** (04:21,
> 199 objetos). MCP reiniciado (`--0000014`), sirve la v43. Cifras (MCP, solo
> lectura): casan 24.431 (11.409 con la ABC), no casan 59.588, sin descompuesto 89;
> 66.535 firmas; 11.403 objetivos: lo medido el 05-10 más los datos de un día.
> `check-diccionario` NO se pudo pasar: el puesto no llega al Postgres (timeout,
> IP fuera del firewall); queda para cuando el humano añada la regla.

### Antes


**FASE 1 DESPLEGADA por el líder el 2026-10-05, por orden del humano** (tras la
nocturna del 05-10, terminada a las 04:35 UTC): merge a `main` `dda0dc5`; imagen
`r20261005-0907` y job comprobado; `build-compras` a mano SUCCESS (265,8 s, sub-paso
`comparativos` 29,3 s / 20.380 filas); `apply-grants` SUCCESS; `publicar-diccionario`
**v42** (194 objetos, 1.492 columnas); MCP reiniciado (`--0000014`);
`check-diccionario` OK (v42). **T23** (MCP, solo lectura): 20.380 comparativos,
18.633 con contrato, ahorro 72.731.298 EUR en 6.905, 52 atípicos, 32.898 ofertas
ficticias de 71.306: todo dentro de la previsión. Falta T24 (las cuatro preguntas
al MCP, el humano). La Fase 2 sigue en la rama.

### Implementer · Fase 2 (T11-T19), 2026-10-05 · IMPLEMENTADA, pendiente de REVIEW

Abierta por el humano el 2026-10-05. Rama `feature/F-038-comparativos` desde
`main` `e9c5507`. Informe: `progress/impl_F-038.md` (el de la Fase 1, íntegro,
en `progress/impl_F-038_fase1.md`). T11-T19 con un commit cada una, más uno de
consecuencias en tests de otras features. Ni un SQL contra ninguna base.
`bash harness/init.sh`: ENTORNO LISTO (6786 passed; cobertura 14/14 líneas
cambiadas). Mutación del dominio 13/13 muertos (1 worker; con 4 y 2 la línea
base no cabía en 600 s); SQL manual 25/25. Pendiente: REVIEW de la Fase 2.

**Lo que entra**: `compras.comparativo_lineas`, `comparativo_oferta_lineas` (con
la base del coste objetivo según D4), `comparativo_objetivo`,
`comparativo_firmas` y `compras.fn_porcentaje_dto`; sub-paso `09` de
`build_compras` (cuenta `comparativo_oferta_lineas`); diccionario **versión 43**.

**Diccionario del árbol tras F-038 Fase 2 (version 43): 199 objetos, 1538
columnas, 92 de consumo** (cuatro tablas y una función nuevas en `compras`).

Decisiones y desviaciones (justificadas en el informe, §2):
- «Casa» = |precio − base × (1 − %/100)| ≤ 0,011 + 0,002 × |precio|: la
  relativa se mide sobre el PRECIO de la oferta (la spec no decía sobre qué).
- Lo ANTERIOR a la ABC incluye Estudios en sus dos formas (`MASTER_ESTUDIO` y
  `ESTUDIO`), no solo `MASTER_PRE_ABC`.
- **Review Fase 2 pasada 1 (CHANGES_REQUESTED) atendida el 2026-10-05**:
  · **Decisión del humano (2026-10-05, «primero a y si no b»)**: en cada versión
  admitida, el elemento de igual `dncpro_id` si casa; si no casa o no existe,
  el que case por precio en esa partida y versión. · `casa_base` NULL solo si
  la partida no tiene descompuesto en NINGUNA versión; el resto que no casa,
  falso. · Cifras medidas en Azure (solo lectura, SQL de la rama) en la 4 y la T25.
- Tests de otras features por consecuencia directa: `test_f123_origenes.py`
  (09 es el lector declarado de `descompuestos`), `test_f079` (inventario de
  funciones), `test_f047_steps`/`f073`/`f080` (lista de ficheros) y la regla
  `R-SIGRID-CON` (`confir.cod`, `dcopro.res`). `docs/ARCHITECTURE.md` gana un
  párrafo (el lector cruzado de `descompuestos`).

**MANUAL del humano de la Fase 2, EN ORDEN, tras el APROBADO del reviewer**
(nadie más los ejecuta; los comandos exactos y lo que debe salir):
1. **T20** · merge a `main`; imagen desde `main`:
   `powershell -NoProfile -File infra/70_build_image.ps1`, luego
   `powershell -NoProfile -File infra/85_update_job.ps1 -Tag rYYYYMMDD-HHmm` y
   `az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev --query "properties.template.containers[0].image" -o tsv`
   → el tag nuevo.
2. **T21** · la nocturna (00:00 UTC; publica la v43 ella sola) o, como en la
   Fase 1, a mano: `python main.py build-compras`, `python main.py apply-grants`
   y `python main.py publicar-diccionario`. `python main.py status` → SUCCESS;
   `python main.py timings --last 1` → `build_compras` como mucho ~2-3 min más
   (sub-paso `comparativos_detalle`). Un fallo «relation
   descompuestos.lineas does not exist» = base sin `descompuestos`: parar.
3. **T22** · (solo lectura) `python main.py check-declarados`,
   `python main.py check-unicidad`, `python main.py check-relaciones` y
   `python main.py check-diccionario` → código 0 los cuatro (v43).
4. **Cifras contra la previsión** (solo lectura; desviación > 5 % se para y se avisa):
   `SELECT (SELECT count(*) FROM compras.comparativo_lineas), (SELECT count(*) FROM compras.comparativo_oferta_lineas), (SELECT count(*) FROM compras.comparativo_objetivo), (SELECT count(*) FROM compras.comparativo_firmas);`
   → ≈ 198.600 (= `raw.comlin`), ≈ 786.700, ≈ 11.420, ≈ 66.500; y la de D4:
   `SELECT base_regla, casa_base, split_part(origen_base, ' ', 1) AS origen, count(*) FROM compras.comparativo_oferta_lineas WHERE base_regla IS NOT NULL GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;`
   → medido el 2026-10-05 con el SQL de la rama (Azure, solo lectura): total
   **84.084**; cierto **24.425** (ABC·ABC 11.409; ABC con origen anterior 5.468
   = 4.982 `MASTER_PRE_ABC` + 473 `MASTER_ESTUDIO` + 13 `ESTUDIO`; ESTUDIOS
   7.548 = 7.463 `MASTER_ESTUDIO` + 85 `ESTUDIO`); falso **59.570** (ABC 24.752,
   4.382 de ellas con `origen_base` ABC; ESTUDIOS 34.818); NULL **89** (ABC 83,
   ESTUDIOS 6). Crecerá un poco con los datos de cada noche.
5. **T25** · el caso de la 0696:
   `SELECT o.* FROM compras.comparativo_objetivo o JOIN compras.comparativos c USING (comparativo_id) WHERE c.comparativo_id = 2754136;`
   → `importe_objetivo` 94.853,91, `porcentaje_objetivo` 5, `base_regla` ABC; y
   `SELECT linea_oferta_id, precio, porcentaje_descuento, precio_base, origen_base, casa_base FROM compras.comparativo_oferta_lineas WHERE oferta_id = 2754139;`
   → 939265 y 952250 con `precio` 66,215, `precio_base` 69,70, `origen_base`
   'ABC v3', `casa_base` cierto (la 952250 trae 66,214999); 962172 (26,60) con
   `casa_base` falso, `precio_base` y `origen_base` NULL (medido el 2026-10-05).
6. **T24 bis** · reiniciar el MCP tras publicar la v43 y preguntarle, sin
   explicarle nada: «¿quién firmó como JG el comparativo X?» y «¿cuál es el
   objetivo del comparativo X y contra qué base?» → usan
   `compras.comparativo_firmas` y `compras.comparativo_objetivo`.

### Implementer · Fase 1 (T1-T10), 2026-10-04

Informe: `progress/impl_F-038_fase1.md`. T1-T10 hechas con un commit cada una (T9 en
dos). `bash harness/init.sh`: ENTORNO LISTO (6614 passed; cobertura 32/32
líneas cambiadas). Mutación: 13/14 muertos y el superviviente cazado con test
nuevo; SQL manual 24/24. Pendiente: REVIEW. Fase 2 (T11-T19, T25) FUERA. Decisiones y
desviaciones (justificadas en el informe, §2):
- `aprobado_por` lleva la MISMA condición que `fecha_aprobacion` (circuito
  cerrado): R23 solo condiciona la fecha, pero publicar como «aprobó» a quien
  firmó el último paso de un rechazado es una cifra plausible y falsa.
- Tests de otras features tocados por necesidad: `test_f073_pipeline.py` y
  `test_f080_pipeline.py` (lista completa de ficheros de `build_compras`),
  `test_f006_reglas.py` (P1-P22; P5 respondible: 18/2/2) y la enmienda del
  recuento de objetos (194) en `specs/F-006-mcp-azure/design_detalle.md`.
- Patrón FASE_0 afinado a `FASE ?0( |$)|PLANIFICACION 0$` («FASE 05» no es fase 0).

**Diccionario del árbol tras F-038 Fase 1 (version 42): 194 objetos, 1492
columnas, 88 de consumo** (dos tablas y dos funciones nuevas en `compras`).

**MANUAL del humano, EN ORDEN, tras el APROBADO del reviewer** (nadie más los ejecuta):
1. **T20** · merge a `main`; imagen desde `main`:
   `powershell -NoProfile -File infra/70_build_image.ps1`, luego
   `powershell -NoProfile -File infra/85_update_job.ps1 -Tag rYYYYMMDD-HHmm` y
   `az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev --query "properties.template.containers[0].image" -o tsv`
   → debe salir el tag nuevo.
2. **T21** · dejar correr la nocturna (00:00 UTC; publica la v42 del diccionario
   ella sola). `python main.py status` → `run-all` SUCCESS;
   `python main.py timings --last 1` → `build_compras` como mucho ~1 min más
   que la noche anterior. Si falla en el sub-paso `comparativos` con
   «F-038 R21», un comparativo tiene dos contratos: parar y avisar.
3. **T22** · (solo lectura) `python main.py check-declarados`,
   `python main.py check-unicidad`, `python main.py check-relaciones` y
   `python main.py check-diccionario` → los cuatro con código 0.
4. **T23** · (solo lectura) `SELECT count(*), count(contrato_id), sum(ahorro_concurso), count(ahorro_concurso), count(*) FILTER (WHERE adjudicado_atipico) FROM compras.comparativos;`
   → ≈ recuento de `raw.com` (20.378), ≈ 18.600, ≈ 72,7 M€, ≈ 6.900, ≈ 52; y
   `SELECT familia_ficticia, count(*) FROM compras.comparativo_ofertas GROUP BY 1;`
   → ≈ 32.900 ficticias (no NULL). Resultado aquí; una desviación > 5 % se para y se avisa.
5. **T24** · reiniciar el MCP y preguntarle, sin explicarle nada: comparativos
   por actividad; ahorro del concurso; quién aprobó el comparativo X y cuándo;
   ¿acabó en contrato el comparativo X? → las cuatro usan `compras.comparativos`
   y citan la frescura de `build_compras`.

### Spec (spec-author)

> **Aprobado por el humano el 2026-10-04**: D1 (dos fases), D3 (firmas por
> escalón aquí, Fase 2) y la Fase 1 tal cual. **D2 corregida por el humano**: la
> base del objetivo es el descompuesto de la primera ABC o, si no hay, el de
> Estudios. Remedido: esa regla reproduce el objetivo en el **22,6 %** de las
> líneas (cualquier versión del descompuesto, 73,0 %; la 0696 de la captura sí
> casa con la ABC v3). **D4 DECIDIDA por el humano el 2026-10-04**: la ABC si casa; si no, una
> versión ANTERIOR que case (la más reciente); nunca posterior; en obras sin ABC,
> solo Estudios; si no casa, «no casa» (24.263 de 83.329 líneas casan). Negocio
> puede ampliarla. La Fase 2 espera a que el humano la abra. Detalle:
> `progress/spec_F-038.md` §3 y §7.

Spec-author: `specs/F-038-comparativos/` (requirements 149/150, design 249/250,
25 tareas) y mediciones nuevas en `progress/spec_F-038.md`. Rama
`feature/F-038-comparativos` desde `main`. Solo lecturas (Sigrid por
`sigrid-api`; Postgres de Azure, tamaños y una consulta cronometrada). Estado de
la feature sin tocar (`pending`); acceptance **3 y 4 ajustados** porque la
medición los contradice (ver abajo).

**Lo que cambia la medición** (detalle y cifras en `progress/spec_F-038.md` §1-§3):
- El «no cuadran» de las cuatro magnitudes era sobre todo el **IVA** (`dco.totdoc`
  lleva IVA; se publica `dco.totbas`). Sin IVA, la ganadora cuadra con sus líneas
  en el 99,6 % y con el adjudicado en el 89,8 %.
- El adjudicado no tiene dos atípicos sino **52 que suman 602,5 M€ de 1.246,2**.
- El ahorro del concurso con solo ofertas reales: **6.904 comparativos, 72,7 M€**
  (no 15.597 / 186,5: metían las ficticias y el IVA).
- Ficticia: el CIF falso solo cubre el 30 %; criterio = CIF falso o (CIF vacío y
  nombre de familia): 32.896 ofertas, el 45 % del ofertado.

**Decisiones** (primera ronda, ya contestadas arriba): D1, D2 y D3. Sigue abierta D4.


## 2026-10-03 · F-113 · CERRADA (`done`, APROBADO en pasada 2) · la categoría CD/CI/CP por el capítulo · DESPLEGADA y VERIFICADA el 04-10

> **Cerrada el 2026-10-03** con APROBADO del reviewer (`progress/review_F-113.md`; la
> pasada 1 pidió solo tests de R14/R15), `init.sh` en verde (6.423 passed). Resumen
> en `progress/history.md`.
>
> **T9 HECHA por el líder el 2026-10-03, por orden del humano**: merge a `main`
> `f16c863` (subida, y `dev` al día); imagen `r20261004-0031` desde `main`, job
> comprobado a las 22:36 UTC con `az containerapp job show` -> `r20261004-0031`.
> **Diccionario y MCP NO se tocaron a mano**: la nocturna publica el diccionario al
> final de `run-all` con el de su imagen, así que la del 04-10 (00:00 UTC) aplica
> F-113 y publica la v41 ella sola.
>
> **T10-T12 HECHAS por el líder el 2026-10-04 ~17:50 UTC.** Nocturna del 04-10:
> `build_mart` y `build_cierre` SUCCESS, `publicar_diccionario` **v41** (06:22 UTC)
> y `apply_grants` SUCCESS. MCP reiniciado (`ca-mcp-bbdd-dev--0000014`).
> `check-diccionario` desde `main` (worktree desechable): 190/190 y lo publicado
> es lo del árbol (v41, hash 2a41e083e421). T12 (solo lectura): global CD 287.734 /
> CI 64.307 / CP 8.421 / OTRO 34.745 = la previsión EXACTA; 0 partidas de
> `AVDA_FRANCIA`/`P1414_*` en CI; 0 partidas de raíces `PD`/`MP`/`LEV`/`GG`/`MC`/
> posventa fuera de OTRO; 0462 Venta Real en CI 25.002; 229 INDIRECTOS 2011 8.121.
> **F-113 cerrada del todo.**

Spec aprobada por el humano el 2026-10-03 (D1 = A, D2 = ligero: T13-T15 fuera).
Alcance del implementer: T1-T8; T9-T12 son MANUAL del humano. Tarea en curso:
Implementación terminada (T1-T8), pendiente del reviewer. Límite del humano: las raíces que hoy quedan en OTRO (`PD`, `MP`, `LEV`,
posventas, `GG`, `MC`...) no se tocan; T5 lo comprueba partida a partida.

**Estado real (implementer):** T1-T8 hechas y correcciones de la review 1 (tests R14/R15); `init.sh` verde (6.423 passed, cobertura 29/29). T5 (solo
lectura contra Azure, 11,5 s): la tabla de `spec_F-113.md` §2 sale **exacta**
(A 490 partidas / 7 obras; B 253 / 2), 0 cambios en las otras diez columnas, 0
partidas de raíces `PD`/`MP`/`LEV`/`GG`/`MC`/`POS…` que cambien. T7: arnés 1/1
muerto; manual 47/47 muertos (SQL y dominio). Diccionario a **v41**.
Desviaciones (justificadas en `impl_F-113.md`): recuento 14 → 15 en un test de
F-052 (consecuencia de R7) y `== 40` → `>= 40` en el test de versión de F-123.

**MANUAL del humano, en orden** (detalle y resultado esperado en
`progress/impl_F-113.md`, «Verificaciones MANUAL»):
1. **T9** · merge a `main`; imagen con tag fechado desde `main`
   (`powershell -NoProfile -File infra/70_build_image.ps1`) y job a ella
   (`powershell -NoProfile -File infra/85_update_job.ps1 -Tag rYYYYMMDD-HHmm`);
   comprobar con `az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev --query "properties.template.containers[0].image" -o tsv`.
2. **T10** · nocturna de las 00:00 UTC con la imagen nueva; `python main.py status`
   con `run-all` SUCCESS.
3. **T11** · `python main.py publicar-diccionario` (v41), reiniciar el MCP y
   `python main.py check-diccionario` OK.
4. **T12** · solo lectura: las consultas de `progress/spec_F-113.md` §4 contra la
   previsión de T5 (por obra, recuento global, 229 en el cierre, 0462 en `mart`);
   resultado aquí.

### Antes: SPEC ESCRITA, pendiente de aprobación del humano

Spec-author: `specs/F-113-categoria-capitulo-por-prefijo/` (requirements 95/150,
design 183/250, 15 tareas) y mediciones en `progress/spec_F-113.md`. Rama
`feature/F-113-categoria-capitulo-por-prefijo` desde `main` 1bc205e. Ficha sin
cambiar de `status` (`pending`); `acceptance` ajustados a la medición.

- Fallo de hoy: 3 raíces (`AVDA_FRANCIA`, `P1414_PCI`, `P1414_PISCIN`), 253
  partidas, 2 obras fuera del seguimiento, 0 EUR. A y B lo arreglan igual.
  Sigrid no trae marca (`obrparpar.tcaide` = 0 en todas las filas).
- A = B + capítulo intermedio de código EXACTO `CD`/`CI`/`CP` manda en su
  subárbol: +237 partidas, 4 obras del seguimiento; 8.121 EUR de coste (229,
  cierre 2011) y 25.002 EUR de venta (0462, solo `mart`).

**Decisiones que necesita el humano** (`progress/spec_F-113.md` §5):
- **D1 · A o B.** Recomendada A (su criterio).
- **D2 · Contraste.** Recomendado el ligero (propuesta en solo lectura antes +
  comprobación dirigida tras la nocturna); el completo de F-042 (job puntual
  sin ingesta, ~3 h) queda en T13-T15 por si lo prefiere.
- Hallazgo H1 (fuera de alcance): 11,6 M EUR de coste real del seguimiento en
  OTRO (raíz `PD` promoción delegada, `MP` de 0644). ¿Fichar?

## 2026-10-03 · F-123 · CERRADA (`done`, APROBADO en pasada 2) · la regla de orígenes del descompuesto · DESPLEGADA, RETROCEADA Y VERIFICADA el 2026-10-03 (solo queda T13, el aviso)

> **T16-T17 hechas el 2026-10-03.** El humano lanzó `build-descompuestos --sin-tope`
> (08:10-08:36 UTC, 1.564 s, SUCCESS, 3.026 versiones troceadas, 7 lotes, 0 aplazadas,
> sello `5c3fb64e292fa14d`) y `apply-grants` (SUCCESS, incluye `descompuestos`). El
> líder verificó en solo lectura: `ESTUDIO` 11.783 / 44 / 6.544, `MASTER_ESTUDIO`
> 107.061 / 170 / 36.355, 0 `MASTER_INICIAL`, el resto igual que la foto de antes;
> cuadre `ESTUDIO` 2.710 / 2.654 / 45.739 / 103 y `MASTER_ESTUDIO` 34.174 / 675 /
> 54.299: la previsión de la spec EXACTA. 0 obras con los dos orígenes; 0726/419079
> 10 líneas `MASTER_ESTUDIO` que suman 134,35 y 0 `ESTUDIO`; 0713 1.774 líneas / 687
> partidas `ESTUDIO` y 0 `MASTER_ESTUDIO`; 0 versiones con otro sello;
> `v_pbi_master_estudio` 107.061 filas. `check-diccionario` OK (190/190, v40). R24
> por `psql` sin hacer (informativa).

> **Desplegado por el líder el 2026-10-03, por orden del humano** («mergea, haz
> commit... despliega, reinicia MCP, y modifica diccionario. después lanzamos
> build»): merge a `main` `bc2e658`; T14 hecha (abajo); **T15** imagen
> `r20261003-0942` desde `main` bc2e658, job comprobado con `az containerapp job
> show` -> `r20261003-0942`; **T18** `publicar-diccionario` **v40** (hash
> e1117fc3aaef, 190 objetos, 1.437 columnas, 21 reglas) a las 07:42 UTC y MCP
> reiniciado (revisión `ca-mcp-bbdd-dev--0000014`), sirviendo la v40. **T13 sin
> hacer.** HASTA EL BUILD: el diccionario dice `MASTER_ESTUDIO` y la base aún tiene
> `MASTER_INICIAL`; `check-diccionario` dará `v_pbi_master_estudio` y
> `lineas_master_estudio` como fichados sin objeto hasta T16. Si no se lanza a
> mano, la nocturna (00:00 UTC) hará la migración y retroceará con tope.

> **Cerrada el 2026-10-03** con APROBADO del reviewer (`progress/review_F-123.md`),
> `init.sh` en verde (6.285 passed, relanzado por el reviewer). Resumen en
> `progress/history.md`. Rama sin integrar en `main`: el merge lo hace el humano (T15).

> **IMPLEMENTACIÓN TERMINADA (implementer, 2026-10-02); review 1 CHANGES_REQUESTED
> solo de papeleo, atendida el 2026-10-03.** Rama
> `feature/F-123-descompuestos-regla-origenes` (desde `main` d4f58ea). T1-T12 y T19
> hechas, un commit por tarea: dominio, 02 (migración `DO` + `ESTUDIO` solo sin
> master 0), 03 (sello nuevo `5c3fb64e292fa14d`), 04, 05, 06 (`v_pbi_master_estudio`),
> tests de F-097/F-120, diccionario v40, ARCHITECTURE, ayuda de `main.py` y
> `azure-apps` (commit `2288386`, sin push). T8 en PostgreSQL 16 local: build SUCCESS
> dos veces, migración una vez, previsión de la spec §3 EXACTA. Mutación: el arnés
> genera 0 (solo cadenas); campaña manual sobre el SQL 21/21 muertos
> (`progress/mutacion_F-123.md`). `init.sh` en verde (6.285 passed). Sin desviaciones
> de la spec. Detalle: `progress/impl_F-123.md`.

**Diccionario del árbol tras F-123 (version 40): 190 objetos, 1437 columnas,
86 de consumo** (la ficha nueva `descompuestos.v_pbi_master_estudio`, 21
columnas; `elementos.lineas_master_inicial` pasa a `lineas_master_estudio`).

**VERIFICACIONES MANUAL (humano) de F-123, pendientes. ORDEN OBLIGATORIO** (lo que
escribe contra Azure lo autoriza el humano):

1. **T13 · Aviso** a Juan Romero y Elena Díaz ANTES de desplegar, con el texto de
   `progress/spec_F-123.md` §5. Anotar aquí que se envió.
2. **T14 · Foto de antes** (solo lectura): `SELECT origen, count(*),
   count(DISTINCT obra_id), count(DISTINCT (obra_id, partida_id)) FROM
   descompuestos.lineas GROUP BY 1` y `SELECT origen, estado, count(*) FROM
   descompuestos.cuadre_partida GROUP BY 1, 2`. Debe salir lo de `spec_F-123.md`
   §2 (ESTUDIO 99.049 / 174 / 35.523; MASTER_INICIAL 107.061 / 170 / 36.355).
   **HECHA por el líder el 2026-10-03 07:40 UTC** (MCP, solo lectura, tras la
   nocturna del 03): líneas / obras / partidas: ESTUDIO 99.049 / 174 / 35.523;
   MASTER_INICIAL 107.061 / 170 / 36.355; MASTER_PLANIF_JO 2.497.224 / 59 /
   45.233; MASTER_PRE_ABC 1.794.646 / 173 / 76.931; PLANIF_JO 289.359 / 246 /
   111.481. Cuadre (CUADRA / NO_CUADRA / SIN_DESC / SUSTITUIDO): ESTUDIO 9.423 /
   20.797 / 113.443 / 5.923; MASTER_INICIAL 34.174 / 675 / 54.299;
   MASTER_PLANIF_JO 792.922 / 12.301 / 246.232; MASTER_PRE_ABC 635.335 / 11.812 /
   368.266; PLANIF_JO 79.782 / 14.774 / 55.030. **T13 (aviso) NO hecho**: el
   humano ordenó desplegar sin esperar.
3. **T15 · Imagen**: merge a `main`, imagen con tag fechado y job apuntando a
   ella; comprobarlo ANTES de seguir: `az containerapp job show -g
   rg-datamart-seg-dev -n caj-datamart-seg-dev --query
   "properties.template.containers[0].image" -o tsv` -> el tag nuevo. La imagen
   vieja contra el `CHECK` nuevo falla, y tras la migración no hay vuelta atrás
   a la imagen anterior sin revertir los `CHECK`.
4. **T16 · Build** fuera de la nocturna, mirando los créditos de CPU, desde el
   MISMO commit de la imagen: `python main.py build-descompuestos --sin-tope` y
   `python main.py apply-grants`. Debe salir SUCCESS, `versiones_troceadas` = las
   cargadas (3.025 el 02-10), `sello_troceado` `5c3fb64e292fa14d`. La primera
   migración bloquea `lineas` y `cuadre_partida` hasta el commit de `02` (el MCP y
   Power BI esperan).
5. **T17 · Foto de después** (solo lectura): repetir T14 -> `ESTUDIO` 11.783 / 44
   / 6.544, `MASTER_ESTUDIO` 107.061 / 170 / 36.355, 0 `MASTER_INICIAL`, cuadre
   `ESTUDIO` 2.710 / 2.654 / 45.739 / 103 y `MASTER_ESTUDIO` 34.174 / 675 /
   54.299. Testigos: 0726 / 419079 con 10 líneas `MASTER_ESTUDIO` que suman 134,35
   y ninguna `ESTUDIO`; 0713 con 1.774 líneas / 687 partidas `ESTUDIO` y ninguna
   `MASTER_ESTUDIO`; 0 parejas con los dos orígenes (consultas exactas en
   `impl_F-123.md`, T17). R24: la consulta de `spec_F-123.md` §4 por `psql`.
6. **T18 · Diccionario**: `python main.py publicar-diccionario` (versión 40) y
   reiniciar el MCP; `_meta.diccionario_publicacion` con la versión 40 y el MCP
   sirviendo la regla nueva.

*Historia (caducada, no es el estado):* el humano dictó la regla el 2026-10-02
(Estudios = master 0 como `MASTER_ESTUDIO`; la fase viva, coste fase 0, tiene por
descompuesto `PLANIF_JO`; el texto del ámbito 3 no se borra; `MASTER_PRE_ABC` y
`MASTER_PLANIF_JO` no se tocan). La spec v1 (respaldo `ESTUDIO_RESPALDO`,
`estudios_partida`, motivos de «no existe») la rechazó por complicada; la v2
(R1-R24, T1-T19) la aprobó el mismo día con D1 (fase viva dentro de
`R-DESCOMPUESTO-ORIGEN`) y D2 (`v_pbi_master_estudio` con las 21 columnas de
`v_pbi_estudio`). Son 44 obras sin master 0 (11 con master sin versión 0 con
descompuesto, la 0713 entre ellas, y 33 sin ningún master).

## 2026-10-02 · Estado al cerrar la sesión del 02-10 (HISTORIA: lo vigente está arriba)

**En producción** (imagen del job `r20261002-0835`, desde `main` fe676dc;
diccionario **v39**; MCP revisión 0000014, reiniciado y sirviendo la v39; la
nocturna, otra vez a las 00:00 UTC):
- F-052 (cobertura, 23 excepciones), F-097 (descompuestos, 3.025 versiones
  cargadas), F-118 (serie real densa con F-051 y F-103, venta final sin
  coeficientes) y F-120 (el factor del descompuesto, retroceado y verificado).

**Lo siguiente, dicho por el humano al cerrar:** «vamos a modificar esta parte
de la lectura de descompuestos». **HECHO como F-123 (2026-10-03, arriba)**: lo
de ESTUDIO de esta lista queda sustituido por su regla. Contexto que ya está medido y aplica:
- ESTUDIO (COSTE fase 0) tiene precios y rendimientos de Estudios pero cantidades
  a la medición VIVA; el importe de Estudios es medición x precio del master v0;
  MASTER_INICIAL solo existe donde la v0 guarda descompuesto (0713 no, 0726 sí).
  El humano decidió NO meter en F-120 la medición de Estudios en las líneas.
- La herramienta de Juan Romero (capítulo 02.01 de la 0713) es una FOTO incrustada
  del 30-09: toma totales de medición x precio (`stg.presupuesto`) y líneas de
  `descompuestos.lineas`; cuadra al céntimo con el datamart; hay que regenerarla
  para ver los rendimientos con factor.
- **F-122** (pendiente, prioridad 10): ~95.000 líneas con el campo 14 vacío y 310
  partidas que dejan de cuadrar (caso 0713 02.01.01.03, «INCREMENTO POR FLUIDO»).

**Pendiente del humano:**
- `git push origin main` (67 commits por delante) y el espejo:
  `git checkout dev && git merge --no-ff main && git push origin dev && git checkout main`
- Avisar a Juan Romero y Elena Díaz de que los rendimientos con factor ya están
  (el líder ofreció mandar el correo; sin respuesta). Y corregirles lo de
  `MASTER_INICIAL` del correo del 01-10 (en la 0713 la v0 no tiene descompuesto).
- F-118 T30: cuadrar con la hoja de cierre de agosto de Juan.
- Decisiones sin contestar: retirar la excepción de cobertura de la 0720 (ya
  publica) y las tres de ciclo; prioridad de F-117; D8 y D11 de F-097 con Negocio.
- Borrar cuando quiera la rama local `backup/F-052-antes-de-purgar-csv` y
  `refs/original/...` (NO subirlas: llevan los CSV de obras).

**Cola:** F-037 tesorería (2) · F-111 spec lista, falta aprobarla (4) · F-113 (5)
· F-121 recurso principal de los auxiliares (5; el dato llega a `raw.conext` desde
la nocturna del 02-10) · F-114 (6) · F-106 (7) · F-104 (8) · F-122 (10).
## 2026-10-02 · F-120 · CERRADA (`done`, APROBADO en pasada 2) · el factor del descompuesto · DESPLEGADA el 02-10 (`r20261002-0835`), retroceada y verificada, diccionario v39 (ver `impl_F-120.md`)

> **Cerrada el 2026-10-02** con APROBADO del reviewer (`progress/review_F-120.md`),
> `init.sh` en verde (6.252 passed, cobertura 100 %). Resumen en `progress/history.md`.
> **OJO con la nocturna:** el diccionario v39 solo llega con la imagen nueva; la
> nocturna lo publica sola al final de `run-all`, así que puede salir antes de T16
> (las fichas ya avisan de «versión aún no retroceada»).

Implementación entregada; informe en `progress/impl_F-120.md`. D7 reescrita y los
dos añadidos aprobados (sección «APROBADA POR EL HUMANO» de `spec_F-120.md`).

- [x] T1 decisiones anotadas en el informe
- [x] T2 fase RED · [x] T3 dominio · [x] T4 `01` · [x] T5 `02` · [x] T6 `03`+`06`
- [x] T7 sello · [x] T8 contraste SQL/espejo · [x] T9 build local · [x] T10 diccionario
- [x] T11 docs · [x] T12 azure-apps · [x] T13 mutación · [x] T19 `init.sh`
- T14-T18: MANUAL del humano (Azure), abajo con su comando cuando el código esté.

**Diccionario del árbol tras F-120 (version 39): 189 objetos, 1416 columnas,
85 de consumo** (cuatro columnas nuevas: `factor` en `descompuestos.lineas` y
en las tres vistas `v_pbi_*`).

**VERIFICACIONES MANUAL (humano) de F-120, pendientes. ORDEN OBLIGATORIO: primero
la imagen (T14), después el retroceo (T16). Al revés, la imagen vieja ve otro
sello, retrocea hacia atrás y su `CREATE OR REPLACE FUNCTION fn_trocear` falla
contra la función nueva (otro `RETURNS TABLE`): `build_descompuestos` FAILED.**

- [ ] **T14 · Imagen** (escritura en Azure): merge de la rama a `main` y, desde
  ese commit, `powershell -NoProfile -File infra\70_build_image.ps1`, luego
  `powershell -NoProfile -File infra\85_update_job.ps1 -Tag <tag que imprima 70>`
  y `az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev
  --query "properties.template.containers[0].image" -o tsv`. Debe salir el tag
  nuevo. **No seguir sin verlo.**
- [ ] **T15 · Foto del cuadre ANTES** (solo lectura): `SELECT origen, estado,
  count(*) FROM descompuestos.cuadre_partida GROUP BY 1, 2 ORDER BY 1, 2;`
  Guardar la tabla en `progress/impl_F-120.md`.
- [ ] **T16 · Retroceo** (escritura en Azure, fuera de la nocturna y mirando los
  créditos de CPU), desde el MISMO commit de la imagen: `python main.py
  build-descompuestos --sin-tope` y después `python main.py apply-grants`. Debe
  salir SUCCESS con `versiones_troceadas` = 3.025 (o las cargadas ese día) y
  `sello_troceado` = `7cad480aee614b2a` (el del árbol al cerrar T7-T11; si se
  toca `00`, `01` o `03` después, el que imprima el paso). Estimado 20-30 min.
- [ ] **T17 · Comprobación** (solo lectura): la 0713 (obra 2645007), partida
  400854, versión 6: `SELECT orden, factor, rendimiento, precio, importe_unitario
  FROM descompuestos.lineas WHERE obra_id = 2645007 AND partida_id = 400854 AND
  ambito_id = 8 AND fase_num = 6 ORDER BY orden;` -> 19 líneas, las 9 con forma
  factor (órdenes 2-6, 12-14 y 16) con `factor`, `rendimiento` e importe (la 13:
  1,22 / 0,003 / 1,24); su cuadre `CUADRA` con suma 249,41. Repetir la foto de
  T15 y compararla con la previsión de `progress/spec_F-120.md` §4 (MASTER_PLANIF_JO
  ~54.024 a CUADRA, MASTER_PRE_ABC ~37.024, MASTER_INICIAL ~86, ESTUDIO ~5,
  PLANIF_JO ~6.920). Y `SELECT count(*) FROM descompuestos._versiones_cargadas
  WHERE sello_troceado IS DISTINCT FROM '7cad480aee614b2a';` = 0.
- [ ] **T18 · Diccionario** (escritura en Azure): `python main.py
  publicar-diccionario`. Debe salir la versión 39 en
  `_meta.diccionario_publicacion`; después `python main.py check-diccionario`.

### Antecedentes (spec lista, 2026-10-01)

Spec en `specs/F-120-factor-descompuesto/` (requirements 113, design 201, 19
tareas); mediciones y decisiones en `progress/spec_F-120.md`. Todo en solo
lectura, el master recorrido por trozos tras la nocturna. Lo esencial: el campo
14 es «factor x rendimiento» (0 casos al revés contra `dncpro`); la 400854 v6
cuadra al céntimo (249,41); se prevén ~91.000 partidas-versión del master y
6.920 de PLANIF_JO de NO_CUADRA a CUADRA. **PLANIF_JO tenía el mismo defecto**
(`dncpro.faccan` sin aplicar) y entra. **El retroceo no necesita mecanismo
nuevo**: el sello de F-097 cambia solo; el humano lo fuerza con
`build-descompuestos --sin-tope` DESPUÉS de desplegar la imagen (al revés, la
imagen vieja falla y retrocea hacia atrás).

**Decisiones para el humano** (recomendación en `progress/spec_F-120.md` §6):
D1 `factor` = 1 con número, NULL con campo vacío o raro · D2 los 15 raros, NULL ·
D3 retroceo por sello + `--sin-tope` manual · D4 `00_setup.sql` en el sello ·
D5 PLANIF_JO dentro (`factip`/`faccan`, factor 0 literal) · D6 porcentaje sin
factor, importe con él · D7 aviso de ESTUDIO en tres fichas · D8 columna al final
· D9 el `acceptance` dice 7 líneas y son 9 · D10 feature nueva para el campo 14
vacío (al menos ~95.000 líneas) y las 310 partidas que dejan de cuadrar.

## 2026-09-30 · F-118 · CERRADA (`done`, APROBADO en pasada 1) · serie real densa (F-051 y F-103 dentro) y venta final sin coeficientes · DESPLEGADA (`r20260930-1715`) Y VERIFICADA el 01-10 (ver `impl_F-118.md`); pendiente solo T30

> **Cerrada el 2026-09-30** con APROBADO del reviewer (`progress/review_F-118.md`),
> `init.sh` en verde (6.149 passed, cobertura 97,9 %). Resumen en
> `progress/history.md`. Correcciones del review aplicadas por el líder abajo:
> **O1** (el esperado de septiembre de la 0709 había caducado), **O3** (resuelto:
> de `cierre.fn_mes_de_fase` solo dependen `v_pbi_cierre_generales_detalle` y
> `v_pbi_cierre_indirectos_detalle`, que el mismo build recrea; medido en
> `pg_depend` el 2026-09-30, solo lectura), **O4** y **O7** (avisos en T28/T29).
> O2, O5 y O6 quedan como observaciones menores. **Nada de F-118 se despliega
> antes de T26 (huellas ANTES) y T28 (aviso a Juan)**: una imagen construida
> desde `main` tras el merge ya lleva F-118.

Rama `feature/F-118-cruce-cierre-agosto`. Informe: `progress/impl_F-118.md`.
Tareas de `specs/F-118-cruce-cierre-agosto/tasks.md`, en orden:

- [x] T1-T4 · El mes (F-051) en dominio puro: `etl_sigrid/domain/mes_fase.py`.
- [x] T5-T7 · La serie densa en dominio puro: `etl_sigrid/domain/serie_real.py`
  e invariante con 400 casos generados.
- [x] T8-T15 · SQL de `stg` (funciones del mes, `es_relleno`/`es_deshacer`, la
  rama de reales reescrita), tests de F-042 reescritos, sello, huella y
  `check-cierres` sin apartados.
- [x] T16-T19 · `mart`, `cierre` y `v_pbi_planif_vs_real`.
- [x] T20-T22 · La venta final sin coeficientes y la otra aparte.
- [x] T23-T25 · `check-mes-fase`, diccionario (version 38) y `ARCHITECTURE.md`.
- [ ] T26-T31 · MANUAL (humano), abajo, en este orden.
- [x] T32 · `bash harness/init.sh` en verde (resultado en el informe).

**Diccionario del árbol tras F-118 (version 38): 189 objetos, 1412 columnas,
85 de consumo** (dos funciones nuevas de `stg`; once columnas nuevas:
`es_relleno`/`es_deshacer` en `stg.plan_mensual`, `mart.fact_seguimiento_mensual`
y `mart.v_pbi_fact`; `final_importe_con_coeficientes` y `es_relleno` en
`cierre.fact_cierre_mensual`; `final_importe_con_coeficientes` en
`v_pbi_cierre_resumen`; y las dos `presupuesto_*_venta_con_coeficientes` de la
cabecera). Sin publicar: es escritura contra Azure (T31).

### Verificaciones MANUAL (humano), en orden, con lo que debe salir

Todas sobre el MISMO `raw`, sin ingesta entre medias. Las de solo lectura
pueden ir con el `.env` del puesto; las escrituras, solo con autorización.

**T26 y T27 HECHAS el 2026-09-30** (detalle en `progress/impl_F-118.md`, «T26 y
T27»): en `stg`, acumulado final 0 diferencias en 902 pares, suma de movimientos
solo en 44 obras explicadas, 0 obras movidas sin explicación, master 0 cambios.

1. **T26 · Huellas ANTES** (solo lectura, base actual, ANTES de crear nada):
   `python main.py huella-obras --desde stg --out huella_f118_stg_antes.csv`,
   `python main.py huella-obras --desde mart --out huella_f118_mart_antes.csv`,
   `python main.py huella-obras --desde cierre --out huella_f118_cierre_antes.csv`.
   Debe salir: los tres CSV con los cuatro ámbitos; ningún error.
2. **T27 · Funciones de `stg` y propuesta** (escritura ADITIVA, la autoriza el
   humano): ejecutar SOLO los dos `CREATE OR REPLACE FUNCTION` del final de
   `etl_sigrid/infrastructure/postgres/sql/stg/00_functions.sql`
   (`stg.fn_parse_mes_texto` y `stg.fn_mes_de_fase`) y
   `python main.py huella-obras --desde stg --propuesta --out huella_f118_stg_propuesta.csv`.
   Debe salir: en la 0709, venta de 2026-08 = **377.492,30** y 2026-09 =
   **la de `cierre` en el mismo build** (el 0,00 del spec era la sonda del build
   del 29-09 y CADUCÓ: el `stg` del 30-09 trae la f13 con datos y septiembre da
   **273.204,78**, review O1); la partida 417031, −58.000 / +58.000 / 0; en la 0371, coste de **2015-05** (mes
   del texto de su f29) = **-441.229,31**. Medir el tiempo del tramo más pesado
   (en local la rama tarda ~3,5x la de antes con el doble de filas sintéticas).
3. **T28 · Aviso a Juan Romero** antes de desplegar (añadir, review O7: la 0371
   f31 «DICIEMBRE-18», con fechas de 2015-08 a 2018-12, pasa a **2018-12** con la
   regla del texto: ~40 meses de relleno para ~890 partidas), con `progress/spec_F-118.md`
   §2 y §8 D9: meses cerrados que cambian, desapariciones masivas (0419, 0465,
   0599, 0616, 0658), la 0606 y la venta final que pasa a sin coeficientes en
   42 obras con la otra en columna aparte. **Corrección al testigo de la 0606**:
   con el mes del texto (F-051 D2) su f16 «todo a cero» vive en **mayo de 2021**,
   así que los -9.053.263,61 de coste y -9.188.957,62 de venta caen en 2021-05,
   no en 2021-09 como dice `design.md` §9 (sonda de solo lectura; `cierre`
   también los pondrá en mayo).
4. **T29 · Desplegar y reconstrucción completa** (imagen desde la rama o desde
   `main` tras el merge; el sello cambia y rehace las 920 obras): huellas
   DESPUÉS (`--desde stg|mart|cierre`) y `python main.py comparar-huellas ANTES
   DESPUES --obras-esperadas <lista>` con la lista de `progress/spec_F-118.md` §6
   (las de F-051 salen de `python main.py check-mes-fase --obras-esperadas
   esperadas_f051.txt`). Luego `python main.py check-unicidad` (la vista
   `cierre.v_pbi_planif_vs_real` en OK; el fact con `--timeout 300`),
   `python main.py check-cierres` (**0 discrepancias y 0 series rotas**),
   `python main.py check-mes-fase` (0 discrepancias, 0 claves repetidas, 0
   rellenos que mueven, 0 deshaceres quietos, 0 meses mixtos) (review O4: un
   «deshacer quieto» de céntimos fraccionarios puede ser falso positivo del
   redondeo de la herramienta, no del dato: mirarlo antes de dar KO) y los testigos
   de `design.md` §9 y de F-051 §8. Resultados a `progress/impl_F-118.md`.
5. **T30 · Hoja de cierre de agosto de Juan** (sin versionarla): las 12 obras
   del correo y la 0709, venta, coste y beneficio a origen, del mes y final,
   con y sin coeficientes; la 0702 debe dar venta final **9.658.390,84**, coste
   final **10.449.109,30**, beneficio final **-790.718,46** y con coeficientes
   **12.144.681,17** aparte. Tabla obra a obra al informe.
6. **T31 · Publicar** (escritura contra Azure): `python main.py
   publicar-diccionario` (version 38) y `python main.py apply-grants`; después
   `python main.py check-diccionario` sin diferencias.


## 2026-09-29 · F-118 · SPEC LISTA (con F-051 absorbida), a la espera de D1–D9

Spec en `specs/F-118-cruce-cierre-agosto/` (requirements, design, tasks) y
mediciones en `progress/spec_F-118.md`, todo en solo lectura sobre el build del
29-09. Las dos cifras de Juan remedidas al céntimo (0709 agosto 377.492,30 en
`cierre` frente a 319.492,30 en `stg`/`mart`; las 12 obras con coeficientes y la
0702 en −790.718,46 sin ellos). **Fallo 1 y F-103 son la misma causa** (el
movimiento real se calcula sobre una serie con huecos) y F-051 vive en el mismo
sitio: los arregla una sola construcción, la **serie densa**. El fallo 2 es otro
mecanismo, en bloque de tareas propio. **Decide el humano** (D1–D9 en
`progress/spec_F-118.md` §8): sustituir R9/R21 de F-051 (D1), unir F-103 (D2),
fase sin filas del ámbito (D3), `es_deshacer` (D4), arrastre en `cierre` (D5),
**coeficientes A o B con Negocio** (D6, recomendada A), contraste con la hoja de
cierre de Juan sin versionarla (D7), partir el fallo 2 si D6 se retrasa (D8) y
casos para Juan (D9). `features.json` sin tocar: F-118 sigue `pending` hasta la
aprobación.


## 2026-09-29 · F-097 y F-052 DESPLEGADAS (autorizado por el humano: «despleguemos de todos modos»)

- **Primera carga de F-097 (T17)**: `ingest-descompuestos --sin-tope` SUCCESS
  (tras un primer intento cortado a los 48 min por pérdida de red del puesto,
  con 35 versiones ya guardadas, y otro muerto al reiniciarse la sesión; el
  tercero, como proceso independiente): 3.025 versiones, 1.660.712 filas,
  2.064 MB leídos, 36,7 min, 0 fallidas y 0 aplazadas. `build-descompuestos
  --sin-tope` SUCCESS: 7.306.032 filas, 916,9 s, 7 lotes del master de 97-120 s.
- **Testigos (T18)**: C1 419079 ESTUDIO / MASTER_INICIAL / MASTER_PRE_ABC 10
  líneas y 134,35 cada uno, PLANIF_JO SIN_DESCOMPUESTO; C2 377070 PLANIF_JO CUADRA
  177,95, ESTUDIO SUSTITUIDO_POR_PLANIFICACION, master de 112,55 (v1) a 118,61
  (ABC) y 177,95; C3 ESTUDIO 99.049, PLANIF_JO 287.460, MASTER_PRE_ABC 1.794.624,
  MASTER_PLANIF_JO 2.497.224, MASTER_INICIAL 107.061; C4 3.025 versiones.
  Tamaño: `lineas` 1.786 MB, `_des_texto` 1.619, `cuadre_partida` 458,
  `elementos` 10; la base de 27 a **31 GB** (de 64). SKU `Standard_B2s`.
- **T19**: `check-declarados` 187/187 OK; `check-relaciones` las de
  `descompuestos` unen (sale 1 por 4 timeouts de 30 s y 6 coberturas escasas de
  otros esquemas, previos); `check-unicidad --timeout 300` las 6 claves de
  `descompuestos` OK (la única rota, `cierre.v_pbi_planif_vs_real`, es la de
  F-051, ahora F-118); `apply-grants` incluye `descompuestos`;
  `publicar-diccionario` **v37** (hash dfa820e7fe71, 187 objetos, 1.401 columnas,
  20 reglas), `check-diccionario` OK; imagen **`r20260929-2029`** (desde `main`
  f11a2be, lleva F-052 y F-097) aplicada al job con `85_update_job.ps1`.
- **MCP**: revisión `ca-mcp-bbdd-dev--0000013` reiniciada a las 20:57 UTC;
  `contexto_bbdd` sirve la **versión 37**. **PENDIENTE en `mcp-bbdd`**:
  `descompuestos` en `seguridad`/`servidor.esquemas_permitidos` (hoy el MCP lo
  rechaza: «no está autorizado»), con su test y despliegue; lo hace el humano en
  ese repositorio.
- A vigilar: la nocturna del 30-09 es la primera con los dos pasos (tiempos de
  `ingest_descompuestos` y `build_descompuestos` en `timings`) y con las 23
  excepciones de cobertura (la alerta debería callar).
## 2026-09-29 · DECISIÓN DEL HUMANO: F-097 se despliega ESTA TARDE, junto con F-052, cuando el humano avise

**T0 deja de bloquear** (decisión del humano, 2026-09-29): el diseño relee toda
versión de huella distinta, así que T0 solo mide el coste nocturno; queda como
medición informativa. El líder **espera el aviso del humano** y entonces, con su
autorización expresa para estas escrituras contra Azure, en este orden:
(1) primera carga T17 (`ingest-descompuestos --sin-tope`, `build-descompuestos
--sin-tope`; tamaño de la base antes y después, créditos de CPU mirados antes);
(2) casos testigo T18; (3) T19: puertas, `apply-grants`, `publicar-diccionario`
(v37) e **imagen desde `main`** (lleva F-052 y F-097: el aviso de abajo sobre
`5890b0f` queda sin efecto); (4) `mcp-bbdd`: `descompuestos` en su lista blanca,
despliegue y reinicio del MCP. La primera carga va ANTES de la imagen.
## 2026-09-29 · AVISO DE DESPLIEGUE: la imagen de F-052 se construye desde `5890b0f`, NO desde `main`

El líder integró F-052 (`5890b0f`) y F-097 (`c6db1f9`) en `main` el 2026-09-29,
a petición del humano. Antes purgó de la historia LOCAL de la rama de F-052 los
tres `obras_*.csv` (nombres de 920 obras) que entraron por error en `16bf645`;
copia en la rama local `backup/F-052-antes-de-purgar-csv`, que **no se sube**.

**`70_build_image.ps1` construye desde la carpeta de trabajo (`acr build`).** Una
imagen hecha desde `main` lleva ya los dos pasos de F-097 en `run-all`, y la
nocturna empezaría a cargar descompuestos (300 MB por noche) antes de T0, contra
la decisión del humano del 2026-09-28. Por eso la imagen de F-052 se construye
desde el merge de F-052:

    git checkout 5890b0f
    powershell -NoProfile -File infra/70_build_image.ps1
    git checkout main
    powershell -NoProfile -File infra/85_update_job.ps1 -Tag <tag que imprima 70>

**Ninguna imagen desde `main` hasta que T0 de F-097 salga bien y se haga su
primera carga (T17).** Si antes hace falta desplegar otra cosa, se construye
desde un commit sin F-097 o se vuelve al humano.
## 2026-09-29 · F-052 · CERRADA (`done`, APROBADO) · la 0599 vuelve al datamart y `check-cobertura` en verde · EN `main` (5890b0f) · FALTA LA IMAGEN

> **Cerrada el 2026-09-29** con APROBADO del reviewer
> (`progress/review_F-052_cierre.md`). Resumen en `progress/history.md`.
> QUEDA DEL HUMANO: (1) decidir las observaciones 1 y 3 del review (retirar la
> excepción de la 0720, que ya publica, y qué hacer con las tres de ciclo que no
> tapan nada; purgar de la historia LOCAL los `obras_*.csv` del commit `16bf645`
> ANTES del merge y el push); (2) merge a `main`; (3) imagen nueva del job: la
> nocturna corre con las 10 excepciones de `main` y la alerta de cobertura está
> disparada desde el 20-09 (se disparó el 03, 07 y 20-09); MANUAL: confirmar que
> el correo de la alerta llegó al buzón.

> PARADA 1 confirmada por el humano el 2026-09-29. El líder integró `main` en
> `feature/F-052-partidas-huerfanas` (merge, sin rebase: la rama está en el
> remoto; `main` iba 657 commits por delante) y resolvió los cuatro conflictos,
> todos de papeleo: `.gitignore`, `BACKLOG.md` (regenerado) y `current.md` con
> lo de `main`; `features.json` con lo de `main`, F-052 a `in_progress` y
> **la F-055 de la rama renumerada como F-117**.
>
> **Por qué F-117:** el 2026-09-02 la rama de F-052 fichó como F-055 «Cuatro
> obras no publican ni una fila en los ámbitos master: 0578, 0585, 0670 y 0687»,
> que nunca llegó a `main`, y en `main` F-055 es otra (los ejes del proveedor).
> Las ocho excepciones de `config/cobertura_excepciones.yaml` que decían
> `feature: F-055` dicen ahora F-117 (también los comentarios de los tests de
> F-052). Las menciones a F-055 en `specs/F-052-*` y en
> `progress/impl_F-052_cierre.md` son historia y se quedan como están. F-115 y
> F-116 no se usan: ya están en la rama de F-097.
>
> **Medido el 2026-09-29 desde `main` (solo lectura)**: `check-cobertura` KO
> con las 10 excepciones de `main`: 56 combinaciones, 35 cubiertas, 20 obras
> invisibles (43 combinaciones), 294 filas huérfanas (13). La **0599 ya no
> aparece**. Lo que falta: `init.sh` y `check-cobertura --timeout 900` en esta
> rama (con sus 23 excepciones; esperado código 0) y el reviewer. Si aparece
> algo no declarado, NO se declara sin el humano.
>
> **Hecho el 2026-09-29 en la rama, tras el merge `28bf449`:** `bash
> harness/init.sh` en verde (5.666 passed, 207 skipped) y `python main.py
> check-cobertura --timeout 900` (solo lectura) **OK, código 0**: 23
> excepciones declaradas, 56 combinaciones miradas, **56 cubiertas**, obras
> invisibles: ninguna, filas huérfanas: ninguna. Falta el reviewer.

## 2026-09-28 · F-097 · CERRADA (`done`, APROBADO en pasada 3) · los descompuestos de las partidas · EN `main` (c6db1f9) · SIN DESPLEGAR: T0 (desde el 2026-10-05) antes de T17 y T19

> **Cerrada el 2026-09-28** con APROBADO del reviewer en la pasada 3
> (`progress/review_F-097.md`); `init.sh` en verde (5.931 passed, cobertura
> 99,6 %). Resumen en `progress/history.md`. QUEDAN las MANUAL del humano de
> abajo, EN ORDEN: T0 bloquea la primera carga (T17) y la imagen (T19). Rama sin
> integrar en `main`: el merge lo hace el humano. Candidata a ficha menor
> (hallazgo 3 de la review 1): un error de Postgres al escribir UNA versión
> aborta la ingesta entera en vez de registrarse y seguir.

> **Aprobada por el humano el 2026-09-27**: D12-D15 según la recomendación
> («ok»). D14 fichada como **F-115**. Abiertas con Negocio, sin bloquear: D8
> (tipos 3 y 11) y D11 (D05DF210). El líder enseña la propuesta de
> implementación (PARADA 1) antes de lanzar el implementer.
>
> **PARADA 1 confirmada por el humano el 2026-09-28**, con un cambio de orden:
> **T0 ya NO bloquea el código** (T4, T5, T7 y T9 se implementan ya); bloquea la
> PUESTA EN PRODUCCIÓN: ni primera carga (T17) ni imagen nueva del job (T19)
> hasta que T0 salga bien. Si T0 enseña versiones cerradas que cambian, se para
> y se vuelve al humano. Motivo: el diseño relee toda versión de huella
> distinta, así que T0 mide el coste nocturno, no la corrección.

### Implementer (2026-09-28) · informe en `progress/impl_F-097.md`

Rama `feature/F-097-descompuestos-partidas`. Alcance: T1-T16 y T20, un commit
por tarea. T0, T17, T18 y T19 son MANUAL del humano (abajo, con su comando).

- [x] T1 · D12-D15 decididas según la recomendación (nada que devolver).
- [x] T2 · fase RED (cuatro ficheros `tests/test_f097_*.py`, trazas en el informe).
- [x] T3 · `obrparpre` con `incremental_column: null` (R29).
- [x] T4 · dominio `etl_sigrid/domain/descompuestos.py` (planificadores y espejo del troceado).
- [x] T5 · `PostgresClient.reemplazar_filas` y `FilaControl`.
- [x] T6 · `00_setup.sql`.
- [x] T7 · `IngestDescompuestosStep`.
- [x] T8 · `01_troceado.sql` y `02_lineas_coste.sql`.
- [x] T9 · `03_lineas_master.sql`.
- [x] T10 · `04_elementos.sql`, `05_cuadre.sql`, `06_views.sql`.
- [x] T11 · `BuildDescompuestosStep`, comandos y pipeline.
- [x] T12 · settings, esquemas, `.env.example` y listas cerradas de otros tests.
- [x] T13 · diccionario (version 37, `R-DESCOMPUESTO-ORIGEN`).
- [x] T14 · `ARCHITECTURE.md`, `CLAUDE.md` y `azure-apps` (commit local 85356e6, sin push).
- [x] T15 · fase VERDE: 5.914 passed, cobertura 99,2 % de 514 líneas cambiadas.
- [x] T16 · mutación: 20 evaluados, 16 muertos, 4 supervivientes con test nuevo.
- [x] T20 · `bash harness/init.sh` en verde (5.922 passed, cobertura 99,6 %).

Desviaciones menores y justificadas: en `progress/impl_F-097.md` (las juzga el
reviewer). La más visible: la clave de `descompuestos.lineas` lleva `obra_id`
(227 filas con `obride = 0` repiten partida con otra obra; medido).

#### Verificaciones MANUAL (humano), EN ORDEN. T0 bloquea la puesta en producción

1. **T0 · segunda toma de huellas** (solo lectura; un día laborable desde el
   2026-10-05, mejor tras los cierres de mitad de mes):
   `python progress/mediciones/F-097_comparar_huellas.py`
   -> imprime, por grupo (1 anterior a la vigente y no última / 2 vigente / 3
   posterior / 4 nueva / 5 obra sin vigente), cuántas versiones hay y cuántas
   cambian respecto a la toma del 2026-09-27. **Si el grupo 1 tiene alguna que
   cambia, el script dice PARAR: volver al humano** antes de T17. Anotar la
   tabla en `progress/impl_F-097.md`. (Informativo, no es T0: el 2026-09-28 la
   consulta del paso devolvió las 3.023 versiones iguales a la toma 1.)
2. **T17 · primera carga, fuera de la nocturna y del horario de oficina**
   (escritura contra Azure; mirar antes los créditos de CPU):
   `SELECT pg_size_pretty(pg_database_size(current_database()));` (antes), luego
   `python main.py ingest-descompuestos --sin-tope` -> `SUCCESS`, metadata con
   `versiones_releidas` ~3.023 y `versiones_fallidas` vacía (estimado 1,5-2 h);
   `python main.py build-descompuestos --sin-tope` -> `SUCCESS` (20-40 min sin
   medir); `python main.py timings --last 5`;
   `SELECT relname, pg_size_pretty(pg_total_relation_size(oid)) FROM pg_class WHERE relnamespace = 'descompuestos'::regnamespace AND relkind = 'r';`
   -> 2,5-4,2 GB en total; y el tamaño de la base, después.
3. **T18 · casos testigo y la noche siguiente**: C1-C4 de `progress/spec_F-097.md`
   (C1 `partida_id` 419079 -> ESTUDIO 10 / 134,35 y las mismas 10 en
   MASTER_INICIAL y MASTER_PRE_ABC; C2 377070 PLANIF_JO CUADRA 177,95 y ESTUDIO
   SUSTITUIDO_POR_PLANIFICACION; C3 ESTUDIO ~98.000, PLANIF_JO ~287.000; C4
   3.023 versiones y 1.616.461 filas). La noche siguiente:
   `python main.py timings --last 20` -> minutos de `ingest_descompuestos`
   (estimado 4-6) y `build_descompuestos`, y el `metadata` de la fila de
   `_meta.etl_runs` (releídas por motivo, aplazadas, MB).
4. **T19 · puertas, permisos, diccionario e imagen** (escrituras contra Azure):
   `python main.py check-declarados` (sale 0); `python main.py check-unicidad`
   (las claves de `descompuestos` sin contradicción); `python main.py
   check-relaciones`; `python main.py check-diccionario` (biyección exacta);
   `python main.py apply-grants` (la lista incluye `descompuestos`);
   `python main.py publicar-diccionario` (version 37); imagen nueva del job
   (tag fechado) para que `run-all` lleve los dos pasos; y en `mcp-bbdd`,
   `descompuestos` en `seguridad.esquemas_permitidos` de su `config/config.yaml`.

**Diccionario del árbol tras F-097 (version 37): 187 objetos, 1401 columnas,
85 de consumo** (once objetos nuevos en `descompuestos`: seis de consumo, las
dos tablas de estado y tres funciones). Sin publicar: `publicar-diccionario` es
escritura contra Azure y la lanza el humano (T19).

Spec-author en `feature/F-097-descompuestos-partidas`. Spec:
`specs/F-097-descompuestos-partidas/`. Mediciones y decisiones:
`progress/spec_F-097.md` (sección «DECISIONES DEL HUMANO (2026-09-27)» y
D12-D15 nuevas). Todo medido en solo lectura.

- Aplicado lo decidido: D1-D3, D6, D8-D11 como se recomendó; **D5: no se parte,
  el master ENTERO entra** (3.023 versiones, 2,14 GB); D4: todas las versiones,
  con v0, primera ABC y vigente marcadas; el `tiemod` de `obrparpre` entra (R29).
- **Diseño nuevo del master: incremental por versión** con un paso propio
  `ingest_descompuestos` y estado en el esquema `descompuestos`, que `--full` no
  trunca. Cada noche: huella de las 3.023 versiones (24 s), ámbito 3 entero, la
  vigente de cada obra (105 MB), las nuevas y las de huella distinta → 4-6 min.
  Primera carga MANUAL 1,5-2 h. Espacio 2,5-4,2 GB (disco al 47-49 %).
- **D7 queda sustituida por D12** (paso propio en vez de segunda entrada del
  YAML): ya no se toca la identidad de la ingesta ni la puerta de F-024.
- **Inmutabilidad de las versiones cerradas: NO demostrada del todo.** Las
  inserciones tardías en versiones cerradas (155 filas) nunca traen `des`; un
  `UPDATE` en sitio no se ve sin `tiemod`. Primera toma de huellas guardada en
  `progress/mediciones/`; **T0 (segunda toma en un día laborable desde el
  2026-10-05) BLOQUEA el incremental**: si cambia una versión cerrada, se para.
- Decisiones nuevas: **D12** vía de ingesta, **D13** origen `MASTER_PRE_ABC`
  para las versiones entre la v0 y la ABC, **D14** las otras 13 tablas con
  `tiemod` falso (ficha aparte), **D15** primera carga y tope nocturno de 300 MB.

## 2026-09-27 · F-056 · CERRADA (`done`, APROBADO en pasada 2) · el mayor y el plan de cuentas como arbol · DESPLEGADA Y VERIFICADA · FALTA LA LISTA BLANCA DE `mcp-bbdd`

> **2026-09-26 22:19-22:40 UTC** (autorizado por el humano: «la quiero en
> produccion ya»): imagen `r20260927-0019` desde `main` f5c6cd0 (el job pasa de
> `r20260926-1134`); `build-contabilidad` a mano SUCCESS en **301,7 s** (R35:
> setup 0,7 s, plan_cuentas 6,1 s / 78.974 filas, mayor 268,5 s / 2.166.701,
> saldos_cuenta_mes 26,4 s / 400.342) y `apply-grants`. C1 641 / 2009-01-31 /
> 2026-09-21 / 1.189.275,13; C2 5.345.557,80; C3 true; C4 0 filas.
> `check-declarados` 176/176; `check-unicidad` las claves de `contabilidad` OK
> (la unica rota sigue siendo la de F-051); `check-relaciones` 146 unen, 0 no
> unen. Diccionario **version 36** (hash 30af3f7b3e31, 176 objetos, 19 reglas),
> `check-diccionario` OK; MCP reiniciado (sirve la v36). **PENDIENTE: `mcp-bbdd`
> debe anadir `contabilidad` a su lista blanca**: hoy el MCP no lo expone.

Implementer en `feature/F-056-mayor-plan-contable` (desde `main` fe061b0).
`sdd=true`, rigor `critico`. Spec `specs/F-056-mayor-plan-contable/`, aprobada
por el humano el 2026-09-26 con D1-D8 segun la recomendacion (seccion
«APROBADA» de `progress/spec_F-056.md`). Diccionario: version 35 -> **36**.

- [x] T0 · D1-D8 decididas y todas con la recomendacion (nada que devolver).
- [x] T1-T21 y T25 · hechas, un commit por tarea (ver `tasks.md`). Mutacion:
  herramienta 12/12 muertos, sistematica 233/233 muertos
  (`progress/mutacion_F-056.md`). Informe: `progress/impl_F-056.md`.
- [ ] T22-T24 · verificaciones MANUAL (humano; escrituras contra Azure, tras el
  APROBADO). En orden, con su comando exacto y lo que debe salir:
  1. **Build y coste (T22, R35)**: `python main.py build-contabilidad` -> `SUCCESS`,
     filas ~79.000 (plan) + ~2,17 M (mayor) + ~400.000 (saldos). Tiempo:
     `python main.py timings --last 5` (estimado 4-6 min; la lectura sola, 126 s).
     Tamano: `SELECT relname, pg_size_pretty(pg_total_relation_size(oid)) FROM pg_class WHERE relnamespace = 'contabilidad'::regnamespace AND relkind = 'r';`
     -> ~1,2 GB en total; y `SELECT pg_size_pretty(pg_database_size(current_database()));`
     antes y despues (27 GB de 64 el 2026-09-26). Anotar el SKU del dia (hoy `Standard_B2s`).
  2. **C1** `SELECT count(*), min(fecha), max(fecha), sum(importe_saldo) FROM contabilidad.mayor WHERE empresa_id = 1 AND codigo_cuenta = '4308000197';`
     -> 641 / 2009-01-31 / 2026-09-xx / 1.189.275,13 (cifras del 26-09; se remiden).
  3. **C2** `SELECT sum(importe) FROM contabilidad.mayor m JOIN contabilidad.plan_cuentas p USING (cuenta_id) WHERE p.empresa_id = 1 AND p.codigo_cuenta LIKE '434%' AND m.ejercicio = 2026 AND m.clase_asiento <> 'CIERRE';`
     -> 5.345.557,80 (si no hay apuntes nuevos en la 434).
  4. **C3** `SELECT (SELECT count(*) FROM contabilidad.mayor) = (SELECT count(*) FROM raw.apu);`
     -> `true`.
  5. **C4** `SELECT cuenta_id FROM (SELECT COALESCE(cuenta_id, 0) cuenta_id, sum(importe_saldo) s FROM contabilidad.mayor GROUP BY 1) a FULL JOIN (SELECT cuenta_id, sum(importe_saldo) s FROM contabilidad.saldos_cuenta_mes GROUP BY 1) b USING (cuenta_id) WHERE a.s IS DISTINCT FROM b.s;`
     -> 0 filas (el `COALESCE` por la desviacion 1: la cuenta 0 de los saldos es el NULL del mayor).
  6. **Puertas y publicacion (T24)**: `python main.py check-declarados` -> sale 0
     (todo lo declarado existe); `python main.py check-unicidad` -> plan: PK y las
     dos claves alternativas sin contradiccion; `python main.py check-relaciones`
     -> las relaciones nuevas unen; `python main.py check-diccionario` -> biyeccion
     exacta; `python main.py apply-grants` -> la lista de esquemas incluye
     `contabilidad`; `python main.py publicar-diccionario` -> version 36; e imagen
     nueva del job nocturno (tag fechado) para que `run-all` lleve el paso.
  7. **`mcp-bbdd`** (otro repositorio): en `config/config.yaml`, bajo
     `seguridad.esquemas_permitidos`, anadir `- contabilidad` DETRAS de
     `- personal` (su `tests/test_f015_esquema_personal.py` exige que `personal`
     siga justo detras de `retenciones`); desplegar su imagen y reiniciar. Se
     comprueba con `listar_tablas('contabilidad')` -> las tres tablas. Sin eso el
     MCP rechaza el esquema «fuera del ambito».

Desviaciones respecto a la spec (justificadas; el reviewer las juzga):

1. **Clave de `saldos_cuenta_mes`: `(cuenta_id, empresa_id, ejercicio, mes)`,
   no `(cuenta_id, ejercicio, mes)`.** El design pide las dos cosas a la vez:
   PK sin empresa y «una sola fila por empresa y mes» para los 294 apuntes sin
   cuenta (`COALESCE(cuenta_id, 0)`). Medido en solo lectura el 2026-09-26: esos
   apuntes caen en 2-3 empresas el mismo mes en 19 meses, asi que la PK del
   design haria FALLAR el build la primera noche. Se cumple la frase del grano
   metiendo la empresa en la clave; para las cuentas reales no cambia nada (la
   empresa de la cuenta es la del asiento en el 100 %).
2. **El asiento se une con `LEFT JOIN`, no `JOIN`.** R13 manda «una fila por
   apunte, sin filtrar ninguna»; un `JOIN` es un filtro. Hoy es equivalente
   (0 apuntes sin asiento, medido) y la guarda de recuento de R14 sigue en pie.
3. La guarda `DO $$` de R14 corre en la MISMA transaccion que el `CREATE`
   (`execute_sql_file` ejecuta el fichero entero y hace rollback si falla): si
   salta, queda el mayor de la noche anterior, no una tabla a medias. Mejor que
   lo que suponia el design; el paso sale `FAILED` igual.

**Diccionario del arbol tras F-056 (version 36): 176 objetos, 1248 columnas,
79 de consumo** (tres tablas y la funcion de `contabilidad`). Sin publicar:
`publicar-diccionario` es escritura contra Azure y la lanza el humano.

## 2026-09-26 · F-112 · CERRADA (`done`, APROBADO en pasada 3) · la puerta de cobertura media contra `dev`, parada · QUEDAN LAS MANUAL DEL HUMANO

Implementer en `feature/F-112-cobertura-contra-main` (desde `main` fb52d96).
`sdd=false`, rigor `estandar`. Tareas derivadas de los `acceptance`:

- [x] T1 · Fase RED: tests offline de la base de la puerta (repositorio git de
  juguete: `dev` parada y `main` avanzada) y del alcance de una rama ya integrada.
- [x] T2 · `harness/alcance.py`: base configurada leida de `init.sh`,
  diagnostico de base rezagada y merge que integro una rama cerrada.
- [x] T3 · `cobertura.py`, `rutas_sensibles.py` y `mutacion.py` usan la base
  configurada y KO si mediria commits ajenos; `init.sh` pasa a `RAMA_BASE=main`.
- [x] T4 · Documentos del arnes (`reviewer.md`, `CONVENTIONS.md`).
- [x] T5 · Porte a `arnes-base` (commit local alli, sin push) y version.
- [x] T6 · Remedicion de F-107..F-110 contra `main` (worktrees desechables).
- [x] T7 · `init.sh` en verde, mutacion e informe `progress/impl_F-112.md`.

Decisión del humano sobre `dev` (2026-09-26): **opción B, se MANTIENE como
espejo de `main`**, que adelanta el humano tras cada cierre (el líder se lo
recuerda con el comando); ninguna feature nace de ella. Escrita en `docs/CONVENTIONS.md` (Git) y `.claude/agents/leader.md`
(Ramas). Review pasada 1: CHANGES_REQUESTED solo documental
(`progress/review_F-112.md`), atendido en esta sección y en esos dos ficheros.

### Verificaciones MANUAL (humano) de F-112

- [ ] **Primer adelantamiento de `dev` a `main`** (la pone al día de 552
  commits; no es fast-forward por sus dos commits propios). Lo hace el
  **humano** tras el cierre de F-112, merge y push; el líder solo se lo
  recuerda con este comando en cada cierre:
  `git checkout dev && git merge --no-ff main && git push origin dev && git checkout main`
- [x] **Las dos peticiones de `mcp-bbdd` que solo vivían en `dev`**
  (`a1a3df2`, `a1845db`: regla del aviso de las columnas `_raw` y orden de
  magnitud de `stg.presupuesto`, fichadas allí como F-057/F-058, números que en
  `main` son otras features): **rescatadas por el humano como F-114**, ya en
  `main` (`01193f1`). Texto original: `git show a1845db:harness/features.json`.
- [ ] **Actualización completa del arnés 1.7.7 -> 1.7.14** (trae además la
  1.7.8-1.7.10; el instalador pregunta por `CLAUDE.md`, `CHECKPOINTS.md`,
  `init.sh`, `CONVENTIONS.md`...), en una rama, desde `arnes-base`:
  `.\instalar_arnes.ps1 -Destino "C:\Users\pgris\PycharmProjects\datamart-seg-anual" -Modo actualizar -SoloDiff`
  y después `.\instalar_arnes.ps1 -Destino "C:\Users\pgris\PycharmProjects\datamart-seg-anual" -Modo actualizar`
- [ ] **Push de `arnes-base`** (commits locales en `main`, `2c3a7fe`..`aa8f85a`,
  este último con el `leader.md` genérico de la review):
  `git -C C:\Users\pgris\PycharmProjects\arnes-base push origin main`

Desviaciones: el `init.sh` inicial no se relanza (14-25 min): `main` quedo
verde en 42d4b05 al cerrar F-109 y fb52d96 solo anade la ficha de F-112 y el
registro de despliegue. Se ejecuta al final, tal cual.

## 2026-09-26 · F-109 · CERRADA (`done`, APROBADO en pasada 1) · el codigo de partida no es unico ni dentro de su obra · DESPLEGADA Y PUBLICADA

> **2026-09-26 ~09:37 UTC** (autorizado por el humano): imagen `r20260926-1134`
> desde `main` 42d4b05 (el job pasa de `r20260926-1028`); diccionario **version
> 35** publicado (hash 406d75e64217, 18 reglas, `check-diccionario` OK) y MCP
> reiniciado. Sin builds: F-109 solo cambia texto.

## 2026-09-26 · F-111 · SPEC LISTA (`spec_ready`) · nombres de escalon por el ancestro real, no por codigo

Spec-author en `feature/F-111-nombres-partida-por-ancestro` (desde `main`
42d4b05, worktree aparte). Spec en `specs/F-111-nombres-partida-por-ancestro/`
(requirements 140, design 250, 12 tareas); resumen en `progress/spec_F-111.md`.
Medido en solo lectura el 2026-09-26: 10.560 filas de niveles con algun escalon
con nombre ajeno (4.624 en obras con seguimiento); CI 156 filas de la dimension
(11 del seguimiento) y 117 del detalle (0444); 0 banderas INFRA cambian, 0
importes. Niveles pasa de 16,5 s a ~4,5 s de lectura.

**Decisiones que el humano valida ANTES de T1** (`design.md` §11): D1 fundir o
separar las fases de 0444/0517 en CI (consultar a Negocio; recomendado seguir
fundidas en F-111); D2 nombre de un grupo fundido (recomendado `A / B`); D3
recursivo con tope 40; D4 contraste del Arbol Presupuesto en Power BI; D5
version del diccionario; H1 heuristica `LIKE '%CI%'` (`AVDA_FRANCIA`).

## 2026-09-26 · F-109 · CERRADA (`done`, APROBADO en pasada 1) · el codigo de partida no es unico ni dentro de su obra · QUEDA DESPLEGAR Y PUBLICAR v35

Implementer en `feature/F-109-partidas-codigo-no-unico` (al dia con `main`
1ed4d6e). Spec APROBADA por el humano el 2026-09-26 (`progress/spec_F-109.md`,
seccion «APROBADA»): D1 (a) solo `partida_id`; **D2 con la redaccion aprobada**
(prohibido UNIR por obra + codigo; AGRUPAR por codigo se permite declarandolo;
ante el usuario, la ruta de capitulos); D3 documentar y fichado como F-111; **D4
version 35** (main esta en la 34); D5 solo texto. Ningun SQL se toca. Informe
final en `progress/impl_F-109.md`.

Desviaciones respecto a la spec (justificadas):
- **R16 / T5**: el test exige `version >= 35`, no `>= 33` (D4 aprobada: main ya
  esta en la 34 tras F-108 y F-110).
- **R10 / §5**: el texto de la regla es el aprobado por el humano, no el de
  `design.md` §5: se quita «Agrupar por codigo funde partidas distintas» como
  prohibicion y se escribe que agrupar es valido si se declara. Las cifras que
  pide R10 (5.202, 0437, 3.474.491,83) se mantienen.
- **Precondicion `init.sh`**: no se relanza al empezar (14-25 min); `main` estaba
  verde en f730acf (F-110) y la rama solo lleva el merge 1ed4d6e. Se ejecuta al
  final, tal cual.
- **Cifra de hoy**: la consulta de `design.md` §7.1 por el MCP (solo lectura,
  2026-09-26) da 5.203 / 8.934 / 159; las fichas citan la del 2026-09-25
  (5.202 / 8.933 / 158) con su fecha, que es la que tiene el desglose por causas.
- **Mutacion**: alcance vacio (solo YAML, Markdown y tests); la herramienta no
  escribe `progress/mutacion_F-109.md` a proposito.

T1-T8 y T10 hechas (commit por tarea). 23 tests de F-109 en verde. Queda T9
(MANUAL del humano: `publicar-diccionario` v35 y reinicio del MCP) y T11
(`init.sh`) hecha: 5.542 passed, 203 skipped en 773,54 s, ENTORNO LISTO, exit 0. Informe: `progress/impl_F-109.md`.

## 2026-09-26 · F-056 · SPEC ESCRITA (spec-author), `spec_ready` a falta de aprobacion · el mayor y el plan de cuentas como arbol

Rama `feature/F-056-mayor-plan-contable` (desde `main` 6e3fcb0). Spec en
`specs/F-056-mayor-plan-contable/` (requirements 140/150, design 205/250, T0-T25);
resumen, cifras y consultas de verificacion en `progress/spec_F-056.md`. Todo
medido en SOLO LECTURA (Postgres con `default_transaction_read_only` y
`sigrid-api` `leer_sql`), sin `.env` en el worktree.

Propuesta: esquema nuevo `contabilidad`, paso `build_contabilidad` tras
`build_personal`, tres tablas (`plan_cuentas`, `mayor`, `saldos_cuenta_mes`).
Hallazgo que corrige a F-066 y a las fichas de `raw`: `con.tip = 16` son los
GRUPOS del plan (= `cug`), `cua` son las auxiliares (`tip = 17`) y el arbol es de
prefijos dentro de la empresa. Caso testigo `1-4308000197`: 641 apuntes, saldo
1.189.275,13; la subcuenta 434 de 2026 reproduce al centimo la captura de Juan.

**Decisiones que el humano tiene que validar antes de T0** (detalle en
`design.md` §Riesgos y decisiones): D1 alcance por empresa (recomendado las 38);
D2 materializar el mayor (recomendado tabla, ~2-5 min/noche, ~0,9 GB); D3 objetos
de consumo (recomendado los tres, la vista por nodo a F-058); D4 `apa` fuera, a
F-061; D5 esquema nuevo, que exige cambiar la lista blanca de `mcp-bbdd`; D6 las
dos fechas publicadas y reformular el criterio 2 de la ficha; D7 arbol por
prefijo sin ingerir `cug`; D8 converger `retenciones` con el mayor en otra ficha.

## 2026-09-26 · F-110 · CERRADA (`done`, APROBADO en pasada 1) · fin de obra por el ultimo cuatrimestral + 1 mes · DESPLEGADA Y VERIFICADA

> **2026-09-26 ~08:30 UTC** (autorizado por el humano): imagen `r20260926-1028`
> desde `main` b40f012 (el job pasa de `r20260925-2144`); diccionario **version
> 34** publicado (hash c1256badcee3, `check-diccionario` OK); `build-retenciones`
> a mano SUCCESS en 94 s (`fin_obra` 31 s) y `apply-grants`; MCP reiniciado.
> Cifras tras el build, que cuadran con la spec: en las 922, INICIO_GARANTIA 198,
> ULTIMO_CUATRIMESTRAL_MAS_1_MES 36, sin fecha 688; sobre la viva, garantia 97 /
> 5.025.939,36, cuatrimestral 32 / 2.961.387,80, sin fecha 50 / 260.146,94;
> `1-0692` fin 31-03-2025, vence 31-03-2026 (VENCIDA), `ultimo_cierre` informativo
> 01-02-2026. Estados sobre el saldo contable: PENDIENTE 795 / 5,68 M, VENCIDA
> 1.819 / 3,94 M, SIN_FIN_OBRA 1.174 / 0,90 M, SIN_OBRA 476 / -1,74 M.

Implementer en la rama `feature/F-110-fin-obra-cuatrimestral` (desde `main`
79a4505, con F-108: el diccionario sube a la **34**). T0 hecha: F-095 `done` y la
aprobacion D1-D6 del 2026-09-25 constan aqui abajo y en `progress/spec_F-110.md`.
Tarea en curso y desviaciones: se anotan aqui; el informe final va en
`progress/impl_F-110.md`.

Decisiones de implementacion:
- R12 se prueba en dos tests: `test_f110_r12_*` (las tres informativas de
  Sigrid, verde antes de tocar el SQL, como pide T2) y
  `test_f110_r10_ultimo_cierre_no_interviene` (el `ultimo_cierre` fuera del
  fin, rojo antes). Asi T2 (`-k "r11 or r12 or r13"` verde antes) se cumple sin
  rebajar R12.

**Diccionario del arbol tras F-110 (version 34): 172 objetos, 1185 columnas,
76 de consumo** (las dos columnas nuevas de `retenciones.fin_obra`). Sin
publicar: `publicar-diccionario` es escritura contra Azure y la lanza el humano.

T0-T15 y T19 hechas (commit por tarea; `azure-apps` f087516). Verificado en
solo lectura el SELECT nuevo: 922 filas, 198/36/688 por fuente, viva 97/32/50
obras con las cifras exactas de `design.md`. Mutacion sistematica: 114/114
muertos (`progress/mutacion_F-110.md`). `init.sh` verde en `cab45cd` (5.519
passed). **Quedan T16-T18, MANUAL del humano**: build-retenciones +
apply-grants, check-*, publicar-diccionario (v34), reinicio del MCP y
despliegue de imagen; comandos en `progress/impl_F-110.md` §Lo que falta.
Segunda pasada de `bash harness/init.sh` en `f730acf` (con el informe ya
commiteado): 5.519 passed, 203 skipped en 765,82 s; COBERTURA 95,1 %; TAMANO
impl 194/220; ENTORNO LISTO, exit 0.

## 2026-09-25 · F-110 · SPEC APROBADA (`spec_ready`) · fin de obra por el ultimo cuatrimestral + 1 mes

**APROBADA por el humano el 2026-09-25**: D1 (A) ultima `Cuatrimestral` por
numero; D2 ultimo mes del cuatrimestral con importe planificado (ejemplo literal:
«el cuatrimestral de junio 26 puede tener planificada la obra hasta marzo 28;
entonces el dia a partir del que contar las retenciones seria el 30 de abril»);
D3 ultimo dia del mes siguiente; D4 (A); **D5 `ultimo_cierre` SE QUEDA como
columna informativa** (no interviene); D6 aceptado. Derivado de D5 (revocable):
se retira la guarda de `cierre` VACIA y se conserva la de existencia. Detalle en
la seccion «APROBADA» de `progress/spec_F-110.md`. Lo de abajo es la propuesta
tal como se presento.

Spec en `specs/F-110-fin-obra-cuatrimestral/`, escrita en la rama
`feature/F-110-fin-obra-cuatrimestral` (desde `main`, en un worktree aparte
mientras F-108 esta en el arbol principal y F-109 en otro worktree). Resumen,
cifras y consultas en `progress/spec_F-110.md`.

Lo que el humano tiene que saber antes de aprobar (medido en solo lectura el
2026-09-25): **ningun vencimiento pasa de VENCIDA a PENDIENTE hoy** (en las
obras en curso lo que se mueve es la fecha, +6,6 meses de media); **35 obras
con retencion viva (159.677,04 €) y 102 de saldo contable (643.734,57 €) se
quedan sin fecha**, casi todas cerradas antes de que hubiera cuatrimestrales; y
`1-0692` pasa a VENCIDA (43.476,54 €) porque su ultima cuatrimestral acaba en
2025-02. Decisiones abiertas D1-D6 con la recomendada en `design.md`: D1 ultima
`Cuatrimestral` por numero (o incluir Planif Inicial/ABC, +3 obras); D2 ultimo
mes con movimiento en coste o venta; D3 ultimo dia del mes siguiente; D4 leer
`mart.master_versiones_tipadas` + `stg.plan_mensual` sin tocar `depends_on`
(desaparece el desfase de una noche); D5 retirar `ultimo_cierre`; D6 confirmar
las consecuencias. `00_global.yaml` `version` en carrera con F-108/F-109.

## 2026-09-24 · F-108 · SPEC (historico; cerrada el 2026-09-25) · claves alternativas en el diccionario y en `check-unicidad`

## 2026-09-25 · F-109 · SPEC LISTA (`spec_ready`) · el codigo de partida NO es unico dentro de su obra

Spec en `specs/F-109-partidas-codigo-no-unico/`, escrita en la rama
`feature/F-109-partidas-codigo-no-unico` (desde `main` 323910f, en un worktree
aparte mientras F-108 sigue en el arbol principal). Ficha: `sdd: true`,
`spec_ready`. Medido en solo lectura el 2026-09-25: 5.202 pares, 8.933 filas de
mas, 158 obras. **Revisada el mismo dia con el analisis exhaustivo que pidio
el humano**: siete causas excluyentes que suman el total —contrato distinto
(637 + 175), expediente distinto (61), subarbol bajo otro capitulo (1.932),
raices paralelas (2.360), hermanas homonimas (28), copias identicas sin
explicar (9)—; lo que distingue las copias es el capitulo, no el contrato
(`(obra, contrato, codigo)` repite 4.437; `(obra, ruta)` 155). **Nada que ver
con F-052** (0 filas colapsadas) ni con la empresa (cada par, una ficha). Hoy ningun importe se duplica en el
repositorio (todo une por `partida_id`), pero unir por `(obra, codigo)` infla la
0437 x3,9; y los nombres de escalon de `v_pbi_dim_partida_niveles` y de la
dimension CI salen de otra partida en 10.593 filas. Propuesta: solo texto de
diccionario + regla dura + guardas offline; ningun SQL.

**PENDIENTE DEL HUMANO: D1-D5** (`progress/spec_F-109.md` y `design.md` §8):
D1 clave legible = ninguna, `partida_id` (recomendada); D2 regla
`R-PARTIDA-CODIGO-NO-UNICO` si; D3 arreglar los nombres en feature aparte; D4
version siguiente a `main` al fusionar; D5 los 2 codigos de solo espacios, solo
texto.

## 2026-09-24 · F-108 · SPEC LISTA (`spec_ready`) · claves alternativas en el diccionario y en `check-unicidad`

Spec en `specs/F-108-claves-alternativas/`, escrita en la rama
`feature/F-108-claves-alternativas` (desde `main`, en un worktree aparte
mientras F-095 sigue en el arbol principal). Ficha: `sdd: true`, `spec_ready`.
Opcion B del humano: `claves_alternativas` en la ficha; `check-unicidad` las
comprueba y avisa (no esta en `run-all`, asi que la nocturna no cambia); el
validador R5 las acepta como lado 1; las cinco relaciones de `compras` por
`clave_obra` pasan a `N:1`. Ningun SQL se toca.

**APROBADA por el humano el 2026-09-24 con D1-D5 recomendadas** (ver `progress/spec_F-108.md`); decisiones D1-D5
(NULL excluidos; KO de alternativa sale con 1; cuatro candidatas extra; `mcp-bbdd`
fuera; version 31 frente a F-095). Hallazgo H1, fuera de alcance:
`(obra_id, codigo_partida)` NO es unico en `stg.partidas` (5.203 pares
repetidos, 159 obras) y tres fichas dicen que si. Detalle en
`progress/spec_F-108.md`.

## 2026-09-25 · F-095 · CERRADA (`done`, APROBADO en pasada 2) · retenciones desde la contabilidad, por obra y con vencimiento desde el fin de obra · DESPLEGADA · QUEDAN M1-M6

> **DESPLEGADA el 2026-09-25 hacia las 00:35 UTC con el tag `r20260925-0233`**
> (desde `main` bc9dc4a; el job pasa de `r20260924-1500` a `r20260925-0233`).
> La nocturna del 25 ya estaba en marcha con `r20260924-1500` (F-107) y NO se
> ve afectada. M1-M6 (ingesta de `rac`, `build-retenciones`, cifras,
> `publicar-diccionario` v31) los lanza el lider a mano cuando esa nocturna
> termine; si no, los hace la nocturna del 26.

Rama `feature/F-095-retenciones-contabilidad-fin-obra`, reapuntada a `main`
(249b683) con `git branch -f` antes de sacarla: su unico commit (cd5f440, la
spec) ya estaba en `main`. `sdd: true`, rigor `critico`. Ficha a `in_progress`.

- **T0**: F-094 `done` (y su `01_movimientos.sql` ya traduce `obra_id` por
  `maestro.centros_coste`: el resto de F-045 esta hecho). F-091 sigue `pending`;
  el filtro `asiide <> 0` de `rac` lo acordo el humano en **H4** («acordado con
  F-091»): el enlace factura -> asiento de F-091 es justo la fila con `asiide`.
- T1-T22 y T26 hechas por el implementer (`tasks.md`); **T23-T25 son MANUAL
  del humano** (lista abajo). Informe: `progress/impl_F-095.md`.

**Diccionario del arbol tras F-095 (version 31): 172 objetos, 1183 columnas,
76 de consumo.** Sin publicar: `publicar-diccionario` es escritura contra Azure
y la lanza el humano (T25).

### Desviaciones respecto a la spec (justificadas)

1. **Censo 70 -> 71, no 68 -> 69**: la spec se escribio antes de F-102 y F-107.
   Se tocan `TOTAL_TABLAS` de `test_f066` y `test_f074` (el de `test_f080` ya
   era `>= 68`) y los tests de F-107 que clavaban 70 pasan a `>= 70`, igual que
   F-102 hizo con 69. Tambien `test_f047_steps.py`: su lista completa de
   ficheros existe para que anadir un sub-paso obligue a tocarla.
2. **SALDO_INICIAL como anti-join y no `NOT EXISTS`**: misma semantica
   («apertura sin cierre de la cuenta el ejercicio anterior»), pero dentro del
   `CASE` el `NOT EXISTS` no se hashea: el EXPLAIN (solo lectura) daba coste
   2,7e11 frente a 1,6e7. Medido: 0 cuentas violan R5.
3. **FACTURA estricta**: «todos los efectos con el mismo centro» cuenta un
   efecto SIN centro como otro valor (no se atribuye una factura a medias).
4. **Universo del cuadre**: `v_cuadre_proveedor` solo publica proveedores con
   saldo o viva >= 1 EUR (el universo del reparto de H7); SIN_EFECTOS_VIVOS y
   SIN_SALDO_CONTABLE usan el mismo umbral de 1 EUR que CUADRA.
5. **`empresa_id` y `clave_obra`** en `apuntes_contables`, `saldo_contable`,
   `fin_obra` y `v_retencion_contable_obra` (R-CODIGO-POR-EMPRESA, pedido por el
   lider); la regla replicada de `maestro.v_obra_fichas`, sin leerla.
6. **Orden de magnitud**: el vocabulario de `criterio` es cerrado
   (`test_f006_r10`), asi que el saldo contable va con `saldo_vivo` y el
   `retenciones.saldo_contable` en el concepto; se anade PRIMERO y el de 8,35 M
   de efectos se queda como detalle (lo exigen los tests de F-094).
7. **R-SIGRID-CON punto 3** gana `apu` (`apu.fec`, `apu.res`): el barrido de
   `test_f006_fuente_que_gobierna` lo exige al leerlos sin pasar por `con`.
8. **Fila de F-006 design.md** (inventario 172): el test de recuento lo exige.
9. **`test_f079` gana un GRUPO_D_F095** con las tres piezas que la spec deja
   fuera del consumo (`cuentas_proveedor`, `apuntes_contables`, `fin_obra`),
   cada una con su hecho: el test obliga a inventariarlas o subirlas.

### Diccionario v32 PUBLICADO el 2026-09-25 12:11 UTC (cifras de retenciones tras el primer build)

Refresco de texto de las fichas de F-095 (`progress/impl_cifras_retenciones_v32.md`):
hash 4f688ab53ad9, 172 objetos, `check-diccionario` OK y MCP reiniciado (sirve
la v32). Hallazgo escrito en la ficha: la fila sin obra de `saldo_contable` es
NEGATIVA (-1.739.408,96): sumar solo por obra da 10,52 M EUR frente a 8,78 M del
total. Juan Romero avisado por correo ese dia (sin detalle tecnico).

### F-095 · VERIFICACIONES HECHAS EL 2026-09-25 (lider, autorizado por el humano)

Tras la nocturna del 25 (verde, 00:00-03:49 UTC, imagen de F-107):
- **M1** antes: FERMALUX (1958815) `saldo_vivo` 64.201,96.
- **M2** `ingest --table rac --full`: 755.634 filas en 134 s; `check-raw-recuentos` OK.
- **M3** `build-retenciones` SUCCESS en 65 s (apuntes 49.520, saldo 6.468,
  fin_obra 922) y `apply-grants` SUCCESS.
- **M4** R5 0 cuentas; saldo contable 8.778.606,70; FERMALUX CUADRA
  64.201,96/64.201,96; categorias EXACTAS a H7: CUADRA 520 (5,08 M),
  EFECTOS_MAYOR 81, SIN_EFECTOS_VIVOS 81, CONTABILIDAD_MAYOR 41,
  SIN_SALDO_CONTABLE 38. `via_obra`: altas con obra **93,7 %** (la spec decia
  ~97 %), bajas **77,3 %** (spec ~77 %).
- **Fin de obra, DISTINTO de lo medido el 24-09, y por buena causa**: 198 obras
  con INICIO_GARANTIA y 150 con ULTIMO_CIERRE_MAS_1_MES (el 24-09: 146 / 200).
  `raw.obrctr` se reingirio esta noche: se estan dando de alta fechas de inicio
  de garantia en Sigrid (lo anticipo el humano en H1). Sobre la retencion viva:
  INICIO_GARANTIA **97 obras / 5,03 M EUR**, ULTIMO_CIERRE **67 / 3,12 M**, sin
  fecha **15 / 100.351,55** (el 24-09: 46 / 116 / 17). La ficha de
  `retenciones.yaml` (l. ~1270) aun cita 20,9 % + 76,1 %: cifra vieja, a
  remedir en la proxima feature que toque `retenciones`.
- **M5** `check-declarados` 172/172; `check-relaciones` 137 unen, 0 no unen;
  `check-unicidad` sin novedad (solo la rota de F-051); `publicar-diccionario`
  **version 31** (hash 0dbcbe259d45, 172 objetos) y `check-diccionario` OK; MCP
  reiniciado.
- **M6** desplegada ya (`r20260925-0233`).

### VERIFICACIONES MANUAL (humano) — F-095

Orden obligatorio: `rac` no existe todavia en `raw`; sin ella `build-retenciones`
falla en el sub-paso `apuntes`. Lanzar desde la rama o tras el merge.

- **M1 · ANTES (T23, solo lectura)**. Por `sigrid-api`: consulta K2 de
  `progress/spec_F-095.md` (`SELECT a.cenide, SUM(a.hab-a.deb) FROM apu a WHERE
  a.cueide=1958889 GROUP BY a.cenide`) -> suma 64.201,96; consulta B1 -> ~8,77 M
  (8.760.524,49 el 22-09; 8.775.052,87 medido en el datamart el 24-09). MCP:
  `SELECT saldo_vivo FROM retenciones.v_pbi_retencion_entidad WHERE
  sentido='PROVEEDOR' AND entidad_id=1958815` -> 64.201,96.
- **M2 · Ingesta (T24)**: `python main.py ingest --table rac --full` -> ~755 mil
  filas, ~1 min. Luego `python main.py check-raw-recuentos` -> `rac` OK (aplica
  el `where`).
- **M3 · Build (T24)**: `python main.py build-retenciones` -> SUCCESS; filas:
  `apuntes_contables` ~49.500, `fin_obra` 922 (= `raw.obr`). Despues
  `python main.py apply-grants` (el build suelto dropea vistas).
- **M4 · Cifras (T24)**, por SQL o MCP:
  - R5: `SELECT COUNT(*) FROM (SELECT cuenta_id FROM retenciones.apuntes_contables
    GROUP BY cuenta_id HAVING SUM(importe) <> SUM(importe) FILTER (WHERE clase IN
    ('ALTA','BAJA','SALDO_INICIAL'))) x` -> 0.
  - `SELECT SUM(saldo) FROM retenciones.saldo_contable` -> ~8,77 M (= B1 ± deriva).
  - `SELECT * FROM retenciones.v_cuadre_proveedor WHERE proveedor_id=1958815` ->
    CUADRA, 64.201,96 / 64.201,96; y sus filas de `saldo_contable` suman lo mismo
    (obras 0629/0635/0631/0650 contra K2 en lo que venga por APUNTE).
  - `SELECT via_obra, clase, COUNT(*), SUM(importe) FROM
    retenciones.apuntes_contables GROUP BY 1,2` -> altas con obra ~97 %, bajas
    ~77 % (spec); anotar la cifra real en la ficha si difiere.
  - `SELECT categoria, COUNT(*), SUM(saldo_contable) FROM
    retenciones.v_cuadre_proveedor GROUP BY 1` -> cerca de H7 (520/81/38/41/81).
  - `SELECT fuente_fin_obra, COUNT(*) FROM retenciones.fin_obra GROUP BY 1` ->
    146 INICIO_GARANTIA y 200 ULTIMO_CIERRE_MAS_1_MES en las 922 (medido 24-09
    con el SELECT en solo lectura); sobre el vivo, 46 / 116 / 17 obras.
- **M5 · Puertas (T25)**: `python main.py check-declarados`, `check-unicidad`,
  `check-relaciones`, `check-diccionario` -> verdes; MCP: «que retenciones tengo
  de los proveedores de la obra 0635 y cuando vencen» -> responde desde
  `v_retencion_contable_obra` (por `clave_obra`). Despues `python main.py
  publicar-diccionario` (escritura contra Azure: la autoriza el humano).
- **M6 · Despliegue**: nueva imagen con tag fechado; sin ella la nocturna no
  ingiere `rac` ni construye nada de esto (memoria «el repositorio en verde no
  es produccion»).

## 2026-09-24 · F-107 · CERRADA (`done`, APROBADO en pasada 2) · contrapartidas del recurso y catalogo de cuentas analiticas · DESPLEGADA · QUEDAN LAS MANUAL

> **DESPLEGADA el 2026-09-24 a las 13:02 UTC con el tag `r20260924-1500`**
> (construida desde `main` b483e49; el job pasa de `r20260924-0915` a
> `r20260924-1500`). Build a mano pendiente del humano: primero
> `ingest --table caa --full`, luego `build-maestros` y `build-personal`.

Rama `feature/F-107-contrapartidas-cuentas-analiticas` (desde `main` con F-101 y
F-102). `sdd: false`, rigor `estandar`. `bash harness/init.sh` en verde al
arrancar (5.246 passed, cobertura 94,7 %). Tareas derivadas de los `acceptance`:

**Diccionario del arbol tras F-107 (version 30): 165 objetos, 1098 columnas,
73 de consumo** (+2 fichas: `raw.caa` y `maestro.cuentas_analiticas`, de
consumo; +2 columnas en `personal.recursos` y +1 en `personal.partes_lineas`).

- [x] T1 tests en fase RED (`tests/test_f107_contrapartidas_cuentas.py`)
- [x] T2 ingesta de `caa` (censo 69 -> 70) y ficha `raw.caa`
- [x] T3 `personal.recursos` gana las dos contrapartidas y su ficha
- [x] T4 `maestro.cuentas_analiticas` (06, ultimo sub-paso) y su ficha
- [x] T5 relaciones, regla, version 30 del diccionario y ARCHITECTURE
- [x] T6 `azure-apps/datamart_seg_anual.md` (commit local alli, `6af6e2c`, sin push)
- [x] T7 informe (`progress/impl_F-107.md`), lista MANUAL y `init.sh` en verde

**AMPLIACION (decision del humano, 2026-09-24, reviewer parado)**: la cuenta
analitica de cada linea de parte entra en F-107.

- [x] T8 tests en fase RED de la ampliacion (`test_f107_r5_*`)
- [x] T9 `personal.partes_lineas` gana `cuenta_analitica_id` (`hmores.caaide`)
- [x] T10 ficha, relaciones, `acceptance` de F-107, `BACKLOG.md`, ARCHITECTURE
- [x] T11 `azure-apps` (commit local), informe («Ampliacion») e `init.sh` en verde

**Decisiones y desviaciones** (detalle en `progress/impl_F-107.md`):
- Nombres `codigo_cuenta` / `descripcion_cuenta` (patron `codigo_centro`,
  `codigo_obra` de `maestro`); `codigo_cuenta_padre` y `descripcion_cuenta_padre`
  se anaden porque el padre es un `cag` NO ingerido y su id solo no se traduce.
- `partida_presupuestaria_id` se publica aunque vale 0 en las 184.234 filas.
- `personal.partes_lineas` gana `cuenta_analitica_id` por decision del humano
  (ampliacion): la cuenta de CARGO de la linea, no la contrapartida.
- El guarda `test_f057_r13_no_usa_centro_de_coste` se estrecha: descuenta la
  unica proyeccion literal `NULLIF(r.cenconide, 0) AS
  centro_coste_contrapartida_id`; cualquier otro uso sigue en rojo.

### F-107 · verificaciones MANUALES del humano (necesitan BBDD; en este orden)

**ORDEN DE DESPLIEGUE, antes de nada**: `maestro.cuentas_analiticas` lee
`raw.caa`, que crea `ingest_raw`. La nocturna ingiere antes de construir. Un
`build-maestros` a mano ANTES de la primera ingesta con esta version falla en
`06_cuentas_analiticas.sql` (el ultimo sub-paso; las otras seis vistas si se
construyen). Antes de un build a mano: `python main.py ingest --table caa --full`.
`build-personal` no gana dependencias (`raw.res` y `raw.hmores` ya se
ingieren; `hmores.caaide` ya esta en `raw`). Y la imagen
del job tiene que ser la nueva (memoria: «el repositorio en verde no es
produccion»).

- **VERIFICADO EL 2026-09-24** (build a mano del humano; resto, lider en solo
  lectura desde un worktree limpio de `main`): M1 `raw.caa` 184.234; M2
  2.619/1.979/1.979/8/847; M3 184.234/184.234/184.234/163.247; M4 las tres
  cuentas de Juan traducidas (padres `00000.CIMO` y `00000.CICO`); M5 0 y 0;
  M5b 331.002/310.552/3.782/0; M6 165/165 declarados, 132 relaciones unen y 0
  no unen (dos AVISO de cobertura escasa en las inversas catalogo -> recursos y
  -> tipos de hora: legitimas, el catalogo tiene 184.234 cuentas), unicidad
  sin novedad (solo la rota de F-051); M7 version 30 publicada (hash
  2ce19a432132, 165 objetos) y `check-diccionario` OK; M8 MCP reiniciado.
- **M1** · `python main.py ingest --table caa --full` y luego
  `python main.py check-raw-recuentos` -> `caa` OK con **~184.234** filas.
- **M2** · `python main.py build-personal`; luego
  `SELECT count(*), count(centro_coste_contrapartida_id), count(cuenta_analitica_contrapartida_id), count(DISTINCT centro_coste_contrapartida_id), count(DISTINCT cuenta_analitica_contrapartida_id) FROM personal.recursos;`
  -> **2.619 / 1.979 / 1.979 / 8 / 847** (medido el 2026-09-24 en solo lectura
  sobre el SELECT del build).
- **M3** · `python main.py build-maestros`; luego
  `SELECT count(*), count(DISTINCT cuenta_analitica_id), count(DISTINCT (empresa_id, codigo_cuenta)), count(DISTINCT codigo_cuenta) FROM maestro.cuentas_analiticas;`
  -> **184.234 / 184.234 / 184.234 / 163.247** (medido en Sigrid el 2026-09-24;
  ±altas del dia).
- **M4** · `SELECT cuenta_analitica_id, codigo_cuenta, descripcion_cuenta, codigo_cuenta_padre FROM maestro.cuentas_analiticas WHERE cuenta_analitica_id IN (496869, 496923, 496935) ORDER BY 1;`
  -> `00000.CIMO02` JEFE DE OBRA (padre `00000.CIMO`), `00000.CICO01`
  COMBUSTIBLES-GASOIL y `00000.CICO13` TELEFONO MOVIL (padre `00000.CICO`).
- **M5** · casamiento:
  `SELECT count(*) FROM personal.recursos r LEFT JOIN maestro.cuentas_analiticas c ON c.cuenta_analitica_id = r.cuenta_analitica_contrapartida_id WHERE r.cuenta_analitica_contrapartida_id IS NOT NULL AND c.cuenta_analitica_id IS NULL;`
  -> **0**; la misma con `personal.recursos_tipos_hora.cuenta_analitica_id` -> **0**.
- **M5b** · la cuenta de la linea (ampliacion), tras `build-personal` y
  `build-maestros`:
  `SELECT count(*), count(l.cuenta_analitica_id), count(DISTINCT l.cuenta_analitica_id), count(*) FILTER (WHERE l.cuenta_analitica_id IS NOT NULL AND c.cuenta_analitica_id IS NULL) FROM personal.partes_lineas l LEFT JOIN maestro.cuentas_analiticas c ON c.cuenta_analitica_id = l.cuenta_analitica_id;`
  -> **~331.002 / ~310.552 / ~3.782 / 0** (medido el 2026-09-24 en solo
  lectura sobre `raw.hmores` de produccion y en Sigrid). Y el sub-paso
  `partes_lineas` de `build_personal` en el log (`_meta.etl_runs`): del orden
  de hoy (~9 s); el SELECT medido en solo lectura pasa de 3,05-3,13 s a
  3,06-3,21 s.
- **M6** · `python main.py check-declarados`, `check-relaciones` (8 relaciones
  nuevas, todas unen) y `check-unicidad` (`maestro.cuentas_analiticas` unica
  por `cuenta_analitica_id`): sin errores nuevos.
- **M7** · `python main.py publicar-diccionario` -> **version 30**, 165
  objetos, 1098 columnas; y `check-diccionario` OK. Escritura contra Azure:
  **la lanza el humano**.
- **M8** · reiniciar el servidor MCP (`mcp-bbdd`), que cachea el diccionario.

## 2026-09-24 · F-102 · CERRADA (`done`, APROBADO en pasada 2) · QUEDAN T16 DEL HUMANO Y EL DESPLIEGUE

> Pendiente de decision del humano (no bloquea): vigilancia permanente de
> `clave_obra`/`clave_recurso` en base (A indice unico, B claves alternativas en
> `check-unicidad` -recomendada-, C solo la comprobacion manual).

Spec APROBADA en `specs/F-102-obra-duplicada-empresa-28/` (17 tareas).
`bash harness/init.sh` en verde al arrancar (5.113 passed, cobertura 94,7 %).
Informe del implementer: `progress/impl_F-102.md`.

**Diccionario del arbol tras F-102 (version 29): 163 objetos, 1083 columnas,
72 de consumo** (+2 fichas: `maestro.v_obra_fichas`, de consumo, y `raw.auxemp`).
- **Desviacion 5 (justificada)**: `maestro.v_obra_fichas` va con
  `consumo_recomendado: true` y no «no recomendada» (design §3): F-079 reserva
  el `false` a objetos rotos, vacios o de instrumentacion, y
  `test_f079_r3_el_inventario_de_lo_que_no_se_toca_esta_completo` lo exige.
  La descripcion enruta a `maestro.obras` para el contexto de una obra.

- **Hechas T1-T15 y T17** (`bash harness/init.sh` en verde: 5.246 passed,
  cobertura 94,7 %). Informe: `progress/impl_F-102.md`. **Pendiente**: T16,
  MANUAL del humano (abajo), y el push de la rama y de `azure-apps`.
- **Desviacion 6 (declarada; la vigilancia permanente la decide el humano)**:
  `check-unicidad` NO vigila `clave_obra` ni `clave_recurso`. Sale de la
  `clave_negocio` de cada ficha (`unicidad_sql.consultas_de_unicidad`), y esa
  sigue siendo `[obra_id]` / `[recurso_id]`; la spec prometia «`check-unicidad`
  en la base» (`design.md` §6). Hoy la unicidad de las claves la vigilan el
  test de su construccion (R6, R26) y, en la base, **solo** las consultas
  `count(DISTINCT ...)` de M1 y M6. Caminos para vigilarla siempre (NO
  implementados): un indice unico en `personal.recursos (clave_recurso)`, o que
  el validador de F-006 admita claves alternativas (resolveria tambien la
  desviacion 4).

### F-102 · DESPLEGADA el 2026-09-24 ~07:17 UTC con el tag `r20260924-0915`

Construida desde `main` 86732fb; el job pasa de `r20260923-1605` a
`r20260924-0915`. La nocturna del 24 (00:00-04:06 UTC) corrio en verde con la
imagen de F-101 (`r20260923-1605`): primera noche de F-101, OK. La primera
nocturna con F-102 es la del 25-09, salvo que se construya a mano antes
(respetando el ORDEN de abajo).

### F-102 · T16 HECHA el 2026-09-24 (builds a mano del humano; resto, lider)

- **M1** 922/922 · **M2** 0 filas · **M3** 0581, 0606, 0671, 0720 · **M4** 1/57/48
  · **M5** 1.884/0 · **M6** 2.619/2.619 (+4 y +1 sobre ayer: altas en Sigrid).
  MO/0009 sale como 1-, 18-, 27- y 28-MO/0009, cada uno con su empresa.
- **M7** `check-declarados` 163/163 OK; `check-relaciones` 127 unen, 0 que no
  unen; `check-unicidad` sin novedad (la unica rota sigue siendo
  `cierre.v_pbi_planif_vs_real`, F-051).
- **M8** `publicar-diccionario` version 29 (hash 4d4518295c3b, 163 objetos,
  1.083 columnas, 17 reglas) y `check-diccionario` OK.
- **M9** reinicio del MCP: lo lanza el humano.

### F-102 · T16, verificaciones MANUALES del humano (necesitan BBDD; en este orden)

**ORDEN DE DESPLIEGUE, antes de nada**: `maestro.obras` y `personal.recursos`
leen `raw.auxemp`, que crea `ingest_raw`. La nocturna ingiere antes de
construir; un `build-maestros` o `build-personal` a mano ANTES de la primera
ingesta con esta version falla por `raw.auxemp` inexistente (lanzar antes
`python main.py ingest --table auxemp --full`). Y las vistas de `compras` leen
`maestro.v_obra_fichas` sin depender de `build_maestros`: si la PRIMERA noche
se salta `build_maestros` (porque falla `build_stg`), la vista no existe aun y
`build_compras` falla en `03_views.sql`; a partir de la segunda noche persiste.

Tras la primera nocturna con la imagen nueva:

- **M1** · `SELECT count(*), count(DISTINCT clave_obra) FROM maestro.obras;`
  -> **922 / 922** (el 2026-09-23). Es la UNICA comprobacion en base de que
  `clave_obra` es unica (desviacion 6).
- **M2** · `SELECT codigo_obra FROM maestro.obras WHERE es_ficha_principal GROUP BY 1 HAVING count(*) > 1;`
  -> **0 filas**.
- **M3** · `SELECT m.codigo_obra FROM maestro.obras m JOIN stg.obras s USING (codigo_obra) WHERE m.es_ficha_principal AND m.obra_id <> s.obra_id;`
  -> exactamente **0581, 0606, 0671, 0720** (F-106).
- **M4** · `SELECT empresa_id, count(*), count(dir1) FROM maestro.obras WHERE es_ficha_principal AND codigo_obra ~ '^[0-9]{4}$' AND codigo_obra >= '0672' GROUP BY 1;`
  -> **1 / 57 / 48** (la cifra de Administracion).
- **M5** · `SELECT count(*) FILTER (WHERE empresa_id <> 1), count(*) FILTER (WHERE obra_id IS NOT NULL AND clave_obra IS NULL) FROM compras.v_pbi_proveedor_obra;`
  -> **1.880 / 0**.
- **M6** · `SELECT count(*), count(DISTINCT clave_recurso) FROM personal.recursos;`
  -> **2.618 / 2.618**. Unica comprobacion en base de `clave_recurso`.
- **M7** · `python main.py check-unicidad`, `python main.py check-relaciones` y
  `python main.py check-declarados`: sin errores nuevos atribuibles a F-102
  (R30). Recordatorio: `check-unicidad` NO mira las dos claves nuevas.
- **M8** · `python main.py publicar-diccionario` (version 29): escritura
  contra Azure, **la lanza el humano**.
- **M9** · reiniciar el servidor MCP (`mcp-bbdd`), que cachea el diccionario
  hasta reiniciar.
  `azure-apps`: commits `511ffff` y `4a14173` (locales, sin push).
- **T15 verificado en solo lectura**: el cuerpo de `personal.recursos` (con
  `raw.auxemp` simulado) da 2.618 filas, 2.618 `recurso_id`, 2.618
  `clave_recurso`, 2.504 codigos y 119 recursos de fuera de la empresa 1.
- **T14**: F-101 `done` y en `main`; `main` habia avanzado (despliegue de F-101
  y prioridades F-095/F-106, solo papeleo) y se fusiono en la rama (merge
  `ecf675c`, `BACKLOG.md` regenerado). `personal.partes` entra en el ambito de
  `R-CODIGO-POR-EMPRESA`. `version` (28 -> 29) y `TOTAL_TABLAS` (68 -> 69) ya
  sumaban sobre `main`. `azure-apps`: commit `511ffff` (local, sin push).
- **Desviacion 4 (justificada)**: la relacion `clave_obra ->
  maestro.obras.clave_obra` de las cinco vistas de `compras` se declara `N:N`
  y no `N:1` (R22), con el `porque` diciendo que DE HECHO es N:1 (922 claves
  para 922 fichas). El validador del diccionario (R5 de F-006,
  `_es_unica_por`) solo acepta el lado «1» sobre la clave de negocio entera o
  una `clave_sustituta`; la de `maestro.obras` es `obra_id`, y marcar
  `clave_obra` como sustituta seria falso (y `check-unicidad` la daria por
  garantizada). Cambiar la clave de negocio de `maestro.obras` romperia todas
  las relaciones N:1 que apuntan a su `obra_id`.
- **Tests de otras features tocados (sin cambiar lo que vigilan)**:
  `test_f080_diccionario.py` (la lista de columnas de `v_control_forma_pago`
  gana las dos de F-102), `test_f080_ingesta.py` (el censo es 69 y las tres de
  F-080 siguen contadas), `TOTAL_TABLAS` de F-066 y F-074 a 69. Las cifras de
  direccion de F-073 (33,1 %...) se conservan en las fichas como historia.
  `specs/F-006-mcp-azure/design_detalle.md` gana su enmienda (163 objetos).
- **Desviacion 3 (justificada)**: en `v_pbi_proveedor_obra` (y por coherencia
  en `v_pbi_partida_coste`) la empresa y la clave se unen ANTES de agregar y se
  agrupan con el resto, no «sobre el resultado ya agregado» (R21). La puerta de
  F-006 `test_f006_r2_control_el_group_by_se_lee_donde_se_puede_leer` exige
  leer el `GROUP BY` de esas dos vistas en el nivel 0 para comprobar que la
  clave de negocio cabe en el; con el agregado en una subconsulta deja de
  leerlo. El grano no cambia (`maestro.v_obra_fichas` tiene una fila por
  `obra_id` y las dos columnas dependen solo de el): 45.185 y 118.415 filas,
  las mismas que la vista publicada, medido en solo lectura.
- **T6 verificado en solo lectura (2026-09-23)**: el cuerpo nuevo de las cinco
  vistas de `compras`, ejecutado como consulta, da las MISMAS filas que la vista
  publicada (19.024 / 45.185 / 120.415 / 118.415 / 81.665), 0 filas con obra y
  sin clave, 0 con clave y sin obra; filas de otra empresa: 495 / 1.880 / 2.946
  / 3.554 / 1.774.
- **T5 verificado en solo lectura**: el cuerpo de `maestro.obras` (con
  `raw.auxemp` simulado, aun no ingerida) da 922 filas, 922 `obra_id`, 922
  `clave_obra`, 846 principales.
- **T3 (MANUAL de lectura, hecha 2026-09-23, sesion `read_only`)**: el cuerpo
  de `maestro.v_obra_fichas` como consulta da 922 fichas / 922 claves / 846
  principales / 846 codigos; difiere de `stg.obras` exactamente en 0581, 0606,
  0671 y 0720; 0 codigos con dos principales; 0672+ de cuatro digitos: 57
  principales de la empresa 1 con 48 `dir1`; 310 de 846 principales con `dir1`;
  103 fichas de la 28 con 0 `dir1` y 0 cliente; 59 fichas apuntan a otra, 11 de
  codigos administrativos (CM 1, CP 4, GG 4, POSTV2 1, VAR 1).
- **Desviacion 1 (justificada)**: `maestro.v_obra_fichas` se crea en
  `sql/maestro/00_setup.sql` y no en `01_obras.sql`. `tests/test_f073_sql.py`
  lee las columnas de `maestro.obras` del PRIMER `CREATE OR REPLACE VIEW` de
  `01_obras.sql` (`test_f073_r18_*`): una vista antepuesta alli rompe esos
  guardas, y T5 exige `pytest tests/test_f073_sql.py` en verde sin tocarlo.
  `00_setup.sql` corre antes en el mismo paso, lee solo `raw` y no se dropea.
- **Desviacion 2 (justificada)**: `num_cierres` se cuenta con `raw.obrfas`
  agregado por `obride` y `LEFT JOIN` (mismo valor) en vez de la subconsulta
  correlacionada del diseno: medido en solo lectura, 22 ms frente a 529 ms, y
  la vista la leen las cinco vistas de `compras` en cada consulta.

## 2026-09-23 · F-101 · CERRADA (`done`, APROBADO en pasada 2) · QUEDAN M1-M10 DEL HUMANO Y EL DESPLIEGUE

HOTFIX de F-057. Spec en `specs/F-101-cabecera-del-parte/`, aprobada el
2026-09-23 con las cuatro recomendaciones (D-3 si a `hmores.tex`, D-8 opcion
A, D-9 se publica `precio_venta`, D-1 `obra_cabecera_id` /
`centro_coste_cabecera_id`); el usuario creador del parte (`dbo.log`) es
**F-105**. Cifras de la spec: `progress/spec_F-101.md`. Implementacion y sus
siete desviaciones justificadas (todas ACEPTADAS por el reviewer):
**`progress/impl_F-101.md`**. Review pasada 1: **`progress/review_F-101.md`**
(pasada 1 CHANGES_REQUESTED, tres cambios sin tocar SQL; **pasada 2 APROBADO**,
5.113 passed, cobertura 94,7 %). Pendiente del humano: M1-M10 (M9 primero),
push de `azure-apps` y el despliegue. Nota del reviewer, no bloqueante:
`design.md:195` y R16 de `requirements.md` conservan la premisa original.

**Decisiones del humano sobre la review (2026-09-23):**
1. `hmores.tex` tambien queda en `raw.hmores`, legible por
   `mcp_sigrid_dm_ro`: **opcion (b), exposicion ACEPTADA por escrito**, no se
   revoca nada. Atenuantes: el servidor MCP no expone `raw` en su lista blanca
   y el rol ya lee nombres en `raw.con.res`. Corregidas las frases que decian
   que el texto vive solo en `personal`.
2. El nombre de persona sacado de `hmores.tex` que estaba en la spec se
   redacta con un commit nuevo; **el historial no se reescribe** (el literal
   sigue en commits anteriores a 0ea8358).

**Diccionario del arbol tras F-101 (version 28): 161 objetos, 1054 columnas,
71 de consumo** (+3 fichas: `partes`, `recursos_tipos_hora`,
`fn_fecha_serie`). `azure-apps`: commits 87dc629 y 953e9fb, sin push.

### F-101 · VERIFICACIONES HECHAS EL 2026-09-23 (todas en verde)

- **M9** (humano, 13:18 UTC): `ingest --table hmores --full` en 131,2 s (lectura
  de Sigrid ~56 s para 331.002 filas; 65 s de firma de origen); anade `tex` a
  `raw.hmores`. Sin pasada de contraste sin `tex`: se da por buena (+0,27 %).
- **M1** (humano): `build-personal` 6 sub-pasos en `success`; `partes` 6.886,
  `recursos_tipos_hora` 8.959 (`reshor` de la ingesta de la madrugada).
- **M2-M6** (lider, solo lectura): 6.886/6.258; 647/541/5.698; 14 partes y 615
  lineas; 0 sin `codigo_parte`; DIA 5.648, UD 1.804, HORA 839, MES 665,
  DESCONOCIDA 3; 2.037/3/2.032; desfase 156.821 de 279.094 (56,2 %). 13.391
  lineas con `texto_linea`. MO/0306 no tiene desfase (un precio, el de la ficha).
- **M7** (lider): `check-declarados` 161/161 OK; `check-relaciones` 119 unen,
  0 que no unen; `check-unicidad` las cuatro claves de `personal` OK; la unica
  rota es `cierre.v_pbi_planif_vs_real` (204 combinaciones), preexistente: F-051.
- **M8/M10** (lider, autorizado por el humano): `publicar-diccionario` version
  28 (hash 414ea8c4aaf4, 161 objetos, 1.054 columnas) y `check-diccionario` OK.
- **DESPLEGADA el 2026-09-23 a las 14:07 UTC con el tag `r20260923-1605`**
  (construida desde `main` 080e2b5 en un worktree limpio; el job
  `caj-datamart-seg-dev` pasa de `r20260922-2350` a `r20260923-1605`). Queda
  comprobar que la nocturna del 24-09 corre en verde con esa imagen.

### F-101 · Verificaciones MANUALES del humano (necesitan BBDD; en este orden)

**M9 va PRIMERO**: hasta que `raw.hmores` tenga `tex` (lo anade la ingesta con
`ADD COLUMN`), `02_partes_lineas.sql` falla en `l.tex`. La nocturna ya ingiere
antes de construir; un `build-personal` a mano, no.

- **M9** · coste de ventana de `hmores.tex`: cronometrar
  `python main.py ingest --table hmores --full` con la configuracion de `main`
  (sin `tex`) y con la de esta rama (con `tex`), y anotar los dos tiempos.
- **M1** · `python main.py build-personal`: los seis sub-pasos en `success`,
  `personal.partes` ~6.886 filas y `personal.recursos_tipos_hora` ~8.968.
- **M2** · `SELECT COUNT(*), COUNT(DISTINCT codigo_parte) FROM personal.partes;`
  -> **6.886 / 6.258**; y
  `SELECT estado, COUNT(*) FROM personal.partes GROUP BY estado;` ->
  **En registro 647 / Cerrado 541 / Imputado 5.698**.
- **M3** · `SELECT COUNT(*) FROM personal.partes WHERE lineas_en_otra_obra > 0;`
  -> **14**; `SELECT SUM(lineas_en_otra_obra) FROM personal.partes;` -> **615**.
- **M4** · `SELECT COUNT(*) FROM personal.partes_lineas WHERE codigo_parte IS NULL;`
  -> **0**.
- **M5** · `SELECT unidad, COUNT(*) FROM personal.recursos_tipos_hora GROUP BY unidad;`
  (sin nula, 3 en `DESCONOCIDA`); y
  `SELECT COUNT(*) FILTER (WHERE precio_coste <> 0), COUNT(*) FILTER (WHERE precio_venta <> 0), COUNT(*) FILTER (WHERE es_por_defecto) FROM personal.recursos_tipos_hora;`
  -> **2.037 / 3 / 2.032**.
- **M6** · el desfase de Juan:
  `SELECT COUNT(*) FILTER (WHERE l.precio <> t.precio_coste), COUNT(*) FROM personal.partes_lineas l JOIN (SELECT DISTINCT ON (recurso_id, tipo_hora_id) recurso_id, tipo_hora_id, precio_coste FROM personal.recursos_tipos_hora ORDER BY recurso_id, tipo_hora_id, reshor_id) t USING (recurso_id, tipo_hora_id) WHERE l.precio <> 0 AND t.precio_coste <> 0;`
  -> alrededor de **156.819 / 279.034 (56,2 %)**; mirar el recurso MO/0306.
- **M7** · `python main.py check-declarados`, `python main.py check-unicidad` y
  `python main.py check-relaciones` en verde, sin anadir nada a
  `config/objetos_pendientes.yaml`.
- **M8** · `python main.py check-diccionario` en biyeccion.
- **M10** · `python main.py publicar-diccionario` (version 28; escritura contra
  Azure, solo el humano).

## 2026-09-22 · F-094 DESPLEGADA (tag `r20260922-2350`)

Imagen **`acralbaranesdev.azurecr.io/datamart-seg-anual:r20260922-2350`**,
publicada y confirmada en el job con `az containerapp job show`: imagen correcta,
cron intacto (`0 0 * * *`), 1 reintento, timeout 25.200 s. Sustituye a
`r20260922-1158` (F-057). **Ojo con la cabecera de `85_update_job.ps1`**: anuncia
un tag calculado con la hora (`r20260922-2353`) que NO existe; el bueno es el que
dice «Imagen nueva» y el que confirma `job show`.

`main` con los cuatro merges pasa `init.sh` con **5.043 tests en verde** (4 h 17
min, maquina compartida con los subagentes); el unico KO es la regla «no se
trabaja en main», esperable.

**La nocturna del 23 construira `retenciones` con el estado saneado y la obra
real, y publicara el diccionario 26.** Despues hay que **reiniciar el MCP** (su
cache, F-089) o seguira sirviendo los 34,7 M EUR falsos. **`git push origin main`
SIGUE PENDIENTE**: lo bloqueo el clasificador de permisos, no el humano.

## F-094 · CERRADA (done, 2026-09-22) · QUEDAN LAS VERIFICACIONES MANUAL DEL HUMANO

Rama `feature/F-094-retenciones-estado-vivo`, `sdd=false`, rigor `estandar`.
Informe: `progress/impl_F-094.md`.

- **Estado de PROVEEDOR** en `retenciones.movimientos`: de la ficha `raw.con`
  del propio efecto. BAJA (`fecbaj <> 0` o `est` 14/15) > LIQUIDADA (`fecrea`
  o `est` 10) > VIVA. Medido en solo lectura: **VIVA 8.345.506,03 € (7.752)**,
  LIQUIDADA 12.754.011,79 (2.368), BAJA 18.691.779,56 (15.511); FERMALUX
  64.201,96. No se borran filas (25.631).
- **CLIENTE sin cambios** en el estado (criterio de `pag` no vale en `cob`).
- Diccionario `version` 26: **158 objetos, 1022 columnas, 69 de consumo**
  (+7 columnas: `estado_sigrid`, `fecha_baja` y `centro_coste_id` en
  `movimientos`, y `num_bajas`/`importe_baja` en las vistas de entidad y
  resumen).
- Ampliacion aprobada el 2026-09-22 (H6 de F-095, absorbe el resto de F-045):
  `obra_id` es la obra real via `maestro.centros_coste` y el centro se publica
  en `centro_coste_id`. Medido: 262 de 262 `obra_id` casan en `maestro.obras`
  (antes 0 de 262); mismas 533 filas sin obra. F-045 queda para retirar como
  absorbida (lo hace el lider).

### Verificaciones MANUAL (humano), en este orden

Copiadas de `progress/impl_F-094.md` §«Verificaciones MANUAL pendientes». Dos
de ellas (2 y 3) cierran el acceptance 4. **El orden importa: build → checks →
publicar.**

1. `python main.py build-retenciones`
2. `python main.py check-unicidad` — las claves de `retenciones` deben salir
   OK. **El comando sigue saliendo con código 1** por
   `cierre.v_pbi_planif_vs_real`, que es F-051 y previo: no es de F-094.
3. `python main.py check-relaciones` — `obra_id -> maestro.obras.obra_id` debe
   dar **262 de 262** (antes, con la relacion vieja, 0 de 261) y
   `centro_coste_id -> maestro.centros_coste` completo. **Si se lanza ANTES del
   build sale KO**: la relacion nueva se comprueba contra la tabla vieja.
4. `python main.py publicar-diccionario`
5. Consultas de contraste tras el build (cifras del 2026-09-22; se moveran con
   la ingesta):
   ```sql
   SELECT sentido, estado, count(*), sum(importe) FROM retenciones.movimientos GROUP BY 1,2 ORDER BY 1,2;
   -- PROVEEDOR VIVA 7.752 / 8.345.506,03 · LIQUIDADA 2.368 / 12.754.011,79 · BAJA 15.511 / 18.691.779,56
   SELECT saldo_vivo, importe_liquidado, importe_baja FROM retenciones.v_pbi_retencion_entidad
    WHERE sentido='PROVEEDOR' AND entidad_id=1958815;          -- 64.201,96 · 17.246,76 · 17.246,76
   SELECT * FROM retenciones.v_pbi_retencion_resumen;          -- num_movimientos = vivas+liquidadas+bajas
   SELECT count(DISTINCT m.obra_id), count(DISTINCT o.obra_id)
     FROM retenciones.movimientos m LEFT JOIN maestro.obras o USING (obra_id);   -- 262 · 262
   ```
6. Por el MCP, tras `publicar-diccionario`: `contexto_bbdd` debe servir la
   **version 26** y ya no los 34,7 M€. **Reiniciar antes el MCP**: cachea el
   diccionario hasta reiniciar (F-089).
7. Aplicar en `azure-apps/datamart_seg_anual.md` (no commiteado alli) el
   parrafo propuesto en `progress/impl_F-094.md` §«`azure-apps/datamart_seg_anual.md`»,
   tras la linea 447: `obra_id` pasa a ser la obra de `maestro.obras` (el
   centro va en `centro_coste_id`), rompe a quien uniera `obra_id` con
   `cierre.v_pbi_cierre_cabecera.centro_coste_ide`, PROVEEDOR gana `BAJA` y
   las columnas nuevas.

## F-051 · SPEC APROBADA, `spec_ready` (2026-09-22)

Rama `feature/F-051-nombre-mes-real` (desde `chore/fichas-2026-09-22`), rigor
`critico`, prioridad 1. **Aprobada** con D1–D9 y el matiz de D5 (texto ilegible →
fecha FIN, en todas las fases: 34 cambian de mes, 8 con dinero). Entregado
`specs/F-051-nombre-mes-real/` (requirements 150/150, design 250/250, 22 tareas)
y **resumen con toda la línea base medida en `progress/spec_F-051.md`**. La ficha
recoge las tres decisiones del humano del 22-09 y lo confirmado por Juan Romero.

Qué decide: cada fila real en el mes de su TEXTO, decidido una sola vez en
`stg.plan_mensual.anio_mes` y leído por `mart` y `cierre`; fase de rango → todo
al mes del texto con filas de relleno a 0 desde `fecini`, sin pisar meses con
cierre propio; vista `v_pbi_planif_vs_real` blindada. Comprobado en Sigrid que
`obrfasamb` no guarda periodo por ámbito: la fase es por obra.

**Decisiones tomadas (D1–D9, `design.md` §10)**: qué es «un mes
que ya tiene datos», F-042 sobre el mes del texto, qué partidas llevan relleno
(~1,34 M filas), parser nuevo solo en `stg` (rango → último mes, años 00–19,
«2.013»), sin texto → mes de `fecfin`, nada de relleno tras el mes del texto,
exención de mutación como F-042, publicar `es_relleno`, y reducir F-050 +
fichar los 5 huecos de numeración de Sigrid (0371: +4,29 M€ en `mart`): la
ficha propuesta, lista para el líder, en `progress/spec_F-051.md` §9.

`bash harness/init.sh` en el worktree del spec-author sale en rojo por entorno,
no por la spec: `test_f006_t26_cli_dry_run_no_toca_la_base` necesita el `.env`,
que el worktree no tiene, y la puerta de cobertura mide los cambios de
`chore/fichas-2026-09-22` frente a `main`. La puerta de tamaño de F-051, en OK.

## F-057 · IMPLEMENTADA, PENDIENTE DE REVIEW (2026-09-18)

Rama `feature/F-057-recursos-empleados-partes`, `sdd=true`, rigor `estandar`,
prioridad 1. Sigue `in_progress`: el cierre lo hace el lider tras el APROBADO.

**Informe del implementer: `progress/impl_F-057.md`.** El esquema `personal`
queda construido en el repositorio con sus cuatro objetos, los doce puntos de
propagacion cerrados y la suite offline de 68 tests en verde. **Lo que NO se ha
hecho, y es deliberado: construir en la base.** Contra Sigrid y el Postgres de
produccion solo lecturas; las cifras de la spec quedan como verificacion MANUAL
del humano (T23 y T24), con sus comandos exactos en el informe.

**El diccionario del arbol sube a 158 objetos, 1015 columnas y 69 fichas de
consumo**, y su `version` de 24 a **25**: los tres objetos publicados
(`personal.recursos` con 17 columnas, `personal.partes_lineas` con 16 y
`personal.v_pbi_horas_obra_mes` con 10) mas la funcion local
`personal.fn_fecha`, que no es de consumo. `pendientes` sigue vacio: aqui no se
aplaza ninguna ficha.

Dos reglas duras cambian de alcance y hay que saberlo antes de leer un dato:
`R-FRESCURA` pasa de cuatro esquemas a **cinco** --`build_personal` tampoco es
dependencia de ningun paso, asi que puede quedarse atras sin tumbar la noche--
y `R-SIGRID-CON` gana `auxhor`, `auxrestip`, `hmores` y `res` en su lista de
campos que el ETL lee sin pasar por `con`.

**Desviacion unica respecto al diseno, y su motivo**: `02_partes_lineas.sql` NO
lee `raw.hmo`. El diseno la lista entre sus fuentes, pero R12 y D2 mandan que
la obra salga de la LINEA y la cabecera no aporta ninguna columna publicada
--`parte_id` ya viene en `hmores.hmoide`--. Un JOIN sin uso a la cabecera es
justo por donde se cuela la atribucion equivocada, asi que se veta con un test.

### La spec, tal y como se aprobo (2026-09-18)



Rama `feature/F-057-recursos-empleados-partes`, `sdd=true`, rigor `estandar`,
prioridad 1. Sigue `in_progress`: la spec no cambia el estado.

Entregado `specs/F-057-recursos-empleados-partes/` (requirements 150/150, design
246/250, 25 tareas). **Resumen y cifras: `progress/spec_F-057.md`.**

Tres objetos a construir en un **esquema modulo propio `personal`**, hermano de
`compras`, `maestro` y `retenciones`: `personal.recursos`,
`personal.partes_lineas` y `personal.v_pbi_horas_obra_mes`. Nada de ingesta
(F-066 y F-074 ya la hicieron).

**EL HALLAZGO**: la unidad de `hmores.can` la fija **`auxhor.medide`**
(1 HORA, 2 DIA, 3 MES, 19 ud), **no `auxhor.ext`, que esta a cero en las 60
filas**. Sumar `can` en bruto da 1.837.201,23 mezclando 1.249.038,44 horas con
18.009,38 meses, 4.225,46 dias y kilometros. El **71,7 % del euro (70,46 M de
98,28 M) esta en las lineas de MES**, no en las de hora.

**Decisiones**: el eje es el RECURSO (la relacion `res`-`emp` no es 1:1 en
ninguna direccion: 824 de 2.618 y 805 de 1.354, con 797 reciprocos y 3 recursos
compartiendo `conide`); la obra se ata por `hmores.obride` de la LINEA (769
lineas contradicen su cabecera) y **`maestro.centros_coste` de F-073 no se usa
porque la trampa de `apu`/F-045 no aplica aqui**; «en rojo» = `con.fecbaj > 0` y
es BANDERA, no filtro, porque filtrar el hecho borraria el **43,2 % de las
horas** (539.774,87 h de 287 recursos de baja).

**DATOS PERSONALES**: se publican **nombre y DNI**, autorizado por el humano el
2026-09-18 («el dni puede salir, no es un problema») y citado en el requisito
R7. Sin ofuscacion ni hash. El resto de la ficha de `emp` (Seguridad Social,
banco, domicilio, nacimiento, sexo, estado civil, contacto, credenciales) NO
sube.

### DECIDIDO por el humano el 2026-09-18: esquema modulo, no `stg`

Deje abierto `stg` vs esquema propio y el humano eligio **`personal`**. Razon
decisiva: **los permisos se dan por esquema**, y F-087 crea un rol para Power BI
con acceso solo a los esquemas de consumo; con nombre y DNI en un esquema
propio, «Power BI si, datos de personal no» es un `GRANT`. Segunda razon: **no
bloquea** —`build_stg` es la puerta de F-024 y un fallo ahi deja al `mart` sin
construir; un modulo falla solo y `R-FRESCURA` avisa—.

El SQL no cambia; cambia donde vive. `build_personal` va detras de
`build_retenciones` y delante de `build_cierre`, con
`depends_on = ["build_stg"]` (lee `stg.obras`) y **sin que ningun paso lo
declare como dependencia**. La propagacion son **doce puntos, uno por tarea**
(T10-T20): step, orquestador, tres puntos de `main.py`, `apply_grants` +
`DEFAULT_CONSUMPTION_SCHEMAS` + `.env.example`, `ESQUEMAS_DEL_DATAMART`,
`check-declarados`, `check-unicidad`, `check-relaciones`,
`config/diccionario/personal.yaml` y los tests de cada uno.

### Lo que sigue abierto

**Declarado y no resuelto a proposito**: el coste de personal por obra COMPLETO
no es la suma de las horas; el 71,7 % del euro son lineas de MES. Pasar de horas
a euros con `raw.reshor` es F-061.

## F-084 · IMPLEMENTACION ENTREGADA (2026-09-16)

Rama `feature/F-084-estado-del-contrato`, rigor `estandar`, `sdd=false`.
Informe: `progress/impl_F-084.md`. Cinco tareas, un commit cada una.

**QUE SE PUBLICA**: `compras.contratos` gana tres columnas al final —
`estado_id`, `estado_codigo` y `estado`—, leidas de `con.est` con `tip = 44` y
traducidas por la pareja (tipo, estado). Las **doce** de siempre no se tocan:
verificado en solo lectura columna a columna contra la tabla viva, **0 filas
que no casan de 18.978**, y 18.978 `contrato_id` distintos.

**LA DECISION DE DISENO (criterio 6)**: la traduccion del estado **se factoriza
en vez de duplicarse**. Vive una sola vez en
`compras.fn_estado_documento(p_tip, p_est)` (`compras/00_setup.sql`) y la
llaman los dos bloques, CONTRATOS con 44 y FACTURAS con 15. Lo que se gana no
son lineas: **el tipo de documento pasa a ser argumento obligatorio**, asi que
la union «solo por estado_id» ya no se puede escribir. Los cuatro tests de
F-083 que miraban el texto del lateral se adaptan al sitio nuevo sin aflojar
ninguna garantia.

**LO QUE NO SE PUEDE RESPONDER, y la ficha lo declara**: la ANTIGUEDAD del
estado. Se listan los **818** contratos en «Enviado» (de 567 proveedores y 241
obras), pero no cuanto llevan: el datamart no guarda cuando cambio el estado
—la foto diaria es de **F-067**— y `con.tiemod` es la ultima modificacion del
DOCUMENTO, que **no es la fecha del cambio de estado** y ademas vive en `raw`,
que el MCP no ve. **Por eso F-084 no publica ninguna columna de antiguedad.**
Si el humano prefiere publicar el proxy, es una linea de SQL y una de ficha.

**EL HALLAZGO**: el circuito de firma NO sirve para el contrato. De las 70.346
firmas de `raw.confir` hay **CERO de contrato** (comparativos 66.060, facturas
3.452, obras 796); en el origen tampoco estan. Escrito en la ficha y en la
cabecera del SQL.

**MANUAL PENDIENTE (lo hace el humano)**: `python main.py build-compras`, luego
`python main.py status` y `python main.py publicar-diccionario`. `build-compras`
es la unica verificacion real del CUERPO de la funcion —aqui solo se pudo
validar el parseo, en transaccion READ ONLY— y lo unico que confirma el grano
en la base. Despues, por el MCP y sin explicarle nada: «que contratos estan
enviados y sin firmar» debe dar los 818; y «cuantos llevan mas de tres semanas
enviados» debe responder que **no se puede saber**.

## F-083 · IMPLEMENTACION ENTREGADA (2026-09-16)

Rama `feature/F-083-estado-de-la-factura`, rigor `estandar`, `sdd=false`.
Informe: `progress/impl_F-083.md`. Cinco tareas, un commit cada una.

**QUE SE PUBLICA**: `compras.facturas` gana cinco columnas al final —
`estado_id`, `estado_codigo`, `estado` (el del DOCUMENTO en su circuito de
aprobacion, leido de `con.est` con `tip = 15` y traducido por la pareja
(tipo, estado)), `fecha_factura` (`dcf.fecdoc`) y `fecha_alta` (`con.fec`)—.
**Las diez de siempre, intactas y en su orden**, `fecha` incluida.

**VERIFICACIONES MANUALES PENDIENTES — LAS EJECUTA EL HUMANO**, porque
construir contra Azure no lo autoriza un agente. En este orden:

```
python main.py build-compras
python main.py check-unicidad
python main.py publicar-diccionario
```

`check-unicidad` es el que confirma en la base lo que aqui solo se pudo
comprobar sobre el SELECT en solo lectura: que `factura_id` sigue siendo
clave y que la traduccion del estado no ha multiplicado ni una fila.

y despues, por el MCP y **sin explicarle nada en el prompt** (criterio 6):
«de las facturas vencidas y sin pagar, cuales estan contabilizadas sin
aprobar, cuales retenidas y cuales rechazadas». La respuesta correcta tiene
que distinguir el estado de la FACTURA del `estado_pago` del efecto y decir
que en FRARET (retenida) no hay ninguna.

**LO QUE HAY QUE SABER Y NO SE VE EN EL DIFF**: el estado **no esta en `dcf`**,
esta en `con.est`; **el literal del estado NO es unico** (`REC` y `REC_ADM` se
llaman los dos «Recibida»), asi que se filtra por `estado_codigo`; y las dos
fechas **se separan en el 77,8 % de las facturas**, con `fecha_factura`
tecleada a mano y con valores absurdos que no se filtran.

## F-073 · IMPLEMENTACION ENTREGADA (2026-09-10)

Rama `feature/F-073-tablas-nuevas-y-enriquecimiento`, rigor `estandar`,
`sdd=true`. Informe: `progress/impl_F-073.md`. Las 21 tareas de `tasks.md`,
hechas y con un commit cada una.

**QUE SE PUBLICA**: `maestro.centros_coste` (el puente centro de coste -> obra,
804 filas y 683 con obra), `maestro.estados_documento` (las 193 de `conest`),
`compras.formas_pago` (las 69 de `auxpag` con su medio) y `maestro.obras` con
once columnas nuevas -direccion, municipio y provincia con su id, el estado ya
traducido y las dos marcas-. **No se toca `compras.contratos` ni
`compras.facturas`**: ese cableado es F-067 y F-080.

**LO QUE HAY QUE SABER Y NO SE VE EN EL DIFF:**

* `build_maestros` **ahora depende de `build_stg`**. Si `build_stg` falla, el
  orquestador marca `build_maestros` como SKIPPED, cosa que antes no pasaba. Es
  asumible porque los seis objetos de `maestro` son vistas.
* **La direccion viene informada en un tercio de las obras** (dir1 33,1 %,
  municipio 31,9 %, provincia 33,2 %, dir2 5,1 %). No es un fallo del ETL: la
  ficha lo declara y «no consta» es la respuesta correcta para dos de cada tres.
* `tiene_seguimiento` se mide en `stg.plan_mensual` y es **superconjunto** del
  hecho: 368 con plan frente a 349 con filas en `mart.fact_seguimiento_mensual`,
  **19 de diferencia y ninguna al reves**.
* **`config/tables_sigrid.yaml` se equivocaba** al decir que el nombre del medio
  de pago es `auxefp.est`: `est` viene vacio o nulo en las 10 filas y el nombre
  esta en `res`. Medido el 2026-09-10, fuera del alcance de F-073 y **corregido
  el 2026-09-11 por F-081**, que ademas encontro la misma mentira en la entrada
  de `cen`. Ver la seccion de F-081 al final de este fichero.

### VERIFICACIONES MANUAL (humano) PENDIENTES DE F-073

Ningun agente las ejecuta: las tres primeras dependen de que el build haya
corrido contra Azure, y publicar es una escritura. **En este orden**, y la 2 no
significa nada antes de la 1.

1. **Construir los objetos nuevos.** Sin esto no existen en la base y todo lo
   de abajo mide el mundo de ayer.

       python main.py build-maestros
       python main.py build-compras

2. **Los recuentos de las tres vistas nuevas**, en solo lectura. Los valores
   esperados estan medidos contra `raw` el 2026-09-10 (T1 y T2 del informe):

       SELECT COUNT(*) AS filas,
              COUNT(DISTINCT centro_coste_id) AS centros,
              COUNT(obra_id) AS con_obra
       FROM maestro.centros_coste;
       -- esperado: 804 / 804 / 683

       SELECT COUNT(*) FROM maestro.estados_documento;   -- esperado: 193
       SELECT COUNT(*) FROM compras.formas_pago;         -- esperado: 69
       SELECT COUNT(*) FROM maestro.obras;               -- esperado: 921

3. **Que `maestro.obras` no ha perdido ninguna columna** (R18). Las diez de
   siempre siguen, y ahora son 21:

       SELECT column_name FROM information_schema.columns
       WHERE table_schema = 'maestro' AND table_name = 'obras'
       ORDER BY ordinal_position;
       -- esperado: 21 columnas, y entre ellas obra_id, codigo_obra,
       -- nombre_obra, estado_id, fecha_alta, fecha_baja, es_activa,
       -- cliente_id, codigo_cliente y nombre_cliente

4. **Las dos puertas del diccionario:**

       python main.py check-declarados
       python main.py check-diccionario

   Las dos con **codigo 0**. `check-diccionario` tiene que ver **142 fichas y
   142 objetos**, biyeccion exacta.

5. **Publicar el diccionario (version 19, hash `7f5e890fd5f7`).** Es una
   **escritura contra Azure**: la autoriza el humano, no un agente. Lo publicado
   hoy es la version 18.

   > **CORREGIDO EL 2026-09-17, y las dos mitades de esta frase han caducado.**
   > Lo encontro el reviewer de F-084. (a) La version publicada **no es la 18**:
   > el 2026-09-16 la nocturna dejo la **21** y el trabajo de F-083 la subio a la
   > **23**. (b) Y lo mas importante: **publicar ya no es una escritura que
   > autorice el humano caso por caso**, porque desde **F-047**
   > `publicar_diccionario` es un paso de `run-all` y **la nocturna publica
   > sola**. Lo que sigue necesitando autorizacion expresa es publicar **a mano y
   > fuera de la ventana**. Esta nota se queda aqui en vez de borrar el parrafo,
   > porque el parrafo es el registro de lo que se penso entonces.

       python main.py publicar-diccionario

6. **LA PRUEBA DE QUE EL PUENTE RESUELVE F-045.** Es la razon por la que
   `maestro.centros_coste` existe, y es solo lectura. `retenciones.movimientos`
   trae 261 valores distintos en `obra_id` que en realidad son centros de coste:

       SELECT COUNT(DISTINCT m.obra_id) AS valores,
              COUNT(DISTINCT c.centro_coste_id) AS casan
       FROM retenciones.movimientos m
       LEFT JOIN maestro.centros_coste c ON c.centro_coste_id = m.obra_id;
       -- esperado: 261 / 261

   **F-073 no toca `sql/retenciones/**`**: arreglar `movimientos.obra_id` con
   este puente es F-045. Aqui solo se comprueba que el puente le sirve.

## F-080 · NACE EL 2026-09-10 DEL CORREO DE JUAN ROMERO (lo mas nuevo)

Rama `feature/F-080-vencimientos-forma-pago-y-texto-factura`, prioridad 7,
rigor `estandar`, `sdd=true`. Fichada en `4871f89`. **SPEC ESCRITA el
2026-09-10 en `specs/F-080-vencimientos-forma-pago-y-texto-factura/`
(148 / 217 / 29 tareas). ESPERA APROBACION DEL HUMANO: es la PARADA 1, no se
escribe una linea de codigo hasta entonces.**

Correo de Juan Romero (Dir. Admon y Control de Costes) del 2026-09-10,
«PETICIONES (TEXTO Y VENCIMIENTOS/FORMAS PAGO)», con dos capturas de la ficha
de factura de compra: quiere leer la pestaña TEXTO, acceder a la pestaña
VENCIMIENTOS y cruzar el vencimiento con la forma de pago del contrato.

**EL HALLAZGO QUE CAMBIA LA PREMISA, medido contra Sigrid ese dia en solo
lectura: el texto NO esta en `dcf.tex`.** Esta en el memo de la superclase
`con.tex`. `dcf.tex` viene informado en **474 de 165.658** facturas (0,3 %);
`con.tex` para `tip = 15`, en **108.445 de 165.658** (65,5 %). La factura de
la captura (`con.cod` FR26/06051, `ide` 2776822) tiene 797 bytes en `con.tex`
y NULL en `dcf.tex`. **Derivarlo por el nombre del campo habria salido falso**:
es el error de F-006 otra vez, el que vigila
`tests/test_f006_fuente_que_gobierna.py`.

`con.tex` esta **excluido hoy** de la ingesta con el comentario «texto libre
largo, no lo usamos en seguimiento», que es justo lo que la peticion
desmiente. El precedente de como se revierte esta hecho una vez: `prvcer.tex`
en F-074.

**Lo demas medido, y esta todo en la ficha de `harness/features.json` y en
`progress/explore_F-080_*.md`:** `con.tex` entero pesa 33,7 MB (30,6 MB si
solo facturas y contratos); `raw.pag` ya se ingiere entero, con 255.001
efectos y el 99,99 % de las facturas cubiertas, asi que **los vencimientos no
cuestan ingesta**; faltan dos catalogos, `auxnap` (3 filas) y `auxban`
(1.666); y `contex` (2.855 filas) **no es** la pestaña Texto.

**TRAMPA A NO REPETIR**: `pag.fecrea = 0` NO significa «vivo». Son 158.503
efectos, el 62 %, e incluyen vencimientos pasados sin puntear. La cartera viva
que midio F-037 son 10.607 pagos.

**Riesgo abierto que resuelve la spec**: `raw.con` tiene 2.185.737 filas y se
ingiere entera cada noche. Traer una columna memo puede obligar a bajar su
`page_size`, como `obrparpre.planif`. **Se mide antes de desplegar.**

**DECISIONES DEL HUMANO, para que nadie las reabra**: feature nueva y acotada
(no repartir entre F-067 y F-037); el texto se guarda entero **y ademas**
parseado en una vista; se publica para facturas y contratos; y **el riesgo de
datos personales del texto lo descarto expresamente** («no me preocupa el tema
riesgos de datos, ignoralo»).

**FRONTERA**: la cartera completa de cobros y pagos sigue siendo F-037 fase 1.
Deuda declarada: cuando llegue F-037 se decide si absorbe el objeto de
vencimientos o lo deja como vista suya.

### Lo que decide la spec de F-080, y las cinco decisiones abiertas

**Cinco objetos nuevos en `compras`**, todos detras de `04_formas_pago` de
F-073: `vencimientos` (tabla, PK `vencimiento_id`, una fila por efecto de
`raw.pag` de una factura de compra), `v_facturas_pago` (vista, una fila por
factura, con la forma de pago resuelta contra `compras.formas_pago` y el
resumen de efectos), `v_control_forma_pago` (vista, **una fila por par
factura-contrato**, con el mismo enlace que ya usa `v_pbi_contrato_consumo`),
`documento_texto` (tabla, el memo integro de `tip` 15 y 44) y
`v_documento_comentarios` (vista, un comentario por fila). Tres ficheros SQL
nuevos: `05_vencimientos.sql`, `06_pago_factura.sql`, `07_texto.sql`. **No se
tocan `01_documentos.sql`, `02_fact_linea.sql` ni `03_views.sql`**, que son de
F-067.

**El parseo del memo va en SQL**, con los dos literales medidos escritos una
sola vez en `etl_sigrid/domain/texto_comentarios.py` como oraculo ejecutable
(patron F-052: `arbol_partidas.py` + `test_f052_sql.py`). Lo que no casa con el
sello se publica igual, entero, con `sello_reconocido` en falso.

**El coste de ventana se mide en dos tiempos antes de desplegar**: medicion A
en solo lectura contra Sigrid (segundos y bytes por pagina de `con` con y sin
`tex`, a 10.000 y 5.000 filas) y medicion B, MANUAL, comparando la fila
`ingest_raw.con` de `_meta.etl_runs` antes y despues.

**LAS CINCO DECISIONES ABIERTAS** (detalle en el cierre de `tasks.md`):

1. **Presupuesto de ventana nocturna**: no existe escrito. La spec propone
   **4 h** (hoy 3 h 25 min, antes de F-025 4 h 52). Es el numero con el que se
   juzga si hay que bajar el `page_size` de `con`.
2. **Corte de rendimiento de la vista de comentarios**: la spec propone **30 s**
   para un recorrido completo antes de materializarla como tabla.
3. **`codigo_efecto` (`FR26/06051_01`)**: no consta que Sigrid lo almacene. Se
   deriva con `row_number()` por `pag.ide`, y **solo se publica si reproduce**
   los codigos de la captura del correo; si no, se publica solo el ordinal y
   hay que decirselo a Juan Romero.
4. **F-080 va DETRAS de F-073**: `compras.formas_pago` es precondicion dura y,
   si no esta, la feature se marca `blocked` en vez de duplicar la dimension.
   Por eso a F-080 le toca la **version 20** del diccionario (F-073 reserva la
   19). Adelantarla obliga a reabrir las dos cosas.
5. **El banco de la rejilla**: `auxban` da nombre a banco y sucursal, pero la
   tabla de previsiones/remesas bancarias sigue sin identificar. Conviene
   decirselo a Administracion con la entrega.

## LO PRIMERO AL RETOMAR (sesion reiniciada el 2026-09-10)

**F-073 tiene su spec escrita y ESPERA APROBACION DEL HUMANO.** Se le
corrigio el 2026-09-10 (`47c02d4`) una afirmacion que daba por buena: R23 y la
tabla de `design.md` §1 decian que el cableado de forma de pago y estado a
`compras.contratos` **y** `compras.facturas` era el criterio 1 de `acceptance`
de F-067. Ese criterio nombra **solo los contratos**; el de facturas es el 5, y
no menciona la forma de pago. **El alcance de F-073 no cambia.**
`specs/F-073-tablas-nuevas-y-enriquecimiento/` (114 / 201 / 29 lineas, 21
tareas). Nada de codigo hasta que el humano apruebe: es la PARADA 1.

**Las tres decisiones que el humano tiene que aprobar**, tal como las dejo el
spec-author:

1. **La frontera con las ocho features ya fichadas**: *F-073 publica
   DIMENSIONES y el MAESTRO DE OBRA; la feature de dominio publica su HECHO y
   hace el CABLEADO*. Se queda con **cuatro objetos**: `maestro.centros_coste`
   (el puente centro -> obra), `maestro.obras` enriquecida (direccion y
   marcas), `maestro.estados_documento` (desde `conest`) y
   `compras.formas_pago` (desde `auxpag` y `auxefp`). **No duplica ninguna
   ficha**: el cableado de `conest` y `auxpag` a `compras.contratos` y
   `compras.facturas` es literalmente el criterio 1 de `acceptance` de F-067 y
   se queda alli.
2. **Las marcas leen de `stg`, no de `mart`**, y hay que aprobar su
   consecuencia: `mart/01_ddl.sql` dropea `mart.fact_seguimiento_mensual` con
   `CASCADE` y destruiria la vista de `maestro` la noche siguiente (es el
   incidente de F-047). Por eso **`build_maestros` pasa a depender de
   `build_stg`**: un fallo de `build_stg` ahora se lleva por delante tambien
   los maestros.
3. **El criterio 2 de la `acceptance` esta reformulado a proposito.** Con
   **294 de 921 municipios informados** no se puede exigir esa cobertura: R11 y
   R12 obligan a publicar el porcentaje en la ficha y a que **«no consta» sea
   la respuesta correcta para dos de cada tres obras**.

**Cifras medidas por el spec-author el 2026-09-10**, sobre las 921 fichas de
`maestro.obras`: **728 con presupuesto, 368 con plan mensual, 349 con hecho,
193 sin nada**. La diferencia entre plan y hecho son **19 obras**, y la ficha
del diccionario las declara.

**OJO, Y ESTO NO SE VE SI NO SE DICE: hay OTRA SESION DE CLAUDE trabajando en
este mismo repositorio.** Se llama `powerbi` y lleva **F-078** (la vista
`mart.v_pbi_cp_tipologia` que cuelga Power BI). Consecuencias practicas: los
numeros de feature se pisan -F-078 lo cogio ella, por eso el trabajo del
diccionario acabo siendo F-079-, y **NUNCA se hace `git add -A`**: el
2026-09-09 su trabajo se colo dentro de un commit de esta sesion.

**PENDIENTE SIN URGENCIA**: `python main.py check-raw-recuentos` sobre las 65
tablas, que no se ha lanzado desde que entraron las nueve de F-074.

## EL DESPLIEGUE DEL 09-SEP Y SU VERIFICACION (hecha el 2026-09-10)

**Desplegada la imagen `r20260910-0102`** a las 23:03 UTC del 09-sep, con
autorizacion expresa del humano, y el cron intacto (`0 0 * * *`). Llevaba
dentro F-074 (las nueve tablas) y F-079 (el diccionario version 18).

**VERIFICADO el 2026-09-10 a las 07:20 UTC, tras la nocturna
`caj-datamart-seg-dev-29816640` (00:00 -> 03:24 UTC, `Succeeded`):**

* **Las nueve tablas entraron**, con los tamaños que la medicion predecia:
  `dcaprodes` 851.195, `ctrprodes` 424.488, **`pro` 55.179** -la unica cuyo
  tamaño no conociamos, asi que **el producto ya tiene nombre en el
  datamart**-, `reshor` 8.949, `emphis` 1.633, `auxhor` 60, `cet` 40,
  `auxrestip` 37 y `auxdpt` 7.
* **`check-diccionario` en verde**: **139 fichas y 139 objetos**, biyeccion
  exacta, y **lo publicado ES lo del arbol (version 18, hash 4af4c3bb60d4)**.
  Las dos discrepancias de la noche anterior quedan cerradas.
* **La noche duro 3 h 25 min**, nueve minutos mas que la anterior: eso es lo
  que cuestan 1,34 M de filas nuevas. Sigue muy por debajo de las 4 h 52 de
  antes de F-025.
* **PENDIENTE, sin urgencia**: `check-raw-recuentos` sobre las 65 tablas.

**HALLAZGO DEL DESPLIEGUE, para revisar sin prisa**: el job **no declara**
`PG_DISCO_TOTAL_GB` ni `PG_EXCLUDED_TABLES`. Funciona porque el valor por
defecto de `config/settings.py` es el correcto en las dos, pero el
comportamiento depende de ese defecto y no de una declaracion explicita. Es la
misma fragilidad que en agosto dejo la puerta de disco midiendo contra 32 GB
durante nueve dias.

## POR DONDE SE SIGUE EN LA PROXIMA SESION (leer esto primero)

**F-025, F-068, F-066 y F-072 estan CERRADAS**, y **F-071 esta RETIRADA** (ver
su seccion abajo: no se borra nada). El censo de F-072 quedo `done` en
`e52c5f9`, y **su primer descendiente, F-074, esta en curso**. Lo abierto es el
backlog, mas F-052, que sigue `blocked` y ya no espera a nadie (cerrada el 2026-09-29).

| Prioridad | Feature | Estado | Que es |
|---|---|---|---|
| 4 | **F-072** | `done` (`e52c5f9`) | El censo semantico: que hay dentro de las 31 tablas que se ingieren cada noche y no consume nadie. Entregable: `progress/explore_F-072_catalogo.md` + cuatro informes de bloque. **De aqui salen F-073 y F-074.** |
| 5 | **F-073** | `pending` | Construir con lo que el censo encontro: tablas procesadas nuevas y enriquecimiento de las actuales, **sin borrar ni filtrar nada**. |
| 6 | **F-074** | **en curso, implementacion entregada** | La ingesta que el censo destapa: **9 tablas** que faltan, la carga incremental falsa de `com`/`comlin`/`comprv` y el `tex` excluido de `prvcer`. Informe: `progress/impl_F-074.md`. |
| 7 | **F-070** | `pending`, spec escrita | Auditar la **calidad** de las fichas del diccionario, acotada a los ocho esquemas que el MCP lee. |
| 8 | **F-034** | `pending` | Power BI deja de leer de local y pasa a leer el datamart de Azure. |

Detras, F-057 (9) y F-056 (10), las dos ya sin ingesta dentro porque F-066 se
la llevo, y las dos **con su ficha corregida por el censo**.

**LO QUE F-074 DECIDIO, Y POR QUE NO ES LO QUE LA PROPUESTA DECIA.** La
propuesta que llego al implementer era «recarga completa nocturna de las cuatro
pequeñas (`cet`, `pro`, `reshor`, `emphis`) y carga por `ide` para las dos
grandes», porque **solo 3 de las 9 tienen `tiemod`** --`auxdpt`, `auxhor`,
`auxrestip`-- y se daba por hecho que las otras seis cargarian por `MAX(ide)` y
que **una fila modificada en el origen no volveria a bajar nunca**.

**Esa premisa es falsa, y esta comprobado en la fuente que gobierna el hecho.**
El `CMD` del `Dockerfile` arranca `run-all --full`, o sea `TRUNCATE` y recarga
entera de **todas** las tablas cada noche (`ingest_raw_step.py`, lineas 271-275).
`incremental_column` **no es un interruptor de modo de carga**: lo unico que
decide es si `copy_rows` rellena `_source_tiemod` con el sello del origen. La
carga por `MAX(ide)` solo ocurre lanzando `ingest` a mano **sin** `--full`.

Es el error exacto que F-006 cometio dos veces seguidas --su septima pasada lo
derivo de `tables_sigrid.yaml` y su octava de `ingest_raw_step.py`, y las dos
salieron falsas-- y para el que existe `tests/test_f006_fuente_que_gobierna.py`.

**Consecuencia**: no hace falta recarga completa por tabla, el ETL no sabe
hacerla y F-074 **no la inventa**. Las seis quedan con `incremental_column:
null` **declarado y explicado en el propio YAML**, no solo en un informe.

**Coste medido de las nueve**: 1.341.365 filas nuevas por noche, **+155 MB**
estimados sobre los 25 GB actuales (disco de 64 GB, +0,6 %) y **+3 a 6 min** de
ventana sobre las 3 h 45 de hoy. El 95 % de eso son `dcaprodes` (850.985) y
`ctrprodes` (424.475).

**F-052 sigue `blocked`** y su desbloqueo ya no depende de F-025 (cerrada el
2026-09-29 volviendo a su rama y relanzando `check-cobertura` alli).

## LO QUE LAS TRES FEATURES CERRADAS DEJAN VIVO

Su resumen esta en `progress/history.md`. Aqui solo lo que sigue pendiente de
alguien:

1. **`infra/sql/02_roles.sql` no lo ejecuta ningun test** (de F-068): solo se
   comprueba su texto, y esta corregido en dos sitios que solo prueba `psql`.
   **Antes de volver a provisionar un rol desde cero, ejecutarlo contra una base
   de prueba.**
2. **La revocacion de datos personales del MCP es TEMPORAL** (F-068): vuelve en
   cuanto el MCP tenga control por usuario. Decision del humano, escrita en
   cinco sitios para que nadie la lea como permanente.
3. **El umbral de tolerancia de `check-raw-recuentos`** (F-066): 0,05 % de
   `obrparpre` son ~6.940 filas. **Revisarlo si baja `page_size` o aparece una
   tabla mayor.**
4. **F-069**, fichada: `harness/mutacion.py` no muta constantes `float` ni la
   division. Uno de los seis sitios ciegos es `TOLERANCIA_DERIVA_PCT = 0.05`, el
   numero del que depende entero el criterio de F-066.
5. **F-065** mide el bloat sostenido tras siete noches acotadas (de F-025, T33).
6. **Un superviviente de mutacion de F-025, aceptado y YA FICHADO como
   **F-077** (prioridad 12, commit `7d2d8b9`), hallado por F-074: `main.py:543`, el `is_flag` de
   `--reconstruir-todo` en `run-all`. Sin el, click infiere `BOOL` y
   `run-all --reconstruir-todo` sale con **exit 2** —medido—; la nocturna
   (`run-all --full`) y el rebuild del domingo por antiguedad **no se enteran**.
   Lo dejan vivo sus propios tests, T15 de `tests/test_f025_cli.py`, que
   comprueban que la cadena salga en `--help` y que el callback la cablee, pero
   **no invocan la opcion por el parser de click**. El arreglo, tres lineas, esta
   escrito en `progress/mutacion_F-074.md` §8. **F-074 no lo tapa: no es su
   codigo ni su fichero de tests**, y por eso salio a ficha propia. El reviewer
   reprodujo las cinco invocaciones de click antes de aprobar.

**El diccionario del árbol está en 154 objetos, 972 columnas y 66 fichas de
consumo** —lo último es F-084: `compras.contratos` gana **tres columnas**
(`estado_id`, `estado_codigo`, `estado`) y aparece **un objeto nuevo**, la
función auxiliar `compras.fn_estado_documento`, que no es de consumo (por eso
las fichas de consumo siguen en 66). Antes de F-084 eran 153 / 969 / 66, con
las cinco columnas de F-083 en `compras.facturas`
(`estado_id`, `estado_codigo`, `estado`, `fecha_factura`, `fecha_alta`): no
añadía objetos, solo ensanchaba uno que ya existía. Antes de F-083 eran 964, y
F-078 había añadido las **tres tablas** de CP por tipología
(`mart.master_versiones_tipadas`, `mart.master_vigente_anual`,
`mart.fact_cp_tipologia`, 23 columnas) y sube `mart.v_pbi_cp_tipologia` a la
superficie de consulta, que es lo que explica las cuatro fichas de consumo
nuevas. Antes estaba en 150 / 941 / 62, y eran 142 / 852 / 57 al cerrar F-073,
cuando F-080 añadió los **cinco objetos** de `compras` (`vencimientos`,
`v_facturas_pago`, `v_control_forma_pago`, `documento_texto`,
`documento_comentarios`, 89 columnas) más las **tres tablas nuevas de `raw`**
(`auxnap`, `auxban`, `rpa`, sin columnas por la convención de `raw`); antes de
eso eran 139 / 822 / 54 hasta F-073 y 47 fichas de consumo hasta F-079, que
subió los siete objetos de `stg` a la superficie de consulta— y el árbol declara
**versión 24**. Lo publicado en `_meta` es la **versión
18** (hash `4af4c3bb60d4`, publicada el 2026-09-10): publicar contra Azure es una
escritura y la autoriza el humano, no un agente. El commit de cierre del 04
se llevó por delante esta frase y dejó `init.sh` en rojo: el test
`test_f006_los_recuentos_de_current_son_los_de_hoy` existe justo para que estos
recuentos no envejezcan en silencio. **Si vuelves a reescribir la cabecera de
este fichero, los tres números se quedan.**

## F-079 · todo lo publicado es consultable (implementación entregada)

Rama `feature/F-079-todo-lo-publicado-es-consultable`, rigor `estandar`,
`sdd=false`. Informe: `progress/impl_F-079.md`.

Los **siete objetos de `stg`** que no son funciones —`plan_mensual`,
`presupuesto`, `partidas`, `obras`, `fases`, `version_master_vigente`,
`ambitos`— y la entrada del esquema `stg` en `00_global.yaml` pasan a
`consumo_recomendado: true` y pierden su `motivo_no_consumo`. **Las cuatro
advertencias de corrección que viajaban ahí dentro se mueven a la `descripcion`
de su ficha** (versiones master, `stg.obras.activa`, la resolución GLOBAL de
`version_master_vigente` y `stg.ambitos.uso_seguimiento`), y las dos primeras
siguen llegando además por las reglas duras `R-VERSION-MASTER` y
`R-OBRA-ACTIVA`. Las 11 funciones `fn_*` y los 9 objetos rotos, vacíos o de
instrumentación **no se tocan**: ahí el aviso es un hecho, no una preferencia.

**Diccionario del árbol en versión 18, `hash_fuente` `4af4c3bb60d4`. Publicado
en `_meta`: sigue la 16, hash `9140b14dc991`.** Ese par de hashes es lo que
distingue «publicado» de «publicado de verdad» después del paso 1 de abajo.

### VERIFICACIONES MANUAL (humano) PENDIENTES DE F-079

Las tres escriben contra Azure o dependen de que la escritura haya ocurrido, así
que **ningún agente puede ejecutarlas**. En este orden:

1. **Publicar el diccionario.**
   `python main.py publicar-diccionario`
   Sin esto el MCP sigue leyendo la versión 16 y `stg` le seguirá pareciendo
   desaconsejado: *el repositorio en verde no es producción*.
2. **Comprobar que lo publicado es lo del árbol.**
   `python main.py check-diccionario`
   Se espera **exit code 0**, biyección exacta y que la versión publicada pase a
   ser la **18**.
3. **Preguntar al MCP, sin explicarle nada en el prompt**, algo que solo `stg`
   puede responder —el ámbito de certificación de una obra, que está en
   `stg.presupuesto` y en ningún sitio aguas abajo— y comprobar que **enruta a
   `stg`**. Es el criterio 6 de `acceptance` y es la única prueba de que el
   cambio surtió efecto donde importa.

## VERIFICACIONES MANUAL (humano) PENDIENTES DE F-074

Ninguna la puede ejecutar un agente: **todas escriben contra Azure o dependen de
que la imagen nueva se haya desplegado y la nocturna haya corrido**. Van en este
orden, y la 2 no significa nada antes de la 1.

1. **Desplegar la imagen y dejar correr una nocturna.** Sin eso, las nueve
   tablas no existen en `raw` y las comprobaciones de abajo miden el mundo de
   ayer. Recordatorio de `progress/` : la nocturna llego a correr una imagen de
   diez dias antes sin que nadie lo notara, asi que **comprobar el tag de la
   imagen del job**, no solo que el repositorio este en verde.

2. **Que la ingesta trajo lo que debia**, con las nueve dentro:

       python main.py check-raw-recuentos

   Tiene que salir con **codigo 0**. Es el criterio 4 de `acceptance`. Manda 65
   consultas de recuento a Sigrid, nueve mas que antes.

3. **Que el rol del MCP NO lee la nomina.** Es el criterio 3, y **no vale
   suponerlo**: F-068 existe porque un `ALTER DEFAULT PRIVILEGES` reponia el
   permiso en silencio. Contra el Postgres de Azure, en solo lectura:

       SELECT table_name, grantee, privilege_type
       FROM information_schema.table_privileges
       WHERE table_schema = 'raw'
         AND table_name IN ('emp','res','reshor','emphis')
         AND grantee = 'mcp_sigrid_dm_ro';

   El resultado correcto es **cero filas**. Si aparece alguna, la revocacion no
   sobrevivio a la noche.

4. **Que el diccionario del arbol casa con el catalogo real:**

       python main.py check-diccionario

5. **Publicar el diccionario** (version 17, con las nueve fichas nuevas). Es una
   **escritura contra Azure**: la autoriza el humano, no un agente.

       python main.py publicar-diccionario

## Estado del servidor · sigue en B2s TEMPORALMENTE

`psql-albaranes-rs9k2`, **`Standard_B2s`** desde el 2026-09-05 a las 17:21 UTC.
**La bajada a `Standard_B1ms` sigue pendiente, con fecha limite 2026-09-20**
anotada en `azure-apps/` para preguntar si se olvido. Al bajar, el saldo de
creditos se resetea a 60.

**LOS 144 CREDITOS ERAN FALSOS** (corregido el 2026-09-05). La tabla oficial de
la serie Bv1 da para el `B1ms`: baseline 20 % de 1 vCPU, **12 creditos/hora** con
la CPU ociosa y **288 de tope**; el `B2s` da 24/h y **576**. La metrica lo
confirma: el servidor ha estado a 300 el 8-ago y 277 el 15-ago. Consecuencia:
cuando el saldo marca 57 no estamos al 40 % del deposito, sino al 20 %. **Todas
las cuentas de creditos anteriores al 05-sep estan hechas sobre un techo
equivocado.**

**Como se consulta el saldo de verdad**, que tambien costo descubrirlo: hay que
pedirlo con **`--interval PT1M`** y una ventana corta. Con `PT15M` la API
devuelve los primeros puntos del rango y parece que la metrica lleva 13 horas de
retraso; no es cierto, llega al minuto.

```bash
az monitor metrics list --resource psql-albaranes-rs9k2 --resource-group rg-albaranes-dev \
  --resource-type Microsoft.DBforPostgreSQL/flexibleServers \
  --metric cpu_credits_remaining --interval PT1M --aggregation Average \
  --start-time $(date -u -d '-50 minutes' +%Y-%m-%dT%H:%M:%SZ) -o tsv
```

**Que costaria tener mas** (precios reales de Spain Central, EUR, 730 h/mes,
consultados el 05-sep en la API de tarifas de Azure):

| via | que da | coste |
|---|---|---|
| esperar | ~12 creditos/h con el servidor ocioso; lleno en ~19 h | 0 € |
| **B2s** permanente | 2 vCPU, 4 GB · 24 creditos/h, tope 576 · IOPS 1.280 | 49,86 €/mes frente a 12,48 → **+37,38 €/mes** |
| B2s solo de noche | lo mismo durante la ventana | ~**+12,3 €/mes** |
| General Purpose D2ds_v5 | 2 vCPU, 8 GB, **sin creditos** | 132,86 €/mes → **+120,38 €/mes** |

En Spain Central **solo existen B1ms y B2s** en Burstable: el salto siguiente es
ya General Purpose. Y ojo con escalar: **reinicia el servidor** —compartido con
albaranes, partes, remesas, el portal y facturas— y **probablemente resetea el
saldo de creditos**; eso habria que medirlo antes de fiarse.

**El disco esta en 64 GB** desde el 2026-08-29, y el job lo declara desde el
07-sep (`PG_DISCO_TOTAL_GB`). Durante nueve dias la puerta de F-019 midio contra
32 GB y veia un 74,32 % donde la ocupacion real es del 37,16 %: aborta al 80 %,
asi que estaba a menos de seis puntos de tumbar la nocturna cada noche sin que
nada estuviera mal. Detalle en `progress/impl_disco_64gb.md` y
`progress/incidencia_nocturna_20260907.md`.

## F-072 · CERRADA · el censo semantico de las 31 tablas que nadie consume

**F-071 ESTA RETIRADA.** El humano la paro el 2026-09-09 al leer su spec:
«**no vamos a borrar nada de momento, vamos a seguir dejando todo. Quitamos
esta feature.**» Ya no esta en `harness/features.json`. Su carpeta
`specs/F-071-obras-sin-datos/` se conserva con un banner de RETIRADA, solo por
lo que costo medir. **No se implementa nada de ella.**

**Lo que NO se hace, y conviene que quede escrito para que nadie lo reproponga
dentro de tres meses:** no se borran las 472.890 filas huerfanas de
`stg.presupuesto` (390.028) y `stg.plan_mensual` (82.862); **no se acota el
censo de la ventana**, que era precisamente lo que las dejaba huerfanas; y no
se filtra ni se oculta ninguna obra en ninguna vista. El marcado de obras sin
datos sobrevive **como enriquecimiento**, no como filtro.

**EL HECHO QUE ABRE F-072**, medido el 2026-09-09 cruzando
`config/tables_sigrid.yaml` contra todo el SQL de
`etl_sigrid/infrastructure/postgres/sql/`:

| tablas ingeridas cada noche | las consume algun build | **no las consume nadie** |
|---|---|---|
| 56 | 25 | **31** |

Las 31: `apa`, `apu`, `asi`, `auxefp`, `auxobrtca`, `auxpag`, `auxpronat`,
`com`, `comlin`, `comprv`, `conact`, `conest`, `confir`, `ctrrec`, `cua`,
`dcarec`, `dcfprodes`, `dcfrec`, `dco`, `dcopro`, `dcorec`, `deffir`, `dnc`,
`dncpro`, `emp`, `hmo`, `hmores`, `obrprv`, `prvcer`, `prvobrpag`, `res`. Se
ingieren cada noche, ocupan disco y **la IA no las ve**, porque el MCP solo lee
las capas procesadas.

**EL PLAN, EN DOS FEATURES**, aprobado por el humano:

* **F-072 (`done`, prioridad 4)** — entender. Catalogo tabla por tabla: que
  es, grano, volumen, **% informado columna a columna**, por donde se une, y
  que preguntas de negocio permitiria responder que hoy no se pueden
  responder. **Solo lectura de principio a fin.** Cuatro bloques tematicos,
  un informe `progress/explore_F-072_*.md` por bloque, mas un catalogo que los
  une y los enruta a las features de construccion.
* **F-073 (pendiente, prioridad 5)** — construir. **Su contenido lo fija
  F-072.** Lo unico que ya se sabe que entra es la direccion de la obra en la
  capa de consumo y las marcas de obra con/sin datos. Buena parte del resto
  caera en features de dominio que YA existen en el backlog: F-055, F-056,
  F-057, F-058, F-067, F-038, F-037 y F-040.

**EL TOPE DE LA PASARELA ESTABA MAL EN MI CABEZA, y lo corrigio el humano.**
`azure-apps/sigrid_api.md` §4.1: la instancia `dev` tiene `MAX_ALLOWED_ROWS` en
**500.000**, no en 1.000 (ese es el tope por codigo, que dev sobreescribe), y
`MAX_QUERY_TIMEOUT_SECONDS` en **230**. Los 230 s **si** son un techo duro: es
el balanceador de Azure y subir el ajuste no da mas tiempo. El cliente es
`SigridApiClient.leer_sql(sql, parameters, max_rows)`.

**HALLAZGOS DE F-071 QUE SOBREVIVEN** (medidos, no supuestos): de los ocho
campos de direccion de `raw.obr`, **tres no son la direccion de la obra**
—`diride` es el **director de obra**, `perdir` su **persona de contacto** y
`entdiride` la direccion **del cliente**—; y los dos ejes de agrupacion que
faltaban, **municipio** y **provincia**, viven en `raw.auxmun` y `raw.auxpro`
via `obr.munide` y `obr.proide`. Lo demas, en
`specs/F-071-obras-sin-datos/design.md` §1.

## F-073 · SPEC ESCRITA (spec-author, 2026-09-10)

`specs/F-073-tablas-nuevas-y-enriquecimiento/` con los tres ficheros:
requirements 114/150, design 201/250, tasks 21 tareas.

**LA FRONTERA QUE TRAZA, y es lo que el humano tiene que aprobar.** Regla:
*F-073 publica DIMENSIONES y el MAESTRO DE OBRA; la feature de dominio publica
su HECHO y hace el CABLEADO*. Se queda con cuatro objetos —`maestro.centros_coste`
(el puente centro de coste -> obra), `maestro.obras` enriquecida,
`maestro.estados_documento` (`conest`, 193 filas) y `compras.formas_pago`
(`auxpag` + `auxefp`)— y deja fuera todo lo demas del censo. No duplica ninguna
ficha: el cableado de `conest` y `auxpag` a `compras.contratos` y
`compras.facturas` es literalmente el criterio 1 de `acceptance` de **F-067**.

**MEDIDO HOY, 2026-09-10, por el MCP y en solo lectura** (justifica las marcas):
sobre las 921 fichas de `maestro.obras`, **728 (79,0 %) tienen filas en
`stg.presupuesto`**, **368 (39,9 %) en `stg.plan_mensual`**, **349 (37,9 %) en
`mart.fact_seguimiento_mensual`** y **193 (21,0 %) no tienen ninguna de las dos**.
La diferencia plan/hecho son **19 obras, y ninguna al reves**.

**DECISIONES ABIERTAS QUE NECESITAN AL HUMANO:**

1. **La frontera con F-067** (arriba). Si el humano prefiere que las dos
   dimensiones vayan enteras a F-067, F-073 se queda solo con el puente y la
   obra, y hay que quitar R19-R23 y las tareas T5, T6, T9, T10.
2. **Las marcas leen de `stg`, no de `mart`** (DA-1 del diseño). `mart/01_ddl.sql`
   dropea `mart.fact_seguimiento_mensual` con CASCADE, asi que una vista de
   `maestro` colgada de ahi la destruye la nocturna siguiente —el incidente
   literal de F-047—. Coste declarado: `tiene_seguimiento` es superconjunto del
   hecho en 19 obras, y la ficha lo dice.
3. **`build_maestros` pasa a depender de `build_stg`** (DA-3). Consecuencia real:
   si `build_stg` falla, el orquestador marca `build_maestros` como SKIPPED, cosa
   que hoy no pasa. Es inocuo porque los cuatro objetos de `maestro` son vistas,
   pero cambia la conducta de la noche y conviene que este aprobado.

**LO QUE LA SPEC REFORMULA A PROPOSITO**: el criterio 2 de la `acceptance` de
F-073 exige que «donde esta la obra X» se responda sin explicar nada. Con
294/921 municipios y 305/921 direcciones informadas, eso no lo da el origen. La
spec lo convierte en R11 y R12: se publica igual, la ficha **declara el
porcentaje informado** y «no consta» es la respuesta correcta para dos de cada
tres obras. Ningun criterio exige cobertura minima.

## F-081 · IMPLEMENTACION ENTREGADA (2026-09-11) · las dos deudas del review de F-073

Rama `feature/F-081-deudas-review-F-073`, rigor `estandar`, `sdd=false`: el
contrato son los siete criterios `acceptance` de la ficha. Informe completo:
`progress/impl_F-081.md`.

**QUE CAMBIA**: `config/tables_sigrid.yaml` deja de mentir sobre que columna da
el nombre (`auxefp` -> `res`, y la entrada de `cen`, que atribuia a la tabla una
columna `res` **que no existe en Sigrid**); un test nuevo lo impide en el
futuro comparando el yaml con el SQL que publica el dato; y dos tests nuevos
cierran los dos huecos de mutacion que dejo F-073. **Ni `ventana_sql.py` ni
`build_stg_step.py` se tocan**: un agujero de test se tapa con tests.

**NO HAY VERIFICACIONES MANUAL.** Nada de lo cambiado altera lo que corre de
noche: el yaml solo cambia comentarios, el SQL de formas de pago solo su
cabecera, y la ficha del diccionario se republica sola con la version 20.

### CONSULTA AL HUMANO (no bloquea, pero conviene mirarla)

**La campana de mutacion de F-073 dio un SUPERVIVIENTE FALSO.** Su
superviviente numero 1 -`build_stg_step.py:732`, `and` -> `or`- **no sobrevive**:
medido el 2026-09-11 contra la suite entera y con los argumentos del propio
arnes (`-x -q --tb=no -p no:cacheprovider`), muere en 157,7 s a manos de
`test_f025_r10_las_sobrantes_solo_se_miran_en_la_reconstruccion_completa`, un
test que ya existia **byte a byte** en el commit que midio la campana
(`b6eda79`) y que no ha cambiado desde entonces. El informe de F-073 declara
`Timeouts: 0` y `base rota: 0`, asi que no fue ninguna de las dos cosas.

Importa porque un superviviente falso **manda a alguien a escribir tests para
un agujero que no existe**, y porque la confianza en el resto de veredictos de
la campana depende de saber por que paso. Auditar `harness/mutacion.py` no es
de esta feature -y el arnes es generico: la correccion iria a `arnes-base`-,
asi que queda como decision del humano.

## DECISION DEL HUMANO (2026-09-11): EL DESPLIEGUE ESPERA A F-080

**No se despliega F-073 + F-081 por separado.** El humano decidio esperar a que
F-080 cierre y **hacer un solo despliegue con las tres**. Se le expuso el
argumento contrario —que F-080 es el unico de los tres cambios con riesgo sobre
la ventana nocturna, y que desplegar junto impide atribuir una noche larga— y
aun asi prefiere tocar produccion una sola vez. **No lo repropongas.**

**Que implica, y conviene tenerlo presente:**

* **Nada de F-073 ni de F-081 existe hoy en la base.** El MCP no ve
  `maestro.centros_coste`, `maestro.estados_documento`, `compras.formas_pago` ni
  las once columnas nuevas de `maestro.obras`. Las verificaciones MANUAL de las
  dos features **siguen pendientes** y no se pueden ejecutar hasta el
  despliegue.
* **La nocturna sigue corriendo la imagen vieja cada noche**, que es lo
  correcto: no rompe nada y republica el diccionario que esa imagen lleva
  dentro.
* **Cuando se despliegue, el diccionario ira a la version 21** (19 de F-073, 20
  de F-081, 21 de F-080) y se publica **una sola vez**.
* **El despliegue se simplifica**: con F-080 cerrada, el arbol vuelve a estar
  limpio y **ya no hace falta el `git worktree`** que se necesitaba para no
  empaquetar el trabajo a medias. Se construye desde el directorio de siempre.

**La guia de despliegue, en cuatro comandos** (`infra/README.md` §«Despliegue
habitual»), y **por este orden**:

```powershell
powershell -NoProfile -File infra\05_check_prereqs.ps1   # solo lectura; si falla, PARA
powershell -NoProfile -File infra\70_build_image.ps1     # construye en Azure, tag rAAAAMMDD-hhmm
powershell -NoProfile -File infra\85_update_job.ps1      # el job pasa a usarla
az containerapp job show -g rg-datamart-seg-dev -n caj-datamart-seg-dev \
  --query "properties.template.containers[0].image" -o tsv
```

**El cuarto comando no es opcional**: la nocturna llego a correr una imagen de
diez dias antes sin que nadie lo notara. El tag que devuelva tiene que ser el
que imprimio el segundo.

Despues de la primera nocturna con la imagen nueva van, en este orden,
`check-raw-recuentos`, `check-declarados`, `check-diccionario` y, por ultimo,
`publicar-diccionario`, que es **la unica escritura** y la autoriza el humano.

## F-080 · IMPLEMENTACION ENTREGADA (2026-09-14) · VERIFICACIONES MANUAL

Rama `feature/F-080-vencimientos-forma-pago-y-texto-factura`, rigor `estandar`,
`sdd=true`. Informe: `progress/impl_F-080.md`. Las 29 tareas de `tasks.md`
hechas, con un commit cada una; T0 bis queda abierta a proposito porque es
MANUAL del humano. **`bash harness/init.sh` en verde, exit 0**: 4.677 tests
pasan, 179 saltados, 520,6 s con medicion de cobertura, y PUERTA COBERTURA
[OK] 93,9 % (825/879).

**EL CIERRE (T24-T29) DESTAPO SEIS COSAS, y conviene saberlas:** el portero
corre `pytest -x`, asi que el primer fallo escondia a otros cuatro. Dos eran de
F-080 --las fichas de `pagfor`/`pagtex` prometian un NULL que el SQL nunca
producia (arreglado con `NULLIF(x, '')`, medido: 1 NULL y 7 vacios de 165.802
filas de `dcf`), y el grano de `v_control_forma_pago` no nombraba
`contrato_id`-- y tres eran recuentos viejos: `TOTAL_TABLAS` de F-066 en 65
cuando son 68, el punto 3 de `R-SIGRID-CON` sin `auxban.res` ni `auxnap.res`, y
el inventario de `design_detalle.md` de F-006 en 142 objetos cuando son 150. La
sexta: `compras.documento_comentarios` habia dejado de ser LEGIBLE para el
guardian de proyecciones de F-006 y por tanto de estar vigilado; las ramas del
sello pasan a un CTE y no cambia ni una columna publicada.

**LA MUTACION NECESITO DOS CAMPANAS.** La canonica
(`progress/mutacion_F-080.md`) no juzga a F-080: su alcance son 3.789 lineas
calculadas contra un `dev` con 242 commits de retraso, solo 15 de sus 303
mutantes caen en `texto_comentarios.py` y el muestreo de 20 no cogio ninguno;
sus 6 supervivientes son de F-025 (dos, los mismos que ya senalo F-073) y van
analizados igual. La dirigida a los dos modulos de F-080 sin muestreo
(`progress/mutacion_F-080_modulos.md`) evalua los 27 y deja **1 superviviente,
que era un hueco real: una fecha imposible dentro del sello (`31/02/2026`)
estaba probada en el SQL y NO en el oraculo**. Tapado con
`test_f080_r25_una_fecha_que_no_existe_no_cuenta_como_sello`, y comprobado
mutante en mano que lo mata.

**DEUDA DECLARADA PARA EL DESPLIEGUE**: `azure-apps/datamart_seg_anual.md` dice
que el ETL ingiere **56 tablas** de Sigrid. Ya estaba viejo antes de F-080
(F-074 lo dejo en 65 sin tocarlo) y F-080 lo deja en **68**. Se actualiza al
desplegar, que es cuando la cifra se vuelve cierta en Azure.

**QUE SE PUBLICA**: `compras.vencimientos` (los 195.510 efectos de pago de las
facturas de compra), `compras.v_facturas_pago` (forma de pago + resumen de
efectos, una fila por factura), `compras.v_control_forma_pago` (factura contra
contrato, una fila por par), `compras.documento_texto` (el memo integro) y
`compras.documento_comentarios` (el memo partido, un comentario por fila). En
`raw` entran tres tablas nuevas (`auxnap`, `auxban`, `rpa`) y **`con.tex`**.

**LAS TRES COSAS QUE HAY QUE SABER Y NO SE VEN EN EL DIFF:**

* **Sumar los importes de todos los efectos de una factura los cuenta hasta
  tres veces.** El efecto que se dividio sigue en la tabla ANULADO junto a sus
  hijos, y el estado no lo distingue. Se filtra con `efecto_anulado = false`.
  Sobre `FR25/04222`: 92.478,49 filtrando, **288.123,92 sin filtrar**.
* **`fecha_real` vacia no significa «vivo»** (61,8 % de los efectos de factura),
  y **`orden` 1 de `documento_comentarios` es el comentario MAS RECIENTE**.
* **No se publica el enlace del efecto hijo a su efecto de origen**: `pag.padide`
  vale 0 en los 255.148 efectos. Igual que `con.serie`, de ahi que la serie se
  derive con `compras.fn_serie`.

### VERIFICACIONES MANUAL (humano) PENDIENTES DE F-080

Ningun agente las ejecuta: todas menos la 0 necesitan que el build haya corrido
contra la base, la 1 es una ESCRITURA y publicar el diccionario tambien.
**En este orden**, y de la 2 en adelante nada significa nada sin la 1.

0. **T0 bis · que la dimension de F-073 esta construida** (R20). Si no lo esta,
   todo lo que toque `v_facturas_pago` espera a la primera nocturna con la
   imagen nueva; el desarrollo no espera.

       SELECT count(*) FROM compras.formas_pago;   -- esperado: 69

1. **T7 · Medicion B del coste de ventana** (R4b). **Es una ESCRITURA.** Trae
   `con.tex` por primera vez:

       python main.py ingest --table con --full
       python main.py timings --last 10

   Y se compara la duracion de `ingest_raw.con` con las noches anteriores. El
   contraste con el presupuesto de referencia de 4 h esta en
   `progress/impl_F-080.md` §T8: con la medicion A delante, la ventana pasa de
   3 h 25 min a **~3 h 26 min**, con unos 34 min de margen. **No es una puerta**:
   si la medicion B lo desmintiera, se avisa por escrito y la feature sigue.

2. **Construir los objetos nuevos.** Sin esto no existen y todo lo de abajo mide
   el mundo de ayer:

       python main.py build-compras

3. **Los recuentos de los cinco objetos y de las tres tablas de `raw`.** Solo
   lectura. Los esperados estan medidos contra Sigrid el 2026-09-11 (T1, T2 y T4
   del informe), asi que una diferencia pequeña es el sistema vivo y una grande
   es un fallo:

       SELECT count(*) AS efectos,
              count(DISTINCT factura_id) AS facturas
       FROM compras.vencimientos;
       -- esperado: ~195.510 efectos / ~165.737 facturas

       SELECT count(*) FROM compras.v_facturas_pago;        -- esperado: ~165.759
       SELECT count(*) FROM compras.v_control_forma_pago;   -- ~80.400 pares
       SELECT count(*) FROM compras.documento_texto;        -- esperado: ~110.141
       SELECT count(*) FROM compras.documento_comentarios;  -- > documento_texto

       SELECT count(*) FROM raw.auxnap;   -- esperado: 3
       SELECT count(*) FROM raw.auxban;   -- esperado: 1.690
       SELECT count(*) FROM raw.rpa;      -- esperado: 3.919

   `v_control_forma_pago` no tiene esperado medido: las facturas CON contrato son
   ~80.435 (165.759 menos las 85.324 sin contrato) y el grano es el par, asi que
   la cifra tiene que ser **igual o algo mayor** que esa. Si es mucho mayor, el
   `DISTINCT` del enlace no esta haciendo su trabajo.

4. **El reparto de `estado_pago` contra los 10 estados** (R10). Lo medido el
   2026-09-11 sobre los efectos de factura: 10 Pagado 106.262 · 14 Agrupados
   55.476 · 2 Aprobado 20.848 · 1 Pendiente 10.436 · 5 En cartera 2.319 · 3
   Emitido 169. Si sale algun `estado_pago` a NULL, hay un estado fuera de
   catalogo y hay que mirarlo:

       SELECT estado_pago_codigo, estado_pago, count(*) AS efectos
       FROM compras.vencimientos
       GROUP BY 1, 2
       ORDER BY efectos DESC;

5. **El recuento de anulados** (R39, R40). Es la cifra de la que depende que los
   importes agregados sean ciertos:

       SELECT count(*) AS efectos,
              count(*) FILTER (WHERE efecto_anulado) AS anulados,
              round(100.0 * count(*) FILTER (WHERE efecto_anulado) / count(*), 1)
                  AS pct
       FROM compras.vencimientos;
       -- esperado: ~195.510 / ~76.215 / ~39,0

   Y la comprobacion que lo cierra, sobre la factura de la captura del correo:

       SELECT codigo_efecto, estado_pago, efecto_anulado, importe
       FROM compras.vencimientos
       WHERE codigo_factura = 'FR25/04222'
       ORDER BY codigo_efecto;
       -- esperado: 8 efectos, 3 con efecto_anulado cierto (los tres «Aprobado»),
       -- y los cinco vivos sumando 92.478,49

       SELECT num_efectos, num_efectos_anulados, importe_efectos_vivos
       FROM compras.v_facturas_pago
       WHERE codigo_factura = 'FR25/04222';
       -- esperado: 8 / 3 / 92.478,49  <-- el numero de la cabecera de Sigrid

6. **Efectos en remesa** (R41), y que el codigo de la remesa se resuelve:

       SELECT count(*) FILTER (WHERE remesa_id IS NOT NULL)      AS en_remesa,
              count(*) FILTER (WHERE codigo_remesa IS NOT NULL)  AS con_codigo
       FROM compras.vencimientos;
       -- esperado: ~40.090 / ~40.090 (los dos iguales: si el segundo es 0, el
       -- JOIN a raw.con de la remesa no esta resolviendo)

7. **LA PRUEBA RECONSTRUCTIVA DEL MEMO** (R26). Es la que hace innecesario
   fiarse del parseo: si el memo se reconstruye, no se ha tirado nada. Primero
   sobre una muestra:

       SELECT t.documento_id, t.codigo_documento, t.num_comentarios,
              t.texto = string_agg(c.bloque, E'\n --------------------------------- \n'
                                   ORDER BY c.orden) AS reconstruye
       FROM compras.documento_texto t
       JOIN compras.documento_comentarios c ON c.documento_id = t.documento_id
       GROUP BY t.documento_id, t.codigo_documento, t.num_comentarios, t.texto
       LIMIT 20;

   Y despues sobre el total:

       SELECT count(*) AS documentos,
              count(*) FILTER (WHERE NOT reconstruye) AS no_reconstruyen
       FROM (
           SELECT t.documento_id,
                  t.texto = string_agg(c.bloque,
                      E'\n --------------------------------- \n' ORDER BY c.orden)
                      AS reconstruye
           FROM compras.documento_texto t
           JOIN compras.documento_comentarios c ON c.documento_id = t.documento_id
           GROUP BY t.documento_id, t.texto
       ) x;

   **`no_reconstruyen` NO tiene que ser 0 necesariamente**: el separador se
   reconoce con tolerancia (tres guiones o mas) y ahi arriba se recompone con el
   canonico de 33, asi que un memo con otra longitud de separador sale como que
   no reconstruye sin que se haya perdido nada. Lo que **si** tiene que ser 0 es
   el invariante fuerte, que no depende del separador:

       SELECT count(*) FROM (
           SELECT t.documento_id
           FROM compras.documento_texto t
           JOIN compras.documento_comentarios c ON c.documento_id = t.documento_id
           GROUP BY t.documento_id, t.texto
           HAVING regexp_replace(t.texto, '\r?\n *-{3,} *\r?\n', '', 'g')
               <> string_agg(c.bloque, '' ORDER BY c.orden)
       ) x;
       -- esperado: 0. Si no lo es, los documentos que salgan tienen un bloque
       -- en blanco (que se tira a proposito) y hay que mirarlos uno a uno antes
       -- de dar el parseo por bueno.

   Y de paso, cuantos bloques no casan con el sello, que es la cifra que la ficha
   promete declarar cuando se mida:

       SELECT count(*) FILTER (WHERE NOT sello_reconocido) AS sin_sello,
              count(*) AS bloques
       FROM compras.documento_comentarios;

8. **Las tres puertas del diccionario y la publicacion.** `check-unicidad` lee
   las `clave_negocio` de las fichas nuevas, asi que comprueba de verdad el grano
   de los cinco objetos:

       python main.py check-unicidad
       python main.py check-declarados
       python main.py check-diccionario

   Las tres con **codigo 0**, y `check-diccionario` tiene que ver **150 fichas y
   150 objetos**, biyeccion exacta. Y despues, la unica escritura:

       python main.py publicar-diccionario

   **Version 21.** Lo publicado hoy es la 18.

### T27 · LA BATERIA DE TRES PREGUNTAS AL MCP (MANUAL, humano) · R34

Es la prueba de aceptacion de verdad de esta feature: si el diccionario esta
bien escrito, el MCP contesta **sin que se le explique nada en el prompt**. Se
le pregunta tal cual, en lenguaje natural, **sin nombrar tablas ni columnas y
sin darle pistas**, y se pegan sus respuestas aqui debajo.

**Antes de preguntar**: el MCP lee el diccionario publicado en `_meta`, no el
del arbol, asi que esto no significa nada hasta que `publicar-diccionario`
(verificacion 8 de arriba) haya corrido. Con la version 18 publicada, el MCP no
sabe que estos objetos existen.

1. **«Cuando vence la factura FR25/04222 y esta pagada?»**
   Lo que tiene que hacer bien: ir a `compras.vencimientos` o a
   `compras.v_facturas_pago`, y **no sumar los ocho efectos**: si contesta un
   importe de 288.123,92 en vez de 92.478,49, la ficha de la anulacion no ha
   servido de nada y hay que reescribirla. Tambien es correcto que avise de que
   tres efectos estan anulados.

2. **«Que dice el texto de la ultima factura que tenga una retencion?»**
   Lo que tiene que hacer bien: ir a `compras.documento_texto` o a
   `compras.documento_comentarios` --y NO a `raw.dcf.tex`, que esta informado en
   el 0,3 %--, y si cita «el ultimo comentario», que sea el de `orden = 1` y no
   el del `orden` mas alto.

3. **«Que facturas no cuadran con la forma de pago de su contrato?»**
   Lo que tiene que hacer bien: usar `compras.v_control_forma_pago`, **decir que
   la mitad de las facturas de compra no cuelgan de ningun contrato** y por lo
   tanto no estan en la comparacion, y no confundir «falta el dato en un lado»
   con «no coinciden» (para eso esta `forma_pago_comparable`).

**Si el MCP falla una, el problema es la ficha, no la pregunta.** La respuesta
se pega aqui con la fecha, y lo que haya que corregir del diccionario entra como
deuda de F-080 antes de cerrarla.

## DESPLIEGUE DEL 2026-09-15 · imagen `r20260915-1014`

**Hecho por el humano**, con las tres features ya cerradas y aprobadas:
**F-073**, **F-081** y **F-080**. Antes del despliegue se fusionaron las tres a
`main` en el commit de merge `c3baf88` (la rama de F-080 las contenia
encadenadas) y el humano hizo `git push origin main`.

| paso | resultado |
|---|---|
| `70_build_image.ps1` | imagen `acralbaranesdev.azurecr.io/datamart-seg-anual:r20260915-1014`, construida en ACR en 43 s |
| `85_update_job.ps1` | job apuntado; imagen anterior era `r20260910-0102` |
| Verificacion del job | `az containerapp job show` devuelve **`...:r20260915-1014`**, disparo `Schedule` |

**La comprobacion del job NO es opcional y por eso esta aqui**: la nocturna
llego a correr una imagen de diez dias antes sin que nadie lo notara.

**OJO CON UN FALSO SUSTO DEL SCRIPT**: la cabecera de `85_update_job.ps1`
imprime un tag calculado con la hora actual (`r20260915-1017`), que **no es el
que aplica**. El aplicado es el de «Imagen nueva» y el que devuelve `az`.

**`bash harness/init.sh` sobre `main` sale en ROJO por una sola razon, y no es
del codigo**: la ultima comprobacion del arnes prohibe que los agentes trabajen
en `main`. Lo que importa salio verde: **4.677 pasan, 179 saltados, 0 fallos**.

### PENDIENTE: la primera nocturna con esta imagen

**Decision del humano sobre CUANDO correrla.** Se le advirtio de que lanzarla a
mediodia compite por los creditos de CPU del `psql-albaranes-rs9k2`, que es
**compartido** con albaranes, partes, remesas, el portal y facturas: dia y noche
gastan la misma hucha y, a cero, todo va unas cinco veces mas lento.

Cuando la nocturna haya corrido, **en este orden**:

```
python main.py check-raw-recuentos    # 68 tablas, ocho mas que antes
python main.py check-declarados
python main.py check-diccionario
python main.py publicar-diccionario   # UNICA escritura; sube a la version 21
```

Y las verificaciones MANUAL propias de cada feature, ya anotadas mas arriba:
las de F-073 (recuentos 804/683, 193, 69, 921 y las 21 columnas, mas la prueba
del puente 261/261) y las de F-080 (T0 bis, T7, T26 y T27).

## F-078 · MATERIALIZAR FactCPTipologia (en curso, 2026-09-15)

Rama `feature/F-078-materializar-cp-tipologia`, rigor `critico`, `sdd=false`.
Informe: `progress/impl_F-078.md`, con el plan de tareas numerado.

**HAY UNA NOCTURNA EN CURSO** (job lanzado a mano con la imagen
`r20260915-1014`, `run-all --full`, unas 3 h 30). Por eso el implementer **no
ejecuta ninguna escritura contra Azure**: `build_mart` dropea y reconstruye, y
cruzarse con la nocturna es buscarse un problema. La autorizacion del humano del
2026-09-09 para construir las tres tablas a mano es ANTERIOR a esta nocturna.

### VERIFICACIONES MANUAL (humano) · cuando la nocturna haya TERMINADO

En este orden y con el codigo de la rama ya en el arbol:

```
python main.py build-mart              # construye las tres tablas nuevas
python main.py check-cp-tipologia      # las cifras no cambian: diferencias = 0
python main.py inspect-cp-tipologia --obra <obra> --anio 2025
python main.py check-declarados
python main.py check-diccionario
python main.py publicar-diccionario    # sube a la version 22
```

Lo que hay que ANOTAR de cada una (criterios 3 y 4 de la ficha, que no se
demuestran afirmando): el **tiempo** que tarda el sub-paso `cp_tipologia` de
`build-mart` (lo imprime el log `mart_substep_done`) y sus filas, el **numero de
diferencias** que dice `check-cp-tipologia` —tiene que ser **0**— y el tiempo de
un `SELECT * FROM mart.v_pbi_cp_tipologia` contra Azure. Falta ademas abrir el
`.pbix` y refrescar **FactCPTipologia** sin tocar una linea del `.pq`
(criterio 2), y que `check-diccionario` de biyeccion exacta con **153 fichas y
153 objetos** (criterio 6).

**DOS AVISOS SOBRE `check-cp-tipologia`, que no son cosmeticos.** (1) Recalcula
la vista de antes, que es *la consulta que no terminaba en 60 s*: con
`--obra <obra>` se desploma y sirve de sonda antes de lanzarla entera. (2) Hay
que lanzarlo **el mismo dia** en que se construyo la tabla: la mitad izquierda
evalua `CURRENT_DATE` ahora y la derecha lo lleva **congelado del build**, asi
que si entre medias cambia el mes, las dos cortan en meses distintos y las
diferencias que salgan son legitimas. Ese congelado es el **unico** cambio de
semantica de la feature y esta escrito en el SQL, en la ficha y en el `--help`.

El detalle completo --decisiones, riesgos y evidencias-- en
`progress/impl_F-078.md`.

## F-078 · LAS VERIFICACIONES MANUAL, EJECUTADAS EL 2026-09-15 CON SU RESULTADO REAL

El review (pasada 1) devolvio **CHANGES_REQUESTED** sin un solo defecto de
codigo: faltaba **evidencia** de seis criterios. El humano **autorizo de nuevo
la escritura** esa tarde —la del 2026-09-09 habia caducado con la nocturna— y se
ejecutaron, en este orden y contra el Postgres de Azure.

**Contexto**: la nocturna `caj-datamart-seg-dev-4kvgq5q` (imagen
`r20260915-1014`) habia terminado a las 11:44 UTC, `Succeeded`, en **3 h 22
min**, y con `check-declarados` y `check-diccionario` en verde sobre `main`
(150/150, version 21).

### 1 · `python main.py build-mart` — criterios 1 y 4

| sub-paso | duracion | filas |
|---|---|---|
| `build_fact` | 1.157,74 s | 5.367.594 |
| `agg_categoria` | 92,65 s | 24.805 |
| **`cp_tipologia` (el nuevo)** | **1.162,06 s** | **1.740** |
| **total `build_mart`** | **2.414,6 s** | 5.394.139 |

**El paso nuevo cuesta 19 min 22 s**, casi lo mismo que el hecho principal, y
eso con solo 1.740 filas escritas: el coste no esta en escribir, esta en
calcular la version vigente y el corte temporal. **La ventana nocturna pasa de
3 h 22 min a ~3 h 41 min**, aun por debajo de las 4 h de referencia, pero el
margen baja de 38 a ~19 min. **Es el intercambio acordado**: ese calculo dejaba
de pagarse en cada consulta.

### 2 · `python main.py build-cierre` — obligatorio y NO opcional

`mart/01_ddl.sql` y `mart/03_agg_categoria.sql` hacen `DROP TABLE … CASCADE`, y
`cierre/06_views_planif_vs_real.sql` lee de `mart.fact_seguimiento_categoria`.
**Reconstruir el mart a solas deja el cierre roto** —el incidente de F-047 en
pequeño—. Ejecutado despues: `[SUCCESS] build_cierre rows=16.972
duration=2.943,0 s`.

### 3 · `python main.py check-cp-tipologia` — EL CRITERIO 3, EL QUE MANDA

* **Sonda previa** (`--obra 650280`): `OK 23 filas y CERO diferencias`, en 3 s.
* **Comparacion completa**, 14:31:01 → 14:59:53 UTC (**28 min 52 s**):
  **`OK 1740 filas y CERO diferencias: materializar no cambio ninguna cifra`**.

### 4 · Cronometro de la consulta — criterios 4 y 8

| consulta | resultado |
|---|---|
| `SELECT * FROM mart.v_pbi_cp_tipologia` | **1.740 filas en 0,81 s** |
| `count(*)` de `mart.v_master_versiones_tipadas` | 4.415 filas en 0,21 s |
| `count(*)` de `mart.v_master_vigente_anual` | 748 filas en 0,26 s |

Antes **no terminaba** y colgaba Power BI. La ventana de 30 s del MCP deja de
ser un problema por un factor de ~37.

### 5 · Las dos puertas — criterios 6 y 7

* `check-declarados`: **153 declarados / 153 construidos**, salida **0**, con
  `config/objetos_pendientes.yaml` **vacio**.
* `check-diccionario`: **153 fichas / 153 objetos**, biyeccion exacta. Primero
  salio **KO con codigo 1** porque el arbol iba por la **22** y lo publicado era
  la **21**; tras `publicar-diccionario` (199 filas, 964 columnas, 16 reglas,
  hash `89d29bab993c`) repite en verde con **codigo 0**.

**AVISO DE METODO, para no repetirlo**: los primeros `EXIT=$?` que se leyeron
venian **despues de una tuberia a `tail`**, asi que eran el codigo de `tail` y
no del comando. Los codigos de arriba estan medidos sin tuberia.

### Lo que sigue pendiente de F-078

El criterio 2 exige que **Power BI cargue `FactCPTipologia` con el `.pq` actual
sin tocar una linea**, y eso **solo lo puede probar el humano** abriendo su
informe. Es lo unico que ningun comando puede demostrar.

## 2026-09-16 · F-083 cerrada: el criterio 6 verificado por el MCP

El reviewer dio **APROBADO** en la pasada 1 dejando abierto el **criterio 6**,
que no lo cierra ningun comando: hay que preguntarle al MCP, sin explicarle
nada, lo que Juan Romero no podia preguntar. Hecho el 2026-09-16.

Antes se publico el diccionario: **version 23**, hash `cdbbe0996c67`, **153
objetos y 969 columnas**, y `check-diccionario` repitio en verde con **codigo
0** (medido sin tuberia).

La pregunta, tal cual, agrupando las facturas vencidas y sin pagar por el
estado de la FACTURA (no por el del efecto):

```sql
SELECT f.estado, count(DISTINCT v.factura_id) AS facturas,
       round(sum(v.importe), 2) AS importe_pendiente
FROM compras.vencimientos v
JOIN compras.facturas f ON f.factura_id = v.factura_id
WHERE v.efecto_anulado = false
  AND v.fecha_vencimiento < current_date
  AND v.estado_pago_codigo <> 10
GROUP BY f.estado ORDER BY sum(v.importe) DESC
```

Reparto real: **5.233 «Aprobado pago» (26.873.652 EUR)**, 382 «Fra. GG
Contabilizada», 106 «Aprobada Jefe de grupo», 49 «Contabilizada», **26
«Rechazada»**, 26 «Recibida», 16 «Aprobada por jefe de obra» y 15 «Aprobada
Administracion». Eso es exactamente lo que el correo pedia y antes no se podia
separar del estado del efecto.

**Aviso que queda en la ficha**: hay dos parejas de estados casi homonimos
—`APR`/`APR_DG` ambos «Aprobado pago», `REC`/`REC_ADM` ambos «Recibida»—, asi
que **se filtra por mnemonico, nunca por el literal**.

## 2026-09-16 · Despliegue de F-083

Imagen construida: **`acralbaranesdev.azurecr.io/datamart-seg-anual:r20260916-2212`**.
Es el tag que tiene que verse en los logs del job y en `python main.py version`.

`85_update_job.ps1 -Tag r20260916-2212` lanzado a las **20:13 UTC**, con **3 h 46
min de margen** frente al cron de las 00:00 UTC. La leccion de F-078 —la
nocturna del 16 corrio con la imagen vieja y deshizo la feature— no se repite
esta vez.

## 2026-09-17 · F-084 verificada en la base, y el MCP que sirve un diccionario viejo

El humano ejecuto las tres verificaciones MANUAL que ningun agente puede hacer.

**`build-compras`: exit 0, 233,9 s, 3.136.919 filas.** El sub-paso `documentos`
tardo 88,3 s. **Es la unica validacion real del CUERPO de
`compras.fn_estado_documento`**: hasta aqui solo se habia validado que el parser
la aceptaba.

**El grano, medido por el MCP contra la tabla construida**: `compras.contratos`
publica **18.994 filas / 18.994 `contrato_id` distintos**, y **18.994 con estado
(el 100 %)**. El lateral no multiplica. Los siete estados del tipo 44 suman
exactamente 18.994: FIR 13.475, TER 3.179, **EPF 808**, PFP 576, RFP 548, COMD
232, RES 176.

**Las cifras bailaron respecto a lo que midieron los agentes el 16-09** —18.978
filas y 818 enviados— **porque la nocturna del 17 reingirio**: 16 contratos
nuevos y diez que se firmaron. Es la tabla viva, no la feature. `status`
confirma que `raw.ctr` tiene **18.994**, las mismas.

**`publicar-diccionario`: version 24**, hash `292f63baaf51`, **154 objetos, 972
columnas**, cobertura 100 %.

### EL HALLAZGO: el servidor MCP cachea el diccionario (ficha F-089)

Publicada la 24, se pregunto por las dos vias **en el mismo minuto**:

* **Por SQL (`_meta.v_diccionario`)**: `compras.contratos` con **15 columnas** y
  las tres nuevas con su significado entero, el aviso de filtrar por
  `estado_codigo` y los `ejemplos_preguntas` con el OJO de la pregunta trampa.
  **Correcto.**
* **Por `describir_tabla` del MCP**: **12 columnas** y las tres nuevas con el
  significado **vacio**. Llamado **dos veces despues** de publicar.

El servidor leyo el diccionario al arrancar y no lo vuelve a mirar. **La
nocturna publica cada madrugada, asi que la deriva es diaria y silenciosa**, y
la propia cabecera del servidor lo delata: anuncia la **version 12** del
2026-09-03 con 103 objetos cuando la base va por la **24** con 154. **Catorce
dias desfasado sin que nadie lo notara.**

**No es un fallo de F-084**: el dato esta publicado y verificado por SQL. Pero
obliga a **reiniciar el MCP a mano** para ver cualquier ficha nueva, y rompe la
verificacion «se responde por el MCP» de toda feature que publique diccionario.

## 2026-09-17 · F-084 desplegada

Imagen: **`acralbaranesdev.azurecr.io/datamart-seg-anual:r20260917-1359`**,
confirmada en el job a las **12:02 UTC**, con doce horas de margen frente al
cron. Hacia falta desplegar aunque F-084 solo toque SQL: `compras/00_setup.sql`
y `compras/01_documentos.sql` **viajan dentro de la imagen**, y sin el tag nuevo
la nocturna habria reconstruido `compras.contratos` **sin la columna de estado**,
deshaciendo lo construido a mano. Es lo que paso con F-078 el 16-09.

**AVISO SOBRE LA SALIDA DE `85_update_job.ps1`, para no volver a dudar**: su
cabecera anuncia una `Imagen` que **NO es la que se despliega**.
`infra/00_vars.ps1:189` calcula `$TAG` con `Get-Date` **cada vez que se carga**,
asi que a las 14:00 locales la cabecera dijo `r20260917-1400`, un tag que no
existe en el registro, mientras se desplegaba `r20260917-1359`. Lo que vale es
la linea **`Imagen nueva`** y la tabla de confirmacion. Cosmetico, pero despista
justo en el momento de comprobar un despliegue.

## 2026-09-22 · F-057 verificada en la base por el humano

Las verificaciones MANUAL que ningun agente puede hacer, en este orden:

* **`build-personal`: 7,2 s**, 2.618 recursos y **330.853 lineas de parte** (330.638
  en la medicion de la spec: la diferencia son partes nuevos de la nocturna).
* **`check-declarados`: 158 / 158**, los 154 anteriores mas los cuatro de
  `personal`.
* **`check-unicidad`**: los tres objetos de `personal` en **OK**. Sale con codigo 1
  por **`cierre.v_pbi_planif_vs_real` (F-051)**, con las mismas 204 combinaciones y
  472 filas de siempre: no es de F-057. Subida a prioridad 1 por el humano ese dia.
* **`check-relaciones`**: las **seis** relaciones de `personal` unen; la de recursos
  hacia partes al 50 %, legitimo (no todos los recursos imputan horas). El codigo 1
  lo dan dos timeouts y cuatro avisos preexistentes, ninguno de F-057.
* **`publicar-diccionario`: version 25**, 158 objetos, 1.015 columnas, contexto de
  **30 filas** (la cifra que el diccionario decia mal como 29).
* **`apply-grants`: 35 permisos con `personal` incluido**, y `raw.emp`, `raw.res`,
  `raw.reshor` y `raw.emphis` **excluidas** del rol del MCP.

**INCIDENTE QUE NO DEBE REPETIRSE**: el primer `apply-grants` dio permiso solo a
**nueve** esquemas, sin `personal`, porque **el `.env` local del humano fijaba
`PG_CONSUMPTION_SCHEMAS` con la lista antigua** y manda sobre el valor por defecto
del codigo. El humano lo corrigio y el segundo salio bien. En Azure no pasa: el job
no fija la variable. **Leccion**: una lista escrita en dos sitios diverge; lo
correcto es no fijarla en el `.env` y dejar que mande el defecto del codigo.

**LO QUE SIGUE FUERA DE ESTE REPOSITORIO**: el servidor MCP tiene **su propia lista
blanca de esquemas**. Consultado el 2026-09-22, responde «el esquema 'personal' esta
fuera del ambito autorizado. Esquemas disponibles: _meta, aux, cierre, compras,
maestro, mart, retenciones, stg». Los `GRANT` de la base ya estan; lo que falta es
anadir `personal` a esa lista, y ese servidor no vive aqui (misma frontera que
F-089).

## >>> PARA RETOMAR LA PROXIMA SESION (escrito el 2026-09-22 al cerrar F-057) <<<

**Ninguna feature en curso.** F-057 cerrada y mergeada. Cola por prioridad:
**F-051 (p1)** · F-055 y **F-093 (p2, empatadas)** · F-038 (p4) · F-089 (p6).

### 1 · URGENTE: fichar lo que salio el 2026-09-22 (el humano no dio aun el OK)

Todo **medido**, con su informe en `progress/`; falta escribir las fichas. Se
propusieron estas prioridades y el humano **no las confirmo todavia**:

| | que | prioridad propuesta | informe |
|---|---|---|---|
| 🔴 | **Retenciones infladas x4**: arreglo inmediato de lo publicado | 3 | `explore_retenciones_contabilidad_fin_obra.md` |
| 🔴 | **El filtro del 250 %** (`stg/08_plan_mensual.sql:515`) | 5 | `explore_bug_plan_mensual_meses.md` |
| 🟠 | Retenciones desde la contabilidad, con fin de obra y plazo (amplia F-059) | 8 | idem retenciones |
| 🟠 | El cierre de gestion en el diccionario | 8 | (ver abajo) |
| 🟠 | Las condiciones del contrato: forma de pago y retencion (sale de F-067) | 9 | `explore_organigrama_y_forma_pago.md` |
| 🟠 | El organigrama de obra: delegado, jefe de grupo, jefe de obra | 9 | idem |
| 🟡 | Conciliar IMPORTES entre capas (el guardian que habria cazado el 250 %) | 10 | — |
| ⚪ | Publicacion atomica del cierre | 20 | — |

**Las dos rojas son datos MAL publicados hoy en produccion**:
* **Retenciones**: `retenciones.movimientos` da **35,5 M EUR vivos a proveedor; son
  ~8,35 M**. El estado sale solo de `fecrea` y no mira `fecbaj` ni `est`: cuenta los
  originales agrupados Y el agrupador (doble conteo) y lo ya pagado. **El orden de
  magnitud falso (34,7 M) esta escrito en `contexto_bbdd`, que lee el MCP.** La
  contabilidad cuadra al centimo con lo vivo real en FERMALUX (64.201,96).
* **250 %**: el filtro borra la subida y conserva la bajada. **89 M EUR ausentes en
  `stg`**, **46.889 EUR en `mart` vigente**. El filtro SI caza basura (68,4 M EUR de 29
  series absurdas en origen), pero incluso ahi deja el total mal: quitar el descarte y
  MARCAR, no borrar. **Toca la version 28 de la 0686 que Juan valido**: avisarle.

**Decisiones del humano que siguen abiertas**:
* Retenciones: **que fecha es «fin de obra»** (fin real cubre solo el 25 % del
  importe vivo; 85 obras cerradas no tienen fin real) y **que plazo** (hoy Sigrid
  aplica factura + 15 meses en el 97,8 %; la garantia del cliente, 12 meses, no es la
  del subcontrato).
* Organigrama: **dos preguntas a Juan** —que campo es para el «jefe de obra» (el
  candidato es el tecnico responsable, pero en 160 de 479 obras es un jefe de grupo) y
  si el «agente» (`obr.ageide`, 471 obras) es el jefe de grupo (coincide en 34 de 36)—.
  **No publicar el codigo del agente**: en 17 tiene formato de n.º de la Seg. Social.

**Cierre de gestion, ya decidido por el humano**: `importe` (sin coeficientes) es la
venta de gestion e `importe_oficial` (con) la oficial; **el diccionario de
`stg.presupuesto.importe_oficial` dice hoy «Es la columna de VENTA» a secas y hay que
corregirlo**. Los historicos son las versiones `Cierre mensual`: no se guarda nada,
solo se documenta; los ocho cierres sin version mensual se marcan provisionales.

### 2 · Pendientes fuera de este repositorio

* **`mcp-bbdd`**: anadir `personal` a `servidor.esquemas_permitidos` en
  `config/config.yaml` y desplegar. El humano tiene el encargo redactado.
* **Sistemas**: la raiz fisica del repositorio documental, para F-090.

### 3 · Deudas del lider

* **Portar a `arnes-base`** dos mejoras de F-057 que valen para cualquier proyecto
  (regla de propagacion obligatoria, NO hecho aun): (a) **para cerrar un conjunto,
  lista blanca**, y una lista negra se valida contra los nombres reales del origen;
  (b) **si una feature cambia la cardinalidad de algo citado en prosa, se busca el
  numero viejo solo** (`\bnueve\b`), no la frase. Van a `CHECKPOINTS.md` C4.
* **Purgar este `current.md`** de las secciones de features ya cerradas (pedido por
  el reviewer de F-057, cambio 8).

## 2026-09-22 · F-057 desplegada

Imagen **`acralbaranesdev.azurecr.io/datamart-seg-anual:r20260922-1158`**,
confirmada en el job con `az containerapp job show` (la cabecera de
`85_update_job.ps1` anunciaba `r20260922-1200`, que es el tag calculado con la hora
y no existe: lo que vale es «Imagen nueva»). La nocturna del 23 construira
`personal` y publicara el diccionario 25. Sustituye a `r20260917-1359`.

## 2026-09-22 · F-095 · SPEC ESCRITA (spec-author), pendiente de aprobacion

Entregado `specs/F-095-retenciones-contabilidad-fin-obra/` (requirements
150/150, design 242/250, 26 tareas). **Resumen, hallazgos y consultas:
`progress/spec_F-095.md`.** La ficha sigue `pending`; va detras de F-094
(precondicion escrita en la spec).

**Decisiones que necesita validar el humano antes de implementar** (opciones,
cobertura medida y recomendacion en `design.md` §Decisiones para el humano):
H1 que fecha es fin de obra y que hacer con las 83 obras terminadas sin ella;
H2 que plazo se suma (falta que Negocio fije el valor fijo); H3 obra de las
bajas sin centro (4,27 M€); H4 ingerir `rac` (filtrada o entera, a acordar con
F-091); H5 lado cliente fuera o dentro; H6 retirar F-059 y F-045; H7 como se
presentan los 3,28 M€ que no cuadran.

**Aviso para F-094**: en `cob` el criterio de `pag` («viva de verdad») da 2,12 M€
frente a 13,81 M€ de saldo contable de cliente: no se traslada tal cual.

### F-095 · decisiones del humano incorporadas (2026-09-22, segunda pasada)

H1-H7 contestadas e incorporadas a la spec (detalle en `progress/spec_F-095.md`).
Fin de obra = inicio de garantia, con respaldo «ultimo cierre con movimiento + 1
mes»: 97,0 % del vivo con fecha, 17 obras sin ella. Plazo `plaret` -> `plagar` ->
12. F-059 se retira como absorbida; el resto de F-045 lo hace F-094. La spec ya
no tiene decisiones abiertas: queda la aprobacion del humano y que F-094 este
`done`.

## 2026-09-23 · F-102 · SPEC APROBADA (resumen de la fase de spec)

La spec paso cinco rondas con el humano; las intermedias (ficha principal
aplicada tambien a `stg.obras`, `obra_principal_id` en `compras`, D5 abierta)
quedaron **sustituidas** y su historia esta en `progress/spec_F-102.md` y en
el historial de la rama. Lo aprobado el 2026-09-23, sin decisiones abiertas:

- **Modelo**: las obras (y los recursos) son por empresa; el mismo codigo es la
  misma obra vista desde cada empresa, SIN consolidar. Solo se publican
  identificadores: `obra_id` sigue siendo la clave tecnica.
- `maestro.obras` gana `empresa_id`, `nombre_empresa` (se ingiere `auxemp`,
  D3), `clave_obra` (`<empresa>-<codigo>`), `num_fichas_codigo`,
  `es_ficha_principal` (la ficha de la empresa 1) y `obra_principal_id` (solo
  aqui, como referencia; no sirve para agregar hechos de otras empresas).
- Las cinco vistas de consumo de `compras` con obra publican `empresa_id` y
  `clave_obra`, **no** `obra_principal_id`. Ningun `obra_id` publicado se
  reescribe (D2 A).
- `personal.recursos` gana `empresa_id`, `nombre_empresa` y `clave_recurso`;
  sin marca de «misma persona en otra empresa» (D5 A).
- **`stg.obras` NO cambia**: difiere de la ficha de Ruesma en 0581, 0606, 0671 y
  0720, y lo resuelve **F-106**. `facturas` es independiente, sin aviso (D4).
- Regla nueva `R-CODIGO-POR-EMPRESA`.

Cifras y consultas de la medicion: `progress/spec_F-102.md`.

## 2026-09-25 · F-108 · CERRADA (`done`, APROBADO) · claves alternativas · DESPLEGADA Y PUBLICADA

> **2026-09-25 ~19:46 UTC**: imagen `r20260925-2144` desde `main` 79a4505 (el job
> pasa de `r20260925-0233`); diccionario **version 33** publicado (hash
> e11e2586f079, `check-diccionario` OK) y MCP reiniciado (sirve la v33). Sin
> builds: F-108 no toca datos.

Rama `feature/F-108-claves-alternativas` (desde `main` 323910f). Ficha a
`in_progress`. Decisiones D1-D5 aprobadas (`progress/spec_F-108.md`).

- **Desviacion acordada con el lider (D5)**: la version del diccionario sube a
  **33**, no a 31 como dice la spec: `main` ya esta en la 32 (F-095 y sus
  cifras). `test_f108_r19` exige `>= 33` y la cabecera `version 33 (F-108`.
- T1 hecha: `tests/test_f108_claves_alternativas.py` en RED (58 fallan, 4 pasan:
  los controles y las guardas de R16, que ya se cumplen por construccion).
- T2-T7 hechas (dominio, cargador, `unicidad_sql`, comando y JSONB, seis claves
  declaradas y version 33, relaciones de `compras` a `N:1`).
- R23: `test_f107_r4_la_version_sube_a_30` ya exigia `>= 30` en `main` (lo
  ajusto F-095); no se toca. `test_f102_r22` exige ahora `N:1`.
- T8: las guardas R16 y R17 son tests de T1; pasan sin codigo nuevo.
- T9 hecha (ARCHITECTURE + `azure-apps` commit local `ae8edd3`).
- T10: la primera campana (`--base main`, 4 workers por defecto) salio con
  codigo 3: «LINEA BASE SIN TERMINAR», la suite limpia no cupo en 600 s con 4
  workers compitiendo. Se relanza como indica el propio mensaje de la
  herramienta: `--workers 2 --timeout 1800` (linea base 9.000 s). Sin tocar
  `harness/rigor.json`.
- T10 hecha: 20 mutantes, 15 muertos; 4 supervivientes (recuento del resumen de
  `check-unicidad`) cerrados con test, 1 equivalente (`ensure_ascii`).
- T12: `bash harness/init.sh` ENTORNO LISTO (5.486 passed, cobertura 95,1 %).
- **Queda T11 MANUAL (humano)**: `check-unicidad` y `--todos` con su `.env`,
  y `publicar-diccionario` (version 33). Informe: `progress/impl_F-108.md`.
