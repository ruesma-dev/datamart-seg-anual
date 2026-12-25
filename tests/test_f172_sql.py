# tests/test_f172_sql.py
"""
F-172 · La cuenta contable y la analítica de cada línea de compra, sobre el TEXTO del SQL.

`sql/compras/01_documentos.sql` y `02_fact_linea.sql` construyen tablas en un
Postgres compartido con producción, así que aquí no se ejecutan: se leen (mismo
criterio que `tests/test_f067_sql.py`, del que se reutilizan los ayudantes).

LO QUE ESTE FICHERO DEFIENDE (spec `specs/F-172-cuenta-contable-lineas/`):

1. Las seis columnas van AL FINAL de las tres tablas de líneas y las de siempre
   no se mueven (R1, R8); cada una sale de UN `LEFT JOIN` por clave y el
   universo es el `WHERE EXISTS` de siempre (R2, R7).
2. Las dos máscaras: el nombre de una cuenta restringida (CR, F-135) y el de
   una analítica de contrapartida (CP, F-127) se publican como
   «(cuenta restringida)», con los literales del dominio (R3, R4).
3. Las CP se calculan UNA vez, en una tabla temporal cuyo `SELECT` es el de la
   CTE `cp` de `contabilidad/08_mayor_analitico.sql` (R5).
4. `fact_compras_linea` gana siete columnas al final de cada rama, sin `JOIN`
   nuevo; la FACTURA lleva la cuenta de SU línea (R9-R11).
5. El nombre abierto para el perfil total ya existe donde la ficha dice (R12),
   los permisos no cambian (R19) y ningún código completo de una CR o una CP
   entra en el repositorio (R20).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from config.settings import (
    DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES,
    DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS,
)
from etl_sigrid.domain.restriccion_personal import (
    PREFIJOS_CUENTA_RESTRINGIDA,
    REGEX_CUENTA_RESTRINGIDA,
    TEXTO_CUENTA_ENMASCARADA,
)
from tests.test_f067_sql import (
    COLUMNAS_CODIGO_2,
    DIRECTORIO_SQL,
    FROM_DE_LINEAS,
    LINEAS_DE_SIEMPRE,
    _alias_del_select,
    _bloque,
)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_DOCUMENTOS = DIRECTORIO_SQL / "compras" / "01_documentos.sql"
RUTA_FACT_LINEA = DIRECTORIO_SQL / "compras" / "02_fact_linea.sql"
RUTA_MAYOR_ANA = DIRECTORIO_SQL / "contabilidad" / "08_mayor_analitico.sql"
RUTA_MAYOR_ANA_GEN = DIRECTORIO_SQL / "contabilidad" / "10_mayor_analitico_general.sql"
RUTA_PLAN = DIRECTORIO_SQL / "contabilidad" / "01_plan_cuentas.sql"
RUTA_CUENTAS_ANA = DIRECTORIO_SQL / "maestro" / "06_cuentas_analiticas.sql"

TEMPORAL = "_f172_cuentas_cp"

#: Las seis columnas de F-172 (D5), EN ORDEN.
COLUMNAS_F172 = (
    "cuenta_linea_id",
    "codigo_cuenta_linea",
    "nombre_cuenta_linea",
    "cuenta_analitica_linea_id",
    "codigo_cuenta_analitica_linea",
    "nombre_cuenta_analitica_linea",
)

#: El `raw` de cada tabla de líneas y su `WHERE EXISTS` de siempre (F-067 R18).
EXISTS_DE_LINEAS = {
    "compras.contrato_lineas": "WHERE EXISTS (SELECT 1 FROM raw.ctr c WHERE c.ide = l.docide);",
    "compras.albaran_lineas": "WHERE EXISTS (SELECT 1 FROM raw.dca a WHERE a.ide = l.docide);",
    "compras.factura_lineas": "WHERE EXISTS (SELECT 1 FROM raw.dcf f WHERE f.ide = l.docide);",
}

#: Los tres `LEFT JOIN` de F-172, tal cual (design §4).
JOINS_F172 = (
    "LEFT JOIN raw.con cue ON cue.ide = NULLIF(l.cueide, 0) "
    "LEFT JOIN raw.con ana ON ana.ide = NULLIF(l.caaide, 0) "
    f"LEFT JOIN {TEMPORAL} cp ON cp.cuenta_analitica_id = NULLIF(l.caaide, 0)"
)


def _leer(ruta: Path) -> str:
    assert ruta.exists(), f"SQL no encontrado: {ruta}"
    return ruta.read_text(encoding="utf-8")


def _normal(texto: str) -> str:
    """Sin comentarios `--` (también a media línea) y con los blancos colapsados."""
    sin = "\n".join(linea.split("--", 1)[0] for linea in texto.splitlines())
    return re.sub(r"\s+", " ", sin).strip()


def _cte_de(texto: str, cte: str) -> str:
    """El cuerpo de la CTE `cte` (entre sus paréntesis) en un texto ya normalizado."""
    marca = re.search(rf"(?<![\w.]){cte} AS \(", texto)
    assert marca, f"no encuentro la CTE «{cte}»"
    nivel = 1
    for pos in range(marca.end(), len(texto)):
        if texto[pos] == "(":
            nivel += 1
        elif texto[pos] == ")":
            nivel -= 1
            if nivel == 0:
                return texto[marca.end():pos].strip()
    raise AssertionError(f"la CTE «{cte}» no cierra")


def _temporal() -> str:
    """La sentencia normalizada que crea la tabla temporal de las CP, hasta su `;`."""
    texto = _normal(_leer(RUTA_DOCUMENTOS))
    marca = f"CREATE TEMP TABLE {TEMPORAL} ON COMMIT DROP AS "
    assert marca in texto, f"falta `{marca.strip()}` (R5)"
    inicio = texto.index(marca)
    return texto[inicio : texto.index(";", inicio) + 1]


# ===========================================================================
# R1, R8 · las seis columnas al final; las de siempre, en su sitio
# ===========================================================================


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r1_r8_las_seis_al_final_y_las_de_siempre_no_se_mueven(tabla: str) -> None:
    alias = _alias_del_select(_bloque(tabla), FROM_DE_LINEAS[tabla])
    # F-177 (R7): `albaran_lineas` gana detrás de las seis `clase_albaran`.
    detras = ("clase_albaran",) if tabla == "compras.albaran_lineas" else ()
    assert tuple(alias) == (
        LINEAS_DE_SIEMPRE[tabla] + COLUMNAS_CODIGO_2 + COLUMNAS_F172 + detras
    ), alias


def test_f172_r8_cuantas_columnas_de_siempre() -> None:
    """15 en contrato_lineas y 19 en las otras dos (R8), antes de las seis."""
    previas = {t: len(c) + len(COLUMNAS_CODIGO_2) for t, c in LINEAS_DE_SIEMPRE.items()}
    assert previas == {
        "compras.contrato_lineas": 15,
        "compras.albaran_lineas": 19,
        "compras.factura_lineas": 19,
    }


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r1_r6_ids_codigos_y_ceros_a_nulo(tabla: str) -> None:
    bloque = _bloque(tabla)
    assert "NULLIF(l.cueide, 0) AS cuenta_linea_id" in bloque
    assert "cue.cod AS codigo_cuenta_linea" in bloque
    assert "NULLIF(l.caaide, 0) AS cuenta_analitica_linea_id" in bloque
    assert "ana.cod AS codigo_cuenta_analitica_linea" in bloque


# ===========================================================================
# R3, R4 · las dos máscaras, con los literales del dominio
# ===========================================================================


def _mascara_cuenta(regex: str, texto: str) -> str:
    return (
        f"CASE WHEN cue.cod ~ '{regex}' THEN '{texto}' ELSE cue.res END AS nombre_cuenta_linea"
    )


def _mascara_analitica(texto: str) -> str:
    return (
        f"CASE WHEN cp.cuenta_analitica_id IS NOT NULL THEN '{texto}' ELSE ana.res END "
        "AS nombre_cuenta_analitica_linea"
    )


def test_f172_r3_los_literales_del_dominio_son_los_de_f135() -> None:
    """Si el oráculo cambia, este test obliga a revisar el SQL de F-172."""
    assert REGEX_CUENTA_RESTRINGIDA == "^(" + "|".join(PREFIJOS_CUENTA_RESTRINGIDA) + ")"
    assert len(PREFIJOS_CUENTA_RESTRINGIDA) == 14
    assert TEXTO_CUENTA_ENMASCARADA == "(cuenta restringida)"


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r3_el_nombre_de_una_cr_va_enmascarado(tabla: str) -> None:
    bloque = _bloque(tabla)
    assert _mascara_cuenta(REGEX_CUENTA_RESTRINGIDA, TEXTO_CUENTA_ENMASCARADA) in bloque


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r4_el_nombre_de_una_cp_va_enmascarado(tabla: str) -> None:
    bloque = _bloque(tabla)
    assert _mascara_analitica(TEXTO_CUENTA_ENMASCARADA) in bloque


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r3_r4_solo_dos_case_y_ningun_nombre_sin_mascara(tabla: str) -> None:
    """Ni `cue.res` ni `ana.res` salen por otro sitio que el `ELSE` de su máscara."""
    bloque = _bloque(tabla)
    assert bloque.count("cue.res") == 1 and bloque.count("ana.res") == 1
    assert bloque.count(f"'{TEXTO_CUENTA_ENMASCARADA}'") == 2


@pytest.mark.parametrize(
    "regex",
    [
        # 13 prefijos: falta uno cualquiera (el primero, uno de en medio, el último)
        "^(" + "|".join(PREFIJOS_CUENTA_RESTRINGIDA[1:]) + ")",
        "^(" + "|".join(p for p in PREFIJOS_CUENTA_RESTRINGIDA if p != "461") + ")",
        "^(" + "|".join(PREFIJOS_CUENTA_RESTRINGIDA[:-1]) + ")",
        # sin ancla: enmascararía cuentas que solo CONTIENEN el prefijo
        "(" + "|".join(PREFIJOS_CUENTA_RESTRINGIDA) + ")",
    ],
)
def test_f172_r3_una_regex_distinta_no_pasa(regex: str) -> None:
    """Positivo fabricado: el test de R3 caza una regex que no es la del dominio."""
    assert _mascara_cuenta(regex, TEXTO_CUENTA_ENMASCARADA) not in _bloque(
        "compras.albaran_lineas"
    )


@pytest.mark.parametrize("texto", ["(restringida)", "(cuenta  restringida)", "***", ""])
def test_f172_r3_r4_otro_texto_no_pasa(texto: str) -> None:
    bloque = _bloque("compras.factura_lineas")
    assert _mascara_cuenta(REGEX_CUENTA_RESTRINGIDA, texto) not in bloque
    assert _mascara_analitica(texto) not in bloque


@pytest.mark.parametrize("prefijo", PREFIJOS_CUENTA_RESTRINGIDA)
def test_f172_r3_la_regex_casa_cada_prefijo_y_no_el_grupo_6(prefijo: str) -> None:
    """La misma expresión, vista con `re`: casa los 14 prefijos y no el gasto."""
    patron = re.compile(REGEX_CUENTA_RESTRINGIDA)
    assert patron.match(prefijo + "01")
    assert not patron.match("6" + prefijo + "01")
    assert not patron.match("60701")


# ===========================================================================
# R2, R6, R7 · tres LEFT JOIN por clave y el universo de siempre
# ===========================================================================


@pytest.mark.parametrize("tabla", sorted(LINEAS_DE_SIEMPRE))
def test_f172_r2_r7_desde_el_from_tres_left_join_y_el_exists_de_siempre(tabla: str) -> None:
    bloque = _bloque(tabla)
    desde_el_from = bloque[bloque.index(FROM_DE_LINEAS[tabla]) :].strip()
    # F-177 (R7): `albaran_lineas` gana un cuarto LEFT JOIN, a su albarán por la
    # clave primaria (la clase), que no cambia el grano.
    joins = JOINS_F172
    if tabla == "compras.albaran_lineas":
        joins += " LEFT JOIN compras.albaranes alb ON alb.albaran_id = l.docide"
    esperado = f"{FROM_DE_LINEAS[tabla].strip()} {joins} {EXISTS_DE_LINEAS[tabla]}"
    assert desde_el_from == esperado, desde_el_from


@pytest.mark.parametrize(
    ("tabla", "abrev"),
    [
        ("compras.contrato_lineas", "ctrlin"),
        ("compras.albaran_lineas", "alblin"),
        ("compras.factura_lineas", "faclin"),
    ],
)
def test_f172_r7_la_clave_primaria_y_los_indices_siguen(tabla: str, abrev: str) -> None:
    texto = _normal(_leer(RUTA_DOCUMENTOS))
    assert f"ALTER TABLE {tabla} ADD PRIMARY KEY (linea_id);" in texto
    assert f"CREATE INDEX idx_com_{abrev}_" in texto


def test_f172_r6_ninguna_union_por_el_campo_crudo() -> None:
    """Las tres uniones van por `NULLIF(l.<campo>, 0)`: un 0 de Sigrid no casa nada."""
    texto = _normal(_leer(RUTA_DOCUMENTOS))
    assert re.search(r"= l\.(cueide|caaide)\b", texto) is None


# ===========================================================================
# R5 · las CP, una vez por build, con el criterio de F-127
# ===========================================================================


def test_f172_r5_la_temporal_va_antes_de_contratos_y_se_borra_al_commit() -> None:
    texto = _normal(_leer(RUTA_DOCUMENTOS))
    temporal = texto.index(f"CREATE TEMP TABLE {TEMPORAL} ON COMMIT DROP AS ")
    assert temporal < texto.index("DROP TABLE IF EXISTS compras.contratos CASCADE;")
    assert texto.count(f"CREATE TEMP TABLE {TEMPORAL}") == 1


def test_f172_r5_la_temporal_tiene_clave_primaria_por_cuenta() -> None:
    texto = _normal(_leer(RUTA_DOCUMENTOS))
    clave = f"ALTER TABLE {TEMPORAL} ADD PRIMARY KEY (cuenta_analitica_id);"
    assert clave in texto
    assert texto.index(clave) < texto.index("DROP TABLE IF EXISTS compras.contratos CASCADE;")


def test_f172_r5_la_temporal_selecciona_la_cte_cp() -> None:
    temporal = _temporal()
    assert temporal.startswith(f"CREATE TEMP TABLE {TEMPORAL} ON COMMIT DROP AS WITH cp_recurso AS (")
    assert temporal.endswith(") SELECT cuenta_analitica_id FROM cp;"), temporal[-80:]


@pytest.mark.parametrize("cte", ["cp_recurso", "centros_cp", "centro_cp", "cp"])
@pytest.mark.parametrize("origen", [RUTA_MAYOR_ANA, RUTA_MAYOR_ANA_GEN], ids=["08", "10"])
def test_f172_r5_cada_cte_es_la_de_f127(cte: str, origen: Path) -> None:
    assert _cte_de(_temporal(), cte) == _cte_de(_normal(_leer(origen)), cte)


def test_f172_r5_la_temporal_no_tiene_mas_cte_que_las_cuatro() -> None:
    temporal = _temporal()
    nombres = re.findall(r"(?:WITH|,) ([a-z_]+) AS \(", temporal)
    assert nombres == ["cp_recurso", "centros_cp", "centro_cp", "cp"], nombres


# ===========================================================================
# R9-R11 · `fact_compras_linea`: siete columnas al final de cada rama
# ===========================================================================

#: Las 21 columnas de siempre de `fact_compras_linea`, EN ORDEN (R10).
FACT_DE_SIEMPRE = (
    "tipo_doc", "serie", "linea_id", "documento_id", "codigo_documento", "fecha",
    "anio", "obra_id", "codigo_obra", "proveedor_id", "proveedor_nombre",
    "proveedor_cif", "partida_id", "producto_id", "descripcion", "cantidad",
    "precio", "importe", "importe_pendiente_facturar", "contrato_id",
    "codigo_contrato",
)
#: Las expresiones de las siete nuevas en cada rama, por su `tipo_doc`.
FACT_NUEVAS = {
    "CONTRATO": tuple(f"l.{c} AS {c}" for c in COLUMNAS_F172)
    + ("NULL::INTEGER AS albaran_linea_id",),
    "ALBARAN": tuple(f"l.{c}" for c in COLUMNAS_F172) + ("NULL::INTEGER AS albaran_linea_id",),
    "FACTURA": tuple(f"l.{c}" for c in COLUMNAS_F172) + ("l.albaran_linea_id",),
}
#: F-177 (R8): la clase de su albarán en la rama de albaranes; NULL en las otras.
CLASE_F177 = {
    "CONTRATO": "NULL::TEXT AS clase_albaran",
    "ALBARAN": "a.clase_albaran",
    "FACTURA": "NULL::TEXT AS clase_albaran",
}
#: Los `JOIN` de cada rama hoy: ninguna gana uno (R10).
JOINS_POR_RAMA = {"CONTRATO": 1, "ALBARAN": 3, "FACTURA": 6}


def _ramas() -> dict[str, str]:
    texto = _normal(_leer(RUTA_FACT_LINEA))
    inicio = texto.index("CREATE TABLE compras.fact_compras_linea AS ") + len(
        "CREATE TABLE compras.fact_compras_linea AS "
    )
    cuerpo = texto[inicio : texto.index(";", inicio)]
    ramas = cuerpo.split(" UNION ALL ")
    assert len(ramas) == 3, "tres ramas: contrato, albarán, factura"
    return dict(zip(("CONTRATO", "ALBARAN", "FACTURA"), ramas, strict=True))


def _proyeccion(rama: str) -> list[str]:
    """Las expresiones del SELECT, partidas por las comas de primer nivel."""
    select = rama.strip()
    assert select.startswith("SELECT ")
    select = select[len("SELECT ") : select.index(" FROM compras.")]
    items, nivel, actual = [], 0, []
    for caracter in select:
        if caracter == "(":
            nivel += 1
        elif caracter == ")":
            nivel -= 1
        if caracter == "," and nivel == 0:
            items.append("".join(actual).strip())
            actual = []
        else:
            actual.append(caracter)
    items.append("".join(actual).strip())
    return items


def _nombre(expresion: str) -> str:
    if " AS " in expresion:
        return expresion.rsplit(" AS ", 1)[1].strip()
    return expresion.rsplit(".", 1)[-1].strip()


@pytest.mark.parametrize("rama", ["CONTRATO", "ALBARAN", "FACTURA"])
def test_f172_r9_r10_las_21_de_siempre_y_las_siete_al_final(rama: str) -> None:
    items = _proyeccion(_ramas()[rama])
    # F-177 (R8): detrás de las siete, `clase_albaran` en las tres ramas.
    assert tuple(_nombre(i) for i in items) == (
        FACT_DE_SIEMPRE + COLUMNAS_F172 + ("albaran_linea_id", "clase_albaran")
    ), items
    assert tuple(items[len(FACT_DE_SIEMPRE) : -1]) == FACT_NUEVAS[rama]
    assert items[-1] == CLASE_F177[rama]


@pytest.mark.parametrize("rama", ["CONTRATO", "ALBARAN", "FACTURA"])
def test_f172_r10_ninguna_rama_gana_un_join_ni_un_filtro(rama: str) -> None:
    texto = _ramas()[rama]
    assert len(re.findall(r"\bJOIN\b", texto)) == JOINS_POR_RAMA[rama]
    assert " WHERE " not in texto


def test_f172_r11_la_factura_lleva_la_cuenta_de_su_linea_no_la_del_albaran() -> None:
    factura = _ramas()["FACTURA"]
    for columna in COLUMNAS_F172:
        assert f"alb_l.{columna}" not in factura, columna
        assert f"alb.{columna}" not in factura, columna
    nombres = [_nombre(i) for i in _proyeccion(factura)]
    assert len(nombres) == len(set(nombres)), "ninguna columna derivada repetida"
    assert not [n for n in nombres if "albaran" in n and "cuenta" in n], nombres


def test_f172_r9_el_null_de_albaran_linea_id_tiene_el_tipo_de_la_factura() -> None:
    """`factura_lineas.albaran_linea_id` es `NULLIF(linoriide, 0)`: un `integer`."""
    bloque = _bloque("compras.factura_lineas")
    assert (
        "CASE WHEN l.docoritip = 14 THEN NULLIF(l.linoriide, 0) END AS albaran_linea_id"
        in bloque
    )


# ===========================================================================
# R12 · el nombre abierto, donde la ficha dice, sin objetos ni GRANT nuevos
# ===========================================================================


def test_f172_r12_el_plan_completo_publica_cuenta_id_y_nombre_cuenta() -> None:
    texto = _normal(_leer(RUTA_PLAN))
    inicio = texto.index("CREATE TABLE contabilidad_restringida.plan_cuentas AS ")
    sentencia = texto[inicio : texto.index(";", inicio)]
    assert "c.ide AS cuenta_id" in sentencia
    assert "c.res AS nombre_cuenta" in sentencia


def test_f172_r12_el_maestro_de_analiticas_publica_id_y_descripcion() -> None:
    texto = _normal(_leer(RUTA_CUENTAS_ANA))
    inicio = texto.index("CREATE OR REPLACE VIEW maestro.cuentas_analiticas AS ")
    sentencia = texto[inicio : texto.index(";", inicio)]
    assert "a.ide AS cuenta_analitica_id" in sentencia
    assert "c.res AS descripcion_cuenta" in sentencia


@pytest.mark.parametrize("ruta", [RUTA_DOCUMENTOS, RUTA_FACT_LINEA], ids=["01", "02"])
def test_f172_r12_ningun_objeto_esquema_ni_grant_nuevo(ruta: Path) -> None:
    texto = _normal(_leer(ruta))
    assert "GRANT " not in texto and "CREATE SCHEMA" not in texto
    creados = re.findall(r"CREATE (?:TABLE|OR REPLACE VIEW|VIEW) ([a-z_.]+)", texto)
    esperados = {
        RUTA_DOCUMENTOS: [
            "compras.contratos", "compras.contrato_lineas", "compras.factura_recargos",
            "compras.albaran_recargos", "compras.albaranes", "compras.albaran_lineas",
            "compras.facturas", "compras.factura_lineas",
            "compras_restringida.documento_cuenta_bancaria",
        ],
        RUTA_FACT_LINEA: ["compras.fact_compras_linea"],
    }[ruta]
    assert creados == esperados, creados


# ===========================================================================
# R19 · los permisos no cambian
# ===========================================================================


def test_f172_r19_compras_la_lee_el_restringido() -> None:
    esquemas = [e.strip() for e in DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS.split(",")]
    assert "compras" in esquemas


@pytest.mark.parametrize(
    "tabla",
    ["contrato_lineas", "albaran_lineas", "factura_lineas", "fact_compras_linea"],
)
def test_f172_r19_ninguna_tabla_excluida_del_restringido(tabla: str) -> None:
    excluidas = [t.strip() for t in DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES.split(",")]
    assert tabla not in excluidas and f"compras.{tabla}" not in excluidas


# ===========================================================================
# R20 · ningún código completo de una CR o una CP en el repositorio
# ===========================================================================

#: Un código de cuenta auxiliar completo (10 dígitos) de un prefijo CR.
PATRON_CODIGO_CR = re.compile(
    r"(?<!\d)(?:"
    + "|".join(f"{p}\\d{{{10 - len(p)}}}" for p in PREFIJOS_CUENTA_RESTRINGIDA)
    + r")(?!\d)"
)
#: Un código de analítica del centro de contrapartida.
PATRON_CODIGO_CP = re.compile(r"\bCP\.[0-9A-Z]")


#: Ficheros compartidos con otras features: solo se barren sus párrafos de F-172
#: (traen de antes códigos de grupo, como el genérico de un 465, que no son de F-172).
COMPARTIDOS_R20 = (
    RAIZ / "config" / "diccionario" / "00_global.yaml",
    RAIZ / "docs" / "ARCHITECTURE.md",
    RAIZ / "CLAUDE.md",
)


def _ficheros_r20() -> list[Path]:
    rutas = [
        *sorted((RAIZ / "specs").glob("F-172-*/*.md")),
        RAIZ / "config" / "diccionario" / "compras.yaml",
        *sorted((RAIZ / "tests").glob("test_f172_*.py")),
        *sorted((RAIZ / "progress").glob("*F-172*")),
        RUTA_DOCUMENTOS,
        RUTA_FACT_LINEA,
        *COMPARTIDOS_R20,
    ]
    return [r for r in rutas if r.is_file()]


def _texto_r20(ruta: Path) -> str:
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    if ruta not in COMPARTIDOS_R20:
        return texto
    # un párrafo acaba en una línea en blanco o en un `#` solo (la historia de 00_global)
    return "\n\n".join(p for p in re.split(r"\n[ \t]*#?[ \t]*\n", texto) if "F-172" in p)


def test_f172_r20_el_barrido_mira_algo() -> None:
    nombres = {r.name for r in _ficheros_r20()}
    assert {"requirements.md", "compras.yaml", "test_f172_sql.py", "01_documentos.sql"} <= nombres


@pytest.mark.parametrize("ruta", _ficheros_r20(), ids=lambda r: r.name)
def test_f172_r20_ningun_codigo_completo_de_cr_ni_de_cp(ruta: Path) -> None:
    texto = _texto_r20(ruta)
    assert PATRON_CODIGO_CR.search(texto) is None, PATRON_CODIGO_CR.search(texto)
    assert PATRON_CODIGO_CP.search(texto) is None, PATRON_CODIGO_CP.search(texto)


@pytest.mark.parametrize(
    ("muestra", "casa"),
    [("640" + "0000001", True), ("4753" + "000001", True), ("6400001", False),
     ("6070000001", False), ("CP" + ".0001", True), ("las CP. Y", False)],
)
def test_f172_r20_los_patrones_cazan_lo_que_deben(muestra: str, casa: bool) -> None:
    encontrado = bool(PATRON_CODIGO_CR.search(muestra) or PATRON_CODIGO_CP.search(muestra))
    assert encontrado is casa
