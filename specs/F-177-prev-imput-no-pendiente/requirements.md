<!-- specs/F-177-prev-imput-no-pendiente/requirements.md -->
# F-177 · Requisitos · Las previsiones (PREV) y las reimputaciones (IMPUT) no son pendiente de facturar

Origen: petición del humano del 2026-12-16 y criterio LITERAL de Control de Costes (glosario del 2026-12-10,
`docs/referencia/09_glosario_terminos_ruesma.md`, términos 4, 13, 26 y 34). Medido en Azure, solo lectura, el
2026-12-25: `design.md` §1 y `progress/spec_F-177.md`. Estos requisitos son los de las opciones RECOMENDADAS de
`design.md` §12 (D1-D7); si el humano elige otra, se reescriben antes del implementer.

Glosario. **Clase del albarán**: `REIMPUTACION` si su referencia de proveedor (`raw.dca.entref`), en mayúsculas,
contiene `IMPU`; si no, `PREVISION` si contiene `PREV`; si no, `NORMAL`. **Pendiente de facturar**: solo líneas de
albaranes `NORMAL`. **Previsión viva**: la suma CON SIGNO del pendiente de las líneas `PREVISION` (la anulación es una
línea negativa). **Coste incurrido**: no cambia.

## La clase, en un solo punto (D1, D7)

R1. El dominio (`etl_sigrid/domain/clase_albaran.py`) debe exponer `MARCA_REIMPUTACION = "IMPU"`, `MARCA_PREVISION =
"PREV"`, `CLASES = ("NORMAL", "PREVISION", "REIMPUTACION")`, `CLASE_PENDIENTE_FACTURAR = "NORMAL"` y
`clase_albaran(referencia: str | None) -> str`, que devuelve la clase del glosario sin distinguir mayúsculas y con la
marca en cualquier posición (`XXPREV`, `ANULACPREV`, `PREVMAQ`, `PROF2511-IMPUT`). (capa: unit)

R2. SI la referencia es `None`, vacía o solo espacios, ENTONCES `clase_albaran` debe devolver `NORMAL`; CUANDO lleve
las dos marcas, debe devolver `REIMPUTACION`. (capa: unit)

R3. El sistema debe crear `stg.fn_clase_albaran(TEXT) RETURNS TEXT`, `IMMUTABLE`, en `sql/stg/13_clase_albaran.sql`,
con los MISMOS literales y la misma precedencia que el dominio, y `build_stg` debe ejecutarlo como sub-paso propio,
fuera de `FICHEROS_DEL_SELLO` de `stg` y del sello de `descompuestos`. (capa: unit)

R4. Ningún fichero de `sql/compras/` ni de `sql/tesoreria/` debe comparar `entref` ni `referencia_proveedor` con un
literal: la clase sale solo de `stg.fn_clase_albaran`, llamada una vez en `compras/01_documentos.sql` y una vez en
`tesoreria/09_albaranes_pendientes.sql`. (capa: unit)

R5. CUANDO se ejecute `13_clase_albaran.sql` en una base desechable, `stg.fn_clase_albaran` debe devolver lo mismo que
`clase_albaran` del dominio para la lista de referencias de los tests de R1 y R2. (capa: integración)

## El pendiente de facturar en `compras` (D2)

R6. `compras.albaranes` debe publicar AL FINAL `clase_albaran` (`TEXT`, nunca `NULL`), sin mover, renombrar ni quitar
ninguna columna anterior y sin perder ningún documento. (capa: unit)

R7. `compras.albaran_lineas` debe publicar AL FINAL `clase_albaran`, la de su albarán, sin cambiar su grano ni la
fórmula de `importe_pendiente_facturar`, que sigue calculándose igual para las tres clases. (capa: unit)

R8. `compras.fact_compras_linea` debe publicar AL FINAL `clase_albaran`: la de su albarán en la rama de albaranes
(ALBARAN, PROFORMA, NOTA, OTRO de tipo 14) y `NULL` en las de contrato y factura. (capa: unit)

R9. `compras.v_pbi_albaranes_sin_facturar` debe devolver solo líneas de albaranes con `clase_albaran = 'NORMAL'`,
además de sus dos condiciones de hoy, con las mismas columnas, nombres y orden. (capa: unit)

