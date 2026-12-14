# tests/test_f166_dominio.py
"""
F-166 · Los cargos de la obra en el dominio (R4, R5).

`etl_sigrid/domain/ficha_obra.py` es la ÚNICA definición de qué código de campo
extendido de obra (`defext` tipo 42) es qué cargo. El SQL de `maestro/01_obras.sql`
y de `personal/07_obra_personas.sql` se compara contra estos mapas en
`tests/test_f166_sql.py` (R6): si alguien cambia un literal en un lado, la suite
lo ve en el otro.

Lo que se fija aquí, valor a valor:
- R4: los cuatro códigos (`'25'`, `'20'`, `'5'`, `'10'`) y sus cargos, los dos
  cargos de la ficha (`ageide`, `empide`), y que los mapas son inmutables.
- R5: `cargo_de_campo_extendido` limpia espacios, devuelve `None` para todo lo
  demás —incluido `'15'`, la versión de planificación (D7)— y no confunde un
  código con otro que lo contiene (`'5'` frente a `'15'` o `'25'`).
"""

from __future__ import annotations

import pytest

from etl_sigrid.domain import ficha_obra as fo

#: R4, exactamente. Cualquier diferencia con el dominio es un fallo.
CARGOS_CAMPO_EXTENDIDO_ESPERADOS = {
    "25": "DELEGADO",
    "20": "JEFE_GRUPO",
    "5": "JEFE_ADMINISTRACION",
    "10": "ADMINISTRATIVO_OBRA",
}
CARGOS_FICHA_ESPERADOS = {
    "ageide": "AGENTE_COMERCIAL",
    "empide": "TECNICO_RESPONSABLE",
}


# ===========================================================================
# R4 · Los mapas
# ===========================================================================


def test_f166_r4_cargos_campo_extendido_es_exactamente_el_de_r4() -> None:
    assert dict(fo.CARGOS_CAMPO_EXTENDIDO) == CARGOS_CAMPO_EXTENDIDO_ESPERADOS


def test_f166_r4_cargos_ficha_es_exactamente_el_de_r4() -> None:
    assert dict(fo.CARGOS_FICHA) == CARGOS_FICHA_ESPERADOS


def test_f166_r4_los_seis_cargos_son_distintos() -> None:
    cargos = [*fo.CARGOS_CAMPO_EXTENDIDO.values(), *fo.CARGOS_FICHA.values()]
    assert len(cargos) == len(set(cargos)) == 6


def test_f166_r4_la_version_de_planificacion_no_es_un_cargo() -> None:
    """D7: el `conext` 15 ya es `stg.version_master_vigente`; no se republica."""
    assert "15" not in fo.CARGOS_CAMPO_EXTENDIDO


@pytest.mark.parametrize("nombre", ["CARGOS_CAMPO_EXTENDIDO", "CARGOS_FICHA"])
def test_f166_r4_los_mapas_son_inmutables(nombre: str) -> None:
    mapa = getattr(fo, nombre)
    with pytest.raises(TypeError):
        mapa["99"] = "OTRO"  # type: ignore[index]
    with pytest.raises(TypeError):
        del mapa[next(iter(mapa))]  # type: ignore[attr-defined]


# ===========================================================================
# R5 · cargo_de_campo_extendido
# ===========================================================================


@pytest.mark.parametrize(("cod", "cargo"), sorted(CARGOS_CAMPO_EXTENDIDO_ESPERADOS.items()))
def test_f166_r5_cada_codigo_da_su_cargo(cod: str, cargo: str) -> None:
    assert fo.cargo_de_campo_extendido(cod) == cargo


@pytest.mark.parametrize(
    ("cod", "cargo"),
    [
        (" 25", "DELEGADO"),
        ("20 ", "JEFE_GRUPO"),
        ("  5  ", "JEFE_ADMINISTRACION"),
        ("   10   ", "ADMINISTRATIVO_OBRA"),
    ],
)
def test_f166_r5_limpia_los_espacios_como_btrim(cod: str, cargo: str) -> None:
    """Sigrid guarda `conext.cod` como texto; el SQL lo compara con `BTRIM`."""
    assert fo.cargo_de_campo_extendido(cod) == cargo


@pytest.mark.parametrize("cod", ["\t10", "10\n", "\t25\t"])
def test_f166_r5_solo_limpia_espacios_como_btrim(cod: str) -> None:
    """`BTRIM(x)` sin segundo argumento solo quita espacios: el dominio, igual.

    Un `strip()` sin argumento daría un cargo que el SQL no da.
    """
    assert fo.cargo_de_campo_extendido(cod) is None


@pytest.mark.parametrize(
    "cod",
    [
        "15",   # la versión de planificación (D7)
        "1",    # prefijo de '10' y de '15'
        "2",    # prefijo de '20' y de '25'
        "0",
        "05",   # no es '5': el SQL compara texto, no número
        "50",
        "100",
        "250",
        "",
        "   ",
        "DELEGADO",
        "ageide",
        "empide",
    ],
)
def test_f166_r5_cualquier_otro_codigo_es_none(cod: str) -> None:
    assert fo.cargo_de_campo_extendido(cod) is None


def test_f166_r5_un_cargo_no_es_un_codigo() -> None:
    """Buscar por valor en vez de por clave daría un cargo para 'DELEGADO'."""
    for cargo in CARGOS_CAMPO_EXTENDIDO_ESPERADOS.values():
        assert fo.cargo_de_campo_extendido(cargo) is None


def test_f166_r5_devuelve_una_cadena_y_no_el_codigo() -> None:
    resultado = fo.cargo_de_campo_extendido("25")
    assert isinstance(resultado, str)
    assert resultado != "25"
