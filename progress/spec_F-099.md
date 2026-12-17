<!-- progress/spec_F-099.md -->
# F-099 · Lo que ha medido el spec-author (2026-12-17)

Spec: `specs/F-099-expedientes-obra/`. Medido SOLO en el código, en `config/` y en la documentación
del ecosistema (`azure-apps/sigrid_tablas.md`, `azure-apps/sigrid_conocimiento/modelo.yaml`), y con
las cifras ya medidas por otras features. **Nada contra Postgres ni contra Sigrid**: lo que exige
base queda en T1a-T1o de `tasks.md`, con su consulta exacta, y sus resultados van a §6.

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

_(pendiente: los anota el líder con los resultados de las consultas, solo agregados)_
