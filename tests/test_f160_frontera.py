# tests/test_f160_frontera.py
"""F-160 · Lo que el contraste NO toca (R23, D6, D7, D8), sin red ni BBDD.

F-160 lee `stg`, `mart`, `raw` y lo que `build_ventas` acaba de construir, y
publica cinco objetos nuevos en `ventas`. No cambia la caja (`sql/tesoreria/`,
ni `tesoreria.fn_coeficientes` ni el coeficiente que la caja reaplica a la
venta: F-175), ni `stg` ni `mart` (la serie de la certificación por partida es
F-076), ni las certificaciones ni las vistas de F-040 (D6), ni el dominio de
la caja. El diff se mide contra la base común con `main` (`git merge-base`);
sin git o sin `main`, salta con aviso.

La comprobación del diff SOLO vigila mientras se trabaja en la rama de F-160
(`feature/F-160-*`): integrada F-160, las features siguientes pueden tocar lo
que aquí es intocable (F-175 cambia justo `tesoreria`), así que en cualquier
otra rama salta con el motivo.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
SQL = "etl_sigrid/infrastructure/postgres/sql"
INTOCABLES = (
    f"{SQL}/tesoreria",
    f"{SQL}/stg",
    f"{SQL}/mart",
    f"{SQL}/ventas/03_certificaciones.sql",
    f"{SQL}/ventas/05_vistas.sql",
    f"{SQL}/ventas/06b_retencion_cliente.sql",
    "etl_sigrid/domain/proyeccion_caja.py",
    "config/tables_sigrid.yaml",
    "etl_sigrid/infrastructure/postgres/grants.py",
    "infra/sql/02_roles.sql",
)


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", check=False,
    )


#: La frontera es de F-160 mientras se construye; no de quien venga detrás.
PREFIJO_RAMA = "feature/F-160-"


def _base_comun() -> str:
    if shutil.which("git") is None:
        pytest.skip("R23: sin git en el entorno, no se puede medir el diff")
    rama = _git("branch", "--show-current").stdout.strip()
    if not rama.startswith(PREFIJO_RAMA):
        pytest.skip(f"R23: solo vigila en la rama de F-160 (`{PREFIJO_RAMA}*`), no en "
                    f"`{rama or 'HEAD desacoplado'}`: integrada F-160, otras features "
                    f"pueden tocar lo que aquí es intocable")
    base = _git("merge-base", "main", "HEAD")
    if base.returncode != 0 or not base.stdout.strip():
        pytest.skip(f"R23: sin rama `main` con la que comparar ({base.stderr.strip()})")
    return base.stdout.strip()


@pytest.mark.parametrize("ruta", INTOCABLES)
def test_f160_r23_lo_intocable_existe(ruta: str) -> None:
    assert (RAIZ / ruta).exists(), ruta


def test_f160_r23_sin_diff_en_lo_intocable() -> None:
    """Ni commits de la rama ni cambios sin confirmar en el árbol de trabajo."""
    base = _base_comun()
    diff = _git("diff", "--name-only", base, "--", *INTOCABLES)
    assert diff.returncode == 0, diff.stderr
    assert diff.stdout.split() == [], f"F-160 no toca esto (R23): {diff.stdout.split()}"
    sin_seguimiento = _git("ls-files", "--others", "--exclude-standard", "--", *INTOCABLES)
    assert sin_seguimiento.stdout.strip() == "", sin_seguimiento.stdout


def test_f160_r23_ninguna_lectura_nueva_de_raw_en_la_ingesta() -> None:
    """Sin ingesta nueva: `coestr` y `ctride` ya se ingieren (F-150, F-097)."""
    texto = (RAIZ / "config" / "tables_sigrid.yaml").read_text(encoding="utf-8")
    assert "source_table: obrctr" in texto and "source_table: obrparpar" in texto
