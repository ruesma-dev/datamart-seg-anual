# harness/manifiesto.py
"""F-080 · Qué tests son del arnés y cuáles se dejan fuera de una campaña.

En un proyecto instalado, `tests/` mezcla los tests del proyecto con los ~70
ficheros de tests del propio arnés. Esos tests no ejecutan código del proyecto,
así que no pueden matar un mutante suyo, pero la campaña de mutación los corría
en la línea base, en el mapa y en cada juicio con la suite entera.

Quién es del arnés no se adivina por el nombre: lo dice el manifiesto que el
instalador escribe en `harness/ARNES_MANIFIESTO.json` (ruta → categoría y hash
normalizado de la versión instalada). Un fichero solo cuenta como test del
arnés si su ruta está en el manifiesto, su contenido es el de esa versión y no
importa el paquete de ningún fichero mutado. Todo lo demás corre como siempre:
el error posible es correr de más, nunca dejar fuera un test del proyecto.

Solo biblioteca estándar: lo importa el motor de mutación de cualquier proyecto.
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from harness.mapa_tests import cabe_en_orden

#: Dónde lo escribe el instalador, relativo a la raíz del proyecto (R3).
RUTA_MANIFIESTO = Path("harness/ARNES_MANIFIESTO.json")
#: Única versión de formato que este motor entiende (R14).
VERSION_MANIFIESTO = 1

#: Por qué una campaña no excluye nada (fila «Tests del arnés excluidos»).
MOTIVO_APAGADA = "apagada con `--con-tests-del-arnes`"
MOTIVO_SIN_MANIFIESTO = (
    "sin manifiesto (`harness/ARNES_MANIFIESTO.json`): instalación anterior a la "
    "versión que lo escribe"
)
MOTIVO_ILEGIBLE = "manifiesto ilegible: {error}"
MOTIVO_VERSION = "manifiesto con `version_manifiesto` desconocida ({version})"
MOTIVO_TOCA_EL_ARNES = (
    "la campaña muta el propio arnés (`{fichero}`): sus tests cuentan"
)
MOTIVO_NINGUNO = "ningún test del manifiesto está igual en el árbol"
MOTIVO_NO_CABE = (
    "las {n} exclusiones no caben en la orden de pytest: se corre la suite entera"
)

#: Por qué un fichero del manifiesto bajo `tests/` no se excluye (R9).
NO_EXCLUIDO_CONTENIDO = "contenido distinto del manifiesto"
NO_EXCLUIDO_IMPORTA = "importa `{modulo}` del alcance"
NO_EXCLUIDO_NO_ES_TEST = "no es un módulo de tests"
NO_EXCLUIDO_AUSENTE = "no está en el árbol"
NO_EXCLUIDO_ILEGIBLE = "no se puede analizar: {error}"

#: Patrones de nombre de un módulo de tests (los de pytest por defecto).
_PATRONES_DE_TEST = ("test_*.py", "*_test.py")


def hash_normalizado(datos: bytes) -> str:
    """SHA-256 en hexadecimal minúsculo de los bytes con cada `CRLF` como `LF` (R4).

    Un checkout en Windows sin `.gitattributes` deja el mismo test en CRLF: el
    final de línea no es contenido. Un `CR` suelto sí lo es y no se toca. El
    instalador (PowerShell) calcula exactamente lo mismo.
    """
    return hashlib.sha256(datos.replace(b"\r\n", b"\n")).hexdigest()


@dataclass(frozen=True)
class Manifiesto:
    """Lo que el instalador dice que puso: ruta → (categoría, sha256)."""

    version_arnes: str
    ficheros: dict[str, tuple[str, str]]


def leer_manifiesto(raiz: str | Path) -> Manifiesto | str:
    """El manifiesto de `raiz`, o el motivo de no tenerlo (R14).

    Sin fichero, ilegible o con una versión de formato que no se conoce: se
    devuelve el motivo y nadie adivina. Se lee con `utf-8-sig` por si alguien
    lo reescribe con BOM.
    """
    ruta = Path(raiz) / RUTA_MANIFIESTO
    if not ruta.is_file():
        return MOTIVO_SIN_MANIFIESTO
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        return MOTIVO_ILEGIBLE.format(error=error)
    if not isinstance(datos, dict):
        return MOTIVO_ILEGIBLE.format(error="no es un objeto JSON")
    version = datos.get("version_manifiesto")
    # `type(...) is int`: `True == 1` en Python, y un booleano no es una versión.
    if type(version) is not int or version != VERSION_MANIFIESTO:
        return MOTIVO_VERSION.format(version=repr(version))
    crudos = datos.get("ficheros")
    if not isinstance(crudos, dict):
        return MOTIVO_ILEGIBLE.format(error="`ficheros` no es un objeto")
    ficheros: dict[str, tuple[str, str]] = {}
    for ruta_fichero, entrada in crudos.items():
        if (
            not isinstance(entrada, dict)
            or not isinstance(entrada.get("categoria"), str)
            or not isinstance(entrada.get("sha256"), str)
        ):
            return MOTIVO_ILEGIBLE.format(error=f"entrada sin categoría o hash: {ruta_fichero}")
        ficheros[str(ruta_fichero).replace("\\", "/")] = (
            entrada["categoria"], entrada["sha256"].lower(),
        )
    return Manifiesto(version_arnes=str(datos.get("version_arnes", "desconocida")),
                      ficheros=ficheros)


def es_modulo_de_tests(ruta: str) -> bool:
    """¿`ruta` (relativa a la raíz) es un módulo de tests bajo `tests/`? (R7 a, R8)

    `conftest.py`, `__init__.py` y cualquier otro fichero no casan: no se
    excluyen nunca, porque sin ellos los tests del proyecto podrían no correr.
    """
    partes = PurePosixPath(ruta).parts
    if len(partes) < 2 or partes[0] != "tests":
        return False
    return any(fnmatchcase(partes[-1], patron) for patron in _PATRONES_DE_TEST)


def modulos_importados(fuente: str | bytes) -> set[str]:
    """Módulos de primer nivel que importa `fuente`, leídos por AST (R7 d).

    Por AST y no por texto: un docstring o un comentario que nombre el paquete
    no es una importación. Las relativas (`from . import x`) son del propio
    paquete de tests y no cuentan. Lanza `SyntaxError` si no se puede analizar.
    """
    modulos: set[str] = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name.split(".")[0] for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            modulos.add(nodo.module.split(".")[0])
    return modulos


def modulo_de_primer_nivel(fichero: str) -> str:
    """Primer segmento de la ruta: `facturas/domain/x.py` → `facturas`; `main.py` → `main`."""
    ruta = PurePosixPath(fichero)
    return ruta.parts[0] if len(ruta.parts) > 1 else ruta.stem


def toca_el_arnes(fichero: str, manifiesto: Manifiesto) -> bool:
    """¿Mutar `fichero` es mutar el arnés? (R11)

    Bajo un directorio `harness/` —de la raíz, o de la raíz de un ejecutor como
    `arnes-base/harness/` en el taller— o en el manifiesto. Ante la duda, sí:
    entonces los tests del arnés cuentan y no se excluye nada.
    """
    return "harness" in PurePosixPath(fichero).parts[:-1] or fichero in manifiesto.ficheros


def argumentos_ignore(excluidos: tuple[str, ...]) -> tuple[str, ...]:
    """`--ignore=<ruta>` por fichero (D6): pytest ni lo importa ni lo recoge."""
    return tuple(f"--ignore={ruta}" for ruta in excluidos)


@dataclass(frozen=True)
class Exclusion:
    """Qué tests del arnés deja fuera una campaña, y por qué los demás no."""

    #: Rutas relativas a la raíz, ordenadas. Vacío = no se excluye nada.
    excluidos: tuple[str, ...]
    #: Ficheros del manifiesto bajo `tests/` que corren igual, con su motivo (R9).
    no_excluidos: dict[str, str] = field(default_factory=dict)
    #: `None` = se excluye; si no, por qué la campaña no excluye nada.
    motivo: str | None = None
    version_arnes: str | None = None

    @property
    def apagada(self) -> bool:
        """¿La apagó `--con-tests-del-arnes`? El comando del informe lo repite."""
        return self.motivo == MOTIVO_APAGADA


def calcular_exclusion(
    raiz: str | Path, mutados: list[str], apagada: bool
) -> Exclusion:
    """Los tests del arnés que la campaña sobre `mutados` puede dejar fuera.

    En orden: apagada (R15) → sin manifiesto, ilegible o de otra versión (R14) →
    algún mutado es del arnés (R11) → fichero a fichero, R7 y R8 → tope de la
    orden (R16). Se calcula UNA vez por campaña, en el árbol principal (R17).
    """
    if apagada:
        return Exclusion(excluidos=(), motivo=MOTIVO_APAGADA)
    manifiesto = leer_manifiesto(raiz)
    if isinstance(manifiesto, str):
        return Exclusion(excluidos=(), motivo=manifiesto)
    version = manifiesto.version_arnes
    for fichero in sorted(mutados):
        if toca_el_arnes(fichero, manifiesto):
            return Exclusion(
                excluidos=(), motivo=MOTIVO_TOCA_EL_ARNES.format(fichero=fichero),
                version_arnes=version,
            )
    del_alcance = {modulo_de_primer_nivel(fichero) for fichero in mutados}
    excluidos: list[str] = []
    no_excluidos: dict[str, str] = {}
    for ruta, (_categoria, sha) in sorted(manifiesto.ficheros.items()):
        if not ruta.startswith("tests/") or not ruta.endswith(".py"):
            continue
        if not es_modulo_de_tests(ruta):
            no_excluidos[ruta] = NO_EXCLUIDO_NO_ES_TEST
            continue
        en_arbol = Path(raiz) / ruta
        if not en_arbol.is_file():
            no_excluidos[ruta] = NO_EXCLUIDO_AUSENTE
            continue
        try:
            datos = en_arbol.read_bytes()
        except OSError as error:
            # Permisos o un bloqueo: lo prudente es correrlo, no abortar la campaña.
            no_excluidos[ruta] = NO_EXCLUIDO_ILEGIBLE.format(error=error)
            continue
        if hash_normalizado(datos) != sha:
            no_excluidos[ruta] = NO_EXCLUIDO_CONTENIDO
            continue
        try:
            importados = modulos_importados(datos)
        except (SyntaxError, ValueError) as error:
            no_excluidos[ruta] = NO_EXCLUIDO_ILEGIBLE.format(error=error)
            continue
        cruzados = sorted(importados & del_alcance)
        if cruzados:
            no_excluidos[ruta] = NO_EXCLUIDO_IMPORTA.format(modulo=cruzados[0])
            continue
        excluidos.append(ruta)
    if not excluidos:
        return Exclusion(excluidos=(), no_excluidos=no_excluidos, motivo=MOTIVO_NINGUNO,
                         version_arnes=version)
    if not cabe_en_orden(argumentos_ignore(tuple(excluidos))):
        return Exclusion(
            excluidos=(), no_excluidos=no_excluidos,
            motivo=MOTIVO_NO_CABE.format(n=len(excluidos)), version_arnes=version,
        )
    return Exclusion(excluidos=tuple(excluidos), no_excluidos=no_excluidos,
                     version_arnes=version)
