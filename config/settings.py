# config/settings.py
"""
Configuración centralizada del ETL. Lee de .env y de YAMLs en config/.

Usa pydantic-settings para validación estricta. Si falta una variable obligatoria,
la app aborta al arrancar con un mensaje claro en lugar de fallar a mitad del pipeline.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from etl_sigrid.infrastructure.postgres.conninfo import (
    SSLMODES_DEBILES,
    default_sslmode,
    is_azure_host,
    make_admin_conninfo_provider,
    make_conninfo_provider,
)

# Versión del ETL. Mantener sincronizada con [project].version de pyproject.toml.
ETL_VERSION = "0.1.0"

# Marca de "no desplegado": el valor que toman los metadatos de build cuando
# el ETL corre desde el repositorio en vez de desde una imagen de contenedor.
BUILD_UNKNOWN = "local"


def get_build_info() -> dict[str, str]:
    """
    Metadatos de la build en curso, para diagnóstico.

    En Azure los inyecta el Dockerfile como variables de entorno en tiempo de
    build (ver infra/70_build_image.ps1). Ejecutando desde el repositorio no
    existen, y entonces valen BUILD_UNKNOWN.
    """
    return {
        "version": ETL_VERSION,
        "image_tag": os.getenv("IMAGE_TAG") or BUILD_UNKNOWN,
        "build_date": os.getenv("BUILD_DATE") or BUILD_UNKNOWN,
    }


# Máximo que acepta sigrid-api para timeout_seconds (ver azure-apps/sigrid_api.md).
SIGRID_API_TIMEOUT_MAX_S = 230.0


class SigridApiSettings(BaseSettings):
    """Conexión a la Function App sigrid-api."""

    model_config = SettingsConfigDict(env_prefix="SIGRID_API_", env_file=".env", extra="ignore")

    base_url: str = Field(..., description="URL completa de la Function App")
    function_key: SecretStr = Field(..., description="Cabecera x-functions-key")
    database: str = Field("ruesma", description="Nombre BBDD on-prem (debe estar en ALLOWED_DATABASES)")
    # TECHO DE SIGRID-API: su balanceador corta a los 230 s y la API valida
    # `timeout_seconds <= 230` (HTTP 400 si se supera). Este default vale para
    # el job de Azure, que no lleva .env: la noche del 2026-08-18 el valor 300
    # heredado hizo fallar las 31 tablas de la ingesta antes de leer una fila.
    timeout_s: float = Field(
        SIGRID_API_TIMEOUT_MAX_S, le=SIGRID_API_TIMEOUT_MAX_S,
        description="Timeout HTTP por petición SQL (máximo 230, techo de sigrid-api)",
    )
    page_size: int = Field(10000, description="Filas por petición (<= MAX_ALLOWED_ROWS de la API)")
    max_retries: int = Field(3, description="Reintentos automáticos en errores transitorios")


# Esquemas sobre los que se concede lectura al rol del MCP.
#
# La spec de F-005 proponía restringirlo a los cinco esquemas de consumo
# (mart, cierre, compras, maestro, retenciones). El humano decidió el
# 2026-08-08 que, de momento, el MCP lee todo; se revisará al rediseñar el MCP
# en F-006. Sigue siendo un parámetro (PG_CONSUMPTION_SCHEMAS) precisamente
# para poder estrecharlo entonces sin tocar código.
#
# F-057 añade `personal`, y es el primero que se concede sabiendo exactamente
# qué contiene: nombre, NIF y DNI, autorizados por el responsable del dato el
# 2026-09-18. Lo que NO cambia es `DEFAULT_EXCLUDED_TABLES`: `raw.emp` y
# `raw.res` siguen fuera. Lo que se abre es la capa CURADA —seis columnas de
# `emp` y ninguna credencial— no la copia del origen con sus 152 columnas.
# Que `personal` sea un esquema propio es lo que permite que ese «sí a esto y
# no a aquello» se escriba como un GRANT y no como una lista de tablas (F-087).
#
# F-056 añade `contabilidad` (el plan de cuentas, el mayor y los saldos por
# cuenta y mes). Esquema propio por lo mismo: el día que haya que decir «esto sí
# y la contabilidad no», es un GRANT.
#
# F-097 añade `descompuestos` (de qué se compone cada partida, por origen). Con
# él entran sus dos tablas de ESTADO (`_des_texto`, `_versiones_cargadas`), que
# su ficha marca como no recomendadas para consumo.
#
# F-135 (2026-10-11) SACA `raw` (D3, variante A, aprobada por el humano): además
# del mayor, `raw` trae 37.048 efectos de pago de nómina de 1.015 trabajadores
# con su cuenta bancaria (`raw.pag`), los repartos analíticos de esos apuntes
# (`raw.apa`), sus cabeceras (`raw.con`, `raw.asi`), `raw.rac` y `raw.hmores`.
# El MCP ya no lo admitía en su lista blanca; Power BI no tiene lista blanca y
# lo único que protegía `raw` era lo revocado. Ahora `raw` está además VETADO
# (`DEFAULT_VETOED_SCHEMAS`, abajo): ponerlo de vuelta en esta lista hace FALLAR
# `apply_grants` sin ejecutar nada (R17), en vez de reabrirlo en silencio.
#
# F-037 (2026-10-13) añade `tesoreria`: la cartera GENERAL de cobros y pagos,
# SIN los pagos de personal (nóminas, embargos, cuotas). La completa vive en
# `tesoreria_restringida`, que NO entra aquí: está vetada al rol general y es
# del autorizado, como la contabilidad completa (listas de abajo).
#
# F-156 (2026-11-04) añade `postventa`: unidades, incidencias, tareas, su
# histórico y sus adjuntos, SIN datos personales (los textos van enmascarados).
# Los datos personales viven en `postventa_restringida`, vetada como las otras.
#
# F-040 (2026-11-09) añade `ventas`: clientes, facturas de venta,
# certificaciones, su enlace y el seguimiento hasta el cobro, con el NOMBRE del
# cliente y SIN lo personal (el NIF de la persona física, direcciones,
# teléfonos, correos y la cabecera de la factura viven en `ventas_restringida`,
# vetada como las otras; D2/D6 del humano). El perfil restringido y el de
# postventa NO la leen: sus listas son explícitas.
DEFAULT_CONSUMPTION_SCHEMAS = (
    "mart,cierre,compras,maestro,retenciones,personal,contabilidad,tesoreria,"
    "descompuestos,postventa,ventas,stg,aux,_meta"
)

# Esquemas que el rol GENERAL de lectura (`PG_READONLY_ROLE`, el del MCP y
# Power BI) NO puede leer nunca (F-135). `apply_grants` emite cada noche, DESPUÉS
# de todos los GRANT, `REVOKE` del esquema, de sus tablas y de su privilegio por
# defecto, y luego COMPRUEBA en el catálogo que el rol ya no los lee (R18): si
# los lee —por ejemplo por una concesión hecha por otro concedente, que la
# nocturna no puede revocar (la lección de F-068)— el paso termina en FAILED.
#
#   contabilidad_restringida  la contabilidad COMPLETA, con los apuntes de
#                             personal (nóminas, cuentas de trabajadores,
#                             embargos): solo para el rol autorizado
#   tesoreria_restringida     la cartera COMPLETA de cobros y pagos, con los
#                             pagos de nómina, embargo y cuotas (F-037): solo
#                             para el rol autorizado
#   compras_restringida       las alarmas COMPLETAS de los documentos de Sigrid,
#                             con las de recursos y partes de trabajo, que
#                             nombran trabajadores y bajas (F-138, D9: «solo
#                             para el perfil admin y no el estándar»): solo
#                             para el rol autorizado
#   postventa_restringida     los datos personales de postventa: propietarios,
#                             reclamantes y contactos con teléfono y correo, y
#                             los textos íntegros (F-156, «d1 ok» del humano el
#                             2026-11-03): para el rol autorizado y el perfil
#                             postventa
#   ventas_restringida        lo personal del cliente: el NIF de la persona
#                             física, direcciones, teléfonos, correos, la
#                             cabecera de la factura y la descripción de sus
#                             líneas (F-040, D2/D6 del humano): solo para el
#                             rol autorizado (y el total, por pertenencia)
#   raw                       la copia literal de Sigrid, con todo lo anterior
#                             y más (ver el comentario de arriba)
#
# Un esquema no puede estar a la vez aquí y en `DEFAULT_CONSUMPTION_SCHEMAS`.
DEFAULT_VETOED_SCHEMAS = (
    "contabilidad_restringida,tesoreria_restringida,compras_restringida,postventa_restringida,"
    "ventas_restringida,raw"
)

# El rol AUTORIZADO (F-135): grupo NOLOGIN que lee la contabilidad completa. Lo
# crea `infra/sql/02_roles.sql`; quién es miembro lo decide Negocio (Juan
# Romero, D8) y se da con `GRANT sigrid_dm_autorizado_ro TO <login>`. Hoy no lo
# usa ningún cliente: el MCP tendría que conectar con él según quién pregunta
# (`mcp-bbdd`, su F-008) y Power BI necesita rol propio (F-087). Desde F-037 lee
# también la cartera completa de cobros y pagos (`tesoreria_restringida`), y
# desde F-138 las alarmas completas de los documentos (`compras_restringida`).
#
# F-141 (D6, 2026-10-16) lo RENOMBRA: se llamaba como el perfil restringido que
# nace con F-141, y ese perfil ve MENOS que el estándar mientras este grupo ve
# MÁS. `NOMBRE_AUTORIZADO_RETIRADO` es el nombre viejo: `apply_grants` FALLA sin
# abrir conexión si `PG_RESTRICTED_ROLE` aún lo trae (un `.env` viejo dejaría
# al total sin las tres `*_restringida` tras el primer `DROP` nocturno, con
# solo un aviso). El renombre lo hace `infra/sql/02_roles.sql`.
DEFAULT_RESTRICTED_ROLE = "sigrid_dm_autorizado_ro"
NOMBRE_AUTORIZADO_RETIRADO = "sigrid_dm_restringido_ro"
# F-156: y los datos personales de postventa (`postventa_restringida`).
# F-040: y lo personal del cliente (`ventas_restringida`).
DEFAULT_RESTRICTED_SCHEMAS = (
    "contabilidad_restringida,tesoreria_restringida,compras_restringida,postventa_restringida,"
    "ventas_restringida"
)

# El login de acceso TOTAL del MCP (F-136): lee lo mismo que el rol general más
# la contabilidad completa, por PERTENENCIA a los dos grupos (`02_roles.sql`,
# punto 5 quater), sin ningún GRANT propio. `apply_grants` no le concede nada:
# le veta cada noche lo de abajo y comprueba en el catálogo que no lo lee.
# Quién conecta con él lo decide la F-008 de `mcp-bbdd` (por oid, fuera del
# repositorio). Vacío = no se mira el total.
DEFAULT_TOTAL_ROLE = "mcp_sigrid_dm_total"

# Lo que el login total NO lee nunca (F-136). Decisión del humano del
# 2026-10-12: «total no incluye raw. siempre fuera». Lista explícita y no
# derivada de los vetados, para que un `raw` añadido a lo restringido no se le
# cuele en silencio: `apply_grants` exige que cada esquema de aquí esté vetado
# al general y fuera de lo restringido y del consumo (R3).
DEFAULT_TOTAL_VETOED_SCHEMAS = "raw"

# El perfil RESTRINGIDO del MCP (F-141), para administrativos: el TERCER perfil,
# por DEBAJO del estándar (TOTAL ⊃ ESTÁNDAR ⊃ RESTRINGIDO). OJO AL NOMBRE: los
# esquemas `*_restringida` son lo que ve MÁS (solo el perfil total, por el grupo
# autorizado); este perfil ve MENOS y no lee ninguno de ellos.
#
# Reglas del humano, literales (D3 del 2026-10-16 y P1-P2 del 2026-10-17):
# «ven como el estándar, menos el mayor, menos el mayor analítico, menos la
# cartera de cobros (pero sí a retenciones)» y «personal también quítalo, y
# saldos cuenta también». Y D4: «compras debe poder verse», incluidas las tres
# vistas de pago que leen la cartera (excepción nominal en `grants.py`).
#
# Un grupo NOLOGIN lleva los permisos y un login miembro conecta (D8); los dos
# los crea `infra/sql/02_roles.sql`. La lista de esquemas es EXPLÍCITA: un
# esquema de consumo nuevo NO le llega solo.
#
# F-146 (decisión del humano del 2026-10-21): NADA de contabilidad. El esquema
# `contabilidad` sale ENTERO de la lista (antes estaba, sin el mayor ni los
# saldos: le quedaban el plan de cuentas y los recuentos de apuntes de
# personal). Lo que no está en la lista se le veta cada noche desde el catálogo,
# como `tesoreria` y `personal`, así que una tabla nueva de `contabilidad` no le
# llega. `retenciones` sigue dentro.
# La lista de objetos excluidos (D2) queda VACÍA y no puede quedarse «como red»
# con las dos de contabilidad: R7 rechaza una exclusión de un esquema que no se
# le concede y la nocturna pararía. Sigue siendo el mecanismo para quitar un
# objeto suelto de un esquema que SÍ ve.
#
# F-127 nació en `contabilidad` (D3 de su spec, 2026-11-20): el mayor analítico
# completo en `contabilidad_restringida` y el general en `contabilidad`, dos
# esquemas que este perfil y el de postventa no leen. La obligación de F-141
# («excluirlo en su lista») se cumple por ese veto de esquema y NO se añade
# nada aquí: la lista sigue vacía y la nocturna lo comprueba con
# `has_table_privilege`. Grupo vacío = no se mira el perfil.
DEFAULT_PERFIL_RESTRINGIDO_GROUP = "sigrid_dm_perfil_restringido_ro"
DEFAULT_PERFIL_RESTRINGIDO_LOGIN = "mcp_sigrid_dm_restringido"
#
# F-156 (D3): `postventa` también la lee (sin datos personales).
DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS = (
    "mart,cierre,compras,maestro,retenciones,descompuestos,postventa,stg,aux,_meta"
)
DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES = ""

# El perfil POSTVENTA del MCP (F-156, D1 = A, «d1 ok» del humano el 2026-11-03):
# el CUARTO perfil, para el departamento de postventa. Ve EXACTAMENTE lo del
# perfil restringido más `postventa_restringida` (propietarios, reclamantes y
# contactos con teléfono y correo, textos íntegros), y abre los partes firmados
# (adjuntos REPARACION, con el DNI manuscrito del cliente: D9). Como el
# restringido: un grupo NOLOGIN con los permisos y un login miembro, los dos de
# `infra/sql/02_roles.sql` (punto 5 sexies); lista EXPLÍCITA y lo que no está se
# le veta cada noche. `apply_grants` FALLA sin conectar si la lista no es la del
# restringido + `postventa_restringida` (`perfil_postventa_en_conflicto`).
# Grupo vacío = no se mira el perfil.
DEFAULT_PERFIL_POSTVENTA_GROUP = "sigrid_dm_perfil_postventa_ro"
DEFAULT_PERFIL_POSTVENTA_LOGIN = "mcp_sigrid_dm_postventa"
DEFAULT_PERFIL_POSTVENTA_SCHEMAS = DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS + ",postventa_restringida"

# El perfil ADMINISTRATIVO del MCP (F-171, decisión del humano del 2026-11-26: «no
# hay que cambiar la estructura para que haya un rol nuevo que solo vea partes a
# mayores del restringido»): el QUINTO perfil. Ve EXACTAMENTE lo del restringido
# y, A MAYORES, de `personal` solo las columnas que nombra
# `COLUMNAS_ADMINISTRATIVO` (`etl_sigrid/infrastructure/postgres/grants.py`):
# quién fue a qué obra, qué días y con qué dedicación, sin NIF, DNI ni importes.
#
# Por qué permisos de COLUMNA y no una vista: lo pidió el humano («sin cambiar la
# estructura») y basta para quitar columnas; lo que no puede es quitar FILAS (las
# líneas de ausencia se ven, con su tipo de hora: D4 b). Por qué SIN variable de
# esquemas (D9): solo podría valer lo mismo que `PG_PERFIL_RESTRINGIDO_SCHEMAS`, y
# una variable que solo puede valer una cosa es una errata esperando. Y la lista
# de columnas vive en CÓDIGO, con test y guarda: un `.env` viejo o con una errata
# abriría el NIF. Como los otros dos: grupo NOLOGIN con los permisos y un login
# miembro, de `infra/sql/02_roles.sql` (punto 5 septies; la contraseña,
# `ADMINISTRATIVO_PWD`, solo en la sesión de quien lo ejecuta). Grupo vacío = no
# se mira el perfil.
DEFAULT_PERFIL_ADMINISTRATIVO_GROUP = "sigrid_dm_perfil_administrativo_ro"
DEFAULT_PERFIL_ADMINISTRATIVO_LOGIN = "mcp_sigrid_dm_administrativo"

# Tablas que el rol del MCP NO puede leer, aunque su esquema esté en la lista
# de arriba. Formato `esquema.tabla`, separadas por comas.
#
# ####################################################################
# #  ESTO ES TEMPORAL Y SU REVERSIÓN YA ESTÁ DECIDIDA (F-068)        #
# ####################################################################
#
# Palabras del humano el 2026-09-07, que son la decisión completa:
#
#     «de momento quita el permiso. Cuando pongamos límites o
#      guardarraíles por usuario, habrá que volver a ponerlo para
#      algunos usuarios».
#
# O sea: NO es una prohibición permanente ni un juicio sobre estas dos
# tablas. Es un tapón puesto mientras el MCP no sepa distinguir QUIÉN
# pregunta. El día que exista control por usuario, esta lista se vacía
# —o se queda solo para los usuarios sin permiso— sin tocar código, con
# PG_EXCLUDED_TABLES. Quien lea esto dentro de seis meses: la pregunta
# no es «¿se puede levantar?», es «¿ya hay control por usuario?».
#
# POR QUÉ hizo falta (F-066, 2026-09-06): `raw` se trae `emp` y `res`
# ENTERAS desde Sigrid, por decisión del humano tomada con el aviso
# delante. `raw.emp` son 1.352 empleados con DNI (1.341 filas), número
# de la Seguridad Social (1.171), cuenta bancaria (985), domicilio,
# teléfonos y credenciales del portal. `raw.res` son 2.610 recursos con
# el NIF de la persona en `cif` (626 filas) y las credenciales de acceso
# a Sigrid: la ficha de F-068 la daba por limpia y no lo está, así que
# entra también. Y el rol `mcp_sigrid_dm_ro` lo lee cualquier cuenta del
# tenant.
#
# CÓMO se sostiene: `apply_grants` corre cada noche y hace
# `GRANT SELECT ON ALL TABLES IN SCHEMA raw`, que no sabe saltarse una
# tabla. Por eso el mecanismo es conceder y REVOCAR después, en la misma
# tanda, más quitar el `ALTER DEFAULT PRIVILEGES` de `raw` para que una
# tabla recreada no nazca legible. Ver `postgres/grants.py`.
# F-074 (2026-09-09) añade `raw.reshor` y `raw.emphis` a la misma lista y
# por el mismo motivo: son datos de NÓMINA. `raw.reshor` es el precio de
# coste por recurso y tipo de hora —8.949 filas, 2.036 con precio distinto
# de cero, o sea lo que cobra cada persona—, y `raw.emphis` el histórico de
# contrato de 1.017 empleados, de 1989 a 2026, con el tipo de contrato al
# 100 %. Entran a `raw` porque el datamart las necesita para pasar de horas
# a euros (F-061) y para saber quién estaba de alta cuándo; no entran al
# alcance del MCP porque hoy no sabe quién pregunta. Mismo tapón TEMPORAL
# y misma reversión ya decidida que `emp` y `res`.
#
# F-135 (2026-10-11): `raw` ya no está en la lista de consumo y además está
# VETADO (`PG_VETOED_SCHEMAS`). Esta lista se conserva tal cual porque sigue
# valiendo el día que `raw` vuelva, pero devolver `raw` al rol general exige
# ahora TAMBIÉN deshacer F-135: sacarlo de los vetados y decidir antes qué pasa
# con el mayor, los pagos de nómina y los repartos analíticos que trae.
DEFAULT_EXCLUDED_TABLES = "raw.emp,raw.res,raw.reshor,raw.emphis"

AUTH_MODES = ("password", "entra")


class PostgresSettings(BaseSettings):
    """Conexión a Postgres destino."""

    model_config = SettingsConfigDict(env_prefix="PG_", env_file=".env", extra="ignore")

    host: str = Field("localhost")
    port: int = Field(5432)
    db: str = Field("sigrid_dm")
    user: str = Field("postgres")
    password: SecretStr = Field(SecretStr(""))
    admin_db: str = Field(
        "postgres",
        description="BBDD a la que conectarse para crear la nuestra si no existe. "
                    "Por defecto 'postgres', que siempre existe en cualquier servidor.",
    )
    sslmode: str = Field(
        "",
        description="Modo TLS de libpq. Vacío = 'require' si el host es de Azure, "
                    "'prefer' (el defecto de libpq) si no.",
    )
    auth_mode: str = Field(
        "password",
        description="'password' (contraseña de PG_PASSWORD, que en Azure viene de "
                    "Key Vault) o 'entra' (token de identidad gestionada).",
    )
    auto_create_db: bool = Field(
        True,
        description="Si es False, el ETL nunca ejecuta CREATE DATABASE ni abre "
                    "conexión contra la BBDD admin. Obligatorio contra el servidor "
                    "compartido de Azure, donde viven albaranes y partes.",
    )
    set_role: str = Field(
        "",
        description="Rol de grupo al que se hace SET ROLE al abrir cada sesión, para "
                    "que todos los objetos tengan el mismo propietario conecte quien "
                    "conecte. Contra Azure: 'sigrid_dm_etl'.",
    )
    # --- Apertura de conexión (F-148) ---------------------------------------
    # La noche del 2026-10-23 una conexión NUEVA se colgó 130 s —el
    # `connect_timeout` por defecto de psycopg 3— y mató la ingesta. Con estos
    # valores una apertura colgada cae a los 15 s y se reintenta (2, 4, 8 s);
    # los keepalives y `tcp_user_timeout` acotan un flujo que la red deje caer
    # en silencio mientras la sesión de carga espera a sigrid-api (design §4).
    connect_timeout_s: int = Field(
        15, ge=2, le=120,
        description="Segundos de libpq para abrir una conexión (connect_timeout).",
    )
    keepalives_idle_s: int = Field(30, description="TCP keepalive: inactividad antes de sondear.")
    keepalives_interval_s: int = Field(10, description="TCP keepalive: segundos entre sondeos.")
    keepalives_count: int = Field(3, description="TCP keepalive: sondeos sin respuesta = caída.")
    tcp_user_timeout_ms: int = Field(
        60000, description="Milisegundos con datos enviados sin acuse antes de dar la conexión por rota.",
    )
    connect_intentos: int = Field(
        4, ge=1, le=10,
        description="Intentos en total al abrir una conexión ante un error transitorio.",
    )
    readonly_role: str = Field(
        "",
        description="Rol de solo lectura al que se le reaplican los GRANT tras cada "
                    "ejecución. Vacío (desarrollo local) = no se aplica nada.",
    )
    consumption_schemas: str = Field(
        DEFAULT_CONSUMPTION_SCHEMAS,
        description="Esquemas, separados por comas, sobre los que el rol de solo "
                    "lectura recibe USAGE + SELECT.",
    )
    excluded_tables: str = Field(
        DEFAULT_EXCLUDED_TABLES,
        description="Tablas 'esquema.tabla', separadas por comas, que el rol de "
                    "solo lectura NO puede leer aunque su esquema esté en "
                    "consumption_schemas. TEMPORAL (F-068): ver el comentario "
                    "de DEFAULT_EXCLUDED_TABLES.",
    )
    vetoed_schemas: str = Field(
        DEFAULT_VETOED_SCHEMAS,
        description="Esquemas, separados por comas, que el rol de solo lectura NO "
                    "puede leer nunca (F-135): se le revocan cada noche y se "
                    "comprueba en el catálogo. Ver DEFAULT_VETOED_SCHEMAS.",
    )
    restricted_role: str = Field(
        DEFAULT_RESTRICTED_ROLE,
        description="Rol AUTORIZADO (grupo NOLOGIN) que lee los esquemas "
                    "restringidos (F-135). Si no existe, apply_grants avisa y sigue.",
    )
    restricted_schemas: str = Field(
        DEFAULT_RESTRICTED_SCHEMAS,
        description="Esquemas, separados por comas, que lee el rol autorizado. "
                    "Todos tienen que estar también en vetoed_schemas.",
    )
    total_role: str = Field(
        DEFAULT_TOTAL_ROLE,
        description="Login de acceso TOTAL del MCP (F-136), miembro del rol general "
                    "y del autorizado. apply_grants le veta total_vetoed_schemas y "
                    "lo verifica; si no existe, avisa y sigue. Vacío = no se mira.",
    )
    total_vetoed_schemas: str = Field(
        DEFAULT_TOTAL_VETOED_SCHEMAS,
        description="Esquemas, separados por comas, que el login total NO lee nunca "
                    "(F-136). Ver DEFAULT_TOTAL_VETOED_SCHEMAS.",
    )
    perfil_restringido_group: str = Field(
        DEFAULT_PERFIL_RESTRINGIDO_GROUP,
        description="Grupo NOLOGIN del perfil RESTRINGIDO del MCP (F-141), el que lleva "
                    "sus permisos. Vacío = no se mira el perfil; si no existe, "
                    "apply_grants avisa y sigue.",
    )
    perfil_restringido_login: str = Field(
        DEFAULT_PERFIL_RESTRINGIDO_LOGIN,
        description="Login del perfil restringido (F-141), miembro SOLO de su grupo. "
                    "apply_grants comprueba lo que lee y sus pertenencias.",
    )
    perfil_restringido_schemas: str = Field(
        DEFAULT_PERFIL_RESTRINGIDO_SCHEMAS,
        description="Esquemas, separados por comas, que lee el perfil restringido "
                    "(F-141). Ver DEFAULT_PERFIL_RESTRINGIDO_GROUP.",
    )
    perfil_restringido_excluded_tables: str = Field(
        DEFAULT_PERFIL_RESTRINGIDO_EXCLUDED_TABLES,
        description="Objetos 'esquema.tabla', separados por comas, que el perfil "
                    "restringido NO lee aunque su esquema sea suyo (F-141, D2). Vacía "
                    "por defecto desde F-146.",
    )
    perfil_postventa_group: str = Field(
        DEFAULT_PERFIL_POSTVENTA_GROUP,
        description="Grupo NOLOGIN del perfil POSTVENTA del MCP (F-156). Vacío = no se "
                    "mira el perfil; si no existe, apply_grants avisa y sigue.",
    )
    perfil_postventa_login: str = Field(
        DEFAULT_PERFIL_POSTVENTA_LOGIN,
        description="Login del perfil postventa (F-156), miembro SOLO de su grupo.",
    )
    perfil_postventa_schemas: str = Field(
        DEFAULT_PERFIL_POSTVENTA_SCHEMAS,
        description="Esquemas que lee el perfil postventa (F-156): los del restringido "
                    "más postventa_restringida, ni más ni menos.",
    )
    perfil_administrativo_group: str = Field(
        DEFAULT_PERFIL_ADMINISTRATIVO_GROUP,
        description="Grupo NOLOGIN del perfil ADMINISTRATIVO del MCP (F-171): lo del "
                    "restringido más las columnas de COLUMNAS_ADMINISTRATIVO en personal. "
                    "Vacío = no se mira el perfil; si no existe, apply_grants avisa y sigue.",
    )
    perfil_administrativo_login: str = Field(
        DEFAULT_PERFIL_ADMINISTRATIVO_LOGIN,
        description="Login del perfil administrativo (F-171), miembro SOLO de su grupo.",
    )
    # --- Troceo del build de stg.plan_mensual (F-019) ----------------------
    # El 2026-08-09 ese build llenó el disco del servidor compartido (93,4 %) y
    # dejó a albaranes y partes en solo-lectura diez minutos. Estos tres valores
    # son los que acotan el pico y frenan el build antes de repetirlo.
    tramo_max_filas: int = Field(
        1_000_000,
        description="Peso máximo de un tramo, medido en filas de raw.obrparpre "
                    "atribuibles a sus obras. Una obra que sola lo supere va en "
                    "un tramo unitario, con aviso.",
    )
    disco_total_gb: int = Field(
        64,
        description="Tamaño total del disco del servidor Postgres, en GB. No se "
                    "cablea: el servidor puede crecer sin que cambie el código. "
                    "64 desde el 2026-08-29, que es cuando se amplió el disco "
                    "compartido (antes 32). Este default es la ÚLTIMA RED, no la "
                    "configuración: el valor bueno lo inyecta el job desde "
                    "infra/env/dev.json (discoTotalGb) como PG_DISCO_TOTAL_GB, y "
                    "los dos los ata el test "
                    "test_f019_r8_el_disco_por_defecto_coincide_con_dev_json. "
                    "Mientras estuvo en 32 con el disco ya ampliado, la puerta "
                    "leía el 37 % real de ocupación como un 74 % y estaba a seis "
                    "puntos de abortar la nocturna cada noche sin motivo.",
    )
    disco_limite_pct: float = Field(
        80.0,
        description="Ocupación por encima de la cual el build de plan_mensual "
                    "aborta ANTES de lanzar el siguiente tramo. La protección de "
                    "Azure salta hacia el 95 %; el incidente tocó el 93,4 %.",
    )
    # --- Ventana de negocio (F-025) ----------------------------------------
    # La nocturna del 2026-09-02 murió por replicaTimeout en el tramo 5 de 60 y
    # dejó stg.plan_mensual truncada al 21,6 %: el B1ms agotó sus 144 créditos
    # de CPU y Azure lo capó al 20 % de un núcleo. Se reconstruían 920 obras
    # cada noche cuando solo 48 habían tenido actividad en doce meses.
    #
    # El CRITERIO de obra congelada NO está aquí: es regla de negocio y vive en
    # config/business_rules.yaml, para que Negocio pueda cambiarlo sin tocar el
    # entorno de despliegue. Aquí solo están los interruptores de operación.
    ventana_activa: bool = Field(
        False,
        description="Acota el build de stg.presupuesto y stg.plan_mensual a las "
                    "obras vivas. Default FALSE (R5): mientras esté apagada, el "
                    "comportamiento es el de hoy y se reconstruyen todas. "
                    "Encenderla es una decisión explícita del humano.",
    )
    ventana_meses: int = Field(
        12,
        gt=0,
        description="Meses sin actividad a partir de los cuales una obra se "
                    "congela. Doce, decidido por el humano el 2026-09-02.",
    )
    ventana_dia_completa: int = Field(
        6,
        ge=0,
        le=6,
        description="Día de la reconstrucción completa del fin de semana, en la numeración "
                    "de date.weekday() (lunes=0). Es el ULTIMO dia de la ventana "
                    "(F-163): la completa se hace la vispera y este dia solo "
                    "si la de la vispera no quedo registrada; entre semana, "
                    "nunca. 6 = el sábado hace la completa y el domingo es la "
                    "reserva. El job no fija PG_VENTANA_DIA_COMPLETA: rige este "
                    "defecto, y quien lo cambie mueve la ventana. De aquí sale "
                    "el «hasta 6 días» de antigüedad.",
    )
    ventana_rescate: bool = Field(
        False,
        description="Con TRUE, una obra congelada cuyo origen haya cambiado se "
                    "reconstruye en vez de solo denunciarse. Default FALSE: "
                    "rescatarla contradiría la decisión del humano, que congela "
                    "8 de las 48 obras con actividad reciente sabiéndolo (R3). El "
                    "interruptor existe por si cambia de idea, sin tocar código.",
    )

    @field_validator("auth_mode")
    @classmethod
    def _validar_auth_mode(cls, v: str) -> str:
        modo = v.strip().lower()
        if modo not in AUTH_MODES:
            raise ValueError(
                f"PG_AUTH_MODE='{v}' no es válido. Valores admitidos: "
                f"{', '.join(AUTH_MODES)}."
            )
        return modo

    @field_validator("sslmode")
    @classmethod
    def _normalizar_sslmode(cls, v: str) -> str:
        return v.strip().lower()

    @model_validator(mode="after")
    def _rechazar_tls_debil_contra_azure(self) -> PostgresSettings:
        """
        R2: contra un servidor de Azure con endpoint público, un sslmode que
        permita conexión en claro se rechaza al construir la configuración.
        Abortar aquí es preferible a descubrirlo cuando la contraseña ya ha
        viajado sin cifrar.
        """
        if self.sslmode and self.sslmode in SSLMODES_DEBILES and is_azure_host(self.host):
            raise ValueError(
                f"PG_SSLMODE='{self.sslmode}' deja la conexión sin cifrar y el host "
                f"'{self.host}' es un servidor de Azure. Usa PG_SSLMODE=require "
                f"(o déjalo vacío: contra Azure el valor por defecto ya es 'require')."
            )
        return self

    @property
    def effective_sslmode(self) -> str:
        """Modo TLS efectivo: el configurado, o el que corresponde al host (R1)."""
        return self.sslmode or default_sslmode(self.host)

    @property
    def consumption_schema_list(self) -> list[str]:
        """`consumption_schemas` como lista, sin blancos ni entradas vacías."""
        return [s.strip() for s in self.consumption_schemas.split(",") if s.strip()]

    @property
    def excluded_table_list(self) -> list[str]:
        """`excluded_tables` como lista, sin blancos ni entradas vacías."""
        return [t.strip() for t in self.excluded_tables.split(",") if t.strip()]

    @property
    def vetoed_schema_list(self) -> list[str]:
        """`vetoed_schemas` como lista, sin blancos ni entradas vacías (F-135)."""
        return [s.strip() for s in self.vetoed_schemas.split(",") if s.strip()]

    @property
    def restricted_schema_list(self) -> list[str]:
        """`restricted_schemas` como lista, sin blancos ni entradas vacías (F-135)."""
        return [s.strip() for s in self.restricted_schemas.split(",") if s.strip()]

    @property
    def total_vetoed_schema_list(self) -> list[str]:
        """`total_vetoed_schemas` como lista, sin blancos ni entradas vacías (F-136)."""
        return [s.strip() for s in self.total_vetoed_schemas.split(",") if s.strip()]

    @property
    def perfil_restringido_schema_list(self) -> list[str]:
        """`perfil_restringido_schemas` como lista, sin blancos ni vacíos (F-141)."""
        return [s.strip() for s in self.perfil_restringido_schemas.split(",") if s.strip()]

    @property
    def perfil_postventa_schema_list(self) -> list[str]:
        """`perfil_postventa_schemas` como lista, sin blancos ni vacíos (F-156)."""
        return [s.strip() for s in self.perfil_postventa_schemas.split(",") if s.strip()]

    @property
    def perfil_restringido_excluded_table_list(self) -> list[str]:
        """`perfil_restringido_excluded_tables` como lista, sin blancos ni vacíos (F-141)."""
        return [
            t.strip() for t in self.perfil_restringido_excluded_tables.split(",") if t.strip()
        ]

    @property
    def conninfo(self) -> str:
        """
        Cadena de conexión psycopg-compatible a la BBDD del data mart.

        Se mantiene por compatibilidad con el código existente. Con
        PG_AUTH_MODE=entra resuelve un token en cada acceso; el camino
        recomendado es el proveedor callable de `conninfo.make_conninfo_provider`.
        """
        return make_conninfo_provider(self)()

    @property
    def admin_conninfo(self) -> str:
        """Cadena de conexión a la BBDD admin (para CREATE DATABASE si hace falta)."""
        return make_admin_conninfo_provider(self)()


class AuxExcelSettings(BaseSettings):
    """
    Ubicación de los Excels auxiliares que lee el step load_aux.

    Cada valor admite DOS formas, y el step decide por la forma del valor (no
    hay variable de modo que mantener coherente):

    - Ruta del sistema de ficheros: Windows (``C:/datos/X.xlsx``), POSIX
      (``/datos/X.xlsx``) o de red UNC (``\\\\servidor\\recurso\\X.xlsx``).
    - URI de Azure Blob Storage:
      ``https://<cuenta>.blob.core.windows.net/<contenedor>/<blob>``. Se lee
      con identidad gestionada (``DefaultAzureCredential``); NO se admiten
      cadenas de conexión, claves de cuenta ni tokens SAS.

    Vacío = ese fichero se omite. Las tres vacías = el step queda SKIPPED.
    """

    model_config = SettingsConfigDict(env_prefix="AUX_EXCEL_", env_file=".env", extra="ignore")

    tipo_partida: str = Field("", description="Ruta local o URI de blob de TipoPartida.xlsx")
    tipo_coste: str = Field("", description="Ruta local o URI de blob de TipoCoste.xlsx")
    mapeo_proporcionales: str = Field(
        "", description="Ruta local o URI de blob de mapeo_proporcionales.xlsx"
    )

    def entries(self) -> tuple[tuple[str, str, str], ...]:
        """
        (nombre_lógico, variable_de_entorno, valor) de los tres ficheros.

        Existe para que el step no tenga que repetir los nombres `AUX_EXCEL_*`:
        el mensaje de error que apunta a la variable responsable (R8-R10) sale
        de aquí, no de una lista duplicada en otro módulo.
        """
        prefijo = str(self.model_config.get("env_prefix") or "")
        return tuple(
            (nombre, f"{prefijo}{nombre.upper()}", str(getattr(self, nombre)))
            for nombre in type(self).model_fields
        )


class DescompuestosSettings(BaseSettings):
    """Los descompuestos de las partidas (F-097): el tope de MB por noche.

    `ingest_descompuestos` relee de Sigrid, cada noche, como mucho estos MB de
    texto `des` (el ambito 3 primero, luego la vigente de cada obra y las
    versiones de huella distinta, luego las nuevas); `build_descompuestos`
    retrocea como mucho lo mismo. Lo que no cabe se deja para la noche
    siguiente. `--sin-tope` lo ignora: es la primera carga, MANUAL (D15).
    """

    model_config = SettingsConfigDict(env_prefix="DESCOMPUESTOS_", env_file=".env", extra="ignore")

    presupuesto_mb: float = Field(
        300,
        gt=0,
        description="MB de texto des que se releen y retrocean por noche (D15). "
                    "Con 300, sin la primera carga, el master se completa solo en "
                    "unas 8 noches.",
    )


class LoggingSettings(BaseSettings):
    """Configuración de logging structlog."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    log_level: str = Field("INFO")
    log_format: str = Field("console", description="'console' (legible) o 'json' (producción)")


class Settings:
    """Bundle único con todas las configuraciones del proyecto."""

    def __init__(self) -> None:
        self.sigrid_api = SigridApiSettings()
        self.postgres = PostgresSettings()
        self.aux_excel = AuxExcelSettings()
        self.descompuestos = DescompuestosSettings()
        self.logging = LoggingSettings()

        config_dir = Path(__file__).resolve().parent
        self.tables_sigrid = self._load_yaml(config_dir / "tables_sigrid.yaml")
        self.business_rules = self._load_yaml(config_dir / "business_rules.yaml")

    @staticmethod
    def _load_yaml(path: Path) -> dict:
        if not path.exists():
            raise FileNotFoundError(f"Falta archivo de configuración: {path}")
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Singleton de Settings. Se carga una sola vez."""
    return Settings()
