# tests/test_f172_diccionario.py
"""
F-172 · Las fichas, la versión del diccionario y la documentación de la cuenta de cada línea.

Sin red ni BBDD: se leen `config/diccionario/compras.yaml` y `00_global.yaml`,
`docs/ARCHITECTURE.md`, `CLAUDE.md` y, si está al lado, el documento del
proyecto en `azure-apps` (R22, con `skip` si no está).

Lo que defiende (spec `specs/F-172-cuenta-contable-lineas/`, R13-R18, R21, R22):
quien lee una de las cuatro tablas sabe que la cuenta es la de la LÍNEA y no la
de cabecera, que en la factura de un albarán es la PUENTE y cómo llegar al gasto,
que el código solo es único por empresa, y que el nombre de una CR o una CP viene
enmascarado y dónde lo lee abierto el perfil total.
"""

from __future__ import annotations

import re
import subprocess
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain.restriccion_personal import TEXTO_CUENTA_ENMASCARADA
from harness.tiempos import escalar_timeout
from tests.test_f172_sql import COLUMNAS_F172

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"
GLOBAL = DICC / "00_global.yaml"
AZURE_APPS = RAIZ.parent / "azure-apps" / "datamart_seg_anual.md"

TABLAS_LINEAS = ("contrato_lineas", "albaran_lineas", "factura_lineas")
TABLAS = (*TABLAS_LINEAS, "fact_compras_linea")
IDS = ("cuenta_linea_id", "cuenta_analitica_linea_id")


@cache
def _compras() -> dict:
    return yaml.safe_load((DICC / "compras.yaml").read_text(encoding="utf-8"))["objetos"]


def _columna(tabla: str, columna: str) -> dict:
    columnas = _compras()[tabla]["columnas"]
    assert columna in columnas, f"compras.{tabla} sin ficha de `{columna}`"
    valor = columnas[columna]
    return valor if isinstance(valor, dict) else {"significado": valor}


def _plano(texto: str | None) -> str:
    return re.sub(r"\s+", " ", texto or "")


# ===========================================================================
# R13 · las columnas nuevas, documentadas, sin pendientes
# ===========================================================================


@pytest.mark.parametrize("tabla", TABLAS)
@pytest.mark.parametrize("columna", COLUMNAS_F172)
def test_f172_r13_cada_columna_nueva_tiene_significado_y_nulo(tabla: str, columna: str) -> None:
    ficha = _columna(tabla, columna)
    assert len(_plano(ficha.get("significado"))) >= 60, (tabla, columna)
    assert _plano(ficha.get("nulo_significa")), (tabla, columna)


@pytest.mark.parametrize("tabla", TABLAS)
@pytest.mark.parametrize("columna", IDS)
def test_f172_r13_los_ids_no_se_suman(tabla: str, columna: str) -> None:
    assert _columna(tabla, columna).get("agregacion") == "no_sumable"


@pytest.mark.parametrize("tabla", TABLAS)
def test_f172_r13_las_seis_van_al_final_en_la_ficha(tabla: str) -> None:
    columnas = list(_compras()[tabla]["columnas"])
    # F-177 (R7, R8): `clase_albaran` va detras, en las lineas de albaran y en
    # fact_compras_linea.
    if tabla == "fact_compras_linea":
        assert columnas[-8:] == [*COLUMNAS_F172, "albaran_linea_id", "clase_albaran"], columnas[-9:]
    elif tabla == "albaran_lineas":
        assert columnas[-7:] == [*COLUMNAS_F172, "clase_albaran"], columnas[-8:]
    else:
        assert columnas[-6:] == list(COLUMNAS_F172), columnas[-7:]


def test_f172_r13_albaran_linea_id_en_fact_compras_linea() -> None:
    ficha = _columna("fact_compras_linea", "albaran_linea_id")
    assert ficha.get("agregacion") == "no_sumable"
    texto = _plano(ficha["significado"]) + " " + _plano(ficha.get("nulo_significa"))
    for palabra in ("CONTRATO", "ALBARAN", "linea_id", "tipo_doc"):
        assert palabra in texto, palabra


