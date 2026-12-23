<!-- progress/spec_F-099.md -->
# F-099 · Lo que ha medido el spec-author (2026-12-17)

Spec: `specs/F-099-expedientes-obra/`. Medido SOLO en el código, en `config/` y en la documentación
del ecosistema (`azure-apps/sigrid_tablas.md`, `azure-apps/sigrid_conocimiento/modelo.yaml`), y con
las cifras ya medidas por otras features. **Nada contra Postgres ni contra Sigrid**: lo que exige
base queda en T1a-T1o de `tasks.md`, con su consulta exacta, y sus resultados van a §6.

> **Desenlace (2026-12-17, tras las mediciones de §6).** El pedido de venta (`dvp`) tiene **0 filas
> en Sigrid** (y `dvppro` 0): Ruesma no lo usa. El humano decidió (D1) que no hay Fase B ni
> feature del pedido: «el modelo de compras» se aplica al contrato de obra `obrctr` hasta donde
> Sigrid lo permite, con el adjunto del contrato y sus adendas (D6). §1-§2 quedan como registro de
> por qué se miró el pedido.

## 1. Corrección: el pedido de venta NO es `con.tip` 11

- La nota de la ampliación del 2026-12-17 (y el encargo) dicen «pedido de venta = `con` con `tip`
  11». **No es así.** En `sigrid_tablas.md` el «11» de la fila `dvp | Pedido de venta |
  Propiedades de con | 11` es el TIPO DE TABLA (extensión de `con`), no `con.tip`: la llevan igual
  `ctr` (contrato de compra, `con.tip` 44), `dcf` (15), `dca` (14), `cer` (54) y `dvf`.
- `con.tip` 11 es la **factura de venta** (`dvf`): lo dice `S-MOD-TIPOS-CONCEPTO` de
  `azure-apps/sigrid_conocimiento/modelo.yaml`, lo usa `ventas/02_facturas.sql` (`conest` tipo
  11), `retenciones/08_saldo_cliente.sql` (`d.tip = 11`) y lo midió F-150 (15.665 `dvf` = `con.tip`
  11). `cerprodes.docdestip = 11` (el enlace certificación → factura) es la factura, no el pedido.
- Por analogía con compras (12 oferta, 13 pedido, 14 albarán, 15 factura) el pedido de venta podría
  ser un tipo cercano por debajo del 11, pero **no se supone**: lo miden T1a (a qué `con.tip`
  apuntan `cerpro`/`dvfpro` por `docoriide`, ya ingeridos) y T1b (`dvp` JOIN `con` en Sigrid). Vive
  en `TIPO_PEDIDO_VENTA` del dominio. La trazabilidad «`docoritip` 11» del encargo es, por tanto,
  `docoritip` = ese tipo.
- Propuesta para el humano: cuando T1b lo dé, que el mapa de `con.tip` de `azure-apps` lo recoja
  (no es documento de este proyecto: no lo toca la feature).

## 2. Qué es cada objeto (de `sigrid_tablas.md`)

| Tabla | Qué es | ¿`con`? | ¿Se ingiere? |
|---|---|---|---|
| `obrctr` | Contrato de obra: cliente, importes (material, adjudicado, IVA, total, inicial, SIE), condiciones, coeficientes (`coestr`; `coeind` vivo, `coegen`…`coe4` OBSOLETOS), plazos, ~30 fechas, textos de adjudicación, `entper` | NO (1N de `obr`) | sí, sin `tex` (y `obs`, que no existe) |
| `obrctrsit` | Situaciones del contrato con fecha, master e importes | NO | no |
| `obrctrexp` / `obrctrexpsit` | Expedientes del contrato (tipo, importe, fechas, situación) y su historia | NO | no |
| `obrctranu`, `obrctrpro`, `obrctrges` | Anualidades, prórrogas, gestiones (con `empide` y texto) | NO | no |
| `auxobrcon`, `auxobrcts`, `auxobrexp`, `auxobrctp` | Catálogos: tipo de contrato, situación, tipo de expediente y de prórroga | NO | no |
| `dvp` | Pedido de venta: cabecera con `obride`, `ctride` → `obrctr`, `expide` → `obrctrexp`, importes, estados pedido/servido/facturado, direcciones, banco | SÍ | no |
| `dvppro` / `dvprec` / `dvppropar` / `dvpprodes` / `dvpproana` | Líneas (con `paride`, `tex`, origen), recargos, desglose por partidas, destinos, analítica | no / no | no |

