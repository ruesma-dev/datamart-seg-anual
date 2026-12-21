# tests/test_f099_ingesta.py
"""
F-099 · La ingesta de los contratos de obra (design §3, R1, R7-R9, R16).

Sobre `config/tables_sigrid.yaml` y el dominio, sin red ni base:

- las cinco tablas hijas de `obrctr` (situaciones, expedientes y su historia,
  anualidades y prórrogas) y sus cuatro catálogos entran ENTERAS, sin `tiemod`;
  las hijas traen `tex` recortado al tope de `domain/texto_largo.py`;
- `obrctr` trae ya su comentario (`tex`, recortado; D8) y deja de declarar
  `obs`, que no existe en Sigrid;
- las gestiones (`obrctrges`, 0 filas, D4), el histórico de revisión de precios
  (`obrctrrevpre`) y el pedido de venta (`dvp`, 0 filas, D1) NO se ingieren;
- `rcg` y `gra` traen también los enlaces de la obra (`con.tip` 42): el tipo
  entra en `TIPOS_INGESTA_GRAFICOS`, y `FAMILIAS_ADJUNTOS` (compras) no cambia.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain.contratos_venta import TIPO_OBRA
from etl_sigrid.domain.documento_adjuntos import (
    FAMILIAS_ADJUNTOS,
    TIPOS_INGESTA_GRAFICOS,
    filtro_gra,
    filtro_rcg,
)
from etl_sigrid.domain.texto_largo import TOPE_CARACTERES

RAIZ = Path(__file__).resolve().parents[1]
RUTA = RAIZ / "config" / "tables_sigrid.yaml"

#: Las hijas de `obrctr` y lo medido en Sigrid el 2026-12-17 (`progress/spec_F-099.md` §6).
HIJAS = {"obrctrsit": "750", "obrctrexp": "75", "obrctrexpsit": None,
         "obrctranu": "3", "obrctrpro": "8"}
CATALOGOS = ("auxobrcon", "auxobrcts", "auxobrexp", "auxobrctp")
NUEVAS = (*HIJAS, *CATALOGOS)


@cache
def _texto() -> str:
    return RUTA.read_text(encoding="utf-8")


def _lista() -> list[dict]:
    return yaml.safe_load(_texto())["tables"]


def _tablas() -> dict[str, dict]:
    return {t["source_table"]: t for t in _lista()}


def _comentario(tabla: str) -> str:
    """Los `#` que preceden a la entrada y los de dentro de ella, en una línea."""
    texto = _texto()
    marca = f"  - source_table: {tabla}\n"
    assert marca in texto, f"falta `{tabla}` en config/tables_sigrid.yaml"
    fin = texto.index(marca)
    previas: list[str] = []
    for linea in reversed(texto[:fin].splitlines()):
        if not linea.strip().startswith("#"):
            break
        previas.insert(0, linea)
    cuerpo = texto[fin:].split("\n  - source_table:", 2)[0]
    plano = "\n".join([*previas, *[x for x in cuerpo.splitlines() if "#" in x]])
    return re.sub(r"\s*\n\s*#\s*", " ", plano)


# ---------------------------------------------------------------------------
# Las tablas nuevas (R1, R7-R9)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("tabla", NUEVAS)
def test_f099_r7_r9_las_nuevas_enteras_por_su_ide(tabla: str) -> None:
    entrada = _tablas().get(tabla)
    assert entrada is not None, f"falta `{tabla}` en tables_sigrid.yaml"
    assert entrada["target_table"] == tabla
    assert entrada["id_column"] == "ide"
    assert entrada["incremental_column"] is None, "sin tiemod comprobado: completa cada noche"
    assert entrada["where"] is None, "enteras"
    assert "include_columns" not in entrada


@pytest.mark.parametrize("tabla", HIJAS)
def test_f099_r7_r9_las_hijas_traen_tex_recortado(tabla: str) -> None:
    entrada = _tablas()[tabla]
    assert "tex" not in (entrada.get("exclude_columns") or [])
    assert entrada.get("recortar_columnas") == {"tex": TOPE_CARACTERES}


@pytest.mark.parametrize("tabla", CATALOGOS)
def test_f099_r1_los_catalogos_sin_recorte(tabla: str) -> None:
    entrada = _tablas()[tabla]
    assert not entrada.get("recortar_columnas")
    assert entrada.get("exclude_columns") == []


@pytest.mark.parametrize("tabla", NUEVAS)
def test_f099_r7_r9_cada_entrada_cita_la_feature_y_su_cifra(tabla: str) -> None:
    comentario = _comentario(tabla)
    assert "F-099" in comentario, tabla
    cifra = HIJAS.get(tabla)
    if cifra is not None:
        assert re.search(rf"\b{re.escape(cifra)} filas", comentario), (tabla, cifra)


def test_f099_r1_d8_obrctr_trae_el_comentario_recortado_y_no_declara_obs() -> None:
    entrada = _tablas()["obrctr"]
    excluidas = entrada.get("exclude_columns") or []
    assert "tex" not in excluidas, "D8: el comentario entra"
    assert "obs" not in excluidas, "`obs` no existe en la ficha de Sigrid"
    assert entrada.get("recortar_columnas") == {"tex": TOPE_CARACTERES}
    comentario = _comentario("obrctr")
    for cosa in ("F-099", "682", "D8"):
        assert cosa in comentario, cosa


@pytest.mark.parametrize("tabla", ("obrctrges", "obrctrrevpre", "dvp", "dvppro"))
def test_f099_r9_d1_d4_lo_que_no_se_ingiere(tabla: str) -> None:
    assert tabla not in _tablas(), f"`{tabla}` no se ingiere (D1, D4)"


def test_f099_las_hijas_van_detras_de_obrctr() -> None:
    orden = [t["source_table"] for t in _lista()]
    for tabla in NUEVAS:
        assert orden.index(tabla) > orden.index("obrctr"), tabla
    assert orden.index("obrctrexpsit") > orden.index("obrctrexp")


def test_f099_el_censo_sube_a_111_sin_repetir() -> None:
    nombres = [t["source_table"] for t in _lista()]
    assert len(nombres) == len(set(nombres)) == 111  # +9 de F-099


# ---------------------------------------------------------------------------
# R16 · los enlaces de la obra en la ingesta de gráficos
# ---------------------------------------------------------------------------

def test_f099_r16_la_obra_entra_en_la_ingesta_de_graficos() -> None:
    assert TIPO_OBRA == 42
    assert TIPO_OBRA in TIPOS_INGESTA_GRAFICOS
    assert TIPOS_INGESTA_GRAFICOS == (12, 14, 15, 42, 44, 46, 47, 707, 708)


def test_f099_r16_las_familias_de_compras_no_cambian() -> None:
    assert FAMILIAS_ADJUNTOS == {15: "FACTURA", 44: "CONTRATO", 46: "COMPARATIVO",
                                 12: "OFERTA", 14: "ALBARAN"}
    assert TIPO_OBRA not in FAMILIAS_ADJUNTOS


def test_f099_r16_el_yaml_lleva_los_filtros_del_dominio() -> None:
    assert _tablas()["rcg"]["where"] == filtro_rcg()
    assert _tablas()["gra"]["where"] == filtro_gra()
    assert "42" in filtro_rcg() and "42" in filtro_gra()


def test_f099_r16_el_comentario_de_rcg_dice_por_que_entra_la_obra() -> None:
    comentario = _comentario("rcg")
    for cosa in ("F-099", "42", "F-179"):
        assert cosa in comentario, cosa
