# etl_sigrid/infrastructure/postgres/postgres_client.py
"""
Cliente Postgres del ETL. Responsabilidades:

  1. Auto-bootstrap perezoso: la primera vez que cualquier método toca Postgres,
     se asegura de que la BBDD existe (la crea si no), los schemas están creados,
     y la tabla _meta.etl_runs existe. El usuario no tiene que ejecutar nada
     manualmente.
  2. Conectarse con psycopg 3.
  3. Crear dinámicamente tablas raw.* a partir de la metadata de Sigrid
     (CREATE TABLE IF NOT EXISTS con tipos derivados de INFORMATION_SCHEMA).
  4. Cargar masivamente con COPY FROM STDIN (10-100x más rápido que INSERT).
  5. Soportar carga incremental (cursor sobre MAX(ide) ya cargado).

Toda la mecánica está encapsulada aquí. Los Steps de la capa application no
saben de psycopg, solo invocan métodos limpios.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from time import sleep
from typing import TYPE_CHECKING, Any

import psycopg
from psycopg import sql
from psycopg.types.json import Json

from etl_sigrid.domain.coherencia import EstadoPaso, EstadoTablaRaw
from etl_sigrid.domain.ejecucion import MOTIVO_HUERFANA
from etl_sigrid.domain.entities import ColumnSpec
from etl_sigrid.domain.perfil_carga import FilaPerfil
from etl_sigrid.domain.tiemod import COLUMNA_TIEMOD, EstadoTiemod
from etl_sigrid.domain.ventana import ObraCensada
from etl_sigrid.infrastructure.logging_config import get_logger
from etl_sigrid.infrastructure.postgres.conninfo import safe_dsn
from etl_sigrid.infrastructure.postgres.fingerprint import build_estructura_query
from etl_sigrid.infrastructure.postgres.frescura import FilaFrescura
from etl_sigrid.infrastructure.postgres.grants import (
    ESQUEMA_COLUMNAS_ADMINISTRATIVO,
    build_columnas_administrativo_statements,
    build_perfil_restringido_statements,
    build_readonly_grant_statements,
    build_restricted_grant_statements,
    build_veto_statements,
    partir_tabla_cualificada,
)
from etl_sigrid.infrastructure.postgres.reintento_conexion import (
    abrir_con_reintento,
    psycopg_en_debug,
)
from etl_sigrid.infrastructure.postgres.timings import Timing

if TYPE_CHECKING:  # pragma: no cover - solo para anotaciones
    from etl_sigrid.infrastructure.postgres.sesion_carga import SesionDeCarga

logger = get_logger(__name__)


# Schemas del data mart
SCHEMAS = ("raw", "aux", "stg", "mart", "_meta")

# Las dos columnas que el ETL añade a cada tabla de `raw` y que NO vienen de
# Sigrid. Quedan fuera de la comparación de esquema de `ensure_raw_table`: si
# entraran, se leerían como columnas «sobrantes» del destino y ensuciarían el
# log con un aviso falso por tabla y por noche.
COLUMNAS_TECNICAS_RAW = frozenset({"_ingested_at", "_source_tiemod"})

# Alias de tipos de Postgres. El catálogo devuelve el nombre canónico
# (`character varying`) y el ETL escribe el alias corto (`VARCHAR`): sin esta
# tabla, comparar tipos daría un falso positivo en cada columna de cada tabla.
_ALIAS_TIPOS_PG = {
    "character varying": "varchar",
    "character": "char",
    "timestamp without time zone": "timestamp",
    "timestamp with time zone": "timestamptz",
    "time without time zone": "time",
    "time with time zone": "timetz",
    "decimal": "numeric",
    "int8": "bigint",
    "int4": "integer",
    "int2": "smallint",
    "float8": "double precision",
    "bool": "boolean",
}

# Columnas reales de una tabla, con su tipo tal y como Postgres lo escribe.
# Se lee de `pg_attribute` y no de `information_schema.columns` porque
# `format_type` devuelve el tipo CON su precisión —`character varying(30)`,
# `numeric(18,4)`—, que es lo que hay que comparar.
_SQL_COLUMNAS_REALES = """
    SELECT a.attname, format_type(a.atttypid, a.atttypmod)
    FROM pg_attribute a
    JOIN pg_class c ON c.oid = a.attrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = %s
      AND c.relname = %s
      AND a.attnum > 0
      AND NOT a.attisdropped
    ORDER BY a.attnum
"""


def _tipo_normalizado(tipo: str) -> str:
    """
    Reduce un tipo de Postgres a una forma canónica comparable.

    `VARCHAR(30)` y `character varying(30)` son el mismo tipo escrito de dos
    maneras: el ETL usa la primera al crear la tabla y el catálogo devuelve la
    segunda al leerla. Esta función las iguala para que el aviso de «tipo que
    ya no casa» solo salte cuando el tipo cambia de verdad.
    """
    texto = " ".join(tipo.strip().lower().split())

    # `partition` y no `find`: `find` obliga a comparar contra el centinela -1
    # dos veces, y esas dos comparaciones son huecos de test que no se pueden
    # cerrar —un tipo con `)` y sin `(` no existe—. Con `partition` el
    # «no lo encontré» es la cadena vacía del separador y no hay centinela.
    argumentos = ""
    antes, abre, resto = texto.partition("(")
    if abre:
        dentro, cierra, cola = resto.partition(")")
        if cierra:
            argumentos = dentro.replace(" ", "")
            texto = " ".join(f"{antes} {cola}".split())

    base = _ALIAS_TIPOS_PG.get(texto, texto)
    return f"{base}({argumentos})" if argumentos else base


# Cuántas mediciones devolver cuando no hay un arranque de `ingest_raw` al que
# anclarse. Evita volcar el histórico entero de _meta.etl_runs.
TIMINGS_SIN_ANCLA = 100

# Una cadena de conexión, o algo que la produzca. Es callable porque con
# autenticación Entra la "contraseña" es un token que caduca y hay que
# resolverlo en cada conexión, no una vez al arrancar.
ConnInfo = str | Callable[[], str]

#: Una apertura sana tarda menos de un segundo; más de esto se registra (F-148).
UMBRAL_CONEXION_LENTA_S = 2.0


# --- Troceo y puerta de disco del build de plan_mensual (F-019) -------------

# Gigabyte binario: es la unidad en la que Azure declara el disco del Flexible
# Server (64 GB desde el 2026-08-29; 32 antes) y en la que se compara
# `PG_DISCO_TOTAL_GB`. El tamaño no se cablea aquí: lo dice esa variable.
BYTES_POR_GB = 1024 * 1024 * 1024

# Ocupación del disco del SERVIDOR, no de nuestra base: el disco es compartido
# con otros CINCO inquilinos —`albaranes`, `partes`, `dedicacion`, `postventa`
# y `facturas`—, y lo que hay que vigilar es el total.
#
# `pg_database_size` sobre otra base exige normalmente privilegio CONNECT, y
# durante un año el rol del ETL lo tuvo sobre todas las que había (frontera
# medida en F-005). Dejó de ser verdad sin que nadie nos avisara: el 2026-09-07
# apareció `facturas`, con dueño propio (`facturas_owner`) y sin CONNECT para
# nosotros, y la nocturna murió justo aquí —«permission denied for database
# facturas»— sin llegar al tramo 1 y sin tocar una tabla; está contado en
# progress/incidencia_nocturna_20260907.md.
#
# La frontera de hoy YA NO es CONNECT. El 2026-09-07 el humano concedió a
# `sigrid_dm_etl` el rol predefinido `pg_read_all_stats`, que permite
# `pg_database_size` sobre CUALQUIER base sin CONNECT y sin dar acceso a sus
# datos, y que además cubre las bases que se creen en el futuro: eso es lo que
# de verdad falló, que la lista de inquilinos crece sola. Verificado ese mismo
# día: `pg_has_role('sigrid_dm_etl','pg_read_all_stats','member')` devuelve `t`
# y esta consulta devuelve las nueve bases del servidor.
#
# No cuenta WAL ni logs del servidor: ese hueco lo absorbe el margen entre el
# límite (80 %) y la protección de Azure (~95 %).
SQL_OCUPACION_DISCO = "SELECT SUM(pg_database_size(datname)) FROM pg_database"

# F-135 (R18): lo que un rol PUEDE leer de verdad, preguntado al catálogo con
# `has_*_privilege`, que resuelve herencia de roles, PUBLIC y concesiones de
# cualquier concedente. Es la comprobación que no se fía del REVOKE: un REVOKE
# solo quita lo concedido por el mismo concedente (la lección de F-068), y una
# concesión hecha a mano por el administrador sobreviviría en silencio.
SQL_LECTURAS_ESQUEMAS = """
    SELECT n.nspname
    FROM pg_namespace n
    WHERE n.nspname = ANY(%s)
      AND has_schema_privilege(%s, n.oid, 'USAGE')
    ORDER BY n.nspname
"""
#
# F-171 (R12, D8): `has_any_column_privilege` y no `has_table_privilege`. Es cierto
# si el rol lee la tabla entera O ALGUNA de sus columnas: un permiso de columna
# sobre un objeto vetado es una lectura indebida para TODOS los perfiles, y
# `has_table_privilege` no lo ve. Sin falsos positivos: a ningún rol se le da un
# permiso de columna en un esquema que tenga vetado.
SQL_LECTURAS_TABLAS = """
    SELECT n.nspname || '.' || c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'v', 'm', 'p', 'f')
      AND (n.nspname = ANY(%s) OR n.nspname || '.' || c.relname = ANY(%s))
      AND has_any_column_privilege(%s, c.oid, 'SELECT')
    ORDER BY 1
"""

# F-171 (R8 b): las columnas de un esquema que un rol PUEDE leer, una a una.
# `has_column_privilege` es cierto con el permiso de la columna o el de la tabla
# entera, y resuelve herencia y PUBLIC: dice lo que leería el login de verdad.
# Devuelve `esquema.objeto.columna`, ordenado. Solo catálogo.
SQL_COLUMNAS_LEGIBLES = """
    SELECT n.nspname || '.' || c.relname || '.' || a.attname
    FROM pg_attribute a
    JOIN pg_class c ON c.oid = a.attrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = %s
      AND c.relkind IN ('r', 'v', 'm', 'p', 'f')
      AND a.attnum > 0
      AND NOT a.attisdropped
      AND has_column_privilege(%s, c.oid, a.attnum, 'SELECT')
    ORDER BY 1
"""

# F-171 (R7): las columnas que EXISTEN hoy de unos objetos de un esquema. Un
# `GRANT SELECT (col)` sobre una columna o un objeto ausentes falla: se concede
# solo lo que está y lo demás se avisa. Devuelve (objeto, columna). Solo catálogo.
SQL_COLUMNAS_EXISTENTES = """
    SELECT c.relname, a.attname
    FROM pg_attribute a
    JOIN pg_class c ON c.oid = a.attrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = %s
      AND c.relname = ANY(%s)
      AND c.relkind IN ('r', 'v', 'm', 'p', 'f')
      AND a.attnum > 0
      AND NOT a.attisdropped
    ORDER BY c.relname, a.attnum
"""

# F-136 (R10): los esquemas a los que un login NO llega. Es la comprobación de
# que el login total lee lo que debe: su lectura es heredada (miembro del rol
# general y del autorizado) y `has_schema_privilege` resuelve esa herencia y
# PUBLIC. Los esquemas que no existen no salen: no hay nada que leer en ellos.
SQL_ESQUEMAS_SIN_USAGE = """
    SELECT n.nspname
    FROM pg_namespace n
    WHERE n.nspname = ANY(%s)
      AND NOT has_schema_privilege(%s, n.oid, 'USAGE')
    ORDER BY 1
"""

# F-141 (R13): las vistas de los esquemas del perfil restringido que, DIRECTAMENTE
# o por otras vistas, leen un esquema que no ve o un objeto excluido. Una vista
# se ejecuta con los permisos de su dueño: quien la lee, lee lo que ella lee.
# `lecturas` son las aristas vista -> relación que leen sus reglas (`pg_rewrite`
# + `pg_depend`), sin la que cada regla tiene con su propia vista; `alcance` es
# su clausura transitiva (vista sobre vista) desde las vistas del perfil. Solo
# catálogo. Devuelve pares (vista, objeto alcanzado), `esquema.nombre`.
SQL_VISTAS_QUE_FILTRAN = """
    WITH RECURSIVE lecturas AS (
        SELECT DISTINCT r.ev_class AS vista, d.refobjid AS objeto
        FROM pg_rewrite r
        JOIN pg_depend d
          ON d.classid = 'pg_rewrite'::regclass
         AND d.objid = r.oid
         AND d.refclassid = 'pg_class'::regclass
         AND d.refobjid <> r.ev_class
    ),
    alcance AS (
        SELECT l.vista, l.objeto
        FROM lecturas l
        JOIN pg_class vis ON vis.oid = l.vista
        JOIN pg_namespace nvis ON nvis.oid = vis.relnamespace
        WHERE nvis.nspname = ANY(%s)
        UNION
        SELECT a.vista, l.objeto
        FROM alcance a
        JOIN lecturas l ON l.vista = a.objeto
    )
    SELECT DISTINCT nvis.nspname || '.' || vis.relname, nobj.nspname || '.' || obj.relname
    FROM alcance a
    JOIN pg_class vis ON vis.oid = a.vista
    JOIN pg_namespace nvis ON nvis.oid = vis.relnamespace
    JOIN pg_class obj ON obj.oid = a.objeto
    JOIN pg_namespace nobj ON nobj.oid = obj.relnamespace
    WHERE nobj.nspname = ANY(%s)
       OR nobj.nspname || '.' || obj.relname = ANY(%s)
    ORDER BY 1, 2
"""

# F-141 (R14): tablas y vistas de los esquemas del perfil cuyo nombre casa con
# el patrón vigilado (`mayor`, sin distinguir mayúsculas): el mayor analítico
# de F-127 que naciera sin estar excluido.
SQL_OBJETOS_VIGILADOS = """
    SELECT n.nspname || '.' || c.relname
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'v', 'm', 'p', 'f')
      AND n.nspname = ANY(%s)
      AND c.relname ~* %s
    ORDER BY 1
"""

# F-141 (R17): los roles de los que un rol ES miembro (no sus miembros: el
# administrador que creó el grupo es miembro suyo con ADMIN OPTION, y eso no da
# al grupo nada). El login del perfil solo puede serlo de su grupo; el grupo, de
# ninguno.
SQL_PERTENENCIAS = """
    SELECT DISTINCT g.rolname
    FROM pg_auth_members m
    JOIN pg_roles g ON g.oid = m.roleid
    JOIN pg_roles u ON u.oid = m.member
    WHERE u.rolname = %s
    ORDER BY 1
