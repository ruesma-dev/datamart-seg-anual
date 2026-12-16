<!-- specs/F-166-ficha-obra-completa/requirements.md -->
# F-166 · Requisitos · La ficha de obra completa

Pedida por Juan Romero (correos del 2026-11-19 y del 2026-11-24) con la obra 0723 de ejemplo.
Escritos para las recomendaciones de `design.md` §9 (D1 a, D2 a, D3 a, D4 a, D5 a, D6 a, D7 a),
APROBADAS por el humano el 2026-12-14. Recuentos al día con `main` tras F-169 y F-111 (102 tablas, diccionario v91).
La medición está en `progress/spec_F-166.md` (Azure y Sigrid, solo lectura, 2026-12-10).

Vocabulario: «ficha» es una fila de `raw.obr` (una por obra y empresa, `R-CODIGO-POR-EMPRESA`);
«persona de la obra» es cualquiera de los seis cargos de R13; «código de persona» es `con.cod` de
un empleado (tipo 43) o de un agente (tipo 7), que en 109 de 119 personas es su número de
afiliación a la Seguridad Social.

## Ingesta: el catálogo de delegaciones

- **R1.** El sistema debe ingerir `auxdel` de Sigrid en `raw.auxdel` con refresco completo
  (`incremental_column: null`) y SIN las columnas de personas, contacto y cotización: `empdelcod`,
  `empsdecod`, `empadmcod`, `empteccod`, `emails`, `dir`, `ccopro`, `cconum` y `ccodig` en
  `exclude_columns` (hoy vacías las nueve; un código de persona es un número de afiliación).
  (capa: unit)
- **R2.** El sistema debe declarar 102 tablas de ingesta: los tests que fijan hoy 101
  (`grep -rn "== 101" tests/`; F-169 ya sumó `cypcyp`) pasan a 102 con su comentario «+1 de F-166 (`auxdel`)». (capa: unit)
- **R3.** El diccionario debe tener ficha de `raw.auxdel` en `config/diccionario/raw.yaml`, con el
  patrón de la de `auxemp` (consumo no recomendado; el nombre ya resuelto está en `maestro.obras`)
  y la lista de columnas excluidas con su motivo. (capa: unit)

## Dominio: los cargos de la obra

- **R4.** `etl_sigrid/domain/ficha_obra.py` debe declarar `CARGOS_CAMPO_EXTENDIDO`, el mapa del
  código de campo extendido de OBRA (`defext` tipo 42) a su cargo: `'25'` → `DELEGADO`, `'20'` →
  `JEFE_GRUPO`, `'5'` → `JEFE_ADMINISTRACION`, `'10'` → `ADMINISTRATIVO_OBRA`; y
  `CARGOS_FICHA` con `AGENTE_COMERCIAL` (`obr.ageide`) y `TECNICO_RESPONSABLE` (`obr.empide`).
  (capa: unit)
- **R5.** `cargo_de_campo_extendido(cod)` debe devolver el cargo de R4 para esos cuatro códigos
  (también con espacios alrededor) y `None` para cualquier otro, incluido `'15'` (la versión, D7).
  (capa: unit)
- **R6.** Los literales de código y cargo del SQL de `maestro/01_obras.sql` y de
  `personal/07_obra_personas.sql` deben ser exactamente los de R4: un test los extrae del SQL y
  los compara con el mapa (patrón de F-164). (capa: unit)

## `maestro.obras`: la ficha completa

- **R7.** `maestro.obras` debe conservar sus 28 columnas actuales en su orden y añadir AL FINAL, en
  este orden: `delegacion_id`, `codigo_delegacion`, `nombre_delegacion`, `es_ute`,
  `es_obra_publica`, `debe_presentar_documentacion`, `agente_comercial_id`,
  `incremento_precio_compra`, `aplica_incremento_compra_venta`, `obra_potencial_id`,
  `clave_obra_potencial`, `usa_fecha_tarifa_ventas`, `usa_fecha_tarifa_compras`, `almacen_id`,
  `codigo_almacen`, `nombre_almacen`, `almacen_alquiler_id`, `codigo_almacen_alquiler`,
  `nombre_almacen_alquiler`, `delegado_id`, `jefe_grupo_id`, `jefe_administracion_id` y
  `administrativo_obra_id`. (capa: unit)
