# etl_sigrid/domain/proyeccion_caja.py
"""
Los ingredientes para pasar el devengo de una obra a caja (F-140, fase 2 de la
cartera de F-037). Dominio puro: sin dependencias de infraestructura.

**EL DATAMART NO CONVIERTE DEVENGO EN CAJA** (regla del humano). Este módulo
lee la fórmula de plazo de Sigrid, calcula el pendiente de una partida y lo
reparte en el tiempo, y valida y resuelve las HIPÓTESIS de conversión; nunca
aplica un plazo, una retención o un IVA a un importe ni a una fecha. La
conversión la hace la IA en vivo, declarando cada hipótesis con su valor y su
nivel (`R-CAJA-HIPOTESIS`).

Es el ORÁCULO del SQL de `sql/tesoreria/` (patrón de F-135): el SQL no lo
llama, pero lleva los mismos literales (`REGEX_TOKEN_DIAS`,
`REGEX_TOKEN_RETENCION`, `SEPARADOR_TOKENS`, el orden de `resolver_hipotesis`)
y `tests/test_f140_sql.py` los compara.

**La fórmula de plazo** (`auxpag.formul`, `auxcob.formul`, medida en las 70 +
52 formas el 2026-10-24): tokens separados por blancos; `N` son los días de un
vencimiento y `NR` los del efecto de RETENCIÓN. `30 60 90` son tres
vencimientos; `120 450R`, uno a 120 días y la retención a 450. Lo que no casa
con esa gramática NO se interpreta: falla cerrado (R8).

**El pendiente de una partida** (R12, D3-A): máx(0, plan de la versión V desde
su mes - ejecutado real en el intervalo [mes de V, último cierre]). Lo
ejecutado de más es `sobre_ejecutado` y no resta a otras partidas.

**El reparto en el tiempo** (R14, D19-A; F-159): el pendiente de la partida,
por ACUMULADO sobre el plan NETO acumulado de V de los meses posteriores al
cierre (un mes negativo se absorbe en los anteriores); el último mes del perfil
cierra el pendiente exacto. Sin perfil, todo al primer mes pendiente, marcado
como retraso.

**F-150, la receta** (R1, R7, R22, R25): cada hipótesis dice en qué paso de
`PASOS_RECETA` se aplica; el perfil `PERFIL_MESES` reparte un importe entero
en meses; el IVA y la retención salen del CONTRATO con el cliente de cada
partida, y el hueco de facturación de H26 es NETO POR OBRA
(`hueco_facturacion`). Sigue sin aplicar nada a un importe de caja: publica
ingredientes.

**F-175** (R4, R6, R9): la venta es «Importe Origen» y ya va en PEC (Control de
Costes, 2026-12-10, referencia 06 §3): la caja NO le aplica ningún coeficiente,
y el coeficiente de venta de F-150 se retira. `leer_coeficientes_contrato` se
queda porque lo usa F-160 (`ventas_contraste`). El hueco compara la venta con
lo facturado COMPARABLE (base + retención `DESCUENTO`), y la retención tiene
dos mecanismos (`mecanismo_retencion`, referencia 06 §3.1): `EFECTO` (`RET5`,
un efecto propio por cobro) y `DESCUENTO` (`RETESP`, se resta de la base y se
cobra con una factura final).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, NamedTuple

from etl_sigrid.domain.clase_albaran import CLASES as CLASES_ALBARAN

#: La clase de albarán que no es pendiente ni caja (F-177, R14).
_CLASE_REIMPUTACION = "REIMPUTACION"

# ---------------------------------------------------------------------------
# La fórmula de plazo (R7, R8)
# ---------------------------------------------------------------------------

#: Un token de días de vencimiento: solo dígitos.
REGEX_TOKEN_DIAS = r"^[0-9]+$"
#: El token de la retención: dígitos y una `R` mayúscula final.
REGEX_TOKEN_RETENCION = r"^[0-9]+R$"
#: El separador de tokens, el de `regexp_split_to_array(btrim(f), '\s+')`.
SEPARADOR_TOKENS = r"\s+"
#: Lo que quita `btrim(f)` sin segundo argumento: solo espacios.
_BLANCO_DE_BTRIM = " "


class PlazoFormula(NamedTuple):
    """Lo que dice una fórmula: días de cada vencimiento, de la retención y si se reconoció.

    Una fórmula no reconocida da `((), None, False)`: no se adivina nada.
    """

    dias_vencimientos: tuple[int, ...]
    dias_retencion: int | None
    reconocida: bool


_NO_RECONOCIDA = PlazoFormula((), None, False)


def leer_formula_plazo(formula: str | None) -> PlazoFormula:
    """Lee una fórmula de plazo de Sigrid (R7) o falla cerrado (R8).

    Vacía, `None`, un token que no es `N` ni `NR` o dos `NR`: no reconocida.
    Los días van en el orden escrito. Blancos repetidos separan como uno.
    """
    if formula is None:
        return _NO_RECONOCIDA
    recortada = formula.strip(_BLANCO_DE_BTRIM)
    if not recortada:
        return _NO_RECONOCIDA
    dias: list[int] = []
    retenciones: list[int] = []
    for token in re.split(SEPARADOR_TOKENS, recortada):
        if re.search(REGEX_TOKEN_DIAS, token):
            dias.append(int(token))
        elif re.search(REGEX_TOKEN_RETENCION, token):
            retenciones.append(int(token[:-1]))
        else:
            return _NO_RECONOCIDA
    if len(retenciones) > 1:
        return _NO_RECONOCIDA
    return PlazoFormula(tuple(dias), retenciones[0] if retenciones else None, True)


# ---------------------------------------------------------------------------
# El pendiente de una partida y su reparto (R12, R14)
# ---------------------------------------------------------------------------

_CENTIMO = Decimal("0.01")
_CERO = Decimal(0)


def pendiente_partida(
    plan_desde_version: Decimal, ejecutado_intervalo: Decimal
) -> tuple[Decimal, Decimal]:
    """`(pendiente, sobre_ejecutado)` de una partida (R12).

    `pendiente = máx(0, plan - ejecutado)` y `sobre_ejecutado = máx(0,
    ejecutado - plan)`: nunca los dos a la vez, y su diferencia es la del plan
    y lo ejecutado.
    """
    diferencia = plan_desde_version - ejecutado_intervalo
    return max(_CERO, diferencia), max(_CERO, -diferencia)


def _redondear(valor: Decimal) -> Decimal:
    """`ROUND(numeric, 2)` de PostgreSQL: la mitad, lejos del cero."""
    return valor.quantize(_CENTIMO, rounding=ROUND_HALF_UP)


def repartir_pendiente(
    pendiente: Decimal,
    perfil: Sequence[tuple[date, Decimal]],
    primer_mes: date,
) -> list[tuple[date, Decimal, bool]]:
    """Reparte el pendiente de una partida en sus meses (R14, D19-A; F-159).

    `perfil` es el plan de V en cada mes posterior al último cierre, CON SIGNO.
    Los meses a cero no son perfil (la cola a cero no es plan, criterio de
    F-110). Si el perfil queda vacío o su suma no es positiva, todo va a
    `primer_mes` con `es_retraso` cierto: es lo planificado y no ejecutado que
    la versión ya no sitúa en ningún mes futuro. Sin pendiente, no hay reparto.

    Si no, por ACUMULADO sobre la ENVOLVENTE del plan neto (F-159, D1-A, D2):
    con `W(i)` el plan acumulado hasta el mes `i` y `total` = `W(último)`, el
    peso acumulado es `W'(i) = max(0, min(W[i:]))`; lo repartido hasta `i` es
    `A(i) = ROUND(pendiente x W'(i) / total, 2)` (multiplicar antes de dividir,
    como el SQL), salvo el último mes, que es el pendiente entero; y cada mes
    recibe `A(i) - A(i-1)`, con `A(-1)` = 0.

    Por qué: un mes negativo del plan (el estorno de un 0 intermedio del
    `planif`, legítimo en `stg`) con pesos con signo se AMPLIFICABA. La partida
    404326 de 1-0710 (V13, 07-11) tenía -1.079,94 en 2026-11 y +1.080,00 en
    2026-12: `total` 0,06 y noviembre recibía -19.438.920,00 (R50 en rojo). Con
    la envolvente, lo estornado después se descuenta de los meses anteriores:
    0,00 y 1.080,00. No solo los meses positivos (la alternativa P): eso
    cuenta lo anulado como actividad y pone pendiente en el mes que luego se
    estorna.

    Garantía (R3): con `pendiente` ≥ 0 al céntimo, `W'` no decrece y acaba en
    `total`, así que `W'/total` está en [0, 1] y no decrece; `ROUND` es
    monótono: cada mes queda en [0, pendiente] y la suma es el pendiente exacta
    (telescópica). Sin meses negativos, cada mes salvo el último está a ≤ 0,01
    del reparto proporcional de antes (R4).

    Devuelve `[(mes, importe, es_retraso)]` en orden de mes.
    """
    if pendiente == 0:
        return []
    meses = sorted((mes, plan) for mes, plan in perfil if plan != 0)
    total = sum((plan for _mes, plan in meses), _CERO)
    if not meses or total <= 0:
        return [(primer_mes, pendiente, True)]
    acumulados: list[Decimal] = []
    suma = _CERO
    for _mes, plan in meses:
        suma += plan
        acumulados.append(suma)
    envolvente: list[Decimal] = [_CERO] * len(meses)
    minimo = total
    for i in range(len(meses) - 1, -1, -1):
        minimo = min(minimo, acumulados[i])
        envolvente[i] = max(_CERO, minimo)
    reparto: list[tuple[date, Decimal, bool]] = []
    anterior = _CERO
    ultimo = len(meses) - 1
    for i, (mes, _plan) in enumerate(meses):
        hasta = pendiente if i == ultimo else _redondear(pendiente * envolvente[i] / total)
        reparto.append((mes, hasta - anterior, False))
        anterior = hasta
    return reparto


def repartir_personal(
    reparto: Sequence[tuple[date, Decimal, bool]],
    pendiente: Decimal,
    pendiente_personal: Decimal,
) -> list[tuple[date, Decimal]]:
    """Reparte el personal pendiente de una partida en sus meses (F-158, R1).

    `reparto` es la salida de `repartir_pendiente` para `pendiente`. El
    personal del mes `m` sale por ACUMULADO sobre ese pendiente ya repartido:
    `ROUND(pp x A(m) / p, 2) - ROUND(pp x A(m-1) / p, 2)`, con `A(m)` la suma
    del pendiente repartido hasta `m` inclusive y `A(0)` = 0 (multiplicar
    antes de dividir, como el SQL).

    Por qué no dos repartos independientes del plan (el de `fbf43dd`): cada
    uno deja su resto en el último mes, y con una cuota de 0,999999 los dos
    restos se cruzan. La partida 392521 de 1-0707 (pendiente 57.749,95,
    personal 57.749,89) acababa con 8.249,97 de pendiente y 8.250,02 de
    personal en 2027-10: -0,05 sin contrato y la guarda R50 tumbando la noche.

    Garantía (R2, R3): con `0 ≤ pp ≤ p` y cada mes ≥ 0, `0 ≤ personal ≤
    pendiente del mes` (el `ROUND` es monótono y `pp / p ≤ 1`) y la suma es
    `pp` exacta (telescópica: `A` final = `p`). Sin perfil hay una fila, que
    recibe el personal entero. Sin pendiente, no hay reparto.
    """
    if pendiente == 0:
        return []
    resultado: list[tuple[date, Decimal]] = []
    acumulado = _CERO
    anterior = _CERO
    for mes, importe, _es_retraso in reparto:
        acumulado += importe
        hasta_aqui = _redondear(pendiente_personal * acumulado / pendiente)
        resultado.append((mes, hasta_aqui - anterior))
        anterior = hasta_aqui
    return resultado


# ---------------------------------------------------------------------------
# El contrato con el cliente: su `coestr` (F-150, R7; lo usa F-160) y su IVA (R18)
# ---------------------------------------------------------------------------

#: `raw.obrctr.coestr` es una LÍNEA por concepto (`\r\n`, medido el 2026-10-27).
SEPARADOR_LINEAS = r"\r?\n"
#: Cada línea: `CODIGO|etiqueta|valor||base`; código = campo 1, valor = campo 3.
SEPARADOR_CAMPOS = "|"
#: Un valor de coeficiente: número con punto decimal, con signo menos opcional.
REGEX_PORCENTAJE_COEF = r"^-?[0-9]+(\.[0-9]+)?$"
#: A qué clase va cada código (N10). Manda el CÓDIGO, nunca la etiqueta: la
#: combinada «Gastos Generales+Beneficio Industrial|23.79» lleva `COEF_RECGG`.
#: Las `RET*` son la retención declarada en el contrato: NO son coeficiente.
#: Un código fuera de aquí hace la fila NO reconocida (falla cerrado).
CLASE_POR_CODIGO: dict[str, str] = {
    "COEF_RECGG": "gg",
    "COEF_RECBI": "bi",
    "COEF_RECCC": "otros",
    "COEF_RECSYS": "otros",
    "COEF_DESADJ": "baja",
    "RETN": "retencion",
    "RETESP": "retencion",
    "RETNT": "retencion",
}
_SEIS_DECIMALES = Decimal("0.000001")
_CUATRO_DECIMALES = Decimal("0.0001")


class CoeficientesContrato(NamedTuple):
    """Lo que dice el `coestr` de un contrato, en puntos porcentuales (R7).

    Cada clase es la SUMA de sus líneas, o `None` si no tiene ninguna. Vacío,
    `NULL`, un código desconocido o un valor no numérico: todo `None` y
    `reconocido` falso, sin quedarse con el trozo que sí se entiende.
    """

    gg: Decimal | None
    bi: Decimal | None
    otros: Decimal | None
    baja: Decimal | None
    retencion: Decimal | None
    reconocido: bool


_SIN_COEFICIENTES = CoeficientesContrato(None, None, None, None, None, False)


def leer_coeficientes_contrato(texto: str | None) -> CoeficientesContrato:
    """Lee `coestr` por líneas y por código (R7, N10) o falla cerrado.

    Las líneas se recortan de espacios (`btrim`) y las vacías se ignoran; el
    valor (campo 3) también se recorta. Sin ninguna línea: sin dato.
    """
    if texto is None:
        return _SIN_COEFICIENTES
    lineas = [ln.strip(_BLANCO_DE_BTRIM) for ln in re.split(SEPARADOR_LINEAS, texto)]
    lineas = [ln for ln in lineas if ln]
    if not lineas:
        return _SIN_COEFICIENTES
    sumas: dict[str, Decimal] = {}
    for linea in lineas:
        campos = linea.split(SEPARADOR_CAMPOS)
        clase = CLASE_POR_CODIGO.get(campos[0])
        valor = campos[2].strip(_BLANCO_DE_BTRIM) if len(campos) > 2 else ""
        if clase is None or not re.search(REGEX_PORCENTAJE_COEF, valor):
            return _SIN_COEFICIENTES
        sumas[clase] = sumas.get(clase, _CERO) + Decimal(valor)
    return CoeficientesContrato(
        sumas.get("gg"), sumas.get("bi"), sumas.get("otros"), sumas.get("baja"),
        sumas.get("retencion"), True,
    )


def porcentaje_iva(fraccion: Decimal | float | None) -> Decimal | None:
    """`raw.iva.iva` (tanto por uno) en porcentaje con 4 decimales (R18).

    0 es 0 (inversión del sujeto pasivo): un valor, no la falta de él.
    """
    if fraccion is None:
        return None
    return (Decimal(str(fraccion)) * _CIEN).quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)


def iva_efectivo_compra(base: Decimal | None, cuota: Decimal | None) -> Decimal | None:
    """H13 de la obra (N15, R41): 100 × cuota / base a dos decimales (mitad arriba).

    `base` y `cuota` son las sumas de las líneas de factura de compra de la obra
    en 12 meses (los abonos restan). Sin base o bajo `UMBRAL_BASE_H13`, `None`:
    la obra va con el DEFECTO de la empresa. Cuota vacía es 0.
    """
    if base is None or base < UMBRAL_BASE_H13:
        return None
    return (_CIEN * (cuota or _CERO) / base).quantize(_CENTIMO, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# El IVA y la retención del contrato de una partida (F-150, R19, R20) y H12/H13
# ---------------------------------------------------------------------------

#: De dónde sale el IVA y la retención de una partida: su contrato o nada.
FUENTES_DATO_CONTRATO: tuple[str, ...] = ("CONTRATO", "SIN")
#: El motivo con que `08` publica la H12 leída de la ficha de la obra (R21).
MOTIVO_H12_FICHA = "Ficha de la obra (tipo de IVA)"

#: N15 (T32): base mínima (Σ `raw.dcfpro.tot`, EUR, 12 meses) para que la obra
#: tenga su propio H13; por debajo, el DEFECTO de la empresa (5,5).
UMBRAL_BASE_H13 = 500_000

#: El motivo de H13 SIGRID en `tesoreria.hipotesis_caja_obra` (lo copia `08`).
MOTIVO_H13_COMPRAS = "Compras de la obra en 12 meses (cuota de IVA entre base)"


def importe_por_porcentaje(base: Decimal, porcentaje: Decimal | None) -> Decimal | None:
    """`ROUND(base x porcentaje / 100, 2)` (R20); sin porcentaje, `None`."""
    if porcentaje is None:
        return None
    return _redondear(base * porcentaje / _CIEN)


# ---------------------------------------------------------------------------
# El mecanismo de la retención (F-175, R9; referencia 06 §3.1)
# ---------------------------------------------------------------------------

#: Los dos mecanismos con que el cliente nos retiene. `EFECTO`: la retención
#: genera su propio efecto de cobro por cada factura (Sigrid lo pone a los
#: `dias_retencion` de la forma de cobro: 365 días en 45 de 45). `DESCUENTO`:
#: se resta de la base facturada, no genera efecto y se cobra con UNA factura
#: final por el total retenido.
MECANISMOS_RETENCION: tuple[str, ...] = ("EFECTO", "DESCUENTO")
#: Las clases del recargo de Sigrid (`raw.rec.cla`, `raw.dvfrec.reccla`) que
#: retienen con efecto: 4 y 5 (`RET5`, «sobre base imponible»).
CLASES_EFECTO: tuple[int, ...] = (4, 5)
#: La clase que retiene descontando de la base: 1 (`RETESP`, «sin IVA»).
CLASE_DESCUENTO = 1


def mecanismo_retencion(clase: int | None) -> str | None:
    """`EFECTO` para las clases 4 y 5, `DESCUENTO` para la 1 y `None` para otra (R9).

    Es el oráculo de `tesoreria.fn_mecanismo_retencion` (mismo `CASE`). Una
    clase que no es de las tres no se adivina: la retención va con H11 (D4).
    """
    if clase in CLASES_EFECTO:
        return "EFECTO"
    if clase == CLASE_DESCUENTO:
        return "DESCUENTO"
    return None


# ---------------------------------------------------------------------------
# El hueco de facturación de H26 (F-150, R22, N6; F-175, R6)
# ---------------------------------------------------------------------------


def hueco_facturacion(
    real: Decimal | None,
    facturado: Decimal | None,
    retencion_descuento: Decimal | None = None,
) -> tuple[Decimal, Decimal]:
    """`(pendiente_facturar, facturado_por_delante)` de una OBRA, al céntimo (R6).

    `real` es la venta real a origen, ya en PEC (sin coeficiente, F-175).
    Se compara con lo facturado COMPARABLE, `c = facturado +
    retencion_descuento`: la base facturada de `RETESP` ya viene descontada y
    lo retenido no es hueco (se cobra con la factura final). `(máx(0, real -
    c), máx(0, c - real))`: nunca los dos positivos. Lo facturado por delante
    no se cobra: no resta a nada. `None` cuenta 0.
    """
    comparable = (facturado or _CERO) + (retencion_descuento or _CERO)
    diferencia = (real or _CERO) - comparable
    return _redondear(max(_CERO, diferencia)), _redondear(max(_CERO, -diferencia))


# ---------------------------------------------------------------------------
# Los albaranes pendientes de facturar, NETOS por proveedor (F-150, R33, N11)
# ---------------------------------------------------------------------------

#: Las series de albarán con pendiente de facturar: `AC` (ALBARAN) y `PROF`
#: (PROFORMA), las de `compras.fn_tipo_documento` que suma la vista de compras.
SERIES_ALBARAN_PENDIENTE: tuple[str, ...] = ("AC", "PROF")
#: Una línea con `|tot|` o `|pendiente|` por encima no es un importe: es el error
#: de tecleo de `R-ALBARAN-ABSURDO` (68,7 billones en dos líneas de 2021).
UMBRAL_IMPORTE_ABSURDO = 1e8


def neto_fifo(importes: Sequence[Decimal | None]) -> list[Decimal]:
    """El resto de cada línea pendiente de un (obra, proveedor), FIFO (R33, N11).

    `importes` son los pendientes de facturar de las líneas de UN proveedor en
    UNA obra, en orden (fecha, línea). Una línea negativa está SOBREFACTURADA:
    `N` = Σ |negativos| ya está pagado en otras facturas y compensa las
    positivas empezando por la MÁS ANTIGUA. A cada positiva `p` se le resta
    `min(p, máx(0, N - Σ positivas anteriores))`; negativas, ceros y `None`
    dan 0. Así ningún resto es < 0 ni > su línea, y Σ restos = máx(0, Σ
    importes): el residuo sobrefacturado no es caja. Es la ventana de
    `09_albaranes_pendientes.sql`, que lleva la misma fórmula.
    """
    a_compensar = sum((-x for x in importes if x is not None and x < 0), _CERO)
    restos: list[Decimal] = []
    acumulado = _CERO
    for x in importes:
        if x is None or x <= 0:
            restos.append(_CERO)
            continue
        compensado = min(x, max(_CERO, a_compensar - acumulado))
        restos.append(x - compensado)
        acumulado += x
    return restos


def neto_fifo_por_clase(lineas: Sequence[tuple[str, Decimal | None]]) -> list[Decimal]:
    """`neto_fifo` dentro de CADA clase de albarán (F-177, R14, D4-a).

    `lineas` son las de UN proveedor en UNA obra, en orden (fecha, línea), cada
    una con su clase (`clase_albaran.CLASES`) y su pendiente. Cada clase compensa
    solo con la suya: las anulaciones de una previsión no pagan albaranes reales,
    así que el resto de una línea `NORMAL` no depende de ninguna `PREVISION` ni
    `REIMPUTACION`. Las `REIMPUTACION` no son pendiente ni caja: dan 0 siempre.
    Devuelve los restos en la posición original de cada línea. Es el espejo de
    la partición por (obra, proveedor, clase) de `09_albaranes_pendientes.sql`.
    """
    posiciones: dict[str, list[int]] = {clase: [] for clase in CLASES_ALBARAN}
    for i, (clase, _) in enumerate(lineas):
        if clase not in posiciones:
            raise ValueError(f"clase de albarán desconocida: {clase!r}")
        posiciones[clase].append(i)
    restos = [_CERO] * len(lineas)
    for clase, suyas in posiciones.items():
        if clase == _CLASE_REIMPUTACION:
            continue
        for i, resto in zip(suyas, neto_fifo([lineas[i][1] for i in suyas]), strict=True):
            restos[i] = resto
    return restos


# ---------------------------------------------------------------------------
# El personal del devengo de COSTE (F-150, R44, N16)
# ---------------------------------------------------------------------------

#: De dónde sale la cuota de personal de una partida de COSTE: sus PARTES
#: (`raw.hmores` de recursos PERSONA internos), ninguno (`SIN_PARTES`) o el
#: coste proporcional (`CP`, estructura: fuera de la caja de la obra, cuota 0).
FUENTES_PERSONAL: tuple[str, ...] = ("PARTES", "SIN_PARTES", "CP")


def cuota_personal(personal: Decimal | None, real: Decimal | None) -> Decimal:
    """La parte de PERSONAL de una partida de COSTE, a 6 decimales (R44, N16).

    `min(1, ROUND(personal / real, 6))` si los dos son > 0: el coste de los
    partes hasta el cierre entre lo real a origen de la partida (el exceso,
    partes editados tras el cierre, no pasa de 1). Si no, 0: una partida sin
    partes o sin real no tiene cuota (se dice, no se adivina).
    """
    if personal is None or real is None or personal <= 0 or real <= 0:
        return _CERO
    return min(Decimal(1), (personal / real).quantize(_SEIS_DECIMALES, rounding=ROUND_HALF_UP))


def fuente_personal(categoria: str | None, personal: Decimal | None) -> str:
    """`CP` si la partida es de coste proporcional; `PARTES` si tiene partes
    (personal > 0); si no, `SIN_PARTES` (R45)."""
    if categoria == "CP":
        return "CP"
    if personal is not None and personal > 0:
        return "PARTES"
    return "SIN_PARTES"


def pendiente_personal(pendiente: Decimal, cuota: Decimal) -> Decimal:
    """`ROUND(pendiente x cuota, 2)` (R45): lo que se paga el último día del
    mes de su devengo."""
    return _redondear(pendiente * cuota)


# ---------------------------------------------------------------------------
# El personal en DOS tramos: neto en el mes, IRPF + SS en el siguiente
# (F-150, R53-R55, N18)
# ---------------------------------------------------------------------------

#: Las cuentas de la nómina (nivel 5, mismos códigos en todas las empresas que
#: las tienen): el NETO a pagar, el IRPF del trabajo (modelo 111) y la
#: Seguridad Social (cuota obrera + patronal). Se suman sus ABONOS NORMAL.
CUENTAS_NOMINA: dict[str, str] = {"NETO": "4652000000", "IRPF": "4751000000", "SS": "4760000000"}

#: La ventana de la cuota: 12 meses que acaban en el último mes con nómina.
MESES_VENTANA_NOMINA = 12

#: Ese último mes ha de estar entre build - 3 y build - 1; si no, no hay nómina reciente.
MESES_MAX_SIN_NOMINA = 3

#: Con menos personas con partes en la ventana, la cuota delataría el IRPF de alguien.
MIN_PERSONAS_REPARTO = 10

FUENTES_REPARTO_PERSONAL: tuple[str, ...] = ("CONTABILIDAD", "CONTABILIDAD_PARCIAL", "DEFECTO")

MOTIVOS_REPARTO_PERSONAL: tuple[str, ...] = (
    "SIN_NOMINA_RECIENTE", "POCAS_PERSONAS", "CUOTA_FUERA_DE_RANGO")


def cuota_irpf_ss(
    neto: Decimal | None, irpf: Decimal | None, ss: Decimal | None
) -> Decimal | None:
    """La parte de la nómina que se paga el mes SIGUIENTE (R53).

    `ROUND((irpf + ss) / (neto + irpf + ss), 6)` si `neto` > 0 y el resultado
    está en [0, 1]; si no (o falta un dato, o el denominador es 0), `None`: el
    llamador va al defecto.
    """
    if neto is None or irpf is None or ss is None or neto <= 0:
        return None
    total = neto + irpf + ss
    if total == 0:
        return None
    cuota = ((irpf + ss) / total).quantize(_SEIS_DECIMALES, rounding=ROUND_HALF_UP)
    if cuota < 0 or cuota > 1:
        return None
    return cuota


def reparto_pago_personal(
    meses_con_nomina: int,
    personas_con_partes: int,
    neto: Decimal | None,
    irpf: Decimal | None,
    ss: Decimal | None,
) -> tuple[Decimal, str, str | None]:
    """(`cuota_irpf_ss`, `fuente`, `motivo`) de una empresa (R54).

    `meses_con_nomina` son los meses de la ventana con abono en la cuenta del
    NETO (0 si no hay ventana: ningún abono en los `MESES_MAX_SIN_NOMINA` meses
    anteriores al del build). DEFECTO (cuota 0: todo a fin del mes de devengo,
    la regla de N16), por este orden: `SIN_NOMINA_RECIENTE`, `POCAS_PERSONAS`
    (< `MIN_PERSONAS_REPARTO`) o `CUOTA_FUERA_DE_RANGO` (R53 da `None`). Si no,
    `CONTABILIDAD` con los 12 meses y `CONTABILIDAD_PARCIAL` con 1-11, sin motivo.
    """
    if meses_con_nomina <= 0:
        return _CERO, "DEFECTO", "SIN_NOMINA_RECIENTE"
    if personas_con_partes < MIN_PERSONAS_REPARTO:
        return _CERO, "DEFECTO", "POCAS_PERSONAS"
    cuota = cuota_irpf_ss(neto, irpf, ss)
    if cuota is None:
        return _CERO, "DEFECTO", "CUOTA_FUERA_DE_RANGO"
    if meses_con_nomina >= MESES_VENTANA_NOMINA:
        return cuota, "CONTABILIDAD", None
    return cuota, "CONTABILIDAD_PARCIAL", None


def partir_personal(importe: Decimal, cuota: Decimal) -> tuple[Decimal, Decimal]:
    """(`neto`, `irpf_ss`) de un importe de personal (R55).

    `irpf_ss = ROUND(importe x cuota, 2)` y `neto = importe - irpf_ss`: la suma
    es el importe EXACTO, también con importe 0 o negativo.
    """
    irpf_ss = _redondear(importe * cuota)
    return importe - irpf_ss, irpf_ss


# ---------------------------------------------------------------------------
# El coste pendiente repartido por CONTRATO de compra (F-150, R48, N17)
# ---------------------------------------------------------------------------


def fracciones_contrato(
    pendiente: Decimal | None, pendientes_servir: Mapping[int, Decimal | None]
) -> dict[int, Decimal]:
    """La parte del pendiente de una partida que va por cada contrato (R48, N17).

    `pendiente` es el devengo de COSTE de la partida sin personal (ni CP);
    `pendientes_servir`, lo contratado y aún no servido de cada contrato de
    compra con esa partida (por (contrato, partida), suelo 0). Solo cuentan
    los contratos con pendiente de servir > 0: `S` = su suma. Lo ENLAZADO es
    `min(pendiente, S)` (lo contratado de más no es devengo; lo devengado de
    más no tiene contrato) y la fracción de cada contrato `c` es `enlazado /
    pendiente x ps_c / S`, sin redondear (Σ fracciones ≤ 1). Sin pendiente
    > 0 o sin `S` > 0, `{}`: todo va sin contrato (H02).
    """
    if pendiente is None or pendiente <= 0:
        return {}
    vivos = {c: ps for c, ps in pendientes_servir.items() if ps is not None and ps > 0}
    total = sum(vivos.values(), _CERO)
    if total <= 0:
        return {}
    enlazado = min(pendiente, total)
    return {c: enlazado / pendiente * ps / total for c, ps in vivos.items()}


def repartir_por_contratos(
    importe: Decimal, fracciones: Mapping[int, Decimal]
) -> dict[int | None, Decimal]:
    """Reparte un importe (una partida en un mes) entre sus contratos (R48).

    Al céntimo y por ACUMULADO en orden de contrato: el contrato `c` recibe
    `ROUND(importe x Σ f hasta c, 2) - ROUND(importe x Σ f hasta el anterior,
    2)`, y la clave `None` (sin contrato) el resto, `importe - ROUND(importe x
    Σ f, 2)`. Así, con `importe` ≥ 0, ningún trozo es negativo, el resto es ≥ 0
    (0 si Σ f = 1) y la suma es el importe EXACTO; el `ROUND` contrato a
    contrato podría pasarse en céntimos y dejar un resto negativo.

    Solo se reparte un importe > 0 (design §5.11 paso 3): un mes negativo o
    cero del plan va ENTERO sin contrato; repartido, daría trozos negativos a
    cada contrato (la guarda R50 tumbaría la noche).
    """
    if importe <= 0:
        return {None: importe}
    reparto: dict[int | None, Decimal] = {}
    acumulada = _CERO
    anterior = _CERO
    for contrato in sorted(fracciones):
        acumulada += fracciones[contrato]
        hasta_aqui = _redondear(importe * acumulada)
        reparto[contrato] = hasta_aqui - anterior
        anterior = hasta_aqui
    reparto[None] = importe - anterior
    return reparto


# ---------------------------------------------------------------------------
# Lo que no se publica (R16)
# ---------------------------------------------------------------------------

#: El nombre de una columna de CAJA: una fecha, un mes o un importe que saldría
#: de APLICAR un plazo, una retención o un IVA a un devengo. Ninguna tabla de
#: F-140 la tiene (`tests/test_f140_sql.py`).
PATRON_COLUMNA_DE_CAJA = r"caja|flujo|previst|fecha_pago|fecha_cobro|con_iva"


def es_columna_de_caja(nombre: str) -> bool:
    """True si el nombre casa con `PATRON_COLUMNA_DE_CAJA`, sin distinguir mayúsculas."""
    return re.search(PATRON_COLUMNA_DE_CAJA, nombre, flags=re.IGNORECASE) is not None


# ---------------------------------------------------------------------------
# Las hipótesis de conversión (R1-R3, R5; D13, D14, D17, D18)
# ---------------------------------------------------------------------------

#: Las unidades de un valor de hipótesis (lista cerrada, R2).
#: `PERFIL_MESES` (F-150, R25) reparte un importe ENTERO en varios meses.
UNIDADES: tuple[str, ...] = (
    "DIAS", "MESES", "PORCENTAJE", "BOOLEANO", "OPCION", "MAPA_DIAS", "PERFIL_MESES",
)
#: Los pasos de la receta de la caja (F-150, R1, D7), en su orden: la IA pasa
#: el devengo a caja SIEMPRE así, y cada hipótesis dice en cuál se aplica.
PASOS_RECETA: tuple[str, ...] = (
    "SALDO", "DEVENGO", "DOCUMENTO", "COEFICIENTES", "PLAZO", "RETENCION", "IVA", "CARTERA",
)
#: El mes más lejano de un perfil (R25): diez años desde el hecho.
MAX_MESES_PERFIL = 120
#: El NIVEL de un valor declarado (`R-CAJA-HIPOTESIS`): el del catálogo, el de
#: la obra (personalizado o leído de Sigrid) o el que da el usuario en vivo.
NIVELES: tuple[str, ...] = ("DEFECTO", "OBRA", "USUARIO")
#: De dónde sale un valor publicado en `tesoreria.hipotesis_caja_obra`.
FUENTES: tuple[str, ...] = ("DEFECTO", "SIGRID", "MANUAL")
#: La precedencia de `resolver_hipotesis` y del `CASE` de `08` (R5).
ORDEN_FUENTES: tuple[str, ...] = ("MANUAL", "SIGRID", "DEFECTO")
#: A qué flujo afecta una hipótesis.
SENTIDOS: tuple[str, ...] = ("PAGO", "COBRO", "AMBOS")
#: El código de una hipótesis: `H` y dos cifras.
REGEX_CODIGO_HIPOTESIS = r"^H[0-9]{2}$"
#: La clave de obra del YAML: `empresa-codigo` (`R-CODIGO-POR-EMPRESA`).
REGEX_CLAVE_OBRA = r"^[0-9]+-\S.*$"
#: Las hipótesis que `08` resuelve como SIGRID: H09-H11 de los contratos con
#: el cliente (D18-A) y, desde F-150 (N2), H12 de la ficha de la obra.
CODIGOS_SIGRID: tuple[str, ...] = ("H09", "H10", "H11", "H12", "H13")

_CAMPOS_OBLIGATORIOS = (
    "codigo", "sentido", "descripcion", "unidad", "valor_defecto",
    "fuente_defecto", "ingrediente", "validado", "admite_obra", "paso_receta",
)
_CAMPOS_OPCIONALES = ("opciones", "fecha_validacion")
_CAMPOS_OBRA = ("clave_obra", "codigo", "valor", "motivo", "fecha")


@dataclass(frozen=True, slots=True)
class Hipotesis:
    """Una hipótesis del catálogo, ya validada (R1)."""

    codigo: str
    sentido: str
    descripcion: str
    unidad: str
    valor_defecto: Any
    fuente_defecto: str
    ingrediente: str | None
    validado: bool
    admite_obra: bool
    opciones: tuple[str, ...] = ()
    fecha_validacion: date | None = None
    #: F-150 (R1): al final y con defecto, para no romper a quien ya la construye.
    paso_receta: str = ""


def _es_entero(valor: Any) -> bool:
    """Entero de verdad: `True` no es un número de días."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def _es_numero(valor: Any) -> bool:
    return isinstance(valor, (int, float, Decimal)) and not isinstance(valor, bool)


