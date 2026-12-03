# etl_sigrid/infrastructure/diccionario/conocimiento_sigrid.py
"""
Generador de `azure-apps/sigrid_conocimiento/datamart_*.yaml` (F-173).

`azure-apps/sigrid_conocimiento/` es la fuente única, compartida entre
proyectos, de las reglas medidas de Sigrid (su README fija el formato). Los
ficheros `datamart_*.yaml` son de este repositorio y se GENERAN desde
`config/sigrid_conocimiento/<area>.yaml`, como `BACKLOG.md` se genera de
`harness/features.json`: nunca se editan allí a mano.

Una regla con `desde_diccionario: true` toma su texto de la regla del mismo
código de `config/diccionario/00_global.yaml`, su única fuente. Hoy es solo
`R-SIGRID-CON`, cuyas listas de los puntos 3 y 4 se comprueban contra
`derivacion_sql` antes de publicarlas: el generador se niega a escribir una
lista que nuestro SQL ya no sostiene.

El diccionario NO lee de aquí ni de azure-apps: la imagen del job no lleva
azure-apps.
"""

from __future__ import annotations

import re
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path

import yaml

from etl_sigrid.domain import planif
from etl_sigrid.infrastructure.diccionario import derivacion_sql
from etl_sigrid.infrastructure.diccionario.cargador_yaml import cargar_diccionario

RAIZ = Path(__file__).resolve().parents[3]
DIR_FUENTE = RAIZ / "config" / "sigrid_conocimiento"
DIR_DICCIONARIO = RAIZ / "config" / "diccionario"

DUENO = "datamart-seg-anual"
PREFIJO = "datamart_"
COMANDO = "python main.py generar-conocimiento-sigrid"

#: Campos de cada regla en el orden del README de azure-apps.
CAMPOS = (
    "codigo", "titulo", "severidad", "tablas", "aplica_a",
    "resumen", "regla", "motivo", "medido", "ver",
)
OBLIGATORIOS = CAMPOS[:-1]
SEVERIDADES = ("bloqueante", "importante", "aviso")
USOS = ("leer", "escribir")
DEL_DICCIONARIO = ("titulo", "severidad", "resumen", "regla", "motivo")

