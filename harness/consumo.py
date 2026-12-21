# harness/consumo.py
"""Consumo de tokens y coste estimado de un proyecto, desde los transcripts locales.

El arnés medía tiempos, cobertura y mutantes, pero no lo único que se paga: los
tokens. Claude Code guarda cada sesión en `<config>/projects/<raíz codificada>/`
(una línea JSON por bloque de respuesta), y este módulo las lee **en solo
lectura** para sacar tokens y coste por sesión, rol, feature y modelo.

Tres decisiones que explican la forma de esta herramienta (`specs/F-013-consumo`):

1. **Una petición, una vez.** Claude Code escribe un bloque de contenido por
   línea y repite en cada una el mismo `usage`: sumar líneas infla casi ×1,8.
   Se deduplica por (`requestId`, `message.id`) dentro de cada fichero.
2. **Los precios son configuración.** Viven en `harness/consumo.json` (y, si el
   proyecto quiere, en `harness/consumo.local.json`): aquí no hay ni un id de
   modelo ni un precio.
3. **Nada privado sale.** De cada línea solo se leen campos numéricos y de
   identificación; ninguna salida lleva rutas, contenido de mensajes ni la
   `description` de un subagente.

El coste es una **estimación a precio de lista**: no modela suscripciones,
lotes ni descuentos.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from pathlib import Path

#: Rol de la sesión principal y de un subagente sin `agentType`.
ROL_PRINCIPAL = "principal"
ROL_DESCONOCIDO = "desconocido"
SIN_FEATURE = "sin feature"

_RAMA_DE_FEATURE = re.compile(r"^feature/(F-\d+)")
_ID_DE_FEATURE = re.compile(r"F-\d+")
_NO_ALFANUMERICO = re.compile(r"[^A-Za-z0-9]")
#: Dónde viven los precios, relativos a la raíz del arnés (la carpeta de `harness/`).
RUTA_PRECIOS = Path("harness/consumo.json")
RUTA_PRECIOS_LOCAL = Path("harness/consumo.local.json")
_RAIZ_DEL_ARNES = Path(__file__).resolve().parents[1]
#: Los cinco precios por millón de tokens de cada modelo, en el orden de `Peticion`.
CLAVES_PRECIO = ("entrada", "escritura_cache_5m", "escritura_cache_1h",
                 "lectura_cache", "salida")
_CABECERA_PRECIOS = ("moneda", "fecha_precios", "fuente")
_POR_MILLON = 1_000_000

_CAMPOS_USAGE = ("input_tokens", "cache_creation_input_tokens",
                 "cache_read_input_tokens", "output_tokens")


@dataclass(frozen=True)
class Peticion:
    """Una petición a la API, ya deduplicada, con sus cinco cantidades de tokens."""

    sesion: str
    rol: str
    feature: str
    modelo: str
    fecha: date
    entrada: int
    escritura_5m: int
    escritura_1h: int
    lectura: int
    salida: int
    estandar: bool = True

    @property
    def contexto(self) -> int:
        """Tokens de contexto de la petición: entrada, escrituras y lectura de caché."""
        return self.entrada + self.escritura_5m + self.escritura_1h + self.lectura

    @property
    def tokens(self) -> int:
        return self.contexto + self.salida


class Avisos:
    """Contador de clases de aviso. Solo publica cifras e ids de modelo."""

    def __init__(self) -> None:
        self.cuenta: Counter[str] = Counter()
        self.modelos_sin_precio: set[str] = set()
        self.fijos: list[str] = []

    def contar(self, clase: str, n: int = 1) -> None:
        self.cuenta[clase] += n

    def decir(self, texto: str) -> None:
        if texto not in self.fijos:
            self.fijos.append(texto)

    def textos(self) -> list[str]:
        textos = list(self.fijos)
        n = self.cuenta
        if n["jsonl_ilegible"]:
            textos.append(f"{n['jsonl_ilegible']} .jsonl ilegibles ignorados")
        if n["linea_ilegible"]:
            textos.append(f"{n['linea_ilegible']} líneas ilegibles ignoradas")
        if n["meta_ilegible"]:
            textos.append(f"{n['meta_ilegible']} .meta.json ilegibles ignorados "
                          "(rol «desconocido»)")
        if n["sin_desglose"]:
            textos.append(f"{n['sin_desglose']} peticiones sin desglose de caché: "
                          "su escritura cuenta como escritura a 5 min")
        if n["no_estandar"]:
            textos.append(f"{n['no_estandar']} peticiones con speed o service_tier "
                          "no estándar, valoradas a precio estándar")
        if self.modelos_sin_precio:
            textos.append("modelos sin precio en consumo.json: "
                          + ", ".join(sorted(self.modelos_sin_precio))
                          + "; el coste total es parcial")
        return textos


# --- Localizar -------------------------------------------------------------------


def codificar_ruta(ruta: str) -> str:
    """Nombre de carpeta que Claude Code da a una ruta: todo lo no alfanumérico, `-`."""
    return _NO_ALFANUMERICO.sub("-", ruta)


def carpeta_de_transcripts(raiz: Path, entorno: Mapping[str, str]) -> Path:
    """`<config>/projects/<raíz codificada>`; `<config>` es `CLAUDE_CONFIG_DIR` o `~/.claude`."""
    config = entorno.get("CLAUDE_CONFIG_DIR") or ""
    base = Path(config) if config else Path.home() / ".claude"
    return base / "projects" / codificar_ruta(str(Path(raiz).resolve()))


def carpetas_a_leer(raiz: Path, carpetas: list[Path],
                    entorno: Mapping[str, str]) -> list[Path]:
    """Las carpetas de `--carpeta` si se dieron; si no, la calculada desde `raiz`."""
    return list(carpetas) if carpetas else [carpeta_de_transcripts(raiz, entorno)]


# --- Atribuir --------------------------------------------------------------------


def feature_de(rama: str | None, ids_descripcion: set[str]) -> str:
    """Feature de una petición: la rama `feature/F-XXX` y, si no, el único id del subagente."""
    casa = _RAMA_DE_FEATURE.match(rama or "")
    if casa:
        return casa.group(1)
    if len(ids_descripcion) == 1:
        return next(iter(ids_descripcion))
    return SIN_FEATURE


# --- Leer ------------------------------------------------------------------------


def _entero(valor: object) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValueError("no es un entero ≥ 0")
    return valor


def _fecha_utc(marca: object) -> date:
    if not isinstance(marca, str):
        raise TypeError("sin timestamp")
    momento = datetime.fromisoformat(marca.replace("Z", "+00:00"))
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(timezone.utc).date()


def _cantidades(usage: dict) -> tuple[int, int, int, int, int, bool]:
    """(entrada, escritura 5m, escritura 1h, lectura, salida, con desglose)."""
    entrada, creacion, lectura, salida = (_entero(usage[c]) for c in _CAMPOS_USAGE)
    desglose = usage.get("cache_creation")
    if isinstance(desglose, dict):
        e5 = _entero(desglose.get("ephemeral_5m_input_tokens", 0))
        e1h = _entero(desglose.get("ephemeral_1h_input_tokens", 0))
        return entrada, e5, e1h, lectura, salida, True
    return entrada, creacion, 0, lectura, salida, False


def leer_fichero(ruta: Path, sesion: str, rol: str, ids: set[str],
                 avisos: Avisos) -> list[Peticion]:
    """Peticiones de un `.jsonl`, deduplicadas por (`requestId`, `message.id`).

    Un fichero que no se puede abrir ni leer se ignora entero y se cuenta en los
    avisos, sin su ruta.
    """
    try:
        return _leer_peticiones(ruta, sesion, rol, ids, avisos)
    except OSError:
        avisos.contar("jsonl_ilegible")
        return []


def _leer_peticiones(ruta: Path, sesion: str, rol: str, ids: set[str],
                     avisos: Avisos) -> list[Peticion]:
    grupos: dict[tuple, list] = {}
    with ruta.open(encoding="utf-8", errors="replace") as fichero:
        for linea in fichero:
            if '"usage"' not in linea:
                continue  # el prefiltro: la gran mayoría de líneas no se parsean
            try:
                dato = json.loads(linea)
                if not isinstance(dato, dict) or dato.get("type") != "assistant":
                    continue
                mensaje = dato.get("message")
                if not isinstance(mensaje, dict) or not isinstance(mensaje.get("usage"), dict):
                    continue
                usage = mensaje["usage"]
                cantidades = _cantidades(usage)
                fecha = _fecha_utc(dato.get("timestamp"))
            except (ValueError, KeyError, TypeError):
                avisos.contar("linea_ilegible")
                continue
            clave = (dato.get("requestId"), mensaje.get("id"))
            estandar = all(usage.get(c, "standard") in (None, "standard")
                           for c in ("speed", "service_tier"))
            rama = dato.get("gitBranch")
            modelo = str(mensaje.get("model") or ROL_DESCONOCIDO)
            previo = grupos.get(clave)
            if previo is None:
                grupos[clave] = [cantidades, fecha, rama if isinstance(rama, str) else None,
                                 modelo, estandar]
            else:
                c = previo[0]
                previo[0] = (*c[:4], max(c[4], cantidades[4]), c[5])
    peticiones = []
    for cantidades, fecha, rama, modelo, estandar in grupos.values():
        entrada, e5, e1h, lectura, salida, desglose = cantidades
        if entrada + e5 + e1h + lectura + salida == 0:
            continue
        if not desglose:
            avisos.contar("sin_desglose")
        if not estandar:
            avisos.contar("no_estandar")
        peticiones.append(Peticion(
            sesion=sesion, rol=rol, feature=feature_de(rama, ids), modelo=modelo,
            fecha=fecha, entrada=entrada, escritura_5m=e5, escritura_1h=e1h,
            lectura=lectura, salida=salida, estandar=estandar))
    return peticiones


def _leer_meta(ruta: Path, avisos: Avisos) -> tuple[str, set[str]]:
    """(rol, ids de feature de la `description`) de un subagente."""
    if not ruta.is_file():
        return ROL_DESCONOCIDO, set()
    try:
        meta = json.loads(ruta.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(meta, dict):
            raise TypeError("no es un objeto")
    except (OSError, ValueError, TypeError):
        avisos.contar("meta_ilegible")
        return ROL_DESCONOCIDO, set()
    rol = meta.get("agentType")
    descripcion = meta.get("description")
    ids = set(_ID_DE_FEATURE.findall(descripcion)) if isinstance(descripcion, str) else set()
    return (rol if isinstance(rol, str) and rol else ROL_DESCONOCIDO), ids


def leer_carpeta(carpeta: Path, avisos: Avisos) -> list[Peticion]:
    """Sesiones principales (`*.jsonl`) y sus subagentes (`<sesión>/subagents/agent-*.jsonl`)."""
    peticiones: list[Peticion] = []
    for principal in sorted(carpeta.glob("*.jsonl")):
        peticiones += leer_fichero(principal, principal.stem, ROL_PRINCIPAL, set(), avisos)
    for sub in sorted(carpeta.glob("*/subagents/agent-*.jsonl")):
        sesion = sub.parent.parent.name
        rol, ids = _leer_meta(sub.with_name(sub.stem + ".meta.json"), avisos)
        peticiones += leer_fichero(sub, sesion, rol, ids, avisos)
    return peticiones



# --- Precios ---------------------------------------------------------------------


class PreciosInvalidos(ValueError):
    """`consumo.json` (o su local) no es JSON válido o trae una clave imposible."""


@dataclass(frozen=True)
class Precios:
    """Precios de lista por millón de tokens, por id de modelo."""

    moneda: str
    fecha: str
    fuente: str
    modelos: dict[str, dict]
    local: bool = False


def _leer_json(ruta: Path, nombre: str) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except OSError as error:
        # Solo `strerror` o la clase: `str(error)` lleva la ruta absoluta (R21).
        motivo = error.strerror or type(error).__name__
        raise PreciosInvalidos(f"{nombre} no se puede leer ({motivo})") from None
    except ValueError as error:
        raise PreciosInvalidos(f"{nombre} no es JSON válido ({error})") from None
    if not isinstance(datos, dict):
        raise PreciosInvalidos(f"{nombre}: la raíz debe ser un objeto")
    return datos


def _precio(valor: object, nombre: str, clave: str) -> None:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor < 0:
        raise PreciosInvalidos(f"{nombre}: {clave} debe ser un número ≥ 0")


def _validar_modelo(precios: object, nombre: str, clave: str) -> None:
    if not isinstance(precios, dict):
        raise PreciosInvalidos(f"{nombre}: {clave} debe ser un objeto")
    for campo in CLAVES_PRECIO:
        if campo not in precios:
            raise PreciosInvalidos(f"{nombre}: falta {clave}.{campo}")
        _precio(precios[campo], nombre, f"{clave}.{campo}")
    largo = precios.get("contexto_largo")
    if largo is None:
        return
    if not isinstance(largo, dict):
        raise PreciosInvalidos(f"{nombre}: {clave}.contexto_largo debe ser un objeto")
    umbral = largo.get("umbral_tokens")
    if isinstance(umbral, bool) or not isinstance(umbral, int) or umbral <= 0:
        raise PreciosInvalidos(
            f"{nombre}: {clave}.contexto_largo.umbral_tokens debe ser un entero > 0")
    _validar_modelo({k: v for k, v in largo.items() if k != "umbral_tokens"},
                    nombre, f"{clave}.contexto_largo")


def _validar_cabecera(datos: dict, nombre: str, obligatoria: bool) -> None:
    for campo in _CABECERA_PRECIOS:
        if campo not in datos and not obligatoria:
            continue
        if not isinstance(datos.get(campo), str):
            raise PreciosInvalidos(f"{nombre}: {campo} debe ser un texto")
    modelos = datos.get("modelos", {} if not obligatoria else None)
    if not isinstance(modelos, dict):
        raise PreciosInvalidos(f"{nombre}: modelos debe ser un objeto")


def cargar_precios(raiz_arnes: Path = _RAIZ_DEL_ARNES) -> Precios | None:
    """Precios de `harness/consumo.json`, con `consumo.local.json` encima si existe.

    `None` si no hay `consumo.json`: el informe da tokens sin coste. Un fichero
    roto o con un precio imposible lanza `PreciosInvalidos` con la clave culpable.
    """
    ruta = Path(raiz_arnes) / RUTA_PRECIOS
    if not ruta.is_file():
        return None
    nombre = RUTA_PRECIOS.as_posix()
    datos = _leer_json(ruta, nombre)
    _validar_cabecera(datos, nombre, obligatoria=True)
    modelos = {modelo: dict(valor) if isinstance(valor, dict) else valor
               for modelo, valor in datos["modelos"].items()}
    ruta_local = Path(raiz_arnes) / RUTA_PRECIOS_LOCAL
    local = ruta_local.is_file()
    if local:
        nombre = RUTA_PRECIOS_LOCAL.as_posix()
        encima = _leer_json(ruta_local, nombre)
        _validar_cabecera(encima, nombre, obligatoria=False)
        datos = {**datos, **{c: encima[c] for c in _CABECERA_PRECIOS if c in encima}}
        for modelo, valor in encima.get("modelos", {}).items():
            if not isinstance(valor, dict):
                raise PreciosInvalidos(f"{nombre}: modelos.{modelo} debe ser un objeto")
            base = modelos.get(modelo)
            modelos[modelo] = {**(base if isinstance(base, dict) else {}), **valor}
    for modelo, valor in modelos.items():
        _validar_modelo(valor, nombre if local else RUTA_PRECIOS.as_posix(),
                        f"modelos.{modelo}")
    return Precios(moneda=datos["moneda"], fecha=datos["fecha_precios"],
                   fuente=datos["fuente"], modelos=modelos, local=local)


def coste(p: Peticion, precios: Precios | None) -> float | None:
    """Coste estimado de una petición; `None` sin precios o sin precio de su modelo."""
    if precios is None or p.modelo not in precios.modelos:
        return None
    tarifa = precios.modelos[p.modelo]
    largo = tarifa.get("contexto_largo")
    if largo is not None and p.contexto > largo["umbral_tokens"]:
        tarifa = largo
    cantidades = (p.entrada, p.escritura_5m, p.escritura_1h, p.lectura, p.salida)
    return sum(n * tarifa[c] for n, c in zip(cantidades, CLAVES_PRECIO)) / _POR_MILLON


# --- Agregar ---------------------------------------------------------------------


@dataclass
class Fila:
    """Una fila del informe: las cinco cantidades y el coste de un grupo."""

    clave: str
    peticiones: int = 0
    entrada: int = 0
    escritura_cache_5m: int = 0
    escritura_cache_1h: int = 0
    lectura_cache: int = 0
    salida: int = 0
    coste: float | None = None
    coste_parcial: bool = False

    @property
    def tokens(self) -> int:
        return (self.entrada + self.escritura_cache_5m + self.escritura_cache_1h
                + self.lectura_cache + self.salida)


def agregar(peticiones: Iterable[Peticion], precios: Precios | None,
            clave: Callable[[Peticion], str]) -> list[Fila]:
    """Filas por `clave`, ordenadas por coste y, a igualdad (o sin precios), por tokens."""
    filas: dict[str, Fila] = {}
    sin_precio: Counter[str] = Counter()
    for p in peticiones:
        fila = filas.setdefault(clave(p), Fila(clave(p)))
        fila.peticiones += 1
        fila.entrada += p.entrada
        fila.escritura_cache_5m += p.escritura_5m
        fila.escritura_cache_1h += p.escritura_1h
        fila.lectura_cache += p.lectura
        fila.salida += p.salida
        importe = coste(p, precios)
        if importe is None:
            sin_precio[fila.clave] += 1
        else:
            fila.coste = (fila.coste or 0) + importe
    for fila in filas.values():
        fila.coste_parcial = fila.coste is not None and sin_precio[fila.clave] > 0
    return sorted(filas.values(),
                  key=lambda f: (-(f.coste or 0), -f.tokens, f.clave))


# --- Informe ---------------------------------------------------------------------

#: Tablas que se pueden pedir con `--por`, y la clave de agrupación de cada una.
#: La sesión se muestra por sus 8 primeros caracteres (R8).
TABLAS: dict[str, Callable[[Peticion], str]] = {
    "rol": lambda p: p.rol,
    "feature": lambda p: p.feature,
    "sesion": lambda p: p.sesion[:8],
    "modelo": lambda p: p.modelo,
}
POR_DEFECTO = ["rol", "feature", "sesion"]
_TITULOS = {"rol": "POR ROL", "feature": "POR FEATURE", "sesion": "POR SESIÓN",
            "modelo": "POR MODELO"}
SIN_TRANSCRIPTS = "sin transcripts de este proyecto"
SIN_PETICIONES = "sin peticiones en el filtro"
SIN_PRECIOS = "sin harness/consumo.json: tokens sin coste"


def informe(peticiones: list[Peticion], precios: Precios | None, por: list[str],
            avisos: Avisos, filtro: dict | None = None) -> dict:
    """Datos del informe con las claves de `design.md` §5 (la forma de `--json`)."""
    if precios is not None:
        avisos.modelos_sin_precio |= {p.modelo for p in peticiones
                                      if p.modelo not in precios.modelos}
    fechas = sorted(p.fecha for p in peticiones)
    total = agregar(peticiones, precios, lambda p: "total")
    datos = {
        "rango": {"desde": fechas[0].isoformat() if fechas else None,
                  "hasta": fechas[-1].isoformat() if fechas else None},
        "filtro": filtro or {"desde": None, "hasta": None, "feature": None},
        "precios": None if precios is None else {
            "moneda": precios.moneda, "fecha": precios.fecha, "fuente": precios.fuente,
            "local": precios.local},
        "sesiones": len({p.sesion for p in peticiones}),
        "peticiones": len(peticiones),
        "total": asdict(total[0] if total else Fila("total")),
    }
    for tabla, clave in TABLAS.items():
        filas = agregar(peticiones, precios, clave) if tabla in por else []
        datos[f"por_{tabla}"] = [asdict(f) for f in filas]
    datos["avisos"] = avisos.textos()
    return datos


def _tokens(fila: dict) -> int:
    return sum(fila[c] for c in ("entrada", "escritura_cache_5m", "escritura_cache_1h",
                                 "lectura_cache", "salida"))


def _miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _importe(fila: dict) -> str:
    if fila["coste"] is None:
        return "sin precio"
    texto = f"{fila['coste']:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return texto + (" (parcial)" if fila["coste_parcial"] else "")


def _porcentaje(parte: float, todo: float) -> str:
    return f"{round(parte * 100 / todo)} %" if todo else "—"


def _fila_texto(fila: dict, total: dict, ancho: int, clave: str | None = None) -> str:
    sin_coste = fila["coste"] is None
    porcentaje = "—" if sin_coste else _porcentaje(fila["coste"], total["coste"] or 0)
    columnas = [
        f"{clave or fila['clave']:<{ancho}}",
        f"{fila['peticiones']:>10}",
        f"{_miles(fila['entrada']):>14}",
        f"{_miles(fila['escritura_cache_5m'] + fila['escritura_cache_1h']):>17}",
        f"{_miles(fila['lectura_cache']):>16}",
        f"{_miles(fila['salida']):>13}",
        f"{_importe(fila):>20}",
        f"{porcentaje:>8}",
    ]
    return " ".join(columnas)


def formatear_texto(datos: dict) -> str:
    """El informe legible: cabecera, total, una tabla por `--por` y los avisos."""
    rango = datos["rango"]
    precios = datos["precios"]
    cabecera = ["CONSUMO"]
    if rango["desde"]:
        cabecera.append(f"rango {rango['desde']} → {rango['hasta']} (UTC)")
    cabecera += [f"{datos['sesiones']} sesiones", f"{datos['peticiones']} peticiones"]
    if precios is None:
        cabecera.append("sin precios")
    else:
        texto = f"precios {precios['moneda']} de {precios['fecha']}"
        if precios["local"]:
            texto += " con harness/consumo.local.json"
        cabecera += [texto, "coste estimado a precio de lista"]
    moneda = precios["moneda"] if precios else ""
    lineas = [" · ".join(cabecera)]
    tablas = [t for t in TABLAS if datos[f"por_{t}"]]
    ancho = max([len("TOTAL")] + [len(f["clave"]) for t in tablas for f in datos[f"por_{t}"]])
    if datos["peticiones"]:
        lineas.append(" ".join([
            f"{'':<{ancho}}", f"{'peticiones':>10}", f"{'entrada':>14}", f"{'escritura caché':>17}",
            f"{'lectura caché':>16}", f"{'salida':>13}", f"{('coste ' + moneda).strip():>20}",
            f"{'% coste':>8}"]))
        lineas.append(_fila_texto(datos["total"], datos["total"], ancho, "TOTAL"))
        for tabla in tablas:
            lineas.append(_TITULOS[tabla])
            lineas += [_fila_texto(f, datos["total"], ancho) for f in datos[f"por_{tabla}"]]
    lineas += [f"[AVISO] {aviso}" for aviso in datos["avisos"]]
    return "\n".join(lineas) + "\n"


def formatear_linea(datos: dict, feature: str | None) -> str:
    """UNA línea para el resumen de cierre (PARADA 2): feature, rango, tokens, coste y roles."""
    prefijo = f"Consumo {feature or 'del proyecto'}"
    if not datos["peticiones"]:
        motivo = SIN_TRANSCRIPTS if SIN_TRANSCRIPTS in datos["avisos"] else SIN_PETICIONES
        return f"{prefijo} · {motivo}"
    total = datos["total"]
    tokens = _tokens(total)
    reparto = ", ".join(f"{nombre} {_porcentaje(parte, tokens)}" for nombre, parte in (
        ("lectura caché", total["lectura_cache"]),
        ("escritura", total["escritura_cache_5m"] + total["escritura_cache_1h"]),
        ("salida", total["salida"]), ("entrada", total["entrada"])))
    trozos = [prefijo, f"{datos['rango']['desde']}→{datos['rango']['hasta']}",
              f"{datos['peticiones']} peticiones",
              f"{tokens / _POR_MILLON:.1f} M tokens ({reparto})".replace(".", ",", 1)]
    precios = datos["precios"]
    if precios is None or total["coste"] is None:
        trozos.append("sin precio")
        base, campo = tokens, None
    else:
        parcial = ", parcial" if total["coste_parcial"] else ""
        trozos.append(f"~{_importe({**total, 'coste_parcial': False})} {precios['moneda']} "
                      f"(precios {precios['fecha']}{parcial})")
        base, campo = total["coste"], "coste"
    trozos.append(", ".join(
        f"{f['clave']} {_porcentaje((f[campo] or 0) if campo else _tokens(f), base)}"
        for f in datos["por_rol"]) + ("" if campo else " (por tokens)"))
    return " · ".join(trozos)


# --- CLI -------------------------------------------------------------------------


def _fecha_arg(texto: str) -> date:
    try:
        return date.fromisoformat(texto)
    except ValueError:
        raise argparse.ArgumentTypeError(f"fecha no válida (AAAA-MM-DD): {texto}") from None


def _feature_arg(texto: str) -> str:
    if not re.fullmatch(r"F-\d+", texto):
        raise argparse.ArgumentTypeError(f"id de feature no válido (F-XXX): {texto}")
    return texto


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m harness.consumo",
        description="Tokens y coste estimado (a precio de lista) de este proyecto, "
                    "desde los transcripts locales de Claude Code. Solo lectura.")
    parser.add_argument("--raiz", type=Path, default=Path("."),
                        help="raíz del proyecto (defecto: la carpeta actual)")
    parser.add_argument("--carpeta", type=Path, action="append", default=[],
                        help="carpeta de transcripts a leer en vez de la calculada (repetible)")
    parser.add_argument("--desde", type=_fecha_arg, help="AAAA-MM-DD, inclusivo, UTC")
    parser.add_argument("--hasta", type=_fecha_arg, help="AAAA-MM-DD, inclusivo, UTC")
    parser.add_argument("--feature", type=_feature_arg, help="solo las peticiones de F-XXX")
    parser.add_argument("--por", action="append", choices=list(TABLAS),
                        help="tablas a mostrar (repetible; defecto: rol, feature y sesión)")
    salida = parser.add_mutually_exclusive_group()
    salida.add_argument("--json", action="store_true", help="salida en JSON")
    salida.add_argument("--linea", action="store_true",
                        help="una línea para el resumen de cierre")
    return parser


def main(argv: list[str] | None = None) -> int:
    """0 con informe (aunque no haya nada que medir); 2 si el uso o los precios fallan."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as salida:
        return int(salida.code or 0)
    try:
        precios = cargar_precios(_RAIZ_DEL_ARNES)
    except PreciosInvalidos as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        return 2
    avisos = Avisos()
    carpetas = [c for c in carpetas_a_leer(args.raiz, args.carpeta, os.environ) if c.is_dir()]
    peticiones = [p for c in carpetas for p in leer_carpeta(c, avisos)]
    if not carpetas:
        avisos.decir(SIN_TRANSCRIPTS)
    filtradas = [p for p in peticiones
                 if (args.desde is None or p.fecha >= args.desde)
                 and (args.hasta is None or p.fecha <= args.hasta)
                 and (args.feature is None or p.feature == args.feature)]
    if carpetas and not filtradas:
        avisos.decir(SIN_PETICIONES)
    if precios is None:
        avisos.decir(SIN_PRECIOS)
    filtro = {"desde": args.desde.isoformat() if args.desde else None,
              "hasta": args.hasta.isoformat() if args.hasta else None,
              "feature": args.feature}
    # La línea de cierre reparte el coste por rol: necesita esa tabla y ninguna más.
    por = ["rol"] if args.linea else (args.por or POR_DEFECTO)
    datos = informe(filtradas, precios, por, avisos, filtro)
    if args.linea:
        _escribir(formatear_linea(datos, args.feature) + "\n")
        for aviso in datos["avisos"]:
            if aviso not in (SIN_TRANSCRIPTS, SIN_PETICIONES):
                print(f"[AVISO] {aviso}", file=sys.stderr)
    elif args.json:
        _escribir(json.dumps(datos, ensure_ascii=False, indent=2) + "\n")
    else:
        _escribir(formatear_texto(datos))
    return 0


def _escribir(texto: str) -> None:
    """Escribe en la salida estándar sin reventar en consolas que no son UTF-8."""
    try:
        sys.stdout.write(texto)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(texto.encode("utf-8"))
        sys.stdout.flush()


if __name__ == "__main__":
    sys.exit(main())
