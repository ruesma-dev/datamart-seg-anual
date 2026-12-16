<!-- specs/F-176-historial-efectos/requirements.md -->
# F-176 · Requisitos · El historial de procesos de los efectos de pago y de cobro

Petición: Juan Romero (Dir. Admón. y Control de Costes), correo del 2026-12-16.
Medición y porqués: `progress/spec_F-176.md`. Diseño: `design.md`. Decisiones
D1-D7 ABIERTAS (tabla de `design.md`); los requisitos van escritos con la opción
recomendada y dicen cuál cambia si el humano elige otra.

**La fuente es `raw.rac`**, el mismo registro de procesos que usa
`compras.documento_procesos` (F-085), que ya se ingiere entero: sin ingesta
nueva. El efecto ES un documento de `raw.con` (tipo 25 pago, 24 cobro) y
`rac.conide` = `con.ide` = `efecto_id`: el enlace es directo. Va a `tesoreria`
y no a `compras` por decisión del humano (2026-12-16): el perfil restringido
lee `compras` y no `tesoreria`.

## A · Qué pasos entran y adónde va cada uno (D3, D4, D5)

- R1. El sistema debe construir `tesoreria_restringida.efecto_procesos` en
  `build_tesoreria`, una fila por fila de `raw.rac` cuyo `conide` sea un efecto
  de `tesoreria_restringida.efectos`, de PAGO y de COBRO (D3), con la marca
  `restringido` del efecto, LEÍDA de esa tabla y no recalculada (D4). (capa: unit)
- R2. El sistema debe construir `tesoreria.efecto_procesos` con las filas de
  `tesoreria_restringida.efecto_procesos` cuyo efecto esté en
  `tesoreria.efectos`, sin la columna `restringido`. (capa: unit)
- R3. Ni `03b` ni `03c` deben escribir el criterio de personal (la regex de
  cuentas, `natide`, los tipos 43 y 306): lo heredan de la cartera, donde vive
  una vez (`domain/tesoreria.py`, `01`, y su guarda de `02`). Un test lo
  prohíbe en el texto de los dos SQL. (capa: unit)
- R4. SI una fila de `raw.rac` es de un documento de tipo 25 o 24 que no está
  en `tesoreria_restringida.efectos`, ENTONCES no entra en ninguna de las dos
  tablas (falla cerrado, D6) y la ficha declara cuántas son. (capa: unit)
- R5. El reparto de R1-R4 debe estar escrito una vez como oráculo puro en
  `etl_sigrid/domain/efecto_procesos.py` (`esquemas_del_paso`): sin efecto,
  ninguno; efecto restringido, solo `tesoreria_restringida`; si no, los dos.
  (capa: unit)

## B · La guarda (D5)

- R6. CUANDO termina el `INSERT` de `tesoreria.efecto_procesos`, en la misma
  transacción, el sistema debe contar: (a) pasos de la general cuyo efecto
  está marcado `restringido` en `tesoreria_restringida.efectos`; (b) pasos de
  la general cuyo efecto no está en `tesoreria.efectos`; (c) si general +
  pasos restringidos = completa. (capa: unit)
- R7. SI (a) o (b) no es 0, o (c) no cuadra, ENTONCES `RAISE EXCEPTION` con
  las cifras: el fichero se deshace, `build_tesoreria` sale FAILED con el
  nombre del sub-paso y queda la tabla de la noche anterior. (capa: unit)
- R8. El orden de `SUB_PASOS` debe ser `03` → `03b` → `03c`, detrás de la
  cartera general (`02`, con su guarda recalculada desde `raw`) y delante de
  F-140: un fallo de `04`-`10` no deja el historial de una noche distinta de la
  de la cartera. (capa: unit)

## C · Columnas y reglas de cada paso (formato de `compras.documento_procesos`)

- R9. Clave primaria `paso_id` (`rac.ide`) en las dos tablas. Columnas, en
  este orden: `paso_id`, `efecto_id`, `sentido`, `codigo_efecto`,
  `proceso_id`, `proceso`, `estado_origen_id`, `estado_origen_codigo`,
  `estado_origen`, `estado_destino_id`, `estado_destino_codigo`,
  `estado_destino`, `usuario`, `nombre_usuario`, `fecha`, `hora`, `momento`,
  `asiento_id`, `orden`, `es_ultimo`, `encaja_con_anterior`,
  `dias_desde_anterior` y, solo en la restringida, `restringido`. (capa: unit)
- R10. `sentido` y `codigo_efecto` son los de `tesoreria_restringida.efectos`
  (PAGO / COBRO y `con.cod`). (capa: unit)