"""

# Peso de cada obra = filas de raw.obrparpre que le tocan, ponderando la rama
# master por el número de posiciones de su `planif`, que es lo que de verdad
# explota el CROSS JOIN LATERAL. Las filas de reales (amb 3/7) no se explotan:
# pesan una. Es una agregación sin ventanas, así que no derrama como el build.
SQL_PESOS_PLAN_MENSUAL = """
SELECT
    pp.obra_id,
    SUM(
        CASE
            WHEN pp.ambito_id IN (8, 11)
                THEN COALESCE(
                    cardinality(
                        string_to_array(NULLIF(TRIM(op.planif), ''), '|')
                    ),
                    0
                )
            ELSE 1
        END
    )::BIGINT AS peso
FROM stg.presupuesto pp
JOIN raw.obrparpre op ON op.ide = pp.presupuesto_id
WHERE pp.ambito_id IN (3, 7, 8, 11)
GROUP BY pp.obra_id
"""


# --- La ventana de negocio (F-025) ------------------------------------------
#
# Las consultas van como constantes de módulo, igual que las de F-019 y F-024,
# para que los tests estáticos lean EXACTAMENTE el SQL que se envía y no una
# reconstrucción parecida.

# EL CENSO. Una fila por obra con todo lo que hace falta para decidir sobre
# ella. Se une a `_meta.obra_build` por la IZQUIERDA: una obra que nunca se ha
# construido sale igual, con el registro a nulo, y entra por R18. Un INNER JOIN
# la escondería, que es justo el silencio que esta feature elimina.
#
# EL UNIVERSO ES `raw.obr JOIN raw.con`, la misma definición de obra que usa
# `maestro.obras` (`c.ide = o.ide`: la obra ES un concepto). Se replica aquí en
# vez de leer la vista por dos razones: `maestro.obras` la construye
# `build_maestros`, que en `run-all` va DESPUÉS de este build, y en una base
# recién creada todavía no existe. Leyendo `raw` no hay dependencia de orden y
# el estado es el de la ingesta de esta misma noche.
#
# `stg.fases` sí está recién construida cuando esto se ejecuta: `05_fases.sql`
# va antes que `06_presupuesto.sql`, que es el primer sub-paso acotado.
#
# LOS DOS `EXISTS` SON BARATOS, y esa es la razón de que sean `EXISTS` y no un
# `GROUP BY`: `idx_plan_mensual_obra_amb` e `idx_pres_obra_amb` empiezan los
# dos por `obra_id` (verificado contra `pg_indexes` el 2026-09-02), así que
# Postgres resuelve cada uno con una sonda de índice por obra y se para en la
# primera fila. Contar las filas de cada obra habría costado dos barridos de
# 29 M y 13,8 M de filas en un servidor sin créditos de CPU.
SQL_ESTADO_OBRAS = """
SELECT
    c.ide                                   AS obra_id,
    COALESCE(TRIM(c.cod), '')               AS codigo_obra,
    c.est                                   AS estado_id,
    ult.ultima_actividad                    AS ultima_actividad,
    EXISTS (SELECT 1 FROM stg.plan_mensual pm WHERE pm.obra_id = c.ide)
                                            AS tiene_plan_mensual,
    EXISTS (SELECT 1 FROM stg.presupuesto  p WHERE p.obra_id  = c.ide)
                                            AS tiene_presupuesto,
    (b.obra_id IS NOT NULL)                 AS registrada,
    b.sello_sql                             AS sello_registrado,
    b.firma_origen                          AS firma_registrada,
    b.firma_actual                          AS firma_actual
FROM raw.obr o
JOIN raw.con c ON c.ide = o.ide
LEFT JOIN LATERAL (
    SELECT MAX(make_date(f.anio, GREATEST(f.mes, 1), 1)) AS ultima_actividad
    FROM stg.fases f
    WHERE f.obra_id = c.ide
      AND f.anio BETWEEN 1990 AND 2100
) ult ON TRUE
LEFT JOIN _meta.obra_build b ON b.obra_id = c.ide
ORDER BY c.ide
"""

# LA FIRMA DEL ORIGEN, sobre `raw` (R16, §3.2 del diseño). `raw` es lo único
# que la ingesta sigue trayendo COMPLETO cada noche (R34), y por eso es la
# única señal posible una vez que `stg.presupuesto` deja de reconstruirse
# entera (DA-2).
#
# AQUÍ SOLO SE AGREGA: el hash lo calcula `domain.ventana.firma_de_obra`. No es
# manía de capas, es lo que hace la firma testable con fixtures y lo que la
# pone bajo la campaña de mutación de DA-6.
#
# ES UNA AGREGACIÓN POR HASH, SIN VENTANAS, y eso importa: no derrama a
# ficheros temporales, que es lo que llenó el disco compartido en F-019. Y
# sustituye a un paso que hoy lee esta misma tabla y ADEMÁS escribe 13,8 M de
# filas.
#
# LA VARIANTE BARATA (R20): no incluye `planif`, que es un texto largo en 13,8
# M de filas y habría que detoastar entero. La laguna que deja —un cambio de
# planificación pura que no mueva ninguna cantidad ni ningún precio— queda
# declarada en el diccionario y la cierra la reconstrucción completa del fin de
# semana (R25, F-163).
# La variante cara es `SQL_FIRMA_ORIGEN_CON_PLANIF`, aquí abajo, y la mide T2b.
SQL_FIRMA_ORIGEN = """
WITH pre AS (
    SELECT pp.obride                             AS obra_id,
           count(*)                              AS pre_filas,
           sum(pp.can::NUMERIC)                  AS pre_suma_can,
           sum(pp.pre::NUMERIC)                  AS pre_suma_pre,
           sum(COALESCE(pp.impcoe::NUMERIC, 0))  AS pre_suma_impcoe,
           max(pp.fas)                           AS pre_max_fase,
           max(pp.ide)                           AS pre_max_ide
    FROM raw.obrparpre pp
    WHERE pp.obride IS NOT NULL
    GROUP BY 1
), par AS (
    SELECT pa.obride    AS obra_id,
           count(*)     AS par_filas,
           max(pa.ide)  AS par_max_ide
    FROM raw.obrparpar pa
    WHERE pa.obride IS NOT NULL
    GROUP BY 1
), fas AS (
    SELECT fa.obride    AS obra_id,
           count(*)     AS fas_filas,
           max(fa.ide)  AS fas_max_ide,
           max(COALESCE(fa.ano, 0) * 100 + COALESCE(fa.mes, 0)) AS fas_max_periodo
    FROM raw.obrfas fa
    WHERE fa.obride IS NOT NULL
    GROUP BY 1
)
SELECT o.ide AS obra_id,
       pre.pre_filas, pre.pre_suma_can, pre.pre_suma_pre, pre.pre_suma_impcoe,
       pre.pre_max_fase, pre.pre_max_ide,
       par.par_filas, par.par_max_ide,
       fas.fas_filas, fas.fas_max_ide, fas.fas_max_periodo
FROM raw.obr o
LEFT JOIN pre ON pre.obra_id = o.ide
LEFT JOIN par ON par.obra_id = o.ide
LEFT JOIN fas ON fas.obra_id = o.ide
ORDER BY o.ide
"""

#: Los nombres de las columnas de agregado de `SQL_FIRMA_ORIGEN`, sin
#: `obra_id`. Entran en el hash **por nombre** (ver `firma_de_obra`), así que
#: esta tupla es parte del contrato: cambiarla cambia la firma de las 920 obras
#: y provoca una reconstrucción completa la primera noche. Que sea así es lo
#: correcto —el significado de la firma ha cambiado—, pero conviene saberlo
#: antes de tocarla.
COLUMNAS_FIRMA_ORIGEN = (
    "pre_filas",
    "pre_suma_can",
    "pre_suma_pre",
    "pre_suma_impcoe",
    "pre_max_fase",
    "pre_max_ide",
    "par_filas",
    "par_max_ide",
    "fas_filas",
    "fas_max_ide",
    "fas_max_periodo",
)

# LA VARIANTE CARA (R20, T2b). **No se ejecuta**: vive aquí para que el humano
# pueda medir su coste sin volver a escribir el SQL, y para que la diferencia
# entre las dos esté a la vista en un solo sitio.
#
# `planif` es el texto que `08_plan_mensual.sql` explota con `unnest`, así que
# es lo único que cierra la laguna de la variante barata. El precio es
# detoastar un texto largo en 13,8 M de filas sobre un B1ms con techo de
# 10 MiB/s. Si T2b lo declara asumible, sustituye a `SQL_FIRMA_ORIGEN`; si no,
# la laguna se queda declarada y la cierra la completa del fin de semana.
SQL_FIRMA_ORIGEN_CON_PLANIF = """
SELECT pp.obride AS obra_id,
       count(*) AS pre_filas,
       md5(string_agg(COALESCE(pp.planif, ''), chr(10) ORDER BY pp.ide)) AS pre_planif
FROM raw.obrparpre pp
WHERE pp.obride IS NOT NULL
GROUP BY 1
ORDER BY 1
"""

# LA ÚLTIMA RECONSTRUCCIÓN COMPLETA (R25). Sale de `_meta.etl_runs` y no de una
# tabla nueva, para que `python main.py timings` la vea como un paso más y para
# que sobreviva a una obra que aparezca o desaparezca del maestro, que es lo
# que rompería derivarla de un `MIN(construido_at)` sobre `_meta.obra_build`.
SQL_ULTIMA_COMPLETA = """
SELECT MAX(finished_at)
FROM _meta.etl_runs
WHERE step = %(paso)s AND status = 'SUCCESS'
"""

# EL REGISTRO POR OBRA (R14). Upsert: una fila por obra, la última manda.
#
# `firma_actual` NO se toca aquí —la escribe el sub-paso de la firma, tras la
# ingesta— y `firma_origen` se fija al valor que tenía el origen CUANDO se
# construyó la obra. Que sean dos columnas distintas es lo que permite comparar
# «de qué es el dato» contra «qué hay ahora en el origen»: con una sola, la
# ingesta pisaría la referencia cada noche y la comparación no diría nada.
SQL_REGISTRAR_OBRA = """
INSERT INTO _meta.obra_build (
    obra_id, codigo_obra, firma_origen, sello_sql,
    batch_id, construido_at, filas, congelada, motivo, detalle
)
VALUES (
    %(obra_id)s, %(codigo_obra)s, %(firma_origen)s, %(sello_sql)s,
    %(batch_id)s, %(construido_at)s, %(filas)s, FALSE, %(motivo)s, %(detalle)s
)
ON CONFLICT (obra_id) DO UPDATE SET
    codigo_obra   = EXCLUDED.codigo_obra,
    firma_origen  = EXCLUDED.firma_origen,
    sello_sql     = EXCLUDED.sello_sql,
    batch_id      = EXCLUDED.batch_id,
    construido_at = EXCLUDED.construido_at,
    filas         = EXCLUDED.filas,
    congelada     = FALSE,
    motivo        = EXCLUDED.motivo,
    detalle       = EXCLUDED.detalle
"""

# LA MARCA DE LA DECISIÓN SOBRE UNA OBRA CONGELADA. Se escriben el motivo y el
# detalle, pero **NO `construido_at` ni `filas`**: esta noche no se ha
# construido nada de esa obra, y mover su fecha sería mentir sobre la frescura,
# que es justamente el dato por el que existe `_meta.v_frescura_obra`.
SQL_MARCAR_CONGELADA = """
INSERT INTO _meta.obra_build (obra_id, codigo_obra, congelada, motivo, detalle)
VALUES (%(obra_id)s, %(codigo_obra)s, TRUE, %(motivo)s, %(detalle)s)
ON CONFLICT (obra_id) DO UPDATE SET
    codigo_obra = EXCLUDED.codigo_obra,
    congelada   = TRUE,
    motivo      = EXCLUDED.motivo,
    detalle     = EXCLUDED.detalle
"""

# LA FIRMA DE ESTA NOCHE, escrita por el sub-paso que va tras la ingesta.
SQL_REGISTRAR_FIRMA_ACTUAL = """
INSERT INTO _meta.obra_build (obra_id, firma_actual, firma_actual_at)
VALUES (%(obra_id)s, %(firma_actual)s, %(firma_actual_at)s)
ON CONFLICT (obra_id) DO UPDATE SET
    firma_actual    = EXCLUDED.firma_actual,
    firma_actual_at = EXCLUDED.firma_actual_at
"""

#: Las tablas que la ventana acota (F-157 suma `plan_mensual_fase0`). El nombre se valida contra esta tupla
#: antes de interpolarlo en `SQL_OBRAS_CON_FILAS`: es la única interpolación de
#: identificador de todo el bloque y no puede depender de la buena fe de quien
#: llame.
TABLAS_ACOTADAS = ("plan_mensual", "presupuesto", "plan_mensual_fase0")

# OBRAS QUE HOY TIENEN FILAS. Solo se consulta en la reconstrucción completa, y
# solo para NOMBRAR las que no están en el censo (ver `fetch_obras_con_filas`:
# no se borran). Va por `DISTINCT` sobre el índice —del orden de 700 valores
# distintos— y no por un `NOT IN` sobre la tabla entera, que sería un barrido
# de 29 M de filas cada noche de completa.
SQL_OBRAS_CON_FILAS = "SELECT DISTINCT obra_id FROM stg.{tabla}"

# CUÁNTAS FILAS HA DEJADO CADA OBRA EN EL TRAMO (R14). Alimenta la columna
# `filas` de `_meta.obra_build`, que es lo que permite responder «esta obra se
# construyó y salió vacía» sin volver a barrer la tabla.
#
# El `WHERE` NO es decoración: sin él esto sería un `GROUP BY` sobre 29,7 M de
# filas cada noche en un servidor sin créditos de CPU. Se cuenta SOLO lo que se
# acaba de construir —decenas de obras—, que además es lo único de lo que se va
# a escribir la traza. Las obras van por parámetro (`= ANY`); el nombre de tabla
# es la segunda y última interpolación de identificador del bloque, y se valida
# contra `TABLAS_ACOTADAS` igual que `SQL_OBRAS_CON_FILAS`.
SQL_FILAS_POR_OBRA = """
SELECT obra_id, COUNT(*)
FROM stg.{tabla}
WHERE obra_id = ANY(%(obras)s)
GROUP BY obra_id
"""


def _exigir_tabla_acotada(tabla: str) -> None:
    """Corta antes de interpolar un nombre de tabla que venga de fuera.

    Lo comparten las dos consultas que interpolan identificador
    (`SQL_OBRAS_CON_FILAS` y `SQL_FILAS_POR_OBRA`) para que la lista blanca sea
    una sola y no dos copias que puedan divergir.
    """
    if tabla not in TABLAS_ACOTADAS:
        raise ValueError(
            f"tabla no acotada por la ventana: {tabla!r}. Las unicas son "
            f"{', '.join(TABLAS_ACOTADAS)}, y este nombre se interpola en el "
            f"SQL: no puede venir de fuera."
        )

# --- Coherencia ante cargas truncadas (F-024) -------------------------------
#
# Las consultas van como constantes de módulo, igual que `SQL_OCUPACION_DISCO`,
# para que los tests estáticos lean EXACTAMENTE el SQL que se envía. Ninguna se
# ejecuta con parámetros salvo la primera: `LIKE 'build_stg%'` lleva un `%` que
# psycopg tomaría por marcador si hubiera parámetros que sustituir.

# Cierra de una vez todas las filas que dejó abiertas un proceso muerto. NO
# filtra por antigüedad (toda `RUNNING` que exista al arrancar es de otro
# proceso, por definición) ni por batch (las nuestras aún no existen). El
# `WHERE status = 'RUNNING'` es lo único que separa esto de reescribir el
# histórico entero, incluidos los SUCCESS de las cargas buenas.
SQL_ABORTAR_HUERFANOS = """
UPDATE _meta.etl_runs
SET status        = 'ABORTED',
    finished_at   = %(ahora)s,
    error_message = %(motivo)s
