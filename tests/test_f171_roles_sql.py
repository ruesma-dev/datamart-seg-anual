# tests/test_f171_roles_sql.py
"""
F-171 · La provisión del perfil ADMINISTRATIVO en `infra/sql/02_roles.sql` (R15) y que
`personal` no tenga funciones `SECURITY DEFINER` (R16). Solo texto: sin red ni BBDD.
"""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ROLES_SQL = RAIZ / "infra" / "sql" / "02_roles.sql"
DIR_PERSONAL = RAIZ / "etl_sigrid" / "infrastructure" / "postgres" / "sql" / "personal"

GRUPO = "sigrid_dm_perfil_administrativo_ro"
LOGIN = "mcp_sigrid_dm_administrativo"


def _sql() -> str:
    """El fichero sin las líneas de comentario: una cita no ejecuta nada."""
    return "\n".join(linea for linea in ROLES_SQL.read_text(encoding="utf-8").splitlines()
                     if not linea.lstrip().startswith("--"))


def _primera_escritura(sql: str) -> int:
    return min(sql.index("CREATE ROLE"), sql.index("ALTER ROLE"))


def _transaccion(sql: str) -> tuple[int, int]:
    return sql.index("\nBEGIN;"), sql.index("\nCOMMIT;")


def _bloque_dueno(sql: str) -> str:
    """El DO del 5 septies a): el que concede al grupo lo del restringido."""
    inicio = sql.index("FOREACH esquema_a IN ARRAY")
    return sql[sql.rindex("DO $$", 0, inicio):sql.index("$$;", inicio)]


def _bloque_admin(sql: str) -> str:
    """El DO del 5 septies b): el veto como administrador."""
    marcas = [m.start() for m in re.finditer(r"FOR ajeno_a IN", sql)]
    inicio = marcas[-1]
    return sql[sql.rindex("DO $$", 0, inicio):sql.index("$$;", inicio)]


# ===========================================================================
# R15 · contraseña, guarda, roles y CONNECT
# ===========================================================================


def test_f171_r15_la_contrasena_solo_del_entorno_y_sin_valor() -> None:
    sql = _sql()
    linea = "\\getenv administrativo_pwd ADMINISTRATIVO_PWD"
    assert linea in sql and sql.index("\\set ECHO none") < sql.index(linea) < sql.index("PASSWORD")
    bloque = (
        "\\if :{?administrativo_pwd}\n"
        f"ALTER ROLE {LOGIN} WITH LOGIN PASSWORD :'administrativo_pwd';\n"
        f"\\echo '{LOGIN}: contraseña fijada'\n"
        "\\else\n"
        f"\\echo '{LOGIN}: contraseña SIN CAMBIOS'\n"
        "\\endif"
    )
    assert bloque in sql
    assert sql.count("PASSWORD :'administrativo_pwd'") == 1
    assert "PASSWORD" not in sql.split(f"ROLE {GRUPO}")[1].split(";")[0], "el grupo, sin contraseña"


def test_f171_r15_guarda_antes_de_crear_o_cambiar_nada() -> None:
    sql = _sql()
    assert (f"NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{LOGIN}') "
            "AS falta_administrativo") in sql
    bloque = (
        "\\if :falta_administrativo\n"
        "\\if :{?administrativo_pwd}\n"
        "\\else\n"
        f"DO $$ BEGIN RAISE EXCEPTION 'F-171: {LOGIN} no existe y falta ADMINISTRATIVO_PWD "
        "en el entorno (runbook §16)'; END $$;\n"
        "\\endif\n"
        "\\endif"
    )
    assert bloque in sql and sql.index(bloque) < _primera_escritura(sql)


def test_f171_r15_crea_el_grupo_y_el_login_idempotentes() -> None:
    sql = _sql()
    for rol, tipo in ((GRUPO, "NOLOGIN"), (LOGIN, "LOGIN")):
        assert (
            f"SELECT 'CREATE ROLE {rol} {tipo}'\n"
            f"WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}')\n\\gexec"
        ) in sql
    assert f"ALTER ROLE {GRUPO} WITH NOLOGIN NOCREATEDB NOCREATEROLE;" in sql
    assert f"ALTER ROLE {LOGIN} WITH LOGIN NOCREATEDB NOCREATEROLE;" in sql


