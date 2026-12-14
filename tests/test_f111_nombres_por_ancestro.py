# tests/test_f111_nombres_por_ancestro.py
"""
F-111 · El nombre de cada escalón sale del ANCESTRO REAL, no del código.

F-109 midió que `(obra_id, codigo_partida)` no es único ni dentro de la obra, y
dos vistas seguían resolviendo el NOMBRE de un capítulo por ese par con
`MAX(descripcion_corta)`: el árbol de niveles (`mart/05b_...`) y las dos vistas
de indirectos de `cierre/04_views_detalle.sql`. Medido el 2026-09-26: 10.560
filas de la vista de niveles enseñaban el nombre de otra partida (0626 `CD` salía
«INSTALACIONES» y es «COSTES DIRECTOS»).

Mismo patrón que F-052: la regla se escribe en Python puro
(`etl_sigrid/domain/nombres_arbol.py`) y se prueba con fixtures; el SQL se
comprueba sobre su texto. Ningún test toca red ni base de datos; la comparación
contra la base viva es la verificación MANUAL R19 (`progress/impl_F-111.md`).

Decisiones del humano (2026-09-26 y 2026-11-26, `design.md` §12): D1 (a) las
fases de la 0444 y la 0517 siguen fundidas por código en indirectos; D2 (a) un
grupo que funde nodos de nombre distinto los enseña todos unidos por « / »; D3
(a) recursivo con tope 40; D5 (a) la versión del diccionario es la siguiente
libre de `main` (v90).
"""

from __future__ import annotations

import hashlib
import importlib
import re
import unicodedata
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain.arbol_partidas import SEPARADOR_DE_RUTA, TOPE_DE_PROFUNDIDAD
from etl_sigrid.domain.diccionario import derivar_avisos
from etl_sigrid.infrastructure.diccionario.cargador_yaml import cargar_diccionario

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
SQL_NIVELES = DIR_SQL / "mart" / "05b_view_dim_partida_niveles.sql"
SQL_CIERRE = DIR_SQL / "cierre" / "04_views_detalle.sql"
DIR_DICCIONARIO = RAIZ / "config" / "diccionario"
DOC_ARQUITECTURA = RAIZ / "docs" / "ARCHITECTURE.md"
TEST_F109 = RAIZ / "tests" / "test_f109_partidas_codigo.py"

CODIGO_REGLA = "R-PARTIDA-CODIGO-NO-UNICO"
VISTA_DIM_CI = "cierre.v_pbi_dim_subcategoria_ci"
VISTA_DETALLE_CI = "cierre.v_pbi_cierre_indirectos_detalle"
VISTA_NIVELES = "mart.v_pbi_dim_partida_niveles"

#: D5: `main` estaba en la v89 al empezar F-111 (F-169). Si otra feature fusiona
#: antes, F-111 toma la siguiente libre y este suelo sigue valiendo.
VERSION_MAIN_AL_EMPEZAR = 89


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def _dominio():
    """El módulo nuevo, importado al usarlo: en la fase RED no existe y cada test
    tiene que fallar por sí mismo, no la colección entera."""
    return importlib.import_module("etl_sigrid.domain.nombres_arbol")


def _sin_comentarios(sql: str) -> str:
    """El SQL sin comentarios `--`: lo que el texto PROHÍBE no puede esconderse ni
    aparecer en la prosa de la cabecera, que sí puede contar el antes."""
    return "\n".join(linea.split("--", 1)[0] for linea in sql.splitlines())