def _es_texto(valor: Any) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def _es_fecha(valor: Any) -> bool:
    """Una fecha sin hora: YAML lee `2026-10-25` como `date`."""
    return isinstance(valor, date) and not isinstance(valor, datetime)


#: Los decimales que admite un porcentaje de perfil: céntimos de punto.
_DECIMALES_PERFIL = 2
_CIEN = Decimal(100)


def _errores_de_par(n: int, par: Any, meses_anterior: int | None) -> tuple[list[str], int | None]:
    """Los errores del par `n` de un perfil y los meses que deja como «anterior»."""
    meses, porcentaje = par
    errores: list[str] = []
    if not (_es_entero(meses) and 0 <= meses <= MAX_MESES_PERFIL):
        errores.append(f"PERFIL_MESES, par {n}: meses {meses!r} no es un entero de 0 a "
                       f"{MAX_MESES_PERFIL}")
    elif meses_anterior is not None and meses <= meses_anterior:
        errores.append(f"PERFIL_MESES, par {n}: meses {meses} no es mayor que el del par "
                       "anterior (creciente estricto)")
    else:
        meses_anterior = meses
    if not (_es_numero(porcentaje) and 0 < porcentaje <= 100):
        errores.append(f"PERFIL_MESES, par {n}: porcentaje {porcentaje!r} no es > 0 y <= 100")
    elif Decimal(str(porcentaje)).as_tuple().exponent < -_DECIMALES_PERFIL:
        errores.append(f"PERFIL_MESES, par {n}: porcentaje {porcentaje!r} tiene mas de "
                       f"{_DECIMALES_PERFIL} decimales")
    return errores, meses_anterior


