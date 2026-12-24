# etl_sigrid/domain/glosario.py
"""
El glosario de negocio del datamart: entidades y validación (F-054).

Qué es esto. El diccionario de F-006 dice lo que es cada OBJETO; el glosario
dice lo que significa cada PALABRA de Ruesma («incurrido», «ABC», «valorada»,
«previsión»...) y dónde vive en el datamart. Las definiciones son de Control de
Costes (`docs/referencia/09_glosario_terminos_ruesma.md`) y no se reescriben: lo
que el dato hoy no sigue se dice AL LADO, en `discrepancias`, y lo que hay que
saber para usar el dato, en `notas`. La IA lee las dos cosas y avisa.

Se valida lo validable (R3-R9): que cada término diga lo mínimo, que su
`contraste` case con lo que lleva al lado, que una discrepancia atada a una
feature caduque con ella, que cada `donde` apunte a un objeto, una columna y un
valor que existen y que el MCP lee, que dos términos no compartan un nombre sin
citarse, que la consulta de ejemplo cite objetos fichados y que nada publicado
cite una regla no publicada, un correo o un teléfono. La prosa, no: es de
Negocio.

Mismas reglas que `diccionario.py`: funciones puras, sin YAML ni ficheros. Las
fichas llegan como mapa `esquema.objeto -> Ficha`. `diccionario.py` importa
este módulo al cargarse (`validar` llama aquí), así que este solo lo importa de
forma diferida: los tipos, bajo `TYPE_CHECKING`, y `ErrorValidacion`, dentro de
`_error`, para no crear un import circular.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - solo para anotaciones
    from etl_sigrid.domain.diccionario import ErrorValidacion, Ficha

#: El fichero del glosario dentro de `config/diccionario/`. Vive aquí y no en el
#: cargador porque los errores de validación lo nombran.
FICHERO_GLOSARIO = "glosario.yaml"

#: Qué hace HOY el datamart frente a la definición de Negocio (R4).
CONTRASTES = ("coincide", "con_nota", "difiere", "sin_dato")

#: De quién es la definición: de Control de Costes, o aún pendiente de que la
#: valide (D8: «analítica frente a contabilidad», que propuso el humano).
DEFINICIONES = ("negocio", "pendiente_negocio")

#: El `resuelve` de una discrepancia que vuelve a Control de Costes. No caduca.
RESUELVE_NEGOCIO = "NEGOCIO"

#: Los esquemas que ningún perfil del MCP lee. Es `DEFAULT_TOTAL_VETOED_SCHEMAS`
#: de `config/settings.py` (F-136: «total no incluye raw, siempre fuera»); el
#: dominio no importa la configuración y un test vigila que no diverjan.
ESQUEMAS_FUERA_MCP = ("raw",)

_FEATURE = re.compile(r"F-\d{3}")

#: Un código de regla, el mismo patrón que barre F-149.
_CODIGO_DE_REGLA = re.compile(r"\bR-[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*")

_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

#: Un teléfono español: nueve cifras que empiezan por 6, 7, 8 o 9, juntas o en
#: grupos de tres, con o sin `+34`. Las cifras de negocio («3.000 m²»,
#: «239,24 M€», «0719.CDQA12») no casan: llevan punto o coma, o no son nueve.
_TELEFONO = re.compile(r"(?<![\w.,])(?:\+34[\s-]?)?[6789]\d{2}(?:[\s-]?\d{3}){2}(?![\w.,]\d)")

#: Un objeto citado en una consulta: `FROM` o `JOIN` seguidos de `esquema.objeto`.
_OBJETO_CITADO = re.compile(
    r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE
)


# ---------------------------------------------------------------------------
# Entidades
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Ubicacion:
    """Dónde vive un término: un objeto fichado y, si hace falta, sus columnas y
    los valores de una columna (`tipo_master = 'ABC'`)."""

    objeto: str
    columnas: tuple[str, ...] = ()
    #: `((columna, (valor, ...)), ...)`: tupla y no dict para que sea inmutable.
    valores: tuple[tuple[str, tuple[str, ...]], ...] = ()


@dataclass(frozen=True, slots=True)
class Discrepancia:
    """Lo que dice Negocio, lo que hace el datamart y quién lo resuelve."""

    negocio: str
    datamart: str
    #: `F-NNN` (la feature que lo arregla; caduca con ella, R5) o `NEGOCIO`.
    resuelve: str


@dataclass(frozen=True, slots=True)
class Termino:
    """Un concepto del glosario."""

    id: str
    #: El número del PDF de Control de Costes (1-41); `None` si no es suyo.
    numero: int | None
    termino: str
    nombres: tuple[str, ...]
    significado: str
    definicion: str
    contraste: str
    fuente: str
    sinonimos_texto: str | None = None
    cuando: str | None = None
    trampas: tuple[str, ...] = ()
    discrepancias: tuple[Discrepancia, ...] = ()
    notas: tuple[str, ...] = ()
    donde: tuple[Ubicacion, ...] = ()
    consulta_ejemplo: str | None = None
    relacionados: tuple[str, ...] = ()
    orden: int | None = None

    @property
    def orden_efectivo(self) -> int:
        """`orden` si lo declara; si no, su `numero` (R12). Sin ninguno de los
        dos, al final: `validar_glosario` lo denuncia."""
        if self.orden is not None:
            return self.orden
        return self.numero if self.numero is not None else 10**6

    def textos(self) -> list[str]:
        """Todo el texto del término que se publica (R9)."""
        textos = [
            self.termino,
            *self.nombres,
            self.significado,
            self.sinonimos_texto or "",
            self.cuando or "",
            *self.trampas,
            *self.notas,
            self.consulta_ejemplo or "",
        ]
        for discrepancia in self.discrepancias:
            textos.extend((discrepancia.negocio, discrepancia.datamart))
        return [t for t in textos if t]


# ---------------------------------------------------------------------------
# Utilidades puras
# ---------------------------------------------------------------------------


def normalizar_nombre(texto: str) -> str:
    """Minúsculas, sin acentos y con los espacios colapsados (R7)."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_acentos = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " ".join(sin_acentos.lower().split())


