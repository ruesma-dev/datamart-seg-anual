<!-- progress/mutacion_F-169.md -->
# F-169 · Campaña de mutación (T12, rigor `critico`)

## Estado: campaña OFICIAL incremental 10/12 muertos, 2 supervivientes EQUIVALENTES (justificados); 0 huecos abiertos

**Aceptación del humano (2026-12-12, OK a la PARADA 2):** acepta como equivalentes `ventas_conciliacion.py:114` y `:294` (`strict=True` -> `strict=False`) y S3 del SQL (`04b_cobro_agrupado.sql:74`, `tip <> 0` -> `tip > 1`, O1 de la review).

**Oficial** (las lanzó el líder el 2026-12-12 en el checkout con `.env`; la rama
`feature/F-169-mutacion-lider` era temporal, en el mismo commit que la de la feature):
`.venv/Scripts/python.exe -m harness.mutacion --feature F-169 --base main --rama feature/F-169-mutacion-lider
--workers 1 --con-seleccion --timeout 2400 --salida <scratchpad>`, la segunda con `--incremental`.

| Pasada | SHA | Evaluados | Muertos | Supervivientes | Tiempo |
|---|---|---:|---:|---:|---:|
| Completa | `4335670` | 63 | 57 | 6 | 20.025,8 s |
| Incremental (6 reevaluados + 6 de control; 51 veredictos reutilizados) | `5bd5073` | 12 | 10 | 2 | 9.362,6 s (exit 1 por los dos) |

Los 4 supervivientes de la completa que eran huecos reales (`:155`, `:264`, `:267`, `:282`) los matan
los tests de T12 (`5bd5073`), y la incremental lo confirma: de los 6 reevaluados mueren esos 4. Quedan
`:114` y `:294`, los dos `strict=True` de un `zip`, equivalentes (abajo).

## Incremental sobre `5bd5073` (la oficial)

### Alcance (tal cual lo escribió la herramienta)

