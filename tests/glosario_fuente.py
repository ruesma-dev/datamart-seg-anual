# tests/glosario_fuente.py
"""
Lector de `docs/referencia/09_glosario_terminos_ruesma.md` para los tests (F-054, R21).

El glosario de Control de Costes llega como PDF, se convierte con `markitdown` y
queda en `09`. El YAML lleva una copia LITERAL de sus textos (D9): este lector es
lo que ata la copia a la fuente. Cada sección es `## N. Título` y dentro van
cuatro rótulos en negrita: `**Qué es.**`, `**Sinónimos.**`, `**Cuándo y cómo.**`
y `**Trampas.**` (el 37 no trae «Cuándo y cómo»). El texto de un rótulo llega
hasta el siguiente rótulo o el final de la sección; las trampas son las viñetas
`- ` de su bloque.

Solo para tests: el ETL no lee `docs/` (no va en la imagen).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

FUENTE = Path(__file__).resolve().parents[1] / "docs" / "referencia" / "09_glosario_terminos_ruesma.md"

ROTULOS = {
    "**Qué es.**": "que_es",
    "**Sinónimos.**": "sinonimos",
    "**Cuándo y cómo.**": "cuando",
    "**Trampas.**": "trampas",
}

_SECCION = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)
_ROTULO = re.compile("|".join(re.escape(r) for r in ROTULOS))


def normalizar(texto: str | None) -> str:
    """Espacios y saltos de línea colapsados: lo que compara R21."""
    return " ".join((texto or "").split())


@dataclass(frozen=True)
class Seccion:
    numero: int
    titulo: str
    que_es: str | None
    sinonimos: str | None
    cuando: str | None
    trampas: tuple[str, ...]


def _vinetas(bloque: str) -> tuple[str, ...]:
    """Las viñetas `- ` de un bloque; una línea sin guion continúa la anterior."""
    vinetas: list[str] = []
    for linea in bloque.splitlines():
        if linea.startswith("- "):
            vinetas.append(linea[2:])
        elif linea.strip() and vinetas:
            vinetas[-1] += " " + linea.strip()
    return tuple(normalizar(v) for v in vinetas)


def _seccion(numero: int, titulo: str, cuerpo: str) -> Seccion:
    bloques: dict[str, str] = {}
    marcas = list(_ROTULO.finditer(cuerpo))
    for posicion, marca in enumerate(marcas):
        fin = marcas[posicion + 1].start() if posicion + 1 < len(marcas) else len(cuerpo)
        bloques[ROTULOS[marca.group(0)]] = cuerpo[marca.end() : fin].strip()
    return Seccion(
        numero=numero,
        titulo=titulo.strip(),
        que_es=bloques.get("que_es"),
        sinonimos=bloques.get("sinonimos"),
        cuando=bloques.get("cuando"),
        trampas=_vinetas(bloques.get("trampas", "")),
    )


@cache
def secciones(fuente: Path = FUENTE) -> dict[int, Seccion]:
    """`numero -> Seccion` de las 41 del glosario (el índice no es una sección)."""
    texto = fuente.read_text(encoding="utf-8")
    partes = _SECCION.split(texto)
    resultado: dict[int, Seccion] = {}
    for i in range(1, len(partes), 3):
        numero = int(partes[i])
        resultado[numero] = _seccion(numero, partes[i + 1], partes[i + 2])
    return resultado