def objetos_citados(sql: str) -> list[str]:
    """`esquema.objeto` tras cada `FROM` o `JOIN` de la consulta, en minúsculas."""
    return [f"{e.lower()}.{o.lower()}" for e, o in _OBJETO_CITADO.findall(sql)]


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------


def validar_glosario(
    terminos: Sequence[Termino],
    *,
    fichas: Mapping[str, Ficha],
    esquemas_mcp: Collection[str],
    reglas_publicables: Collection[str],
    features: Mapping[str, str] | None = None,
) -> list[ErrorValidacion]:
    """Comprueba el glosario entero y devuelve TODOS los errores.

    `features` (id -> estado de `harness/features.json`) es opcional porque el
    contenedor de la nocturna no lleva `harness/`: la caducidad de R5 la aplica
    la suite de tests, que es la puerta. Sin `features`, R5 no se comprueba.
    """
    errores: list[ErrorValidacion] = []
    ids = {t.id for t in terminos}
    for termino in terminos:
        errores.extend(_validar_minimos(termino))
        errores.extend(_validar_contraste(termino))
        errores.extend(_validar_caducidad(termino, features))
        errores.extend(_validar_donde(termino, fichas, esquemas_mcp))
        errores.extend(_validar_consulta(termino, fichas))
        errores.extend(_validar_textos(termino, reglas_publicables))
        errores.extend(
            _error(termino, "R7", f"`relacionados` cita `{otro}`, que no es un termino del glosario")
            for otro in termino.relacionados
            if otro not in ids
        )
    errores.extend(_validar_numeros(terminos))
    errores.extend(_validar_nombres_compartidos(terminos))
    return errores


def _error(termino: Termino | None, regla: str, detalle: str) -> ErrorValidacion:
    from etl_sigrid.domain.diccionario import ErrorValidacion

    return ErrorValidacion(
        fichero=FICHERO_GLOSARIO,
        objeto=termino.id if termino is not None else None,
        regla=f"F-054 {regla}",
        detalle=detalle,
    )


def _vacio(valor: str | None) -> bool:
    return not (valor or "").strip()


