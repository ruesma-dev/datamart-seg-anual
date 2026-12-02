# tests/test_f171_diccionario.py
"""
F-171 · El perfil ADMINISTRATIVO en el diccionario y en la documentación (R18-R20).

R18: las cuatro fichas de `personal` dicen qué columnas lee (la lista de R2, la MISMA constante
que concede el paso) y la de `cantidad`, la dedicación. R19: `R-PERFILES` nombra el quinto
perfil y su orden. R20: ARCHITECTURE, runbook §16 y `azure-apps` describen el perfil.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

RAIZ = Path(__file__).resolve().parents[1]
DIR_DICC = RAIZ / "config" / "diccionario"
GRUPO = "sigrid_dm_perfil_administrativo_ro"
LOGIN = "mcp_sigrid_dm_administrativo"
AVISO_ADMIN = "**El perfil administrativo (F-171) lee SOLO estas columnas**"


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto)


@cache
def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DIR_DICC / nombre).read_text(encoding="utf-8"))


def _regla(codigo: str) -> dict:
    (regla,) = [r for r in _yaml("00_global.yaml")["reglas"] if r["codigo"] == codigo]
    return regla


def _azure_apps() -> Path | None:
    """`azure-apps/` es hermano del repositorio; desde un worktree, de un ancestro."""
    for padre in RAIZ.parents:
        candidato = padre / "azure-apps" / "datamart_seg_anual.md"
        if candidato.exists():
            return candidato
    return None


# ---------------------------------------------------------------------------
# R18 · Las fichas
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("objeto", "columnas"), COLUMNAS_ADMINISTRATIVO)
def test_f171_r18_la_ficha_dice_que_columnas_lee_y_que_no_se_rodea(objeto, columnas) -> None:
    descripcion = _yaml("personal.yaml")["objetos"][objeto]["descripcion"]
    parrafos = [_plano(p) for p in descripcion.split("\n") if p.strip()]
    assert parrafos[0].startswith("**No disponible para el perfil restringido**"), (
        "el aviso del restringido sigue el primero (F-141)")
    assert parrafos[1].startswith(AVISO_ADMIN), "el del administrativo, justo detrás"
    lista = parrafos[1].split("**:", 1)[1].split(";", 1)[0]
    assert re.findall(r"`([^`]+)`", lista) == list(columnas), "la lista de R2, en su orden"
    for termino in ("`SELECT *`", "«permission denied»", "no se rodea"):
        assert termino in parrafos[1], termino


def test_f171_r18_ninguna_otra_ficha_lleva_el_aviso_del_administrativo() -> None:
    con_aviso = set()
    for ruta in sorted(DIR_DICC.glob("*.yaml")):
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        for objeto, ficha in (datos.get("objetos") or {}).items():
            if AVISO_ADMIN in str(ficha.get("descripcion", "")):
                con_aviso.add((ruta.name, objeto))
    assert con_aviso == {("personal.yaml", o) for o, _ in COLUMNAS_ADMINISTRATIVO}


def _columna_partes_lineas(columna: str) -> str:
    return _plano(_yaml("personal.yaml")["objetos"]["partes_lineas"]["columnas"][columna][
        "significado"])


def test_f171_r18_cantidad_en_mes_es_la_fraccion_del_mes_dedicada() -> None:
    texto = _columna_partes_lineas("cantidad")
    assert "en `MES` es la FRACCION DEL MES dedicada a la obra" in texto
    assert "porcentaje de dedicacion" in texto
    assert "En `HORA` son horas" in texto


def test_f171_r18_d4b_y_d6b_se_declaran_en_tipo_hora_y_partida() -> None:
    """D4 b y D6 b (humano, 2026-11-26): ve el motivo de las ausencias e infiere el coste."""
    tipo_hora = _columna_partes_lineas("tipo_hora")
    assert "administrativo la ve (F-171)" in tipo_hora and "ausencia" in tipo_hora
    partida = _columna_partes_lineas("partida_id")
    assert "administrativo la ve (F-171)" in partida and "se infiere" in partida
    ficha = _plano(_yaml("personal.yaml")["objetos"]["partes_lineas"]["descripcion"])
    assert "el coste de una persona se infiere" in ficha and "2026-11-26" in ficha


# ---------------------------------------------------------------------------
# R19 · R-PERFILES y la versión
# ---------------------------------------------------------------------------


def test_f171_r19_la_regla_nombra_el_quinto_perfil_y_su_orden() -> None:
    regla = _regla("R-PERFILES")
    texto = _plano(regla["regla"])
    assert texto.startswith("Cinco perfiles:")
    assert "ESTANDAR ⊃ ADMINISTRATIVO ⊃ RESTRINGIDO" in texto
    assert "TOTAL ⊃ ESTANDAR ⊃ RESTRINGIDO" in texto, "lo de F-141 no cambia"
    assert "no comparable con ADMINISTRATIVO" in texto.split("POSTVENTA", 1)[1].split(".", 1)[0]
    admin = texto.split("ADMINISTRATIVO:", 1)[1].split("«restringida»", 1)[0]
    for termino in ("`personal`", "solo las columnas de su ficha", "tipo de hora", "partida",
                    "`SELECT *` falla"):
        assert termino in admin, termino
    assert "F-171" in regla["motivo"]
    assert regla["entrega"] == "entera" and regla["severidad"] == "bloqueante"


def test_f171_r19_el_resumen_cabe_y_nombra_al_administrativo() -> None:
    resumen = _plano(_regla("R-PERFILES")["resumen"])
    assert 40 <= len(resumen) <= 250, len(resumen)
    assert "Administrativo: solo las columnas que nombra la ficha en `personal`" in resumen


def test_f171_r19_regla_y_motivo_siguen_cortos() -> None:
    """La cota de F-147 (`test_f147_contenido`): se sirve entera en cada conversación."""
    regla = _regla("R-PERFILES")
    assert len(_plano(regla["regla"])) + len(_plano(regla["motivo"])) <= 1_000


def test_f171_r19_la_version_sube_en_uno_con_su_historia() -> None:
    """F-171 dejó la v84. Desde F-172 (v85) la versión sigue subiendo: aquí basta con
    no bajar de 84 y con que la entrada de F-171 siga entre la 83 y la 85 (la lección
    de F-141/F-144: un `== 84` pone en rojo la feature siguiente)."""
    texto = (DIR_DICC / "00_global.yaml").read_text(encoding="utf-8")
    assert _yaml("00_global.yaml")["version"] >= 84
    historia = texto.split("\n# version 85", 1)[0].rsplit("# version 83", 1)[1]
    assert "# version 84 (F-171, 2026-11-26)" in historia


# ---------------------------------------------------------------------------
# R20 · Documentación
# ---------------------------------------------------------------------------


def _arquitectura() -> str:
    return (RAIZ / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")


def test_f171_r20_arquitectura_once_roles_y_el_bloque_del_paso() -> None:
    texto = _arquitectura()
    assert "**Once roles.**" in texto and "**Siete roles.**" not in texto
    roles = texto.split("**Once roles.**", 1)[1].split("\n- **", 1)[0]
    for cosa in (GRUPO, LOGIN, "pg-password-administrativo", "sigrid_dm_perfil_postventa_ro",
                 "mcp_sigrid_dm_postventa", "F-171"):
        assert cosa in roles, cosa
    bloque = texto.split("**El perfil administrativo en `apply_grants`, desde F-171.**", 1)[1]
    bloque = _plano(bloque.split("\n- **", 1)[0])
    for cosa in ("PG_PERFIL_ADMINISTRATIVO_GROUP", "PG_PERFIL_ADMINISTRATIVO_LOGIN",
                 "COLUMNAS_ADMINISTRATIVO", "columnas_administrativo",
                 "verificacion_administrativo", "has_any_column_privilege", "5 septies",
                 "DESPUÉS del veto"):
        assert cosa in bloque, f"el bloque no explica {cosa}"


def _seccion_16() -> str:
    texto = (RAIZ / "docs" / "runbook_postgres_azure.md").read_text(encoding="utf-8")
    inicio = texto.index("## 16. ")
    fin = texto.find("\n## ", inicio + 5)
    return texto[inicio: fin if fin > 0 else len(texto)]


def test_f171_r20_runbook_alta_comprobacion_y_vuelta_atras() -> None:
    seccion = _seccion_16()
    assert "F-171" in seccion.split("\n", 1)[0]
    for cosa in ("ADMINISTRATIVO_PWD", "pg-password-administrativo", "02_roles.sql",
                 "permission denied", "SELECT *", "Vuelta atrás", f"DROP OWNED BY {GRUPO}",
                 f"DROP ROLE IF EXISTS {LOGIN}", f"DROP ROLE IF EXISTS {GRUPO}"):
        assert cosa in seccion, cosa
    vuelta = seccion.split("Vuelta atrás", 1)[1]
    assert vuelta.index(f"DROP ROLE IF EXISTS {LOGIN}") < vuelta.index(
        f"DROP ROLE IF EXISTS {GRUPO}"), "el login antes que el grupo"


def test_f171_r20_el_runbook_no_trae_secretos() -> None:
    seccion = _seccion_16()
    assert not re.search(r"PASSWORD\s+'[^':]", seccion), "ninguna contraseña literal"
    assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", seccion), "ninguna IP"


def test_f171_r20_azure_apps_lleva_el_contrato_a1_a8() -> None:
    ruta = _azure_apps()
    if ruta is None:
        pytest.skip("azure-apps no está al lado del repositorio")
    texto = ruta.read_text(encoding="utf-8")
    inicio = texto.index("### El perfil administrativo")
    seccion = _plano(texto[inicio: texto.find("\n### ", inicio + 5)])
    for cosa in (LOGIN, GRUPO, "pg-password-administrativo", "F-171",
                 "has_any_column_privilege", "has_column_privilege", "desplegado y verificado"):
        assert cosa in seccion, cosa
    for n in range(1, 9):
        assert f"**A{n}." in seccion, f"falta A{n}"
    assert LOGIN in texto[:inicio], (
        "la tabla de perfiles, arriba, también lo nombra")
