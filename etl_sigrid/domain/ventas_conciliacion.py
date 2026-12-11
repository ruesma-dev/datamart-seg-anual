# etl_sigrid/domain/ventas_conciliacion.py
"""
F-169 · El oráculo de los cobros agrupados y de la conciliación de la retención
de cliente.

Capa `domain`: puro, sin red ni base. El SQL que corre cada noche es
`sql/ventas/04b_cobro_agrupado.sql` (el reparto de R3-R8) y
`sql/ventas/06d_conciliacion_retencion.sql` (las partidas de R14-R21); la
sandbox `tests/test_f169_sandbox.py` comprueba que dan lo mismo que esto (R23),
y la campaña de mutación de F-169 apunta aquí.

EL REPARTO DE UN AGRUPADO (R4-R6). `dbo.cypcyp` dice de qué efectos (`oriide`)
sale cada efecto (`deside`): `tip` 0 es una agrupación (un `AGR` de varios
originales) y cualquier otro `tip` una división (un `DIV`, hijo de UN padre).
Se recorre hacia atrás hasta los efectos sin padre (las hojas): en una
agrupación cada original pesa su importe sobre la suma de los originales (si
suman 0, partes iguales); en una división el hijo hereda la composición de su
padre; en cadena, los pesos se multiplican. Una hoja con factura de venta da su
factura; sin documento, `ORIGINAL_SIN_DOCUMENTO`; con otro documento,
`OTRO_DOCUMENTO`; y el efecto sin padres, `SIN_ORIGEN`.

LAS PARTIDAS DE UNA CUENTA (R15-R21). La diferencia de una cuenta de retención
de cliente (saldo contable menos efectos vivos) se reparte en partidas cuya
`aporta` = `importe_contable` - `importe_efectos`; el RESIDUO es lo que queda,
de modo que la suma es la diferencia al céntimo. Las categorías son una LECTURA
para Administración, no la verdad contable.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from etl_sigrid.domain.ventas import TIP_FACTURA_VENTA

#: Una cadena de `cypcyp` más larga es un dato roto (medido: 10 como mucho).
MAX_SALTOS = 20
#: `cypcyp.tip` de una agrupación; cualquier otro es una división.
TIP_AGRUPACION = 0

MOTIVOS_SIN_FACTURA = ("SIN_ORIGEN", "ORIGINAL_SIN_DOCUMENTO", "OTRO_DOCUMENTO")

CATEGORIAS = (
    "CUADRA",
    "RETESP_SIN_EFECTO",
    "FACTURA_FINAL_RETENCION",
    "FACTURA_SIN_RECARGO",
    "OTRA_RETENCION_SIN_EFECTO",
    "COBRO_DESCUADRADO",
    "COBRO_OTRA_CUENTA",
    "EFECTO_ANULADO",
    "EFECTO_SIN_ORIGEN",
    "EFECTO_SIN_ORIGEN_FACTURADO",
    "ASIENTO_SIN_DOCUMENTO",
    "SIN_EXPLICAR",
)
TIPOS_PARTIDA = ("FACTURA", "EFECTO", "COBRO", "ASIENTO", "RESIDUO")

#: Por debajo de un céntimo, cuadra.
TOLERANCIA = Decimal("0.01")
CENTIMO = Decimal("0.01")
CERO = Decimal("0")


class ErrorCadena(ValueError):  # noqa: N818 (el nombre lo fija design §5)
    """La cadena de `cypcyp` de un efecto está rota: ciclo, demasiado larga o
    una división con dos padres (R8). El SQL tumba el paso por lo mismo."""


# ===========================================================================
# R4-R6, R8 · el reparto de un efecto agrupado o dividido
# ===========================================================================


@dataclass(frozen=True, slots=True)
class Reparto:
    """La parte (`fraccion`) de un efecto que llega a una factura (o a un motivo)."""

    factura_id: int | None
    motivo_sin_factura: str | None
    fraccion: Decimal
    hoja_id: int
    profundidad: int


def _hojas(
    efecto_id: int,
    enlaces: Mapping[int, Sequence[tuple[int, int]]],
    importes: Mapping[int, Decimal],
) -> list[tuple[int, Decimal, int]]:
    """(hoja, peso, saltos) de cada hoja a la que llega `efecto_id` hacia atrás."""
    salida: list[tuple[int, Decimal, int]] = []
    pendientes: list[tuple[int, Decimal, tuple[int, ...]]] = [(efecto_id, Decimal(1), (efecto_id,))]
    while pendientes:
        nodo, peso, camino = pendientes.pop()
        padres = list(enlaces.get(nodo, ()))
        saltos = len(camino) - 1
        if not padres:
            salida.append((nodo, peso, saltos))
            continue
        if saltos + 1 > MAX_SALTOS:
            raise ErrorCadena(f"efecto {efecto_id}: la cadena pasa de {MAX_SALTOS} saltos")
        if any(tip != TIP_AGRUPACION for _, tip in padres):
            if len(padres) > 1:
                raise ErrorCadena(f"efecto {efecto_id}: una division con dos padres (en {nodo})")
            pesos = [Decimal(1)]
        else:
            valores = [importes.get(origen, CERO) for origen, _ in padres]
            total = sum(valores, CERO)
            pesos = ([Decimal(1) / len(padres)] * len(padres) if total == 0
                     else [v / total for v in valores])
        for (origen, _), parte in zip(padres, pesos, strict=True):
            if origen in camino:
                raise ErrorCadena(f"efecto {efecto_id}: la cadena tiene un ciclo (en {origen})")
            pendientes.append((origen, peso * parte, (*camino, origen)))
    return salida


def reparto_agrupado(
    efecto_id: int,
    enlaces: Mapping[int, Sequence[tuple[int, int]]],
    importes: Mapping[int, Decimal],
    documento: Mapping[int, tuple[int | None, int | None]],
) -> list[Reparto]:
    """El reparto de `efecto_id` entre las facturas de sus originales (R4-R6).

    `enlaces`: destino -> [(origen, tip)] de `cypcyp` (solo los de cobro);
    `importes`: efecto -> importe; `documento`: efecto -> (documento, `con.tip`
    del documento). Una fila por factura (o por motivo, con factura None): las
    fracciones de las hojas que dan lo mismo se suman, con la hoja menor y la
    profundidad mayor. Lanza `ErrorCadena` si la cadena está rota (R8).
    """
    acumulado: dict[tuple[int | None, str | None], list] = {}
    for hoja, peso, saltos in _hojas(efecto_id, enlaces, importes):
        doc, tip = documento.get(hoja, (None, None))
        if saltos == 0:
            clave: tuple[int | None, str | None] = (None, "SIN_ORIGEN")
        elif doc is None:
            clave = (None, "ORIGINAL_SIN_DOCUMENTO")
        elif tip == TIP_FACTURA_VENTA:
            clave = (doc, None)
        else:
            clave = (None, "OTRO_DOCUMENTO")
        if clave in acumulado:
            fila = acumulado[clave]
            fila[0] += peso
            fila[1] = min(fila[1], hoja)
            fila[2] = max(fila[2], saltos)
        else:
            acumulado[clave] = [peso, hoja, saltos]
    return [Reparto(factura, motivo, fila[0], fila[1], fila[2])
            for (factura, motivo), fila in sorted(
                acumulado.items(), key=lambda x: (x[0][0] is None, x[0][0] or 0, x[0][1] or ""))]


# ===========================================================================
# R16-R21 · las categorías
# ===========================================================================


def categoria_factura(contable: Decimal, efectos: Decimal, retesp: Decimal, recargo: Decimal) -> str:
    """Partida FACTURA (R16), en este orden: cuadra, RETESP, final, sin recargo, otra."""
    if abs(contable - efectos) < TOLERANCIA:
        return "CUADRA"
    if retesp != 0:
        return "RETESP_SIN_EFECTO"
    if recargo == 0 and contable < 0:
        return "FACTURA_FINAL_RETENCION"
    if recargo == 0 and contable > 0:
        return "FACTURA_SIN_RECARGO"
    return "OTRA_RETENCION_SIN_EFECTO"


def categoria_cobro(importe: Decimal, apuntes: Decimal) -> str:
    """Partida EFECTO LIQUIDADA (R17): el cobro (apuntes, negativos) frente al efecto."""
    return "CUADRA" if abs(importe + apuntes) < TOLERANCIA else "COBRO_DESCUADRADO"


def categoria_efecto_sin_origen(importe: Decimal, finales_de_la_cuenta: Collection[Decimal]) -> str:
    """Partida EFECTO sin origen (R19, D8): _FACTURADO si una factura final de la
    misma cuenta baja exactamente ese importe, al céntimo."""
    objetivo = importe.quantize(CENTIMO, ROUND_HALF_UP)
    if any(f.quantize(CENTIMO, ROUND_HALF_UP) == objetivo for f in finales_de_la_cuenta):
        return "EFECTO_SIN_ORIGEN_FACTURADO"
    return "EFECTO_SIN_ORIGEN"


def residuo(diferencia: Decimal, aportes: Iterable[Decimal]) -> Decimal:
    """Lo que ninguna partida explica (R21): la diferencia menos lo demás."""
    return diferencia - sum(aportes, CERO)


def prorrateo(total: Decimal, pesos: Sequence[Decimal]) -> list[Decimal]:
    """`total` repartido por `pesos`, al céntimo y sin perder nada (R17).

    Redondeo ACUMULADO: cada parte es el redondeo del acumulado menos el del
    anterior, así que suman `total`. Se multiplica antes de dividir; si los
    pesos suman 0, partes iguales. El medio céntimo, hacia fuera (como `ROUND`).
    """
    suma = sum(pesos, CERO)
    partes: list[Decimal] = []
    acumulado_peso, previo = CERO, CERO
    for i, peso in enumerate(pesos, start=1):
        acumulado_peso += peso
        acumulado = (total * i / len(pesos)) if suma == 0 else (total * acumulado_peso / suma)
        redondeado = acumulado.quantize(CENTIMO, ROUND_HALF_UP)
        partes.append(redondeado - previo)
        previo = redondeado
    return partes


# ===========================================================================
# R15-R21 · una cuenta entera
# ===========================================================================


@dataclass(frozen=True, slots=True)
class Apunte:
    """Un apunte ALTA, BAJA o SALDO_INICIAL de la cuenta (`apuntes_contables_cliente`)."""

    apunte_id: int
    asiento_id: int | None
    importe: Decimal
    origen: str  # FACTURA, COBRO, OTRO_DOCUMENTO, SIN_DOCUMENTO
    factura_id: int | None


@dataclass(frozen=True, slots=True)
class Efecto:
    """Un efecto CLIENTE de la cuenta (`retenciones.movimientos`) y su sitio en `cypcyp`."""

    efecto_id: int
    importe: Decimal
    estado: str  # VIVA, LIQUIDADA, BAJA
    factura_id: int | None  # su documento, si es una factura de venta
    con_documento: bool
    con_padre: bool  # es destino de alguna fila de `cypcyp`
    con_destino: bool  # es origen de alguna fila de `cypcyp`
    asientos: frozenset[int] = frozenset()  # los de sus cobros (`raw.rac`)


@dataclass(frozen=True, slots=True)
class Partida:
    tipo_partida: str
    factura_id: int | None
    efecto_id: int | None
    apunte_id: int | None
    importe_contable: Decimal
    importe_efectos: Decimal
    aporta: Decimal
    categoria: str


def _partidas_factura(
    apuntes: Sequence[Apunte],
    efectos: Sequence[Efecto],
    recargos: Mapping[int, tuple[Decimal, Decimal]],
) -> list[Partida]:
    contable: dict[int, Decimal] = defaultdict(lambda: CERO)
    originales: dict[int, Decimal] = defaultdict(lambda: CERO)
    for a in apuntes:
        if a.origen == "FACTURA" and a.factura_id is not None:
            contable[a.factura_id] += a.importe
    for e in efectos:
        if e.factura_id is not None and not e.con_padre:
            originales[e.factura_id] += e.importe
    salida = []
    for factura in sorted(set(contable) | set(originales)):
        retesp, recargo = recargos.get(factura, (CERO, CERO))
        c, o = contable[factura], originales[factura]
        salida.append(Partida("FACTURA", factura, None, None, c, o, c - o,
                              categoria_factura(c, o, retesp, recargo)))
    return salida


def _cobros(apuntes: Sequence[Apunte], efectos: Sequence[Efecto]) -> tuple[dict[int, Decimal], list[Partida]]:
    """Lo cobrado de cada efecto LIQUIDADA y las partidas COBRO_OTRA_CUENTA."""
    por_asiento: dict[int, list[Apunte]] = defaultdict(list)
    for a in apuntes:
        if a.origen == "COBRO" and a.asiento_id is not None:
            por_asiento[a.asiento_id].append(a)
    cobrado: dict[int, Decimal] = defaultdict(lambda: CERO)
    ajenos = []
    for asiento in sorted(por_asiento):
        total = sum((a.importe for a in por_asiento[asiento]), CERO)
        de_la_cuenta = [e for e in efectos if asiento in e.asientos]
        if not de_la_cuenta:
            primero = min(a.apunte_id for a in por_asiento[asiento])
            ajenos.append(Partida("COBRO", None, None, primero, total, CERO, total, "COBRO_OTRA_CUENTA"))
            continue
        liquidados = sorted((e for e in de_la_cuenta if e.estado == "LIQUIDADA"), key=lambda e: e.efecto_id)
        for e, parte in zip(liquidados, prorrateo(total, [e.importe for e in liquidados]), strict=True):
            cobrado[e.efecto_id] += parte
    return cobrado, ajenos


def conciliar_cuenta(
    apuntes: Sequence[Apunte],
    efectos: Sequence[Efecto],
    recargos: Mapping[int, tuple[Decimal, Decimal]],
) -> list[Partida]:
    """Las partidas de una cuenta (R15-R21): suman su diferencia al céntimo.

    `recargos`: factura -> (su RETESP, su retención a ESTA cuenta).
    """
    facturas = _partidas_factura(apuntes, efectos, recargos)
    finales = [-p.importe_contable for p in facturas if p.categoria == "FACTURA_FINAL_RETENCION"]
    cobrado, ajenos = _cobros(apuntes, efectos)
    por_efecto = []
    for e in sorted(efectos, key=lambda x: x.efecto_id):
        if e.estado == "LIQUIDADA":
            c = cobrado.get(e.efecto_id, CERO)
            por_efecto.append(Partida("EFECTO", e.factura_id, e.efecto_id, None, c, -e.importe,
                                      c + e.importe, categoria_cobro(e.importe, c)))
        anulado = e.estado == "BAJA" and not e.con_destino
        if anulado and (e.factura_id is not None or e.con_padre):
            por_efecto.append(Partida("EFECTO", e.factura_id, e.efecto_id, None, CERO, -e.importe,
                                      e.importe, "EFECTO_ANULADO"))
        if not anulado and not e.con_documento and not e.con_padre:
            por_efecto.append(Partida("EFECTO", None, e.efecto_id, None, CERO, e.importe, -e.importe,
                                      categoria_efecto_sin_origen(e.importe, finales)))
    asientos = [Partida("ASIENTO", None, None, a.apunte_id, a.importe, CERO, a.importe,
                        "ASIENTO_SIN_DOCUMENTO")
                for a in apuntes if a.origen in ("SIN_DOCUMENTO", "OTRO_DOCUMENTO")]
    partidas = [*facturas, *por_efecto, *ajenos, *asientos]
    saldo = sum((a.importe for a in apuntes), CERO)
    viva = sum((e.importe for e in efectos if e.estado == "VIVA"), CERO)
    resto = residuo(saldo - viva, (p.aporta for p in partidas))
    if abs(resto) >= TOLERANCIA:
        contable = saldo - sum((p.importe_contable for p in partidas), CERO)
        partidas.append(Partida("RESIDUO", None, None, None, contable, contable - resto, resto,
                                "SIN_EXPLICAR"))
    return partidas