def _errores_de_perfil(valor: Any) -> list[str]:
    """Un error por cada fallo de un `PERFIL_MESES` (R25); vacía si vale.

    Lista no vacía de pares `[meses, porcentaje]` (lista o tupla de dos):
    `meses` entero de 0 a `MAX_MESES_PERFIL` y estrictamente creciente,
    `porcentaje` > 0 y <= 100 con dos decimales como mucho, y la suma
    exactamente 100 en `Decimal` (en float, 0.1 + 0.2 no es 0.3). La suma
    solo se juzga si todos los pares son pares con porcentaje numérico.
    """
    if not (isinstance(valor, (list, tuple)) and valor):
        return [f"valor {valor!r} no es un PERFIL_MESES: una lista no vacia de pares "
                "[meses, porcentaje]"]
    errores: list[str] = []
    suma: Decimal | None = Decimal(0)
    meses_anterior: int | None = None
    for n, par in enumerate(valor, start=1):
        if not (isinstance(par, (list, tuple)) and len(par) == 2):
            errores.append(f"PERFIL_MESES, par {n} {par!r}: no es un par [meses, porcentaje]")
            suma = None
            continue
        errores_par, meses_anterior = _errores_de_par(n, par, meses_anterior)
        errores.extend(errores_par)
        # `par[1] == par[1]` es la guarda contra NaN (NaN != NaN): un NaN no se suma.
        if suma is not None and _es_numero(par[1]) and par[1] == par[1]:
            suma += Decimal(str(par[1]))
        else:
            suma = None
    if suma is not None and suma != _CIEN:
        errores.append(f"PERFIL_MESES: los porcentajes suman {suma.normalize():f}, no 100")
    return errores


