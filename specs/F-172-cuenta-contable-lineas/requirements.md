<!-- specs/F-172-cuenta-contable-lineas/requirements.md -->
# F-172 · Requisitos · La cuenta contable de cada línea de albarán y de factura de compra

Pedida por Antonio del Puerto (Director Financiero), correo del 2026-11-27: listar los albaranes en
estado CON y FAC con fecha del documento del proveedor entre el 01-01-2026 y el 30-09-2026, con la
cuenta del grupo 6 de cada línea. El humano la amplía a las líneas de FACTURA. Cifras medidas en
Azure por el spec-author el 2026-11-27 (solo lectura): `design.md` §1. Los requisitos asumen las
opciones recomendadas de D1-D6 (`design.md` §9); si el humano decide otra cosa, se reescriben antes de
implementar.

Glosario. **Cuenta de la línea**: la cuenta auxiliar del plan (`con.tip = 17`, `raw.cua`) que Sigrid
guarda en `dcapro.cueide` (albarán) y `dcfpro.cueide` (factura). **Cuenta de cabecera**: la de
`dca.cueide` / `dcf.cueide`, la del PROVEEDOR (4000, 4100, 4140...), que `compras.albaranes`
publica como `cuenta_contable` desde F-128. **CR**: cuenta restringida de F-135, la que casa con
`restriccion_personal.REGEX_CUENTA_RESTRINGIDA`. **Las tres columnas**: `cuenta_linea_id`,
`codigo_cuenta_linea` y `nombre_cuenta_linea` (D5).

## Las tablas de líneas

R1. El sistema debe publicar en `compras.albaran_lineas` las tres columnas AL FINAL, detrás de
`necesidad_linea_id` y en ese orden: `NULLIF(l.cueide, 0) AS cuenta_linea_id`,
`cue.cod AS codigo_cuenta_linea` y el nombre de R4 `AS nombre_cuenta_linea`. (capa: unit)

R2. El sistema debe publicar en `compras.factura_lineas` las mismas tres columnas, con las mismas
expresiones sobre `raw.dcfpro`, AL FINAL y detrás de `necesidad_linea_id`. (capa: unit)

R3. El sistema debe resolver la cuenta de la línea con un único
`LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0)`, la misma expresión que ya resuelve la de
cabecera en `compras.albaranes`, sin ningún otro `JOIN` nuevo y con el `WHERE EXISTS` de siempre.
(capa: unit)

R4. El sistema debe publicar como `nombre_cuenta_linea` el `con.res` de la cuenta, SALVO cuando su
código casa con `REGEX_CUENTA_RESTRINGIDA`: entonces debe publicar `TEXTO_CUENTA_ENMASCARADA`
(«(cuenta restringida)»), y el id y el código igual (D1, criterio de F-135 D6). El SQL lleva los dos
literales tal cual y un test los compara con `etl_sigrid/domain/restriccion_personal.py`.
(capa: unit)

R5. SI la línea no trae cuenta (`cueide` 0 o nulo), ENTONCES las tres columnas deben ser NULL. SI la
trae pero no resuelve en `raw.con`, ENTONCES `cuenta_linea_id` debe publicarse y el código y el
nombre deben ser NULL. (capa: unit)

R6. El sistema debe conservar el grano: `linea_id` sigue siendo clave primaria declarada de las dos
tablas y el número de filas debe ser exactamente el de antes (el de `raw.dcapro` / `raw.dcfpro` con
cabecera). (capa: unit)

R7. El sistema debe conservar, sin mover ni renombrar, las 19 columnas que hoy tiene cada una de las
dos tablas, en su orden. (capa: unit)

R8. El sistema no debe publicar la cuenta analítica de la línea (`caaide`) en ningún objeto (D2).
(capa: unit)

## La tabla unificada `compras.fact_compras_linea`

