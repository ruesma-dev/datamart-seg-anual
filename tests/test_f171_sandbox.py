# tests/test_f171_sandbox.py
"""
F-171 · El perfil ADMINISTRATIVO contra un PostgreSQL REAL y desechable (R17).

Solo con `F171_SANDBOX_DSN` (un Postgres local de usar y tirar, con un superusuario); sin él,
`skip`. El fixture crea una BASE NUEVA y unos ROLES con sufijo aleatorio (los roles son del
clúster) y lo borra todo al terminar, como `tests/test_f164_sandbox.py`.

Corre el PASO REAL (`ApplyGrantsStep`) con el CLIENTE REAL (`PostgresClient`, cuya conexión se
apunta a la sandbox como el dueño) sobre `personal.partes`, `partes_lineas`, `recursos` y
`v_pbi_horas_obra_mes` con sus columnas reales (16, 19, 22 y 10: las de `design.md` §2 y las
fichas de `config/diccionario/personal.yaml`). Así se comprueba lo que un doble no puede: que el
`REVOKE` de tabla se lleva los permisos de columna (por eso van detrás), que el login lee la
lista y nada más, que el bloque es idempotente y que un permiso de columna de otro concedente
aparece en la verificación. Datos SINTÉTICOS, sin ninguna persona real.
"""

from __future__ import annotations

import os
import uuid
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

DSN = os.environ.get("F171_SANDBOX_DSN")

DDL_PERSONAL = """
CREATE SCHEMA personal;
CREATE TABLE personal.partes (parte_id bigint, codigo_parte text, descripcion text, fecha date,
  anio int, mes int, obra_cabecera_id bigint, centro_coste_cabecera_id bigint, estado_id int,
  estado text, activo boolean, fecha_baja date, fecha_modificacion timestamp, num_lineas int,
  lineas_en_otra_obra int, _built_at timestamptz);
CREATE TABLE personal.partes_lineas (linea_id bigint, parte_id bigint, codigo_parte text,
  recurso_id bigint, obra_id bigint, en_seguimiento boolean, partida_id bigint, fecha date,
  anio int, mes int, tipo_hora_id int, tipo_hora text, unidad text, cantidad numeric,
  precio numeric, importe numeric, texto_linea text, _built_at timestamptz,
  cuenta_analitica_id bigint);
CREATE TABLE personal.recursos (recurso_id bigint, codigo_recurso text, nombre_recurso text,
  clase text, tipo_recurso_id int, tipo_recurso text, activo boolean, fecha_baja date, nif text,
  empleado_id bigint, dni text, nombre_pila text, apellido1 text, apellido2 text,
  es_externo boolean, proveedor_id bigint, _built_at timestamptz, empresa_id int,
  nombre_empresa text, clave_recurso text, centro_coste_contrapartida_id bigint,
  cuenta_analitica_contrapartida_id bigint);
CREATE VIEW personal.v_pbi_horas_obra_mes AS
  SELECT l.obra_id, 'O1'::text AS codigo_obra, 'Obra sintetica'::text AS nombre_obra, l.anio,
         l.mes, r.tipo_recurso, r.es_externo, count(DISTINCT r.recurso_id) AS recursos,
         sum(l.cantidad) AS horas, sum(l.importe) AS importe
  FROM personal.partes_lineas l JOIN personal.recursos r USING (recurso_id)
  GROUP BY 1, 2, 3, 4, 5, 6, 7;
INSERT INTO personal.recursos (recurso_id, nombre_recurso, clase, nif, dni, es_externo, empresa_id)
  VALUES (1, 'PERSONA SINTETICA', 'PERSONA', 'X0000000T', '00000000', false, 1);
INSERT INTO personal.partes (parte_id, codigo_parte, descripcion, fecha, anio, mes)
  VALUES (1, 'PT26/00001', 'texto libre sintetico', '2026-11-02', 2026, 11);
INSERT INTO personal.partes_lineas (linea_id, parte_id, recurso_id, obra_id, fecha, anio, mes,
  unidad, cantidad, precio, importe, texto_linea)
  VALUES (1, 1, 1, 10, '2026-11-02', 2026, 11, 'MES', 0.5, 10, 5, 'texto sintetico');
CREATE SCHEMA mart;
CREATE TABLE mart.obras (obra_id bigint);
CREATE SCHEMA _meta;
CREATE TABLE _meta.diccionario (x int);
CREATE SCHEMA tesoreria;
CREATE TABLE tesoreria.efectos (efecto_id bigint);
CREATE SCHEMA postventa_restringida;
CREATE TABLE postventa_restringida.contactos (contacto_id bigint);
CREATE SCHEMA compras_restringida;
CREATE TABLE compras_restringida.documento_alarmas (alarma_id bigint);
"""