def test_f171_r15_connect_al_grupo_y_ningun_grant_al_login_salvo_la_pertenencia() -> None:
    sql = _sql()
    assert f"GRANT CONNECT ON DATABASE sigrid_dm TO {GRUPO};" in sql
    concesiones = re.findall(rf"GRANT\b[^;]*?\bTO\s+{LOGIN}\b[^;]*;", sql)
    assert concesiones == [f"GRANT {GRUPO} TO {LOGIN} WITH INHERIT TRUE, SET FALSE;"]
    assert not re.search(rf"\bTO\s+{LOGIN}\b'", sql), "ni dentro de un format() de un DO"
    assert f"GRANT SELECT ON TABLES TO {GRUPO}" not in sql, "ningún privilegio por defecto en GRANT"
    assert f"GRANT SELECT ON ALL TABLES IN SCHEMA personal TO {GRUPO}" not in sql


# ===========================================================================
# R15 · 5 septies a), como dueño: R6 entero
# ===========================================================================


def test_f171_r15_la_mitad_del_dueno_en_la_transaccion_y_como_dueno() -> None:
    from config.settings import DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS

    sql = _sql()
    apertura, cierre = _transaccion(sql)
    bloque = _bloque_dueno(sql)
    pos = sql.index(bloque)
    assert apertura < pos < cierre
    antes = sql[:pos]
    assert antes.rindex("SET ROLE sigrid_dm_etl;") > antes.rindex("RESET ROLE;"), "como sigrid_dm_etl"
    assert pos > sql.index("FOREACH esquema_pv IN ARRAY"), "detrás del 5 sexies a)"
    lista = re.search(r"FOREACH esquema_a IN ARRAY ARRAY\[(.*?)\]", bloque, re.DOTALL)
    assert lista and re.findall(r"'(\w+)'", lista.group(1)) == DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS.split(",")
    for sentencia in (
        f"'GRANT USAGE ON SCHEMA %I TO {GRUPO}'",
        f"'GRANT SELECT ON ALL TABLES IN SCHEMA %I TO {GRUPO}'",
        f"'REVOKE SELECT ON TABLES FROM {GRUPO}'",
        f"'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA %I FROM {GRUPO}'",
        f"'REVOKE ALL PRIVILEGES ON SCHEMA %I FROM {GRUPO}'",
        f"'REVOKE ALL ON TABLES FROM {GRUPO}'",
    ):
        assert sentencia in bloque, sentencia


def test_f171_r15_el_veto_del_dueno_sale_del_catalogo_y_alcanza_personal() -> None:
    from config.settings import DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS

    bloque = _bloque_dueno(_sql())
    consulta = bloque[bloque.index("FOR ajeno_a IN"):bloque.index("LOOP", bloque.index("FOR ajeno_a IN"))]
    suyos = re.search(r"<> ALL \(ARRAY\[(.*?)\]\)", consulta, re.DOTALL)
    assert suyos and re.findall(r"'(\w+)'", suyos.group(1)) == DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS.split(",")
    assert "'personal'" not in consulta, "personal es ajeno: se veta entero ANTES de las columnas"
    assert "'information_schema', 'public'" in consulta and "'pg\\_%'" in consulta