def test_f172_r13_ningun_pendiente_nuevo() -> None:
    pendientes = yaml.safe_load(GLOBAL.read_text(encoding="utf-8")).get("pendientes") or []
    assert not [p for p in pendientes if "compras." in str(p)], pendientes


# ===========================================================================
# R14 · la cuenta de la LÍNEA, no la de cabecera; única por empresa
# ===========================================================================


@pytest.mark.parametrize("tabla", TABLAS)
def test_f172_r14_el_codigo_de_la_linea_no_es_el_de_cabecera(tabla: str) -> None:
    texto = _plano(_columna(tabla, "codigo_cuenta_linea")["significado"])
    assert "LINEA" in texto
    assert "compras.albaranes.cuenta_contable" in texto
    assert "CABECERA" in texto and "proveedor" in texto


@pytest.mark.parametrize("tabla", TABLAS)
@pytest.mark.parametrize(
    ("columna", "id_"),
    [("codigo_cuenta_linea", "cuenta_linea_id"),
     ("codigo_cuenta_analitica_linea", "cuenta_analitica_linea_id")],
)
def test_f172_r14_el_codigo_es_por_empresa_y_se_agrupa_por_el_id(
    tabla: str, columna: str, id_: str
) -> None:
    texto = _plano(_columna(tabla, columna)["significado"])
    assert "R-CODIGO-POR-EMPRESA" in texto
    assert id_ in texto


# ===========================================================================
# R15 · la factura de un albarán lleva la cuenta puente
# ===========================================================================


@pytest.mark.parametrize("tabla", ["factura_lineas", "fact_compras_linea"])
def test_f172_r15_la_ficha_avisa_de_la_cuenta_puente(tabla: str) -> None:
    texto = _plano(_compras()[tabla]["descripcion"])
    assert "PUENTE" in texto
    for cuenta in ("4009", "4109", "4149"):
        assert cuenta in texto, cuenta
    assert "99,8 %" in texto


def test_f172_r15_la_union_al_gasto_desde_factura_lineas() -> None:
    texto = _plano(_compras()["factura_lineas"]["descripcion"])
    assert "factura_lineas.albaran_linea_id = compras.albaran_lineas.linea_id" in texto


def test_f172_r15_la_union_al_gasto_desde_fact_compras_linea() -> None:
    texto = _plano(_compras()["fact_compras_linea"]["descripcion"])
    assert "albaran_linea_id" in texto and "linea_id" in texto
    assert "tipo_doc" in texto and "'ALBARAN'" in texto


@pytest.mark.parametrize("tabla", ["factura_lineas", "fact_compras_linea"])
def test_f172_r15_sumar_el_grupo_6_de_las_facturas_no_da_el_gasto(tabla: str) -> None:
    texto = _plano(_columna(tabla, "codigo_cuenta_linea")["significado"])
    assert "sumar el grupo 6 de las facturas no da el gasto" in texto.lower()


# ===========================================================================
# R16 · el nombre enmascarado en CR y CP, por qué y dónde está abierto
# ===========================================================================


@pytest.mark.parametrize("tabla", TABLAS)
def test_f172_r16_el_nombre_de_la_cuenta_enmascarado_y_donde_esta_abierto(tabla: str) -> None:
    texto = _plano(_columna(tabla, "nombre_cuenta_linea")["significado"])
    assert TEXTO_CUENTA_ENMASCARADA in texto
    assert "F-135" in texto and "personal" in texto
    assert "contabilidad_restringida.plan_cuentas" in texto
    assert "nombre_cuenta" in texto and "cuenta_id" in texto


@pytest.mark.parametrize("tabla", TABLAS)
def test_f172_r16_el_nombre_de_la_analitica_enmascarado_y_donde_esta_abierto(tabla: str) -> None:
    texto = _plano(_columna(tabla, "nombre_cuenta_analitica_linea")["significado"])
    assert TEXTO_CUENTA_ENMASCARADA in texto
    assert "F-127" in texto and "trabajador" in texto
    assert "maestro.cuentas_analiticas" in texto and "descripcion_cuenta" in texto
    assert "F-167" in texto, "la dependencia de D7"


# ===========================================================================
# R17 · la cuenta de cabecera del albarán
# ===========================================================================