ESQUEMAS_R = ["mart", "cierre", "compras", "maestro", "retenciones", "descompuestos", "postventa",
              "stg", "aux", "_meta"]


@pytest.fixture(scope="module")
def sandbox():
    if not DSN:
        pytest.skip("sin F171_SANDBOX_DSN: la sandbox SQL de F-171 no se ejecuta")
    import psycopg
    from psycopg.conninfo import make_conninfo

    sufijo = uuid.uuid4().hex[:8]
    roles = SimpleNamespace(
        dueno=f"f171_etl_{sufijo}", estandar=f"f171_ro_{sufijo}", grupo=f"f171_grp_{sufijo}",
        login=f"f171_login_{sufijo}", otro=f"f171_otro_{sufijo}", admin=f"f171_admin_{sufijo}")
    base = f"f171_sandbox_{sufijo}"
    with psycopg.connect(DSN, autocommit=True) as su:
        su.execute(f'CREATE ROLE "{roles.dueno}" NOLOGIN')
        for nombre in (roles.estandar, roles.grupo, roles.otro):
            su.execute(f'CREATE ROLE "{nombre}" NOLOGIN')
        su.execute(f'CREATE ROLE "{roles.login}" LOGIN')
        su.execute(f'GRANT "{roles.grupo}" TO "{roles.login}" WITH INHERIT TRUE, SET FALSE')
        # el administrador de Azure: no superusuario, miembro del dueño con INHERIT
        su.execute(f'CREATE ROLE "{roles.admin}" LOGIN CREATEROLE')
        su.execute(f'GRANT "{roles.dueno}" TO "{roles.admin}" WITH INHERIT TRUE')
        su.execute(f'CREATE DATABASE "{base}" OWNER "{roles.dueno}"')
    try:
        info = make_conninfo(DSN, dbname=base)
        with psycopg.connect(info, autocommit=True) as c:
            c.execute(f'SET ROLE "{roles.dueno}"')
            c.execute(DDL_PERSONAL)
            c.execute("RESET ROLE")
            yield SimpleNamespace(info=info, roles=roles, base=base, conexion=c)
    finally:
        with psycopg.connect(DSN, autocommit=True) as su:
            su.execute(f'DROP DATABASE IF EXISTS "{base}" WITH (FORCE)')
            for nombre in (roles.login, roles.grupo, roles.estandar, roles.otro, roles.admin,
                           roles.dueno):
                su.execute(f'DROP ROLE IF EXISTS "{nombre}"')


def _cliente(sb):
    """El cliente REAL con su conexión apuntada a la sandbox, como el dueño."""
    import psycopg

    from etl_sigrid.infrastructure.postgres.postgres_client import PostgresClient

    cliente = PostgresClient.__new__(PostgresClient)
    cliente._target_db = sb.base  # type: ignore[attr-defined]
    cliente._bootstrap_done = True  # type: ignore[attr-defined]

    @contextmanager
    def conexion():
        with psycopg.connect(sb.info, autocommit=True) as c:
            c.execute(f'SET ROLE "{sb.roles.dueno}"')
            yield c

    cliente.connection = conexion  # type: ignore[method-assign]
    return cliente


def _paso(sb):
    from etl_sigrid.application.steps.apply_grants_step import ApplyGrantsStep

    r = sb.roles
    pg = SimpleNamespace(
        readonly_role=r.estandar, set_role=r.dueno,
        consumption_schema_list=list(ESQUEMAS_R), excluded_table_list=[],
        vetoed_schema_list=["postventa_restringida", "compras_restringida"],
        restricted_role="", restricted_schema_list=["postventa_restringida", "compras_restringida"],
        total_role="", total_vetoed_schema_list=[],
        perfil_restringido_group="", perfil_restringido_login="",
        perfil_restringido_schema_list=list(ESQUEMAS_R), perfil_restringido_excluded_table_list=[],
        perfil_postventa_group="", perfil_administrativo_group=r.grupo,
        perfil_administrativo_login=r.login,
    )
    return ApplyGrantsStep(SimpleNamespace(postgres=pg), client=_cliente(sb)).run()


