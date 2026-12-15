# etl_sigrid/domain/ficha_obra.py
"""
La ficha por defecto de un código de obra: el oráculo puro (F-162).

En Sigrid la obra es POR EMPRESA: el mismo código existe una vez por empresa
(Ruesma, Porsan, cada UTE) y es la misma obra vista desde cada una, sin
consolidar. Desde F-162 `stg.obras` lleva TODAS las fichas y marca en
`es_por_defecto` la que se lee cuando la pregunta no dice empresa.

El criterio es del humano (2026-11-11): «en caso de duda, Construcciones Ruesma
por delante, salvo que se diga lo contrario; los datos deciden antes que la
duda». En orden, y solo en este orden:

1. La ficha de la empresa 1 (Construcciones Ruesma), si el código la tiene.
2. Más líneas de presupuesto (`raw.obrparpre`, contadas por ficha).
3. `tiemod` más reciente; sin `tiemod`, pierde (`DESC NULLS LAST`).
4. `ide` mayor, solo como desempate final.

«Si solo hay una ficha, esa» sale sola: con una ficha no hay nada que ordenar.
La marca de vigente de `raw.conext` (cod 15) NO interviene (D2, design §3.2).

`sql/stg/03_obras.sql` aplica el mismo orden en su `ROW_NUMBER()`; los tests
fijan que los dos van criterio a criterio y la sandbox, que dan lo mismo.

LOS CARGOS DE LA OBRA (F-166). Además de la ficha por defecto, aquí vive la
ÚNICA definición de quién es quién en una obra: los cuatro cargos de +DATOS
(`raw.conext`, campos extendidos del tipo de concepto 42, obra, definidos en
`defext` de Sigrid, que no se ingiere) y los dos que la ficha guarda en
columnas de `raw.obr`. `sql/maestro/01_obras.sql` publica su `ide` y
`sql/personal/07_obra_personas.sql` su nombre; los tests comparan los literales
de los dos ficheros con estos mapas (R6).

Los códigos `'5'` y `'10'` existen TAMBIÉN en el tipo 33 (recursos: «Recurso
Asociado» y «Franquicia Horas»): un `conext` con esos códigos solo es un cargo
si su `conide` es una obra.

Sin dependencias: dominio puro.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

#: `con.emp` de Construcciones Ruesma.
EMPRESA_RUESMA = 1

#: Los criterios, en el orden en que deciden. El `ORDER BY` del SQL los sigue uno a uno.
CRITERIOS = ("empresa_ruesma", "num_lineas", "tiemod", "obra_id")


@dataclass(frozen=True, slots=True)
class FichaObra:
    """Una ficha de obra (`raw.obr JOIN raw.con`) con lo que decide el criterio."""

    obra_id: int
    codigo_obra: str
    empresa_id: int | None
    num_lineas: int = 0
    tiemod: float | None = None


def clave_por_defecto(ficha: FichaObra) -> tuple:
    """Clave de orden de `ficha` dentro de su código: la MENOR es la por defecto.

    Un `empresa_id` nulo no es Ruesma, igual que `CASE WHEN empresa_id = 1` en SQL.
    """
    return (
        0 if ficha.empresa_id == EMPRESA_RUESMA else 1,
        -ficha.num_lineas,
        ficha.tiemod is None,
        -(ficha.tiemod or 0.0),
        -ficha.obra_id,
    )


def ficha_por_defecto(fichas: Iterable[FichaObra]) -> FichaObra:
    """La ficha por defecto de un código.

    Lanza `ValueError` si no hay fichas o si mezclan códigos: el criterio se
    aplica DENTRO de un código, nunca entre códigos distintos.
    """
    lista = list(fichas)
    if not lista:
        raise ValueError("sin fichas no hay ficha por defecto")
    codigos = {f.codigo_obra for f in lista}
    if len(codigos) > 1:
        raise ValueError(f"fichas de códigos distintos: {sorted(codigos)}")
    return min(lista, key=clave_por_defecto)


# ---------------------------------------------------------------------------
# F-166 · Los cargos de la obra
# ---------------------------------------------------------------------------

#: Código de campo extendido de OBRA (+DATOS, `defext` tipo 42) → cargo. El
#: código del campo extendido no entra en el criterio de la ficha por defecto
#: (F-162, R6): solo dice quién ocupa cada cargo.
#: El `'15'` (versión de planificación para el informe) NO es un cargo: ya se
#: publica como `stg.version_master_vigente` (D7). Inmutable.
CARGOS_CAMPO_EXTENDIDO: Mapping[str, str] = MappingProxyType({
    "25": "DELEGADO",
    "20": "JEFE_GRUPO",
    "5": "JEFE_ADMINISTRACION",
    "10": "ADMINISTRATIVO_OBRA",
})

#: Columna de `raw.obr` → cargo: el agente comercial (`con` tipo 7) y el técnico
#: responsable (`con` tipo 43). Inmutable.
CARGOS_FICHA: Mapping[str, str] = MappingProxyType({
    "ageide": "AGENTE_COMERCIAL",
    "empide": "TECNICO_RESPONSABLE",
})


def cargo_de_campo_extendido(cod: str) -> str | None:
    """El cargo del código de campo extendido de obra `cod`, o `None`.

    Limpia los ESPACIOS de los dos lados, y solo los espacios, como el `BTRIM`
    del SQL (sin segundo argumento), y compara TEXTO: `'05'` no es `'5'`. Cualquier código fuera de
    `CARGOS_CAMPO_EXTENDIDO` (el `'15'` de la versión incluido) da `None`. No
    sabe de qué tipo de concepto viene `cod`: filtrar por obra es cosa del que
    lee los campos extendidos (en el tipo 33, `'5'` y `'10'` son otra cosa).
    """
    return CARGOS_CAMPO_EXTENDIDO.get(cod.strip(" "))