Por eso el diseño son **dos objetos**: el contrato de obra (`obrctr`, la ficha y lo que apuntan
partidas, certificaciones y facturas) y el pedido de venta (`dvp`, el documento al que sí se le
aplica el modelo de compras: estado, memo, procesos `rac`, adjuntos `rcg`).

## 3. Cifras ya medidas por otras features (no medidas hoy)

- `raw.obrctr`: 966 filas en 448 obras (2026-09-22), 970 en 450 (2026-10-24, F-140); 165 obras con
  más de un contrato. Solo 164 de 980 contratos con la pestaña «Coeficientes» rellena (F-160 §8.1).
- `raw.obrctrexp` en Sigrid: **75 filas**, sin columnas de coeficiente (F-109, 2026-09-25).
- `raw.obrparpar.expide`: 0 en el 97,8 %; 3.554 filas con expediente real (65 expedientes, 41
  obras) y **5.258 con -3 o -4**, centinelas sin significado documentado (F-109).
- `obrparpar.ctride` en partidas (tip 1) y capítulos (tip 0); 120.636 de 136.801 partidas con venta
  real tienen contrato; 335 sin contrato propio bajo un capítulo con él (0,59 M€) (F-160).
- `cer.ctride` en el 99,5 % (6.277 de 6.308); `cer.docoriide` es la certificación ANTERIOR, no el
  pedido (F-040). `cerpro` y `dvfpro` ya ingieren `docoritip`, `docoriide` y `linoriide`.
- `raw.con` se ingiere entera (todos los tipos, con `tex` desde F-080) y `raw.rac` sin filtro (F-085):
  el memo y los procesos del pedido YA están en `raw`. `rcg`/`gra` NO: su filtro es
  `tip IN (12, 14, 15, 44, 46, 47, 707, 708)`, sin la obra (42) ni el pedido.
- `ventas.clientes` ya publica `codigo_cliente` (NULL si es persona física, guarda R24 de F-040):
  el «código del cliente» que pide Juan sale de ahí.
- `obrctr.impadj` del CONT_PPAL de la 0702 casa con su venta master SIN coeficientes (F-118).

## 4. Hallazgo colateral: `contrato_nombre` puede estar mal

`ventas/02_facturas.sql` y `03_certificaciones.sql` publican `contrato_nombre` como `raw.con.res`
unido por `con.ide = obrctr.ide`. Pero `obrctr` es una tabla 1N, no una extensión de `con`: su
`ide` no tiene por qué ser un `con`, y si casa, puede ser OTRO concepto. `06c_contraste.sql` (F-160)
sí lee `obrctr.res`. T1j lo mide; si hay discrepancias, R14 lo corrige (D9). Cambia el valor de una
columna publicada, no su nombre ni su tipo.

## 5. Preguntas para Juan Romero (no bloquean)

- Qué es «SIE» en `impadjsie`, `impivasie` e `imptotsie` (se publican tal cual con la etiqueta de
  Sigrid).
- Los coeficientes de cada momento (pidió el histórico «qué coeficientes o importe tenía»): Sigrid
  guarda la historia de importes y situaciones (`obrctrsit`), no la de coeficientes.

## 6. Resultados de T1a-T1o

Medido por el líder el 2026-12-17, en solo lectura: Azure (`sigrid_dm`, `raw` de la nocturna) y
Sigrid por `sigrid-api`. Solo agregados; ningún nombre de persona ni de cliente.

**T1a (Azure).** `raw.cerpro`: `docoritip` 0 en las 6.458 líneas. `raw.dvfpro` por `docoritip`:

