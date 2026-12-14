# etl_sigrid/domain/nombres_arbol.py
"""
F-111 · El nombre de cada escalón sale del ANCESTRO REAL, no del código.
**Dominio puro.**

Es la misma regla que ejecutan los `WITH RECURSIVE` de
`sql/mart/05b_view_dim_partida_niveles.sql` (los nombres `nivel_1..6`) y de
`sql/cierre/04_views_detalle.sql` (el nombre del grupo y de la subcategoría de
costes indirectos), escrita aquí para poder probarla **sin tocar la base**.
Mismo patrón que `domain/arbol_partidas.py` frente a `stg/04_partidas.sql`
(F-052): la regla se prueba con fixtures y el SQL se comprueba sobre su texto.

## El defecto que arregla

Las dos vistas resolvían el nombre de un capítulo por `(obra_id,
codigo_partida)` con `MAX(descripcion_corta)`, y el código **no es único ni
dentro de la obra** (F-109: 5.202 pares repetidos). Medido el 2026-09-26: 10.560
filas del árbol enseñaban el nombre de OTRA partida; en la 0626 el capítulo
`CD` salía «INSTALACIONES», que es el nombre de otra `CD` de la obra, y es
«COSTES DIRECTOS». El ancestro de cada segmento de la ruta existe y es único
(la cadena `capitulo_padre_id` cuadra al 100 % con `ruta_capitulos`), así que
el nombre se toma de él.

## Los indirectos siguen agrupando por código (D1)

El catálogo de indirectos se identifica por `(obra, grupo_cod,
subcategoria_cod)` a propósito: las fases `CI` / `CI-FII` de la 0444 y la 0517
suman juntas (D1 de F-111, abierta con Negocio). Lo que cambia es el NOMBRE: el
de los nodos reales de nivel 1 y 2 de las partidas del grupo, y si son varios
con nombres distintos, **todos**, unidos por « / » (D2), para que la fusión se
vea en vez de esconderse detrás de uno de ellos.

## Nada se resuelve en silencio

El SQL no puede denunciar un padre inexistente ni una cadena que pase del tope:
la partida saldría con el código y sin nombre. El modelo sí, y lo hace con un
`ValueError` que nombra la partida (R12).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from etl_sigrid.domain.arbol_partidas import SEPARADOR_DE_RUTA, TOPE_DE_PROFUNDIDAD

#: Respaldo del grupo cuando la partida no baja del primer escalón (la raíz).
GRUPO_SIN_ESCALON = "CI"
#: Respaldo de la subcategoría cuando la partida no llega al tercer escalón.
SIN_DETALLE = "(sin detalle)"
#: Separador de los nombres fundidos de un grupo o subcategoría (D2).
SEPARADOR_DE_NOMBRES = " / "
#: Lo que separa código y nombre en una etiqueta de escalón.
SEPARADOR_DE_ETIQUETA = " · "


@dataclass(frozen=True, slots=True)
class NodoArbol:
    """Una fila de `stg.partidas`, con lo justo para nombrar sus escalones."""

    partida_id: int
    obra_id: int
    codigo: str
    #: `capitulo_padre_id`: el ancestro publicado más cercano; `None` en la raíz.
    padre_id: int | None
    #: `descripcion_corta`. Puede ser `None` o la cadena vacía, y no es lo mismo:
    #: la etiqueta de la vista enseña `código · ` con la vacía y `código` con nulo.
    descripcion: str | None
    ruta: str
    categoria: str


def _cadena(nodo: NodoArbol, por_id: dict[int, NodoArbol]) -> list[NodoArbol]:
    """Los ancestros del nodo, de la raíz a él mismo (incluido).

    Es lo que el recursivo acumula de arriba abajo. El recursivo para en
    `TOPE_DE_PROFUNDIDAD` saltos desde la raíz; aquí, una cadena más larga —o
    un ciclo, que no termina nunca— se denuncia en vez de cortarse.
    """
    cadena = [nodo]
    actual = nodo
    while actual.padre_id is not None:
        if len(cadena) > TOPE_DE_PROFUNDIDAD:
            raise ValueError(
                f"la partida {nodo.partida_id} pasa de {TOPE_DE_PROFUNDIDAD} saltos "
                f"hasta su raiz (cadena demasiado honda o ciclo)"
            )
        padre = por_id.get(actual.padre_id)
        if padre is None:
            raise ValueError(
                f"la partida {nodo.partida_id} cuelga de un padre inexistente "
                f"({actual.padre_id}, padre de {actual.partida_id})"
            )
        cadena.append(padre)
        actual = padre
    cadena.reverse()
    return cadena


def _etiqueta(codigo: str, nombre: str | None) -> str:
    """`código · nombre`, o solo el código si el nombre es nulo (como el
    `c || COALESCE(' · ' || nombre, '')` de la vista)."""
    if nombre is None:
        return codigo
    return f"{codigo}{SEPARADOR_DE_ETIQUETA}{nombre}"


def escalones(
    nodos: Iterable[NodoArbol], niveles: int = 6
) -> dict[int, tuple[str | None, ...]]:
    """R1-R3: por `partida_id`, las `niveles` etiquetas `código · nombre`.

    El código del escalón `k` es el segmento `k` de `ruta_capitulos`; el nombre,
    la descripción del ancestro de profundidad `k-1` por `capitulo_padre_id`
    (la propia partida en su último escalón). `None` si la rama no llega.
    """
    lista = list(nodos)
    por_id = {n.partida_id: n for n in lista}
    resultado: dict[int, tuple[str | None, ...]] = {}
    for nodo in lista:
        codigos = nodo.ruta.split(SEPARADOR_DE_RUTA)
        nombres = [a.descripcion for a in _cadena(nodo, por_id)]
        fila: list[str | None] = []
        for k in range(niveles):
            if k >= len(codigos):
                fila.append(None)
            else:
                nombre = nombres[k] if k < len(nombres) else None
                fila.append(_etiqueta(codigos[k], nombre))
        resultado[nodo.partida_id] = tuple(fila)
    return resultado


def nombre_fundido(nombres: Iterable[str | None]) -> str | None:
    """R6: los nombres distintos, ordenados por punto de código y unidos por
    « / ». Los nulos no cuentan; sin ninguno, `None` (como `string_agg`).

    El orden por punto de código es el de `COLLATE "C"`: «É» va tras «Z» y las
    mayúsculas antes que las minúsculas. No depende del idioma del servidor.
    """
    distintos = sorted({n for n in nombres if n is not None})
    if not distintos:
        return None
    return SEPARADOR_DE_NOMBRES.join(distintos)


def _segmento(codigos: list[str], k: int, respaldo: str) -> str:
    """`COALESCE(NULLIF(split_part(ruta, ' > ', k+1), ''), respaldo)`."""
    return codigos[k] if k < len(codigos) and codigos[k] != "" else respaldo


def catalogo_ci(
    nodos: Iterable[NodoArbol],
) -> dict[tuple[int, str, str], tuple[str, str]]:
    """R5-R6: `(obra, grupo_cod, subcategoria_cod) -> (grupo_nombre,
    subcategoria_nombre)` de las partidas de categoría CI.

    El grupo es el segundo segmento de la ruta (`'CI'` si no lo hay) y su nombre,
    el de los nodos REALES de nivel 1 de las partidas del grupo (la propia raíz
    para una partida de nivel 0). La subcategoría, el tercer segmento
    (`'(sin detalle)'` si no lo hay) con los nodos de nivel 2. Varios nombres
    distintos se funden (D2); sin nombre, se repite el código.
    """
    lista = list(nodos)
    por_id = {n.partida_id: n for n in lista}

    grupos: dict[tuple[int, str], list[str | None]] = {}
    subcategorias: dict[tuple[int, str, str], list[str | None]] = {}
    for nodo in lista:
        if nodo.categoria != "CI":
            continue
        codigos = nodo.ruta.split(SEPARADOR_DE_RUTA)
        grupo_cod = _segmento(codigos, 1, GRUPO_SIN_ESCALON)
        sub_cod = _segmento(codigos, 2, SIN_DETALLE)
        cadena = _cadena(nodo, por_id)
        grupo_nodo = cadena[1] if len(cadena) > 1 else cadena[0]
        grupos.setdefault((nodo.obra_id, grupo_cod), []).append(grupo_nodo.descripcion)
        sub_nombres = subcategorias.setdefault((nodo.obra_id, grupo_cod, sub_cod), [])
        if len(cadena) > 2:
            sub_nombres.append(cadena[2].descripcion)

    catalogo: dict[tuple[int, str, str], tuple[str, str]] = {}
    for (obra, grupo_cod, sub_cod), sub_nombres in subcategorias.items():
        grupo_nombre = nombre_fundido(grupos[(obra, grupo_cod)])
        if sub_cod == SIN_DETALLE:
            sub_nombre: str | None = SIN_DETALLE
        else:
            sub_nombre = nombre_fundido(sub_nombres)
        catalogo[(obra, grupo_cod, sub_cod)] = (
            grupo_cod if grupo_nombre is None else grupo_nombre,
            sub_cod if sub_nombre is None else sub_nombre,
        )
    return catalogo
