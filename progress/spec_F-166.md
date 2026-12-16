<!-- progress/spec_F-166.md -->
# F-166 · Medición del spec-author (2026-12-10)

Solo lecturas. Azure (`sigrid_dm`): `main._get_pg()` con `_bootstrap_done = True` y
`filas_solo_lectura` (transacción `READ ONLY`). Sigrid: `main._get_api().leer_sql(...)`, solo
`SELECT`. Scripts en el scratchpad de la sesión, ejecutados con cwd en el checkout principal y
`PYTHONPATH=.`, sin escribir nada en él. Agregado en SQL; aquí solo recuentos, `ide` y códigos de
catálogo. Ningún nombre, NIF, código de persona ni importe.

## M1 · Dónde vive cada campo (`azure-apps/sigrid_tablas.md`, bloque `obr`)

`raw.obr` se ingiere entera (`exclude_columns: []`), así que todos los campos de la ficha ya están en
`raw`: `tipute` (¿Es UTE?), `tippub` (¿Es obra pública u oficial?), `tipdop` (Debe presentar
documentación), `delide` → `auxdel`, `zonide` → `auxzon` (Zona / Área), `divide` → `auxdiv`,
`ageide` → `age` (Agente), `inccom` (Incremento pre. compra), `incapl` (¿Aplicar incremento?),
`obrpotide` → `obr` (Obra potencial), `tarventip` / `tarcomtip` (Tarifa venta / compra, usar fecha),
`almide` / `almmatide` → `alm` (Almacén / Almacén materiales alquiler). Tipos en `raw`: enteros salvo
`inccom` (`double precision`) e `incapl` (`smallint`).

+DATOS es `conext` (ya ingerida: 57.657 filas, 32.036 conceptos, 22 códigos). Las definiciones están
en `defext` (Sigrid, no se ingiere). Tipo 42 (obra):

| `cod` | `res` en `defext` | `camtip` / `camtab` |
|---|---|---|
| 25 | Delegado | 6 / `emp` |
| 20 | Jefe de grupo | 6 / `emp` |
| 5 | Jefe Administracion | 6 / `emp` |
| 10 | Administrativo de obra | 6 / `emp` |
| 15 | Numero Versión Planificacion Informe Planificacion | 1 (número); `rolver` = `COS,ADM` |

**Colisión**: en el tipo 33 (recursos) `5` es «Recurso Asociado» y `10` «Franquicia Horas».

## M2 · Catálogos en Sigrid

| Tabla | Filas | En `raw` | Nota |
|---|---:|---|---|
| `auxdel` | 3 | no | `AND` / ANDALUCIA (numemp 1), `MAD` / MADRID (1), `VALENCIA` (0). 18 columnas; `empdelcod`, `empsdecod`, `empadmcod`, `empteccod`, `emails`, `dir`, `cconum` vacías en las 3 |
| `auxzon` | 0 | no | Catálogo vacío |
| `auxdiv` | 0 | no | Catálogo vacío |
| `auxdpt` | 7 | sí | Departamentos de empleado; no es el cargo en la obra |

## M3 · Cobertura en `raw.obr` (928 fichas: 785 de la empresa 1, 849 principales)

| Campo | Fichas ≠ 0 |
|---|---:|
| `delide` | 35 (todas empresa 1: MAD 29, AND 5, VALENCIA 1) |
| `zonide` / `divide` / `dptide` | 1 (valor 1, sin catálogo) / 0 / 0 |
| `tipute` / `tippub` / `tipdop` | 18 / 47 / 8 |
| `ageide` | 486 (30 agentes, `con` tipo 7) |
| `inccom` / `incapl` | 0 / 0 |
| `obrpotide` | 27 (`con` tipo 42, 27 de la misma empresa, código distinto; las 27 obras que la citan están CERRADAS) |
| `tarventip` / `tarvenfec` / `tarcomtip` / `tarcomfec` | 0 / 0 / 0 / 0 |
| `almide` / `almmatide` | 674 (671 distintos, `con` tipo 2) / 0 |
| `empide` (técnico, ya publicado) | 497 (83 personas) |

