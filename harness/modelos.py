# harness/modelos.py
"""Modelo de cada rol del arnés: el de serie y el que configura cada proyecto.

Los agentes de `.claude/agents/` son `arnes_puro`: un `actualizar` del arnés
los pisa, también su línea `model:`. Por eso el modelo que quiere un proyecto
no se edita en el agente, sino en `harness/modelos.local.json`
(`estado_del_proyecto`, el instalador nunca lo toca):

    {"$doc": "por qué", "modelos": {"spec-author": "claude-opus-5-5"}}

Solo los roles que cambian; el resto sigue con `MODELOS_DE_SERIE`. Siempre el ID
completo, nunca un alias: un alias cambia de modelo sin avisar. Los modelos
válidos son los que tienen precio en `harness/consumo.json` y en
`harness/consumo.local.json` (una sola lista: quien añade un ID le da precio).

    python -m harness.modelos --comprobar   # 0 coinciden, 1 no, 2 inválida, 3 N/A
    python -m harness.modelos --aplicar     # escribe la línea `model:` de cada agente
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from harness.consumo import PreciosInvalidos, cargar_precios

RUTA_LOCAL = Path("harness/modelos.local.json")
CARPETA_AGENTES = Path(".claude/agents")

#: Rol → ID completo de su modelo de serie (F-086, humano 2026-12-12).
MODELOS_DE_SERIE: dict[str, str] = {
    "leader": "claude-opus-5-5",
    "spec-author": "claude-fable-5-2",
    "implementer": "claude-opus-5-5",
    "reviewer": "claude-opus-5-5",
    "qa-e2e": "claude-opus-5-5",
}

#: Alias de Claude Code → el ID que se sugiere en su lugar (None: no hay uno).
ALIAS: dict[str, str | None] = {
    "inherit": None,
    "opus": "claude-opus-5-5",
    "sonnet": "claude-sonnet-5-5",
    "haiku": "claude-haiku-5-5",
    "fable": "claude-fable-5-2",
    "best": None,
    "opusplan": None,
    "default": None,
}

CLAVES_LOCALES = ("$doc", "modelos")
_NOMBRE_LOCAL = RUTA_LOCAL.as_posix()
_COMO_ANADIR = ("para añadir uno, dale precio en harness/consumo.local.json "
                "(misma forma que harness/consumo.json)")


class ConfigInvalida(ValueError):
    """La configuración de modelos o un agente no permiten saber qué modelo toca."""


def modelos_validos(raiz: Path) -> tuple[str, ...]:
    """IDs con precio en `consumo.json` (+ `consumo.local.json`); sin él, los de serie."""
    try:
        precios = cargar_precios(Path(raiz))
    except PreciosInvalidos as error:
        raise ConfigInvalida(f"no se puede saber qué modelos son válidos: {error}") from None
    if precios is None:
        return tuple(sorted(set(MODELOS_DE_SERIE.values())))
    return tuple(sorted(precios.modelos))


def agentes_existentes(raiz: Path) -> list[str]:
    """Roles con fichero en `.claude/agents/`, por orden alfabético."""
    carpeta = Path(raiz) / CARPETA_AGENTES
    return sorted(p.stem for p in carpeta.glob("*.md")) if carpeta.is_dir() else []


def _leer_local(raiz: Path) -> dict[str, str]:
    ruta = Path(raiz) / RUTA_LOCAL
    if not ruta.is_file():
        return {}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except OSError as error:
        motivo = error.strerror or type(error).__name__
        raise ConfigInvalida(f"{_NOMBRE_LOCAL} no se puede leer ({motivo})") from None
    except ValueError as error:
        raise ConfigInvalida(f"{_NOMBRE_LOCAL} no es JSON válido ({error})") from None
    if not isinstance(datos, dict):
        raise ConfigInvalida(f"{_NOMBRE_LOCAL}: la raíz debe ser un objeto")
    for clave in datos:
        if clave not in CLAVES_LOCALES:
            raise ConfigInvalida(
                f"{_NOMBRE_LOCAL}: clave desconocida «{clave}» "
                f"(solo valen {', '.join(CLAVES_LOCALES)})")
    elegidos = datos.get("modelos", {})
    if not isinstance(elegidos, dict):
        raise ConfigInvalida(f"{_NOMBRE_LOCAL}: modelos debe ser un objeto rol → ID de modelo")
    for rol, modelo in elegidos.items():
        if not isinstance(modelo, str):
            raise ConfigInvalida(f"{_NOMBRE_LOCAL}: modelos.{rol} debe ser un texto (el ID del modelo)")
    return dict(elegidos)


def _validar_modelo(rol: str, modelo: str, validos: tuple[str, ...]) -> None:
    lista = ", ".join(validos)
    alias = modelo.strip().lower()
    if alias in ALIAS:
        sugerido = ALIAS[alias]
        pista = (f"p. ej. {sugerido}" if sugerido is not None else f"válidos: {lista}")
        raise ConfigInvalida(
            f"{_NOMBRE_LOCAL}: modelos.{rol} = «{modelo}» es un alias: hace falta el "
            f"ID completo ({pista})")
    if modelo not in validos:
        raise ConfigInvalida(
            f"{_NOMBRE_LOCAL}: modelos.{rol} = «{modelo}» no es un modelo válido "
            f"(válidos: {lista}); {_COMO_ANADIR}")


def cargar_config(raiz: Path) -> dict[str, str]:
    """Rol → modelo configurado: los de serie con agente, y el fichero local encima.

    Lanza `ConfigInvalida` con el fichero y la clave culpable si el local no vale.
    """
    raiz = Path(raiz)
    existentes = agentes_existentes(raiz)
    config = {rol: modelo for rol, modelo in MODELOS_DE_SERIE.items() if rol in existentes}
    locales = _leer_local(raiz)
    if not locales:
        return config
    validos = modelos_validos(raiz)
    for rol, modelo in locales.items():
        if rol not in existentes:
            raise ConfigInvalida(
                f"{_NOMBRE_LOCAL}: modelos.{rol}: no existe "
                f"{CARPETA_AGENTES.as_posix()}/{rol}.md "
                f"(agentes: {', '.join(existentes) or 'ninguno'})")
        _validar_modelo(rol, modelo, validos)
        config[rol] = modelo
    return config


# --- Frontmatter -------------------------------------------------------------------

_PREFIJO_MODEL = "model:"


def _sin_fin(linea: str) -> tuple[str, str]:
    """(contenido, fin de línea) de una línea de `splitlines(keepends=True)`."""
    contenido = linea.rstrip("\r\n")
    return contenido, linea[len(contenido):]


def _linea_model(lineas: list[str]) -> int | None:
    """Índice de la primera línea `model:` del frontmatter; None si no hay ninguna.

    El frontmatter es el bloque entre la primera línea del fichero, si es `---`,
    y la siguiente línea `---`. Sin cierre no hay frontmatter.
    """
    contenidos = [_sin_fin(linea)[0] for linea in lineas]
    if not contenidos or contenidos[0].strip() != "---":
        return None
    cierre = next((i for i in range(1, len(contenidos)) if contenidos[i].strip() == "---"), None)
    if cierre is None:
        return None
    return next((i for i in range(1, cierre) if _es_clave_model(contenidos[i])), None)


def _es_clave_model(contenido: str) -> bool:
    """La línea es la clave YAML `model`: `model:` solo o seguido de espacio o tabulador.

    `model:x` no lo es (YAML no lo lee como clave): leerla daría un verde falso.
    """
    if not contenido.startswith(_PREFIJO_MODEL):
        return False
    resto = contenido[len(_PREFIJO_MODEL):]
    return resto == "" or resto[0] in " \t"


def leer_modelo(texto: str) -> str | None:
    """Valor de la línea `model:` del frontmatter; None si no hay frontmatter o línea."""
    lineas = texto.splitlines(keepends=True)
    indice = _linea_model(lineas)
    if indice is None:
        return None
    return _sin_fin(lineas[indice])[0][len(_PREFIJO_MODEL):].strip()


def reescribir_modelo(texto: str, modelo: str) -> str:
    """El texto con `modelo` en la línea `model:` del frontmatter y nada más cambiado."""
    lineas = texto.splitlines(keepends=True)
    indice = _linea_model(lineas)
    if indice is None:
        raise ConfigInvalida("sin frontmatter o sin línea `model:` en él")
    contenido, fin = _sin_fin(lineas[indice])
    valor = contenido[len(_PREFIJO_MODEL):]
    # Sin separador tras los dos puntos (`model:` vacío) se pone uno: `model:<id>` no es YAML válido.
    antes = valor[:len(valor) - len(valor.lstrip())] or " "
    despues = valor[len(valor.rstrip()):] if valor.strip() else ""
    lineas[indice] = f"{_PREFIJO_MODEL}{antes}{modelo}{despues}{fin}"
    return "".join(lineas)


# --- Comprobar y aplicar -------------------------------------------------------------


def _ruta_agente(raiz: Path, rol: str) -> Path:
    return Path(raiz) / CARPETA_AGENTES / f"{rol}.md"


def _leer_agente(raiz: Path, rol: str) -> str:
    with open(_ruta_agente(raiz, rol), encoding="utf-8", newline="") as fichero:
        return fichero.read()


def _plan(raiz: Path) -> list[tuple[str, str | None, str, str]]:
    """(rol, actual, esperado, texto nuevo) de cada agente configurado, validado entero."""
    plan = []
    for rol, esperado in cargar_config(raiz).items():
        texto = _leer_agente(raiz, rol)
        actual = leer_modelo(texto)
        if actual is None:
            raise ConfigInvalida(
                f"{CARPETA_AGENTES.as_posix()}/{rol}.md: sin frontmatter o sin línea "
                "`model:` en él")
        nuevo = texto if actual == esperado else reescribir_modelo(texto, esperado)
        plan.append((rol, actual, esperado, nuevo))
    return plan


def desajustes(raiz: Path) -> list[tuple[str, str | None, str]]:
    """(rol, modelo del frontmatter, modelo configurado) de cada agente que no coincide."""
    return [(rol, actual, esperado) for rol, actual, esperado, _ in _plan(raiz)
            if actual != esperado]


def aplicar(raiz: Path) -> list[tuple[str, str | None, str]]:
    """Escribe el modelo configurado en cada agente; devuelve los que cambian.

    Valida la configuración y calcula todos los textos antes de escribir el
    primero: si algo falla, no se escribe ningún fichero.
    """
    cambios = []
    plan = _plan(raiz)
    for rol, actual, esperado, nuevo in plan:
        if actual == esperado:
            continue
        with open(_ruta_agente(raiz, rol), "w", encoding="utf-8", newline="") as fichero:
            fichero.write(nuevo)
        cambios.append((rol, actual, esperado))
    return cambios


# --- CLI -------------------------------------------------------------------------------

ORDEN_APLICAR = "python -m harness.modelos --aplicar"
MOTIVO_PROBABLE = ("motivo probable: el frontmatter no es el configurado "
                   "(p. ej., un `actualizar` del arnés restaura los de serie)")


def main(argv: list[str] | None = None) -> int:
    """0 coinciden o aplicado, 1 desajuste (`--comprobar`), 2 inválida, 3 N/A."""
    parser = argparse.ArgumentParser(
        prog="python -m harness.modelos",
        description="Modelo de cada rol del arnés (harness/modelos.local.json).")
    orden = parser.add_mutually_exclusive_group(required=True)
    orden.add_argument("--aplicar", action="store_true",
                       help="escribe el modelo configurado en la línea model: de cada agente")
    orden.add_argument("--comprobar", action="store_true",
                       help="sale con 1 si algún agente no lleva el modelo configurado")
    parser.add_argument("--raiz", default=".", help="raíz del proyecto (por defecto, la actual)")
    argumentos = parser.parse_args(argv)
    raiz = Path(argumentos.raiz)

    if not (raiz / CARPETA_AGENTES).is_dir():
        print(f"N/A: no hay {CARPETA_AGENTES.as_posix()}/")
        return 3
    try:
        if argumentos.aplicar:
            cambios = aplicar(raiz)
        else:
            cambios = desajustes(raiz)
    except ConfigInvalida as error:
        print(f"configuración inválida: {error}")
        return 2
    if argumentos.aplicar:
        if not cambios:
            print("modelos por rol: sin cambios")
        for rol, actual, esperado in cambios:
            print(f"{rol}: {actual} -> {esperado}")
        return 0
    if not cambios:
        print("modelos por rol: coinciden con la configuración")
        return 0
    for rol, actual, esperado in cambios:
        print(f"{rol}: frontmatter {actual}, configuración {esperado}")
    print(MOTIVO_PROBABLE)
    print(f"arreglo: {ORDEN_APLICAR}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
