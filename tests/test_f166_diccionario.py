# tests/test_f166_diccionario.py
"""
F-166 · Las fichas, la versión y los documentos (R3, R21-R26), sin red ni base.

Lo que el agente del MCP lee para contestar «qué obras hay en cada delegación» o
«quién es el jefe de grupo de la obra X»: que cada columna nueva tenga su ficha
con su significado, qué es un nulo y su cobertura medida, y que la ficha diga lo
que el dato NO es (la marca de UTE, los ceros del K, la delegación que casi
nadie rellena). Y que el nombre de las personas solo se anuncie en `personal`.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain import ficha_obra as fo
from tests.test_f166_sql import (
    COLUMNAS_CABECERA_F166,
    COLUMNAS_OBRAS_F166,
    COLUMNAS_PERSONAS,
    EXCLUIDAS_AUXDEL,
)

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"

#: Los cinco `*_id` de persona de `maestro.obras`: solo identificadores (R14).
COLUMNAS_PERSONA_ID = ("agente_comercial_id", "delegado_id", "jefe_grupo_id",
                       "jefe_administracion_id", "administrativo_obra_id")


@cache
def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DICC / nombre).read_text(encoding="utf-8"))


def _ficha(esquema: str, objeto: str) -> dict:
    fichas = _yaml(f"{esquema}.yaml")["objetos"]
    assert objeto in fichas, f"falta la ficha de {esquema}.{objeto}"
    return fichas[objeto]


def _plano(valor: object) -> str:
    return re.sub(r"\s+", " ", str(valor))


def _columna(esquema: str, objeto: str, columna: str) -> dict:
    valor = _ficha(esquema, objeto)["columnas"][columna]
    return valor if isinstance(valor, dict) else {"significado": valor}


# ===========================================================================
# R3 · La ficha de `raw.auxdel`
# ===========================================================================


def test_f166_r3_ficha_de_raw_auxdel_como_la_de_auxemp() -> None:
    ficha = _ficha("raw", "auxdel")
    assert (ficha["tipo"], ficha["capa"], ficha["paso_etl"]) == ("tabla", "origen", "ingest_raw")
    assert ficha["consumo_recomendado"] is False
    assert "maestro.obras" in _plano(ficha["motivo_no_consumo"])
    assert ficha["clave_negocio"] == ["ide"]


def test_f166_r3_la_ficha_lista_las_nueve_excluidas_y_su_motivo() -> None:
    texto = _plano(_ficha("raw", "auxdel")["descripcion"])
    assert re.search(r"No se traen\W{0,4}9\b", texto)
    for columna in EXCLUIDAS_AUXDEL:
        assert f"`{columna}`" in texto, columna
    for cosa in ("F-166", "afiliacion", "Seguridad Social", "35 de 928"):
        assert cosa in texto, cosa


# ===========================================================================
# R21 · `maestro.obras`
# ===========================================================================


def test_f166_r21_las_23_columnas_al_final_y_en_orden() -> None:
    columnas = tuple(_ficha("maestro", "obras")["columnas"])
    assert columnas[-len(COLUMNAS_OBRAS_F166):] == COLUMNAS_OBRAS_F166


@pytest.mark.parametrize("columna", COLUMNAS_OBRAS_F166)
def test_f166_r21_cada_columna_con_significado_nulo_y_cobertura(columna: str) -> None:
    ficha = _columna("maestro", "obras", columna)
    significado = _plano(ficha.get("significado", ""))
    assert len(significado) > 60, f"{columna}: significado de verdad"
    assert ficha.get("nulo_significa"), f"{columna}: dice qué es un nulo"
    assert re.search(r"\b\d+ de (las )?928\b", significado), f"{columna}: cobertura medida"
    assert "F-166" in significado or "F-166" in _plano(ficha), columna


@pytest.mark.parametrize("columna", COLUMNAS_PERSONA_ID)
def test_f166_r21_los_id_de_persona_remiten_a_personal(columna: str) -> None:
    texto = _plano(_columna("maestro", "obras", columna))
    assert "personal.obra_personas" in texto, columna
    assert "identificador" in texto.lower(), columna
    assert "afiliacion" in texto, f"{columna}: por qué no va el código"


def test_f166_r21_es_ute_no_dice_que_la_empresa_sea_una_ute() -> None:
    texto = _plano(_columna("maestro", "obras", "es_ute"))
    assert "no dice que la empresa sea una UTE" in texto
    assert "empresa_id" in texto and "S-MOD-UTE-SIN-MARCA" in texto


@pytest.mark.parametrize("columna", ["incremento_precio_compra", "aplica_incremento_compra_venta",
                                     "usa_fecha_tarifa_ventas", "usa_fecha_tarifa_compras",
                                     "almacen_alquiler_id"])
def test_f166_r21_los_ceros_de_hoy_se_dicen(columna: str) -> None:
    assert "0 de 928" in _plano(_columna("maestro", "obras", columna)), columna


def test_f166_r21_avisos_de_la_ficha() -> None:
    texto = _plano(_ficha("maestro", "obras")["descripcion"])
    for cosa in ("F-166", "35 de 928", "Sigrid", "personal.obra_personas",
                 "stg.version_master_vigente", "afiliacion"):
        assert cosa in texto, cosa
    assert re.search(r"(?i)area.{0,80}division.{0,200}no existen", texto), "D3"


def test_f166_r21_pregunta_por_delegacion_en_tercera_posicion() -> None:
    preguntas = _ficha("maestro", "obras")["ejemplos_preguntas"]
    assert preguntas[2] == "Que obras hay en cada delegacion"


def test_f166_r21_relacion_con_personal_obra_personas() -> None:
    relaciones = _ficha("maestro", "obras")["relaciones"]
    rel = [r for r in relaciones if r["a"] == "personal.obra_personas.obra_id"]
    assert len(rel) == 1
    assert (rel[0]["de"], rel[0]["cardinalidad"]) == ("obra_id", "1:N")


def test_f166_r21_maestro_no_anuncia_nombres_de_persona() -> None:
    """El restringido lee `maestro`: ninguna columna con nombre de persona."""
    for columna in _ficha("maestro", "obras")["columnas"]:
        assert not re.search(r"nombre_(delegado|jefe|administrativo|agente|tecnico|persona)",
                             columna), columna


# ===========================================================================
# R22 · `cierre.v_pbi_cierre_cabecera`
# ===========================================================================


def test_f166_r22_las_tres_columnas_de_la_cabecera() -> None:
    columnas = tuple(_ficha("cierre", "v_pbi_cierre_cabecera")["columnas"])
    assert columnas[-3:] == COLUMNAS_CABECERA_F166
    assert columnas[-4] == "es_por_defecto"
    for columna in COLUMNAS_CABECERA_F166:
        texto = _plano(_columna("cierre", "v_pbi_cierre_cabecera", columna))
        assert "F-166" in texto and "35" in texto and "maestro.obras" in texto, columna


# ===========================================================================
# R23 · `personal.obra_personas`
# ===========================================================================


def test_f166_r23_ficha_de_obra_personas() -> None:
    ficha = _ficha("personal", "obra_personas")
    assert (ficha["tipo"], ficha["paso_etl"]) == ("vista", "build_personal")
    assert tuple(ficha["columnas"]) == COLUMNAS_PERSONAS
    assert ficha["clave_negocio"] == ["obra_id", "cargo", "persona_id"]


def test_f166_r23_los_seis_cargos_son_los_del_dominio() -> None:
    cargo = _columna("personal", "obra_personas", "cargo")
    assert cargo["valores"] == [*fo.CARGOS_CAMPO_EXTENDIDO.values(), *fo.CARGOS_FICHA.values()]


def test_f166_r23_datos_personales_y_nunca_el_codigo() -> None:
    ficha = _ficha("personal", "obra_personas")
    texto = _plano(ficha["descripcion"])
    for cosa in ("No disponible para el perfil restringido", "DATOS PERSONALES",
                 "afiliacion", "maestro.obras", "F-166"):
        assert cosa in texto, cosa
    assert "DATO PERSONAL" in _plano(_columna("personal", "obra_personas", "nombre_persona"))
    grano = _plano(ficha["grano"])
    assert "ficha" in grano and "cargo" in grano


def test_f166_r23_relacion_con_maestro_obras() -> None:
    relaciones = _ficha("personal", "obra_personas")["relaciones"]
    assert {(r["de"], r["a"], r["cardinalidad"]) for r in relaciones} >= {
        ("obra_id", "maestro.obras.obra_id", "N:1"),
    }


# ===========================================================================
# R24 · La versión
# ===========================================================================


def test_f166_r24_version_91_con_su_historia() -> None:
    # F-176 sube a la 92: trinquete «al menos», como F-169, F-171 y F-175.
    assert int(_yaml("00_global.yaml")["version"]) >= 91
    cabecera = (DICC / "00_global.yaml").read_text(encoding="utf-8").split("\nversion:", 1)[0]
    marca = "# version 91 (F-166, 2026-12-14)"
    assert marca in cabecera
    nota = _plano(cabecera[cabecera.index(marca):].replace("#", " "))
    for cosa in ("raw.auxdel", "maestro.obras", "personal.obra_personas", "v_pbi_cierre_cabecera"):
        assert cosa in nota, cosa


def test_f166_r24_la_regla_de_oro_cuenta_102_tablas() -> None:
    reglas = {r["codigo"]: r for r in _yaml("00_global.yaml")["reglas"]}
    # F-099 suma nueve (las pestañas del contrato de obra): 111
    assert "111 tablas" in _plano(reglas["R-SIGRID-CON"])


# ===========================================================================
# R25 · ARCHITECTURE y el mapa de CLAUDE.md
# ===========================================================================


def test_f166_r25_architecture() -> None:
    texto = (RAIZ / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    # F-099 suma nueve (las pestañas del contrato de obra): 111
    assert "### Qué se copia de Sigrid: 111 tablas" in texto
    assert "declara **111 tablas**" in texto
    plano = _plano(texto)
    for cosa in ("F-166", "personal.obra_personas", "`auxdel`",
                 "python main.py ingest --table auxdel --full"):
        assert cosa in plano, cosa


def test_f166_r25_mapa_de_claude_md() -> None:
    texto = _plano((RAIZ / "CLAUDE.md").read_text(encoding="utf-8"))
    assert "F-166" in texto and "obra_personas" in texto


# ===========================================================================
# R26 · azure-apps
# ===========================================================================


def test_f166_r26_azure_apps() -> None:
    rutas = [p / "azure-apps" / "datamart_seg_anual.md" for p in RAIZ.parents]
    ruta = next((r for r in rutas if r.exists()), None)
    if ruta is None:
        pytest.skip("azure-apps no está a mano")
    texto = _plano(ruta.read_text(encoding="utf-8"))
    for cosa in ("F-166", "auxdel", "personal.obra_personas", "delegacion_id",
                 "v_pbi_cierre_cabecera", "agente_comercial_id"):
        assert cosa in texto, cosa