def _errores_de_valor(valor: Any, unidad: str, opciones: Sequence[str]) -> list[str]:
    """Todos los errores de `valor` para `unidad`: el perfil da uno por fallo."""
    if unidad == "PERFIL_MESES":
        return _errores_de_perfil(valor)
    error = _error_de_valor(valor, unidad, opciones)
    return [error] if error else []


def _error_de_valor(valor: Any, unidad: str, opciones: Sequence[str]) -> str | None:
    """Por qué `valor` no vale para `unidad`, o `None` si vale (salvo el perfil)."""
    if unidad in ("DIAS", "MESES"):
        if not (_es_entero(valor) and valor >= 0):
            return f"valor {valor!r} no es un entero >= 0 de {unidad}"
    elif unidad == "PORCENTAJE":
        if not (_es_numero(valor) and 0 <= valor <= 100):
            return f"valor {valor!r} no es un PORCENTAJE entre 0 y 100"
    elif unidad == "BOOLEANO":
        if not isinstance(valor, bool):
            return f"valor {valor!r} no es BOOLEANO (true o false)"
    elif unidad == "OPCION":
        if not (isinstance(valor, str) and valor in opciones):
            return f"valor {valor!r} no es una de las opciones {list(opciones)}"
    elif unidad == "MAPA_DIAS":
        if not (isinstance(valor, dict) and valor):
            return f"valor {valor!r} no es un MAPA_DIAS no vacio"
        for clave, dias in valor.items():
            if not (_es_texto(clave) and _es_entero(dias) and dias >= 0):
                return f"valor {valor!r}: {clave!r} -> {dias!r} no es texto -> entero >= 0"
    return None