def _columnas_del_sql(bloque: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    pares = re.findall(r"\('(\w+)',\s*ARRAY\[(.*?)\]\)", bloque, re.DOTALL)
    return tuple((objeto, tuple(re.findall(r"'(\w+)'", cols))) for objeto, cols in pares)


def test_f171_r15_las_columnas_son_las_de_r2_y_van_detras_del_veto() -> None:
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    bloque = _bloque_dueno(_sql())
    assert _columnas_del_sql(bloque) == COLUMNAS_ADMINISTRATIVO
    veto = bloque.index("FOR ajeno_a IN")
    usage = bloque.index(f"GRANT USAGE ON SCHEMA personal TO {GRUPO}")
    columnas = bloque.index(f"'GRANT SELECT (%s) ON personal.%I TO {GRUPO}'")
    assert veto < usage < columnas, "un REVOKE de tabla se lleva los permisos de columna"
    assert "to_regnamespace('personal')" in bloque
    assert "to_regclass(" in bloque and "NOT a.attisdropped" in bloque, "solo lo que existe (R7)"
    assert "quote_ident(a.attname)" in bloque, "cada columna citada"


# ===========================================================================
# R15 · 5 septies b), como administrador
# ===========================================================================


def test_f171_r15_la_mitad_del_administrador_veto_y_pertenencia_al_final() -> None:
    from config.settings import DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS

    sql = _sql()
    apertura, cierre = _transaccion(sql)
    bloque = _bloque_admin(sql)
    pos = sql.index(bloque)
    assert apertura < pos < cierre
    antes = sql[:pos]
    assert antes.rindex("RESET ROLE;") > antes.rindex("SET ROLE sigrid_dm_etl;"), "como administrador"
    assert pos > sql.index("GRANT sigrid_dm_perfil_postventa_ro TO mcp_sigrid_dm_postventa"), (
        "detrás del 5 sexies b)")
    consulta = bloque[bloque.index("FOR ajeno_a IN"):bloque.index("LOOP", bloque.index("FOR ajeno_a IN"))]
    for suyo in DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS.split(","):
        assert f"'{suyo}'" in consulta, suyo
    # Desviación justificada (progress/impl_F-171.md): el administrador hereda de sigrid_dm_etl,
    # así que su REVOKE se registra como del DUEÑO y se llevaría los permisos de columna.
    assert "'personal'" in consulta, "personal fuera de ESTE veto: lo veta el dueño en a)"
    for sentencia in (f"'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA %I FROM {GRUPO}'",
                      f"'REVOKE ALL PRIVILEGES ON SCHEMA %I FROM {GRUPO}'"):
        assert sentencia in bloque
    pertenencia = sql.index(f"GRANT {GRUPO} TO {LOGIN} WITH INHERIT TRUE, SET FALSE;")
    assert pos < pertenencia < cierre, "después de los vetos y dentro de la transacción"
    assert sql[pos:pertenencia].count("SET ROLE sigrid_dm_etl;") == 0


# ===========================================================================
# R15 · punto 6
# ===========================================================================


def _final() -> str:
    return _sql().split("\nCOMMIT;", 1)[1]


def test_f171_r15_comprobacion_final_los_once_roles() -> None:
    final = _final()
    consulta = re.search(r"SELECT rolname, rolcanlogin, rolsuper.*?;", final, re.DOTALL)
    assert consulta
    roles = set(re.findall(r"'(\w+)'", consulta.group(0)))
    assert {GRUPO, LOGIN} <= roles and len(roles) == 11


def test_f171_r15_comprobacion_final_del_login_administrativo() -> None:
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    final = _final()
    assert (
        "FROM pg_auth_members AS m\n"
        "JOIN pg_roles AS r ON r.oid = m.member\n"
        "JOIN pg_roles AS g ON g.oid = m.roleid\n"
        f"WHERE r.rolname = '{LOGIN}'"
    ) in final
    for objeto, columnas in COLUMNAS_ADMINISTRATIVO:
        assert (f"has_column_privilege('{LOGIN}', to_regclass('personal.{objeto}'), "
                f"'{columnas[0]}', 'SELECT')") in final, objeto
        assert f"has_table_privilege('{LOGIN}', to_regclass('personal.{objeto}'), 'SELECT')" in final
    for objeto, columna in (("recursos", "nif"), ("recursos", "dni"), ("recursos", "empleado_id"),
                            ("partes_lineas", "precio"), ("partes_lineas", "importe"),
                            ("recursos", "codigo_recurso")):
        assert (f"has_column_privilege('{LOGIN}', to_regclass('personal.{objeto}'), "
                f"'{columna}', 'SELECT')") in final, columna
    for esquema in ("postventa_restringida", "compras_restringida", "tesoreria", "contabilidad",
                    "raw", "ventas"):
        assert f"has_schema_privilege('{LOGIN}', '{esquema}', 'USAGE')" in final, esquema
    assert f"has_schema_privilege('{LOGIN}', 'personal', 'USAGE')" in final
    assert f"WHERE grantee = '{LOGIN}'" in final


def test_f171_r15_la_cabecera_explica_el_perfil() -> None:
    texto = ROLES_SQL.read_text(encoding="utf-8")
    cabecera = texto.split("\\set ON_ERROR_STOP on", 1)[0]
    for cosa in (GRUPO, LOGIN, "ADMINISTRATIVO_PWD", "F-171", "5 septies"):
        assert cosa in cabecera, cosa


def test_f171_r15_sin_contrasenas_escritas() -> None:
    for linea in ROLES_SQL.read_text(encoding="utf-8").splitlines():
        if "administrativo" in linea.lower() and "PASSWORD" in linea.upper():
            assert ":'administrativo_pwd'" in linea or linea.lstrip().startswith("--"), linea


# ===========================================================================
# R16 · sin SECURITY DEFINER en `personal`
# ===========================================================================


def test_f171_r16_personal_no_declara_security_definer() -> None:
    ficheros = sorted(DIR_PERSONAL.glob("*.sql"))
    assert ficheros, "el SQL de personal existe"
    con_definer = [f.name for f in ficheros
                   if re.search(r"SECURITY\s+DEFINER", f.read_text(encoding="utf-8"), re.IGNORECASE)]
    assert con_definer == []


def test_f171_r16_el_barrido_caza_un_security_definer() -> None:
    muestra = "CREATE FUNCTION personal.f() RETURNS int LANGUAGE sql\n  security   definer AS 'select 1';"
    assert re.search(r"SECURITY\s+DEFINER", muestra, re.IGNORECASE)