def _como_login(sb, consulta: str):
    import psycopg

    with psycopg.connect(sb.info, autocommit=True) as c:
        c.execute(f'SET ROLE "{sb.roles.login}"')
        return c.execute(consulta).fetchall()


def _huella(sb) -> list[tuple]:
    """Todo lo que el login puede leer: columna a columna y tabla a tabla, de todo el catálogo."""
    login = sb.roles.login
    return sb.conexion.execute(
        """
        SELECT n.nspname, c.relname, a.attname,
               has_column_privilege(%s, c.oid, a.attnum, 'SELECT'),
               has_table_privilege(%s, c.oid, 'SELECT'),
               has_schema_privilege(%s, n.oid, 'USAGE')
        FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relkind IN ('r', 'v') AND a.attnum > 0 AND NOT a.attisdropped
          AND n.nspname NOT LIKE 'pg\\_%%' AND n.nspname <> 'information_schema'
        ORDER BY 1, 2, 3
        """, (login, login, login)).fetchall()


def test_f171_r17_el_paso_real_termina_en_success_con_todo_ok(sandbox) -> None:
    resultado = _paso(sandbox)
    assert resultado.status.name == "SUCCESS", resultado.error_message
    md = resultado.metadata
    for clave in ("verificacion_administrativo", "pertenencias_administrativo",
                  "columnas_administrativo", "filtraciones_administrativo"):
        assert md[clave] == "ok", (clave, md[clave])
    # cierre/compras/... no existen en la sandbox: «falta USAGE» solo en esos (leer de menos)
    assert "personal" not in md["acceso_administrativo"]


def test_f171_r17_el_login_lee_las_columnas_de_la_lista(sandbox) -> None:
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    _paso(sandbox)
    for objeto, columnas in COLUMNAS_ADMINISTRATIVO:
        _como_login(sandbox, f"SELECT {', '.join(columnas)} FROM personal.{objeto}")
    filas = _como_login(sandbox, (
        "SELECT r.nombre_recurso, l.obra_id, l.fecha, l.unidad, l.cantidad "
        "FROM personal.partes_lineas l JOIN personal.recursos r USING (recurso_id)"))
    assert [tuple(map(str, f)) for f in filas] == [("PERSONA SINTETICA", "10", "2026-11-02",
                                                    "MES", "0.5")]


@pytest.mark.parametrize("consulta", [
    "SELECT * FROM personal.partes",
    "SELECT * FROM personal.partes_lineas",
    "SELECT * FROM personal.recursos",
    "SELECT * FROM personal.v_pbi_horas_obra_mes",
    "SELECT nif FROM personal.recursos",
    "SELECT dni FROM personal.recursos",
    "SELECT codigo_recurso FROM personal.recursos",
    "SELECT importe FROM personal.partes_lineas",
    "SELECT precio FROM personal.partes_lineas",
    "SELECT texto_linea FROM personal.partes_lineas",
    "SELECT descripcion FROM personal.partes",
    "SELECT importe FROM personal.v_pbi_horas_obra_mes",
    "SELECT 1 FROM tesoreria.efectos",
    "SELECT 1 FROM postventa_restringida.contactos",
    "SELECT 1 FROM compras_restringida.documento_alarmas",
])
def test_f171_r17_lo_demas_da_permission_denied(sandbox, consulta: str) -> None:
    import psycopg

    _paso(sandbox)
    with pytest.raises(psycopg.errors.InsufficientPrivilege, match="permission denied"):
        _como_login(sandbox, consulta)


def test_f171_r17_reaplicar_dos_veces_deja_lo_mismo(sandbox) -> None:
    _paso(sandbox)
    antes = _huella(sandbox)
    assert _paso(sandbox).status.name == "SUCCESS"
    assert _paso(sandbox).status.name == "SUCCESS"
    assert _huella(sandbox) == antes
    legibles = {f"{n}.{t}.{a}" for n, t, a, col, _tab, _usa in antes if col}
    from etl_sigrid.infrastructure.postgres.grants import COLUMNAS_ADMINISTRATIVO

    lista = {f"personal.{o}.{c}" for o, cols in COLUMNAS_ADMINISTRATIVO for c in cols}
    assert {c for c in legibles if c.startswith("personal.")} == lista
    assert not [t for n, t, _a, _c, tab, _u in antes if n == "personal" and tab], (
        "ni una tabla entera de personal")