WHERE status = 'RUNNING'
RETURNING id, step, started_at
"""

# De qué carga viene cada tabla de raw. Se lee de la VISTA y no de `etl_runs`
# para que la puerta, `check-coherencia`, el MCP y Power BI vean exactamente lo
# mismo: una sola definición de «última ingesta», en el DDL.
SQL_ESTADO_RAW = """
SELECT tabla, status, batch_id, started_at, finished_at, filas
FROM _meta.v_raw_state
ORDER BY tabla
"""

# El último intento de construir stg. Por `id` DESC y no por fecha: la fila de
# PASO se inserta al TERMINAR el step, y su `started_at` es el del arranque,
# anterior al de todos sus sub-pasos. Ordenando por fecha, un stage terminado
# devolvería su último tramo y la puerta de mart lo tomaría por incompleto.
SQL_ULTIMO_INTENTO_STG = """
SELECT id, step, status, batch_id, started_at, finished_at
FROM _meta.etl_runs
WHERE step LIKE 'build_stg%'
ORDER BY id DESC
LIMIT 1
"""

SQL_FRESCURA = """
SELECT paso,
       ultimo_ok_finished_at,
       ultimo_ok_batch_id,
       ultimo_ok_filas,
       horas_desde_ultimo_ok,
       ultimo_intento_started_at,
       ultimo_intento_status,
       ultimo_intento_error
FROM _meta.v_frescura
ORDER BY paso
"""

# --- Perfil de carga (F-011, R1-R3) -----------------------------------------
#
# SOLO LECTURA y sobre `_meta.etl_runs` y nada más: es el «medir antes de
# optimizar» de F-011, y no hace falta ejecutar ninguna carga nueva para
# responderlo, porque cada tabla ya deja su fila `ingest_raw.<tabla>` desde
# F-024.
#
# El ancla es la ÚLTIMA carga con `batch_id`, elegida por `ORDER BY batch_id
# DESC`: el identificador de F-024 es UTC compacto, así que ordena
# cronológicamente sin parsear nada (fue una decisión explícita de esa
# feature). Y se ancla a `step = 'ingest_raw'` porque es el primer paso de
# `run-all`: así el perfil sale de una carga de verdad y no de un
# `apply-grants` suelto que se ejecutó después.
SQL_PERFIL_CARGA = """
SELECT stage, step, started_at, finished_at, status, rows_processed, batch_id
FROM _meta.etl_runs
WHERE batch_id = COALESCE(
        %(batch)s,
        (SELECT batch_id
         FROM _meta.etl_runs
         WHERE step = 'ingest_raw' AND batch_id IS NOT NULL
         ORDER BY batch_id DESC
         LIMIT 1)
      )
ORDER BY started_at, id
"""

# --- Diagnóstico de `tiemod` (F-011, R6-R7) ---------------------------------
#
# SOLO LECTURA sobre `raw`. Responde si la marca de modificación de Sigrid
# sirve como watermark **sin volver a leer Sigrid**: sus valores ya están
# guardados en `_source_tiemod`, carga tras carga, desde que existe
# `copy_rows(tiemod_column=...)` (desde F-148, la sesión de carga).
#
# El COUNT(DISTINCT) no es gratis —obliga a recorrer la tabla entera— y por eso
# esto es un comando que se lanza a mano, no un paso del pipeline.
SQL_TABLAS_CON_TIEMOD = """
SELECT table_name
FROM information_schema.columns
WHERE table_schema = 'raw' AND column_name = %(columna)s
ORDER BY table_name
"""

#: Plantilla: la tabla y la columna se interpolan con `psycopg.sql.Identifier`,
#: nunca por concatenación. Va como constante para que un test pueda leer
#: exactamente el SQL que se envía, igual que hace F-024.
SQL_DIAGNOSTICO_TIEMOD = """
SELECT COUNT(*)                                  AS filas,
       COUNT(*) FILTER (WHERE {col} IS NULL)     AS nulos,
       MIN({col})                                AS minimo,
       MAX({col})                                AS maximo,
       COUNT(DISTINCT {col})                     AS distintos
FROM raw.{tabla}
"""

#: Filas cuya marca supera la de la fotografía anterior. Es la traducción
#: operativa de «cuántas filas cambiaron» de R7: si `tiemod` es una marca de
#: modificación, toda fila tocada desde la foto anterior está por encima de su
#: máximo. Si no lo es, este recuento sale 0, que es justo la señal de NO SIRVE.
SQL_FILAS_DESDE_TIEMOD = "SELECT COUNT(*) FROM raw.{tabla} WHERE {col} > %(umbral)s"

#: F-148, R11. Cuántas filas de la tabla caen en el rango de ids de una página
#: cuya conexión se rompió: dice si el COMMIT llegó. Plantilla de
#: `psycopg.sql`: esquema, tabla e id se interpolan con `sql.Identifier`.
SQL_FILAS_EN_RANGO = (
    "SELECT count(*) FROM {schema}.{table} WHERE {id} BETWEEN %(lo)s AND %(hi)s"
)

SQL_RUN_START = """
INSERT INTO _meta.etl_runs (stage, step, started_at, status, batch_id)
VALUES (%s, %s, %s, 'RUNNING', %s)
RETURNING id
"""

SQL_RUN_COMPLETED = """
INSERT INTO _meta.etl_runs
    (stage, step, started_at, finished_at, status,
     rows_processed, error_message, metadata, batch_id)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING id