#: Lo que no puede aparecer en el texto generado: nombres del datamart (el
#: lector escribe SQL contra Sigrid) y datos sensibles (azure-apps está en
#: GitHub). Cada patrón lleva su porqué, que es lo que dice el error.
PROHIBIDOS: tuple[tuple[str, str], ...] = (
    # `raw.yaml` y `stg.yaml` son ficheros que se citan en `medido`: procedencia.
    (r"`raw`|\braw\.(?!yaml\b)", "nombre del datamart: `raw`"),
    (r"`stg`|\bstg\.(?!yaml\b)", "nombre del datamart: `stg`"),
    (r"\bmart\.|`mart`", "nombre del datamart: `mart`"),
    (r"\bel ETL\b", "nombre del datamart: «el ETL»"),
    (r"\b[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]\b", "un CIF"),
    (r"\b\d{8}[A-Z]\b", "un NIF"),
    (r"\b\d{1,3}(\.\d{1,3}){3}\b(?!\d)", "una IP"),
    (r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-", "un ID tipo GUID"),
    (r"€|\bEUR\b", "un importe en euros"),
    (r"(?i)password|contrase[ñn]a=|secret", "un secreto"),
)

_ANCHO = 76
_MARCADORES = {
    "{planif.numero}": planif._NUMERO.pattern,
    "{planif.decimales}": str(-planif._SEIS_DECIMALES.as_tuple().exponent),
    "{planif.tope}": format(planif._TOPE_CORDURA, "f").replace(".", ","),
}


class ErrorConocimiento(ValueError):  # noqa: N818 - nombre en español, como el resto
    """La fuente no produce un fichero publicable."""


@dataclass(frozen=True, slots=True)
class Diferencia:
    """Un fichero de azure-apps que no es lo que genera el repositorio."""

    fichero: str
    motivo: str


# ---------------------------------------------------------------------------
# Carga y composición
# ---------------------------------------------------------------------------


def _reglas_del_diccionario(dir_diccionario: Path) -> dict:
    dicc, _hash = cargar_diccionario(dir_diccionario)
    return {r.codigo: r for r in dicc.reglas}


def _comprobar_derivacion(regla_texto: str) -> None:
    """Los puntos 3 y 4 de R-SIGRID-CON tienen que ser los que deriva el SQL."""
    declarados = derivacion_sql.campos_declarados(regla_texto)
    derivados = derivacion_sql.campos_propios_usados()
    if declarados != derivados:
        raise ErrorConocimiento(
            "R-SIGRID-CON: el punto 3 no coincide con lo que deriva el SQL "
            "(tests/test_f006_fuente_que_gobierna.py lo detalla); corrige "
            "config/diccionario/00_global.yaml antes de generar"
        )
    faltan = derivacion_sql.tablas_sueltas_no_avisadas(regla_texto)
    if faltan:
        raise ErrorConocimiento(
            f"R-SIGRID-CON: el punto 4 no avisa de {faltan}; corrige "
            f"config/diccionario/00_global.yaml antes de generar"
        )


def _rellenar(texto: str) -> str:
    for marca, valor in _MARCADORES.items():
        texto = texto.replace(marca, valor)
    if "{planif." in texto:
        raise ErrorConocimiento(f"marcador sin valor en: {texto[:80]}")
    return texto


def componer(fuente: dict, del_diccionario: dict) -> list[dict]:
    """Las reglas de una fuente, ya con el texto del diccionario y las constantes."""
    reglas = []
    for bruta in fuente.get("reglas") or []:
        regla = {k: v for k, v in bruta.items() if k not in ("desde_diccionario", "parte_de")}
        if bruta.get("parte_de") and bruta["parte_de"] not in (regla.get("medido") or ""):
            raise ErrorConocimiento(
                f"{regla['codigo']}: `parte_de: {bruta['parte_de']}` pero `medido` no cita esa regla"
            )
        if bruta.get("desde_diccionario"):
            origen = del_diccionario.get(regla["codigo"])
            if origen is None:
                raise ErrorConocimiento(
                    f"{regla['codigo']}: `desde_diccionario` pero no está en 00_global.yaml"
                )
            for campo in DEL_DICCIONARIO:
                regla[campo] = getattr(origen, campo)
            if regla["codigo"] == "R-SIGRID-CON":
                _comprobar_derivacion(origen.regla)
        for campo in ("titulo", "resumen", "regla", "motivo", "medido"):
            if isinstance(regla.get(campo), str):
                regla[campo] = _rellenar(regla[campo].strip())
        reglas.append(regla)
    return reglas


def validar(nombre: str, reglas: list[dict], codigos_ajenos: frozenset[str] = frozenset()) -> list[str]:
    """Errores de formato y de contenido de un fichero generado."""
    errores: list[str] = []
    vistos: set[str] = set()
    for regla in reglas:
        codigo = regla.get("codigo", "?")
        for campo in OBLIGATORIOS:
            if not regla.get(campo):
                errores.append(f"{nombre} {codigo}: falta `{campo}`")
        sobran = set(regla) - set(CAMPOS)
        if sobran:
            errores.append(f"{nombre} {codigo}: campos fuera del formato {sorted(sobran)}")
        if regla.get("severidad") not in SEVERIDADES:
            errores.append(f"{nombre} {codigo}: severidad `{regla.get('severidad')}`")
        if not set(regla.get("aplica_a") or []) <= set(USOS):
            errores.append(f"{nombre} {codigo}: aplica_a {regla.get('aplica_a')}")
        if codigo in vistos or codigo in codigos_ajenos:
            errores.append(f"{nombre} {codigo}: código repetido en la carpeta")
        vistos.add(codigo)
        if not re.search(r"datamart-seg-anual", regla.get("medido") or "") or not re.search(
            r"20\d\d-\d\d", regla.get("medido") or ""
        ):
            errores.append(f"{nombre} {codigo}: `medido` sin repositorio o sin fecha")
        texto = " ".join(str(regla.get(c) or "") for c in CAMPOS)
        for patron, porque in PROHIBIDOS:
            hallado = re.search(patron, texto)
            if hallado:
                errores.append(f"{nombre} {codigo}: lleva {porque} («{hallado.group(0)}»)")
    return errores


# ---------------------------------------------------------------------------
# Escritura del YAML (determinista y legible)
# ---------------------------------------------------------------------------


def _bloque(texto: str, sangria: str) -> list[str]:
    """Un escalar plegado `>-` que, cargado, devuelve exactamente `texto`."""
    lineas: list[str] = []
    for n, trozo in enumerate(texto.split("\n")):
        if n:
            lineas.append("")
        if trozo:
            lineas.extend(
                sangria + linea
                for linea in textwrap.wrap(
                    trozo, width=_ANCHO - len(sangria),
                    break_long_words=False, break_on_hyphens=False,
                )
            )
    return lineas


def _lista(valores: list) -> str:
    return "[" + ", ".join(str(v) for v in valores) + "]"


def _titulo(texto: str) -> str:
    return yaml.safe_dump(texto, allow_unicode=True, width=10_000).strip().removesuffix("\n...").strip()


def renderizar(nombre: str, fuente: dict, reglas: list[dict]) -> str:
    """El texto del fichero de azure-apps."""
    area = fuente["area"]
    cab = [
        f"# sigrid_conocimiento/{nombre}",
        "#",
        f"# GENERADO desde {DUENO} (config/sigrid_conocimiento/{area.removeprefix(PREFIJO)}.yaml",
        "# y, para las reglas que lo dicen, config/diccionario/00_global.yaml).",
        "# NO SE EDITA AQUÍ: se cambia la fuente y se regenera con",
        f"# `{COMANDO}`; un test de ese repositorio",
        "# falla si este fichero diverge de lo generado.",
        "#",
    ]
    cab += ["# " + linea for linea in textwrap.wrap(" ".join(fuente.get("descripcion", "").split()), _ANCHO - 2)]
    salida = [*cab, "", f"version: {fuente['version']}", f"area: {area}", f"dueno: {DUENO}", "reglas:"]
    for regla in reglas:
        salida += ["", f"  - codigo: {regla['codigo']}", f"    titulo: {_titulo(regla['titulo'])}"]
        salida.append(f"    severidad: {regla['severidad']}")
        salida.append(f"    tablas: {_lista(regla['tablas'])}")
        salida.append(f"    aplica_a: {_lista(regla['aplica_a'])}")
        for campo in ("resumen", "regla", "motivo", "medido"):
            salida.append(f"    {campo}: >-")
            salida += _bloque(regla[campo], " " * 6)
        if regla.get("ver"):
            salida.append(f"    ver: {_lista(regla['ver'])}")
    texto = "\n".join(salida) + "\n"
    _comprobar_ida_y_vuelta(nombre, texto, reglas)
    return texto


def _comprobar_ida_y_vuelta(nombre: str, texto: str, reglas: list[dict]) -> None:
    """Lo que se escribe, cargado con YAML, dice exactamente lo que se compuso."""
    cargado = yaml.safe_load(texto)["reglas"]
    for escrita, leida in zip(reglas, cargado, strict=True):
        for campo in CAMPOS:
            if campo in escrita and escrita[campo] != leida.get(campo):
                raise ErrorConocimiento(f"{nombre} {escrita['codigo']}: `{campo}` no sobrevive al YAML")


# ---------------------------------------------------------------------------
# API pública: generar, comprobar, escribir y localizar azure-apps
# ---------------------------------------------------------------------------


def codigos_ajenos(destino: Path | None) -> frozenset[str]:
    """Los códigos de los ficheros de OTROS dueños de la carpeta."""
    if destino is None or not destino.is_dir():
        return frozenset()
    codigos: set[str] = set()
    for fichero in destino.glob("*.yaml"):
        if fichero.name.startswith(PREFIJO):
            continue
        datos = yaml.safe_load(fichero.read_text(encoding="utf-8")) or {}
        codigos |= {r.get("codigo") for r in datos.get("reglas") or []}
    return frozenset(codigos)


def generar(
    dir_fuente: Path = DIR_FUENTE,
    dir_diccionario: Path = DIR_DICCIONARIO,
    destino: Path | None = None,
) -> dict[str, str]:
    """Nombre de fichero -> texto, para cada fuente. Lanza si algo no es publicable."""
    del_diccionario = _reglas_del_diccionario(dir_diccionario)
    ajenos = codigos_ajenos(destino)
    errores: list[str] = []
    todos: list[str] = []
    compuestos: list[tuple[str, dict, list[dict]]] = []
    traduccion: dict[str, str] = {}
    for fichero in sorted(dir_fuente.glob("*.yaml")):
        fuente = yaml.safe_load(fichero.read_text(encoding="utf-8"))
        nombre = f"{PREFIJO}{fichero.stem}.yaml"
        if fuente.get("area") != f"{PREFIJO}{fichero.stem}":
            errores.append(f"{fichero.name}: `area` tiene que ser {PREFIJO}{fichero.stem}")
            continue
        traduccion |= {
            r["parte_de"]: r["codigo"] for r in fuente.get("reglas") or [] if r.get("parte_de")
        }
        reglas = componer(fuente, del_diccionario)
        errores += validar(nombre, reglas, ajenos)
        todos += [r["codigo"] for r in reglas]
        compuestos.append((nombre, fuente, reglas))
    repetidos = sorted({c for c in todos if todos.count(c) > 1})
    if repetidos:
        errores.append(f"códigos repetidos entre ficheros: {repetidos}")
    conocidos = set(todos) | ajenos
    for nombre, _fuente, reglas in compuestos:
        for regla in reglas:
            regla["ver"] = traducir_ver(regla.get("ver") or [], traduccion, regla["codigo"])
            if not regla["ver"]:
                regla.pop("ver")
            errores += _errores_ver(nombre, regla, conocidos, exigir_ajenos=bool(ajenos))
    if errores:
        raise ErrorConocimiento("; ".join(errores))
    return {nombre: renderizar(nombre, fuente, reglas) for nombre, fuente, reglas in compuestos}


def traducir_ver(ver: list[str], traduccion: dict[str, str], propio: str) -> list[str]:
    """`R-XXX` del diccionario -> su parte de Sigrid `DM-*`; sin repetidos ni a sí misma."""
    salida: list[str] = []
    for codigo in ver:
        codigo = traduccion.get(codigo, codigo)
        if codigo != propio and codigo not in salida:
            salida.append(codigo)
    return salida


def _errores_ver(nombre: str, regla: dict, conocidos: set[str], *, exigir_ajenos: bool) -> list[str]:
    """Un `ver:` solo lleva códigos que existen en la carpeta de azure-apps.

    Sin los ficheros de otros dueños a mano (`exigir_ajenos` falso) no se pueden comprobar los
    `S-*` de otros dueños, pero sí que no quede ninguna `R-*` del diccionario
    que la carpeta no tiene.
    """
    errores = []
    for codigo in regla.get("ver") or []:
        falta = codigo not in conocidos if exigir_ajenos else (
            not codigo.startswith("S-") and codigo not in conocidos
        )
        if falta:
            errores.append(
                f"{nombre} {regla['codigo']}: `ver: {codigo}` no existe en sigrid_conocimiento/"
            )
    return errores


def comprobar(destino: Path, generados: dict[str, str]) -> list[Diferencia]:
    """Qué ficheros `datamart_*.yaml` de azure-apps no son lo generado."""
    difs: list[Diferencia] = []
    presentes = {f.name for f in destino.glob(f"{PREFIJO}*.yaml")}
    for nombre, texto in generados.items():
        ruta = destino / nombre
        if not ruta.exists():
            difs.append(Diferencia(nombre, "no existe en azure-apps"))
        elif ruta.read_text(encoding="utf-8").replace("\r\n", "\n") != texto:
            difs.append(Diferencia(nombre, "su contenido no es el generado"))
    for nombre in sorted(presentes - set(generados)):
        difs.append(Diferencia(nombre, "está en azure-apps y el repositorio no lo genera"))
    return difs


def escribir(destino: Path, generados: dict[str, str]) -> list[str]:
    """Escribe lo generado y borra los `datamart_*.yaml` que ya no se generan."""
    cambiados: list[str] = []
    for dif in comprobar(destino, generados):
        ruta = destino / dif.fichero
        if dif.fichero in generados:
            ruta.write_text(generados[dif.fichero], encoding="utf-8", newline="\n")
        else:
            ruta.unlink()
        cambiados.append(dif.fichero)
    return cambiados


def localizar_destino(raiz: Path = RAIZ) -> Path | None:
    """`azure-apps/sigrid_conocimiento` junto a este repositorio o a un ancestro.

    Se sube por los ancestros porque los worktrees de los subagentes viven en
    `<repo>/.claude/worktrees/<x>`. Si no está, se prueba junto al worktree
    PRINCIPAL (el padre del `git-common-dir`): la campaña de mutación paralela
    crea sus worktrees en el temp del sistema (review F-173, H1). Donde no hay
    azure-apps sigue sin encontrarlo, y el test sigue fallando.
    """
    for base in (raiz, *raiz.parents):
        candidato = base.parent / "azure-apps" / "sigrid_conocimiento"
        if candidato.is_dir():
            return candidato
    principal = _worktree_principal(raiz)
    if principal is not None and principal != raiz:
        candidato = principal.parent / "azure-apps" / "sigrid_conocimiento"
        if candidato.is_dir():
            return candidato
    return None


def _worktree_principal(raiz: Path) -> Path | None:
    """La raíz del worktree principal de git (padre del `git-common-dir`)."""
    try:
        salida = subprocess.run(
            ["git", "-C", str(raiz), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if salida.returncode != 0 or not salida.stdout.strip():
        return None
    return Path(salida.stdout.strip()).resolve().parent

