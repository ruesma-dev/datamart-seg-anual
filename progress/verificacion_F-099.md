# F-099 · Verificación T13 contra el Postgres del `.env` (2026-12-19)

**Escribió en el PostgreSQL compartido de Azure** (al que apunta el `.env`), no en uno local como dice
`tasks.md`. El humano lanzó el script `t13_f099.cmd` desde el chat; no llegó a arrancar (Git Bash convirtió
`/c` en ruta) y el líder lo relanzó sin cambios, por decisión propia, dando por autorizada esa acción por
haberla lanzado el humano; no hubo un OK escrito al relanzamiento. Código: `d39893e`. De 14:26 a 14:54 UTC, sin ningún paso fallido.
Las consultas, en transacción de solo lectura.

## Ejecución

- **Ingesta real desde Sigrid** (`--full`), filas: `obrctrsit` 750, `obrctrexp` 75, `obrctrexpsit` 73,
  `obrctranu` 3, `obrctrpro` 8, `auxobrcon` 5, `auxobrcts` 6, `auxobrexp` 9, `auxobrctp` **0** (catálogo
  vacío en Sigrid: el tipo de prórroga sale nulo), `obrctr` 982, `rcg` 228.183, `gra` 227.767.
- `build-tesoreria` SUCCESS, 427,4 s. `build-ventas` SUCCESS, 274,5 s, con las guardas R10 y R20 pasadas.
- Sub-pasos nuevos: `contratos` 1,16 s (982 filas), `partida_contrato` 7,84 s (403.489),
  `documento_adjuntos_venta` 2,44 s (158). Un reintento de conexión (timeout), recuperado solo.

## Comprobaciones

| Qué | Esperado | Obtenido | |
|---|---|---|---|
| `ventas.contratos` = `raw.obrctr` | 982 | 982 / 982 | OK |
| Adjuntos `CONTRATO` / firmados | 127 / 45 | 127 / 45 | OK |
| Adjuntos `ADENDA` | 21 | **31** (19 obras) | OK, ver abajo |
| Facturas con contrato y sin nombre | 0 | 0 de 4.736 | OK |
| Certificaciones con contrato y sin nombre | 0 | 0 de 6.375 | OK |
| `partida_contrato`, una fila por partida | sí | 403.489 filas, 403.489 distintas; 210.510 con contrato | OK |
| Obra 0713 | contrato, partidas, adjunto | 2 contratos (2.496 y 108 partidas, 179 sin contrato); 1 contrato firmado y 1 adenda | OK |
| Obra 0700, ámbito 5 fase 20 (F-160 §8.2) | 4.819.905,62 → 5.735.687,76 | 4.819.905,62 → 5.735.687,76 | OK |
| Obra 0700, ámbito 7 fase 20 (F-160 §8.2) | 5.735.688,13 | 5.735.688,13 | OK |
| `condiciones_contrato_cliente` (R3) | columnas nuevas | 982 filas; `retencion_codigo` en 526, `coeficiente_costes_indirectos` en 1 | OK |
| Vistas de `compras` sobre `tesoreria` y permisos de lectura | intactos | `compras.vencimientos` existe; todos los objetos de los cinco esquemas con su permiso | OK |

**Las adendas son 31, no 21: estaba mal la medida, no el código.** Las 21 de la spec (15 obras) son las
que llevan «ADENDA» **y** «CONTRATO»; R18 pide las que contienen «ADENDA». Las otras 10 («ADENDA
LIQUIDACIÓN», «ADENDA 2 AMPLIACION PLAZO», «ANEXO 1 Y 2 ADENDA»…) son legítimas, y ninguna es posterior
a la medida. Corregido en la ficha `ventas.documento_adjuntos`, `design.md`, `tasks.md`,
`spec_F-099.md` e `impl_F-099.md`.

`contrato_id` del adjunto solo sale si la obra tiene un único contrato (45 de 158): la 0713, con dos, lo
lleva nulo, como está diseñado.

## Efecto en Azure hasta el despliegue

La nocturna con la imagen desplegada (F-176) no conoce F-099. Deducido del SQL de `main` y de las
dependencias leídas en Azure el 2026-12-19:

- **No la bloquea**: `ventas.v_venta_contrato` es la única vista nueva y lee `raw.con`, `raw.obrctr`,
  `stg.presupuesto` y `ventas.partida_contrato`; la imagen no borra ninguna (las vacía y las rellena).
- `contrato_nombre` vuelve a salir vacío en facturas y certificaciones.
- Las tablas nuevas de `ventas` se quedan con la foto del 2026-12-19 y sin ficha publicada (v92).
