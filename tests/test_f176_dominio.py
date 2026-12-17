# tests/test_f176_dominio.py
"""
F-176 · El oráculo del reparto de los pasos de un efecto entre los dos esquemas
(R5, design §7).

`esquemas_del_paso` dice a qué esquemas va un paso de `raw.rac` según el
efecto de la cartera al que pertenece: sin efecto, a ninguno (falla cerrado,
D6); efecto restringido, solo a `tesoreria_restringida`; si no, a los dos. El
SQL de `03b`/`03c` no lo llama: lleva la misma partición, y `test_f176_sql.py`
compara sus literales. Dominio puro: ni red ni BBDD.
"""

from __future__ import annotations

import pytest

from etl_sigrid.domain import efecto_procesos as dom
from etl_sigrid.domain import tesoreria as dom_tesoreria


# ===========================================================================
# Las constantes: los nombres de la cartera, importados y no copiados
# ===========================================================================

def test_f176_r5_los_dos_esquemas() -> None:
    assert dom.ESQUEMA_GENERAL == "tesoreria"
    assert dom.ESQUEMA_RESTRINGIDO == "tesoreria_restringida"


def test_f176_r5_los_tipos_de_efecto_son_los_de_la_cartera() -> None:
    """25 PAGO y 24 COBRO, tomados de `domain/tesoreria.py` (D3: los dos)."""
    assert dom.TIPOS_EFECTO == {25: "PAGO", 24: "COBRO"}
    assert dom.TIPOS_EFECTO == {
        dom_tesoreria.TIP_EFECTO_PAGO: dom_tesoreria.SENTIDO_PAGO,
        dom_tesoreria.TIP_EFECTO_COBRO: dom_tesoreria.SENTIDO_COBRO,
    }


def test_f176_r5_las_constantes_no_se_copian_se_importan() -> None:
    """Si alguien cambiara el tipo en la cartera, el historial lo sigue solo."""
    import inspect

    fuente = inspect.getsource(dom)
    assert "from etl_sigrid.domain.tesoreria import" in fuente
    for literal in ("= 25", "= 24", "\"PAGO\"", "\"COBRO\""):
        assert literal not in fuente, f"literal copiado en el dominio: {literal}"


# ===========================================================================
# R5 · el reparto, caso a caso
# ===========================================================================

def test_f176_r5_sin_efecto_no_va_a_ninguno() -> None:
    """D6: un paso cuyo efecto no está en la cartera no entra (falla cerrado)."""
    assert dom.esquemas_del_paso(None) == frozenset()


def test_f176_r5_efecto_restringido_solo_a_la_restringida() -> None:
    assert dom.esquemas_del_paso(True) == frozenset({"tesoreria_restringida"})


def test_f176_r5_efecto_general_a_los_dos() -> None:
    """D4: la restringida es la COMPLETA; la general, la parte visible."""
    assert dom.esquemas_del_paso(False) == frozenset(
        {"tesoreria", "tesoreria_restringida"}
    )


@pytest.mark.parametrize("restringido", [None, True, False])
def test_f176_r5_la_general_nunca_va_sin_la_restringida(restringido) -> None:
    """La completa contiene a la general: general ⊆ restringida, siempre."""
    esquemas = dom.esquemas_del_paso(restringido)
    if dom.ESQUEMA_GENERAL in esquemas:
        assert dom.ESQUEMA_RESTRINGIDO in esquemas


@pytest.mark.parametrize("restringido", [None, True, False])
def test_f176_r5_devuelve_un_frozenset(restringido) -> None:
    """Inmutable: quien lo recibe no puede añadir un esquema por error."""
    assert isinstance(dom.esquemas_del_paso(restringido), frozenset)


def test_f176_r5_un_paso_de_nomina_nunca_llega_a_la_general() -> None:
    """La frontera de autorización (D1, disparador 3), dicha como propiedad."""
    assert dom.ESQUEMA_GENERAL not in dom.esquemas_del_paso(True)
    assert dom.ESQUEMA_GENERAL not in dom.esquemas_del_paso(None)


@pytest.mark.parametrize("valor", [0, 1, "", "si"])
def test_f176_r5_solo_admite_booleano_o_none(valor) -> None:
    """La marca es la columna `restringido` (BOOLEAN NOT NULL) o la ausencia del
    efecto: otro valor es un error de quien llama, no un efecto general."""
    with pytest.raises(TypeError):
        dom.esquemas_del_paso(valor)