"""

#: F-148, R18. El lote más reciente de esta ejecución del job dentro de la
#: ventana. `cola` = '-' + sufijo (7 caracteres). Sin LIKE a propósito: no
#: mezcla el comodín `%` con los parámetros de psycopg.
SQL_LOTE_REANUDABLE = """
SELECT batch_id FROM _meta.etl_runs
WHERE right(batch_id, 7) = %(cola)s AND started_at >= %(desde)s
ORDER BY batch_id DESC LIMIT 1
"""

#: F-148, R21 y R23. Lo que el lote ya dejó en SUCCESS, pasos y tramos
#: (`ingest_raw.<tabla>`) juntos: el dominio separa unos de otros.
SQL_TERMINADOS_EN_LOTE = """
SELECT DISTINCT step FROM _meta.etl_runs
WHERE batch_id = %(batch)s AND status = 'SUCCESS'
"""


def _float_o_none(valor: Any) -> float | None:
    """Convierte a `float` respetando el nulo de SQL.

    Existe para que cada columna se lea con su propio valor y no con el índice
    de la de al lado: `MIN` y `MAX` de la misma columna son nulos a la vez, así
    que confundirlos no lo detecta ningún dato posible. Con el helper, la
    confusión ni se puede escribir.
    """
    return None if valor is None else float(valor)


def porcentaje_ocupacion(bytes_usados: int, total_gb: int) -> float:
    """Ocupación del disco en tanto por ciento, con el total en GB binarios.

    La validación mira `total_gb` y no los bytes ya calculados: es el valor que
    de verdad configura el humano (`PG_DISCO_TOTAL_GB`), y así el mensaje habla
    de lo que hay que corregir.
    """
    if total_gb <= 0:
        raise ValueError(
            f"PG_DISCO_TOTAL_GB debe ser un entero positivo, y vale {total_gb}. "
            f"Sin tamaño de disco no hay puerta de seguridad que valga."
        )
    return bytes_usados * 100.0 / (total_gb * BYTES_POR_GB)


class PostgresClient:
    """
    Cliente Postgres con auto-bootstrap perezoso.

    Constructor:
        conninfo       : conexión a la BBDD del data mart (ej. sigrid_dm)
        admin_conninfo : conexión a una BBDD admin existente (ej. postgres) para
                         poder hacer CREATE DATABASE si la nuestra no existe
        target_db      : nombre de la BBDD a crear si no existe
        auto_create_db : si es False, NUNCA se ejecuta CREATE DATABASE ni se
                         abre conexión contra la BBDD admin; la base tiene que
                         existir ya. Es lo obligatorio contra el servidor
                         compartido de Azure, donde viven albaranes y partes.
        set_role       : rol de grupo al que hacer SET ROLE al abrir cada
                         sesión, para que todos los objetos tengan el mismo
                         propietario conecte quien conecte.
        connect_intentos: intentos al abrir una conexión ante un error
                         transitorio (F-148, `PG_CONNECT_INTENTOS`).
        dormir         : la espera entre intentos; se inyecta en los tests.

    `conexiones_abiertas` cuenta las conexiones que ha abierto el cliente
    (F-148, R17): es la medida del antes y el después de la sesión de carga.
    """

    def __init__(
        self,
        conninfo: ConnInfo,
        admin_conninfo: ConnInfo,
        target_db: str,
        *,
        auto_create_db: bool = True,
        set_role: str | None = None,
        connect_intentos: int = 4,
        dormir: Callable[[float], None] = sleep,
    ) -> None:
        self._conninfo = conninfo
        self._admin_conninfo = admin_conninfo
        self._target_db = target_db
        self._auto_create_db = auto_create_db
        self._set_role = (set_role or "").strip()
        self._bootstrap_done = False
        self._connect_intentos = connect_intentos
        self._dormir = dormir
        self.conexiones_abiertas = 0

    # ---------------------------------------------------------------------
    # Conexión (con auto-bootstrap)
    # ---------------------------------------------------------------------

    @staticmethod
    def _resolve(conninfo: ConnInfo) -> str:
        """Resuelve la cadena de conexión (puede venir de un proveedor callable)."""
        return conninfo() if callable(conninfo) else conninfo

    def _connect(self, conninfo: ConnInfo, *, autocommit: bool = False) -> psycopg.Connection:
        """
        Abre una conexión y le aplica `SET ROLE` como PRIMERA sentencia de la
        sesión (R7). Todo el cliente pasa por aquí: si alguna ruta se saltara
        el SET ROLE, crearía objetos con otro propietario y el siguiente
        proceso no podría recrearlos.

        F-148: la apertura se reintenta ante un error transitorio (R3), con el
        logger de psycopg en DEBUG mientras dura (R15), y deja
        `pg_conexion_lenta` si tarda más de `UMBRAL_CONEXION_LENTA_S` o
        necesitó reintento (R16). El `SET ROLE` NO se reintenta: si falla es un
        permiso, no la red (R7).
        """

        def _abrir() -> psycopg.Connection:
            with psycopg_en_debug():
                return psycopg.connect(self._resolve(conninfo), autocommit=autocommit)

        conn, segundos, intentos = abrir_con_reintento(
            _abrir, intentos=self._connect_intentos, dormir=self._dormir
        )
        self.conexiones_abiertas += 1
        if segundos > UMBRAL_CONEXION_LENTA_S or intentos > 1:
            logger.warning(
                "pg_conexion_lenta", connect_s=round(segundos, 3), intentos=intentos
            )
        if self._set_role:
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        sql.SQL("SET ROLE {}").format(sql.Identifier(self._set_role))
                    )
            except Exception:
                conn.close()
                raise
        return conn

    @contextmanager
    def connection(self) -> psycopg.Connection:
        """
        Context manager que abre y cierra una conexión psycopg.
        En la primera llamada de la vida del cliente, ejecuta auto-bootstrap
        (crea BBDD si no existe, crea schemas, crea _meta.etl_runs).
        """
        if not self._bootstrap_done:
            self._auto_bootstrap()
            self._bootstrap_done = True

        conn = self._connect(self._conninfo)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def check_connectivity(self) -> str:
        """
        Smoke test: garantiza que la BBDD existe y devuelve la versión de Postgres.
        Si la BBDD no existe, la crea automáticamente (con sus schemas).
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT version()")
            row = cur.fetchone()
            return row[0] if row else "unknown"

    # ---------------------------------------------------------------------
    # Bootstrap automático
    # ---------------------------------------------------------------------

    def _auto_bootstrap(self) -> None:
        """
        Idempotente. Asegura:
          1. La BBDD `target_db` existe (la crea si no, y solo si
             `auto_create_db`; contra Azure la crea el humano una vez).
          2. Los schemas (raw, aux, stg, mart, _meta) existen.
          3. La tabla _meta.etl_runs existe.
        """
        if self._auto_create_db:
            created = self._ensure_database()
            if created:
                logger.info("postgres_db_created", db=self._target_db)
            else:
                logger.debug("postgres_db_already_exists", db=self._target_db)
        else:
            self._assert_database_reachable()

        self._bootstrap_schemas_and_meta()
        logger.debug("postgres_bootstrap_done", schemas=list(SCHEMAS))

    def _assert_database_reachable(self) -> None:
        """
        Con `auto_create_db=False` no se toca la BBDD admin ni se crea nada
        (R9): lo único que se hace es comprobar que la base ya existe abriendo
        una conexión contra ella. Si no responde, el mensaje remite al script de
        provisión y al runbook en vez de intentar crearla (R10).
        """
        try:
            conn = self._connect(self._conninfo)
        except psycopg.OperationalError as e:
            raise RuntimeError(
                f"No puedo conectar a la BBDD '{self._target_db}' y "
                f"PG_AUTO_CREATE_DB=false, así que NO se intenta crearla: este "
                f"servidor puede estar compartido con otras bases en producción. "
                f"Créala con infra/sql/01_create_database.sql y sus roles con "
                f"infra/sql/02_roles.sql, siguiendo docs/runbook_postgres_azure.md. "
                f"Conexión usada: {safe_dsn(self._resolve(self._conninfo))}. "
                f"Detalle: {e}"
            ) from e
        conn.close()

    def _ensure_database(self) -> bool:
        """
        Comprueba si la BBDD existe consultando pg_database via la BBDD admin.
        Si no existe, la crea. Devuelve True si fue creada, False si ya existía.

        CREATE DATABASE no puede ejecutarse dentro de una transacción, por eso
        usamos autocommit=True para esta conexión administrativa.
        """
        try:
            admin_conn = self._connect(self._admin_conninfo, autocommit=True)
        except psycopg.OperationalError as e:
            raise RuntimeError(
                f"No puedo conectar a la BBDD admin para verificar/crear "
                f"'{self._target_db}'. Comprueba que el servidor Postgres está "
                f"accesible y que la BBDD admin existe (variable PG_ADMIN_DB, "
                f"por defecto 'postgres'). Detalle: {e}"
            ) from e

        try:
            with admin_conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM pg_database WHERE datname = %s",
                    (self._target_db,),
                )
                if cur.fetchone() is not None:
                    return False

                # No existe: la creamos
                cur.execute(
                    sql.SQL("CREATE DATABASE {} WITH ENCODING 'UTF8'").format(
                        sql.Identifier(self._target_db)
                    )
                )
                return True
        finally:
            admin_conn.close()

    def _bootstrap_schemas_and_meta(self) -> None:
        """Crea los schemas y la tabla _meta.etl_runs si no existen. Idempotente."""
        ddl_path = Path(__file__).parent / "sql" / "ddl" / "00_meta.sql"
        with ddl_path.open(encoding="utf-8") as f:
            ddl_meta = f.read()

        conn = self._connect(self._conninfo)
        try:
            with conn.cursor() as cur:
                for schema in SCHEMAS:
                    cur.execute(
                        sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(
                            sql.Identifier(schema)
                        )
                    )
                cur.execute(ddl_meta)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def force_bootstrap(self) -> None:
        """
        Fuerza el bootstrap aunque ya se haya hecho (idempotente igualmente).
        Útil para el comando CLI 'bootstrap' si el usuario quiere reejecutarlo.
        """
        self._auto_bootstrap()
        self._bootstrap_done = True

    # ---------------------------------------------------------------------
    # DDL dinámico de tablas raw
    # ---------------------------------------------------------------------

    def ensure_raw_table(
        self,
        target_table: str,
        columns: list[ColumnSpec],
        *,
        primary_key: str = "ide",
    ) -> None:
        """
        Crea la tabla raw.<target_table> si no existe, con los tipos derivados
        de la metadata de Sigrid. Añade dos columnas técnicas:
            _ingested_at   TIMESTAMP   cuándo se cargó la fila en Postgres
            _source_tiemod DOUBLE PRECISION  valor de tiemod de Sigrid (NULL si no existe)

        Si la tabla YA existe, reconcilia su esquema: compara las columnas
        reales con las esperadas y **añade** las que falten. Ver
        `_reconciliar_columnas_raw` para la regla completa (solo se añade;
        nunca se borra una columna ni se cambia un tipo).

        Ambas cosas van en la MISMA transacción: o la tabla queda con el
        esquema completo, o no cambia nada.
        """
        if not columns:
            raise ValueError(f"Sin columnas para crear raw.{target_table}")

        col_definitions = []
        for c in columns:
            null_clause = "NULL" if c.is_nullable else "NOT NULL"
            col_definitions.append(
                sql.SQL("{} {} {}").format(
                    sql.Identifier(c.name),
                    sql.SQL(c.postgres_type),
                    sql.SQL(null_clause),
                )
            )

        # Columnas técnicas
        col_definitions.append(sql.SQL("_ingested_at TIMESTAMP NOT NULL DEFAULT NOW()"))
        col_definitions.append(sql.SQL("_source_tiemod DOUBLE PRECISION NULL"))

        # PK si la columna existe en la lista
        pk_clause = sql.SQL("")
        if any(c.name == primary_key for c in columns):
            pk_clause = sql.SQL(", PRIMARY KEY ({})").format(sql.Identifier(primary_key))

        ddl = sql.SQL("CREATE TABLE IF NOT EXISTS raw.{} ({}{})").format(
            sql.Identifier(target_table),
            sql.SQL(", ").join(col_definitions),
            pk_clause,
        )

        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(ddl)
            self._reconciliar_columnas_raw(cur, target_table, columns)

        logger.info(
            "raw_table_ready",
            table=f"raw.{target_table}",
            columns=len(columns),
            pk=primary_key,
        )

    def _reconciliar_columnas_raw(
        self,
        cur: Any,
        target_table: str,
        columns: list[ColumnSpec],
    ) -> None:
        """
        Ajusta el esquema de una tabla `raw` que ya existía al que Sigrid trae
        hoy. **Solo añade.** La regla, aprobada por el humano el 2026-09-08:

          - Columna esperada que NO está en el destino -> `ADD COLUMN`, y una
            línea de log por cada una: es un cambio de esquema en producción.
          - Columna del destino que el origen ya NO trae -> **aviso y nada
            más**. Borrar sincronizando destruiría datos ya cargados.
          - Columna cuyo tipo ya no casa -> **aviso y nada más**. Cambiar un
            tipo en caliente puede truncar el dato.

        Por qué existe: F-066 dejó de excluir `pagfor` y `pagtex` de `dcf`,
        pero `raw.dcf` llevaba meses creada sin ellas. `CREATE TABLE IF NOT
        EXISTS` no hace nada sobre una tabla que ya está, así que el `COPY`
        siguiente nombraba dos columnas inexistentes y tumbó la nocturna del
        2026-09-07 y la del 2026-09-08 (`UndefinedColumn: column "pagtex" of
        relation "dcf" does not exist`). En local no se ve: contra una base
        vacía todas las tablas nacen de cero.

        Se llama DENTRO de `ensure_raw_table`, es decir **antes** del TRUNCATE
        del full-refresh: si el DDL fallara después de vaciar, la tabla
        quedaría sin dato Y sin la columna. `ADD COLUMN` sin `DEFAULT` es
        metadato puro en Postgres —no reescribe la tabla—, así que hacerlo
        antes no cuesta nada ni en `apu`, con 2,1 M de filas.
        """
        cur.execute(_SQL_COLUMNAS_REALES, ("raw", target_table))
        catalogo = cur.fetchall()
        if not catalogo:
            # La tabla no está en el catálogo: nada que reconciliar. No se
            # inventa un ALTER a ciegas sobre algo que no se ha podido leer.
            return

        reales = {
            nombre: tipo
            for nombre, tipo in catalogo
            if nombre not in COLUMNAS_TECNICAS_RAW
        }
        esperadas = {c.name: c for c in columns}

        for nombre, spec in esperadas.items():
            tipo_real = reales.get(nombre)
            if tipo_real is None:
                continue
            if _tipo_normalizado(tipo_real) != _tipo_normalizado(spec.postgres_type):
                logger.warning(
                    "raw_columna_cambia_de_tipo",
                    table=f"raw.{target_table}",
                    column=nombre,
                    tipo_en_destino=tipo_real,
                    tipo_en_origen=spec.postgres_type,
                    accion="ninguna: el ETL avisa, no altera tipos",
                )

        for nombre in sorted(set(reales) - set(esperadas)):
            logger.warning(
                "raw_columna_sobrante_en_destino",
                table=f"raw.{target_table}",
                column=nombre,
                tipo_en_destino=reales[nombre],
                accion="ninguna: el ETL avisa, no borra columnas",
            )

        faltantes = [c for c in columns if c.name not in reales]
        if not faltantes:
            return

        # Todas en UNA sola sentencia: un solo bloqueo de la tabla y un cambio
        # atómico. `dcf` necesita dos a la vez (`pagfor` y `pagtex`).
        # Nacen NULL aunque el origen las declare NOT NULL: la tabla ya tiene
        # filas y `ADD COLUMN ... NOT NULL` sin DEFAULT fallaría sobre ellas.
        alter = sql.SQL("ALTER TABLE raw.{} {}").format(
            sql.Identifier(target_table),
            sql.SQL(", ").join(
                sql.SQL("ADD COLUMN IF NOT EXISTS {} {} NULL").format(
                    sql.Identifier(c.name),
                    sql.SQL(c.postgres_type),
                )
                for c in faltantes
            ),
        )
        cur.execute(alter)

        for c in faltantes:
            logger.info(
                "raw_columna_anadida",
                table=f"raw.{target_table}",
                column=c.name,
                tipo=c.postgres_type,
                nullable=True,
            )
        logger.info(
            "raw_tabla_reconciliada",
            table=f"raw.{target_table}",
            columnas_anadidas=len(faltantes),
            columnas=[c.name for c in faltantes],
        )

    def table_exists(self, schema: str, table: str) -> bool:
        """Devuelve True si la tabla existe en el schema dado."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM information_schema.tables "
                "WHERE table_schema = %s AND table_name = %s",
                (schema, table),
            )
            return cur.fetchone() is not None

    def get_table_columns(self, schema: str, table: str) -> list[str]:
        """
        Devuelve la lista ordenada de nombres de columnas de una tabla.

        Útil para validación previa antes de ejecutar SQL que asume ciertas
        columnas. Si la tabla no existe, devuelve [].
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                ORDER BY ordinal_position
                """,
                (schema, table),
            )
            return [row[0] for row in cur.fetchall()]

    def assert_columns_exist(
        self,
        schema: str,
        table: str,
        required_columns: list[str],
    ) -> None:
        """
        Verifica que `required_columns` están todas presentes en `schema.table`.
        Si falta alguna, lanza ValueError con un mensaje claro que indica:
          - qué columnas faltan
          - qué columnas SÍ tiene la tabla (para facilitar el diagnóstico)

        Llamar al inicio de un Step evita fallos a mitad de transformación con
        mensajes crípticos. Es el patrón "fail fast".
        """
        if not self.table_exists(schema, table):
            raise ValueError(
                f"La tabla {schema}.{table} no existe. "
                f"¿Has ejecutado el step de ingesta previo?"
            )

        actual = set(self.get_table_columns(schema, table))
        required = set(required_columns)
        missing = required - actual
        if missing:
            raise ValueError(
                f"Columnas faltantes en {schema}.{table}: "
                f"{sorted(missing)}. "
                f"Columnas presentes: {sorted(actual)}. "
                f"Posibles causas: (1) la columna se llama distinto en tu Sigrid; "
                f"(2) está en exclude_columns del YAML; (3) Sigrid ha cambiado el esquema."
            )

    def get_max_id(self, schema: str, table: str, id_column: str = "ide") -> int:
        """Devuelve el MAX(id_column) de la tabla. 0 si está vacía o no existe."""
        if not self.table_exists(schema, table):
            return 0
        query = sql.SQL("SELECT COALESCE(MAX({}), 0) FROM {}.{}").format(
            sql.Identifier(id_column),
            sql.Identifier(schema),
            sql.Identifier(table),
        )
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(query)
            row = cur.fetchone()
            return int(row[0]) if row and row[0] is not None else 0

    def truncate_table(self, schema: str, table: str) -> None:
        """TRUNCATE de la tabla. Útil para full-refresh."""
        query = sql.SQL("TRUNCATE TABLE {}.{}").format(
            sql.Identifier(schema), sql.Identifier(table)
        )
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(query)
        logger.info("table_truncated", table=f"{schema}.{table}")

    def count_rows(self, schema: str, table: str) -> int:
        """COUNT(*) de la tabla."""
        if not self.table_exists(schema, table):
            return 0
        query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
            sql.Identifier(schema), sql.Identifier(table)
        )
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(query)
            row = cur.fetchone()
            return int(row[0]) if row else 0

    # ---------------------------------------------------------------------
    # Huella de las vistas de consumo
    # ---------------------------------------------------------------------

    def list_view_columns(self, schemas: Iterable[str]) -> list[tuple]:
        """
        Columnas de todas las VISTAS de los esquemas dados:
        (esquema, vista, posición, columna, tipo), en orden estable.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(build_estructura_query(list(schemas)))
            return list(cur.fetchall())

    def fetch_aggregates(self, query: str) -> tuple:
        """
        Ejecuta una consulta de agregados de una sola fila y devuelve sus
        valores. La consulta la construye `fingerprint.build_agregado_query`,
        que cita los identificadores; aquí no se concatena nada.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(query)
            fila = cur.fetchone()
            return tuple(fila) if fila else ()

    def filas_solo_lectura(
        self, sql_text: str, timeout_s: int, params: Sequence[Any] | None = None
    ) -> list[tuple]:
        """Ejecuta un `SELECT` de diagnóstico y devuelve sus filas (F-042).

        La transacción va **`READ ONLY`** con su `statement_timeout`, las dos con
        `SET LOCAL`: acotadas a esta transacción, sin tocar la configuración de un
        servidor que comparten `albaranes` y `partes` en producción. Si el texto
        intentara escribir, lo rechaza el motor, no la buena voluntad de quien lo
        construyó.

        Existe una sola vez y la usan `check-cierres` y `huella-obras` porque la
        alternativa era que cada uno abriera su conexión y emitiera sus propias
        sentencias previas. Ahí es donde una de las dos copias se deja el
        `transaction_read_only` un martes por la tarde.

        `params` (F-132) viaja al `execute` solo si se pasa: sin él la llamada
        es la de siempre, y un `%` literal del texto no se toma por marcador.
        """
        from etl_sigrid.infrastructure.postgres.unicidad_sql import (
            sentencias_previas,
        )

        with self.connection() as conn:
            try:
                with conn.cursor() as cur:
                    for previa in sentencias_previas(timeout_s):
                        cur.execute(previa)
                    if params is None:
                        cur.execute(sql_text)
                    else:
                        cur.execute(sql_text, params)
                    filas = list(cur.fetchall())
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        return filas

    def comprobar_unicidad(
        self, consulta, timeout_s: int
    ) -> tuple[int, int] | str | None:
        """Ejecuta UNA comprobación de unicidad (F-006, T26).

        Devuelve `(claves_duplicadas, filas_implicadas)`, o **`None` si la
        consulta agotó el `statement_timeout`**. Ese `None` no es un cero: es
        «no lo sabemos», y quien lo reciba tiene que reportarlo como NO
        COMPROBADO. Contarlo como correcto convertiría el límite de tiempo
        —que está para no ahogar un servidor compartido con `albaranes` y
        `partes`— en una forma de aprobar sin mirar.

        La transacción va `READ ONLY` y el `statement_timeout` es `SET LOCAL`,
        así que ni escribe ni cambia la configuración del servidor.
        """
        import psycopg

        from etl_sigrid.infrastructure.postgres.unicidad_sql import (
            sentencias_previas,
        )

        # NO se toca `autocommit`: `self.connection()` devuelve una conexion que
        # ya viene EN TRANSACCION (`INTRANS`), y cambiarlo ahi revienta con
        # `can't change 'autocommit' now`. Paso de verdad al ejecutar T26 contra
        # la base: el doble no lo reprodujo porque en el `autocommit` era un
        # atributo normal. Es justo lo que un doble no puede garantizar, y por
        # eso hacia falta la ejecucion real.
        with self.connection() as conn:
            try:
                with conn.cursor() as cur:
                    for previa in sentencias_previas(timeout_s):
                        cur.execute(previa)
                    cur.execute(consulta.sql)
                    fila = cur.fetchone()
                conn.commit()
            except psycopg.errors.QueryCanceled:
                conn.rollback()
                return None
            except psycopg.errors.UndefinedTable:
                # El objeto esta fichado y NO existe en la base. No es un fallo
                # del chequeo: es el hallazgo. Paso de verdad con
                # `cierre.v_pbi_planif_vs_real`, que el repositorio crea y la
                # base no tiene porque `build-cierre` no se ha vuelto a lanzar.
                conn.rollback()
                return "NO_EXISTE"
            except Exception:
                conn.rollback()
                raise
        if fila is None:
            return (0, 0)
        return (int(fila[0]), int(fila[1]))

    def comprobar_relacion(
        self, consulta, timeout_s: int
    ) -> tuple[int, int] | str | None:
        """Ejecuta UNA comprobación de relación (F-006, T40).

        Devuelve `(valores_muestreados, valores_que_casan)`, **`None` si la
        consulta agotó el `statement_timeout`** y `"NO_EXISTE"` si falta en la
        base alguno de los dos extremos o la columna. Los tres desenlaces se
        distinguen porque exigen cosas distintas de quien los lea: «la relación
        no une» se arregla en la ficha, «no he podido comprobarlo» se vuelve a
        lanzar, y «eso no está en la base» significa que falta un build.

        `UndefinedColumn` va junto a `UndefinedTable` porque es el caso que de
        verdad aparece cuando la base va por detrás del árbol: el objeto está y
        la columna todavía no. Sin capturarlo, una sola relación reventaría el
        barrido entero.

        Mismas dos sentencias previas que `comprobar_unicidad`, y las emite el
        cliente: la transacción va `READ ONLY` y el `statement_timeout` es `SET
        LOCAL`, así que ni escribe ni toca la configuración del servidor, que
        comparten `albaranes` y `partes` en producción.
        """
        import psycopg

        from etl_sigrid.infrastructure.postgres.unicidad_sql import (
            sentencias_previas,
        )

        # NO se toca `autocommit`: `self.connection()` devuelve la conexion ya
        # EN TRANSACCION (`INTRANS`) y cambiarlo ahi revienta. Mismo motivo,
        # mismo comentario y misma cicatriz que en `comprobar_unicidad`.
        with self.connection() as conn:
            try:
                with conn.cursor() as cur:
                    for previa in sentencias_previas(timeout_s):
                        cur.execute(previa)
                    cur.execute(consulta.sql)
                    fila = cur.fetchone()
                conn.commit()
            except psycopg.errors.QueryCanceled:
                conn.rollback()
                return None
            except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
                conn.rollback()
                return "NO_EXISTE"
            except Exception:
                conn.rollback()
                raise
        if fila is None:
            return (0, 0)
        return (int(fila[0]), int(fila[1]))

    def fetch_hash_publicado(self) -> tuple[str, str] | None:
        """`(version, hash_fuente)` de lo que hay publicado, o `None` si no hay.

        Es lo que permite detectar que **lo publicado ya no es lo del
        repositorio**, que es como se quedo `_meta` sirviendo un grano que T26
        habia demostrado falso: la ficha se corrigio y no se republico.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT version, hash_fuente FROM _meta.diccionario_publicacion"
            )
            fila = cur.fetchone()
            return (str(fila[0]), str(fila[1])) if fila else None

    def fetch_glosario_publicado(self) -> list[tuple] | None:
        """Las filas de `_meta.glosario`, en el orden de `filas_glosario` (F-054).

        `None` si la tabla aun no existe: antes de la primera publicacion. No
        es un cero: es «no hay glosario publicado», y `check-diccionario` lo
        dice como tal.
        """
        import psycopg

        from etl_sigrid.infrastructure.postgres.diccionario_sql import SQL_LEER_GLOSARIO

        with self.connection() as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(SQL_LEER_GLOSARIO)
                    return list(cur.fetchall())
            except psycopg.errors.UndefinedTable:
                conn.rollback()
                return None

    def explain_solo_lectura(self, sql_text: str, timeout_s: int = 30) -> str | None:
        """`EXPLAIN` (sin `ANALYZE`: no ejecuta nada) de una consulta (F-054, R13).

        Devuelve `None` si el plan sale y el motivo si no. La transaccion va
        `READ ONLY` con su `statement_timeout` (las mismas sentencias previas
        que `check-unicidad`) y termina SIEMPRE en `ROLLBACK`: nada escribe.
        """
        import psycopg

        from etl_sigrid.infrastructure.postgres.unicidad_sql import sentencias_previas

        with self.connection() as conn:
            try:
                with conn.cursor() as cur:
                    for previa in sentencias_previas(timeout_s):
                        cur.execute(previa)
                    cur.execute(f"EXPLAIN {sql_text}")
                    cur.fetchall()
                return None
            except psycopg.Error as exc:
                return str(exc).strip() or type(exc).__name__
            finally:
                conn.rollback()

    # ---------------------------------------------------------------------
    # Permisos del rol de solo lectura
    # ---------------------------------------------------------------------

    def role_exists(self, role: str) -> bool:
        """True si el rol existe en el servidor."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
            return cur.fetchone() is not None

    def list_schemas(self) -> list[str]:
        """Esquemas que existen realmente en la BBDD."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT schema_name FROM information_schema.schemata")
            return [row[0] for row in cur.fetchall()]

    def apply_readonly_grants(
        self,
        readonly_role: str,
        owner_role: str,
        schemas: Iterable[str],
        excluded_tables: Iterable[str] = (),
        vetoed_schemas: Iterable[str] = (),
    ) -> list[str]:
        """
        Reaplica los permisos de lectura y devuelve las sentencias ejecutadas.

        `vetoed_schemas` (F-135) son esquemas que el rol NO puede leer nunca: sus
        sentencias de veto van DETRÁS de todos los GRANT, en la misma conexión,
        y solo sobre los vetados que EXISTEN (un REVOKE sobre un esquema ausente
        falla, y uno ausente no tiene nada que proteger).

        Solo se conceden permisos sobre los esquemas que existen: `run-all` no
        construye `cierre`, `compras`, `maestro` ni `retenciones` (van en
        comandos aparte), así que en una base recién creada esos esquemas
        pueden no estar todavía. Intentarlo daría error y tumbaría el paso por
        algo que no es un problema.

        `excluded_tables` (F-068) son tablas `esquema.tabla` que el rol NO debe
        poder leer. El filtro por existencia alcanza SOLO al `REVOKE ... ON
        TABLE`, que sobre una tabla que aún no se ha ingerido daría error y
        tumbaría el paso: la lista entera se le pasa igualmente a
        `build_readonly_grant_statements` para que el esquema conserve el
        `ALTER DEFAULT PRIVILEGES ... REVOKE`. Esa regla vive en el catálogo y
        no necesita que la tabla exista; es la que impide que la siguiente
        `raw.emp` nazca legible después de un `DROP`. Filtrarla también aquí
        desactivaba la protección justo en ese escenario (agujero cazado en la
        revisión de F-068, 2026-09-08). Que una tabla excluida no exista se
        avisa igual, porque lo normal es que sea una errata en la lista.
        """
        existentes = set(self.list_schemas())
        pedidos = list(schemas)
        aplicables = [s for s in pedidos if s in existentes]
        ausentes = [s for s in pedidos if s not in existentes]
        if ausentes:
            logger.warning("grants_esquemas_inexistentes", schemas=ausentes)

        # La validación de forma la hace `build_readonly_grant_statements`;
        # aquí solo hace falta separar esquema y tabla para preguntar por ella.
        excluidas = list(excluded_tables)
        sin_tabla: list[str] = []
        for entrada in excluidas:
            esquema, tabla = partir_tabla_cualificada(entrada)
            if esquema in aplicables and not self.table_exists(esquema, tabla):
                sin_tabla.append(entrada)
        if sin_tabla:
            logger.warning("grants_tablas_excluidas_inexistentes", tables=sin_tabla)

        vetados = [s for s in vetoed_schemas if s in existentes]
        sentencias = build_readonly_grant_statements(
            readonly_role,
            owner_role,
            aplicables,
            database=self._target_db,
            excluded_tables=excluidas,
            missing_tables=sin_tabla,
        ) + build_veto_statements(readonly_role, owner_role, vetados)
        if not sentencias:
            return []

        with self.connection() as conn, conn.cursor() as cur:
            for stmt in sentencias:
                cur.execute(stmt)

        logger.info(
            "grants_aplicados",
            role=readonly_role,
            schemas=aplicables,
            excluded_tables=excluidas,
            excluded_tables_missing=sin_tabla,
            vetoed_schemas=vetados,
            statements=len(sentencias),
        )
        return sentencias

    def apply_restricted_grants(
        self,
        role: str,
        owner_role: str,
        schemas: Iterable[str],
    ) -> list[str]:
        """Da al rol AUTORIZADO lectura sobre `schemas` y devuelve lo ejecutado (F-135).

        Solo sobre los esquemas que existen, por lo mismo que
        `apply_readonly_grants`: en una base recién creada el esquema
        restringido no está hasta el primer `build_contabilidad`.
        """
        existentes = set(self.list_schemas())
        aplicables = [s for s in schemas if s in existentes]
        sentencias = build_restricted_grant_statements(role, owner_role, aplicables)
        if not sentencias:
            return []
        with self.connection() as conn, conn.cursor() as cur:
            for stmt in sentencias:
                cur.execute(stmt)
        logger.info(
            "grants_rol_autorizado_aplicados",
            role=role,
            schemas=aplicables,
            statements=len(sentencias),
        )
        return sentencias

    def apply_veto(
        self,
        role: str,
        owner_role: str,
        schemas: Iterable[str],
    ) -> list[str]:
        """Veta `schemas` a `role` y devuelve lo ejecutado (F-136, R7).

        Es el veto de `apply_readonly_grants` sin ningún GRANT delante: para el
        login TOTAL, que lee por pertenencia y no recibe concesiones propias.
        Solo sobre los esquemas que existen (un REVOKE sobre uno ausente falla,
        y uno ausente no tiene nada que proteger); si no queda ninguno, ni
        abre conexión.
        """
        existentes = set(self.list_schemas())
        aplicables = [s for s in schemas if s in existentes]
        sentencias = build_veto_statements(role, owner_role, aplicables)
        if not sentencias:
            return []
        with self.connection() as conn, conn.cursor() as cur:
            for stmt in sentencias:
                cur.execute(stmt)
        logger.info(
            "grants_veto_aplicado",
            role=role,
            schemas=aplicables,
            statements=len(sentencias),
        )
        return sentencias

    def esquemas_sin_usage(self, role: str, schemas: Iterable[str]) -> list[str]:
        """Los esquemas EXISTENTES de `schemas` en los que `role` no tiene USAGE (F-136, R10).

        Vacía es lo correcto. Respeta la herencia y PUBLIC: dice lo que leería
        el login de verdad. Solo consulta el catálogo; sin lista no conecta.
        """
        esquemas = list(schemas)
        if not esquemas:
            return []
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ESQUEMAS_SIN_USAGE, (esquemas, role))
            return [fila[0] for fila in cur.fetchall()]

    def lecturas_indebidas(
        self,
        role: str,
        schemas: Iterable[str],
        tables: Iterable[str],
    ) -> list[str]:
        """Lo que `role` PUEDE leer de `schemas` y de `tables` (F-135, R18).

        Devuelve `'<esquema> (USAGE)'` por cada esquema sobre el que tiene USAGE
        y `'<esquema>.<tabla> (SELECT)'` por cada tabla, vista o materializada
        de esos esquemas, o de la lista `tables`, que puede leer. Vacía es lo
        correcto. Solo consulta el catálogo: no escribe nada.
        """
        esquemas = list(schemas)
        tablas = list(tables)
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_LECTURAS_ESQUEMAS, (esquemas, role))
            con_usage = [f"{fila[0]} (USAGE)" for fila in cur.fetchall()]
            cur.execute(SQL_LECTURAS_TABLAS, (esquemas, tablas, role))
            con_select = [f"{fila[0]} (SELECT)" for fila in cur.fetchall()]
        return con_usage + con_select

    # ---------------------------------------------------------------------
    # El perfil RESTRINGIDO (F-141)
    # ---------------------------------------------------------------------

    def vistas_que_filtran(
        self,
        schemas: Iterable[str],
        foreign_schemas: Iterable[str],
        tables: Iterable[str],
    ) -> list[tuple[str, str]]:
        """Pares (vista de `schemas`, objeto de `foreign_schemas` o de `tables` que alcanza).

        Clausura transitiva, vista sobre vista (`SQL_VISTAS_QUE_FILTRAN`). Solo
        consulta el catálogo; sin esquemas no conecta.
        """
        esquemas = list(schemas)
        if not esquemas:
            return []
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_VISTAS_QUE_FILTRAN, (esquemas, list(foreign_schemas), list(tables)))
            return [(fila[0], fila[1]) for fila in cur.fetchall()]

    def objetos_vigilados(self, schemas: Iterable[str], pattern: str) -> list[str]:
        """Tablas y vistas de `schemas` cuyo nombre casa con `pattern` (F-141, R14).

        Solo consulta el catálogo; sin esquemas no conecta.
        """
        esquemas = list(schemas)
        if not esquemas:
            return []
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_OBJETOS_VIGILADOS, (esquemas, pattern))
            return [fila[0] for fila in cur.fetchall()]

    def pertenencias(self, role: str) -> list[str]:
        """Los roles de los que `role` es miembro, ordenados (F-141, R17). Solo catálogo."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_PERTENENCIAS, (role,))
            return [fila[0] for fila in cur.fetchall()]

    def apply_perfil_restringido(
        self,
        role: str,
        owner_role: str,
        schemas: Iterable[str],
        revoked: Iterable[str],
    ) -> list[str]:
        """Da al grupo del perfil restringido lo suyo y devuelve lo ejecutado (F-141, R11).

        Solo sobre los esquemas que EXISTEN (como `apply_readonly_grants`), y
        `REVOKE` solo de los objetos de `revoked` (excluidos, vistas que filtran
        y vigilados) que existen hoy: un REVOKE sobre un objeto ausente falla. El
        privilegio por defecto en REVOKE no necesita el objeto: se emite igual.
        Sin ningún esquema existente no conecta.
        """
        existentes = set(self.list_schemas())
        pedidos = list(schemas)
        aplicables = [s for s in pedidos if s in existentes]
        inexistentes = [s for s in pedidos if s not in existentes]
        if inexistentes:
            logger.warning(
                "grants_perfil_restringido_esquemas_inexistentes", role=role, schemas=inexistentes
            )
        if not aplicables:
            return []

        revocar = list(revoked)
        ausentes: list[str] = []
        for entrada in revocar:
            esquema, tabla = partir_tabla_cualificada(entrada)
            if esquema in aplicables and not self.table_exists(esquema, tabla):
                ausentes.append(entrada)
        sentencias = build_perfil_restringido_statements(
            role,
            owner_role,
            aplicables,
            database=self._target_db,
            excluded=revocar,
            missing=ausentes,
        )
        with self.connection() as conn, conn.cursor() as cur:
            for stmt in sentencias:
                cur.execute(stmt)
        logger.info(
            "grants_perfil_restringido_aplicados",
            role=role,
            schemas=aplicables,
            revocados=[e for e in revocar
                       if e.split(".", 1)[0] in aplicables and e not in ausentes],
            ausentes=ausentes,
            statements=len(sentencias),
        )
        return sentencias

    # ---------------------------------------------------------------------
    # El perfil ADMINISTRATIVO (F-171): permisos de columna en `personal`
    # ---------------------------------------------------------------------

    def columnas_existentes(self, schema: str, objects: Iterable[str]) -> dict[str, list[str]]:
        """Las columnas que existen hoy de `objects` en `schema`, por objeto (F-171, R7).

        Los objetos que no existen no salen. Solo consulta el catálogo.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_COLUMNAS_EXISTENTES, (schema, list(objects)))
            existentes: dict[str, list[str]] = {}
            for objeto, columna in cur.fetchall():
                existentes.setdefault(objeto, []).append(columna)
        return existentes

    def apply_columnas_administrativo(
        self,
        role: str,
        columns: Sequence[tuple[str, Sequence[str]]],
    ) -> tuple[list[str], list[str]]:
        """Da al grupo administrativo sus columnas de `personal` (F-171, R6 punto 4 y R7).

        Solo lo que EXISTE hoy: un `GRANT SELECT (col)` sobre una columna o un objeto
        ausentes falla, y leer de menos no expone nada. Devuelve (sentencias
        ejecutadas, ausentes), con `personal.objeto` si falta el objeto entero y
        `personal.objeto.columna` si falta una columna. Sin el esquema no conecta;
        sin nada que conceder, solo pregunta al catálogo. Quien llama lo pone DETRÁS
        del veto de `personal`.
        """
        esquema = ESQUEMA_COLUMNAS_ADMINISTRATIVO
        pedidas = [(objeto, list(cols)) for objeto, cols in columns]
        if esquema not in set(self.list_schemas()):
            return [], [f"{esquema}.{objeto}" for objeto, _cols in pedidas]
        existentes = self.columnas_existentes(esquema, [objeto for objeto, _cols in pedidas])
        aplicables: list[tuple[str, tuple[str, ...]]] = []
        ausentes: list[str] = []
        for objeto, cols in pedidas:
            if objeto not in existentes:
                ausentes.append(f"{esquema}.{objeto}")
                aplicables.append((objeto, ()))
                continue
            hay = set(existentes[objeto])
            ausentes += [f"{esquema}.{objeto}.{c}" for c in cols if c not in hay]
            aplicables.append((objeto, tuple(c for c in cols if c in hay)))
        sentencias = build_columnas_administrativo_statements(role, aplicables)
        if sentencias:
            with self.connection() as conn, conn.cursor() as cur:
                for stmt in sentencias:
                    cur.execute(stmt)
        logger.info(
            "grants_columnas_administrativo_aplicadas",
            role=role,
            ausentes=ausentes,
            statements=len(sentencias),
        )
        return sentencias, ausentes

    def columnas_legibles(self, role: str, schema: str) -> list[str]:
        """`esquema.objeto.columna` que `role` PUEDE leer de `schema` (F-171, R8 b).

        Con permiso de columna o de tabla, heredado o de PUBLIC. Solo catálogo.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_COLUMNAS_LEGIBLES, (schema, role))
            return [fila[0] for fila in cur.fetchall()]

    # ---------------------------------------------------------------------
    # Diccionario semántico (F-006)
    # ---------------------------------------------------------------------

    def publicar_diccionario(
        self,
        dicc,
        *,
        hash_fuente: str,
        informe,
        batch_id: str | None = None,
        ahora: datetime | None = None,
    ) -> int:
        """Reemplaza el diccionario publicado y devuelve las filas escritas.

        TODO ocurre dentro de UNA transacción, y esa es la garantía que el
        contrato con `mcp-bbdd` le debe a quien consulte mientras se publica:
        verá el diccionario anterior completo o el nuevo completo, nunca uno a
        medias y nunca vacío. Una tabla vacía dejaría al MCP inventándose los
        significados, que es justo lo que esta feature existe para impedir.

        El vaciado es `DELETE` y jamás `DROP`: un `DROP` se lleva por delante
        los `GRANT` del rol de lectura y dejaría al MCP ciego hasta el
        `apply-grants` siguiente.
        """
        from etl_sigrid.infrastructure.postgres.diccionario_sql import (
            SQL_BORRAR_CONTEXTO,
            SQL_BORRAR_DICCIONARIO,
            SQL_BORRAR_GLOSARIO,
            SQL_BORRAR_PUBLICACION,
            SQL_BORRAR_REGLAS,
            SQL_INSERT_CONTEXTO,
            SQL_INSERT_DICCIONARIO,
            SQL_INSERT_GLOSARIO,
            SQL_INSERT_PUBLICACION,
            SQL_INSERT_REGLA,
            fila_publicacion,
            filas_contexto,
            filas_diccionario,
            filas_glosario,
            filas_reglas,
        )

        instante = ahora if ahora is not None else datetime.utcnow()
        fichas = filas_diccionario(dicc)
        reglas = filas_reglas(dicc)
        contexto = filas_contexto(dicc)
        glosario = filas_glosario(dicc)
        publicacion = fila_publicacion(dicc, hash_fuente, instante, batch_id, informe)

        with self.connection() as conn, conn.cursor() as cur:
            # Borrar antes de insertar: al revés chocaría con la clave primaria.
            cur.execute(SQL_BORRAR_DICCIONARIO)
            cur.execute(SQL_BORRAR_REGLAS)
            cur.execute(SQL_BORRAR_CONTEXTO)
            cur.execute(SQL_BORRAR_PUBLICACION)
            # F-054: el glosario, en la MISMA transaccion (R11).
            cur.execute(SQL_BORRAR_GLOSARIO)
            if fichas:
                cur.executemany(SQL_INSERT_DICCIONARIO, fichas)
            if reglas:
                cur.executemany(SQL_INSERT_REGLA, reglas)
            if contexto:
                cur.executemany(SQL_INSERT_CONTEXTO, contexto)
            if glosario:
                cur.executemany(SQL_INSERT_GLOSARIO, glosario)
            cur.execute(SQL_INSERT_PUBLICACION, publicacion)

        escritas = len(fichas) + len(reglas) + len(contexto) + 1 + len(glosario)
        logger.info(
            "diccionario_publicado",
            version=publicacion[1],
            hash_fuente=hash_fuente[:12],
            objetos=len(fichas),
            reglas=len(reglas),
            contexto=len(contexto),
            glosario=len(glosario),
            filas=escritas,
        )
        return escritas

    # ---------------------------------------------------------------------
    # Hipótesis de caja (F-140)
    # ---------------------------------------------------------------------

    def cargar_hipotesis_caja(self, catalogo, obras) -> int:
        """Reemplaza el catálogo y los valores manuales; devuelve las filas escritas.

        `catalogo` y `obras` llegan YA validados por el dominio (el paso no
        llama aquí si hay errores). Vaciar y llenar va en UNA transacción: quien
        consulte ve el catálogo de ayer o el de hoy, nunca uno a medias. Es
        `TRUNCATE` y no `DROP`: los permisos de la tabla no se pierden.
        """
        from etl_sigrid.infrastructure.postgres.hipotesis_caja_sql import (
            SQL_INSERT_CATALOGO,
            SQL_INSERT_MANUAL,
            SQL_VACIAR,
            filas_catalogo,
            filas_manuales,
        )

        filas_h = filas_catalogo(catalogo)
        filas_m = filas_manuales(obras)
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_VACIAR)
            if filas_h:
                cur.executemany(SQL_INSERT_CATALOGO, filas_h)
            if filas_m:
                cur.executemany(SQL_INSERT_MANUAL, filas_m)
        logger.info("hipotesis_caja_cargadas", catalogo=len(filas_h), manuales=len(filas_m))
        return len(filas_h) + len(filas_m)

    def list_objetos_catalogo(self, schemas: Sequence[str]) -> list[tuple]:
        """Los objetos que la base tiene DE VERDAD, para `check-diccionario`.

        Es la única fuente no heurística: la puerta offline lee el SQL del
        repositorio con expresiones regulares y no puede ver un objeto creado
        por otra vía. Incluye funciones además de tablas y vistas, porque el
        diccionario también las documenta.
        """
        from etl_sigrid.infrastructure.postgres.diccionario_sql import (
            SQL_OBJETOS_CATALOGO,
        )

        pedidos = list(schemas)
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_OBJETOS_CATALOGO, (pedidos, pedidos))
            return list(cur.fetchall())

    # ---------------------------------------------------------------------
    # Ejecución de archivos SQL (DDL, transformaciones stg/mart)
    # ---------------------------------------------------------------------

    def execute_sql_file(
        self,
        path: Path,
        *,
        params: dict | tuple | None = None,
    ) -> None:
        """
        Ejecuta el contenido de un archivo .sql contra Postgres.

        Comportamiento:
          - Sin parámetros: ejecuta todo el texto en una sola llamada
            (psycopg permite múltiples statements separados por ';').
          - Con parámetros: divide el texto en statements individuales
            (split por ';' respetando comentarios y strings) y los ejecuta
            uno a uno. Solo aplica los parámetros al/los statement(s) que
            realmente los contienen como placeholders. Esto es necesario
            porque Postgres no permite "multiple commands" en una prepared
            statement.

        Si el SQL falla, lanza la excepción de psycopg con el mensaje original
        (incluye nombre del error y posición).
        """
        if not path.exists():
            raise FileNotFoundError(f"SQL no encontrado: {path}")

        sql_text = path.read_text(encoding="utf-8")

        with self.connection() as conn, conn.cursor() as cur:
            if params is None:
                cur.execute(sql_text)
            else:
                statements = _split_sql_statements(sql_text)
                for stmt in statements:
                    if _statement_has_placeholders(stmt, params):
                        cur.execute(stmt, params)
                    else:
                        cur.execute(stmt)

        logger.info(
            "sql_file_executed",
            file=str(path.name),
            has_params=params is not None,
            param_style="dict" if isinstance(params, dict) else ("tuple" if params else "none"),
        )

    # ---------------------------------------------------------------------
    # Build por tramos de stg.plan_mensual (F-019)
    # ---------------------------------------------------------------------

    def fetch_pesos_plan_mensual(self) -> dict[int, int]:
        """Peso estimado de cada obra para planificar los tramos.

        Devuelve {obra_id: filas estimadas}. Es la entrada de
        `domain.tramos.planificar_tramos`, que no sabe de BBDD.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_PESOS_PLAN_MENSUAL)
            return {int(fila[0]): int(fila[1]) for fila in cur.fetchall()}

    def medir_ocupacion_disco_pct(self, total_gb: int) -> float:
        """Ocupación del disco del servidor, en tanto por ciento.

        **Propaga las excepciones a propósito**: quien llama tiene que abortar
        si esto falla (R10). Devolver un 0 «por si acaso» sería seguir a
        ciegas, que es exactamente lo que hacía el build que llenó el disco.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_OCUPACION_DISCO)
            fila = cur.fetchone()

        if not fila or fila[0] is None:
            raise RuntimeError(
                "No se pudo medir la ocupación del disco del servidor: la "
                "consulta sobre pg_database no devolvió ningún valor. Sin esa "
                "medición no se ejecuta ningún tramo."
            )
        return porcentaje_ocupacion(int(fila[0]), total_gb)

    # ---------------------------------------------------------------------
    # La ventana de negocio (F-025)
    # ---------------------------------------------------------------------

    def fetch_censo_de_obras(self) -> list[ObraCensada]:
        """El censo con el que se decide qué se reconstruye esta noche (R1).

        Devuelve entidades de dominio ya montadas, no tuplas: la decisión la
        toma `domain.ventana.clasificar_obras`, que no sabe de BBDD, y traducir
        aquí es lo que le permite no saberlo.

        `tiene_filas` exige las DOS tablas. Una obra con presupuesto y sin plan
        mensual —o al revés— está a medio construir, y media obra construida no
        se congela: se completa.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ESTADO_OBRAS)
            filas = list(cur.fetchall())

        return [
            ObraCensada(
                obra_id=int(fila[0]),
                codigo_obra=str(fila[1] or ""),
                estado_id=int(fila[2]) if fila[2] is not None else None,
                ultima_actividad=fila[3],
                tiene_filas=bool(fila[4]) and bool(fila[5]),
                registrada=bool(fila[6]),
                sello_registrado=fila[7],
                firma_registrada=fila[8],
                firma_origen=fila[9],
            )
            for fila in filas
        ]

    def fetch_firma_origen(self) -> dict[int, dict[str, Any]]:
        """Los agregados de `raw` por obra (R16). **Aquí no se hashea nada.**

        Devuelve `{obra_id: {columna: valor}}` con las columnas declaradas en
        `COLUMNAS_FIRMA_ORIGEN`. El hash lo calcula `domain.ventana.firma_de_obra`
        a partir de este diccionario, y por eso los nombres de las claves son
        parte del contrato: entran en la firma.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_FIRMA_ORIGEN)
            filas = list(cur.fetchall())

        return {
            int(fila[0]): dict(zip(COLUMNAS_FIRMA_ORIGEN, fila[1:], strict=True))
            for fila in filas
        }

    def fetch_ultima_reconstruccion_completa(self, paso: str) -> datetime | None:
        """Cuándo terminó la última reconstrucción completa, o `None` (R25).

        `None` significa «nunca», y quien lo reciba tiene que hacer una: es la
        línea base, y sin ella no se puede afirmar cuántos días lleva ninguna
        obra sin reconstruirse.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ULTIMA_COMPLETA, {"paso": paso})
            fila = cur.fetchone()
        return fila[0] if fila and fila[0] is not None else None

    def fetch_obras_con_filas(self, tabla: str) -> set[int]:
        """Las obras que hoy tienen filas en `stg.<tabla>`.

        Solo lo usa la reconstrucción completa, y **solo para NOMBRAR** las
        obras que tienen filas y no están en el censo: el borrado derivado no
        las alcanza nunca —nadie las va a reinsertar, así que nadie las borra— y
        sin esto se quedarían ahí sin que nadie lo supiera. Es la contrapartida
        de haber quitado el `TRUNCATE`, y se denuncia en vez de aceptarse en
        silencio.

        **Lo que NO se hace con esta lista es borrarla.** Ver
        `build_stg_step._denunciar_obras_sobrantes`: borrar por lo que un `JOIN`
        del censo no vea sería destruir datos buenos en silencio, y R10 dice que
        lo que se borra se deriva de lo que se va a escribir.
        """
        _exigir_tabla_acotada(tabla)
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_OBRAS_CON_FILAS.format(tabla=tabla))
            return {int(fila[0]) for fila in cur.fetchall() if fila[0] is not None}

    def fetch_filas_por_obra(
        self, tabla: str, obras: Sequence[int]
    ) -> dict[int, int]:
        """Cuántas filas tiene en `stg.<tabla>` cada una de esas obras (R14).

        Es la pareja de `registrar_obras_construidas`: de aquí sale la columna
        `filas` de `_meta.obra_build`, o sea, cuánto dejó construido esta noche
        cada obra. Se pregunta SOLO por las obras que se acaban de construir
        —decenas—, nunca por la tabla entera: un `GROUP BY` sobre los 29,7 M de
        `plan_mensual` costaría más que el propio tramo en un `B1ms` sin
        créditos de CPU.

        **Una obra sin filas NO lleva clave en el resultado**, porque no sale
        del `GROUP BY`. Es deliberado y quien llama ya lo espera
        (`build_stg_step._registrar_construidas` resuelve con
        `filas.get(obra_id, 0)`): así el diccionario dice lo que respondió la
        base y no lo que suponemos que habría respondido. Inventar un `0` por
        cada obra pedida sería afirmar «la miré y estaba vacía» también en el
        caso en que la consulta ni siquiera la alcanzó.

        Sin obras no se abre conexión: el sub-paso puede quedarse sin nada que
        reconstruir (R9) y preguntarlo sería un viaje a la base para nada.

        `tabla` llega del step como nombre corto del tramo y se interpola en el
        SQL, así que se valida contra `TABLAS_ACOTADAS` antes de tocar nada.
        """
        _exigir_tabla_acotada(tabla)
        if not obras:
            return {}

        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                SQL_FILAS_POR_OBRA.format(tabla=tabla),
                {"obras": [int(obra) for obra in obras]},
            )
            return {
                int(fila[0]): int(fila[1])
                for fila in cur.fetchall()
                if fila[0] is not None
            }

    def registrar_obras_construidas(self, registros: Sequence[dict]) -> int:
        """Escribe en `_meta.obra_build` lo construido esta noche (R14).

        Todos los upserts en **una transacción**: o queda registrada la tanda
        entera o ninguna. Un registro a medias haría que la noche siguiente unas
        obras se reconstruyeran por R18 y otras no, sin ningún criterio.

        Va en llamada aparte y no dentro del SQL del tramo por una razón
        práctica: `execute_sql_text` devuelve el `rowcount` de la ÚLTIMA
        sentencia, y meter aquí el upsert convertiría «filas insertadas en
        plan_mensual» en «obras registradas». Si el proceso muere entre el tramo
        y su registro, la obra queda construida y sin registrar, y la noche
        siguiente entra por R18: se reconstruye de más, que es el lado correcto
        en el que fallar.
        """
        if not registros:
            return 0
        with self.connection() as conn, conn.cursor() as cur:
            for registro in registros:
                cur.execute(SQL_REGISTRAR_OBRA, registro)
        return len(registros)

    def marcar_obras_congeladas(self, registros: Sequence[dict]) -> int:
        """Deja escrito por qué NO se ha reconstruido cada obra congelada.

        No toca `construido_at` ni `filas`: esta noche no se ha construido nada
        de esas obras y mover su fecha sería mentir sobre la frescura.
        """
        if not registros:
            return 0
        with self.connection() as conn, conn.cursor() as cur:
            for registro in registros:
                cur.execute(SQL_MARCAR_CONGELADA, registro)
        return len(registros)

    def registrar_firmas_actuales(self, firmas: Mapping[int, str]) -> int:
        """Guarda la firma del origen de ESTA noche, por obra (R16).

        La escribe el sub-paso que va tras `ingest_raw`, sobre `raw` recién
        cargado. Es la mitad de la comparación; la otra es `firma_origen`, que
        solo se mueve cuando la obra se reconstruye.
        """
        if not firmas:
            return 0
        ahora = datetime.utcnow()
        with self.connection() as conn, conn.cursor() as cur:
            for obra_id, firma in firmas.items():
                cur.execute(
                    SQL_REGISTRAR_FIRMA_ACTUAL,
                    {
                        "obra_id": int(obra_id),
                        "firma_actual": firma,
                        "firma_actual_at": ahora,
                    },
                )
        return len(firmas)

    def vacuum_analyze(self, schema: str, table: str) -> None:
        """`VACUUM (ANALYZE)` de una tabla acotada, **fuera de transacción**.

        Postgres no admite `VACUUM` dentro de una transacción, y
        `self.connection()` devuelve una conexión que ya viene en una: por eso
        esto abre la suya propia en `autocommit`. Es el mismo motivo por el que
        `comprobar_unicidad` no toca el `autocommit` de una conexión ya abierta.

        Hace falta porque el borrado derivado deja tuplas muertas cada noche en
        un servidor sin créditos de CPU, donde el autovacuum llega tarde
        (§9.1 del diseño). Quien llama decide qué hacer si falla; aquí se
        propaga.
        """
        if table not in TABLAS_ACOTADAS:
            raise ValueError(
                f"tabla no acotada por la ventana: {table!r}. Este nombre se "
                f"interpola en el SQL del VACUUM: no puede venir de fuera."
            )
        conn = self._connect(self._conninfo, autocommit=True)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    sql.SQL("VACUUM (ANALYZE) {}.{}").format(
                        sql.Identifier(schema), sql.Identifier(table)
                    )
                )
        finally:
            conn.close()
        logger.info("tabla_vacuum_analyze", table=f"{schema}.{table}")

    def execute_sql_text(self, sql_text: str) -> int:
        """Ejecuta un SQL ya compuesto y devuelve las filas afectadas.

        Una llamada = una conexión = **una transacción** (lo garantiza
        `connection()`). Es lo que impide que el pico de temporales de un
        tramo se apile con el del siguiente.

        El recuento sale del `rowcount` del cursor, no de un `COUNT(*)` sobre
        la tabla: un seq-scan por tramo sobre millones de filas en 1 vCPU
        sería castigo gratuito.

        **Se devuelve el recuento de la ÚLTIMA sentencia, y desde F-025 eso
        importa.** El texto de un tramo ya no es una sola sentencia: es un
        `DELETE` de las obras del tramo seguido del `INSERT` que las reescribe.
        `cur.execute()` con varias sentencias deja el cursor **en el primer
        resultado** —lo dice `Cursor.nextset`: «move to the next result set if
        execute() returned more than one»—, así que leer `rowcount` sin avanzar
        devolvería **las filas BORRADAS en vez de las escritas**.

        Y sería un error de los caros de detectar: la primera noche los dos
        números son parecidos, así que el dato de `_meta.etl_runs` y de
        `python main.py timings` saldría plausible y equivocado.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(sql_text)
            filas = cur.rowcount
            while cur.nextset():
                filas = cur.rowcount

        # psycopg deja rowcount en -1 cuando la sentencia no trae recuento.
        return max(int(filas), 0) if filas is not None else 0

    # ---------------------------------------------------------------------
    # Carga masiva con COPY

    # ---------------------------------------------------------------------

    @contextmanager
    def sesion_de_carga(
        self,
        schema: str,
        table: str,
        columns: Sequence[str],
        *,
        id_column: str,
        tiemod_column: str | None = None,
    ) -> Iterator[SesionDeCarga]:
        """Sesión de carga de UNA tabla: una conexión para todas sus páginas (F-148).

        La conexión la abre la sesión en la primera página, por `_connect` (con
        su reintento y su `SET ROLE`), y se cierra al salir, haya ido bien o mal
        (R13). No hace auto-bootstrap: la ingesta ya pasó por `connection()` al
        registrar la tabla y al crearla.
        """
        from etl_sigrid.infrastructure.postgres.sesion_carga import SesionDeCarga

        sesion = SesionDeCarga(
            lambda: self._connect(self._conninfo),
            schema,
            table,
            columns,
            id_column=id_column,
            tiemod_column=tiemod_column,
        )
        try:
            yield sesion
        finally:
            sesion.cerrar()

    def reemplazar_filas(
        self,
        schema: str,
        tabla: str,
        filtro: Mapping[str, Any],
        columnas: Sequence[str],
        filas: Iterable[Mapping[str, Any]],
        control: FilaControl | None = None,
    ) -> int:
        """Sustituye un trozo de una tabla en UNA sola transaccion (F-097, R8).

        `DELETE` de las filas que casan con `filtro`, `COPY` de `filas` y, si se
        da, la fila de `control` (un `UPSERT` por su clave, o su `DELETE` si
        `control.valores` es `None`). Las tres cosas van por la MISMA conexion
        y con un solo `commit`, que es lo que `copy_rows` no podía dar: abría una
        conexion por llamada (F-148 lo retiró). Si algo falla, `connection()` hace `rollback` y
        queda lo que habia: nunca dos copias ni media version.

        Un `filtro` vacio se rechaza ANTES de abrir la conexion: seria un
        `DELETE` sin `WHERE` sobre la tabla entera.

        Devuelve el numero de filas copiadas.
        """
        if not filtro:
            raise ValueError(
                f"reemplazar_filas sobre {schema}.{tabla} sin filtro: seria un "
                f"DELETE de la tabla entera"
            )
        if not columnas:
            raise ValueError("Lista de columnas vacia")

        borrado = sql.SQL("DELETE FROM {}.{} WHERE {}").format(
            sql.Identifier(schema),
            sql.Identifier(tabla),
            _igualdades(filtro),
        )
        copia = sql.SQL(
            "COPY {}.{} ({}) FROM STDIN WITH (FORMAT text, NULL '\\N')"
        ).format(
            sql.Identifier(schema),
            sql.Identifier(tabla),
            sql.SQL(", ").join(sql.Identifier(c) for c in columnas),
        )

        escritas = 0
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(borrado, list(filtro.values()))
            with cur.copy(copia) as copy:
                for fila in filas:
                    copy.write(linea_copy(fila, columnas))
                    escritas += 1
            if control is not None:
                sentencia, parametros = _sentencia_de_control(control)
                cur.execute(sentencia, parametros)
        return escritas

    # ---------------------------------------------------------------------
    # Tracking de runs (_meta.etl_runs)
    # ---------------------------------------------------------------------

    def record_run_start(
        self, stage: str, step: str, batch_id: str | None = None
    ) -> int:
        """Inserta una fila en _meta.etl_runs con status=RUNNING. Devuelve el run_id.

        `batch_id` es opcional a propósito (F-024): este método lo llaman los
        sub-pasos de `build_stg` y sus ~60 tramos, y hacerlo obligatorio
        rompería todos los llamantes a la vez. Sin él se escribe NULL, que es
        exactamente lo que tiene el histórico anterior a la feature.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_RUN_START, (stage, step, datetime.utcnow(), batch_id))
            row = cur.fetchone()
            return int(row[0])

    # ---------------------------------------------------------------------
    # Coherencia ante cargas truncadas (F-024)
    # ---------------------------------------------------------------------

    def abortar_runs_huerfanos(
        self, batch_id: str, ahora: datetime | None = None
    ) -> list[tuple[int, str, datetime]]:
        """Cierra como ABORTED las filas que dejó abiertas un proceso muerto.

        Devuelve `(id, step, started_at)` de cada fila marcada, para que quien
        llama emita un WARNING por fila: enterarse de que anoche murió algo es
        justo lo que no pasaba antes de F-024.

        **Propaga las excepciones**: quien llama decide. Y decide continuar
        (R7), porque esto es contabilidad y el paso que venga detrás fallará
        por sí mismo si la BBDD no está.
        """
        instante = datetime.utcnow() if ahora is None else ahora
        motivo = MOTIVO_HUERFANA.format(
            batch_id=batch_id,
            ahora=instante.isoformat(sep=" ", timespec="seconds"),
        )
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ABORTAR_HUERFANOS, {"ahora": instante, "motivo": motivo})
            return [
                (int(fila[0]), str(fila[1]), fila[2]) for fila in cur.fetchall()
            ]

    def buscar_lote_reanudable(self, sufijo: str, desde: datetime) -> str | None:
        """El `batch_id` que esta réplica debe adoptar, o `None` (F-148, R18).

        Es el lote más reciente con el sufijo de la ejecución del job iniciado
        desde `desde`. Propaga las excepciones: quien llama avisa y arranca un
        lote nuevo (R20).
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_LOTE_REANUDABLE, {"cola": "-" + sufijo, "desde": desde})
            fila = cur.fetchone()
        return None if fila is None else fila[0]

    def fetch_terminados_en_lote(self, batch_id: str) -> frozenset[str]:
        """Los `step` que el lote dejó en SUCCESS, con y sin punto (F-148)."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_TERMINADOS_EN_LOTE, {"batch": batch_id})
            return frozenset(fila[0] for fila in cur.fetchall())

    def fetch_estado_raw(self) -> list[EstadoTablaRaw]:
        """Última ingesta conocida de cada tabla de `raw`, desde la vista."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ESTADO_RAW)
            return [
                EstadoTablaRaw(
                    tabla=fila[0],
                    status=fila[1],
                    batch_id=fila[2],
                    started_at=fila[3],
                    finished_at=fila[4],
                    filas=int(fila[5] or 0),
                )
                for fila in cur.fetchall()
            ]

    def fetch_ultimo_intento_stg(self) -> EstadoPaso | None:
        """La fila más reciente de `build_stg%`, o `None` si no hay ninguna."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_ULTIMO_INTENTO_STG)
            fila = cur.fetchone()

        if fila is None:
            return None
        return EstadoPaso(
            id=int(fila[0]),
            step=fila[1],
            status=fila[2],
            batch_id=fila[3],
            started_at=fila[4],
            finished_at=fila[5],
        )

    def fetch_frescura(self) -> list[FilaFrescura]:
        """`_meta.v_frescura` tal cual, con las horas ya en `float`.

        La vista las devuelve como `numeric` (psycopg las trae en `Decimal`) y
        `format_frescura` las compara con un umbral entero: la conversión se
        hace aquí, una vez, y no en cada llamante.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_FRESCURA)
            return [
                FilaFrescura(
                    paso=fila[0],
                    ultimo_ok_finished_at=fila[1],
                    ultimo_ok_batch_id=fila[2],
                    ultimo_ok_filas=fila[3],
                    horas_desde_ultimo_ok=(
                        None if fila[4] is None else float(fila[4])
                    ),
                    ultimo_intento_started_at=fila[5],
                    ultimo_intento_status=fila[6],
                    ultimo_intento_error=fila[7],
                )
                for fila in cur.fetchall()
            ]

    def fetch_timings(self, last: int = 1) -> list[Timing]:
        """
        Mediciones de las `last` ejecuciones más recientes del pipeline.

        Una "ejecución" se ancla al arranque de `ingest_raw`, que es el primer
        paso de `run-all`: se devuelven todas las filas desde el arranque
        número `last` hacia atrás. Así entran también los pasos que se lanzan
        después con comandos sueltos (build-cierre, apply-grants), que es
        justo lo que interesa medir en la carga inicial.

        Si todavía no hay ningún `ingest_raw` registrado —caso de una base
        cargada antes de que el orquestador instrumentara los pasos— se
        devuelven las últimas `TIMINGS_SIN_ANCLA` filas en vez del histórico
        entero, que puede ser de años.
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT MIN(started_at) FROM (
                    SELECT started_at
                    FROM _meta.etl_runs
                    WHERE step = 'ingest_raw'
                    ORDER BY started_at DESC
                    LIMIT %s
                ) AS arranques
                """,
                (last,),
            )
            row = cur.fetchone()
            desde = row[0] if row else None

            if desde is not None:
                cur.execute(
                    """
                    SELECT stage, step, started_at, finished_at, status, rows_processed
                    FROM _meta.etl_runs
                    WHERE started_at >= %s
                    ORDER BY started_at, id
                    """,
                    (desde,),
                )
                filas = cur.fetchall()
            else:
                cur.execute(
                    """
                    SELECT stage, step, started_at, finished_at, status, rows_processed
                    FROM _meta.etl_runs
                    ORDER BY started_at DESC, id DESC
                    LIMIT %s
                    """,
                    (TIMINGS_SIN_ANCLA,),
                )
                filas = list(reversed(cur.fetchall()))

            return [
                Timing(
                    stage=fila[0],
                    step=fila[1],
                    started_at=fila[2],
                    finished_at=fila[3],
                    status=fila[4],
                    rows_processed=int(fila[5] or 0),
                )
                for fila in filas
            ]

    def fetch_perfil_carga(
        self, batch_id: str | None = None
    ) -> tuple[str | None, list[FilaPerfil]]:
        """
        Desglose de una carga: una fila por paso y una por tabla de la ingesta.

        Devuelve el par `(batch medido, filas)`. El `batch_id` viaja de vuelta
        —y no solo las filas, como apuntaba el diseño— porque R8 exige que el
        informe de medición diga de QUÉ carga salen los números: sin él, quien
        lee el perfil no puede saber si midió la nocturna buena o la noche que
        murió a los diez minutos.

        Sin argumento mide la última carga registrada. Solo `SELECT`: no marca
        huérfanas ni registra paso (R25).
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_PERFIL_CARGA, {"batch": batch_id})
            filas = cur.fetchall()

        medido = batch_id
        perfil: list[FilaPerfil] = []
        for stage, step, started_at, finished_at, status, rows, batch in filas:
            if medido is None:
                medido = batch
            perfil.append(
                FilaPerfil(
                    stage=stage,
                    step=step,
                    segundos=(
                        0.0
                        if started_at is None or finished_at is None
                        else (finished_at - started_at).total_seconds()
                    ),
                    filas=int(rows or 0),
                    status=status,
                )
            )
        return medido, perfil

    def fetch_diagnostico_tiemod(self) -> list[EstadoTiemod]:
        """
        Estado de `_source_tiemod` en cada tabla de `raw` que la tenga (R6).

        Una consulta de agregación por tabla, en una sola conexión. Es cara
        —recorre cada tabla entera— y por eso solo la lanza el comando
        `diagnostico-tiemod`, nunca el pipeline.
        """
        columna = sql.Identifier(COLUMNA_TIEMOD)
        estados: list[EstadoTiemod] = []

        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(SQL_TABLAS_CON_TIEMOD, {"columna": COLUMNA_TIEMOD})
            tablas = [fila[0] for fila in cur.fetchall()]

            for tabla in tablas:
                cur.execute(
                    sql.SQL(SQL_DIAGNOSTICO_TIEMOD).format(
                        col=columna, tabla=sql.Identifier(tabla)
                    )
                )
                # Una agregación sin GROUP BY siempre devuelve exactamente una
                # fila: no hay rama defensiva que probar aquí, y añadirla solo
                # dejaría código muerto que ningún test puede recorrer.
                fila = cur.fetchone()
                estados.append(
                    EstadoTiemod(
                        tabla=tabla,
                        filas=int(fila[0] or 0),
                        nulos=int(fila[1] or 0),
                        minimo=_float_o_none(fila[2]),
                        maximo=_float_o_none(fila[3]),
                        distintos=int(fila[4] or 0),
                    )
                )
        return estados

    def fetch_filas_desde_tiemod(self, tabla: str, umbral: float) -> int:
        """Cuántas filas de `raw.<tabla>` tienen la marca por encima de `umbral` (R7)."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                sql.SQL(SQL_FILAS_DESDE_TIEMOD).format(
                    tabla=sql.Identifier(tabla),
                    col=sql.Identifier(COLUMNA_TIEMOD),
                ),
                {"umbral": umbral},
            )
            fila = cur.fetchone()
            return int(fila[0]) if fila else 0

    def record_run_completed(
        self,
        stage: str,
        step: str,
        started_at: datetime | None,
        finished_at: datetime | None,
        status: str,
        rows_processed: int = 0,
        error_message: str | None = None,
        metadata: dict[str, Any] | None = None,
        batch_id: str | None = None,
    ) -> int:
        """
        Inserta de una vez la fila de un paso YA terminado, y devuelve su id.

        Es distinto de `record_run_start` + `record_run_end`: ese par lo usan
        los steps que se instrumentan a sí mismos. Este lo usa el orquestador
        para dejar rastro de TODOS los pasos, incluidos los que no se
        instrumentan por dentro (build_mart, build_cierre), que son los pesados.

        Estas son las filas de PASO que después lee `_meta.v_frescura`, y por
        eso son las que más importa que lleven `batch_id` (F-024).
        """
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                SQL_RUN_COMPLETED,
                (
                    stage,
                    step,
                    started_at or datetime.utcnow(),
                    finished_at,
                    status,
                    rows_processed,
                    error_message,
                    Json(metadata) if metadata else None,
                    batch_id,
                ),
            )
            row = cur.fetchone()
            return int(row[0]) if row else 0

    def record_run_end(
        self,
        run_id: int,
        status: str,
        rows_processed: int = 0,
        error_message: str | None = None,
    ) -> None:
        """Cierra la fila de _meta.etl_runs con status final."""
        with self.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE _meta.etl_runs
                SET finished_at    = %s,
                    status         = %s,
                    rows_processed = %s,
                    error_message  = %s
                WHERE id = %s
                """,
                (datetime.utcnow(), status, rows_processed, error_message, run_id),
            )