R9. El sistema debe añadir las tres columnas AL FINAL de las tres ramas del `UNION ALL`, detrás de
`codigo_contrato`: en ALBARAN/PROFORMA/NOTA y en FACTURA/ABONO, las de la línea (`l.`); en CONTRATO,
`NULL` con el tipo de las otras ramas (D3). (capa: unit)

R10. El sistema debe conservar el grano y las 21 columnas de siempre de `compras.fact_compras_linea`:
ninguna rama gana un `JOIN` ni un filtro. (capa: unit)

R11. En la rama FACTURA, el sistema debe publicar la cuenta de la LÍNEA DE FACTURA, no la del
albarán de origen (D4). (capa: unit)

## El diccionario

R12. Las fichas de `compras.albaran_lineas`, `compras.factura_lineas` y
`compras.fact_compras_linea` deben documentar las tres columnas (significado, `nulo_significa` y
`agregacion: no_sumable` en el id), y el `check` de fichas de `init.sh` debe pasar sin pendientes
nuevos. (capa: unit)

R13. La ficha de cada columna `codigo_cuenta_linea` debe decir que es la cuenta de la LÍNEA y no la
de cabecera (`compras.albaranes.cuenta_contable`, la del proveedor), y que el código solo es único
dentro de su empresa (`R-CODIGO-POR-EMPRESA`): se agrupa por `cuenta_linea_id`. (capa: unit)

R14. La ficha de `compras.factura_lineas` (y la rama FACTURA de `fact_compras_linea`) debe avisar de
que la línea facturada DESDE UN ALBARÁN lleva la cuenta puente del proveedor (4009, 4109, 4149: el
99,8 % de esas líneas) y que su cuenta de gasto está en la línea del albarán, por
`albaran_linea_id`; las facturas directas y de contrato llevan el grupo 6. (capa: unit)

R15. La ficha de `nombre_cuenta_linea` debe decir que en las CR viene enmascarado y por qué.
(capa: unit)

R16. La ficha de `compras.albaranes.cuenta_contable` debe decir que es la cuenta de CABECERA (del
proveedor) y mandar a `albaran_lineas.codigo_cuenta_linea` para la de gasto. (capa: unit)

R17. `version` de `config/diccionario/00_global.yaml` debe ser la siguiente a la de `main` en el
momento del merge, con su entrada de historia «(F-172, ...)»; sin regla dura nueva. (capa: unit)

## Permisos y documentación

R18. Las tres tablas deben seguir en un esquema que lee el perfil restringido del MCP (`compras` en
`DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS`) y fuera de `DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES`, sin
tocar `grants.py`, `settings.py` ni `infra/sql/02_roles.sql`. (capa: unit)

R19. `docs/ARCHITECTURE.md` debe explicar la cuenta de la línea frente a la de cabecera y la cuenta
puente de la factura de albarán, y el mapa de `CLAUDE.md` debe nombrar las tres columnas. (capa: unit)

R20. `azure-apps/datamart_seg_anual.md` debe describir las columnas nuevas de las tres tablas, quién
las lee y que ninguna columna existente se mueve, en un commit aparte en `azure-apps`. (capa: unit)

## Verificación contra la base (MANUAL, humano)

R21. CUANDO `compras` se reconstruya en Azure con la imagen nueva, el número de filas de
`albaran_lineas` y `factura_lineas` debe ser el de `raw.dcapro` / `raw.dcfpro` con cabecera (el
universo de siempre), el de `fact_compras_linea` la suma de sus tres ramas, y ninguna línea con
código CR debe llevar un nombre distinto de «(cuenta restringida)». (capa: integración)

R22. CUANDO el login del perfil restringido consulte con el filtro de Antonio
(`estado_codigo IN ('CON','FAC')` y `fecha_documento` del 01-01-2026 al 30-09-2026), debe leer las
tres columnas y obtener 30.000 albaranes y 133.018 líneas, 133.012 del grupo 6, con las cifras del
día del build. (capa: integración)