Origen del diff: **rama** (`4228a5067fd1d7ecd3c3e066c91d4327cb0d8a56` .. `feature/F-169-mutacion-lider`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `etl_sigrid/application/steps/build_retenciones_step.py` | 4 | 0 — sin mutantes |
| `etl_sigrid/application/steps/build_ventas_step.py` | 35 | 0 — sin mutantes |
| `etl_sigrid/domain/ventas.py` | 2 | 0 — sin mutantes |
| `etl_sigrid/domain/ventas_conciliacion.py` | 335 | 141 |
| `main.py` | 2 | 0 — sin mutantes |
| **Total** | **378** | **141** |

### Totales (tal cual)

| Métrica | Valor |
|---|---|
| Mutantes generados | 141 |
| Mutantes evaluados | 12 (+ 51 veredictos reutilizados) |
| Muertos | 61 |
| Supervivientes | 2 (0 podados sin ejecutar, 2 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 9362.6 s |
| SHA de HEAD medido | `5bd5073233aa9d992f5b029f60010f8a3e0c5309` |
| Línea base (s) — `.` | 1231.2 |
| Media por mutante evaluado (s) | 780.2 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 141 generados → 63 candidatos, uno por línea |
| Muestreo | no: campaña completa (63 candidatos ≤ tope 100 del nivel `critico`) |
| Modo | incremental desde `4335670288a6bee3c6bdabb88f97aa5f3cf5069e` — 51 reutilizados, 6 reevaluados, 6 de control |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `5bd5073233aa9d992f5b029f60010f8a3e0c5309` |
| Medición del mapa (s) | `.`: 2769.1 |
| Tests en la suite | `.`: 17613 |
| Tamaño medio del subconjunto | 8.9 tests (9 mutantes) |
| Revalidados con la suite entera | 2 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 1060.0 (5 mutantes) |

### No muertos: código de salida (tal cual)

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `etl_sigrid/domain/ventas_conciliacion.py:114` | booleano | superviviente | 0 |
| `etl_sigrid/domain/ventas_conciliacion.py:294` | booleano | superviviente | 0 |

## Completa sobre `4335670`: Totales (tal cual)

| Métrica | Valor |
|---|---|
| Mutantes generados | 141 |
| Mutantes evaluados | 63 |
| Muertos | 57 |
| Supervivientes | 6 (0 podados sin ejecutar, 6 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 20025.8 s |
| SHA de HEAD medido | `4335670288a6bee3c6bdabb88f97aa5f3cf5069e` |
| Línea base (s) — `.` | 1949.5 |
| Media por mutante evaluado (s) | 317.9 |
| Timeout efectivo por mutante (s) | 2400 — fijado a mano con `--timeout`, sin derivar |
| Suelo configurado (s) | 2400 |
| Workers | 1 |
| Un mutante por línea | sí — 141 generados → 63 candidatos, uno por línea |
| Muestreo | no: campaña completa (63 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `4335670288a6bee3c6bdabb88f97aa5f3cf5069e` |
| Medición del mapa (s) | `.`: 4280.7 |
| Tests en la suite | `.`: 17610 |
| Tamaño medio del subconjunto | 8.0 tests (57 mutantes) |
| Revalidados con la suite entera | 6 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 0 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 0.0 |
| Media por mutante juzgado con la suite entera (s) | 1128.9 (12 mutantes) |

## Supervivientes de la completa y cómo se cerraron

| Línea · mutante | Estado | Test que lo mata o justificación |
|---|---|---|
| `:114` `zip(padres, pesos, strict=True)` -> `strict=False` | equivalente | ver 1 |
| `:155` clave de orden `x[0][0] or 0` -> `x[0][0] and 0` | muerto en `5bd5073` | `test_f169_r4_r22_el_orden_es_por_factura_y_el_centimo_va_a_la_primera` |
| `:264` `a.factura_id is not None` -> `a.factura_id` | muerto en `5bd5073` | `test_f169_r16_una_factura_0_es_una_factura` |
| `:267` `e.factura_id is not None` -> `e.factura_id` | muerto en `5bd5073` | `test_f169_r16_una_factura_0_es_una_factura` |
| `:282` `a.asiento_id is not None` -> `a.asiento_id` | muerto en `5bd5073` | `test_f169_r17_un_asiento_0_es_un_asiento` |
| `:294` `zip(liquidados, prorrateo(...), strict=True)` -> `strict=False` | equivalente | ver 2 |

Cada muerte se comprobó antes en una copia de `git archive` en el scratchpad (un mutante cada vez,
`pytest tests/test_f169_dominio.py`): falla solo el test nombrado; sin mutar, 55 passed.

**`:264`, `:267` y `:282`: test y no cambio de código.** La spec no dice que un id 0 no pueda darse.
El SQL decide por `IS NOT NULL` en los tres sitios: `06d`, `e.factura_id IS NOT NULL` y
`a.asiento_id IS NOT NULL`; `08`, `origen_apunte` FACTURA por `da.factura_id IS NOT NULL`. El oráculo
ha de decidir igual (None = ausente, cualquier entero = presente) y los tests fijan ese contrato. Que
hoy no llegue un 0 (`NULLIF` y la unión con `raw.con`) es cosa del SQL, no del oráculo.

## Análisis de los dos supervivientes de la oficial

### 1. `etl_sigrid/domain/ventas_conciliacion.py:114` [booleano] — EQUIVALENTE

- Original: `for (origen, _), parte in zip(padres, pesos, strict=True):`
- Mutado:   `for (origen, _), parte in zip(padres, pesos, strict=False):`

> Por qué ningún test lo caza: `strict` solo cambia algo si las longitudes difieren, y `pesos` se
> construye justo antes con un elemento por padre: `[Decimal(1)]` en una división, que ya lanzó
> `ErrorCadena` si tenía más de un padre; si no, `[1 / n] * n` o `[v / total for v in valores]`, con
> `valores` sacado de `padres`. No hay entrada que dé longitudes distintas.
> Decisión: mutante equivalente; el `strict=True` se queda como contrato: si un cambio futuro rompiera
> esa construcción, el `zip` fallaría en vez de truncar en silencio.

### 2. `etl_sigrid/domain/ventas_conciliacion.py:294` [booleano] — EQUIVALENTE

- Original: `for e, parte in zip(liquidados, prorrateo(total, [e.importe for e in liquidados]), strict=True):`
- Mutado:   `for e, parte in zip(liquidados, prorrateo(total, [e.importe for e in liquidados]), strict=False):`

> Por qué ningún test lo caza: `prorrateo` devuelve una parte por peso (un `append` por vuelta de su
> bucle sobre `pesos`), y los pesos salen de `liquidados` en la misma línea: las dos secuencias tienen
> siempre la misma longitud.
> Decisión: mutante equivalente, por el mismo motivo que el 1.

## Ficheros sin mutantes

Ninguno tiene código ejecutable cambiado: solo docstrings, comentarios y datos literales.

### `etl_sigrid/application/steps/build_retenciones_step.py` — 4 líneas en alcance, 0 mutantes

> Las 4 líneas son del docstring del módulo (la lista de SQL dice que `08_saldo_cliente.sql` deja antes
> `apuntes_contables_cliente`). No hay nada que mutar; la conducta de ese SQL la prueban
> `test_f169_sandbox.py` (`r11`, `r12`) y la sandbox de F-104.

### `etl_sigrid/application/steps/build_ventas_step.py` — 35 líneas en alcance, 0 mutantes

> Docstring del módulo (los SQL nuevos y la guarda de entrada), comentarios (`#:` y `# F-169`) y tres
> entradas de la tupla `SUB_PASOS`, que son DATOS (`_SubStep` con cadenas: nombre, fichero, esquema y
> tabla): sin operadores ni condiciones que mutar. Su orden y su contenido los fijan
> `test_f040_r26_los_ocho_sub_pasos_en_orden_y_existen` (la lista entera de ficheros, con
> `00_guarda_entrada.sql` el primero), `test_f169_r3_r14_sub_pasos_en_su_sitio`,
> `test_f169_r31_la_guarda_va_en_el_primer_sub_paso` y, ejecutando el paso entero en el Postgres
> desechable, `test_f169_sandbox_r31_el_paso_falla_en_su_primer_sub_paso_y_las_vistas_sobreviven`.

### `etl_sigrid/domain/ventas.py` — 2 líneas en alcance, 0 mutantes

> Las 2 líneas son del docstring de `estado_seguimiento` (que el seguimiento cuenta también lo cobrado
> por AGR y DIV). La función no cambia; nada que mutar.

### `main.py` — 2 líneas en alcance, 0 mutantes

> Las 2 líneas son del texto de ayuda (docstring) del comando `build-retenciones`, que nombra los
> apuntes con su clase y su documento. Nada que mutar.
