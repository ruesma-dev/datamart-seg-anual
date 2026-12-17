# etl_sigrid/domain/efecto_procesos.py
"""
El HISTORIAL DE PROCESOS de los efectos de pago y de cobro (F-176): a qué
esquema va cada paso.

Un efecto es un documento de `raw.con` (tipo 25 pago, 24 cobro) y sus pasos
están en `raw.rac`, el mismo registro de procesos de `compras.documento_procesos`
(F-085), con `rac.conide` = `efecto_id`. Las reglas de cada paso (hora,
login, orden de la cadena) NO se reescriben aquí: son las de
`domain/documento_procesos.py`, y `tests/test_f176_sql.py` compara con ellas
los literales de `03b`.

Lo que SÍ vive aquí, una sola vez, es el REPARTO de un paso entre los dos
esquemas de la cartera (R5), la misma partición de F-037:

* `tesoreria_restringida.efecto_procesos` es la COMPLETA (D4): todos los pasos
  de los efectos de la cartera, con la marca `restringido` del efecto.
* `tesoreria.efecto_procesos` es la GENERAL: solo los pasos de los efectos que
  no son de personal (nómina, embargo, cuota).
* Un paso cuyo efecto no está en la cartera no va a ninguna (falla cerrado,
  D6): no se sabe si es de personal.

El criterio de PERSONAL no está aquí ni en el SQL de los pasos (R3): se hereda
de la marca de la cartera, que lo calcula en `domain/tesoreria.py`.

Capa `domain`: sin un solo import de infraestructura ni de configuración.
"""

from __future__ import annotations

from typing import Final

from etl_sigrid.domain.tesoreria import (
    SENTIDO_COBRO,
    SENTIDO_PAGO,
    TIP_EFECTO_COBRO,
    TIP_EFECTO_PAGO,
)

#: `con.tip` del efecto y su `sentido` en la cartera (D3: pagos y cobros). Es
#: el `tip` con el que `03b` traduce los estados por la pareja en `raw.conest`.
TIPOS_EFECTO: Final[dict[int, str]] = {
    TIP_EFECTO_PAGO: SENTIDO_PAGO,
    TIP_EFECTO_COBRO: SENTIDO_COBRO,
}

#: El esquema de la cartera GENERAL, el que lee el rol estándar.
ESQUEMA_GENERAL: Final[str] = "tesoreria"

#: El esquema de la cartera COMPLETA, vetado al estándar (F-037, F-135).
ESQUEMA_RESTRINGIDO: Final[str] = "tesoreria_restringida"


def esquemas_del_paso(restringido: bool | None) -> frozenset[str]:
    """Los esquemas a los que va un paso, según la marca de su efecto (R5).

    `restringido` es la columna de `tesoreria_restringida.efectos` del efecto
    del paso, o None si el efecto no está en la cartera:

    * None → ninguno (falla cerrado, D6).
    * True → solo `ESQUEMA_RESTRINGIDO`: un paso de personal nunca llega a la
      general.
    * False → los dos: la completa contiene a la general.

    Cualquier otro valor es un error de quien llama (TypeError), no un efecto
    general: tratar `0` o `""` como «no restringido» abriría la frontera.
    """
    if restringido is None:
        return frozenset()
    if not isinstance(restringido, bool):
        raise TypeError(
            f"`restringido` es un booleano o None, no {type(restringido).__name__}"
        )
    if restringido:
        return frozenset({ESQUEMA_RESTRINGIDO})
    return frozenset({ESQUEMA_GENERAL, ESQUEMA_RESTRINGIDO})
