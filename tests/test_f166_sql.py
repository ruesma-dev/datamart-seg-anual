# tests/test_f166_sql.py
"""
F-166 · La ficha de obra completa sobre el TEXTO del SQL y del YAML de ingesta.

Como `tests/test_f164_sql.py`: el SQL construye en un Postgres compartido con
producción, así que aquí se lee, no se ejecuta. `harness.mutacion` no muta SQL:
estos tests son la defensa de los literales y de los `JOIN`, y la tabla MANUAL de
mutantes de `progress/mutacion_F-166.md` comprueba que cada mutante los rompe.

Lo que defiende, por requisito:
- R1, R2: `auxdel` entra entera y SIN las nueve columnas de personas, contacto y
  cotización; el censo sube a 102.
- R6: los códigos y cargos del SQL (`maestro/01_obras.sql` y
  `personal/07_obra_personas.sql`) son EXACTAMENTE los del dominio.
- R7-R15: las 23 columnas de `maestro.obras`, al final, con su expresión, y las
  guardas de grano y de datos personales (R14: ni nombre ni código de persona).
- R16: la delegación al final de `cierre.v_pbi_cierre_cabecera`, con la MISMA
  expresión que en `maestro.obras`.
- R17-R20: `personal.obra_personas` (seis cargos, solo obras, solo `con.res` de
  la persona) y su sub-paso, sin tocar los permisos.

Datos personales: el código de una persona (`con.cod` de un empleado o agente) es
su número de afiliación a la Seguridad Social. R14 y R19 son lo único que impide
publicarlo: por eso aquí se fija CADA unión a `raw.con`, no solo su ausencia.
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

import pytest
import yaml

from etl_sigrid.domain import ficha_obra as fo

RAIZ = Path(__file__).resolve().parents[1]
DIR_SQL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql"
RUTA_OBRAS = DIR_SQL / "maestro" / "01_obras.sql"
RUTA_CABECERA = DIR_SQL / "cierre" / "05_views_cabecera.sql"
RUTA_PERSONAS = DIR_SQL / "personal" / "07_obra_personas.sql"
RUTA_TABLAS = RAIZ / "config" / "tables_sigrid.yaml"
RUTA_GRANTS = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "grants.py"

#: Las 28 columnas de `maestro.obras` antes de F-166 (F-073, F-102, F-162), en su orden.
COLUMNAS_OBRAS_ANTES: tuple[str, ...] = (
    "obra_id", "codigo_obra", "nombre_obra", "estado_id", "fecha_alta", "fecha_baja",
    "es_activa", "cliente_id", "codigo_cliente", "nombre_cliente", "estado", "dir1", "dir2",
    "codigo_postal", "direccion_completa", "municipio_id", "municipio", "provincia_id",
    "provincia", "tiene_presupuesto", "tiene_seguimiento", "empresa_id", "nombre_empresa",
    "clave_obra", "num_fichas_codigo", "es_ficha_principal", "obra_principal_id",
    "es_por_defecto",
)

#: R7: las 23 columnas nuevas, AL FINAL y en este orden.
COLUMNAS_OBRAS_F166: tuple[str, ...] = (
    "delegacion_id", "codigo_delegacion", "nombre_delegacion", "es_ute", "es_obra_publica",
    "debe_presentar_documentacion", "agente_comercial_id", "incremento_precio_compra",
    "aplica_incremento_compra_venta", "obra_potencial_id", "clave_obra_potencial",
    "usa_fecha_tarifa_ventas", "usa_fecha_tarifa_compras", "almacen_id", "codigo_almacen",
    "nombre_almacen", "almacen_alquiler_id", "codigo_almacen_alquiler",
    "nombre_almacen_alquiler", "delegado_id", "jefe_grupo_id", "jefe_administracion_id",
    "administrativo_obra_id",
)

#: R16: las tres columnas nuevas de la cabecera, tras `es_por_defecto`.
COLUMNAS_CABECERA_F166: tuple[str, ...] = ("delegacion_id", "codigo_delegacion", "nombre_delegacion")

#: R17: las columnas de `personal.obra_personas`, en su orden.
COLUMNAS_PERSONAS: tuple[str, ...] = (
    "obra_id", "empresa_id", "clave_obra", "cargo", "persona_id", "nombre_persona",
)

#: R1: lo que `auxdel` NO trae de Sigrid (personas, contacto y cotización).
EXCLUIDAS_AUXDEL = {
    "empdelcod", "empsdecod", "empadmcod", "empteccod", "emails", "dir", "ccopro",
    "cconum", "ccodig",
}

#: R9: marca publicada → campo de `raw.obr`.
MARCAS_R9 = {
    "es_ute": "tipute",
    "es_obra_publica": "tippub",
    "debe_presentar_documentacion": "tipdop",
    "aplica_incremento_compra_venta": "incapl",
    "usa_fecha_tarifa_ventas": "tarventip",
    "usa_fecha_tarifa_compras": "tarcomtip",
}


# ===========================================================================
# Lectura del SQL: sin comentarios, espacios colapsados, troceado a profundidad 0
# ===========================================================================


def _sin_comentarios(texto: str) -> str:
    return "\n".join(re.sub(r"--.*$", "", linea) for linea in texto.splitlines())


@cache
def _compacto(ruta: Path) -> str:
    return re.sub(r"\s+", " ", _sin_comentarios(ruta.read_text(encoding="utf-8"))).strip()


@cache
def _profundidades(texto: str) -> tuple[int, ...]:
    """La profundidad de paréntesis de cada carácter, sin contar los de las cadenas."""
    prof, dentro, salida = 0, False, []
    for ch in texto:
        if ch == "'":
            dentro = not dentro
        elif not dentro and ch == "(":
            prof += 1
        elif not dentro and ch == ")":
            prof -= 1
        salida.append(prof)
    return tuple(salida)


def _posiciones_cero(texto: str, palabra: str) -> list[int]:
    prof = _profundidades(texto)
    return [m.start() for m in re.finditer(re.escape(palabra), texto) if prof[m.start()] == 0]


def _trocear_cero(texto: str, sep: str) -> list[str]:
    cortes = _posiciones_cero(texto, sep)
    piezas, inicio = [], 0
    for c in cortes:
        piezas.append(texto[inicio:c].strip())
        inicio = c + len(sep)
    piezas.append(texto[inicio:].strip())
    return piezas


def _vista(ruta: Path, nombre: str) -> str:
    """El cuerpo de la vista `nombre`, desde tras su `AS` hasta su `;`."""
    sql = _compacto(ruta)
    m = re.search(rf"CREATE (?:OR REPLACE )?VIEW {re.escape(nombre)} AS ", sql)
    assert m, f"falta CREATE VIEW {nombre} en {ruta.name}"
    return sql[m.end(): sql.index(";", m.end())]


@cache
def _select_y_from(cuerpo: str) -> tuple[str, str]:
    """La lista del `SELECT` exterior y su `FROM` (todo a profundidad 0)."""
    selects = _posiciones_cero(" " + cuerpo, " SELECT ")
    assert selects, "sin SELECT exterior"
    texto = " " + cuerpo
    resto = texto[selects[-1] + len(" SELECT "):]
    froms = _posiciones_cero(resto, " FROM ")
    assert froms, "sin FROM exterior"
    return resto[: froms[0]], resto[froms[0] + len(" FROM "):]


def _columnas(cuerpo: str) -> dict[str, str]:
    """Columna publicada → su expresión, en orden."""
    lista, _ = _select_y_from(cuerpo)
    salida: dict[str, str] = {}
    for pieza in _trocear_cero(lista, ","):
        ases = _posiciones_cero(pieza, " AS ")
        if ases:
            expr, alias = pieza[: ases[-1]].strip(), pieza[ases[-1] + 4:].strip()
        else:
            expr, alias = pieza, pieza.rsplit(".", 1)[-1].strip()
        assert alias not in salida, f"columna repetida: {alias}"
        salida[alias] = expr
    return salida


@cache
def _uniones(cuerpo: str) -> tuple[str, ...]:
    """Cada `JOIN` del `FROM` exterior, entero (con su `ON`), en orden."""
    _, desde = _select_y_from(cuerpo)
    marcado = re.sub(r" (LEFT JOIN|JOIN) ", lambda m: " \x00" + m.group(1) + " ", " " + desde)
    piezas = _trocear_cero(marcado, "\x00")
    return tuple(p.replace("\x00", "").strip() for p in piezas[1:])


def _laterales(cuerpo: str) -> dict[str, str]:
    """Alias del lateral → su subconsulta, sin los paréntesis exteriores."""
    salida: dict[str, str] = {}
    for union in _uniones(cuerpo):
        m = re.fullmatch(r"LEFT JOIN LATERAL \((.*)\) (\w+) ON TRUE", union)
        if m:
            salida[m.group(2)] = m.group(1).strip()
    return salida


def _uniones_a_con(cuerpo: str) -> dict[str, str]:
    """Alias de cada `raw.con` unido → su expresión de `ON alias.ide = ...`."""
    salida: dict[str, str] = {}
    for union in _uniones(cuerpo):
        m = re.fullmatch(r"(?:LEFT )?JOIN raw\.con (\w+) ON (\w+)\.ide = (.+)", union)
        if m:
            assert m.group(1) == m.group(2), union
            salida[m.group(1)] = m.group(3).strip()
    return salida


def _obras() -> str:
    return _vista(RUTA_OBRAS, "maestro.obras")


def _cabecera() -> str:
    return _vista(RUTA_CABECERA, "cierre.v_pbi_cierre_cabecera")


def _personas() -> str:
    assert RUTA_PERSONAS.exists(), "falta personal/07_obra_personas.sql (R17)"
    return _vista(RUTA_PERSONAS, "personal.obra_personas")


def _cte(cuerpo: str, nombre: str) -> str:
    m = re.match(rf"WITH {nombre} AS \(", cuerpo)
    assert m, f"falta el CTE {nombre}"
    prof = _profundidades(cuerpo)
    fin = next(i for i in range(m.end(), len(cuerpo)) if prof[i] == 0)
    return cuerpo[m.end(): fin].strip()


# ===========================================================================
# R1, R2 · La ingesta de `auxdel`
# ===========================================================================


@cache
def _texto_tablas() -> str:
    return RUTA_TABLAS.read_text(encoding="utf-8")


def _tablas() -> list[dict]:
    return yaml.safe_load(_texto_tablas())["tables"]


def _auxdel() -> dict:
    por_nombre = {t["source_table"]: t for t in _tablas()}
    assert "auxdel" in por_nombre, "falta `auxdel` en config/tables_sigrid.yaml (R1)"
    return por_nombre["auxdel"]


def test_f166_r1_auxdel_entera_por_su_ide() -> None:
    entrada = _auxdel()
    assert entrada["target_table"] == "auxdel"
    assert entrada["id_column"] == "ide"
    assert entrada["incremental_column"] is None, "3 filas: refresco completo"
    assert entrada["where"] is None
    assert "include_columns" not in entrada


def test_f166_r1_auxdel_sin_personas_contacto_ni_cotizacion() -> None:
    excluidas = _auxdel()["exclude_columns"]
    assert len(excluidas) == len(set(excluidas)), "columna excluida dos veces"
    assert set(excluidas) == EXCLUIDAS_AUXDEL


def test_f166_r1_auxdel_va_junto_a_auxemp_con_su_comentario() -> None:
    nombres = [t["source_table"] for t in _tablas()]
    assert nombres.index("auxdel") == nombres.index("auxemp") + 1
    bloque = _texto_tablas().split("  - source_table: auxdel\n", 1)[1].split("\n  - source_table:", 1)[0]
    previo = _texto_tablas().split("  - source_table: auxdel\n", 1)[0].rsplit("\n\n", 1)[-1]
    comentario = previo + bloque
    for cosa in ("F-166", "afiliaci", "maestro.obras"):
        assert cosa in comentario, cosa


def test_f166_r2_el_censo_sube_a_102_sin_repetir() -> None:
    nombres = [t["source_table"] for t in _tablas()]
    assert len(nombres) == len(set(nombres)) == 111  # +9 de F-099


# ===========================================================================
# R6 · Los literales del SQL son los del dominio
# ===========================================================================


def _laterales_de_cargo() -> dict[str, str]:
    """Código de `conext` → alias del lateral que lo lee, en `maestro.obras`."""
    salida: dict[str, str] = {}
    for alias, sub in _laterales(_obras()).items():
        if "raw.conext" in sub:
            codigos = re.findall(r"BTRIM\(x\.cod\) = '([^']*)'", sub)
            assert len(codigos) == 1, sub
            assert codigos[0] not in salida, f"código {codigos[0]} leído dos veces"
            salida[codigos[0]] = alias
    return salida


def test_f166_r6_obras_lee_exactamente_los_codigos_del_dominio() -> None:
    assert set(_laterales_de_cargo()) == set(fo.CARGOS_CAMPO_EXTENDIDO)


def test_f166_r6_obras_publica_cada_codigo_en_la_columna_de_su_cargo() -> None:
    columnas = _columnas(_obras())
    for cod, alias in _laterales_de_cargo().items():
        columna = fo.CARGOS_CAMPO_EXTENDIDO[cod].lower() + "_id"
        assert columnas.get(columna) == f"{alias}.persona_id", (cod, columna)


def test_f166_r6_obras_publica_el_agente_comercial_por_su_columna_del_dominio() -> None:
    columnas = _columnas(_obras())
    campo = next(k for k, v in fo.CARGOS_FICHA.items() if v == "AGENTE_COMERCIAL")
    assert columnas[fo.CARGOS_FICHA[campo].lower() + "_id"] == f"NULLIF(o.{campo}, 0)"


def test_f166_r6_personas_el_case_es_el_del_dominio() -> None:
    cargos = _cte(_personas(), "cargos")
    caso = re.search(r"CASE BTRIM\(x\.cod\) (.*?) END AS cargo", cargos)
    assert caso, "falta el CASE BTRIM(x.cod) ... END AS cargo"
    parejas = re.findall(r"WHEN '([^']*)' THEN '([^']*)'", caso.group(1))
    assert dict(parejas) == dict(fo.CARGOS_CAMPO_EXTENDIDO)
    assert len(parejas) == len(fo.CARGOS_CAMPO_EXTENDIDO), "código repetido en el CASE"
    assert " ELSE " not in caso.group(1), "un ELSE inventaría un cargo"


def test_f166_r6_personas_el_filtro_in_es_el_del_dominio() -> None:
    cargos = _cte(_personas(), "cargos")
    lista = re.search(r"BTRIM\(x\.cod\) IN \(([^)]*)\)", cargos)
    assert lista, "falta el filtro BTRIM(x.cod) IN (...)"
    codigos = re.findall(r"'([^']*)'", lista.group(1))
    assert sorted(codigos) == sorted(fo.CARGOS_CAMPO_EXTENDIDO)


def test_f166_r6_personas_los_cargos_de_la_ficha_son_los_del_dominio() -> None:
    cargos = _cte(_personas(), "cargos")
    ramas = re.findall(
        r"SELECT o\.ide, '(\w+)', o\.(\w+) FROM raw\.obr o WHERE COALESCE\(o\.(\w+), 0\) <> 0",
        cargos,
    )
    assert {campo: cargo for cargo, campo, _ in ramas} == dict(fo.CARGOS_FICHA)
    assert all(campo == filtro for _, campo, filtro in ramas), "filtra la misma columna que lee"
    assert len(ramas) == len(fo.CARGOS_FICHA)


# ===========================================================================
# R7 · Las 23 columnas, al final y en orden
# ===========================================================================


def test_f166_r7_obras_conserva_sus_28_y_anade_23_al_final() -> None:
    assert list(_columnas(_obras())) == [*COLUMNAS_OBRAS_ANTES, *COLUMNAS_OBRAS_F166]


# ===========================================================================
# R8 · La delegación
# ===========================================================================

LATERAL_DELEGACION = (
    "SELECT d.cod, d.res FROM raw.auxdel d WHERE d.ide = NULLIF(o.delide, 0) "
    "ORDER BY d.ide LIMIT 1"
)


def test_f166_r8_delegacion_id_y_su_catalogo() -> None:
    columnas = _columnas(_obras())
    assert columnas["delegacion_id"] == "NULLIF(o.delide, 0)"
    assert columnas["codigo_delegacion"] == "de.cod"
    assert columnas["nombre_delegacion"] == "de.res"


def test_f166_r8_el_lateral_de_la_delegacion() -> None:
    """LEFT y lateral: sin fila en `auxdel` el id se publica y el nombre va a NULL."""
    assert _laterales(_obras()).get("de") == LATERAL_DELEGACION
    assert "LEFT JOIN LATERAL ( " + LATERAL_DELEGACION + " ) de ON TRUE" in _uniones(_obras())


# ===========================================================================
# R9, R10 · Las marcas y el K
# ===========================================================================


@pytest.mark.parametrize(("columna", "campo"), sorted(MARCAS_R9.items()))
def test_f166_r9_cada_marca_es_un_boolean_no_nulo(columna: str, campo: str) -> None:
    assert _columnas(_obras())[columna] == f"COALESCE(o.{campo}, 0) <> 0"


def test_f166_r10_el_incremento_es_numeric_sin_nullif() -> None:
    columnas = _columnas(_obras())
    assert columnas["incremento_precio_compra"] == "o.inccom::NUMERIC"
    assert _obras().count("inccom") == 1, "inccom solo en su columna, sin NULLIF"


# ===========================================================================
# R11, R12 · La obra potencial y los almacenes
# ===========================================================================


def test_f166_r11_la_potencial_con_la_empresa_de_la_potencial() -> None:
    columnas = _columnas(_obras())
    assert columnas["obra_potencial_id"] == "NULLIF(o.obrpotide, 0)"
    assert columnas["clave_obra_potencial"] == "po.emp::text || '-' || po.cod"
    assert _uniones_a_con(_obras())["po"] == "NULLIF(o.obrpotide, 0)"


@pytest.mark.parametrize(
    ("prefijo", "campo", "alias"),
    [("almacen", "almide", "al"), ("almacen_alquiler", "almmatide", "aa")],
)
def test_f166_r12_los_almacenes_por_su_con(prefijo: str, campo: str, alias: str) -> None:
    columnas = _columnas(_obras())
    sufijo = prefijo.removeprefix("almacen")
    assert columnas[f"{prefijo}_id"] == f"NULLIF(o.{campo}, 0)"
    assert columnas[f"codigo_almacen{sufijo}"] == f"{alias}.cod"
    assert columnas[f"nombre_almacen{sufijo}"] == f"{alias}.res"
    assert _uniones_a_con(_obras())[alias] == f"NULLIF(o.{campo}, 0)"


# ===========================================================================
# R13 · Los cuatro cargos de +DATOS, solo su id
# ===========================================================================


@pytest.mark.parametrize("cod", sorted(fo.CARGOS_CAMPO_EXTENDIDO))
def test_f166_r13_cada_cargo_es_su_lateral_exacto(cod: str) -> None:
    alias = _laterales_de_cargo()[cod]
    assert alias == f"p{cod}"
    assert _laterales(_obras())[alias] == (
        "SELECT NULLIF(x.valn, 0) AS persona_id FROM raw.conext x "
        f"WHERE x.conide = o.ide AND BTRIM(x.cod) = '{cod}' ORDER BY x.ide LIMIT 1"
    )


def test_f166_r13_el_agente_comercial_es_solo_su_id() -> None:
    assert _columnas(_obras())["agente_comercial_id"] == "NULLIF(o.ageide, 0)"


# ===========================================================================
# R14 · Ni el nombre ni el código de ninguna persona en `maestro.obras`
# ===========================================================================


def test_f166_r14_las_uniones_a_con_son_exactamente_estas() -> None:
    """Cada `raw.con` unido, con su clave. Unir uno más por `ageide`, `empide`
    o `valn` publicaría el nombre o el número de afiliación de una persona."""
    assert _uniones_a_con(_obras()) == {
        "c": "o.ide",
        "cli": "o.entide",
        "po": "NULLIF(o.obrpotide, 0)",
        "al": "NULLIF(o.almide, 0)",
        "aa": "NULLIF(o.almmatide, 0)",
    }
    assert _obras().count("raw.con ") == 5, "raw.con leído fuera de sus cinco uniones"


def test_f166_r14_no_lee_raw_emp() -> None:
    assert not re.search(r"raw\.emp\b", _compacto(RUTA_OBRAS))


def test_f166_r14_las_personas_solo_salen_como_id() -> None:
    """`ageide` y `valn` solo dentro de su `NULLIF`; `empide` ni aparece."""
    cuerpo = _obras()
    assert "empide" not in cuerpo
    assert cuerpo.count("ageide") == 1
    assert "NULLIF(o.ageide, 0) AS agente_comercial_id" in cuerpo
    assert cuerpo.count("valn") == len(fo.CARGOS_CAMPO_EXTENDIDO)
    assert cuerpo.count("NULLIF(x.valn, 0) AS persona_id") == len(fo.CARGOS_CAMPO_EXTENDIDO)


def test_f166_r14_los_laterales_de_persona_solo_dan_persona_id() -> None:
    columnas = _columnas(_obras())
    for alias in _laterales_de_cargo().values():
        usos = [e for e in columnas.values() if re.search(rf"\b{alias}\.", e)]
        assert usos == [f"{alias}.persona_id"], (alias, usos)
        assert re.findall(rf"\b{alias}\.\w+", _obras()) == [f"{alias}.persona_id"]


def test_f166_r14_ninguna_columna_lleva_nombre_ni_codigo_de_persona() -> None:
    personas = r"(delegado|jefe|administrativo|agente|tecnico|persona|empleado)"
    for columna in _columnas(_obras()):
        assert not re.search(rf"(nombre|codigo|clave|dni|nif).*{personas}", columna), columna


# ===========================================================================
# R15 · El grano no cambia
# ===========================================================================


def test_f166_r15_todos_los_laterales_llevan_order_by_y_limit_1() -> None:
    laterales = _laterales(_obras())
    assert set(laterales) == {"es", "em", "de", "p25", "p20", "p5", "p10"}
    for alias, sub in laterales.items():
        assert re.search(r" ORDER BY \w+\.ide LIMIT 1$", sub), alias


def test_f166_r15_las_uniones_no_laterales_van_por_clave_primaria() -> None:
    for union in _uniones(_obras()):
        if "LATERAL" in union:
            continue
        assert re.fullmatch(r"(?:LEFT )?JOIN [\w.]+ (?P<a>\w+) ON (?P=a)\.(?:ide|obra_id) = .+", union), union


@pytest.mark.parametrize(
    "union",
    [
        "LEFT JOIN raw.con po ON po.ide = NULLIF(o.obrpotide, 0)",
        "LEFT JOIN raw.con al ON al.ide = NULLIF(o.almide, 0)",
        "LEFT JOIN raw.con aa ON aa.ide = NULLIF(o.almmatide, 0)",
    ],
)
def test_f166_r15_las_uniones_nuevas_a_con_son_left_exactas(union: str) -> None:
    """Con `JOIN` a secas, la ficha sin potencial o sin almacén desaparece de
    `maestro.obras` (el de alquiler está en 0 de 928: la vista quedaría vacía).
    Se fija la unión entera, con su `LEFT` (review F-166, ciclo 1)."""
    assert union in _uniones(_obras()), union


def test_f166_r15_obras_sigue_partiendo_de_raw_obr_sin_filtro() -> None:
    _, desde = _select_y_from(_obras())
    assert desde.startswith("raw.obr o JOIN raw.con c ON c.ide = o.ide ")
    assert not _posiciones_cero(desde, " WHERE "), "maestro.obras no filtra fichas"


# ===========================================================================
# R16 · La delegación en la cabecera, con la misma expresión
# ===========================================================================


def _normalizar_obr(cuerpo: str, texto: str) -> str:
    """Sustituye el alias de `raw.obr` en `texto` por `OBR`."""
    alias = re.search(r"raw\.obr (\w+)", _select_y_from(cuerpo)[1]).group(1)
    return re.sub(rf"\b{alias}\.", "OBR.", re.sub(r"\s+", " ", texto))


def test_f166_r16_la_cabecera_acaba_en_la_delegacion() -> None:
    columnas = list(_columnas(_cabecera()))
    assert columnas[-4:] == ["es_por_defecto", *COLUMNAS_CABECERA_F166]


def test_f166_r16_misma_expresion_que_maestro_obras() -> None:
    obras, cabecera = _obras(), _cabecera()
    col_o, col_c = _columnas(obras), _columnas(cabecera)
    for columna in COLUMNAS_CABECERA_F166:
        assert _normalizar_obr(cabecera, col_c[columna]) == _normalizar_obr(obras, col_o[columna])
    alias_o = re.match(r"(\w+)\.", col_o["codigo_delegacion"]).group(1)
    alias_c = re.match(r"(\w+)\.", col_c["codigo_delegacion"]).group(1)
    assert _normalizar_obr(cabecera, _laterales(cabecera)[alias_c]) == _normalizar_obr(
        obras, _laterales(obras)[alias_o]
    )
    assert "LEFT JOIN raw.obr obr ON obr.ide = o.obra_id" in _uniones(cabecera)


def test_f166_r16_la_cabecera_no_lee_personas_nuevas() -> None:
    cabecera = _cabecera()
    assert "raw.conext" not in cabecera and "ageide" not in cabecera
    assert not re.search(r"raw\.emp\b", cabecera)


# ===========================================================================
# R17 · `personal.obra_personas`
# ===========================================================================


def test_f166_r17_las_columnas_en_orden() -> None:
    assert list(_columnas(_personas())) == list(COLUMNAS_PERSONAS)


def test_f166_r17_expresiones_de_obra_y_cargo() -> None:
    columnas = _columnas(_personas())
    assert columnas == {
        "obra_id": "c.obra_id",
        "empresa_id": "co.emp",
        "clave_obra": "co.emp::text || '-' || co.cod",
        "cargo": "c.cargo",
        "persona_id": "c.persona_id",
        "nombre_persona": "pe.res",
    }


def test_f166_r17_sin_filas_para_el_cargo_vacio() -> None:
    cargos = _cte(_personas(), "cargos")
    assert "COALESCE(x.valn, 0) <> 0" in cargos
    for campo in fo.CARGOS_FICHA:
        assert f"COALESCE(o.{campo}, 0) <> 0" in cargos
    assert cargos.count(" UNION ALL ") == len(fo.CARGOS_FICHA)


def test_f166_r17_la_persona_es_el_valn_y_las_columnas_de_la_ficha() -> None:
    cargos = _cte(_personas(), "cargos")
    assert "x.valn AS persona_id" in cargos
    assert "x.conide AS obra_id" in cargos


# ===========================================================================
# R18 · Los cargos de +DATOS, solo de obras
# ===========================================================================


def test_f166_r18_conext_solo_de_obras() -> None:
    cargos = _cte(_personas(), "cargos")
    primera = _trocear_cero(cargos, " UNION ALL ")[0]
    assert re.search(r" FROM raw\.conext x JOIN raw\.obr o ON o\.ide = x\.conide WHERE ", primera), (
        "los códigos '5' y '10' existen también en recursos (tipo 33): JOIN raw.obr"
    )
    assert "LEFT JOIN raw.obr" not in cargos


# ===========================================================================
# R19 · Solo el nombre de la persona, nunca su código
# ===========================================================================


def test_f166_r19_las_uniones_a_con_son_exactamente_estas() -> None:
    assert _uniones_a_con(_personas()) == {"co": "c.obra_id", "pe": "c.persona_id"}
    assert _compacto(RUTA_PERSONAS).count("raw.con ") == 2


def test_f166_r17_la_persona_se_une_con_left_exacto() -> None:
    """Con `JOIN` a secas, el cargo cuya persona no está en `con` se pierde en
    silencio; la fila sale con `nombre_persona` nulo (review F-166, ciclo 1)."""
    assert "LEFT JOIN raw.con pe ON pe.ide = c.persona_id" in _uniones(_personas())


def test_f166_r19_de_la_persona_solo_su_res() -> None:
    usos = set(re.findall(r"\bpe\.\w+", _compacto(RUTA_PERSONAS)))
    assert usos == {"pe.res", "pe.ide"}


def test_f166_r19_no_lee_raw_emp_ni_documentos() -> None:
    assert not re.search(r"raw\.emp\b", _compacto(RUTA_PERSONAS))
    assert not re.search(r"(?i)dni|nif|cif", _personas())


def test_f166_r19_los_unicos_cod_son_el_de_la_obra_y_el_del_campo() -> None:
    assert set(re.findall(r"\b\w+\.cod\b", _compacto(RUTA_PERSONAS))) == {"co.cod", "x.cod"}


# ===========================================================================
# R20 · El sub-paso y los permisos que no cambian
# ===========================================================================


def test_f166_r20_el_sub_paso_va_tras_usuarios_sigrid() -> None:
    from etl_sigrid.application.steps import build_personal_step

    nombres = [s.name for s in build_personal_step.SUB_PASOS]
    assert nombres[-2:] == ["usuarios_sigrid", "obra_personas"]
    sub = build_personal_step.SUB_PASOS[-1]
    assert sub.sql_file == "07_obra_personas.sql"
    assert "07_obra_personas.sql" in (build_personal_step.__doc__ or "")


def test_f166_r20_los_permisos_no_cambian() -> None:
    from config import settings
    from etl_sigrid.infrastructure.postgres import grants

    assert "obra_personas" not in RUTA_GRANTS.read_text(encoding="utf-8")
    assert [t for t, _ in grants.COLUMNAS_ADMINISTRATIVO] == [
        "partes", "partes_lineas", "recursos", "v_pbi_horas_obra_mes",
    ]
    assert "personal" in settings.DEFAULT_CONSUMPTION_SCHEMAS.split(",")
    assert "personal" not in settings.DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS.split(",")
    assert "personal" not in settings.DEFAULT_PERFIL_POSTVENTA_SCHEMAS.split(",")
