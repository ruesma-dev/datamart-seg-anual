# tests/test_f176_sql.py
"""
F-176 · El SQL del historial de procesos de los efectos, sobre su TEXTO.

Los SQL construyen tablas en un Postgres compartido con producción, así que
aquí no se ejecutan: se leen. Mismo criterio que `tests/test_f037_sql.py` y
`tests/test_f085_sql.py`.

LO QUE ESTE FICHERO DEFIENDE, por orden de lo que costaría un error:

1. **Ningún paso de un efecto de personal llega a `tesoreria.efecto_procesos`**
   (R2, R6, R7): la general se hereda de `tesoreria.efectos` por JOIN y la
   guarda `DO` lo comprueba con tres cuentas antes de publicar.
2. **El criterio de personal no se copia** (R3): ni `03b` ni `03c` escriben la
   regex de cuentas, `natide` ni los tipos 43 y 306.
3. **Los literales de cada paso son los de F-085** (R13, R14): la hora, el
   login y el orden de la cadena, comparados con `domain/documento_procesos.py`.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest

from etl_sigrid.domain import efecto_procesos as dom

RAIZ = Path(__file__).resolve().parents[1]
DIRECTORIO_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
DIR_TESORERIA = DIRECTORIO_SQL / "tesoreria"
RUTA_SETUP = DIR_TESORERIA / "00_setup.sql"
RUTA_COMPLETO = DIR_TESORERIA / "03b_efecto_procesos_completo.sql"
RUTA_GENERAL = DIR_TESORERIA / "03c_efecto_procesos_general.sql"
RUTA_PROCESOS_F085 = DIRECTORIO_SQL / "compras" / "12_documento_procesos.sql"

TABLA_COMPLETA = f"{dom.ESQUEMA_RESTRINGIDO}.efecto_procesos"
TABLA_GENERAL = f"{dom.ESQUEMA_GENERAL}.efecto_procesos"

#: Las columnas de R9, en su orden. La restringida lleva además `restringido`.
COLUMNAS_GENERAL = (
    "paso_id", "efecto_id", "sentido", "codigo_efecto",
    "proceso_id", "proceso",
    "estado_origen_id", "estado_origen_codigo", "estado_origen",
    "estado_destino_id", "estado_destino_codigo", "estado_destino",
    "usuario", "nombre_usuario", "fecha", "hora", "momento",
    "asiento_id", "orden", "es_ultimo", "encaja_con_anterior",
    "dias_desde_anterior",
)
COLUMNAS_COMPLETO = (*COLUMNAS_GENERAL, "restringido")


@cache
def _sql(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _sin_comentarios(texto: str) -> str:
    """El texto ejecutable: sin comentarios `--` (de línea o al final de una)."""
    return "\n".join(re.sub(r"--.*$", "", linea) for linea in texto.splitlines())


def _compacto(texto: str) -> str:
    return re.sub(r"\s+", " ", _sin_comentarios(texto)).strip()


def _ejecutable(ruta: Path) -> str:
    return _compacto(_sql(ruta))


def _sin_comment_on(ruta: Path) -> str:
    """El ejecutable sin las sentencias `COMMENT ON ... IS '...';` (prosa)."""
    return re.sub(r"COMMENT ON .*?';", "", _ejecutable(ruta))


def _cuerpo_tabla(tabla: str) -> str:
    m = re.search(
        rf"CREATE TABLE IF NOT EXISTS {re.escape(tabla)} \((.*?)\);", _ejecutable(RUTA_SETUP)
    )
    assert m, f"falta el CREATE TABLE IF NOT EXISTS de {tabla} en 00_setup.sql (R16)"
    return m.group(1)


def _columnas_de_tabla(tabla: str) -> list[str]:
    columnas = []
    for trozo in re.split(r",(?![^()]*\))", _cuerpo_tabla(tabla)):
        nombre = trozo.strip().split(" ")[0]
        if nombre and nombre.upper() != "PRIMARY":
            columnas.append(nombre)
    return columnas


# ===========================================================================
# R9, R16 · las dos tablas, en `00_setup.sql`, sin DROP
# ===========================================================================

@pytest.mark.parametrize(
    ("tabla", "columnas"),
    [(TABLA_COMPLETA, COLUMNAS_COMPLETO), (TABLA_GENERAL, COLUMNAS_GENERAL)],
    ids=["completa", "general"],
)
def test_f176_r9_columnas_en_su_orden(tabla: str, columnas: tuple) -> None:
    assert _columnas_de_tabla(tabla) == list(columnas)


@pytest.mark.parametrize("tabla", [TABLA_COMPLETA, TABLA_GENERAL])
def test_f176_r9_la_clave_es_el_paso(tabla: str) -> None:
    cuerpo = _cuerpo_tabla(tabla)
    assert re.match(r"\s*paso_id INTEGER PRIMARY KEY,", cuerpo), "clave `paso_id` (R9)"
    assert cuerpo.count("PRIMARY KEY") == 1


def test_f176_r9_tipos_iguales_en_completa_y_general() -> None:
    """La general es la completa sin `restringido`: mismos tipos, mismo orden."""
    completa = _cuerpo_tabla(TABLA_COMPLETA)
    general = _cuerpo_tabla(TABLA_GENERAL)
    corte = completa.index(", restringido ")
    assert completa[:corte].strip() == general.strip()
    assert completa[corte:].strip() == ", restringido BOOLEAN NOT NULL"


def test_f176_r9_los_tipos_de_la_cartera() -> None:
    """`sentido` y `codigo_efecto` con los tipos de `tesoreria.efectos`."""
    cuerpo = _cuerpo_tabla(TABLA_GENERAL)
    for fragmento in (
        "efecto_id INTEGER NOT NULL",
        "sentido VARCHAR(5) NOT NULL",
        "codigo_efecto VARCHAR(24)",
        "fecha DATE",
        "hora TIME",
        "momento TIMESTAMP",
        "orden INTEGER NOT NULL",
        "es_ultimo BOOLEAN NOT NULL",
        "encaja_con_anterior BOOLEAN",
        "dias_desde_anterior NUMERIC",
    ):
        assert fragmento in cuerpo, f"falta «{fragmento}» (R9)"


@pytest.mark.parametrize("tabla", [TABLA_COMPLETA, TABLA_GENERAL])
@pytest.mark.parametrize("columnas", ["efecto_id, orden", "usuario", "fecha"])
def test_f176_r16_los_indices(tabla: str, columnas: str) -> None:
    assert re.search(
        rf"CREATE INDEX IF NOT EXISTS \w+ ON {re.escape(tabla)} \({columnas}\);",
        _ejecutable(RUTA_SETUP),
    ), f"{tabla} necesita índice en ({columnas}) (R16)"


def test_f176_r16_los_nombres_de_indice_no_se_repiten() -> None:
    nombres = re.findall(r"CREATE INDEX IF NOT EXISTS (\w+) ON", _ejecutable(RUTA_SETUP))
    assert len(nombres) == len(set(nombres)), "un índice repetido no se crearía (R16)"


def test_f176_r16_las_tablas_van_tras_los_recuentos() -> None:
    """Bloque nuevo tras `efectos_restringidos_mes` y delante de F-140."""
    compacto = _ejecutable(RUTA_SETUP)
    i_mes = compacto.index("CREATE TABLE IF NOT EXISTS tesoreria.efectos_restringidos_mes (")
    i_completa = compacto.index(f"CREATE TABLE IF NOT EXISTS {TABLA_COMPLETA} (")
    i_general = compacto.index(f"CREATE TABLE IF NOT EXISTS {TABLA_GENERAL} (")
    i_f140 = compacto.index("CREATE OR REPLACE FUNCTION tesoreria.fn_plazo_reconocido(")
    assert i_mes < i_completa < i_general < i_f140


def test_f176_r16_la_cabecera_del_setup_cuenta_cinco_tablas() -> None:
    cabecera = _sql(RUTA_SETUP).split("CREATE SCHEMA", 1)[0]
    assert "Cinco tablas" in cabecera and "Tres tablas" not in cabecera
    assert "03b_efecto_procesos_completo.sql" in cabecera
    assert "03c_efecto_procesos_general.sql" in cabecera


def test_f176_r16_el_setup_no_dropea_ni_concede() -> None:
    ejecutable = _ejecutable(RUTA_SETUP).upper()
    assert "DROP TABLE" not in ejecutable
    assert not re.search(r"\bGRANT\b|\bREVOKE\b", ejecutable)


# ===========================================================================
# R18 · las dos tablas caen en sus esquemas, con su régimen de permisos
# ===========================================================================

def _lista(valor: str) -> set[str]:
    return {e.strip() for e in valor.split(",") if e.strip()}


def test_f176_r18_las_tablas_estan_en_sus_dos_esquemas_y_en_ninguno_mas() -> None:
    creadas = set(re.findall(
        r"CREATE TABLE IF NOT EXISTS (\w+)\.efecto_procesos \(", _ejecutable(RUTA_SETUP)
    ))
    assert creadas == {dom.ESQUEMA_GENERAL, dom.ESQUEMA_RESTRINGIDO}


def test_f176_r18_el_regimen_de_los_dos_esquemas_no_cambia() -> None:
    """`tesoreria` al estándar, `tesoreria_restringida` vetada al estándar y del
    autorizado; los perfiles restringido, administrativo y postventa no leen
    ninguna de las dos (el administrativo es el restringido más columnas de
    `personal`)."""
    from config import settings as s

    consumo = _lista(s.DEFAULT_CONSUMPTION_SCHEMAS)
    vetados = _lista(s.DEFAULT_VETOED_SCHEMAS)
    autorizado = _lista(s.DEFAULT_RESTRICTED_SCHEMAS)
    assert dom.ESQUEMA_GENERAL in consumo and dom.ESQUEMA_GENERAL not in vetados
    assert dom.ESQUEMA_RESTRINGIDO in vetados and dom.ESQUEMA_RESTRINGIDO in autorizado
    assert dom.ESQUEMA_RESTRINGIDO not in consumo
    for perfil in (s.DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS, s.DEFAULT_PERFIL_POSTVENTA_SCHEMAS):
        assert not _lista(perfil) & {dom.ESQUEMA_GENERAL, dom.ESQUEMA_RESTRINGIDO}


def test_f176_r18_ni_grants_ni_settings_nombran_el_historial() -> None:
    """R18: no se tocan; el régimen les llega por esquema, no por objeto."""
    for ruta in (
        RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "grants.py",
        RAIZ / "config" / "settings.py",
    ):
        assert "efecto_procesos" not in ruta.read_text(encoding="utf-8"), ruta.name
