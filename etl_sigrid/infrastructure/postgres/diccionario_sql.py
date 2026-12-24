# etl_sigrid/infrastructure/postgres/diccionario_sql.py
"""
Constructores puros de las sentencias y las filas de la publicación (F-006).

Mismo patrón que `grants.py`: aquí no se toca ninguna conexión, solo se produce
texto SQL y tuplas listas para `executemany`. Así el contrato con `mcp-bbdd` se
puede comprobar entero sin una base delante, que es lo único que se puede hacer
desde este puesto: el `.env` apunta al servidor compartido con `albaranes` y
`partes` en producción.

Dos decisiones que conviene no deshacer sin leer el porqué:

* **El reemplazo es `DELETE` + `INSERT`, nunca `DROP` + `CREATE`.** Un `DROP` se
  lleva por delante los `GRANT` del rol del MCP, que es exactamente el problema
  que ya obliga a reaplicar permisos cada noche. Con `DELETE` las tablas
  sobreviven y los permisos también.
* **El JSONB se serializa con `sort_keys=True`.** Dos publicaciones del mismo
  YAML producen entonces el mismo texto byte a byte, así que un `diff` sobre la
  tabla enseña lo que cambió de verdad en vez de todo el JSON reordenado.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime

from etl_sigrid.domain.diccionario import (
    CONTEXTO_PUBLICADO,
)
from etl_sigrid.domain.diccionario import Diccionario, Ficha
from etl_sigrid.domain.inventario import InformeCobertura

# ---------------------------------------------------------------------------
# Sentencias
# ---------------------------------------------------------------------------
#
# Van como constantes de módulo, igual que `SQL_OCUPACION_DISCO` en
# `postgres_client.py`, para que un test pueda leerlas sin ejecutarlas.

#: Vaciado previo. Es `DELETE` y no `TRUNCATE` a propósito, y el motivo no es la
#: transaccionalidad —en PostgreSQL `TRUNCATE` **sí** es transaccional—: es que
#: `TRUNCATE` toma un `ACCESS EXCLUSIVE` sobre la tabla, que **bloquea a los
#: lectores** hasta el commit. Un MCP consultando durante la publicación se
#: quedaría esperando, que es justo lo que este diseño evita. Con unos cientos
#: de filas, `DELETE` no cuesta nada y no bloquea a nadie.
SQL_BORRAR_DICCIONARIO = "DELETE FROM _meta.diccionario"
SQL_BORRAR_REGLAS = "DELETE FROM _meta.diccionario_reglas"
SQL_BORRAR_PUBLICACION = "DELETE FROM _meta.diccionario_publicacion"
SQL_BORRAR_CONTEXTO = "DELETE FROM _meta.diccionario_contexto"
SQL_BORRAR_GLOSARIO = "DELETE FROM _meta.glosario"

SQL_INSERT_DICCIONARIO = """
INSERT INTO _meta.diccionario (
    esquema, objeto, tipo, capa, consumo_recomendado, motivo_no_consumo,
    descripcion, grano, clave_negocio, paso_etl, refresco, avisos,
    n_columnas, ficha
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

#: F-147: `resumen` y `entrega` van AL FINAL, igual que en la tabla. Las siete
#: primeras son las que `mcp-bbdd` lee hoy y no se mueven (contrato pactado en
#: T1 de F-147).
SQL_INSERT_REGLA = """
INSERT INTO _meta.diccionario_reglas (
    codigo, titulo, severidad, ambito, regla, motivo, orden, resumen, entrega
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

SQL_INSERT_CONTEXTO = """
INSERT INTO _meta.diccionario_contexto (bloque, clave, orden, texto, datos)
VALUES (%s, %s, %s, %s, %s)
"""

#: F-054: las columnas, en el orden de la tabla (design §3.2).
COLUMNAS_GLOSARIO = (
    "termino_id", "numero", "termino", "nombres", "significado",
    "sinonimos_texto", "cuando", "trampas", "definicion", "fuente",
    "contraste", "discrepancias", "notas", "donde", "consulta_ejemplo",
    "relacionados", "orden",
)

SQL_INSERT_GLOSARIO = (
    f"INSERT INTO _meta.glosario ({', '.join(COLUMNAS_GLOSARIO)}) "
    f"VALUES ({', '.join(['%s'] * len(COLUMNAS_GLOSARIO))})"
)

#: Lo publicado, en el MISMO orden que `filas_glosario`, para `check-diccionario`.
SQL_LEER_GLOSARIO = (
    f"SELECT {', '.join(COLUMNAS_GLOSARIO)} "
    "FROM _meta.glosario ORDER BY orden, termino_id"
)

#: Las columnas JSONB: psycopg las devuelve ya decodificadas.
_COLUMNAS_JSON = frozenset({"discrepancias", "notas", "donde"})

SQL_INSERT_PUBLICACION = """
INSERT INTO _meta.diccionario_publicacion (
    id, version, hash_fuente, publicado_en, batch_id,
    n_objetos, n_reglas, n_columnas, cobertura_cols
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

#: Catálogo real de la base, para `check-diccionario` (R28). Devuelve lo que el
#: servidor tiene de verdad, que es la única fuente que no es heurística.
SQL_OBJETOS_CATALOGO = """
SELECT table_schema, table_name,
       CASE WHEN table_type = 'VIEW' THEN 'vista' ELSE 'tabla' END
FROM information_schema.tables
WHERE table_schema = ANY(%s)
UNION ALL
SELECT n.nspname, p.proname, 'funcion'
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = ANY(%s)
ORDER BY 1, 2
"""


# ---------------------------------------------------------------------------
# Filas
# ---------------------------------------------------------------------------


def _ficha_json(ficha: Ficha) -> str:
    """El cuerpo de la ficha que no cabe en columnas, como JSON estable.

    Se omiten las claves sin valor en vez de publicarlas a nulo: son 332
    columnas y arrastrar `"unidad": null` en cada una es ruido que el consumidor
    tendría que filtrar. Lo que sí se conserva es el ORDEN del YAML, que es
    editorial —primero las claves, luego los importes— y el MCP lo sirve tal
    cual; por eso `sort_keys` ordena las claves de cada objeto pero las listas
    mantienen su secuencia.
    """
    columnas = []
    for columna in ficha.columnas:
        cuerpo: dict[str, object] = {
            "nombre": columna.nombre,
            "significado": columna.significado,
        }
        if columna.unidad:
            cuerpo["unidad"] = columna.unidad
        if columna.agregacion:
            cuerpo["agregacion"] = columna.agregacion
        if columna.valores:
            cuerpo["valores"] = list(columna.valores)
        if columna.nulo_significa:
            cuerpo["nulo_significa"] = columna.nulo_significa
        columnas.append(cuerpo)

    relaciones = [
        {
            "de": relacion.de,
            "a": relacion.a,
            "cardinalidad": relacion.cardinalidad,
            "porque": relacion.porque,
        }
        for relacion in ficha.relaciones
    ]

    cuerpo_ficha: dict[str, object] = {
        "columnas": columnas,
        "relaciones": relaciones,
        "ejemplos_preguntas": list(ficha.ejemplos_preguntas),
    }
    # F-108: solo si las hay, como el resto de claves opcionales. El MCP lee el
    # JSONB con `.get` y la ignora sin romperse hasta que decida servirla.
    if ficha.claves_alternativas:
        cuerpo_ficha["claves_alternativas"] = [
            list(clave) for clave in ficha.claves_alternativas
        ]
    return json.dumps(cuerpo_ficha, sort_keys=True, ensure_ascii=False)


def filas_diccionario(dicc: Diccionario) -> list[tuple]:
    """Una tupla por ficha, en orden estable de `esquema.objeto`.

    El orden no es estético: sin él, dos publicaciones del mismo diccionario
    escribirían las mismas filas en distinto orden y cualquier comparación entre
    entornos se volvería ruido.
    """
    return [
        (
            ficha.esquema,
            ficha.objeto,
            ficha.tipo,
            ficha.capa,
            bool(ficha.consumo_recomendado),
            ficha.motivo_no_consumo or None,
            ficha.descripcion,
            ficha.grano or None,
            list(ficha.clave_negocio),
            ficha.paso_etl or None,
            ficha.refresco,
            list(ficha.avisos),
            len(ficha.columnas),
            _ficha_json(ficha),
        )
        for ficha in sorted(dicc.fichas, key=lambda f: (f.esquema, f.objeto))
    ]


def filas_reglas(dicc: Diccionario) -> list[tuple]:
    """Una tupla por regla dura PUBLICABLE, en el orden en que se sirven.

    Las `fuera_mcp` no llegan a la tabla (F-147, D4): son guía del ETL, y el
    `CHECK` de la base solo admite `resumen` y `entera` en `entrega`.
    """
    return [
        (
            regla.codigo,
            regla.titulo,
            regla.severidad,
            list(regla.ambito),
            regla.regla,
            regla.motivo,
            regla.orden,
            regla.resumen.strip(),
            regla.entrega,
        )
        for regla in sorted(dicc.reglas, key=lambda r: (r.orden, r.codigo))
        if regla.publicable
    ]


def cobertura_columnas(dicc: Diccionario) -> float:
    """Porcentaje de columnas CON significado dentro de la superficie de consumo.

    Se mide solo sobre `consumo_recomendado: true` porque es donde R26 exige el
    100 %: fuera de ahí no se pide ninguna, y mezclarlas diluiría el número
    hasta hacerlo inútil. Sin columnas que medir, la cobertura es 100: no hay
    nada que falte.
    """
    de_consumo = [c for f in dicc.fichas if f.consumo_recomendado for c in f.columnas]
    if not de_consumo:
        return 100.0
    con_significado = sum(1 for c in de_consumo if (c.significado or "").strip())
    return round(100.0 * con_significado / len(de_consumo), 2)


def fila_publicacion(
    dicc: Diccionario,
    hash_fuente: str,
    ahora: datetime,
    batch_id: str | None,
    informe: InformeCobertura,
) -> tuple:
    """La fila única de `_meta.diccionario_publicacion`.

    `id = 1` siempre: la tabla es un singleton por `CHECK`, y es lo que permite
    responder «¿el diccionario que estás leyendo es el del repositorio?»
    comparando `hash_fuente` sin salir de SQL.

    `informe` entra en la firma aunque hoy solo se use para dejar constancia de
    que la publicación pasó por la evaluación de cobertura: publicar sin haberla
    evaluado sería publicar a ciegas.
    """
    del informe  # se exige haberlo calculado; el número lo da `cobertura_columnas`
    return (
        1,
        dicc.version,
        hash_fuente,
        ahora,
        batch_id,
        len(dicc.fichas),
        # F-147 (R6, petición C de `mcp-bbdd`): las que hay en la tabla.
        sum(1 for r in dicc.reglas if r.publicable),
        sum(len(f.columnas) for f in dicc.fichas),
        cobertura_columnas(dicc),
    )


def resumen_publicacion(fila: tuple) -> Mapping[str, object]:
    """Lo que el paso deja en `_meta.etl_runs.metadata` y en la salida del CLI."""
    return {
        "version": fila[1],
        "hash_fuente": fila[2],
        "n_objetos": fila[5],
        "n_reglas": fila[6],
        "n_columnas": fila[7],
        "cobertura_cols": float(fila[8]),
    }


def filas_contexto(dicc: Diccionario) -> list[tuple]:
    """Una fila por entrada del contexto global (enmienda del 2026-08-22).

    Se DERIVA de `CONTEXTO_PUBLICADO`: no hay lista de bloques escrita aquí, así
    que decidir qué viaja se hace en un solo sitio y un test comprueba que toda
    clave del bloque global esté decidida.

    `texto` es la versión legible —lo que el agente inyecta tal cual— y `datos`
    la entrada entera en JSONB, para quien necesite el valor numérico de un
    orden de magnitud sin tener que parsear la prosa.
    """
    filas: list[tuple] = []
    for bloque in CONTEXTO_PUBLICADO:
        contenido = dicc.global_raw.get(bloque)
        if not contenido:
            continue

        if isinstance(contenido, dict):
            entradas = list(contenido.items())
        else:
            entradas = [(_clave_de(e, n), e) for n, e in enumerate(contenido)]

        for orden, (clave, valor) in enumerate(entradas):
            filas.append(
                (
                    bloque,
                    str(clave),
                    orden,
                    _texto_de(bloque, clave, valor),
                    json.dumps(valor, ensure_ascii=False, default=str),
                )
            )
    return filas


def _clave_de(entrada: object, posicion: int) -> str:
    """Cómo se llama una entrada de lista. Estable entre publicaciones.

    Una entrada que ya **es** una cadena se identifica por sí misma: en
    `ocultar` la clave tiene que ser el nombre de la columna
    (`_built_at`), no su posición, porque el consumidor la va a usar para
    comparar contra nombres de columna. Con la posición, publicar la lista no le
    habría servido de nada.
    """
    if isinstance(entrada, dict):
        for campo in ("eje", "concepto", "codigo", "clave", "nombre"):
            if entrada.get(campo):
                return str(entrada[campo])
        return str(posicion)
    if isinstance(entrada, str) and entrada.strip():
        return entrada
    return str(posicion)


def _texto_de(bloque: str, clave: str, valor: object) -> str:
    """La entrada, en una frase que se pueda inyectar sin más.

    No es decoración: es lo que evita que cada consumidor invente su propio
    renderizado y acaben divergiendo, que es lo que ya pasó con el resumen por
    esquema del prototipo.
    """
    if not isinstance(valor, dict):
        # Una entrada que es una cadena se publica tal cual: `ocultar` sirve
        # nombres de columna, y un `clave: valor` con los dos iguales sería ruido.
        return str(valor) if str(valor) == clave else f"{clave}: {valor}"

    if bloque == "ordenes_de_magnitud":
        cifra = valor.get("valor_aproximado")
        unidad = valor.get("unidad", "")
        criterio = valor.get("criterio", "")
        # El separador de miles se aplica AL NUMERO, no a la frase: un
        # `.replace(",", ".")` sobre todo el texto se comia las comas del
        # concepto y lo dejaba en «Retenido VIVO a proveedores. pendiente de...».
        formateada = f"{cifra:,}".replace(",", ".") if isinstance(cifra, int) else cifra
        return (
            f"{valor.get('concepto', clave)}: del orden de {formateada} {unidad}"
            f"{f' (criterio: {criterio})' if criterio else ''}"
        )
    if bloque == "ejes":
        valores = ", ".join(str(v) for v in valor.get("valores", []))
        return f"{clave}: {valores}. {valor.get('significa', '')}".strip()
    if bloque == "esquemas":
        return f"{clave} — {valor.get('titulo', '')}: {valor.get('para_que_sirve', '')}"

    return "; ".join(f"{k}: {v}" for k, v in valor.items())


# ---------------------------------------------------------------------------
# F-054 · El glosario
# ---------------------------------------------------------------------------


def _json(valor: object) -> str:
    return json.dumps(valor, sort_keys=True, ensure_ascii=False)


def _donde_json(termino) -> str:
    """`donde` sin claves vacías: un objeto suelto es `{"objeto": ...}`."""
    ubicaciones = []
    for ubicacion in termino.donde:
        cuerpo: dict[str, object] = {"objeto": ubicacion.objeto}
        if ubicacion.columnas:
            cuerpo["columnas"] = list(ubicacion.columnas)
        if ubicacion.valores:
            cuerpo["valores"] = {col: list(vals) for col, vals in ubicacion.valores}
        ubicaciones.append(cuerpo)
    return _json(ubicaciones)


def filas_glosario(dicc: Diccionario) -> list[tuple]:
    """Una tupla por término, en orden estable (`orden`, id) (R12).

    El JSONB va con `sort_keys=True`, como el resto de `_meta`: dos
    publicaciones del mismo YAML dan las mismas filas byte a byte.
    """
    return [
        (
            termino.id,
            termino.numero,
            termino.termino,
            " | ".join(termino.nombres),
            termino.significado,
            termino.sinonimos_texto or None,
            termino.cuando or None,
            list(termino.trampas),
            termino.definicion,
            termino.fuente,
            termino.contraste,
            _json(
                [
                    {"negocio": d.negocio, "datamart": d.datamart, "resuelve": d.resuelve}
                    for d in termino.discrepancias
                ]
            ),
            _json(list(termino.notas)),
            _donde_json(termino),
            termino.consulta_ejemplo or None,
            list(termino.relacionados),
            termino.orden_efectivo,
        )
        for termino in sorted(dicc.glosario, key=lambda t: (t.orden_efectivo, t.id))
    ]


def _normalizada(columna: str, valor: object) -> object:
    """Un campo como se compara: el JSONB decodificado, los arrays como listas."""
    if columna in _COLUMNAS_JSON and isinstance(valor, str):
        return json.loads(valor)
    if isinstance(valor, tuple):
        return list(valor)
    return valor


def comparar_glosario(
    publicadas: Sequence[Sequence[object]], esperadas: Sequence[Sequence[object]]
) -> list[str]:
    """Qué difiere entre `_meta.glosario` y el árbol, campo a campo (R13).

    Una línea por término que falta, sobra o tiene un campo distinto. Vacía si
    lo publicado es lo del árbol.
    """
    def _por_id(filas: Sequence[Sequence[object]]) -> dict[str, dict[str, object]]:
        return {
            str(fila[0]): {
                col: _normalizada(col, val)
                for col, val in zip(COLUMNAS_GLOSARIO, fila, strict=True)
            }
            for fila in filas
        }

    pub = _por_id(publicadas)
    arbol = _por_id(esperadas)
    diferencias = [f"`{i}` esta en el arbol y no publicado" for i in arbol if i not in pub]
    diferencias += [f"`{i}` esta publicado y ya no esta en el arbol" for i in pub if i not in arbol]
    for id_termino, campos in arbol.items():
        if id_termino not in pub:
            continue
        distintos = [c for c in COLUMNAS_GLOSARIO if pub[id_termino][c] != campos[c]]
        if distintos:
            diferencias.append(f"`{id_termino}` difiere en {', '.join(distintos)}")
    return diferencias


#: Un parámetro `:nombre`. No casa con el `::tipo` de un cast ni con lo que va
#: entre comillas simples ('12:00').
_PARAMETRO = re.compile(r"'[^']*'|(?<![:\w]):([A-Za-z_][A-Za-z0-9_]*)")


def sustituir_parametros(sql: str) -> str:
    """Cada `:parametro` de una consulta de ejemplo, a `NULL` (R13).

    Es lo que permite pasarle un `EXPLAIN` sin inventar una obra: el plan no
    depende del valor y un `= NULL` es SQL válido.
    """
    return _PARAMETRO.sub(lambda m: m.group(0) if m.group(1) is None else "NULL", sql)
