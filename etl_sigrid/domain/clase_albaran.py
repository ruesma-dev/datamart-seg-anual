# etl_sigrid/domain/clase_albaran.py
"""
F-177 · La CLASE de un albarán: normal, previsión o reimputación.

Criterio LITERAL de Control de Costes (glosario del 2026-12-10,
`docs/referencia/09_glosario_terminos_ruesma.md`, términos 4, 26 y 34): una
PREVISIÓN es coste del cierre que todavía no tiene documento real («PREV»,
«XXPREV»; se va anulando en los cierres con una línea negativa) y una
REIMPUTACIÓN mueve coste entre obras o partidas («IMPUT»). Ninguna de las dos es
pendiente de facturar; el coste incurrido no cambia.

La marca se lee SOLO en la REFERENCIA del proveedor (`raw.dca.entref`,
`compras.albaranes.referencia_proveedor`), sin distinguir mayúsculas y en
cualquier posición: `XXPREV`, `ANULACPREV`, `PREVMAQ`, `PROF2511-IMPUT`. La
descripción no sirve (medido el 2026-12-25: 935 falsos positivos, «preventivo»,
«prevención» y razones sociales). Si lleva las dos marcas manda la reimputación
(un IMPUT de una previsión es una reimputación).

Este es el ESPEJO de `stg.fn_clase_albaran` (`sql/stg/13_clase_albaran.sql`),
el único punto del SQL donde están estos literales; `tests/test_f177_sql.py`
compara los dos. Si Negocio afina la marca, se cambia aquí y allí a la vez.

Puro: sin dependencias externas.
"""

from __future__ import annotations

#: La marca de una reimputación en la referencia. Gana a la de previsión.
MARCA_REIMPUTACION = "IMPU"

#: La marca de una previsión (o de su anulación) en la referencia.
MARCA_PREVISION = "PREV"

#: Las tres clases, en el orden en que se publican sus valores.
CLASES: tuple[str, ...] = ("NORMAL", "PREVISION", "REIMPUTACION")

#: La única clase cuyas líneas son pendiente de facturar.
CLASE_PENDIENTE_FACTURAR = "NORMAL"


def clase_albaran(referencia: str | None) -> str:
    """La clase de un albarán por su referencia de proveedor (R1, R2).

    `REIMPUTACION` si la referencia, en mayúsculas, contiene `IMPU`; si no,
    `PREVISION` si contiene `PREV`; si no (también `None`, vacía o solo
    espacios), `NORMAL`.
    """
    r = (referencia or "").upper()
    if MARCA_REIMPUTACION in r:
        return "REIMPUTACION"
    if MARCA_PREVISION in r:
        return "PREVISION"
    return "NORMAL"
