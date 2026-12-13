# etl_sigrid/domain/ventas_contraste.py
"""
VENTAS · EL CONTRASTE PRODUCIDO / CERTIFICADO / FACTURADO (F-160).

El criterio es de Control de Costes (Juan Romero, 2026-12-10,
`docs/referencia/06_correos_coeficientes_iva_caja.md` §3): la venta (ámbito 7)
va SIEMPRE por «Importe Origen», ya en PEC, sin añadirle coeficientes. El
coeficiente no es del master: lo lleva cada CONTRATO de venta (pestaña
«Coeficientes», `raw.obrctr.coestr`) y cada partida se asocia a un contrato
(columna «Cto.», `raw.obrparpar.ctride`). «En el ámbito certificación, PEC es
siempre ImpOri + Coe»: lo comparable con la venta es el ámbito 5 por el
coeficiente del contrato de cada partida, redondeado por partida.

LA REGLA LA EJECUTA SQL (`sql/ventas/00_setup.sql` y `06c_contraste.sql`).
Aquí está escrita **una sola vez** como oráculo puro: el coeficiente de
certificación (R5), el estado de la partida (R4), el certificado y su
pendiente (R6, R7), la fase de corte (R3), el cuadre con los documentos (R11),
la modalidad y la cobertura (R13, R17), el coeficiente mayoritario y la clase
de cada contrato (R14) y la pista del nombre (R15). `tests/test_f160_sql.py`
comprueba que el SQL lleva LOS MISMOS literales y `tests/test_f160_sandbox.py`,
que da los mismos resultados.

La composición (D14): GG y BI se SUMAN; otros (control de calidad, seguridad y
salud) y la baja van en CASCADA. Es lo que certifican los documentos (la 0316:
1,23 x 1,05 = 1,2915) y NO es `coeficiente_contrato` de F-150, que suma los
otros (1,28): ese lo corrige F-175, no esto. Los códigos se leen con el MISMO
lector de F-150 (`leer_coeficientes_contrato`), que no cambia.

Capa `domain`: sin un solo import de infraestructura ni de configuración.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from etl_sigrid.domain.proyeccion_caja import (
    SEPARADOR_CAMPOS,
    SEPARADOR_LINEAS,
    leer_coeficientes_contrato,
)

# ---------------------------------------------------------------------------
# Literales (los repite el SQL; un test los compara)
# ---------------------------------------------------------------------------

#: Una línea de `coestr` cuyo código empieza así es una RETENCIÓN, no un
#: coeficiente (D12): `RET5`, `RET10`, `RET5T`, `RETESP`, `RETN`, `RETNT`...
#: Se descarta antes de leer; si no queda ninguna línea, el coeficiente es 1.
PREFIJO_RETENCION: Final[str] = "RET"
#: Dos coeficientes a menos de esto son el mismo (R14: DENTRO).
TOLERANCIA_COEFICIENTE: Final[Decimal] = Decimal("0.0005")
#: El ámbito y los documentos CUADRAN a menos del 2 % de los documentos o de
#: 1.000 EUR (R11), lo que sea mayor. Los dos bordes son estrictos.
TOLERANCIA_CUADRE_PCT: Final[Decimal] = Decimal("0.02")
TOLERANCIA_CUADRE_EUR: Final[Decimal] = Decimal("1000")

ESTADOS_COEFICIENTE: Final[tuple[str, ...]] = (
    "CON_COEFICIENTES", "SIN_COEFICIENTES", "SIN_CONTRATO", "NO_RECONOCIDO",
)
CUADRES: Final[tuple[str, ...]] = (
    "CUADRA", "AMBITO_POR_ENCIMA", "AMBITO_POR_DEBAJO", "SOLO_AMBITO", "SOLO_DOCUMENTOS",
)
#: El orden ES la precedencia de `clase_coeficiente` (R14).
CLASES_COEFICIENTE: Final[tuple[str, ...]] = (
    "SIN_CONTRATO", "NO_RECONOCIDO", "DENTRO", "FUERA_SIN_COEF", "FUERA_CON_COEF",
    "FUERA_COEF_DISTINTO",
)
#: Las que suman en `certificado_fuera_coeficiente` (R17).
CLASES_FUERA: Final[tuple[str, ...]] = ("FUERA_SIN_COEF", "FUERA_CON_COEF", "FUERA_COEF_DISTINTO")
MODALIDADES_CONTRATO: Final[tuple[str, ...]] = ("PEM", "PEC", "NO_RECONOCIDO", "SIN_CONTRATO")
MODALIDADES_OBRA: Final[tuple[str, ...]] = ("PEM", "PEC", "MIXTA", "SIN_CONTRATO")
COBERTURAS: Final[tuple[str, ...]] = ("AMBOS", "SOLO_PRODUCCION", "SOLO_CERTIFICADO")

#: La pista del NOMBRE del contrato (R15), por este orden, sin distinguir
#: mayúsculas. Es INFORMATIVA: ninguna suma, clase ni guarda la usa. Los
#: patrones valen igual en Python (`re`) y en PostgreSQL (`~*`); las vocales con
#: tilde van escritas en las dos cajas porque `~*` no las pliega en todos los
#: `locale`. «Orden de cambio» recoge también modificados, ampliaciones y mejoras
#: (lo medido: `progress/spec_F-160.md` §8.5).
PISTAS_CONTRATO: Final[tuple[tuple[str, str], ...]] = (
    ("REVISION_PRECIOS", r"REVISI[OÓoó]N\s+(DE\s+)?PRECIOS|REV\.?\s*PRECIOS"),
    ("CONTRADICTORIOS", r"CONTRADICTORI"),
    ("ORDEN_CAMBIO", r"ORDEN(ES)?\s+(DE\s+)?CAMBIO|MODIFICAD|AMPLIACI|MEJORA"),
    ("SIN_COEFICIENTES", r"SIN\s+COEF"),
)

_UNO = Decimal(1)
_CERO = Decimal(0)
_CIEN = Decimal(100)
_SEIS_DECIMALES = Decimal("0.000001")
_CENTIMO = Decimal("0.01")
_BLANCO_DE_BTRIM = " "


# ---------------------------------------------------------------------------
# R5 · el coeficiente de certificación de un contrato
# ---------------------------------------------------------------------------


def lineas_coeficiente(coestr: str | None) -> list[str]:
    """Las líneas de `coestr` que NO son retención, recortadas y sin las vacías."""
    if coestr is None:
        return []
    lineas = [ln.strip(_BLANCO_DE_BTRIM) for ln in re.split(SEPARADOR_LINEAS, coestr)]
    return [ln for ln in lineas
            if ln and not ln.split(SEPARADOR_CAMPOS)[0].startswith(PREFIJO_RETENCION)]


def coeficiente_certificacion(coestr: str | None) -> Decimal | None:
    """«ImpOri + coe»: el factor del contrato, a 6 decimales (R5, D12, D14).

    `(1 + (GG + BI) / 100) x (1 + otros / 100) x (1 + baja / 100)`. Sin
    ninguna línea de coeficiente (vacío, NULL o solo retenciones), 1. Si una
    línea no se entiende (código `COEF_*` desconocido, valor no numérico),
    `None`: falla cerrado, nunca se adivina.
    """
    lineas = lineas_coeficiente(coestr)
    if not lineas:
        return _UNO.quantize(_SEIS_DECIMALES)
    c = leer_coeficientes_contrato("\n".join(lineas))
    if not c.reconocido:
        return None
    factor = ((_UNO + ((c.gg or _CERO) + (c.bi or _CERO)) / _CIEN)
              * (_UNO + (c.otros or _CERO) / _CIEN)
              * (_UNO + (c.baja or _CERO) / _CIEN))
    return factor.quantize(_SEIS_DECIMALES, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# R4, R6, R7 · la partida
# ---------------------------------------------------------------------------


def estado_coeficiente(tiene_contrato: bool, coeficiente: Decimal | None) -> str:
    """De dónde sale el coeficiente de la partida (R4).

    Sin contrato propio, SIN_CONTRATO; contrato que no se entiende,
    NO_RECONOCIDO; coeficiente distinto de 1, CON_COEFICIENTES; y 1 (sin
    `coestr` o solo retenciones), SIN_COEFICIENTES.
    """
    if not tiene_contrato:
        return "SIN_CONTRATO"
    if coeficiente is None:
        return "NO_RECONOCIDO"
    return "CON_COEFICIENTES" if coeficiente != _UNO else "SIN_COEFICIENTES"


def certificado_origen(ambito: Decimal, coeficiente: Decimal | None) -> Decimal | None:
    """El ámbito 5 por el coeficiente, redondeado al céntimo POR PARTIDA (R6)."""
    if coeficiente is None:
        return None
    return (ambito * coeficiente).quantize(_CENTIMO, rounding=ROUND_HALF_UP)


def pendiente_certificar(producido: Decimal, certificado: Decimal | None) -> Decimal | None:
    """Producido menos certificado, CON SIGNO (R7); sin certificado, `None`."""
    if certificado is None:
        return None
    return producido - certificado


def fase_corte(totales_por_fase: Mapping[int, Decimal]) -> int | None:
    """La MAYOR fase >= 1 del ámbito 5 cuyo total en la obra no es 0 (R3, D3)."""
    candidatas = [f for f, total in totales_por_fase.items() if f >= 1 and total != _CERO]
    return max(candidatas) if candidatas else None


# ---------------------------------------------------------------------------
# R11 · el cuadre con los documentos
# ---------------------------------------------------------------------------


def cuadre_documentos(ambito: Decimal | None, documentos: Decimal | None) -> str | None:
    """«ImpOri + coe» frente a lo certificado en los documentos (R11).

    Sin nada en ninguno de los dos, `None` (no hay nada que cuadrar).
    """
    a = ambito or _CERO
    d = documentos or _CERO
    if a == _CERO and d == _CERO:
        return None
    if d == _CERO:
        return "SOLO_AMBITO"
    if a == _CERO:
        return "SOLO_DOCUMENTOS"
    diferencia = abs(a - d)
    if diferencia < TOLERANCIA_CUADRE_EUR or diferencia < TOLERANCIA_CUADRE_PCT * abs(d):
        return "CUADRA"
    return "AMBITO_POR_ENCIMA" if a > d else "AMBITO_POR_DEBAJO"


# ---------------------------------------------------------------------------
# R13, R17 · modalidad y cobertura
# ---------------------------------------------------------------------------


def modalidad_contrato(tiene_contrato: bool, coeficiente: Decimal | None) -> str:
    """PEM si el contrato tiene coeficientes, PEC si no (R13, D13)."""
    if not tiene_contrato:
        return "SIN_CONTRATO"
    if coeficiente is None:
        return "NO_RECONOCIDO"
    return "PEM" if coeficiente != _UNO else "PEC"


def modalidad_obra(modalidades: Iterable[str]) -> str:
    """PEM, PEC o MIXTA por sus contratos; SIN_CONTRATO si no tiene (R17).

    Un contrato NO_RECONOCIDO no decide la modalidad de la obra.
    """
    vistas = set(modalidades)
    if "PEM" in vistas and "PEC" in vistas:
        return "MIXTA"
    if "PEM" in vistas:
        return "PEM"
    if "PEC" in vistas:
        return "PEC"
    return "SIN_CONTRATO"


def cobertura(tiene_produccion: bool, tiene_certificado: bool) -> str | None:
    """Por PRESENCIA: venta REAL, y ámbito 5 al corte o documentos (R17)."""
    if tiene_produccion and tiene_certificado:
        return "AMBOS"
    if tiene_produccion:
        return "SOLO_PRODUCCION"
    if tiene_certificado:
        return "SOLO_CERTIFICADO"
    return None


# ---------------------------------------------------------------------------
# R14 · el coeficiente mayoritario y la clase de cada contrato
# ---------------------------------------------------------------------------


def coeficiente_mayoritario(
    pares: Iterable[tuple[Decimal | None, Decimal]],
) -> Decimal | None:
    """El coeficiente que más ámbito 5 acumula en la obra (empate: el menor).

    `pares` = (coeficiente, certificado de ámbito) de sus contratos; los que no
    se reconocen (`None`) no cuentan.
    """
    pesos: dict[Decimal, Decimal] = {}
    for coeficiente, peso in pares:
        if coeficiente is not None:
            pesos[coeficiente] = pesos.get(coeficiente, _CERO) + peso
    if not pesos:
        return None
    return min(pesos, key=lambda c: (-pesos[c], c))


def clase_coeficiente(
    tiene_contrato: bool, coeficiente: Decimal | None, mayoritario: Decimal | None,
) -> str:
    """Dentro o fuera del coeficiente mayoritario de la obra (R14, D4).

    En este orden: SIN_CONTRATO, NO_RECONOCIDO, DENTRO (a menos de la
    tolerancia, o sin mayoritario con el que comparar), FUERA_SIN_COEF (la
    fila con 1), FUERA_CON_COEF (el mayoritario con 1) y FUERA_COEF_DISTINTO.
    """
    if not tiene_contrato:
        return "SIN_CONTRATO"
    if coeficiente is None:
        return "NO_RECONOCIDO"
    if mayoritario is None or abs(coeficiente - mayoritario) < TOLERANCIA_COEFICIENTE:
        return "DENTRO"
    if coeficiente == _UNO:
        return "FUERA_SIN_COEF"
    if mayoritario == _UNO:
        return "FUERA_CON_COEF"
    return "FUERA_COEF_DISTINTO"


# ---------------------------------------------------------------------------
# R15 · la pista del nombre
# ---------------------------------------------------------------------------


def pista_contrato(nombre: str | None) -> str | None:
    """La primera pista de `PISTAS_CONTRATO` que casa con el nombre, o `None`."""
    if not nombre:
        return None
    for pista, patron in PISTAS_CONTRATO:
        if re.search(patron, nombre, re.IGNORECASE):
            return pista
    return None