def _normaliza(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


@cache
def _niveles() -> str:
    return _sin_comentarios(SQL_NIVELES.read_text(encoding="utf-8"))


@cache
def _cierre() -> str:
    return _sin_comentarios(SQL_CIERRE.read_text(encoding="utf-8"))


def _vista(texto: str, nombre: str) -> str:
    """De `CREATE VIEW <nombre> AS` a su `COMMENT ON VIEW`."""
    inicio = texto.index(f"CREATE VIEW {nombre} AS")
    return texto[inicio : texto.index(f"COMMENT ON VIEW {nombre}", inicio)]


def _cte(texto: str, nombre: str) -> str:
    """El cuerpo de un CTE `nombre AS ( ... )`, con los paréntesis emparejados."""
    m = re.search(rf"(?:\bWITH\s+(?:RECURSIVE\s+)?|,\s*|^\s*){nombre}\s+AS\s*\(", texto, re.M)
    assert m is not None, f"no hay CTE `{nombre}`"
    profundidad, i = 1, m.end()
    while profundidad:
        profundidad += {"(": 1, ")": -1}.get(texto[i], 0)
        i += 1
    return texto[m.end() : i - 1]


def _huella(sql: str) -> str:
    return hashlib.sha256(_normaliza(sql).encode("utf-8")).hexdigest()[:16]


def _partir_select(lista: str) -> list[str]:
    """Las expresiones de una lista de `SELECT`, partidas por las comas de primer
    nivel (las de dentro de paréntesis o corchetes no cuentan)."""
    trozos, nivel, actual = [], 0, []
    for c in lista:
        if c in "([":
            nivel += 1
        elif c in ")]":
            nivel -= 1
        if c == "," and nivel == 0:
            trozos.append("".join(actual).strip())
            actual = []
        else:
            actual.append(c)
    trozos.append("".join(actual).strip())
    return trozos


def _nombre_de_salida(expresion: str) -> str:
    m = re.search(r"\bAS\s+(\w+)\s*$", expresion, re.I)
    if m:
        return m.group(1)
    return re.sub(r"^\w+\.", "", expresion.strip())


def _select_final(vista: str) -> list[str]:
    """Las columnas de salida del `SELECT` final de una vista (el último `SELECT`
    de primer nivel, el que no va dentro de un CTE)."""
    nivel, ultimo = 0, None
    for m in re.finditer(r"[()]|\bSELECT\b|\bFROM\b", vista):
        token = m.group(0)
        if token == "(":
            nivel += 1
        elif token == ")":
            nivel -= 1
        elif token == "SELECT" and nivel == 0:
            ultimo = m.end()
    assert ultimo is not None
    resto = vista[ultimo:]
    nivel = 0
    for m in re.finditer(r"[()]|\bFROM\b", resto):
        if m.group(0) == "(":
            nivel += 1
        elif m.group(0) == ")":
            nivel -= 1
        elif nivel == 0:
            return [_nombre_de_salida(e) for e in _partir_select(resto[: m.start()])]
    raise AssertionError("el SELECT final no tiene FROM")


def _norm(texto: str | None) -> str:
    """Texto comparable de una ficha: sin tildes, sin `*` ni `` ` ``, en
    minúsculas y con los espacios colapsados (como en test_f109)."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", texto or "")
        if not unicodedata.combining(c)
    )
    limpio = sin_tildes.replace("*", "").replace("`", "").lower()
    return re.sub(r"\s+", " ", limpio).strip()


@cache
def _diccionario():
    dicc, _ = cargar_diccionario(DIR_DICCIONARIO)
    return dicc


def _columna(ficha: str, columna: str) -> str:
    objeto = _diccionario().por_nombre[ficha]
    for col in objeto.columnas:
        if col.nombre == columna:
            return _norm(col.significado)
    raise AssertionError(f"`{ficha}` no documenta la columna `{columna}`")


def _regla():
    regla = next((r for r in _diccionario().reglas if r.codigo == CODIGO_REGLA), None)
    assert regla is not None, f"00_global.yaml no declara `{CODIGO_REGLA}`"
    return regla


def _faltan(texto: str, *frases: str) -> list[str]:
    return [f for f in frases if _norm(f) not in texto]


# ---------------------------------------------------------------------------
# Fixtures: los casos medidos el 2026-09-26, en miniatura
# ---------------------------------------------------------------------------


def _nodo(pid, obra, ruta, padre, descripcion, categoria="CD"):
    codigo = ruta.split(SEPARADOR_DE_RUTA)[-1]
    return _dominio().NodoArbol(
        partida_id=pid, obra_id=obra, codigo=codigo, padre_id=padre,
        descripcion=descripcion, ruta=ruta, categoria=categoria,
    )


def _obra_0626():
    """Raíz `CD` «COSTES DIRECTOS» y OTRA partida `CD` «INSTALACIONES» bajo otra
    raíz: por (obra, código) con `MAX` salía «INSTALACIONES»."""
    return [
        _nodo(1, 626, "CD", None, "COSTES DIRECTOS"),
        _nodo(2, 626, "CD > 01", 1, "MOVIMIENTO DE TIERRAS"),
        _nodo(3, 626, "CD > 01 > 01.01", 2, "EXCAVACION"),
        _nodo(10, 626, "IN", None, "INSTALACIONES GENERALES", "OTRO"),
        _nodo(11, 626, "IN > CD", 10, "INSTALACIONES", "CD"),
    ]


def _obra_0404():
    """`CD > 6` es «FASE 6»; otro `6` de la obra (`CD > 5 > 6`) es «PARTICIONES»,
    y otro `1` (`CD > 1`) es «FASE 1»."""
    return [
        _nodo(1, 404, "CD", None, "COSTES DIRECTOS"),
        _nodo(2, 404, "CD > 6", 1, "FASE 6"),
        _nodo(3, 404, "CD > 6 > 1", 2, "ACTUACIONES PREVIAS"),
        _nodo(4, 404, "CD > 6 > 1 > 1.1", 3, "DEMOLICIONES"),
        _nodo(5, 404, "CD > 5", 1, "FASE 5"),
        _nodo(6, 404, "CD > 5 > 6", 5, "PARTICIONES"),
        _nodo(7, 404, "CD > 1", 1, "FASE 1"),
    ]


def _hermanas_homonimas():
    """Dos hermanas `01` bajo el mismo padre con nombres distintos: cada hija
    enseña el de SU padre."""
    return [
        _nodo(1, 7, "CD", None, "COSTES DIRECTOS"),
        _nodo(2, 7, "CD > 01", 1, "BLOQUE A"),
        _nodo(3, 7, "CD > 01", 1, "BLOQUE B"),
        _nodo(4, 7, "CD > 01 > 01.01", 2, "CIMENTACION A"),
        _nodo(5, 7, "CD > 01 > 01.01", 3, "CIMENTACION B"),
    ]


def _cadena(longitud: int, obra: int = 9):
    """Una rama lineal de `longitud` nodos (raíz incluida): `N0 > N1 > ...`."""
    nodos, ruta = [], ""
    for i in range(longitud):
        ruta = f"N{i}" if i == 0 else f"{ruta}{SEPARADOR_DE_RUTA}N{i}"
        nodos.append(_nodo(100 + i, obra, ruta, None if i == 0 else 100 + i - 1, f"NOMBRE {i}"))
    return nodos


def _obra_0444():
    """Dos raíces CI paralelas (`CI` y `CI-FII`) con capítulos homónimos, como la
    0444; una raíz ajena (`AVDA`) con un intermedio `CI`; y coste directo que no
    entra en el catálogo."""
    ci = "CI"
    return [
        _nodo(100, 444, "CI", None, "COSTES INDIRECTOS", ci),
        _nodo(101, 444, "CI > CI.1", 100, "PERSONAL", ci),
        _nodo(102, 444, "CI > CI.1 > CI.1.1", 101, "JEFE DE OBRA", ci),
        _nodo(103, 444, "CI > CI.1 > CI.1.1 > CI.1.1.01", 102, "NOMINA", ci),
        _nodo(104, 444, "CI > CI.6", 100, "MEDIO AMBIENTE", ci),
        _nodo(105, 444, "CI > CI.6 > CI.6.5", 104, "GESTION DE RESIDUOS", ci),
        _nodo(200, 444, "CI-FII", None, "COSTES INDIRECTOS FASE II", ci),
        _nodo(201, 444, "CI-FII > CI.1", 200, "PERSONAL DE OBRA", ci),
        _nodo(202, 444, "CI-FII > CI.1 > CI.1.1", 201, "JEFE DE OBRA (FASE II)", ci),
        _nodo(204, 444, "CI-FII > CI.6", 200, "MEDIO AMBIENTE", ci),
        _nodo(205, 444, "CI-FII > CI.6 > CI.6.5", 204, "TRATAMIENTO DE RESIDUOS-PROTECC M.A", ci),
        _nodo(206, 444, "CI-FII > CI.7", 200, "", ci),
        _nodo(207, 444, "CI-FII > CI.7 > CI.7.1", 206, None, ci),
        _nodo(300, 444, "CD", None, "COSTES DIRECTOS"),
        _nodo(301, 444, "CD > CI.1", 300, "OTRO NOMBRE QUE NO ES CI"),
        _nodo(400, 444, "AVDA", None, "AVENIDA", "OTRO"),
        _nodo(401, 444, "AVDA > CI", 400, "INDIRECTOS DE LA AVENIDA", ci),
        _nodo(402, 444, "AVDA > CI > CI.9", 401, "VIGILANCIA", ci),
    ]


# ---------------------------------------------------------------------------
# Árbol de partidas: la regla (R1-R3, R11, R12)
# ---------------------------------------------------------------------------


def test_f111_r1_el_nombre_sale_del_ancestro_y_no_del_codigo_0626() -> None:
    escalones = _dominio().escalones(_obra_0626())

    assert escalones[3][:3] == (
        "CD · COSTES DIRECTOS", "01 · MOVIMIENTO DE TIERRAS", "01.01 · EXCAVACION",
    )
    # La otra `CD` de la obra enseña SU nombre, y la raíz `CD` el suyo.
    assert escalones[11][:2] == ("IN · INSTALACIONES GENERALES", "CD · INSTALACIONES")
    assert escalones[1][0] == "CD · COSTES DIRECTOS"


def test_f111_r1_el_escalon_k_es_el_ancestro_de_profundidad_k_menos_1_0404() -> None:
    escalones = _dominio().escalones(_obra_0404())

    assert escalones[4] == (
        "CD · COSTES DIRECTOS", "6 · FASE 6", "1 · ACTUACIONES PREVIAS",
        "1.1 · DEMOLICIONES", None, None,
    )
    assert escalones[6] == ("CD · COSTES DIRECTOS", "5 · FASE 5", "6 · PARTICIONES", None, None, None)


def test_f111_r1_hermanas_homonimas_cada_hija_con_su_padre() -> None:
    escalones = _dominio().escalones(_hermanas_homonimas())

    assert escalones[4][1] == "01 · BLOQUE A"
    assert escalones[5][1] == "01 · BLOQUE B"
    assert escalones[4][2] == "01.01 · CIMENTACION A"
    assert escalones[5][2] == "01.01 · CIMENTACION B"


def test_f111_r2_formato_codigo_punto_nombre_y_null_si_la_rama_no_llega() -> None:
    nodos = [
        _nodo(1, 5, "CD", None, "COSTES DIRECTOS"),
        _nodo(2, 5, "CD > 01", 1, ""),
        _nodo(3, 5, "CD > 01 > 01.01", 2, None),
    ]
    escalones = _dominio().escalones(nodos)

    # Cadena vacía: `código · ` (como el `COALESCE(' · ' || nombre, '')` de hoy);
    # nombre nulo: solo el código.
    assert escalones[3] == ("CD · COSTES DIRECTOS", "01 · ", "01.01", None, None, None)
    assert escalones[1] == ("CD · COSTES DIRECTOS", None, None, None, None, None)
    assert set(escalones) == {1, 2, 3}, "una entrada por partida_id, ni mas ni menos"


def test_f111_r2_el_codigo_es_el_segmento_de_la_ruta() -> None:
    """El código del escalón no se reescribe: sale del segmento `k` de la ruta."""
    nodos = [
        _nodo(1, 5, "CD", None, "A"),
        _nodo(2, 5, "CD > X", 1, "B"),
    ]
    escalones = _dominio().escalones(nodos, niveles=3)

    assert escalones[2] == ("CD · A", "X · B", None)


def test_f111_r3_una_rama_de_siete_niveles_no_rompe_y_solo_ensena_seis() -> None:
    escalones = _dominio().escalones(_cadena(8))

    assert escalones[107] == tuple(f"N{i} · NOMBRE {i}" for i in range(6))


def test_f111_r3_sin_tope_por_debajo_de_tope_de_profundidad() -> None:
    """La raíz cuenta 0 saltos; el recursivo admite hasta TOPE saltos, así que una
    cadena de TOPE + 1 nodos llega entera y con nombre en todos los escalones."""
    nodos = _cadena(TOPE_DE_PROFUNDIDAD + 1)
    escalones = _dominio().escalones(nodos, niveles=TOPE_DE_PROFUNDIDAD + 1)

    ultimo = escalones[100 + TOPE_DE_PROFUNDIDAD]
    assert ultimo[-1] == f"N{TOPE_DE_PROFUNDIDAD} · NOMBRE {TOPE_DE_PROFUNDIDAD}"
    assert None not in ultimo


def test_f111_r12_por_encima_del_tope_denuncia_la_partida() -> None:
    nodos = _cadena(TOPE_DE_PROFUNDIDAD + 2)
    profundo = 100 + TOPE_DE_PROFUNDIDAD + 1

    with pytest.raises(ValueError, match=rf"\b{profundo}\b"):
        _dominio().escalones(nodos)


def test_f111_r12_un_padre_inexistente_denuncia_la_partida() -> None:
    nodos = [_nodo(1, 5, "CD", None, "A"), _nodo(2, 5, "CD > 01", 999, "B")]

    with pytest.raises(ValueError, match=r"\b2\b"):
        _dominio().escalones(nodos)


def test_f111_r12_un_ciclo_denuncia_la_partida() -> None:
    nodos = [
        _nodo(1, 5, "CD", None, "A"),
        _nodo(2, 5, "CD > 01", 3, "B"),
        _nodo(3, 5, "CD > 01 > 02", 2, "C"),
    ]

    with pytest.raises(ValueError, match=r"\b[23]\b"):
        _dominio().escalones(nodos)


def test_f111_r12_el_catalogo_ci_tambien_denuncia() -> None:
    nodos = [_nodo(1, 5, "CI > CI.1", 999, "X", "CI")]

    with pytest.raises(ValueError, match=r"\b1\b"):
        _dominio().catalogo_ci(nodos)


def test_f111_r11_las_fixtures_reproducen_lo_que_el_codigo_fundia() -> None:
    """Contraste: la regla vieja —`MAX(descripcion)` por (obra, código)— da otro
    nombre en los tres casos medidos; la nueva da el del ancestro."""

    def por_codigo(nodos, obra, codigo):
        return max(n.descripcion for n in nodos if n.obra_id == obra and n.codigo == codigo)

    casos = (
        (_obra_0626(), 3, 0, 626, "CD", "COSTES DIRECTOS"),
        (_obra_0404(), 4, 1, 404, "6", "FASE 6"),
        (_hermanas_homonimas(), 4, 1, 7, "01", "BLOQUE A"),
    )
    for nodos, pid, k, obra, codigo, real in casos:
        assert por_codigo(nodos, obra, codigo) != real
        assert _dominio().escalones(nodos)[pid][k] == f"{codigo} · {real}"


# ---------------------------------------------------------------------------
# Costes indirectos: la regla (R5, R6, R11)
# ---------------------------------------------------------------------------


def test_f111_r6_nombre_fundido_distintos_por_punto_de_codigo() -> None:
    fundido = _dominio().nombre_fundido

    assert fundido(["ZONA", "ÉPOCA", "ZONA", "AREA"]) == "AREA / ZONA / ÉPOCA"
    assert fundido(["UNO"]) == "UNO"
    assert fundido(["b", "B"]) == "B / b", "COLLATE C: mayusculas antes"
    assert fundido([None, "X", None]) == "X"
    assert fundido([None]) is None
    assert fundido([]) is None


def test_f111_r5_catalogo_ci_nombra_por_los_nodos_reales_0444() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    assert catalogo[(444, "CI.1", "CI.1.1")] == (
        "PERSONAL / PERSONAL DE OBRA", "JEFE DE OBRA / JEFE DE OBRA (FASE II)",
    )
    # CI.6.5: hoy salía solo el nombre de la fase II.
    assert catalogo[(444, "CI.6", "CI.6.5")] == (
        "MEDIO AMBIENTE", "GESTION DE RESIDUOS / TRATAMIENTO DE RESIDUOS-PROTECC M.A",
    )
    # La propia partida de nivel 1 cae en `(sin detalle)` de su grupo.
    assert catalogo[(444, "CI.1", "(sin detalle)")] == ("PERSONAL / PERSONAL DE OBRA", "(sin detalle)")


def test_f111_r5_la_raiz_de_nivel_0_se_nombra_a_si_misma_y_funde_raices() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    assert catalogo[(444, "CI", "(sin detalle)")] == (
        "COSTES INDIRECTOS / COSTES INDIRECTOS FASE II / INDIRECTOS DE LA AVENIDA",
        "(sin detalle)",
    )


def test_f111_r5_solo_entra_lo_ci_y_por_su_ancestro_aunque_la_raiz_no_lo_sea() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    # La CD `CD > CI.1` no entra ni presta su nombre.
    assert all("OTRO NOMBRE" not in g + s for g, s in catalogo.values())
    # Bajo la raíz ajena `AVDA`, el grupo es el intermedio `CI`.
    assert catalogo[(444, "CI", "CI.9")] == (
        "COSTES INDIRECTOS / COSTES INDIRECTOS FASE II / INDIRECTOS DE LA AVENIDA",
        "VIGILANCIA",
    )


def test_f111_r5_respaldos_al_codigo_si_no_hay_nombre() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    # `CI.7` tiene nombre cadena vacía (se respeta) y `CI.7.1` nulo (cae al código).
    assert catalogo[(444, "CI.7", "CI.7.1")] == ("", "CI.7.1")


def test_f111_r5_el_catalogo_tiene_una_clave_por_terna() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    assert set(catalogo) == {
        (444, "CI", "(sin detalle)"),
        (444, "CI.1", "(sin detalle)"),
        (444, "CI.1", "CI.1.1"),
        (444, "CI.6", "(sin detalle)"),
        (444, "CI.6", "CI.6.5"),
        (444, "CI.7", "(sin detalle)"),
        (444, "CI.7", "CI.7.1"),
        (444, "CI", "CI.9"),
    }


def test_f111_r11_un_grupo_de_un_solo_nombre_no_se_repite() -> None:
    catalogo = _dominio().catalogo_ci(_obra_0444())

    assert catalogo[(444, "CI.6", "(sin detalle)")][0] == "MEDIO AMBIENTE"


# ---------------------------------------------------------------------------
# El SQL de niveles dice lo mismo (R1-R4, R13)
# ---------------------------------------------------------------------------

COLUMNAS_NIVELES = (
    "partida_id", "obra_id", "codigo_partida", "descripcion_partida", "unidad_medida",
    "categoria", "capitulo_raiz_cod", "ruta_capitulos", "nivel", "activa",
    "partida_label", "es_hoja",
    "nivel_1", "nivel_2", "nivel_3", "nivel_4", "nivel_5", "nivel_6",
)


def test_f111_r1_niveles_recorre_capitulo_padre_id_con_tope() -> None:
    sql = _niveles()

    assert "WITH RECURSIVE" in sql
    recursivo = _cte(sql, "nombres_ruta")
    assert "capitulo_padre_id IS NULL" in recursivo
    assert re.search(r"h\.capitulo_padre_id\s*=\s*r\.partida_id", recursivo)
    assert re.search(rf"r\.saltos\s*<\s*{TOPE_DE_PROFUNDIDAD}\b", recursivo), (
        f"el tope del recursivo no es TOPE_DE_PROFUNDIDAD ({TOPE_DE_PROFUNDIDAD})"
    )
    assert re.search(r"LEFT\s+JOIN\s+nombres_ruta\s+\w+\s+USING\s*\(\s*partida_id\s*\)", sql)


def test_f111_r13_niveles_ya_no_resuelve_por_codigo() -> None:
    sql = _niveles()

    assert "MAX(descripcion_corta)" not in sql
    assert not re.search(r"\bnom\s+AS\s*\(", sql), "sigue el CTE `nom`"
    assert not re.search(r"\bn[1-6]\.nombre\b", sql), "siguen los seis joins por codigo"
    assert "codigo_partida AS cod" not in sql


def test_f111_r2_niveles_mismo_formato_y_columnas() -> None:
    sql = _niveles()
    vista = _vista(sql, "mart.v_pbi_dim_partida_niveles")

    assert tuple(_select_final(vista)) == COLUMNAS_NIVELES
    for k in range(1, 7):
        patron = (
            rf"CASE WHEN e\.c{k} IS NOT NULL THEN e\.c{k} \|\| "
            rf"COALESCE\(' · ' \|\| e\.nombres\[{k}\], ''\) END AS nivel_{k}"
        )
        assert re.search(patron, _normaliza(vista)), f"nivel_{k} cambia de formato"
        assert f"(b.arr)[{k}] AS c{k}" in vista


def test_f111_r4_guardas_de_partida_label_y_es_hoja() -> None:
    vista = _normaliza(_niveles())

    assert (
        "COALESCE(e.codigo_partida, '') || CASE WHEN e.descripcion_corta IS NOT NULL "
        "THEN ' · ' || e.descripcion_corta ELSE '' END AS partida_label"
    ) in vista
    assert re.search(r"CASE WHEN e\.nivel >= 2 OR e\.codigo_partida LIKE '%\.%'", vista)
    assert "string_to_array(ruta_capitulos, ' > ') AS arr" in vista
    assert re.search(r"FROM\s+stg\.partidas\s*\)", vista), "la base sigue siendo stg.partidas entera"


# ---------------------------------------------------------------------------
# El SQL de indirectos dice lo mismo (R5-R8, R13)
# ---------------------------------------------------------------------------

#: Los CTE que las dos vistas CI escriben IGUAL (R7): mismo nombre de la misma
#: subcategoría en las dos.
CTE_COMUNES = ("arbol_ci", "partidas_ci", "nombre_grupo", "nombre_subcategoria")

#: Huella (sha256, 16 hex, espacios colapsados, sin comentarios) de los CTE de
#: importe del detalle tal y como estaban en `main` (da595c6) antes de F-111. R8:
#: F-111 no toca ni un importe. Si un cambio futuro los toca a propósito, se
#: recalcula aquí y se dice por qué.
HUELLAS_IMPORTE = {
    "agregado": "c0eda3e2f07b9db9",
    "venta_por_mes": "b73a939a838168fe",
    "fase0_por_partida": "a1c0bdcfa99612e5",
    "fase0_por_subcat": "d8dff48d6bb380dd",
    "plazo_obra": "2709991e743bc88f",
    "primer_mes_incurrido": "fc8831b230ea0a16",
    "combinado": "f6e8b8939eaeaf0c",
    "con_lag": "267399cdfe858a35",
}

COLUMNAS_DIM_CI = (
    "obra_id", "grupo_cod", "grupo_nombre", "subcategoria_cod", "subcategoria_nombre",
    "orden_grupo", "orden_subcategoria",
)


def test_f111_r7_las_dos_vistas_ci_resuelven_el_nombre_igual() -> None:
    dim = _vista(_cierre(), VISTA_DIM_CI)
    detalle = _vista(_cierre(), VISTA_DETALLE_CI)

    for cte in CTE_COMUNES:
        assert _normaliza(_cte(dim, cte)) == _normaliza(_cte(detalle, cte)), (
            f"el CTE `{cte}` no es igual en las dos vistas CI"
        )
    for vista in (dim, detalle):
        assert re.search(r"\bWITH\s+RECURSIVE\b", vista)


def test_f111_r7_la_subcategoria_se_une_con_su_grupo() -> None:
    texto = _cierre()

    assert "sub_nombres" not in texto
    assert "nombres_por_obra" not in texto
    joins = re.findall(r"JOIN\s+nombre_subcategoria\s+(\w+)\s+ON\s+([^;]*?)(?:LEFT|JOIN|;|$)", texto)
    assert len(joins) == 2, joins
    for alias, condicion in joins:
        for clave in ("obra_id", "grupo_cod", "subcategoria_cod"):
            assert re.search(rf"\b{alias}\.{clave}\s*=", condicion), (alias, clave)


def test_f111_r5_el_nombre_sale_de_los_nodos_reales_por_capitulo_padre_id() -> None:
    dim = _vista(_cierre(), VISTA_DIM_CI)
    arbol = _cte(dim, "arbol_ci")
    partidas = _cte(dim, "partidas_ci")

    assert re.search(r"h\.capitulo_padre_id\s*=\s*a\.partida_id", arbol)
    assert re.search(rf"a\.saltos\s*<\s*{TOPE_DE_PROFUNDIDAD}\b", arbol)
    assert re.search(r"COALESCE\(a\.ids\[2\],\s*a\.ids\[1\]\)\s+AS\s+grupo_nodo_id", partidas)
    assert re.search(r"a\.ids\[3\]\s+AS\s+subcategoria_nodo_id", partidas)
    assert re.search(r"LEFT\s+JOIN\s+arbol_ci\s+a\b", partidas), "un JOIN perderia partidas e importes"
    assert re.search(r"WHERE\s+p\.categoria\s*=\s*'CI'", partidas)


def test_f111_r6_string_agg_distinct_collate_c_en_las_dos_vistas() -> None:
    # `::TEXT` en los dos lados: con DISTINCT, PostgreSQL exige que el ORDER BY
    # sea la MISMA expresión que el argumento, y `string_agg` convierte el
    # VARCHAR a TEXT por su cuenta (sin el cast falla al crear la vista).
    patron = re.compile(
        r"string_agg\(\s*DISTINCT\s+\w+\.descripcion_corta::TEXT\s+COLLATE\s+\"C\"\s*,\s*' / '\s+"
        r"ORDER\s+BY\s+\w+\.descripcion_corta::TEXT\s+COLLATE\s+\"C\"\s*\)"
    )
    for nombre in (VISTA_DIM_CI, VISTA_DETALLE_CI):
        vista = _vista(_cierre(), nombre)
        assert len(patron.findall(vista)) == 2, f"{nombre}: grupo y subcategoria con ' / '"
        assert "MAX(descripcion_corta)" not in vista


def test_f111_r8_la_dimension_conserva_grano_columnas_y_respaldos() -> None:
    dim = _vista(_cierre(), VISTA_DIM_CI)

    assert tuple(_select_final(dim)) == COLUMNAS_DIM_CI
    assert "SELECT DISTINCT" in _cte(dim, "catalogo")
    normal = _normaliza(dim)
    assert "COALESCE(ng.grupo_nombre, c.grupo_cod) AS grupo_nombre" in normal
    assert (
        "CASE WHEN c.subcategoria_cod = '(sin detalle)' THEN '(sin detalle)' "
        "ELSE COALESCE(ns.subcategoria_nombre, c.subcategoria_cod) END AS subcategoria_nombre"
    ) in normal
    for respaldo in ("'CI')", "'(sin detalle)')"):
        assert respaldo in _normaliza(_cte(dim, "partidas_ci"))


def test_f111_r8_el_detalle_no_toca_ni_un_importe() -> None:
    detalle = _vista(_cierre(), VISTA_DETALLE_CI)

    distintas = {
        cte: _huella(_cte(detalle, cte))
        for cte, esperada in HUELLAS_IMPORTE.items()
        if _huella(_cte(detalle, cte)) != esperada
    }
    assert distintas == {}, f"F-111 no puede cambiar importes (R8): {distintas}"


def test_f111_r8_el_detalle_conserva_nombres_y_respaldos() -> None:
    detalle = _normaliza(_vista(_cierre(), VISTA_DETALLE_CI))

    assert "COALESCE(cl.grupo_nombre, cl.grupo_cod) AS grupo_nombre" in detalle
    assert (
        "CASE WHEN cl.subcategoria_cod = '(sin detalle)' THEN '(sin detalle)' "
        "ELSE COALESCE(ns.subcategoria_nombre, cl.subcategoria_cod) END AS subcategoria_nombre"
    ) in detalle
    assert re.search(
        r"LEFT JOIN nombre_grupo ng ON ng\.obra_id = a\.obra_id AND ng\.grupo_cod = a\.grupo_cod",
        detalle,
    )


def test_f111_r13_la_bandera_infra_y_los_meses_siguen_igual() -> None:
    """Guardas: 7 decisiones INFRA sobre el nombre del grupo (1 LIKE y 6 NOT
    LIKE) y 2 derivaciones del nombre del mes (F-019)."""
    texto = _cierre()

    assert texto.count("UPPER(COALESCE(ng.grupo_nombre, a.grupo_cod))") == 7
    assert texto.count("UPPER(COALESCE(ng.grupo_nombre, a.grupo_cod)) LIKE '%INFRA%'") == 1
    assert texto.count("UPPER(COALESCE(ng.grupo_nombre, a.grupo_cod)) NOT LIKE '%INFRA%'") == 6
    assert texto.count("ARRAY['Enero'") == 2


def test_f111_r13_cierre_recorre_el_arbol_y_no_agrupa_por_codigo() -> None:
    texto = _cierre()

    assert "MAX(descripcion_corta)" not in texto
    assert texto.count("WITH RECURSIVE") == 2
    assert len(re.findall(rf"a\.saltos\s*<\s*{TOPE_DE_PROFUNDIDAD}\b", texto)) == 2


# ---------------------------------------------------------------------------
# Ninguna resolución por código: trinquete (R9, R10)
# ---------------------------------------------------------------------------

#: `GROUP BY obra_id, codigo_partida`, con o sin alias.
PATRON_AGRUPA = re.compile(
    r"GROUP\s+BY\s+(?:\w+\.)?obra_id\s*,\s*(?:\w+\.)?codigo_partida\b", re.I
)
#: `codigo_partida = <alias>.<columna>`, con o sin alias delante.
PATRON_UNE = re.compile(r"\bcodigo_partida\s*=\s*\w+\.\w+", re.I)

#: Lista permitida: VACÍA desde F-111 (la de F-109 tenía dos ficheros).
RESUELVEN_POR_CODIGO: frozenset[str] = frozenset()


def _sql_que_resuelve_por_codigo(directorio: Path) -> dict[str, list[str]]:
    encontrados: dict[str, list[str]] = {}
    for ruta in sorted(directorio.rglob("*.sql")):
        texto = _sin_comentarios(ruta.read_text(encoding="utf-8"))
        formas = [p.pattern for p in (PATRON_AGRUPA, PATRON_UNE) if p.search(texto)]
        if formas:
            encontrados[ruta.relative_to(directorio).as_posix()] = formas
    return encontrados


def _errores_trinquete(directorio: Path) -> list[str]:
    return [
        f"{fichero} resuelve algo por (obra_id, codigo_partida), que NO es unico "
        f"(F-109): une por partida_id o resuelve el nombre por capitulo_padre_id (F-111)"
        for fichero in sorted(set(_sql_que_resuelve_por_codigo(directorio)) - RESUELVEN_POR_CODIGO)
    ]


def test_f111_r9_ningun_sql_resuelve_por_obra_y_codigo() -> None:
    assert RESUELVEN_POR_CODIGO == frozenset()
    assert _errores_trinquete(DIR_SQL) == [], "\n".join(_errores_trinquete(DIR_SQL))


@pytest.mark.parametrize(
    ("contenido", "forma"),
    (
        ("select max(d) from stg.partidas p\ngroup   by p.obra_id ,\n  p.codigo_partida;\n", "agrupa"),
        ("SELECT 1 FROM a JOIN stg.partidas p\n  ON p.obra_id = a.obra_id AND p.codigo_partida = a.cod;\n", "une"),
    ),
)
def test_f111_r10_el_trinquete_nombra_al_intruso(tmp_path: Path, contenido: str, forma: str) -> None:
    (tmp_path / "mart").mkdir()
    (tmp_path / "mart" / "98_bien.sql").write_text(
        "-- GROUP BY obra_id, codigo_partida en un comentario no cuenta\n"
        "SELECT partida_id FROM stg.partidas GROUP BY partida_id;\n",
        encoding="utf-8",
    )
    intruso = tmp_path / "compras" / f"99_{forma}.sql"
    intruso.parent.mkdir()
    intruso.write_text(contenido, encoding="utf-8")

    errores = _errores_trinquete(tmp_path)

    assert len(errores) == 1, errores
    assert f"compras/99_{forma}.sql" in errores[0]


# ---------------------------------------------------------------------------
# Diccionario y documentación (R14-R18)
# ---------------------------------------------------------------------------


def test_f111_r14_niveles_dicen_que_el_nombre_sale_del_ancestro() -> None:
    texto = _columna(VISTA_NIVELES, "nivel_1")

    faltan = _faltan(texto, "ancestro", "capitulo_padre_id", "F-111", "2026-09-26")
    assert faltan == [], f"nivel_1 no explica el nombre por el ancestro: falta {faltan}"
    for k in range(1, 7):
        otro = _columna(VISTA_NIVELES, f"nivel_{k}")
        assert "(obra, codigo)" not in otro, f"nivel_{k} sigue diciendo (obra, codigo)"
        assert "max(descripcion_corta)" not in otro
        assert "homonima de la obra" not in otro, f"nivel_{k} sigue avisando del fallo viejo"
        assert "ancestro" in otro, f"nivel_{k} no dice que el nombre es el del ancestro"


def test_f111_r14_partida_label_de_niveles_avisa_de_las_homonimas() -> None:
    texto = _columna(VISTA_NIVELES, "partida_label")

    faltan = _faltan(texto, "no identifica", "partida_id", "4.127", "segmentador")
    assert faltan == [], f"partida_label de niveles no avisa de las homonimas: falta {faltan}"


@pytest.mark.parametrize("vista", (VISTA_DIM_CI, VISTA_DETALLE_CI))
@pytest.mark.parametrize("columna", ("grupo_nombre", "subcategoria_nombre"))
def test_f111_r15_las_fichas_ci_dicen_ancestro_fusion_y_barra(vista: str, columna: str) -> None:
    texto = _columna(vista, columna)

    faltan = _faltan(texto, "ancestro", "0444", "0517", "CI-FII", " / ", "F-111")
    assert faltan == [], f"{vista}.{columna}: falta {faltan}"
    assert "max(descripcion_corta)" not in texto
    assert "arreglarlo es f-111" not in texto and "resolverlo por el ancestro es f-111" not in texto


def test_f111_r15_el_grano_del_detalle_declara_la_fusion_por_codigo() -> None:
    grano = _norm(_diccionario().por_nombre[VISTA_DETALLE_CI].grano)

    faltan = _faltan(grano, "codigo", "0444", "0517")
    assert faltan == [], f"el grano del detalle no declara la fusion por codigo: falta {faltan}"


#: Huella del texto `regla` de R-PARTIDA-CODIGO-NO-UNICO aprobado por el humano
#: (F-109, 2026-09-26). R16: F-111 amplía el ámbito sin tocarlo.
HUELLA_REGLA = "29278a4dbc9b8dce"


def test_f111_r16_la_regla_cubre_el_detalle_sin_tocar_su_texto() -> None:
    regla = _regla()

    assert VISTA_DETALLE_CI in regla.ambito
    assert _huella(regla.regla) == HUELLA_REGLA, "el texto `regla` aprobado no se toca"
    avisos = derivar_avisos(_diccionario()).por_nombre[VISTA_DETALLE_CI].avisos
    assert CODIGO_REGLA in avisos


def test_f111_r17_la_version_sube_con_su_historia() -> None:
    texto = (DIR_DICCIONARIO / "00_global.yaml").read_text(encoding="utf-8")

    assert int(yaml.safe_load(texto)["version"]) > VERSION_MAIN_AL_EMPEZAR
    assert re.search(r"^# version \d+ \(F-111, ", texto, re.M), (
        "00_global.yaml no lleva el comentario de historia de la version de F-111"
    )


def test_f111_r17_arquitectura_ya_no_dice_que_se_resuelve_por_codigo() -> None:
    texto = _norm(DOC_ARQUITECTURA.read_text(encoding="utf-8"))

    assert "lo arregla f-111" not in texto
    assert "resuelven aun el nombre" not in texto
    faltan = _faltan(texto, "desde f-111", "capitulo_padre_id")
    assert faltan == [], f"ARCHITECTURE.md no documenta F-111: falta {faltan}"


def test_f111_r18_los_tests_de_f109_del_estado_anterior_se_retiran() -> None:
    texto = TEST_F109.read_text(encoding="utf-8")

    assert "def test_f109_r13_" not in texto
    assert "def test_f109_r14_" not in texto
    assert "F-111" in texto and re.search(r"retirad[oa]s?", texto), (
        "la retirada de r13/r14 no deja nota que remita a F-111"
    )
    assert re.search(r"AGRUPAN_POR_OBRA_Y_CODIGO\s*(?::[^=]*)?=\s*frozenset\(\)", texto)


# ---------------------------------------------------------------------------
# Huecos que dejó la mutación manual (T10): ver progress/impl_F-111.md
# ---------------------------------------------------------------------------


def test_f111_r2_una_ruta_mas_larga_que_la_cadena_deja_el_codigo_sin_nombre() -> None:
    """Si la ruta trae más segmentos que ancestros (no pasa hoy: 0 descuadres el
    2026-12-13), el escalón sin ancestro sale con el código solo, como el
    `nombres[k]` nulo del SQL; nunca con el nombre de otro escalón."""
    nodos = [_nodo(1, 5, "CD > 01", None, "RAIZ")]

    assert _dominio().escalones(nodos, niveles=3) == {1: ("CD · RAIZ", "01", None)}


def test_f111_r6_el_orden_es_por_punto_de_codigo_y_no_alfabetico() -> None:
    """`COLLATE "C"`: «B» (66) antes que «a» (97); un orden alfabético sin
    distinguir mayúsculas daría «a / B»."""
    assert _dominio().nombre_fundido(["a", "B"]) == "B / a"


def test_f111_r5_un_segmento_vacio_de_la_ruta_cae_al_respaldo() -> None:
    """`NULLIF(split_part(...), '')`: un segmento vacío es el respaldo, no ''."""
    nodos = [_nodo(1, 5, "CI > ", None, "COSTES INDIRECTOS", "CI")]

    assert _dominio().catalogo_ci(nodos) == {(5, "CI", "(sin detalle)"): ("COSTES INDIRECTOS", "(sin detalle)")}


def test_f111_r5_una_subcategoria_de_nombre_vacio_conserva_la_cadena_vacia() -> None:
    """Cadena vacía no es nulo: `COALESCE('', código)` deja ''."""
    nodos = [
        _nodo(1, 5, "CI", None, "COSTES INDIRECTOS", "CI"),
        _nodo(2, 5, "CI > CI.1", 1, "PERSONAL", "CI"),
        _nodo(3, 5, "CI > CI.1 > CI.1.1", 2, "", "CI"),
    ]

    assert _dominio().catalogo_ci(nodos)[(5, "CI.1", "CI.1.1")] == ("PERSONAL", "")