Cobertura por tramo de código (empresa 1, cuatro cifras): delegación 0 de 192 (< 0400), 0 de 199
(0400-0599), 0 de 72 (0600-0671), 34 de 60 (0672+). Por estado (`maestro.obras.estado`): EN CURSO
183 fichas, 30 con delegación, 37 con delegado, 37 jefe de grupo, 38 jefe de administración, 50
administrativo, 52 agente; CERRADA 466 (0 / 0 / 0 / 0 / 405 / 420).

Vías alternativas para la delegación, medidas y descartadas: `cen.delide` del centro de coste de la
obra, 0 de 689; `emp.delide` del técnico, 0 de 83.

UTE: las 18 son 1-0252, 1-0253, 1-0272, 1-0351, 1-0457, 1-0694 y seis de seis cifras de la empresa 1
(12, como dice `S-MOD-UTE-SIN-MARCA`), más las fichas propias de las empresas 8, 9, 15, 25, 27 y 31.

## M4 · +DATOS (`raw.conext` ∩ `raw.obr`)

| `cod` | Filas | Fichas | Personas | En `raw.emp` | `con.tip` | Misma empresa |
|---|---:|---:|---:|---:|---|---:|
| 25 | 42 | 42 | 3 | 42 | 43 | 42 |
| 20 | 43 | 43 | 11 | 43 | 43 | 43 |
| 5 | 44 | 44 | 2 | 44 | 43 | 44 |
| 10 | 470 (461 con `valn`) | 470 | 36 | 461 | 43 | 461 |
| 15 | 127 (126 con `valn`) | 127 | — | — | — | — |

0 repetidos por (`conide`, `cod`).

## M5 · El código de la persona es el número de afiliación

Sobre las 119 personas distintas (cuatro cargos de +DATOS y técnicos), forma del `con.cod` con las
cifras como `9`: `99/99999999/99` 49, `99/9999999999` 48, `999999999999` 12, `999999` 10. Ninguno
contiene las 6 primeras cifras del DNI de su ficha de empleado (114 con DNI). Agentes (30):
`99/99999999/99` 14, `99999` 9, `99/9999999999` 6, `999999` 1; 21 de 30 tienen el mismo `con.res` que
algún empleado. Conclusión: el código de persona NO se publica en ningún esquema (design §7).

## M6 · La 0723

Una sola ficha (`1-0723`, `obra_id` 2785301). `delide` 2 (MAD), agente comercial informado, almacén
propio (`con.cod` `0723`), los cuatro cargos de +DATOS, `conext` 15 = 6; K, tarifas, UTE, pública,
documentación, obra potencial y almacén de alquiler a 0. Fechas: `obr.fecinipre` 20260713,
`obr.fecfinpre` **20270413** (el correo del 19-11 hablaba de 13/04/2026: ya corregido en Sigrid),
`obrctr` (1 contrato) `fecprefin` 20270412; la cabecera publica 2026-07-13 → 2027-04-12.

## M7 · Otros

- `cierre.v_pbi_cierre_cabecera`: 637 fichas; 4 con fin previsto anterior al inicio previsto y 3
  anterior al inicio real (D6). En `raw.obr`, 0 y 1.
- Garantía en `obr`: `garfecini` 199, `garfecfin` 39, `garpla` 45 fichas (no pedido en F-166).
- `obr.arcmencon` (contraseña Menfis) y `arcmenusu`: vacías en las 928.
- Dependencias (`pg_depend`): ninguna vista depende de `maestro.obras` ni de `mart.v_pbi_dim_obra`;
  de la cabecera, `cierre.v_pbi_cierre_indirectos_detalle` y `v_pbi_cierre_resumen`. `raw.obr` lo
  leen vistas de `cierre` y `maestro`. `mart/*.sql` no lee `raw`.
- `personal` hoy: `partes`, `partes_lineas`, `recursos`, `recursos_tipos_hora`, `usuarios_sigrid`,
  `v_pbi_horas_obra_mes`.
