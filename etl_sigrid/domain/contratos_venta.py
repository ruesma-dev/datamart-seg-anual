# etl_sigrid/domain/contratos_venta.py
"""
VENTAS · LOS CONTRATOS DE OBRA CON EL CLIENTE (F-099).

El contrato de obra es `obrctr`: la pestaña «Contratos» de la obra en Sigrid
(982 en Sigrid el 2026-12-17). NO es un `con`: es una fila hija de la obra, así
que no tiene estado de documento, procesos ni memo; su estado es la SITUACIÓN.
A él apuntan la partida y el capítulo (`obrparpar.ctride`), la certificación
(`cer.ctride`) y la factura de venta (`dvf.ctride`). El pedido de venta (`dvp`)
tiene 0 filas en Sigrid: Ruesma no lo usa (D1 del humano, 2026-12-17).

LA REGLA LA EJECUTA SQL (`sql/ventas/06e_contratos.sql`,
`06f_partida_contrato.sql` y `06g_documento_adjuntos.sql`). Aquí está escrita
**una sola vez** como oráculo puro: el expediente publicado y su centinela
(R12), el contrato del capítulo antecesor más cercano (R13), el tipo de un
adjunto de la obra y si es el contrato firmado (R18) y la clase del contrato
(R5). `tests/test_f099_sql.py` comprueba que el SQL lleva LOS MISMOS literales
y `tests/test_f099_sandbox.py`, que da los mismos resultados. Mediciones:
`progress/spec_F-099.md` §6.

Capa `domain`: sin un solo import de infraestructura ni de configuración.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

#: `obrparpar.expide` negativos medidos (F-109, 2026-09-25): 5.258 filas con -3
#: o -4, centinelas sin significado documentado. Cualquier negativo se trata
#: igual (R12): nunca es un expediente, va a `expediente_centinela`.
CENTINELAS_EXPEDIENTE: Final[tuple[int, ...]] = (-3, -4)

#: Las clases del contrato (`obrctr.cla`: 0 en 977, 1 en 2, 2 en 1, medido el
#: 2026-12-17) y su literal. VACÍO hasta que el humano las confirme (R5): la
#: clase se publica en código y su literal es NULL.
CLASES_CONTRATO: Final[dict[int, str]] = {}

#: Tope de saltos al subir por los capítulos (R13). La profundidad real del
#: árbol es de 7 niveles (F-052); el tope es el respaldo del array de visitados.
PROFUNDIDAD_MAXIMA: Final[int] = 50

#: El tipo de `con` de la obra: de ella cuelgan los adjuntos del contrato (R16).
TIPO_OBRA: Final[int] = 42

#: La clase de gráfico (`auxgra.cod`) de los adjuntos que se indexan (D6):
#: «DOCUMENTOS GENERALES». El resto de la obra es F-179.
CLASE_GRAFICO_CONTRATO: Final[str] = "DG"

#: Los dos criterios de la descripción (`gra.res`, en mayúsculas y sin espacios
#: a los lados), por este orden (R18): contiene ADENDA, o empieza por CONTRATO.
MARCA_ADENDA: Final[str] = "ADENDA"
PREFIJO_CONTRATO: Final[str] = "CONTRATO"
#: El contrato firmado: la descripción empieza así (R18).
PREFIJO_FIRMADO: Final[str] = "CONTRATO FIRMADO"

#: Los dos valores de `tipo_documento_venta`, en el orden en que se deciden.
TIPOS_DOCUMENTO_VENTA: Final[tuple[str, ...]] = ("ADENDA", "CONTRATO")

#: La `familia` de `ventas.documento_adjuntos` (la columna de
#: `compras.documento_adjuntos`): el documento del que cuelga es la obra.
FAMILIA_OBRA: Final[str] = "OBRA"


def clase_contrato_literal(cla: int | None) -> str | None:
    """El literal de la clase del contrato, o None si no está confirmado (R5)."""
    if cla is None:
        return None
    return CLASES_CONTRATO.get(cla)


def expediente_publicado(expide: int | None) -> tuple[int | None, int | None]:
    """(`expediente_id`, `expediente_centinela`) de un `obrparpar.expide` (R12).

    Positivo: es el expediente. Negativo (-3, -4...): no es un expediente, es un
    centinela y va aparte. 0 o nulo: sin expediente.
    """
    if expide is None or expide == 0:
        return (None, None)
    if expide > 0:
        return (expide, None)
    return (None, expide)


def contrato_capitulo(
    partida_id: int,
    padres: Mapping[int, int | None],
    propios: Mapping[int, int | None],
) -> int | None:
    """El contrato del capítulo ANTECESOR más cercano que lo tenga (R13).

    Sube desde el padre de `partida_id` (`padres`: partida -> capítulo padre,
    el `capitulo_padre_id` de `stg.partidas`) y devuelve el primer contrato
    propio que encuentra (`propios`: partida -> contrato, None sin él). El de la
    propia partida NO cuenta: es informativo, el del capítulo. None si no hay
    ninguno, si la cadena vuelve sobre sí misma (ciclo) o si pasa de
    `PROFUNDIDAD_MAXIMA` niveles sin encontrarlo.
    """
    visitados = {partida_id}
    actual = padres.get(partida_id)
    nivel = 1
    while actual is not None:
        if actual in visitados or nivel > PROFUNDIDAD_MAXIMA:
            return None
        contrato = propios.get(actual)
        if contrato is not None:
            return contrato
        visitados.add(actual)
        actual = padres.get(actual)
        nivel += 1
    return None


def _normalizada(res: str | None) -> str | None:
    """Como `upper(btrim(res))` del SQL: solo espacios a los lados."""
    if res is None:
        return None
    return res.strip(" ").upper()


def tipo_documento_venta(res: str | None) -> str | None:
    """ADENDA, CONTRATO o None (el enlace no entra) por la descripción (R18)."""
    texto = _normalizada(res)
    if texto is None:
        return None
    if MARCA_ADENDA in texto:
        return "ADENDA"
    if texto.startswith(PREFIJO_CONTRATO):
        return "CONTRATO"
    return None


def contrato_firmado(res: str | None) -> bool:
    """Verdadero si la descripción empieza por CONTRATO FIRMADO (R18)."""
    texto = _normalizada(res)
    return texto is not None and texto.startswith(PREFIJO_FIRMADO)