def _errores_de_opciones(fila: dict, unidad: Any) -> list[str]:
    opciones = fila.get("opciones")
    if unidad != "OPCION":
        return [] if opciones is None else ["opciones solo vale para la unidad OPCION"]
    if not isinstance(opciones, list) or not opciones:
        return ["la unidad OPCION exige opciones: una lista no vacia"]
    if not all(_es_texto(o) for o in opciones):
        return ["opciones tiene un elemento que no es texto"]
    if len(set(opciones)) != len(opciones):
        return ["opciones tiene elementos repetidos"]
    return []


def _errores_de_fila(fila: dict) -> list[str]:
    """Los errores de UNA hipótesis, sin el prefijo de su código."""
    errores: list[str] = []
    for campo in _CAMPOS_OBLIGATORIOS:
        if campo not in fila:
            errores.append(f"falta el campo {campo}")
    for campo in fila:
        if campo not in _CAMPOS_OBLIGATORIOS and campo not in _CAMPOS_OPCIONALES:
            errores.append(f"campo desconocido {campo}")
    codigo = fila.get("codigo")
    if "codigo" in fila and not (
        isinstance(codigo, str) and re.search(REGEX_CODIGO_HIPOTESIS, codigo)
    ):
        errores.append(f"codigo {codigo!r} no casa con {REGEX_CODIGO_HIPOTESIS}")
    if "sentido" in fila and fila["sentido"] not in SENTIDOS:
        errores.append(f"sentido {fila['sentido']!r} fuera de {list(SENTIDOS)}")
    if "paso_receta" in fila and fila["paso_receta"] not in PASOS_RECETA:
        errores.append(f"paso_receta {fila['paso_receta']!r} fuera de {list(PASOS_RECETA)}")
    unidad = fila.get("unidad")
    unidad_valida = unidad in UNIDADES
    if "unidad" in fila and not unidad_valida:
        errores.append(f"unidad {unidad!r} fuera de {list(UNIDADES)}")
    errores_opciones = _errores_de_opciones(fila, unidad)
    errores.extend(errores_opciones)
    if unidad_valida and "valor_defecto" in fila and not errores_opciones:
        errores.extend(
            _errores_de_valor(fila["valor_defecto"], unidad, fila.get("opciones") or ())
        )
    for campo in ("descripcion", "fuente_defecto"):
        if campo in fila and not _es_texto(fila[campo]):
            errores.append(f"{campo} tiene que ser un texto no vacio")
    ingrediente = fila.get("ingrediente")
    if ingrediente is not None and not _es_texto(ingrediente):
        errores.append("ingrediente tiene que ser un texto no vacio o null")
    for campo in ("validado", "admite_obra"):
        if campo in fila and not isinstance(fila[campo], bool):
            errores.append(f"{campo} tiene que ser true o false")
    fecha = fila.get("fecha_validacion")
    if fila.get("validado") is True and not _es_fecha(fecha):
        errores.append("validado: true exige fecha_validacion (AAAA-MM-DD)")
    if fila.get("validado") is not True and fecha is not None:
        errores.append("fecha_validacion solo vale con validado: true")
    return errores