R10. En `compras.v_pbi_contrato_consumo`, `importe_albaranado_sin_facturar` debe sumar solo el pendiente de los
albaranes `NORMAL`; `importe_albaranado`, `importe_certificado_proforma`, `importe_consumido`, `importe_disponible` y
`pct_consumido` deben seguir contando las tres clases. (capa: unit)

R11. El sistema debe crear la vista `compras.v_previsiones_vivas`: una fila por (`obra_id`, `proveedor_id`) con líneas
de albaranes `PREVISION` de tipo ALBARAN o PROFORMA, sin las de `R-ALBARAN-ABSURDO`, cuya previsión viva no sea 0; con
`codigo_obra`, `proveedor_nombre`, `importe_previsto` (Σ pendiente > 0), `importe_anulado` (Σ |pendiente < 0|),
`importe_prevision_viva` (la diferencia, con signo), `num_albaranes`, `fecha_primera_prevision`,
`fecha_ultima_prevision`, `dias_desde_ultima_prevision`, `empresa_id` y `clave_obra`. (capa: unit)

R12. `compras.v_pbi_partida_coste` y `compras.v_pbi_proveedor_obra` no deben cambiar: su cuerpo no filtra por
`clase_albaran` y sigue sumando previsiones y reimputaciones como coste incurrido. (capa: unit)

R13. `python main.py inspect-albaranes-sin-facturar` debe decir en su ayuda y en su cabecera de salida que el listado
no incluye previsiones ni reimputaciones. (capa: unit)

## La caja: albaranes y previsiones, cada clase con la suya (D3, D4, D5)

R14. El dominio (`proyeccion_caja.py`) debe exponer `neto_fifo_por_clase(lineas)`, que aplica `neto_fifo` dentro de
cada clase conservando la posición de cada línea: el resto de una línea `NORMAL` no debe depender de ninguna línea
`PREVISION` ni `REIMPUTACION`, y toda línea `REIMPUTACION` debe dar 0. (capa: unit)

R15. En `tesoreria/09_albaranes_pendientes.sql` cada línea debe llevar su clase (`stg.fn_clase_albaran(a.entref)`),
las de `REIMPUTACION` no deben entrar en `_alb_linea` y las dos ventanas del FIFO deben partir por (`obra_id`,
`proveedor_id`, clase). (capa: unit)

R16. `tesoreria.albaranes_pendientes_neto` debe llenarse solo con líneas `NORMAL`, con las mismas columnas y la misma
clave que hoy. (capa: unit)

R17. El sistema debe crear `tesoreria.previsiones_vivas_neto` (`CREATE TABLE IF NOT EXISTS` en `00_setup.sql`;
`TRUNCATE` + `INSERT` en `09`, en la misma transacción) con las líneas `PREVISION`: una fila por (`obra_id`,
`proveedor_id`, `contrato_id`, `mes_prevision`) con índice único `NULLS NOT DISTINCT`, y `empresa_id`, `clave_obra`,
`importe_previsto`, `importe_anulado`, `importe_compensado`, `importe_prevision_neta` (= previsto − compensado),
`meses_antiguedad` y `tras_cierre`, calculados como en la tabla de albaranes. (capa: unit)

R18. SI en alguna de las dos tablas un (obra, proveedor) no cumple Σ neto = máx(0, Σ bruto − Σ negativo) (sin
proveedor, Σ bruto), o una línea tiene lo compensado fuera de [0, bruto], ENTONCES el paso debe fallar con el recuento
y dejar las dos tablas con las filas de ayer. (capa: unit)

R19. SI `stg.fn_clase_albaran(text)` no existe al empezar `09_albaranes_pendientes.sql`, ENTONCES su guarda de entrada
debe fallar antes de vaciar ninguna tabla. (capa: unit)

R20. CUANDO se ejecuten `13_clase_albaran.sql` y `09_albaranes_pendientes.sql` en una base desechable con, en una
obra, el proveedor A (un albarán normal de +100, el más antiguo, y otro de −10; una previsión de +30 y anulaciones de
previsión por −50; una reimputación de +20 y −20) y el proveedor B (una previsión de +50 con su anulación de −50 y
otra viva de +30), `tesoreria.albaranes_pendientes_neto` debe sumar 90 (A) y `tesoreria.previsiones_vivas_neto` 30 (B,
y 0 de A): con el FIFO conjunto de hoy, A daría 20. (capa: integración)

## Las hipótesis y la receta (D3)