def test_f172_r17_la_cuenta_de_cabecera_manda_a_la_de_la_linea() -> None:
    texto = _plano(_columna("albaranes", "cuenta_contable")["significado"])
    assert "CABECERA" in texto and "proveedor" in texto
    assert "compras.albaran_lineas.codigo_cuenta_linea" in texto


def test_f172_la_pregunta_de_antonio_en_tercera_posicion() -> None:
    preguntas = _compras()["albaran_lineas"]["ejemplos_preguntas"]
    assert preguntas[2] == "Albaranes contabilizados o facturados de 2026 por cuenta del grupo 6"


# ===========================================================================
# R18 · la versión del diccionario
# ===========================================================================


@cache
def _global_de_main() -> str | None:
    try:
        r = subprocess.run(
            ["git", "show", "main:config/diccionario/00_global.yaml"],
            cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
            timeout=escalar_timeout(30),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def test_f172_r18_version_la_siguiente_a_la_de_main() -> None:
    """Antes del merge, la de `main` + 1; después, no bajar de ella (F-128)."""
    texto_main = _global_de_main()
    if texto_main is None:
        pytest.skip("sin git o sin rama main: no se puede comparar")
    version_main = int(yaml.safe_load(texto_main)["version"])
    actual = int(yaml.safe_load(GLOBAL.read_text(encoding="utf-8"))["version"])
    if "(F-172, " in texto_main:
        assert actual >= version_main
    else:
        assert actual == version_main + 1


def test_f172_r18_historia_de_la_version() -> None:
    texto = GLOBAL.read_text(encoding="utf-8")
    actual = int(yaml.safe_load(texto)["version"])
    entradas = re.findall(r"^# version (\d+) \(F-172, ", texto, flags=re.MULTILINE)
    assert len(entradas) == 1 and int(entradas[0]) <= actual, entradas


def test_f172_r18_sin_regla_dura_nueva() -> None:
    texto_main = _global_de_main()
    if texto_main is None:
        pytest.skip("sin git o sin rama main: no se puede comparar")
    if "(F-172, " in texto_main:
        pytest.skip("F-172 ya está en main: la comparación ya no aplica")
    de_main = {r["codigo"] for r in yaml.safe_load(texto_main)["reglas"]}
    actual = {r["codigo"] for r in yaml.safe_load(GLOBAL.read_text(encoding="utf-8"))["reglas"]}
    assert actual == de_main


# ===========================================================================
# R21 · ARCHITECTURE.md y el mapa de CLAUDE.md
# ===========================================================================


def _parrafos_f172(ruta: Path) -> str:
    texto = ruta.read_text(encoding="utf-8")
    return _plano(" ".join(p for p in re.split(r"\n[ \t]*\n", texto) if "F-172" in p))


def test_f172_r21_architecture_explica_cabecera_puente_mascaras_y_nombre_abierto() -> None:
    texto = _parrafos_f172(RAIZ / "docs" / "ARCHITECTURE.md")
    for frase in (
        "cabecera", "PUENTE", "albaran_linea_id", TEXTO_CUENTA_ENMASCARADA, "CR", "CP",
        "contabilidad_restringida.plan_cuentas", "maestro.cuentas_analiticas", "F-167",
    ):
        assert frase in texto, frase


def test_f172_r21_el_mapa_de_claude_md_nombra_las_columnas() -> None:
    texto = _parrafos_f172(RAIZ / "CLAUDE.md")
    assert "cuenta_linea_id" in texto or "cuenta_linea_*" in texto
    assert "albaran_linea_id" in texto


# ===========================================================================
# R22 · el documento del ecosistema
# ===========================================================================


def test_f172_r22_azure_apps_describe_las_columnas_nuevas() -> None:
    if not AZURE_APPS.is_file():
        pytest.skip("azure-apps no está al lado de este repositorio")
    texto = AZURE_APPS.read_text(encoding="utf-8")
    assert "F-172" in texto
    seccion = _plano(texto[texto.index("F-172") - 200 :])
    for palabra in (*COLUMNAS_F172, "albaran_linea_id", "fact_compras_linea",
                    "contrato_lineas", "albaran_lineas", "factura_lineas"):
        assert palabra in seccion, palabra
    assert "no se mueve" in seccion.lower() or "ninguna columna" in seccion.lower()