def test_f171_r6_el_revoke_de_tabla_se_lleva_los_permisos_de_columna(sandbox) -> None:
    """La premisa del orden de R6 (si fallara, T7 manda PARAR: `blocked`)."""
    c, r = sandbox.conexion, sandbox.roles
    _paso(sandbox)
    c.execute(f'SET ROLE "{r.dueno}"')
    c.execute(f'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA personal FROM "{r.grupo}"')
    c.execute("RESET ROLE")
    (lee,) = c.execute("SELECT has_any_column_privilege(%s, 'personal.partes', 'SELECT')",
                       (r.login,)).fetchone()
    assert lee is False
    assert _paso(sandbox).status.name == "SUCCESS", "la nocturna lo repone"


def test_f171_r17_un_grant_de_otro_concedente_aparece_en_la_verificacion(sandbox) -> None:
    c, r = sandbox.conexion, sandbox.roles
    _paso(sandbox)
    c.execute(f'SET ROLE "{r.dueno}"')
    c.execute(f'GRANT USAGE ON SCHEMA personal TO "{r.otro}"')
    c.execute(f'GRANT SELECT (importe) ON personal.partes_lineas TO "{r.otro}" WITH GRANT OPTION')
    c.execute(f'SET ROLE "{r.otro}"')
    c.execute(f'GRANT SELECT (importe) ON personal.partes_lineas TO "{r.grupo}"')
    c.execute("RESET ROLE")
    try:
        resultado = _paso(sandbox)
        assert resultado.status.name == "FAILED"
        assert "personal.partes_lineas.importe (SELECT)" in resultado.error_message
        assert resultado.metadata["verificacion_administrativo"][r.grupo] == [
            "personal.partes_lineas.importe (SELECT)"]
    finally:
        c.execute(f'SET ROLE "{r.otro}"')
        c.execute(f'REVOKE SELECT (importe) ON personal.partes_lineas FROM "{r.grupo}"')
        c.execute(f'SET ROLE "{r.dueno}"')
        c.execute(f'REVOKE ALL ON personal.partes_lineas FROM "{r.otro}" CASCADE')
        c.execute(f'REVOKE USAGE ON SCHEMA personal FROM "{r.otro}"')
        c.execute("RESET ROLE")
    assert _paso(sandbox).status.name == "SUCCESS"


def test_f171_r17_un_permiso_de_columna_en_lo_vetado_cuenta_para_todos(sandbox) -> None:
    """R12 (D8): el estándar con una COLUMNA de un esquema vetado es una lectura indebida."""
    c, r = sandbox.conexion, sandbox.roles
    c.execute(f'GRANT USAGE ON SCHEMA compras_restringida TO "{r.otro}"')
    c.execute(f'GRANT SELECT (alarma_id) ON compras_restringida.documento_alarmas TO "{r.otro}" '
              "WITH GRANT OPTION")
    c.execute(f'SET ROLE "{r.otro}"')
    c.execute(f'GRANT SELECT (alarma_id) ON compras_restringida.documento_alarmas TO "{r.estandar}"')
    c.execute("RESET ROLE")
    try:
        resultado = _paso(sandbox)
        assert resultado.status.name == "FAILED"
        assert "compras_restringida.documento_alarmas (SELECT)" in resultado.error_message
        assert r.estandar in resultado.error_message
    finally:
        c.execute(f'REVOKE ALL ON compras_restringida.documento_alarmas FROM "{r.otro}" CASCADE')
        c.execute(f'REVOKE USAGE ON SCHEMA compras_restringida FROM "{r.otro}"')
    assert _paso(sandbox).status.name == "SUCCESS"


def test_f171_r15_el_revoke_del_administrador_se_lleva_las_columnas_del_dueno(sandbox) -> None:
    """Por qué el 5 septies b) de `02_roles.sql` NO veta `personal` (desviación justificada).

    El administrador de Azure no es superusuario pero es miembro de `sigrid_dm_etl` con
    INHERIT (`01_create_database.sql`): su REVOKE se registra como del DUEÑO y se lleva los
    permisos de columna que el dueño acaba de dar.
    """
    import psycopg

    _paso(sandbox)
    r = sandbox.roles
    with psycopg.connect(sandbox.info, autocommit=True) as c:
        c.execute(f'SET ROLE "{r.admin}"')
        c.execute(f'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA personal FROM "{r.grupo}"')
        c.execute("RESET ROLE")
        (lee,) = c.execute("SELECT has_column_privilege(%s, 'personal.partes', 'parte_id', "
                           "'SELECT')", (r.login,)).fetchone()
    assert lee is False
    assert _paso(sandbox).status.name == "SUCCESS"