def _validar_minimos(termino: Termino) -> list[ErrorValidacion]:
    """R3: lo mínimo de un término y sus vocabularios."""
    errores = [
        _error(termino, "R3", f"falta `{campo}`")
        for campo in ("termino", "significado", "fuente", "definicion", "contraste")
        if _vacio(getattr(termino, campo))
    ]
    if not any(n.strip() for n in termino.nombres):
        errores.append(_error(termino, "R3", "falta `nombres`: sin ellos no se le encuentra"))
    if not _vacio(termino.definicion) and termino.definicion not in DEFINICIONES:
        errores.append(
            _error(
                termino,
                "R3",
                f"`definicion: {termino.definicion}` no existe: {', '.join(DEFINICIONES)}",
            )
        )
    if not _vacio(termino.contraste) and termino.contraste not in CONTRASTES:
        errores.append(
            _error(
                termino,
                "R3",
                f"`contraste: {termino.contraste}` no existe: {', '.join(CONTRASTES)}",
            )
        )
    if termino.numero is None and termino.orden is None:
        errores.append(
            _error(termino, "R3", "un termino sin `numero` necesita `orden` para publicarse")
        )
    return errores


def _validar_numeros(terminos: Sequence[Termino]) -> list[ErrorValidacion]:
    """R3: un número del PDF es de un solo término."""
    vistos: dict[int, str] = {}
    errores: list[ErrorValidacion] = []
    for termino in terminos:
        if termino.numero is None:
            continue
        if termino.numero in vistos:
            errores.append(
                _error(
                    termino,
                    "R3",
                    f"el `numero` {termino.numero} ya es de `{vistos[termino.numero]}`",
                )
            )
        else:
            vistos[termino.numero] = termino.id
    return errores


def _validar_contraste(termino: Termino) -> list[ErrorValidacion]:
    """R4: el contraste casa con lo que lleva al lado."""
    errores: list[ErrorValidacion] = []
    notas = [n for n in termino.notas if n.strip()]
    contraste = termino.contraste

    if contraste == "difiere" and not termino.discrepancias:
        errores.append(
            _error(termino, "R4", "`difiere` exige al menos una discrepancia: di en que difiere")
        )
    if contraste == "con_nota":
        if not notas:
            errores.append(_error(termino, "R4", "`con_nota` exige al menos una nota"))
        if termino.discrepancias:
            errores.append(
                _error(
                    termino,
                    "R4",
                    "`con_nota` no lleva discrepancias: si el dato no sigue la definicion, es `difiere`",
                )
            )
    if contraste == "coincide" and (notas or termino.discrepancias):
        errores.append(
            _error(
                termino,
                "R4",
                "`coincide` no lleva notas ni discrepancias: si hay algo que saber, es `con_nota`",
            )
        )
    if contraste == "sin_dato" and termino.donde:
        errores.append(
            _error(termino, "R4", "`sin_dato` no lleva `donde`: el dato no esta en el datamart")
        )

    for posicion, discrepancia in enumerate(termino.discrepancias, start=1):
        for campo in ("negocio", "datamart"):
            if _vacio(getattr(discrepancia, campo)):
                errores.append(
                    _error(termino, "R4", f"la discrepancia {posicion} no dice `{campo}`")
                )
        resuelve = discrepancia.resuelve
        if resuelve != RESUELVE_NEGOCIO and not _FEATURE.fullmatch(resuelve or ""):
            errores.append(
                _error(
                    termino,
                    "R4",
                    f"la discrepancia {posicion} tiene `resuelve: {resuelve}`: es `F-NNN` o "
                    f"`{RESUELVE_NEGOCIO}`",
                )
            )
    return errores


def _validar_caducidad(
    termino: Termino, features: Mapping[str, str] | None
) -> list[ErrorValidacion]:
    """R5: una discrepancia atada a una feature caduca cuando la feature cierra."""
    if features is None:
        return []
    errores: list[ErrorValidacion] = []
    for discrepancia in termino.discrepancias:
        feature = discrepancia.resuelve
        if not _FEATURE.fullmatch(feature or ""):
            continue
        if feature not in features:
            errores.append(
                _error(
                    termino,
                    "R5",
                    f"`resuelve: {feature}` no existe en `harness/features.json`",
                )
            )
        elif features[feature] == "done":
            errores.append(
                _error(
                    termino,
                    "R5",
                    f"`{feature}` ya esta `done`: revisa el contraste del termino contra el "
                    f"dato de hoy y quita o reescribe esta discrepancia",
                )
            )
    return errores


