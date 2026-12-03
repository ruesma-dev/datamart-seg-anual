# etl_sigrid/infrastructure/diccionario/derivacion_sql.py
"""
Lo que nuestro SQL dice del origen: la derivación de los puntos 3 y 4 de
`R-SIGRID-CON`.

Nació dentro de `tests/test_f006_fuente_que_gobierna.py` (F-006, R9) y se mudó
aquí en F-173 para que la usen DOS consumidores sin copiarla: el test que
comprueba que la regla del diccionario declara exactamente lo derivado, y el
generador de `azure-apps/sigrid_conocimiento/datamart_*.yaml`, que se niega a
publicar la regla si su lista no casa con este barrido.

Por qué el SQL y no `sigrid_tablas.md`: nuestro SQL no correría contra una
columna inexistente, así que cada `alias.campo` que aparece en él es una
columna real de Sigrid. El catálogo en PDF no se deja segmentar (la cabecera
del test lo cuenta).
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

#: Carpeta del SQL del ETL: la fuente que gobierna qué campos propios se leen.
DIR_SQL = Path(__file__).resolve().parents[1] / "postgres" / "sql"

#: Los campos cuyo «¿vive en `con` o en la tabla específica?» es la duda que
#: `R-SIGRID-CON` existe para resolver.
CAMPOS_DEL_PATRON = ("cod", "res", "fec", "raz", "cif")

#: Palabras que nunca son un alias, aunque sigan a `raw.<tabla>`.
_NO_SON_ALIAS = frozenset(
    {"ON", "WHERE", "LEFT", "RIGHT", "FULL", "JOIN", "INNER", "OUTER", "CROSS",
     "GROUP", "ORDER", "UNION", "SELECT", "AND", "OR", "USING", "LIMIT", "HAVING",
     "WITH", "AS", "SET", "VALUES", "RETURNING"}
)


def sentencias(sql: str) -> list[str]:
    """Trocea un fichero SQL en sentencias, que es el ámbito de un alias.

    Con un mapa alias→tabla POR FICHERO, las tres tablas de línea de
    `compras/01_documentos.sql`, que comparten el alias `l`, se pisaban y
    `ctrpro.res` y `dcapro.res` desaparecían de la derivación (F-006).
    """
    limpio = re.sub(r"--[^\n]*", " ", sql)
    return [s for s in limpio.split(";") if s.strip()]


def alias_de_raw(sentencia: str) -> dict[str, str]:
    """Alias → tabla de `raw` dentro de UNA sentencia."""
    alias: dict[str, str] = {}
    for m in re.finditer(r"\braw\.(\w+)\s+(?:AS\s+)?(\w+)\b", sentencia, re.IGNORECASE):
        if m.group(2).upper() in _NO_SON_ALIAS:
            continue
        alias[m.group(2)] = m.group(1).lower()
    return alias


@lru_cache(maxsize=4)
def campos_propios_usados(dir_sql: Path = DIR_SQL) -> dict[str, tuple[str, ...]]:
    """Por tabla de Sigrid, qué campos propios lee nuestro SQL directamente."""
    usos: dict[str, set[str]] = {}
    for fichero in sorted(dir_sql.rglob("*.sql")):
        for sentencia in sentencias(fichero.read_text(encoding="utf-8")):
            for al, tabla in alias_de_raw(sentencia).items():
                for campo in CAMPOS_DEL_PATRON:
                    if re.search(rf"\b{re.escape(al)}\.{campo}\b", sentencia):
                        usos.setdefault(tabla, set()).add(campo)
    usos.pop("con", None)
    return {t: tuple(sorted(c)) for t, c in sorted(usos.items())}


@lru_cache(maxsize=4)
def tablas_sin_relacion_con_con(dir_sql: Path = DIR_SQL) -> tuple[str, ...]:
    """Tablas de Sigrid que ningún SQL nuestro une con `con`.

    Para ellas el JOIN que sugiere la regla **no existe**, así que decirles «une
    con `con` para tener el nombre» las manda a un sitio inexistente.
    """
    usadas: set[str] = set()
    con_con: set[str] = set()
    for fichero in sorted(dir_sql.rglob("*.sql")):
        texto = re.sub(r"--[^\n]*", " ", fichero.read_text(encoding="utf-8"))
        tablas = {m.group(1).lower() for m in re.finditer(r"\braw\.(\w+)\b", texto)}
        usadas |= tablas
        if "con" in tablas:
            con_con |= tablas
    return tuple(sorted(usadas - con_con - {"con"}))


def campos_declarados(texto_regla: str) -> dict[str, tuple[str, ...]]:
    """El mapa tabla -> campos que el punto 3 de la regla publica.

    Se lee de la forma `` `tabla.campo` ``. `con.res` se menciona al cierre de
    la regla como el nombre legible: es otra afirmación, no una excepción del
    punto 3, y se descarta.
    """
    mapa: dict[str, set[str]] = {}
    for tabla, campo in re.findall(r"`(\w+)\.(\w+)`", texto_regla):
        if campo in CAMPOS_DEL_PATRON and tabla != "con":
            mapa.setdefault(tabla, set()).add(campo)
    return {t: tuple(sorted(c)) for t, c in mapa.items()}


def tablas_sueltas_no_avisadas(texto_regla: str, dir_sql: Path = DIR_SQL) -> list[str]:
    """Las tablas que no cuelgan de `con` y el punto 4 de la regla no nombra."""
    return [t for t in tablas_sin_relacion_con_con(dir_sql) if f"`{t}`" not in texto_regla]