- R11. Los estados se traducen con `raw.conest` por la PAREJA (`con.tip` del
  efecto, estado), nunca solo por el estado; un estado fuera de catálogo deja
  código y nombre a NULL sin perder el paso (LEFT JOIN). (capa: unit)
- R12. SI `rac.conproide` es 0, ENTONCES `proceso_id` es NULL y `proceso` es
  `rac.res` sin espacios a los lados (el nombre viene igual). (capa: unit)
- R13. `fecha`, `hora`, `momento`, `orden`, `es_ultimo`,
  `encaja_con_anterior` y `dias_desde_anterior` siguen EXACTAMENTE las reglas
  R10-R13 de F-085 (`hora_sigrid`, `encadenar`): el orden por fecha NULLS
  LAST, hora NULLS LAST, `paso_id`, partido por `efecto_id`. Un test compara
  los literales del SQL con `domain/documento_procesos.py`. (capa: unit)
- R14. `usuario` es `rac.usu` tal cual y `nombre_usuario` es `usu.res` casado
  con `UPPER(BTRIM(...))` por los dos lados (`normalizar_login`); sin ficha,
  NULL y el login sigue (D2: mismo criterio que D4 de F-085). El DNI y el
  empleado NO entran. (capa: unit)
- R15. `asiento_id` es `NULLIF(rac.asiide, 0)` en las dos tablas (D7): el
  asiento contable del paso, unible a `contabilidad.mayor.asiento_id`. (capa: unit)

## D · Las tablas, el paso y los permisos

- R16. Las dos tablas se crean en `00_setup.sql` con `CREATE TABLE IF NOT
  EXISTS` y se rellenan con `TRUNCATE` + `INSERT` (patrón R14 de F-037, sin
  `DROP`), con índices `(efecto_id, orden)`, `usuario` y `fecha`. (capa: unit)
- R17. `SUB_PASOS` cuenta `tesoreria_restringida.efecto_procesos` (`03b`) y
  `tesoreria.efecto_procesos` (`03c`); `depends_on` sigue siendo
  `["ingest_raw"]` y la lista de ficheros del directorio sigue casando con
  `SUB_PASOS` en orden alfabético. (capa: unit)
- R18. No se toca `grants.py` ni `config/settings.py`: `tesoreria` ya se
  concede al estándar por esquema, `tesoreria_restringida` está vetada al
  estándar y concedida al autorizado, y los perfiles restringido,
  administrativo y postventa no leen ninguna de las dos. Un test fija que las
  dos tablas caen en esos esquemas y no en otro. (capa: unit)

## E · Diccionario y documentos

- R19. Ficha de `tesoreria.efecto_procesos`: grano y clave, que es la de la
  cartera GENERAL (sin nómina, embargo ni cuota), cobertura medida, historia
  NETA, el estado actual = destino del paso con `es_ultimo`, `usuario` y
  `nombre_usuario` con su cobertura, el proceso fuera de catálogo, los pasos
  sin efecto que no entran, y cómo se llega de la factura
  (`compras.documento_procesos`) a su efecto (`tesoreria.efectos.documento_id`). (capa: unit)
- R20. Ficha de `tesoreria_restringida.efecto_procesos` que empieza por el
  aviso de acceso restringido (como `efectos`), dice que es la COMPLETA, que
  no se suma ni se une con la general y qué marca `restringido`. (capa: unit)
- R21. Las fichas de `tesoreria.efectos`, `tesoreria_restringida.efectos` y
  `compras.documento_procesos` apuntan al historial nuevo; `00_global.yaml`
  sube `version` +1; la lista de pendientes no crece. (capa: unit)
- R22. `docs/ARCHITECTURE.md` (sección de `tesoreria`), el mapa de `CLAUDE.md`
  y `azure-apps/datamart_seg_anual.md` (commit aparte en `azure-apps`) se
  actualizan en el mismo trabajo. (capa: unit)

## F · Contra la base (MANUAL, humano)

- R23. El efecto `FR26/11674_01` (`efecto_id` 2869178, PAGO, hoy EMI
  «Emitido», pagaré en la remesa RP26/0334) sale en `tesoreria.efecto_procesos`
  con los mismos pasos, estados, fechas y horas que la consulta de `raw.rac`
  de T1, el último con `estado_destino_codigo` = `EMI`. (capa: integración)
- R24. Cobertura, pasos fuera de catálogo, pasos con asiento, pasos sin efecto
  y último paso = estado actual, medidos en `progress/impl_F-176.md` dentro de
  ±0,5 puntos de lo que deje T1 en `progress/spec_F-176.md`. (capa: integración)
- R25. Tras `build-tesoreria` en local/dev, la guarda pasa y el tiempo de los
  dos sub-pasos nuevos se anota frente a la nocturna del 2026-12-16
  (5 h 17 min 15 s). (capa: integración)