# -------------------------------------------------------------------------
# La fila de control de una sustitucion (F-097)
# -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FilaControl:
    """La fila que acompana a una sustitucion de `reemplazar_filas`.

    `clave` son las columnas que la identifican (y el `ON CONFLICT`); `valores`,
    el resto. Con `valores = None` la fila se BORRA: es lo que hace la ingesta
    de los descompuestos con una version que Sigrid ya no tiene.
    """

    schema: str
    tabla: str
    clave: Mapping[str, Any]
    valores: Mapping[str, Any] | None


def _igualdades(columnas: Mapping[str, Any]) -> sql.Composed:
    """`"a" = %s AND "b" = %s`, en el orden del mapa."""
    return sql.SQL(" AND ").join(
        sql.SQL("{} = %s").format(sql.Identifier(c)) for c in columnas
    )


def _sentencia_de_control(control: FilaControl) -> tuple[sql.Composed, list[Any]]:
    """El `UPSERT` de la fila de control, o su `DELETE` si no trae valores."""
    tabla = sql.SQL("{}.{}").format(
        sql.Identifier(control.schema), sql.Identifier(control.tabla)
    )
    if control.valores is None:
        return (
            sql.SQL("DELETE FROM {} WHERE {}").format(tabla, _igualdades(control.clave)),
            list(control.clave.values()),
        )
    columnas = [*control.clave, *control.valores]
    sentencia = sql.SQL(
        "INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) DO UPDATE SET {}"
    ).format(
        tabla,
        sql.SQL(", ").join(sql.Identifier(c) for c in columnas),
        sql.SQL(", ").join(sql.Placeholder() for _ in columnas),
        sql.SQL(", ").join(sql.Identifier(c) for c in control.clave),
        sql.SQL(", ").join(
            sql.SQL("{} = EXCLUDED.{}").format(sql.Identifier(c), sql.Identifier(c))
            for c in control.valores
        ),
    )
    return sentencia, [*control.clave.values(), *control.valores.values()]