def validar_catalogo(filas: Sequence[Any]) -> list[str]:
    """Todos los errores del catálogo (R2); la lista vacía es un catálogo válido.

    Junta los errores de todas las filas, no solo el primero: quien corrige el
    YAML ve la lista entera. Cada error lleva el código de su hipótesis (o el
    número de fila si el código no se puede leer).
    """
    if not filas:
        return ["el catalogo de hipotesis esta vacio"]
    errores: list[str] = []
    vistos: set[str] = set()
    for n, fila in enumerate(filas, start=1):
        if not isinstance(fila, dict):
            errores.append(f"fila {n}: no es un mapa de campos")
            continue
        codigo = fila.get("codigo")
        etiqueta = codigo if isinstance(codigo, str) and codigo else f"fila {n}"
        errores.extend(f"{etiqueta}: {e}" for e in _errores_de_fila(fila))
        if isinstance(codigo, str) and codigo:
            if codigo in vistos:
                errores.append(f"{etiqueta}: codigo repetido")
            vistos.add(codigo)
    return errores


def construir_catalogo(filas: Sequence[Any]) -> tuple[Hipotesis, ...]:
    """Las hipótesis del catálogo, en su orden; `ValueError` con TODOS los errores."""
    errores = validar_catalogo(filas)
    if errores:
        raise ValueError("catalogo de hipotesis no valido: " + "; ".join(errores))
    return tuple(
        Hipotesis(
            codigo=f["codigo"],
            sentido=f["sentido"],
            descripcion=f["descripcion"],
            unidad=f["unidad"],
            valor_defecto=copy.deepcopy(f["valor_defecto"]),
            fuente_defecto=f["fuente_defecto"],
            ingrediente=f["ingrediente"],
            validado=f["validado"],
            admite_obra=f["admite_obra"],
            opciones=tuple(f.get("opciones") or ()),
            fecha_validacion=f.get("fecha_validacion"),
            paso_receta=f["paso_receta"],
        )
        for f in filas
    )


