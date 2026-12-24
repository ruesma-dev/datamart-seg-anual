# etl_sigrid/domain/diccionario.py
"""
El diccionario semántico del datamart: entidades y validación (F-006).

Qué es esto. El datamart tiene que **saber explicarse solo**: no basta con que
los datos estén, tienen que venir acompañados de su significado, su grano, sus
claves, sus relaciones, sus trampas y su régimen de refresco. Ese conocimiento
se escribe como YAML en `config/diccionario/`, se valida aquí y un paso del ETL
lo publica dentro de la propia base, en `_meta`. El servidor MCP lo lee por SQL
sin conocer este repositorio.

Por qué vive en el dominio. Todo lo de este módulo son **funciones puras sobre
estructuras de datos**: sin YAML, sin SQL, sin red, sin ficheros (R8). Quien lee
`config/diccionario/*.yaml` es infraestructura; aquí solo llegan entidades ya
construidas. Eso es lo que permite que la puerta de cobertura corra en cada
`bash harness/init.sh` sin un servidor delante, y que la mutación tenga dónde
morder.

El criterio que gobierna la severidad del validador: **una ficha que miente es
peor que una ficha que falta.** Una ficha que falta produce un «no lo sé»; una
ficha que miente produce un número plausible y falso, escrito con aplomo por un
agente que se creyó la descripción. Por eso `validar` es estricto con los
vocabularios y con las relaciones, y por eso devuelve TODOS los errores y no el
primero: con más de ochenta fichas, parar en el primer fallo obliga a ochenta
vueltas.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from etl_sigrid.domain.glosario import ESQUEMAS_FUERA_MCP, Termino, validar_glosario

# ---------------------------------------------------------------------------
# Vocabularios cerrados
# ---------------------------------------------------------------------------

#: Los DOCE esquemas del datamart. Eran nueve hasta F-057 (2026-09-18), que
#: añadió `personal` —recursos, partes de trabajo y horas por obra— como
#: esquema módulo propio para poder dar o quitar su acceso con un GRANT: es el
#: único que contiene datos personales curados (nombre, NIF y DNI). F-056
#: (2026-09-26) añadió el undécimo, `contabilidad`: el plan de cuentas como
#: árbol, el mayor y los saldos por cuenta y mes. F-097 (2026-09-28) añadió
#: el duodécimo, `descompuestos`: de qué se compone cada partida, por origen.
#: F-135 añadió `contabilidad_restringida` y F-037 (2026-10-13) los dos de la
#: cartera de cobros y pagos: `tesoreria` (la general) y `tesoreria_restringida`
#: (la completa, con los pagos de personal, vetada al rol general). F-138
#: (2026-10-14) añadió `compras_restringida`: las alarmas COMPLETAS de los
#: documentos, con las de recursos y partes de trabajo, vetada al rol general.
#: F-156 (2026-11-04) añadió `postventa` y `postventa_restringida` (los datos
#: personales de postventa: solo perfiles postventa y total). F-040
#: (2026-11-09) añadió `ventas` (clientes, facturas de venta, certificaciones y
#: cobro) y `ventas_restringida` (lo personal del cliente: solo perfil total).
#:
#: Ojo a la trampa de nombres: el esquema se llama `aux` pero su carpeta de SQL
#: es `sql/auxiliar/`.
#:
#: Esta tupla es lo que hace que las puertas MIREN un esquema: el validador del
#: diccionario exige entrada propia para cada uno (R4) y `check-declarados` los
#: recorre. Un esquema que no esté aquí se construye igual y no lo vigila nadie.
ESQUEMAS_DEL_DATAMART = (
    "_meta",
    "aux",
    "cierre",
    "compras",
    "compras_restringida",
    "contabilidad",
    "contabilidad_restringida",
    "descompuestos",
    "maestro",
    "mart",
    "personal",
    "postventa",
    "postventa_restringida",
    "raw",
    "retenciones",
    "stg",
    "tesoreria",
    "tesoreria_restringida",
    "ventas",
    "ventas_restringida",
)

#: Qué es el objeto para PostgreSQL.
TIPOS = ("tabla", "vista", "funcion")

#: Para qué sirve el objeto dentro del datamart. `origen` es la copia literal
#: de Sigrid, `preparacion` la capa intermedia, `consumo` lo que se pregunta y
#: `operacion` la instrumentación del propio ETL (`_meta`).
CAPAS = ("origen", "preparacion", "consumo", "operacion")

#: Régimen de refresco. `nocturno` = lo construye `run-all`; `manual` = lo
#: construye un comando propio y puede estar arbitrariamente desfasado;
#: `estatico` = no se reconstruye.
REFRESCOS = ("nocturno", "manual", "estatico")

#: Vocabulario CERRADO a propósito (R7): es exactamente lo que el MCP traduce a
#: «esta columna no se suma». Una palabra nueva aquí es un cambio de contrato.
AGREGACIONES = (
    "suma",
    "promedio",
    "no_sumable",
    "suma_solo_dentro_del_mes",
    "ultimo_valor",
    "clave_sustituta",
)

#: Una clave de JOIN citada dentro de un `porque`, escrita `` `(a, b, c)` ``.
#:
#: El texto de `porque` es lo que un agente copia para escribir el JOIN, asi que
#: las columnas que nombra son tan verificables como las de `de` y `a`. Se coló
#: dos veces al corregir el fan-out: `categoria` en una vista que ya la habia
#: colapsado en otra columna, y `ambito_id` en otra donde ni siquiera es una
#: dimension, sino un filtro constante del SQL.
_CLAVE_JOIN = re.compile(r"`\(([^)]*)\)`")

#: Vocabulario CERRADO de la cardinalidad de una relacion (R5).
#:
#: Cerrado por un incidente concreto: `cardinalidad: 1:1` escrito SIN COMILLAS
#: lo interpreta YAML como un numero sexagesimal y vale **61**. Ocho relaciones
#: se publicaron asi y no lo vio nadie, porque el campo era `str` y no se
#: contrastaba con nada. Es el mismo remedio que ya tenia `agregacion`.
CARDINALIDADES = ("1:1", "1:N", "N:1", "N:N")

#: Severidad de una regla dura del diccionario.
SEVERIDADES = ("bloqueante", "aviso")

#: F-147 (D2). QUÉ se sirve de una regla, que no es lo mismo que CUÁNTO importa
#: (`severidad`: las 27 de la v58 eran `bloqueante`, y por eso no discriminaba):
#:
#: * `resumen` (por defecto): `contexto_bbdd` sirve el `resumen`, que es una
#:   ORDEN que basta sola; `regla` + `motivo` son el detalle, que `mcp-bbdd`
#:   lleva a `describir_tabla` de cada objeto del `ambito` (su F-029).
#: * `entera`: se sirve entera siempre (`R-PERFILES`: trata justo de lo que el
#:   perfil NO ve, así que nunca le llegaría por `describir_tabla`).
#: * `fuera_mcp`: NO se publica en `_meta.diccionario_reglas` (D4). Sigue en el
#:   YAML y se valida igual: es guía del ETL, no de la IA (`R-SIGRID-CON`).
ENTREGAS = ("resumen", "entera", "fuera_mcp")

#: Límites del `resumen`, en caracteres, medidos sin los blancos de los extremos.
#:
#: El mínimo (40) es el mismo que se exige a `regla` desde F-006: menos no es
#: una orden, es un titular. El máximo es **250 y no los 300 de la spec (R2)**:
#: `mcp-bbdd` pidió al pactar el contrato (T1, petición A) que la BASE lo
#: garantice con `CHECK (char_length(btrim(resumen)) BETWEEN 1 AND 250)` en
#: `01_diccionario.sql`. Con 300 aquí, un resumen de 280 pasaría `init.sh` y
#: reventaría la publicación en Azure; el validador tiene que ser el primero en
#: decir que no, y con el mismo número (lo ata un test al DDL).
RESUMEN_MIN = 40
RESUMEN_MAX = 250

#: F-147 (D8). Preguntas por objeto que `contexto_bbdd` sirve para ENRUTAR: las
#: 2 PRIMERAS de `ejemplos_preguntas`. El recorte lo hace `mcp-bbdd` en su
#: F-029; aquí se ordenan (R15) y se miden con este número. Todas siguen
#: saliendo en `describir_tabla`. Es contrato: está en
#: `azure-apps/datamart_seg_anual.md`.
MAX_PREGUNTAS_ENRUTADO = 2

#: F-147 (R19). Cuánto puede quedar la medida por debajo del tope sin que la
#: puerta pida bajarlo. 1.000 ≈ cuatro resúmenes: bastante para no saltar por
#: una coma, poco para que se acumule holgura que alguien gaste en silencio.
HOLGURA_TRINQUETE = 1_000

#: Qué claves del bloque global VIAJAN a `_meta` y cuáles no, con su motivo.
#:
#: Existe porque es la **tercera vez** que información importante se queda sin
#: viajar: primero la regla de oro, escondida en un comentario YAML; luego el
#: aviso de frescura, en una cabecera; y ahora `convenciones` y
#: `ordenes_de_magnitud`, que el prototipo local servía y el MCP en cloud
#: perdía. Las tres se descubrieron por casualidad.
#:
#: Así que la decisión deja de ser implícita: **toda clave del bloque global
#: tiene que estar aquí**, publicada o excluida con su razón, y un test lo
#: comprueba. Si alguien añade una clave nueva y no decide, salta.
CONTEXTO_PUBLICADO = {
    # Entro el 2026-08-22, en la tercera decision sobre esta clave. Las dos
    # anteriores la dejaban fuera: la primera con una razon FALSA
    # (`motivo_no_consumo` la sustituye — no puede, es de objeto y esto son
    # columnas) y la segunda con una cierta pero incompleta (el gancho de
    # `mcp-bbdd` recibe TABLA, asi que publicarla no ocultaria nada todavia).
    #
    # Lo que faltaba: si no viaja, `mcp-bbdd` tiene que **cablear la lista** para
    # escribir su gancho de columna, y eso es una SEGUNDA COPIA de la semantica
    # de este repositorio — justo lo que F-006 nacio para terminar, y la misma
    # regla que rige `azure-apps`: se enlaza, no se duplica. Que el consumidor no
    # pueda usarla hoy no es motivo para no publicarla: es motivo para que la
    # tenga cuando la use.
    "ocultar": (
        "las columnas de instrumentacion que el MCP no debe ofrecer como si "
        "fueran de negocio (`_ingested_at`, `_source_tiemod`, `_built_at`). Sin "
        "esto, el consumidor tendria que cablear la lista y mantener una segunda "
        "copia de nuestra semantica"
    ),
    "convenciones": (
        "Moneda, IVA y formato de fecha. Sin esto el agente no puede "
        "interpretar ningun importe que devuelva."
    ),
    "ordenes_de_magnitud": (
        "Las cifras de referencia de la empresa. Son las que permiten detectar "
        "una respuesta absurda: existen para que no se repita el 38,9 M€ en una "
        "sola obra."
    ),
    "ejes": (
        "Los literales EXACTOS de `escenario`. El agente los va a poner en un "
        "WHERE, asi que inventarselos devuelve cero filas sin error."
    ),
    "esquemas": (
        "Que es cada esquema y para que sirve. Es lo que permite enrutar una "
        "pregunta antes de mirar objeto por objeto."
    ),
}

#: Lo que NO viaja, y por qué. Un hueco declarado no es un hueco olvidado.
CONTEXTO_NO_PUBLICADO = {
    "version": "va en `_meta.diccionario_publicacion.version`",
    "base": "el MCP ya esta conectado a esa base: decirselo no le aporta nada",
    "titulo": "rotulo del documento, sin uso para responder",

    "preguntas_aceptacion": (
        "la bateria con la que se prueba esta feature. Es instrumentacion "
        "nuestra, no contexto de negocio"
    ),
    "pendientes": "el trinquete de cobertura del propio diccionario, interno",
    "reglas": "ya viaja, en `_meta.diccionario_reglas`",
}


#: Las DOCE reglas duras que `00_global.yaml` tiene que declarar sí o sí (R9).
#:
#: No es una lista de buenas prácticas: cada una nace de una trampa concreta del
#: modelo y varias de un número falso real. Se escriben aquí, en el dominio, para
#: que quitar una del YAML deje `bash harness/init.sh` en rojo en vez de dejar al
#: agente sin esa defensa en silencio.
#:
#: Eran trece hasta F-147 (2026-10-22): las tres de `compras.fact_compras_linea`
#: (tipos de documento, clave y abonos) se fundieron en `R-COMPRAS-LINEA`, y
#: entra `R-PERFILES`, la que funde las cuatro de perfiles y se sirve entera.
CODIGOS_REGLAS_OBLIGATORIAS = (
    "R-SIGRID-CON",
    "R-CLAVE-SUSTITUTA",
    "R-COMPRAS-SIN-IVA",
    "R-COMPRAS-LINEA",
    "R-FAS-AMBIGUO",
    "R-FRESCURA",
    "R-IMPORTE-MES",
    "R-OBRA-ACTIVA",
    "R-PERFILES",
    "R-RETENCION-NO-JOIN-LINEAS",
    "R-UNIVERSO-OBRA",
    "R-VERSION-MASTER",
)

#: Claves obligatorias de cada entrada de `esquemas` en `00_global.yaml` (R4).
CLAVES_ESQUEMA = ("titulo", "para_que_sirve", "consumo_recomendado", "refresco")

#: F-147 (R16, D9). Tope del `para_que_sirve` de un esquema, en caracteres. El
#: bloque `esquemas` se sirve ENTERO en cada conversación (10.549 caracteres en
#: la v58, tres de cada cuatro del contexto global): es para ENRUTAR una
#: pregunta al esquema, y el detalle de cada objeto está en su ficha.
PARA_QUE_SIRVE_MAX = 350

#: Longitud mínima de cada texto de una ficha, en caracteres.
#:
#: No es burocracia: sin esto, `descripcion: x` y `motivo_no_consumo: x` pasan
#: la puerta. Se comprobó en la review que con fichas así el trinquete de
#: `pendientes` baja de 73 a 42 en verde, sin una línea de conocimiento, y que
#: `motivo_no_consumo: x` abre la puerta trasera que R3 existe para cerrar.
#:
#: Los números salen de lo que ya se exigía en el bloque global desde el
#: principio (`para_que_sirve >= 40`, `regla >= 40`, `motivo >= 30`): esto
#: extiende el mismo criterio a las fichas, que es donde está el volumen.
#: Medir caracteres no garantiza que el texto sea bueno; garantiza que alguien
#: se ha parado a escribirlo, que es todo lo que un test puede comprobar.
MINIMOS_TEXTO = {
    "descripcion": 40,
    "grano": 20,
    "motivo_no_consumo": 30,
    "significado": 15,
    "ejemplo_pregunta": 20,
}


def _corto(campo: str, valor: str | None, para_que: str) -> str | None:
    """Mensaje de error si el texto falta o no llega al mínimo (R2, R3, R6).

    Distingue los dos casos —falta, o está de relleno— porque se arreglan
    distinto y porque decirle a alguien «faltan 7 caracteres» sin más es la
    forma de que rellene con puntos suspensivos.
    """
    texto = (valor or "").strip()
    minimo = MINIMOS_TEXTO[campo]
    if not texto:
        return f"falta `{campo}`: {para_que}"
    if len(texto) < minimo:
        return (
            f"`{campo}` tiene {len(texto)} caracteres y el mínimo son {minimo}: "
            f"{texto!r} no explica {para_que}"
        )
    return None


def _lista(valores: Sequence[str]) -> str:
    """Vocabulario en el mensaje de error, siempre en el mismo orden."""
    return " | ".join(valores)


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Columna:
    """Una columna documentada.

    `significado` es de negocio, no técnico: «Importe imputado A ESE MES
    concreto, ya desacumulado», no «numeric(20,6) not null».
    """

    nombre: str
    significado: str
    unidad: str | None = None
    agregacion: str | None = None
    valores: tuple[str, ...] = ()
    nulo_significa: str | None = None


@dataclass(frozen=True, slots=True)
class Relacion:
    """Un camino de JOIN documentado, con el porqué de negocio.

    `a` se escribe siempre como `esquema.objeto.columna` y tiene que resolver
    contra el propio diccionario (R5). Una relación rota es peor que ninguna:
    el agente escribirá el JOIN igual.
    """

    de: str
    a: str
    cardinalidad: str
    porque: str


@dataclass(frozen=True, slots=True)
class Ficha:
    """Todo lo que hay que saber de un objeto publicado antes de consultarlo."""

    esquema: str
    objeto: str
    tipo: str
    capa: str
    consumo_recomendado: bool
    descripcion: str
    grano: str | None
    clave_negocio: tuple[str, ...]
    paso_etl: str | None
    refresco: str
    columnas: tuple[Columna, ...]
    relaciones: tuple[Relacion, ...]
    ejemplos_preguntas: tuple[str, ...]
    motivo_no_consumo: str | None = None
    #: F-108. Otras combinaciones de columnas que TAMBIEN identifican una fila
    #: (`maestro.obras.clave_obra`). Las comprueba `check-unicidad` contra la
    #: base, y una de UNA sola columna vale como lado 1 de una relacion.
    claves_alternativas: tuple[tuple[str, ...], ...] = ()
    #: DERIVADO por `derivar_avisos` (R12). No se escribe a mano en el YAML.
    avisos: tuple[str, ...] = ()

    @property
    def nombre(self) -> str:
        return f"{self.esquema}.{self.objeto}"

    @property
    def fichero(self) -> str:
        """Fichero del que sale la ficha, para poder nombrarlo en el error."""
        return f"{self.esquema}.yaml"


@dataclass(frozen=True, slots=True)
class Regla:
    """Una trampa del modelo, escrita como orden y con su porqué.

    `ambito` admite `esquema` o `esquema.objeto`. `motivo` lleva el incidente
    real cuando lo hubo: la regla que nace de un número falso concreto se
    respeta más que la que nace de una buena intención.
    """

    codigo: str
    titulo: str
    severidad: str
    ambito: tuple[str, ...]
    regla: str
    motivo: str
    orden: int = 0
    #: F-147. Al FINAL, y con valor por defecto, a propósito: quien construya
    #: una `Regla` por posición no ve sus argumentos corridos (mismo criterio que
    #: las columnas de `_meta.diccionario_reglas`). `resumen` es la orden que
    #: basta sola; `entrega`, una de `ENTREGAS`.
    resumen: str = ""
    entrega: str = "resumen"

    @property
    def publicable(self) -> bool:
        """¿Llega a `_meta.diccionario_reglas`? Todas menos las `fuera_mcp` (D4)."""
        return self.entrega != "fuera_mcp"


@dataclass(frozen=True, slots=True)
class Diccionario:
    """El diccionario completo: las fichas, las reglas y el bloque global."""

    version: str
    base: str
    fichas: tuple[Ficha, ...]
    reglas: tuple[Regla, ...]
    esquemas: Mapping[str, Mapping[str, object]]
    pendientes: tuple[str, ...]
    #: Lo que se sirve tal cual: convenciones, ejes, órdenes de magnitud,
    #: `ocultar` y la batería de preguntas de aceptación.
    global_raw: Mapping[str, object]
    #: F-054: el glosario de negocio (`glosario.yaml`). Al final y con defecto:
    #: un diccionario sin glosario sigue siendo válido.
    glosario: tuple[Termino, ...] = ()

    @property
    def por_nombre(self) -> dict[str, Ficha]:
        """Índice `esquema.objeto` -> ficha. La primera gana; los duplicados
        los denuncia `validar`."""
        indice: dict[str, Ficha] = {}
        for ficha in self.fichas:
            indice.setdefault(ficha.nombre, ficha)
        return indice


@dataclass(frozen=True, slots=True)
class ErrorValidacion:
    """Un fallo del diccionario, con lo necesario para arreglarlo sin buscar.

    `fichero` y `objeto` no son decoración: quien lee esto tiene que saber qué
    abrir. `regla` es el identificador EARS (`R3`, `R7`...), para poder rastrear
    el fallo hasta el requisito que lo exige.
    """

    fichero: str
    objeto: str | None
    regla: str
    detalle: str

    @property
    def clave_orden(self) -> tuple[str, str, str, str]:
        return (self.fichero, self.objeto or "", self.regla, self.detalle)


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------


def validar(
    dicc: Diccionario,
    pasos_nocturnos: Sequence[str],
    *,
    features: Mapping[str, str] | None = None,
) -> list[ErrorValidacion]:
    """Comprueba el diccionario entero y devuelve TODOS los errores.

    `pasos_nocturnos` se inyecta desde fuera —lo lee `main.build_pipeline_steps`
    real— para que la comprobación de frescura (R14) no dependa de una lista
    copiada a mano que se desincronizará el día que el pipeline cambie.

    La lista sale **ordenada** y por tanto es determinista: el mismo diccionario
    produce siempre el mismo informe, entren las fichas en el orden que entren.
    Un incidente que se repite tiene que producir el mismo texto.

    F-054: también valida el glosario contra las fichas y las reglas de este
    mismo diccionario. `features` (id -> estado) activa la caducidad de R5; la
    pasa la suite de tests, que lee `harness/features.json`.
    """
    errores: list[ErrorValidacion] = []

    errores.extend(_validar_esquemas(dicc))
    errores.extend(_validar_duplicados(dicc))

    indice = dicc.por_nombre
    for ficha in dicc.fichas:
        errores.extend(_validar_ficha(ficha, dicc, indice, pasos_nocturnos))

    errores.extend(_validar_reglas(dicc, indice))
    errores.extend(
        validar_glosario(
            dicc.glosario,
            fichas=indice,
            esquemas_mcp=frozenset(ESQUEMAS_DEL_DATAMART) - frozenset(ESQUEMAS_FUERA_MCP),
            reglas_publicables=frozenset(r.codigo for r in dicc.reglas if r.publicable),
            features=features,
        )
    )

    return sorted(errores, key=lambda e: e.clave_orden)


def _validar_esquemas(dicc: Diccionario) -> list[ErrorValidacion]:
    """R4: los esquemas de `ESQUEMAS_DEL_DATAMART` tienen entrada propia en `00_global.yaml`."""
    errores: list[ErrorValidacion] = []
    fichero = "00_global.yaml"

    for esquema in ESQUEMAS_DEL_DATAMART:
        entrada = dicc.esquemas.get(esquema)
        if entrada is None:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=None,
                    regla="R4",
                    detalle=(
                        f"el esquema `{esquema}` no tiene entrada en `esquemas`. "
                        f"El diccionario debe cubrir los diez: "
                        f"{_lista(ESQUEMAS_DEL_DATAMART)}"
                    ),
                )
            )
            continue
        errores.extend(_validar_entrada_esquema(esquema, entrada, fichero))

    for esquema in sorted(dicc.esquemas):
        if esquema not in ESQUEMAS_DEL_DATAMART:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=None,
                    regla="R4",
                    detalle=(
                        f"`esquemas` declara `{esquema}`, que no es uno de los diez "
                        f"esquemas del datamart: {_lista(ESQUEMAS_DEL_DATAMART)}"
                    ),
                )
            )
    return errores


def _validar_entrada_esquema(
    esquema: str, entrada: Mapping[str, object], fichero: str
) -> list[ErrorValidacion]:
    errores: list[ErrorValidacion] = []

    for clave in CLAVES_ESQUEMA:
        valor = entrada.get(clave)
        vacio = valor is None or (isinstance(valor, str) and not valor.strip())
        if vacio:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=None,
                    regla="R4",
                    detalle=f"el esquema `{esquema}` no declara `{clave}`",
                )
            )

    para_que_sirve = entrada.get("para_que_sirve")
    if isinstance(para_que_sirve, str) and len(para_que_sirve.strip()) > PARA_QUE_SIRVE_MAX:
        errores.append(
            ErrorValidacion(
                fichero=fichero,
                objeto=None,
                regla="R4",
                detalle=(
                    f"el `para_que_sirve` del esquema `{esquema}` tiene "
                    f"{len(para_que_sirve.strip())} caracteres y el tope es "
                    f"{PARA_QUE_SIRVE_MAX} (F-147): se sirve entero en cada "
                    f"conversación; lo que no sirva para enrutar va a las fichas"
                ),
            )
        )

    refresco = entrada.get("refresco")
    if isinstance(refresco, str) and refresco and refresco not in REFRESCOS:
        errores.append(
            ErrorValidacion(
                fichero=fichero,
                objeto=None,
                regla="R4",
                detalle=(
                    f"el esquema `{esquema}` declara `refresco` = '{refresco}', "
                    f"fuera del vocabulario: {_lista(REFRESCOS)}"
                ),
            )
        )

    consumo = entrada.get("consumo_recomendado")
    if consumo is not None and not isinstance(consumo, bool):
        errores.append(
            ErrorValidacion(
                fichero=fichero,
                objeto=None,
                regla="R4",
                detalle=(
                    f"el esquema `{esquema}` declara `consumo_recomendado` = "
                    f"{consumo!r}, que no es un booleano"
                ),
            )
        )
    return errores


def _validar_duplicados(dicc: Diccionario) -> list[ErrorValidacion]:
    """Dos fichas del mismo objeto: el MCP vería una sola, y a suertes."""
    vistos: set[str] = set()
    errores: list[ErrorValidacion] = []
    for ficha in dicc.fichas:
        if ficha.nombre in vistos:
            errores.append(
                ErrorValidacion(
                    fichero=ficha.fichero,
                    objeto=ficha.nombre,
                    regla="R2",
                    detalle=f"ficha duplicada: `{ficha.nombre}` aparece más de una vez",
                )
            )
        vistos.add(ficha.nombre)
    return errores


def _validar_ficha(
    ficha: Ficha,
    dicc: Diccionario,
    indice: Mapping[str, Ficha],
    pasos_nocturnos: Sequence[str],
) -> list[ErrorValidacion]:
    errores: list[ErrorValidacion] = []

    def error(regla: str, detalle: str) -> None:
        errores.append(
            ErrorValidacion(
                fichero=ficha.fichero,
                objeto=ficha.nombre,
                regla=regla,
                detalle=detalle,
            )
        )

    # --- R4: la ficha pertenece a uno de los diez esquemas ------------------
    if ficha.esquema not in ESQUEMAS_DEL_DATAMART:
        error(
            "R4",
            f"la ficha pertenece al esquema `{ficha.esquema}`, que no existe en el "
            f"datamart: {_lista(ESQUEMAS_DEL_DATAMART)}",
        )
    elif ficha.esquema not in dicc.esquemas:
        error(
            "R4",
            f"el esquema `{ficha.esquema}` no tiene entrada en `esquemas` de "
            f"00_global.yaml",
        )

    # --- R2: vocabularios ---------------------------------------------------
    if ficha.tipo not in TIPOS:
        error(
            "R2",
            f"`tipo` = '{ficha.tipo}' no está en el vocabulario: {_lista(TIPOS)}",
        )
    if ficha.capa not in CAPAS:
        error(
            "R2",
            f"`capa` = '{ficha.capa}' no está en el vocabulario: {_lista(CAPAS)}",
        )
    if ficha.refresco not in REFRESCOS:
        error(
            "R2",
            f"`refresco` = '{ficha.refresco}' no está en el vocabulario: "
            f"{_lista(REFRESCOS)}",
        )
    if not isinstance(ficha.consumo_recomendado, bool):
        error("R2", "`consumo_recomendado` tiene que ser un booleano")

    # --- R2: texto de negocio obligatorio -----------------------------------
    error_texto = _corto(
        "descripcion", ficha.descripcion, "qué es el objeto, en lenguaje de negocio"
    )
    if error_texto:
        error("R2", error_texto)

    es_relacion = ficha.tipo in ("tabla", "vista")
    if es_relacion:
        error_texto = _corto("grano", ficha.grano, "qué es UNA fila de este objeto")
        if error_texto:
            error("R2", error_texto)
    if es_relacion and not ficha.clave_negocio and ficha.consumo_recomendado:
        error(
            "R2",
            "falta `clave_negocio`: qué columnas identifican una fila. Se admite "
            "declararla VACÍA cuando el objeto no tiene clave de verdad —una "
            "vista que no deduplica, por ejemplo— pero solo fuera de la "
            "superficie de consumo: inventarse una clave es peor que no tenerla, "
            "y quien consulta un objeto recomendado necesita saber qué "
            "identifica una fila",
        )

    # --- R3: la puerta trasera cerrada --------------------------------------
    if not ficha.consumo_recomendado:
        error_texto = _corto(
            "motivo_no_consumo",
            ficha.motivo_no_consumo,
            "por qué este objeto NO se recomienda para consulta. Sin esta "
            "exigencia, bajar el booleano sería la forma silenciosa de esquivar "
            "la puerta de cobertura de columnas",
        )
        if error_texto:
            error("R3", error_texto)

    # --- R6, R26: la superficie de consumo se describe entera ---------------
    # Las funciones quedan exentas de `columnas` aunque estén recomendadas:
    # una función no tiene columnas que describir.
    if ficha.consumo_recomendado and ficha.tipo != "funcion" and not ficha.columnas:
        error(
            "R6",
            "un objeto con `consumo_recomendado: true` tiene que documentar sus "
            "`columnas`: es la superficie que el agente va a consultar",
        )
    for ejemplo in ficha.ejemplos_preguntas:
        if len(ejemplo.strip()) < MINIMOS_TEXTO["ejemplo_pregunta"]:
            error(
                "R40",
                f"la entrada de `ejemplos_preguntas` {ejemplo!r} no llega a "
                f"{MINIMOS_TEXTO['ejemplo_pregunta']} caracteres: no es una "
                f"pregunta de negocio, es un hueco relleno",
            )

    if ficha.consumo_recomendado and not ficha.ejemplos_preguntas:
        error(
            "R40",
            "un objeto con `consumo_recomendado: true` tiene que traer al menos "
            "una entrada en `ejemplos_preguntas`: es lo que permite enrutar de la "
            "pregunta al objeto",
        )

    # --- R12: los avisos se derivan, no se escriben -------------------------
    if ficha.avisos:
        error(
            "R12",
            "`avisos` no se escribe a mano: lo deriva el validador desde el "
            "`ambito` de las reglas de 00_global.yaml. Borra la clave de la ficha",
        )

    errores.extend(_validar_columnas(ficha))
    errores.extend(_validar_clave_negocio(ficha))
    errores.extend(_validar_claves_alternativas(ficha))
    errores.extend(_validar_relaciones(ficha, indice, dicc.pendientes))
    errores.extend(_validar_frescura(ficha, pasos_nocturnos))

    return errores


def _validar_columnas(ficha: Ficha) -> list[ErrorValidacion]:
    """R6 (significado obligatorio) y R7 (vocabulario de `agregacion`)."""
    errores: list[ErrorValidacion] = []
    vistas: set[str] = set()

    for columna in ficha.columnas:
        def error(regla: str, detalle: str) -> None:
            errores.append(
                ErrorValidacion(
                    fichero=ficha.fichero,
                    objeto=ficha.nombre,
                    regla=regla,
                    detalle=detalle,
                )
            )

        if not (columna.nombre or "").strip():
            error("R6", "hay una columna sin nombre")
        elif columna.nombre in vistas:
            error("R6", f"columna duplicada: `{columna.nombre}`")
        vistas.add(columna.nombre)

        error_texto = _corto(
            "significado",
            columna.significado,
            f"qué es la columna `{columna.nombre}`, en lenguaje de negocio",
        )
        if error_texto:
            error("R6", f"columna `{columna.nombre}`: {error_texto}")

        if columna.agregacion is not None and columna.agregacion not in AGREGACIONES:
            error(
                "R7",
                f"la columna `{columna.nombre}` declara `agregacion` = "
                f"'{columna.agregacion}', fuera del vocabulario cerrado: "
                f"{_lista(AGREGACIONES)}",
            )
    return errores


def _validar_clave_negocio(ficha: Ficha) -> list[ErrorValidacion]:
    """La clave de negocio nombra columnas de la propia ficha (design §3.4).

    Solo se comprueba cuando la ficha documenta columnas: las de `raw` van a
    nivel de objeto (DA-2) y ahí no hay nada contra lo que contrastar.
    """
    if not ficha.columnas:
        return []
    nombres = {c.nombre for c in ficha.columnas}
    return [
        ErrorValidacion(
            fichero=ficha.fichero,
            objeto=ficha.nombre,
            regla="R2",
            detalle=(
                f"`clave_negocio` nombra la columna `{col}`, que no está "
                f"documentada en la propia ficha"
            ),
        )
        for col in ficha.clave_negocio
        if col not in nombres
    ]


def _validar_claves_alternativas(ficha: Ficha) -> list[ErrorValidacion]:
    """F-108: cada clave alternativa es una clave de verdad de la propia ficha.

    Una clave alternativa es una promesa de unicidad: el validador de relaciones
    la acepta como lado 1 y `check-unicidad` la comprueba contra la base. Por eso
    se exige lo mismo que a `clave_negocio` —nombrar columnas documentadas— y
    ademas que diga algo nuevo: repetir la clave de negocio u otra alternativa
    solo duplicaria la consulta.
    """
    if not ficha.claves_alternativas:
        return []

    errores: list[ErrorValidacion] = []

    def error(detalle: str) -> None:
        errores.append(
            ErrorValidacion(
                fichero=ficha.fichero,
                objeto=ficha.nombre,
                regla="R2",
                detalle=f"`claves_alternativas`: {detalle}",
            )
        )

    if ficha.tipo == "funcion":
        error("una funcion no tiene filas, asi que no tiene claves que declarar")
        return errores
    if not ficha.columnas:
        error(
            "la ficha no documenta columnas, y una clave alternativa tiene que "
            "nombrar columnas documentadas"
        )
        return errores

    nombres = {c.nombre for c in ficha.columnas}
    negocio = frozenset(ficha.clave_negocio)
    vistas: list[frozenset[str]] = []
    for clave in ficha.claves_alternativas:
        if not clave:
            error("hay una clave vacia: cada clave nombra al menos una columna")
            continue
        for col in clave:
            if col not in nombres:
                error(
                    f"nombra la columna `{col}`, que no esta documentada en la "
                    f"propia ficha"
                )
        conjunto = frozenset(clave)
        if len(conjunto) != len(clave):
            error(f"la clave {list(clave)} repite la columna")
        elif conjunto == negocio:
            error(
                f"la clave {list(clave)} es la `clave_negocio`: ya se comprueba "
                f"como tal"
            )
        elif conjunto in vistas:
            error(f"la clave {list(clave)} repite otra clave alternativa de la ficha")
        vistas.append(conjunto)
    return errores


def _validar_relaciones(
    ficha: Ficha, indice: Mapping[str, Ficha], pendientes: Sequence[str]
) -> list[ErrorValidacion]:
    """R5: toda relación resuelve contra el diccionario, en los dos extremos."""
    errores: list[ErrorValidacion] = []
    propias = {c.nombre for c in ficha.columnas}

    for relacion in ficha.relaciones:
        def error(detalle: str) -> None:
            errores.append(
                ErrorValidacion(
                    fichero=ficha.fichero,
                    objeto=ficha.nombre,
                    regla="R5",
                    detalle=detalle,
                )
            )

        errores.extend(_validar_clave_de_join(ficha, relacion, propias))

        if relacion.cardinalidad not in CARDINALIDADES:
            error(
                f"la relación hacia `{relacion.a}` declara `cardinalidad` = "
                f"'{relacion.cardinalidad}', fuera del vocabulario: "
                f"{_lista(CARDINALIDADES)}. Si querías `1:1`, escríbelo ENTRE "
                f"COMILLAS: YAML lee `1:1` sin comillas como el número 61"
            )

        if propias and relacion.de not in propias:
            error(
                f"la relación hacia `{relacion.a}` sale de `{relacion.de}`, que no "
                f"es una columna documentada de esta ficha"
            )

        partes = relacion.a.split(".")
        if len(partes) != 3:
            error(
                f"el destino `{relacion.a}` no tiene la forma "
                f"`esquema.objeto.columna`"
            )
            continue

        esquema, objeto, columna = partes
        destino = indice.get(f"{esquema}.{objeto}")
        if destino is None:
            # Mientras su bloque no esté escrito, el objeto está declarado en
            # `pendientes` y la relación se tolera: es lo que permite escribir
            # ya el camino de JOIN más valioso del datamart sin esperar a que
            # estén las ochenta fichas. La comprobación no se salta, se aplaza:
            # en cuanto el destino tenga ficha, la columna se verifica, y al
            # cerrar F-006 `pendientes` está vacía y esto vuelve a ser estricto.
            if f"{esquema}.{objeto}" not in pendientes:
                error(
                    f"el destino `{relacion.a}` apunta a `{esquema}.{objeto}`, que "
                    f"no tiene ficha en el diccionario ni está declarado en "
                    f"`pendientes`"
                )
            continue

        if destino.columnas and columna not in {c.nombre for c in destino.columnas}:
            error(
                f"el destino `{relacion.a}` apunta a la columna `{columna}`, que no "
                f"está documentada en `{destino.nombre}`"
            )
            continue

        errores.extend(_validar_cardinalidad(ficha, relacion, destino, columna))
    return errores


def _es_unica_por(ficha: Ficha, columna: str) -> bool | None:
    """¿Una fila de `ficha` queda identificada por esa columna sola?

    Devuelve `None` cuando no se puede saber —la ficha no declara clave de
    negocio ni columnas, como las de `raw`—, para poder aplazar el juicio en vez
    de inventárselo.

    Tres formas de ser única: ser ELLA SOLA la clave de negocio, estar marcada
    `agregacion: clave_sustituta`, o ser ELLA SOLA una clave alternativa
    declarada (F-108). Lo segundo hace falta porque las claves
    sustitutas se dejan fuera de `clave_negocio` a propósito (cambian en cada
    build) y aun así identifican la fila dentro de un mismo build: es lo que
    hace legítima la relación `1:1` entre una tabla de hecho y su vista
    aligerada. Lo tercero es `maestro.obras.clave_obra`: única sin ser la clave
    de negocio, y vigilada por `check-unicidad` como la de negocio. Una columna
    que solo forma parte de una alternativa COMPUESTA no es única por sí sola.
    """
    if not ficha.clave_negocio and not ficha.columnas:
        return None
    if tuple(ficha.clave_negocio) == (columna,):
        return True
    for candidata in ficha.columnas:
        if candidata.nombre == columna and candidata.agregacion == "clave_sustituta":
            return True
    if (columna,) in ficha.claves_alternativas:
        return True
    return False


def _validar_clave_de_join(
    ficha: Ficha, relacion: Relacion, propias: set[str]
) -> list[ErrorValidacion]:
    """Las columnas que el `porque` cita como clave de JOIN tienen que existir.

    Solo se juzgan las fichas que documentan columnas: las de `raw` van a nivel
    de objeto (DA-2) y ahi no hay nada contra lo que contrastar.

    Si hace falta nombrar la clave del OTRO extremo, se escribe cualificada
    (`otra_vista.columna`) y este patron no la reclama: lo que no vale es citar
    a secas una columna que quien lee la ficha no va a encontrar en ella.
    """
    if not propias:
        return []

    errores: list[ErrorValidacion] = []
    for coincidencia in _CLAVE_JOIN.finditer(relacion.porque or ""):
        citadas = [c.strip() for c in coincidencia.group(1).split(",") if c.strip()]
        ajenas = [c for c in citadas if "." not in c and c not in propias]
        if ajenas:
            errores.append(
                ErrorValidacion(
                    fichero=ficha.fichero,
                    objeto=ficha.nombre,
                    regla="R5",
                    detalle=(
                        f"la relación hacia `{relacion.a}` cita como clave de JOIN "
                        f"{ajenas}, que no son columnas de `{ficha.nombre}`. Quien "
                        f"copie esa clave escribirá un JOIN por una columna que "
                        f"esta ficha no tiene"
                    ),
                )
            )
    return errores


def _sus_claves(ficha: Ficha) -> str:
    """Las claves de un extremo, para el mensaje de un lado 1 rechazado (F-108)."""
    texto = f"su clave es {list(ficha.clave_negocio)}"
    if ficha.claves_alternativas:
        texto += f"; claves alternativas: {[list(c) for c in ficha.claves_alternativas]}"
    return texto


def _validar_cardinalidad(
    ficha: Ficha, relacion: Relacion, destino: Ficha, columna: str
) -> list[ErrorValidacion]:
    """Un lado `1` de la cardinalidad promete unicidad. Aquí se comprueba.

    Por qué esto merece un test y no una revisión a mano: seis relaciones se
    publicaron diciendo `N:1` sobre `obra_id` cuando el destino tiene muchas
    filas por obra. Un agente que se fía escribe el JOIN sin agregar antes y
    **duplica importes en silencio** — el mismo error que
    `R-RETENCION-NO-JOIN-LINEAS` existe para castigar, cometido dentro del
    propio diccionario.

    No hace falta auditar nada: el diccionario ya declara la clave de negocio de
    cada objeto, así que la unicidad es DERIVABLE. Cuando el extremo todavía no
    tiene ficha —está en `pendientes`— el juicio se aplaza, igual que el resto de
    comprobaciones de relación.

    **EL LÍMITE DE ESTA DERIVACIÓN, y no es teórico (F-042).** Lo que se deriva
    es la clave **declarada**, no la clave **cierta**. Durante ocho días este
    detector dio por única a `mart.fact_seguimiento_mensual` por
    (`obra_id`, `partida_id`, `anio_mes`, `escenario`) mientras esa combinación
    se repetía en **8.778 casos** en la base: la declaración era falsa y el
    detector no tenía forma de saberlo, porque eso no está en el texto, está en
    los datos. Una clave corta no solo miente sobre el grano: **desarma esta
    comprobación**, que es lo que la convierte en un defecto que se propaga.

    Por eso este detector es necesario y no suficiente, y su complemento
    obligatorio es `python main.py check-unicidad`, que ejecuta la clave
    declarada contra la base. Un objeto del que aquí se derive un lado `1` y que
    `check-unicidad` no llegue a comprobar deja esta validación apoyada en una
    afirmación que nadie ha contrastado; lo vigila
    `tests/test_f006_relaciones.py`.
    """
    if relacion.cardinalidad not in CARDINALIDADES:
        return []

    izquierda, derecha = relacion.cardinalidad.split(":")
    problemas: list[tuple[str, str]] = []

    if izquierda == "1" and _es_unica_por(ficha, relacion.de) is False:
        problemas.append(
            (
                f"`{ficha.nombre}` tiene varias filas por `{relacion.de}` "
                f"({_sus_claves(ficha)})",
                "izquierdo",
            )
        )
    if derecha == "1" and _es_unica_por(destino, columna) is False:
        problemas.append(
            (
                f"`{destino.nombre}` tiene varias filas por `{columna}` "
                f"({_sus_claves(destino)})",
                "derecho",
            )
        )

    if not problemas:
        return []

    detalle = "; ".join(p for p, _ in problemas)
    return [
        ErrorValidacion(
            fichero=ficha.fichero,
            objeto=ficha.nombre,
            regla="R5",
            detalle=(
                f"la relación hacia `{relacion.a}` declara "
                f"`{relacion.cardinalidad}` y eso promete una unicidad que no "
                f"existe: {detalle}. El JOIN produciría fan-out y duplicaría "
                f"importes. La cardinalidad cierta es `N:N`, y conviene decir en "
                f"`porque` por qué clave hay que agregar antes de unir"
            ),
        )
    ]


def _validar_frescura(
    ficha: Ficha, pasos_nocturnos: Sequence[str]
) -> list[ErrorValidacion]:
    """R13 (`refresco` y `paso_etl` declarados) y R14 (y que no mientan).

    R14 es la defensa contra la respuesta de hace semanas dada con aplomo:
    `cierre`, `compras`, `maestro` y `retenciones` no están en el pipeline
    nocturno y se construyen a mano. Aquí no hay ninguna lista de esos cuatro
    esquemas escrita a mano: se comprueba contra `pasos_nocturnos`, que sale de
    `main.build_pipeline_steps`. El día que uno de ellos entre en `run-all`, el
    veredicto cambia solo.

    La comprobación es **en los dos sentidos**. Declararse `nocturno` sin correr
    de noche promete una frescura que no existe; declararse `manual` corriendo de
    noche hace que el agente cite una fecha de build que no hacía falta citar y
    desconfíe de un dato bueno. Las dos son mentiras sobre lo mismo.
    """
    errores: list[ErrorValidacion] = []

    def error(regla: str, detalle: str) -> None:
        errores.append(
            ErrorValidacion(
                fichero=ficha.fichero,
                objeto=ficha.nombre,
                regla=regla,
                detalle=detalle,
            )
        )

    if ficha.refresco == "estatico":
        return errores

    paso = (ficha.paso_etl or "").strip()
    if not paso:
        error(
            "R13",
            "falta `paso_etl`: el nombre del paso tal y como aparece en la "
            "columna `paso` de `_meta.v_frescura`. Solo `refresco: estatico` "
            "está exento",
        )
        return errores

    corre_de_noche = paso in pasos_nocturnos
    if ficha.refresco == "nocturno" and not corre_de_noche:
        error(
            "R14",
            f"declara `refresco: nocturno` pero su paso `{paso}` no forma parte "
            f"del pipeline de `run-all` ({_lista(tuple(pasos_nocturnos))}): se "
            f"construye a mano y puede estar arbitrariamente desfasado",
        )
    elif ficha.refresco == "manual" and corre_de_noche:
        error(
            "R14",
            f"declara `refresco: manual` pero su paso `{paso}` SÍ forma parte del "
            f"pipeline de `run-all`: el dato se refresca cada noche",
        )
    return errores


def _validar_reglas(
    dicc: Diccionario, indice: Mapping[str, Ficha]
) -> list[ErrorValidacion]:
    """R9 (las doce, completas y bien formadas) y R11 (ámbitos resolubles)."""
    errores: list[ErrorValidacion] = []
    fichero = "00_global.yaml"

    declaradas = [r.codigo for r in dicc.reglas]
    for codigo in CODIGOS_REGLAS_OBLIGATORIAS:
        if codigo not in declaradas:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=codigo,
                    regla="R9",
                    detalle=(
                        f"falta la regla obligatoria `{codigo}` en el bloque "
                        f"`reglas`. Sin ella el agente pierde esa defensa y nadie "
                        f"se entera"
                    ),
                )
            )

    vistos: set[str] = set()
    for regla in dicc.reglas:
        if regla.codigo in vistos:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=regla.codigo,
                    regla="R9",
                    detalle=f"regla duplicada: `{regla.codigo}` aparece más de una vez",
                )
            )
        vistos.add(regla.codigo)

    for regla in dicc.reglas:
        # `codigo` se liga en la firma a propósito: una función anidada que
        # capturase `regla` del bucle es un fallo clásico en cuanto alguien
        # difiera la llamada, y ruff lo marca (B023).
        def error(codigo_ears: str, detalle: str, codigo: str = regla.codigo) -> None:
            errores.append(
                ErrorValidacion(
                    fichero=fichero,
                    objeto=codigo,
                    regla=codigo_ears,
                    detalle=detalle,
                )
            )

        if regla.severidad not in SEVERIDADES:
            error(
                "R9",
                f"la regla `{regla.codigo}` declara `severidad` = "
                f"'{regla.severidad}', fuera del vocabulario: {_lista(SEVERIDADES)}",
            )
        for campo in ("titulo", "regla", "motivo"):
            if not (getattr(regla, campo) or "").strip():
                error("R9", f"la regla `{regla.codigo}` no declara `{campo}`")
        errores_resumen = _error_resumen(regla)
        if errores_resumen:
            error("R2", errores_resumen)
        if regla.entrega not in ENTREGAS:
            error(
                "R3",
                f"la regla `{regla.codigo}` declara `entrega` = '{regla.entrega}', "
                f"fuera del vocabulario: {_lista(ENTREGAS)}",
            )
        if not regla.ambito:
            error(
                "R9",
                f"la regla `{regla.codigo}` no declara `ambito`: una regla que no "
                f"se adjunta a ningún objeto no protege nada",
            )

        for destino in regla.ambito:
            if "." in destino:
                if destino not in indice and destino not in dicc.pendientes:
                    error(
                        "R11",
                        f"la regla `{regla.codigo}` declara en su `ambito` el objeto "
                        f"`{destino}`, que no tiene ficha en el diccionario ni está "
                        f"declarado en `pendientes`. Una regla que apunta a la nada "
                        f"no protege nada",
                    )
            elif destino not in ESQUEMAS_DEL_DATAMART:
                error(
                    "R11",
                    f"la regla `{regla.codigo}` declara en su `ambito` el esquema "
                    f"`{destino}`, que no existe en el datamart: "
                    f"{_lista(ESQUEMAS_DEL_DATAMART)}",
                )
    return errores


def _error_resumen(regla: Regla) -> str | None:
    """F-147 R2: el `resumen` existe y cabe entre `RESUMEN_MIN` y `RESUMEN_MAX`.

    Vale también para las `fuera_mcp`: no publicarla no la exime de poder
    resumirse, y el día que vuelva al MCP no tiene que llegar sin él. Se mide
    sin los blancos de los extremos, como el `CHECK` de la base.
    """
    texto = (regla.resumen or "").strip()
    if not texto:
        return (
            f"la regla `{regla.codigo}` no declara `resumen`: la orden corta que "
            f"`contexto_bbdd` sirve en lugar de `regla` + `motivo`"
        )
    if not RESUMEN_MIN <= len(texto) <= RESUMEN_MAX:
        return (
            f"el `resumen` de `{regla.codigo}` tiene {len(texto)} caracteres y "
            f"tiene que estar entre {RESUMEN_MIN} y {RESUMEN_MAX}: una orden que "
            f"baste sola, no un titular ni la regla entera"
        )
    return None


# ---------------------------------------------------------------------------
# R12 · Derivación de avisos
# ---------------------------------------------------------------------------


def alcanza(regla: Regla, ficha: Ficha) -> bool:
    """¿El ámbito de la regla incluye a esta ficha?

    Un ámbito sin punto es un esquema entero; con punto, un objeto concreto.
    """
    return ficha.esquema in regla.ambito or ficha.nombre in regla.ambito


def derivar_avisos(dicc: Diccionario) -> Diccionario:
    """Adjunta a cada ficha los códigos de las reglas cuyo ámbito la incluye (R12).

    Existe para que un agente que solo consulte la ficha de un objeto vea sus
    trampas **sin haber leído el bloque global**, que es lo que va a pasar en la
    práctica: el MCP sirve `describir_tabla` mucho más a menudo que el contexto
    entero.

    La derivación es automática a propósito: el autor de la ficha no tiene que
    acordarse de nada, y por eso `validar` rechaza un `avisos` escrito a mano.
    Devuelve un diccionario NUEVO —las entidades son inmutables— y es idempotente:
    aplicarla dos veces da exactamente lo mismo, porque reemplaza la lista en vez
    de acumularla.
    """
    fichas = tuple(
        replace(
            ficha,
            avisos=tuple(
                sorted({r.codigo for r in dicc.reglas if alcanza(r, ficha)})
            ),
        )
        for ficha in dicc.fichas
    )
    return replace(dicc, fichas=fichas)


# ---------------------------------------------------------------------------
# F-147 · El presupuesto de lo que `contexto_bbdd` sirve entero
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PresupuestoContexto:
    """Caracteres que `contexto_bbdd` de `mcp-bbdd` sirve ENTEROS, por parte.

    No incluye los rótulos y epígrafes de `mcp-bbdd`: son suyos y constantes, y
    copiarlos aquí sería una segunda copia de su código. El tope de la puerta se
    fija sobre esta misma medida, así que compara igual con igual.
    """

    reglas: int
    enrutado: int
    bloques: int

    @property
    def total(self) -> int:
        return self.reglas + self.enrutado + self.bloques


def presupuesto_contexto(
    dicc: Diccionario, bloques: Sequence[str]
) -> PresupuestoContexto:
    """Lo que `contexto_bbdd` servirá ENTERO, medido desde el diccionario (R17).

    * Reglas publicables: `codigo + titulo + resumen`, más `regla + motivo` de
      las `entera`. Las `fuera_mcp` no se publican y no cuentan.
    * Enrutado: por ficha recomendada, `esquema.objeto` y sus
      `MAX_PREGUNTAS_ENRUTADO` primeras preguntas.
    * Bloques: el `texto` de cada fila de `_meta.diccionario_contexto`. Llegan
      ya hechos porque el dominio no importa infraestructura; quien llama pasa
      los de `filas_contexto`, la misma función que publica (R20: un bloque
      nuevo cuenta sin tocar esta función).
    """
    reglas = sum(
        len(r.codigo) + len(r.titulo) + len(r.resumen.strip())
        + (len(r.regla) + len(r.motivo) if r.entrega == "entera" else 0)
        for r in dicc.reglas
        if r.publicable
    )
    enrutado = sum(
        len(f.nombre)
        + sum(len(p) for p in f.ejemplos_preguntas[:MAX_PREGUNTAS_ENRUTADO])
        for f in dicc.fichas
        if f.consumo_recomendado and f.ejemplos_preguntas
    )
    return PresupuestoContexto(
        reglas=reglas, enrutado=enrutado, bloques=sum(len(t) for t in bloques)
    )


def veredicto_presupuesto(medida: PresupuestoContexto, tope: int) -> str | None:
    """`None` si la medida cabe en el tope sin holgura de más; si no, el porqué.

    Falla en los dos sentidos (R18, R19): por encima del tope, diciendo cuánto
    sobra y de qué parte; y con más de `HOLGURA_TRINQUETE` por debajo, pidiendo
    bajarlo a la medida, para que el sitio que se libera no lo gaste nadie en
    silencio.
    """
    desglose = (
        f"reglas {medida.reglas}, enrutado {medida.enrutado}, "
        f"bloques {medida.bloques}"
    )
    if medida.total > tope:
        return (
            f"`contexto_bbdd` serviría {medida.total} caracteres y el tope es "
            f"{tope}: sobran {medida.total - tope} ({desglose}). Acorta lo que "
            f"creció o, si el crecimiento está decidido, sube el tope con su "
            f"motivo al lado"
        )
    if tope - medida.total > HOLGURA_TRINQUETE:
        return (
            f"`contexto_bbdd` sirve {medida.total} caracteres y el tope es "
            f"{tope}: baja el tope a {medida.total} ({desglose}). Trinquete: el "
            f"sitio que se libera no se deja para que lo gaste otro"
        )
    return None


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------


def formatear_errores(errores: Sequence[ErrorValidacion]) -> str:
    """Informe legible: fichero, ficha y regla en cada línea.

    Quien lo lea tiene que saber **qué abrir y qué corregir** sin volver a
    buscar. Por eso no se agrupa por regla: se agrupa por fichero, que es lo
    que se edita.
    """
    if not errores:
        return "Diccionario: OK. Ninguna ficha incumple el formato."

    lineas = [
        f"Diccionario: KO. {len(errores)} problema(s) de formato:",
    ]
    fichero_actual: str | None = None
    for error in sorted(errores, key=lambda e: e.clave_orden):
        if error.fichero != fichero_actual:
            fichero_actual = error.fichero
            lineas.append(f"  {fichero_actual}")
        donde = error.objeto or "(global)"
        lineas.append(f"    · [{error.regla}] {donde}: {error.detalle}")
    return "\n".join(lineas)
