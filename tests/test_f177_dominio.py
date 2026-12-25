# tests/test_f177_dominio.py
"""
F-177 · La clase del albarán (R1, R2) y el FIFO por clase (R14), en el dominio.

Una PREVISIÓN (la referencia del proveedor contiene `PREV`) es coste del cierre
que aún no tiene documento real; una REIMPUTACIÓN (contiene `IMPU`) mueve coste
entre obras o partidas. Ninguna de las dos es pendiente de facturar (glosario de
Control de Costes, términos 4, 26 y 34). La regla vive en
`etl_sigrid/domain/clase_albaran.py` y su espejo en SQL es
`stg.fn_clase_albaran` (`tests/test_f177_sql.py` ata los literales).

Las referencias de la tabla tienen la FORMA de las reales medidas el
2026-12-25 (`progress/spec_F-177.md` §1), con los dígitos inventados y sin
nombres de personas.

Las propiedades de `neto_fifo_por_clase` van con semilla fija y sin
`hypothesis`, que no está en el proyecto (patrón de `test_f118_invariante.py`).
"""

from __future__ import annotations

import random
from decimal import Decimal

import pytest

from etl_sigrid.domain import clase_albaran as cla
from etl_sigrid.domain.clase_albaran import clase_albaran
from etl_sigrid.domain.proyeccion_caja import neto_fifo, neto_fifo_por_clase

D = Decimal
N, P, R = "NORMAL", "PREVISION", "REIMPUTACION"


# ===========================================================================
# R1 · las constantes y la clase de cada referencia
# ===========================================================================


def test_f177_r1_las_constantes_del_dominio() -> None:
    assert cla.MARCA_REIMPUTACION == "IMPU"
    assert cla.MARCA_PREVISION == "PREV"
    assert cla.CLASES == ("NORMAL", "PREVISION", "REIMPUTACION")
    assert cla.CLASE_PENDIENTE_FACTURAR == "NORMAL"
    assert cla.CLASE_PENDIENTE_FACTURAR in cla.CLASES


#: (referencia, clase). La forma de las reales; los números, inventados.
REFERENCIAS = [
    # previsiones: la marca al principio, con colas pegadas y separadores
    ("PREV", P),
    ("PREV 11/26", P),
    ("PREV-1125", P),
    ("PREVMAQ", P),
    ("PREVMAQ 1126", P),
    ("PREVISION", P),
    ("PREVISIÓN NOVIEMBRE", P),
    ("PREVISIONES", P),
    ("PREVALQ", P),
    ("PREVRUESMA", P),
    ("PREVVEH 10/26", P),
    ("PREVCAS", P),
    # previsiones: la marca en medio (prefijo XX del glosario y anulaciones)
    ("XXPREV", P),
    ("XXX PREV", P),
    ("XX-PREV 0925", P),
    ("ANULACPREV", P),
    ("ANUL PREV 1025", P),
    ("NUL PREV", P),
    ("AB_PREV1125", P),
    ("ABONO PREV", P),
    ("12345 PREV", P),
    ("(1) PREV", P),
    # sin distinguir mayúsculas
    ("prev", P),
    ("Prev maq", P),
    ("xxprev", P),
    # reimputaciones, con sus variantes y erratas
    ("IMPUT", R),
    ("IMPUT 1126", R),
    ("IMPUTAC", R),
    ("IMPUTACION", R),
    ("IMPUNT", R),
    ("IMPUC", R),
    ("IMPUPT", R),
    ("PROF2511-IMPUT", R),
    ("2511 IMPUT", R),
    ("imputacion", R),
    # las dos marcas: manda la reimputación (R2)
    ("IMPUT PREV", R),
    ("PREV IMPUT", R),
    ("PREVIMPUT", R),
    ("ANULACPREV-IMPUT", R),
    # normales: ninguna marca
    ("FRA 1234", N),
    ("A-2025-001", N),
    ("ALB 998877", N),
    ("PRV 1125", N),       # errata: sin la marca no es previsión (riesgo 2)
    ("PREB", N),
    ("IMP 1126", N),
    ("IMPORTE", N),        # «IMP» sin la «U»
    ("P R E V", N),
    ("12345", N),
]