| `docoritip` | Líneas |
|---|---|
| 0 | 24.558 |
| 54 | 4.423 |
| 11 | 505 |
| 10 | 1 |

Ninguna línea apunta a un pedido de venta.

**T1b (Sigrid, 18:22 UTC).** `dvp` 0 filas, `dvppro` 0 filas: condición de PARADA. **T1c-T1h no
aplican** (medían el pedido). Recuentos de Sigrid a la misma hora:

| Tabla | Filas |
|---|---|
| `obrctr` | 982 |
| `obrctrexp` | 75 |
| `obrctrsit` | 750 |
| `obrctrges` | 0 |
| `obrctranu` | 3 |
| `obrctrpro` | 8 |

En `raw` (Azure): `obrctr` 980, `rcg` 222.623, `gra` 222.207, `auxgra` 48. Las tablas hijas de
`obrctr` no están en `raw`.

**T1i (Sigrid).** Enlaces `rcg` de obras (`con.tip` 42) por clase de gráfico (`gra.gratipide` →
`auxgra.cod`), muy por debajo del tope de 100.000:

| Clase | Documentos | Obras |
|---|---|---|
| DG (DOCUMENTOS GENERALES) | 2.266 | 123 |
| CER (CERTIFICACIONES) | 968 | 59 |
| PN (PRECIOS NUEVOS) | 663 | 47 |
| sin clase | 650 | 108 |
| PREV (DOC PREVENCIÓN) | 369 | 48 |
| PV005 | 168 | 12 |
| CMA (CALIDAD Y MEDIOAMBIENTE) | 84 | 45 |
| PRO (PROPIETARIOS) | 84 | 4 |
| PV004 | 2 | 1 |

Dentro de DG, por la descripción (`gra.res`):

| Grupo | Documentos | Obras | En F-099 |
|---|---|---|---|
| «CONTRATO FIRMADO…» | 45 | 45 | sí |
| otros «CONTRATO…» | 82 | 61 | sí |
| con «ADENDA» (corregido en T13: 21 en 15 obras eran las que además dicen «CONTRATO») | 31 | 19 | sí |
| «PRESUPUESTO DE CONTRATO» | 4 | 4 | no |
| otros con «CONTRATO» | 53 | 31 | no |

**T1j (Azure).** `contrato_nombre` sale vacío en TODAS las facturas (4.734) y certificaciones
(6.373) con contrato: ningún `ide` de esos contratos es un `con`, y de los `obrctr` solo uno casa
con un `con` (de tipo 1). D9: se corrige leyendo `obrctr.res`.

**T1k (Azure).** `obrctr.cla`: 0 en 977, 1 en 2, 2 en 1. Contratos por obra:

| Contratos en la obra | Obras |
|---|---|
| 1 | 286 |
| 2 | 71 |
| 3 | 34 |
| 4 | 23 |
| 5 | 10 |
| 6 a 10 | 22 |
| 12 a 36 | 6 (máximo 36) |

**T1l (Azure).** `raw.obrparpar`:

| `tip` | Filas | Con contrato | Con expediente | Centinela (-3/-4) |
|---|---|---|---|---|
| 0 (capítulos) | 46.764 | 26.791 | 508 | 654 |
| 1 (partidas) | 354.731 | 182.613 | 3.046 | 4.604 |

Ningún contrato huérfano ni de otra obra. `stg.partidas`: 401.481 filas, todas con su fila en
`raw.obrparpar`.

**T1m (Sigrid, 19:22 UTC).** Texto más largo de `obrctr`: 682 bytes (`tex`); `coestr`, 177; 0 filas
pasan del tope de 16.000 (D8: se aplica por convención). Datos personales: `entper` en 3
contratos, `dpttex` en 1 y `entref` en 1; el humano dice que no hay confidencialidad (D2).

**T1n y T1o: no medidos.** Las columnas de `obrctr` ya las da `describir_tabla` de Sigrid; la obra
0713 se comprueba en T13.