- **R8.** `delegacion_id` debe ser `NULLIF(o.delide, 0)`, y `codigo_delegacion` y
  `nombre_delegacion` el `cod` y el `res` de `raw.auxdel` por `ide`, leídos en un lateral con
  `ORDER BY ide LIMIT 1`. SI el `ide` no está en `raw.auxdel`, ENTONCES `delegacion_id` se publica y
  el código y el nombre van a `NULL`. (capa: unit)
- **R9.** `es_ute`, `es_obra_publica`, `debe_presentar_documentacion`,
  `aplica_incremento_compra_venta`, `usa_fecha_tarifa_ventas` y `usa_fecha_tarifa_compras` deben ser
  `BOOLEAN` no nulos: `COALESCE(<campo>, 0) <> 0` sobre `tipute`, `tippub`, `tipdop`, `incapl`,
  `tarventip` y `tarcomtip`. (capa: unit)
- **R10.** `incremento_precio_compra` debe ser `obr.inccom` casteado a `NUMERIC` (en `raw` es
  `double precision`), sin `NULLIF`: 0 es «sin incremento», y la marca de R9 dice si se aplica.
  (capa: unit)
- **R11.** `obra_potencial_id` debe ser `NULLIF(o.obrpotide, 0)` y `clave_obra_potencial` la
  `<empresa>-<código>` de la FICHA POTENCIAL (su propio `con.emp` y `con.cod`), nunca la empresa de
  la obra que la cita (`R-CODIGO-POR-EMPRESA`). (capa: unit)
- **R12.** `almacen_id` y `almacen_alquiler_id` deben ser `NULLIF` de `almide` y `almmatide`, y su
  código y nombre el `cod` y el `res` de `raw.con` por ese `ide`. (capa: unit)
- **R13.** `delegado_id`, `jefe_grupo_id`, `jefe_administracion_id` y `administrativo_obra_id`
  deben ser el `valn` (0 → `NULL`) de `raw.conext` con `conide = obra_id` y el `cod` de R4, cada uno
  en un lateral con `ORDER BY ide LIMIT 1`. `agente_comercial_id` es `NULLIF(o.ageide, 0)`.
  (capa: unit)
- **R14.** `01_obras.sql` NO debe publicar el nombre ni el código de ninguna persona de la obra: no
  une `raw.con` por `ageide`, `empide` ni por el `valn` de `raw.conext`, y no lee `raw.emp`.
  (capa: unit)
- **R15.** El grano de `maestro.obras` no debe cambiar: una fila por ficha de `raw.obr`; todos los
  laterales nuevos llevan `LIMIT 1` y los `LEFT JOIN` nuevos van por clave primaria. (capa: unit)

## `cierre.v_pbi_cierre_cabecera`: la delegación para Power BI

- **R16.** `cierre.v_pbi_cierre_cabecera` debe añadir al final, tras `es_por_defecto`,
  `delegacion_id`, `codigo_delegacion` y `nombre_delegacion` con la misma expresión de R8 (un test
  compara las dos). (capa: unit)

## `personal.obra_personas`: los nombres, solo en `personal`

- **R17.** El sistema debe crear la vista `personal.obra_personas` en
  `sql/personal/07_obra_personas.sql`, con las columnas `obra_id`, `empresa_id`, `clave_obra`,
  `cargo`, `persona_id` y `nombre_persona`: una fila por ficha y cargo con persona (sin filas para
  el cargo vacío), para los seis cargos de R4. (capa: unit)