@pytest.mark.parametrize(("referencia", "clase"), REFERENCIAS)
def test_f177_r1_la_clase_de_cada_referencia(referencia: str, clase: str) -> None:
    assert clase_albaran(referencia) == clase


def test_f177_r1_la_marca_en_cualquier_posicion() -> None:
    for marca, clase in ((cla.MARCA_PREVISION, P), (cla.MARCA_REIMPUTACION, R)):
        for plantilla in ("{}", "{}X", "X{}", "X{}X", "12/26 {} 001"):
            assert clase_albaran(plantilla.format(marca)) == clase, plantilla


def test_f177_r1_siempre_una_de_las_tres_clases() -> None:
    for referencia, _ in REFERENCIAS:
        assert clase_albaran(referencia) in cla.CLASES


def test_f177_r1_los_falsos_positivos_conocidos_son_prevision() -> None:
    """«Prevención» lleva PREV dentro: es el único falso positivo medido (1
    albarán de 50 €) y no se distingue de «PREV + ENCOFRADO» (riesgo 3)."""
    assert clase_albaran("PREVENCION") == P
    assert clase_albaran("PREVENCOFRADO") == P


# ===========================================================================
# R2 · sin referencia, NORMAL; con las dos marcas, REIMPUTACION
# ===========================================================================


@pytest.mark.parametrize("referencia", [None, "", " ", "   ", "\t", "\n", " \t\n "])
def test_f177_r2_sin_referencia_es_normal(referencia: str | None) -> None:
    assert clase_albaran(referencia) == N


def test_f177_r2_las_dos_marcas_dan_reimputacion() -> None:
    assert clase_albaran("PREV") == P
    assert clase_albaran("IMPU") == R
    assert clase_albaran("PREVIMPU") == R
    assert clase_albaran("IMPUPREV") == R
    assert clase_albaran("xx prev / impu") == R


def test_f177_r2_los_espacios_alrededor_no_cambian_la_clase() -> None:
    assert clase_albaran("  PREV  ") == P
    assert clase_albaran("\tIMPUT\n") == R
    assert clase_albaran("  FRA 1  ") == N


# ===========================================================================
# R14 · neto_fifo_por_clase: cada clase compensa solo con la suya
# ===========================================================================


def test_f177_r14_una_sola_clase_normal_es_neto_fifo() -> None:
    importes = [D("100"), D("50"), D("-130"), D("40")]
    assert neto_fifo_por_clase([(N, x) for x in importes]) == neto_fifo(importes)


def test_f177_r14_una_sola_clase_prevision_es_neto_fifo() -> None:
    importes = [D("30"), D("-50"), D("20")]
    assert neto_fifo_por_clase([(P, x) for x in importes]) == neto_fifo(importes)


def test_f177_r14_la_reimputacion_siempre_da_cero() -> None:
    assert neto_fifo_por_clase([(R, D("20")), (R, D("-20")), (R, D("75.5"))]) == [
        D("0"), D("0"), D("0"),
    ]


def test_f177_r14_el_caso_del_proveedor_a_de_r20() -> None:
    """R20, proveedor A: normal +100 (el más antiguo) y -10; previsión +30 y
    anulaciones -50; reimputación +20 y -20. Por clase, los albaranes dan 90 y
    la previsión 0; con el FIFO conjunto de hoy, el albarán normal daría 20 (lo
    compensan las anulaciones de la previsión y de la reimputación)."""
    lineas = [
        (N, D("100")), (P, D("30")), (R, D("20")),
        (N, D("-10")), (P, D("-50")), (R, D("-20")),
    ]
    restos = neto_fifo_por_clase(lineas)
    assert restos == [D("90"), D("0"), D("0"), D("0"), D("0"), D("0")]
    assert neto_fifo([x for _, x in lineas])[0] == D("20")