# -------------------------------------------------------------------------
# Helpers de formato para COPY (formato texto de Postgres)
# -------------------------------------------------------------------------

def _pg_text_format(value: Any) -> str:
    """
    Codifica un valor Python al formato texto de COPY de Postgres.

    Reglas:
      - None        → \\N (NULL)
      - bool        → 't' / 'f'
      - bytes       → \\\\x<hex>   (formato hex de bytea)
      - resto       → str(value) con escapado de \\, tab, newline, CR
    """
    if value is None:
        return r"\N"
    if isinstance(value, bool):
        return "t" if value else "f"
    if isinstance(value, bytes):
        return "\\\\x" + value.hex()
    s = str(value)
    # Escapado para formato texto de COPY
    return (
        s.replace("\\", "\\\\")
        .replace("\t", "\\t")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )


def linea_copy(fila: Mapping[str, Any], campos: Sequence[str]) -> str:
    """Una línea de COPY en formato texto: los `campos` de `fila`, en orden.

    Compartida por `reemplazar_filas` y la sesión de carga de F-148: un campo
    que la fila no trae va como NULL.
    """
    return "\t".join(_pg_text_format(fila.get(c)) for c in campos) + "\n"


# -------------------------------------------------------------------------
# Helpers para ejecutar SQL con múltiples statements + parámetros
# -------------------------------------------------------------------------