def _errores_de_obra(fila: dict, catalogo: Mapping[str, Hipotesis]) -> list[str]:
    errores: list[str] = []
    for campo in _CAMPOS_OBRA:
        if campo not in fila:
            errores.append(f"falta el campo {campo}")
    for campo in fila:
        if campo not in _CAMPOS_OBRA:
            errores.append(f"campo desconocido {campo}")
    clave = fila.get("clave_obra")
    if "clave_obra" in fila and not (
        isinstance(clave, str) and re.search(REGEX_CLAVE_OBRA, clave)
    ):
        errores.append(f"clave_obra {clave!r} no es empresa-codigo (1-0704)")
    codigo = fila.get("codigo")
    hipotesis = catalogo.get(codigo) if isinstance(codigo, str) else None
    if "codigo" in fila and hipotesis is None:
        errores.append(f"codigo {codigo!r} no existe en el catalogo")
    elif hipotesis is not None and not hipotesis.admite_obra:
        errores.append(f"{codigo} no admite valor por obra (admite_obra: false)")
    elif hipotesis is not None and "valor" in fila:
        errores.extend(_errores_de_valor(fila["valor"], hipotesis.unidad, hipotesis.opciones))
    if "motivo" in fila and not _es_texto(fila["motivo"]):
        errores.append("motivo tiene que ser un texto no vacio")
    if "fecha" in fila and not _es_fecha(fila["fecha"]):
        errores.append(f"fecha {fila['fecha']!r} no es una fecha (AAAA-MM-DD)")
    return errores