def test_f177_r14_conserva_la_posicion_de_cada_linea() -> None:
    lineas = [(P, D("30")), (N, D("100")), (P, D("-10")), (N, D("5")), (R, D("8"))]
    assert neto_fifo_por_clase(lineas) == [D("20"), D("100"), D("0"), D("5"), D("0")]


def test_f177_r14_none_y_cero_dan_cero() -> None:
    assert neto_fifo_por_clase([(N, None), (P, D("0")), (N, D("7"))]) == [
        D("0"), D("0"), D("7"),
    ]


def test_f177_r14_lista_vacia() -> None:
    assert neto_fifo_por_clase([]) == []


def test_f177_r14_no_modifica_la_entrada() -> None:
    lineas = [(N, D("10")), (P, D("-5"))]
    neto_fifo_por_clase(lineas)
    assert lineas == [(N, D("10")), (P, D("-5"))]


def test_f177_r14_una_clase_desconocida_falla() -> None:
    with pytest.raises(ValueError, match="clase"):
        neto_fifo_por_clase([("OTRA", D("1"))])


# --- R14 · propiedades, con semilla fija -----------------------------------

SEMILLA = 177
CASOS = 400


def _importe(rng: random.Random) -> Decimal | None:
    tirada = rng.random()
    if tirada < 0.05:
        return None
    if tirada < 0.10:
        return D(0)
    return D(rng.randint(-20000, 30000)) / 100


def _lineas(rng: random.Random) -> list[tuple[str, Decimal | None]]:
    return [(rng.choice(cla.CLASES), _importe(rng)) for _ in range(rng.randint(0, 25))]


def _de_clase(lineas, clase: str) -> list[Decimal | None]:
    return [x for c, x in lineas if c == clase]


def test_f177_r14_propiedad_la_normal_no_depende_de_las_demas() -> None:
    """Cambiar, quitar o añadir líneas PREVISION y REIMPUTACION no mueve ni un
    céntimo del resto de ninguna línea NORMAL."""
    rng = random.Random(SEMILLA)
    for _ in range(CASOS):
        lineas = _lineas(rng)
        restos = neto_fifo_por_clase(lineas)
        normales = [r for (c, _), r in zip(lineas, restos, strict=True) if c == N]
        otras = [(rng.choice((P, R)), _importe(rng)) for _ in range(rng.randint(0, 10))]
        mezcla = list(lineas)
        for linea in otras:
            mezcla.insert(rng.randint(0, len(mezcla)), linea)
        sin_otras = [(c, x) for c, x in mezcla if c == N]
        for variante in (mezcla, sin_otras):
            restos_v = neto_fifo_por_clase(variante)
            normales_v = [r for (c, _), r in zip(variante, restos_v, strict=True) if c == N]
            assert normales_v == normales


def test_f177_r14_propiedad_cada_clase_es_su_neto_fifo() -> None:
    """Dentro de cada clase NORMAL o PREVISION, los restos son `neto_fifo` de
    las suyas en su orden: Σ = máx(0, Σ de la clase) y cada resto en [0, línea]."""
    rng = random.Random(SEMILLA + 1)
    for _ in range(CASOS):
        lineas = _lineas(rng)
        restos = neto_fifo_por_clase(lineas)
        assert len(restos) == len(lineas)
        for clase in (N, P):
            suyas = _de_clase(lineas, clase)
            restos_clase = [r for (c, _), r in zip(lineas, restos, strict=True) if c == clase]
            assert restos_clase == neto_fifo(suyas)
            total = sum((x for x in suyas if x is not None), D(0))
            assert sum(restos_clase, D(0)) == max(D(0), total)
        for (c, x), r in zip(lineas, restos, strict=True):
            tope = x if x is not None and x > 0 else D(0)
            assert D(0) <= r <= tope
            if c == R:
                assert r == D(0)