R21. `config/hipotesis_caja.yaml` debe declarar H31 (`sentido: PAGO`, `unidad: OPCION`, `valor_defecto: COMO_ALBARAN`,
`opciones: [COMO_ALBARAN, EXCLUIR]`, `ingrediente: tesoreria.previsiones_vivas_neto`, `validado: false`, `admite_obra:
true`, `paso_receta: CARTERA`): el catálogo pasa a 31. H20 y H27 deben decir que sus albaranes ya no llevan
previsiones ni reimputaciones, con las cifras del 2026-12-25 (`design.md` §1), y H27 que también limita la antigüedad
de las previsiones de H31. (capa: unit)

R22. El paso 7 de la receta (ficha de `tesoreria.hipotesis_caja`) debe decir que: los albaranes pendientes son
`importe_pendiente_neto` de `tesoreria.albaranes_pendientes_neto`, ya sin previsiones ni reimputaciones; las
previsiones vivas son `importe_prevision_neta` de `tesoreria.previsiones_vivas_neto`, coste YA contado en el cierre,
sin factura y sin pagar; con H31 `COMO_ALBARAN` se tratan como un albarán (factura a fin de `mes_prevision` según H20,
tope de H27, plazo de su contrato o H02 `OTRO`, sin las filas `tras_cierre`) y con `EXCLUIR` no son caja y se declara
su importe; y que puede duplicar un pago si la factura llegó y la previsión no se anuló. (capa: unit)

## Diccionario, glosario y documentos

R23. `config/diccionario/compras.yaml` debe llevar `clase_albaran` (con sus tres `valores`) en las fichas de
`albaranes`, `albaran_lineas` y `fact_compras_linea`, la ficha nueva de `v_previsiones_vivas`, y las de
`v_pbi_albaranes_sin_facturar` y `v_pbi_contrato_consumo` al día (qué sale, dónde está y la cifra del 2026-12-25).
`tesoreria.yaml`: la ficha nueva de `previsiones_vivas_neto`, la de `albaranes_pendientes_neto` al día y «31» donde
hoy dice 30 (`hipotesis_caja`, `hipotesis_caja_obra`). (capa: unit)

R24. `config/diccionario/00_global.yaml` debe subir `version` a 95 con su nota de F-177, nombrar
`tesoreria.previsiones_vivas_neto` en el ámbito y el texto de `R-CAJA-HIPOTESIS`, corregir el orden de magnitud
«Entregado y pendiente de facturar» (hoy 260,6 M€) y las respuestas de P5 y P12, y no debe ganar ninguna regla dura
nueva. (capa: unit)

R25. En `config/diccionario/glosario.yaml`, los términos `cierre_mensual`, `prevision` y `reimputacion` no deben
conservar ninguna discrepancia con `resuelve: F-177`; su `contraste` pasa a `con_nota`, con una nota que diga cómo lo
hace el datamart (`clase_albaran`, dónde está la previsión viva y cómo se encuentran las reimputaciones que no suman
cero), su `donde` y su `consulta_ejemplo` deben usar `clase_albaran`, y ningún texto literal de Control de Costes debe
cambiar. (capa: unit)

R26. `docs/ARCHITECTURE.md` (tramo de `tesoreria` y de `compras`) y el mapa de `CLAUDE.md` deben describir la clase
del albarán, las dos tablas de tesorería y las 31 hipótesis; `08_hipotesis_caja_obra.sql` no debe decir «30 hipótesis»
en su `COMMENT`. (capa: unit)

## Verificación contra la base (MANUAL, solo lectura; comandos en `tasks.md`)

R27. CUANDO la nocturna haya corrido con la imagen nueva, la huella debe cumplir: `compras.albaranes` y
`compras.albaran_lineas` con las mismas filas que la víspera más las del día; Σ `importe` por `tipo_doc` de
`compras.fact_compras_linea` y Σ de `v_pbi_partida_coste` sin salto; la vista sin facturar del orden de sus líneas
`NORMAL` de la víspera (27,8 M€ el 2026-12-25, no 300,9); y Σ `importe_pendiente_neto` y Σ `importe_prevision_neta`
iguales a la réplica por clase hecha desde `compras` esa misma noche (5,063 y 5,188 M€ el 2026-12-25).
(capa: integración)

R28. MIENTRAS la imagen nueva esté desplegada, `build_stg`, `build_tesoreria` y `build_compras` deben terminar en
`SUCCESS` con una duración no mayor que la mediana de sus siete noches anteriores más un 10 %. (capa: integración)