def validar_valores_obra(
    filas: Sequence[Any], catalogo: Mapping[str, Hipotesis]
) -> list[str]:
    """Todos los errores de la sección `obras` del YAML (R3); vacía = válida.

    El código tiene que existir en el catálogo y admitir valor por obra, y el
    valor casar con SU unidad. Que la obra exista lo comprueba la guarda de
    `08_hipotesis_caja_obra.sql`: el dominio no conoce las obras.
    """
    errores: list[str] = []
    vistos: set[tuple[str, str]] = set()
    for n, fila in enumerate(filas, start=1):
        if not isinstance(fila, dict):
            errores.append(f"obras, fila {n}: no es un mapa de campos")
            continue
        etiqueta = f"obras, fila {n} ({fila.get('clave_obra')!r}, {fila.get('codigo')!r})"
        errores.extend(f"{etiqueta}: {e}" for e in _errores_de_obra(fila, catalogo))
        par = (fila.get("clave_obra"), fila.get("codigo"))
        if all(isinstance(x, str) for x in par):
            if par in vistos:
                errores.append(f"{etiqueta}: valor repetido para la misma obra e hipotesis")
            vistos.add(par)
    return errores


def resolver_hipotesis(defecto: Any, sigrid: Any, manual: Any) -> tuple[Any, str, str]:
    """`(valor, nivel, fuente)` de una hipótesis en una obra (R5).

    MANUAL (la sección `obras` del YAML) gana a SIGRID (leído de los contratos
    con el cliente, solo si es único, D18) y SIGRID al DEFECTO del catálogo.
    `None` es «no hay»; un 0 o un `False` son valores.
    """
    if manual is not None:
        return manual, "OBRA", "MANUAL"
    if sigrid is not None:
        return sigrid, "OBRA", "SIGRID"
    return defecto, "DEFECTO", "DEFECTO"