- **R18.** Los cuatro cargos de campo extendido deben leer `raw.conext` SOLO de conceptos que son
  obra (`JOIN raw.obr`): los códigos `'5'` y `'10'` existen también en recursos (tipo 33).
  (capa: unit)
- **R19.** `nombre_persona` debe ser `con.res` de la persona. La vista NO debe leer `con.cod`,
  `raw.emp` ni ninguna columna con `dni`, `nif`, `cif` o `cod` de la persona. (capa: unit)
- **R20.** `build_personal` debe declarar el sub-paso `obra_personas` (`07_obra_personas.sql`)
  detrás de `usuarios_sigrid`; `grants.py` y `COLUMNAS_ADMINISTRATIVO` no cambian, así que la leen
  el estándar, el total y Power BI, y no el restringido, el de postventa ni el administrativo.
  (capa: unit)

## Diccionario y documentación

- **R21.** `config/diccionario/maestro.yaml` debe describir cada columna de R7 con su significado,
  su `nulo_significa` y su cobertura medida; la ficha avisa de: la delegación (35 de 928 fichas),
  `es_ute` (es la marca de la ficha, no dice que la empresa sea una UTE), los ceros de K, tarifas y
  almacén de alquiler, que área y división no existen en Sigrid (D3), que los `*_id` de persona son
  identificadores y el nombre está en `personal.obra_personas`, y que la versión de planificación
  es `stg.version_master_vigente` (D7). Lleva la pregunta «Qué obras hay en cada delegación» en las
  `ejemplos_preguntas` y la relación `obra_id` → `personal.obra_personas.obra_id`. (capa: unit)
- **R22.** `config/diccionario/cierre.yaml` debe describir las tres columnas de R16. (capa: unit)
- **R23.** `config/diccionario/personal.yaml` debe tener ficha de `personal.obra_personas`: datos
  personales (nombre), grano ficha × cargo, los seis cargos, que nunca lleva el código de la
  persona y su relación con `maestro.obras`. (capa: unit)
- **R24.** `config/diccionario/00_global.yaml` debe subir `version` en 1 con su historia «F-166».
  (capa: unit)
- **R25.** `docs/ARCHITECTURE.md` (un punto en `maestro`, la frase de `personal` y el recuento de
  tablas a 102) y el mapa de `CLAUDE.md` (media frase en `maestro`/`personal`) deben recoger F-166.
  (capa: unit)
- **R26.** `azure-apps/datamart_seg_anual.md` debe tener la sección F-166 (consume `auxdel`;
  publica las columnas de R7 y R16 y `personal.obra_personas`), en un commit aparte en
  `azure-apps`. (capa: unit)

## Verificaciones con datos (MANUAL, tras la nocturna con la imagen nueva)

- **R27.** CUANDO la nocturna construya con la imagen nueva, `maestro.obras` debe tener tantas
  filas como `raw.obr` (928 el 2026-12-10), y `raw.auxdel` 3. (capa: integración)
- **R28.** CUANDO la nocturna construya, la cobertura publicada debe ser la de `raw` esa noche:
  `delegacion_id` (35), `es_ute` (18), `es_obra_publica` (47), `debe_presentar_documentacion` (8),
  `agente_comercial_id` (486), `obra_potencial_id` (27), `almacen_id` (674), `delegado_id` (42),
  `jefe_grupo_id` (43), `jefe_administracion_id` (44), `administrativo_obra_id` (461); la 0723
  (`1-0723`) con delegación `MAD` y los cuatro cargos. (capa: integración)
- **R29.** CUANDO la nocturna construya, `personal.obra_personas` debe tener una fila por cada `*_id`
  no nulo de `maestro.obras` más las fichas con `raw.obr.empide` <> 0 (497), 0 filas sin nombre, y
  ninguna columna de `maestro`, `cierre` ni `personal` publicada debe contener un código de persona
  (consulta exacta en `tasks.md` T11). (capa: integración)