def _validar_donde(
    termino: Termino, fichas: Mapping[str, Ficha], esquemas_mcp: Collection[str]
) -> list[ErrorValidacion]:
    """R6: cada `donde` apunta a lo que existe y el MCP puede leer."""
    errores: list[ErrorValidacion] = []
    if termino.contraste != "sin_dato" and not termino.donde:
        errores.append(
            _error(termino, "R6", "falta `donde`: salvo `sin_dato`, todo termino dice donde vive")
        )
    for ubicacion in termino.donde:
        objeto = ubicacion.objeto
        esquema = objeto.split(".", 1)[0] if "." in objeto else ""
        if not esquema:
            errores.append(
                _error(termino, "R6", f"`{objeto}` no es `esquema.objeto`")
            )
            continue
        if esquema in ESQUEMAS_FUERA_MCP or esquema not in esquemas_mcp:
            errores.append(
                _error(
                    termino,
                    "R6",
                    f"`{objeto}` es de `{esquema}`, que ningun perfil del MCP lee",
                )
            )
            continue
        ficha = fichas.get(objeto)
        if ficha is None:
            errores.append(_error(termino, "R6", f"`{objeto}` no tiene ficha en el diccionario"))
            continue
        columnas = {c.nombre: c for c in ficha.columnas}
        for columna in ubicacion.columnas:
            if columna not in columnas:
                errores.append(
                    _error(termino, "R6", f"`{objeto}` no tiene la columna `{columna}`")
                )
        for columna, valores in ubicacion.valores:
            if columna not in columnas:
                errores.append(
                    _error(
                        termino,
                        "R6",
                        f"`valores` de `{objeto}` cita la columna `{columna}`, que no tiene",
                    )
                )
                continue
            declarados = set(columnas[columna].valores)
            for valor in valores:
                if valor not in declarados:
                    errores.append(
                        _error(
                            termino,
                            "R6",
                            f"`{objeto}.{columna}` no declara el valor `{valor}` en su ficha",
                        )
                    )
    return errores


def _validar_consulta(termino: Termino, fichas: Mapping[str, Ficha]) -> list[ErrorValidacion]:
    """R8: la consulta de ejemplo cita objetos fichados."""
    if not termino.consulta_ejemplo:
        return []
    return [
        _error(termino, "R8", f"la `consulta_ejemplo` cita `{objeto}`, que no tiene ficha")
        for objeto in dict.fromkeys(objetos_citados(termino.consulta_ejemplo))
        if objeto not in fichas
    ]


def _validar_textos(
    termino: Termino, reglas_publicables: Collection[str]
) -> list[ErrorValidacion]:
    """R9: nada publicado cita una regla no publicada, un correo o un teléfono."""
    errores: list[ErrorValidacion] = []
    citadas: dict[str, None] = {}
    for texto in termino.textos():
        for codigo in _CODIGO_DE_REGLA.findall(texto):
            if codigo not in reglas_publicables:
                citadas[codigo] = None
        if _CORREO.search(texto):
            errores.append(_error(termino, "R9", "un texto publicado contiene un correo"))
        if _TELEFONO.search(texto):
            errores.append(_error(termino, "R9", "un texto publicado contiene un telefono"))
    errores.extend(
        _error(
            termino,
            "R9",
            f"cita `{codigo}`, que el MCP no puede leer (no existe o es `fuera_mcp`)",
        )
        for codigo in citadas
    )
    return errores


def _validar_nombres_compartidos(terminos: Sequence[Termino]) -> list[ErrorValidacion]:
    """R7: un nombre de dos términos obliga a que se citen mutuamente."""
    por_nombre: dict[str, list[Termino]] = {}
    for termino in terminos:
        nombres = {normalizar_nombre(n) for n in (termino.termino, *termino.nombres) if n.strip()}
        for nombre in nombres:
            por_nombre.setdefault(nombre, []).append(termino)

    errores: list[ErrorValidacion] = []
    for nombre, duenos in sorted(por_nombre.items()):
        for posicion, uno in enumerate(duenos):
            for otro in duenos[posicion + 1 :]:
                if otro.id in uno.relacionados and uno.id in otro.relacionados:
                    continue
                errores.append(
                    _error(
                        uno,
                        "R7",
                        f"el nombre «{nombre}» es tambien de `{otro.id}`: los dos terminos "
                        f"tienen que citarse en `relacionados`",
                    )
                )
    return errores