def _split_sql_statements(sql_text: str) -> list[str]:
    """
    Divide un texto SQL en statements individuales por ';'.

    Maneja:
      - Comentarios de línea (-- ...): se ignoran al detectar separadores.
      - Strings literales con comilla simple: no divide por ';' dentro de ellas.

    Suficiente para los SQL controlados de este proyecto. NO maneja:
      - Bloques delimitados con $$ ... $$ (CREATE FUNCTION con plpgsql).
        Por eso 00_functions.sql se ejecuta sin parámetros (caso simple).
      - Comentarios de bloque /* ... */.
    """
    statements: list[str] = []
    current: list[str] = []
    in_string = False
    in_line_comment = False

    i = 0
    while i < len(sql_text):
        ch = sql_text[i]

        if in_line_comment:
            current.append(ch)
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue

        if in_string:
            current.append(ch)
            if ch == "'":
                # Comilla doble '' dentro de string = escape, no fin
                if i + 1 < len(sql_text) and sql_text[i + 1] == "'":
                    current.append("'")
                    i += 2
                    continue
                in_string = False
            i += 1
            continue

        # Detectar inicio de comentario de línea
        if ch == "-" and i + 1 < len(sql_text) and sql_text[i + 1] == "-":
            in_line_comment = True
            current.append(ch)
            i += 1
            continue

        if ch == "'":
            in_string = True
            current.append(ch)
            i += 1
            continue

        if ch == ";":
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
            i += 1
            continue

        current.append(ch)
        i += 1

    # Último statement sin ; final
    stmt = "".join(current).strip()
    if stmt:
        statements.append(stmt)

    return statements


def _statement_has_placeholders(stmt: str, params: dict | tuple) -> bool:
    """
    Devuelve True si el statement contiene placeholders compatibles con `params`.

    Reglas:
      - dict params + %(nombre)s en el SQL → True si alguna clave del dict aparece
      - tuple params + %s en el SQL → True si %s está presente

    Sirve para no pasar parámetros a statements que no los necesitan (TRUNCATE, etc.),
    lo cual evita errores 'argument formats can't be mixed' en psycopg.
    """
    # Eliminar comentarios de línea antes de buscar
    cleaned_lines = []
    for line in stmt.splitlines():
        idx = line.find("--")
        if idx >= 0:
            line = line[:idx]
        cleaned_lines.append(line)
    cleaned = "\n".join(cleaned_lines)

    if isinstance(params, dict):
        return any(f"%({k})s" in cleaned for k in params)
    return "%s" in cleaned
