# tests/test_f177_diccionario.py
"""
F-177 · Lo que se publica de la clase del albarán: la CLI (R13), la hipótesis
H31 y la receta (R21, R22), las fichas (R23), `00_global.yaml` (R24) y el
glosario (R25).

Sin red ni base: leen los YAML del árbol y llaman al comando de la CLI con un
cliente de Postgres de mentira.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from etl_sigrid.domain import clase_albaran as cla
from etl_sigrid.infrastructure.config import hipotesis_caja_yaml as lector

RAIZ = Path(__file__).resolve().parents[1]
DICC = RAIZ / "config" / "diccionario"
RUTA_HIPOTESIS = RAIZ / "config" / "hipotesis_caja.yaml"


def _yaml(nombre: str) -> dict:
    return yaml.safe_load((DICC / nombre).read_text(encoding="utf-8"))


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto or "").strip()


def _ficha(esquema: str, objeto: str) -> dict:
    fichas = _yaml(f"{esquema}.yaml")["objetos"]
    assert objeto in fichas, f"falta la ficha de {esquema}.{objeto}"
    return fichas[objeto]


def _columna(esquema: str, objeto: str, columna: str):
    columnas = _ficha(esquema, objeto).get("columnas") or {}
    assert columna in columnas, f"{esquema}.{objeto} no describe `{columna}`"
    return columnas[columna]


# ===========================================================================
# R13 · la CLI dice que el listado no lleva previsiones ni reimputaciones
# ===========================================================================


class _Cursor:
    def __init__(self) -> None:
        self._n = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, *_args, **_kw) -> None:
        self._n += 1

    def fetchall(self):
        return [("AC26/0001", "ALBARAN", None, "0999", "PROVEEDOR", None,
                 100.0, 100.0, 10)]

    def fetchone(self):
        return (1, 100.0)


class _Conexion:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def cursor(self):
        return _Cursor()


class _Pg:
    def connection(self):
        return _Conexion()


def test_f177_r13_la_ayuda_lo_dice() -> None:
    import main

    salida = CliRunner().invoke(main.inspect_albaranes_sin_facturar, ["--help"]).output
    assert "no incluye previsiones (PREV) ni reimputaciones (IMPU)" in _plano(salida)


def test_f177_r13_la_cabecera_de_la_salida_lo_dice(monkeypatch) -> None:
    import main

    monkeypatch.setattr(main, "_get_pg", lambda: _Pg())
    resultado = CliRunner().invoke(main.inspect_albaranes_sin_facturar, [])
    assert resultado.exit_code == 0, resultado.output
    assert ("=== Albaranado sin facturar (sin IVA; sin previsiones ni reimputaciones) ==="
            in resultado.output)


# ===========================================================================
# R21 · H31 y los textos de H20 y H27
# ===========================================================================


def _catalogo() -> dict:
    leido = lector.cargar_hipotesis_caja(RUTA_HIPOTESIS)
    assert leido.errores == []
    return {h.codigo: h for h in leido.catalogo}


def _texto(h) -> str:
    return _plano(f"{h.descripcion} {h.fuente_defecto}")


def test_f177_r21_son_31() -> None:
    assert list(_catalogo()) == [f"H{n:02d}" for n in range(1, 32)]


def test_f177_r21_h31_la_prevision_viva() -> None:
    h = _catalogo()["H31"]
    assert (h.sentido, h.unidad, h.valor_defecto) == ("PAGO", "OPCION", "COMO_ALBARAN")
    assert tuple(h.opciones) == ("COMO_ALBARAN", "EXCLUIR")
    assert h.ingrediente == "tesoreria.previsiones_vivas_neto"
    assert h.validado is False and h.admite_obra is True
    assert h.paso_receta == "CARTERA"
    texto = _texto(h)
    for dato in ("previsiones vivas", "ya contado en el cierre", "5,16", "98,5 %",
                 "2026-12-25"):
        assert dato in texto, dato


@pytest.mark.parametrize("codigo", ["H20", "H27"])
def test_f177_r21_h20_y_h27_sin_previsiones_ni_reimputaciones(codigo: str) -> None:
    texto = _texto(_catalogo()[codigo])
    assert "previsiones" in texto and "reimputaciones" in texto, codigo
    assert "2026-12-25" in texto and "5,063" in texto, codigo


def test_f177_r21_h27_tambien_limita_las_previsiones() -> None:
    texto = _texto(_catalogo()["H27"])
    assert "H31" in texto and "4,303" in texto and "5,159" in texto


def test_f177_r21_la_cabecera_del_yaml_dice_31() -> None:
    texto = RUTA_HIPOTESIS.read_text(encoding="utf-8")
    assert "F-177" in texto.split("version: 1")[0]


# ===========================================================================
# R22 · el paso 7 de la receta
# ===========================================================================


def _receta() -> str:
    return _plano(_ficha("tesoreria", "hipotesis_caja")["descripcion"])


def _paso_7() -> str:
    texto = _receta()
    return texto[texto.index("7. CARTERA"):]


def test_f177_r22_la_receta_cuenta_31() -> None:
    texto = _receta()
    assert "las 31 hipotesis (H01-H31)" in texto
    assert "30 hipotesis" not in texto
    assert "(31)" in _plano(_ficha("tesoreria", "hipotesis_caja")["grano"])


def test_f177_r22_los_albaranes_ya_sin_previsiones_ni_reimputaciones() -> None:
    paso = _paso_7()
    assert ("`importe_pendiente_neto` de `tesoreria.albaranes_pendientes_neto`, ya sin "
            "previsiones ni reimputaciones") in paso


def test_f177_r22_las_previsiones_vivas_y_h31() -> None:
    paso = _paso_7()
    for trozo in (
        "`importe_prevision_neta` de `tesoreria.previsiones_vivas_neto`",
        "coste YA contado en el cierre, sin factura y sin pagar",
        "H31 `COMO_ALBARAN`",
        "a fin de `mes_prevision`",
        "H02 `OTRO`",
        "`tras_cierre`",
        "`EXCLUIR`",
        "declara su importe",
        "duplicar un pago",
    ):
        assert trozo in paso, trozo


# ===========================================================================
# R23 · las fichas de compras y tesoreria
# ===========================================================================


@pytest.mark.parametrize("objeto", ["albaranes", "albaran_lineas", "fact_compras_linea"])
def test_f177_r23_clase_albaran_con_sus_tres_valores(objeto: str) -> None:
    columna = _columna("compras", objeto, "clase_albaran")
    assert list(columna["valores"]) == list(cla.CLASES)
    assert "PREV" in _plano(columna["significado"]) and "IMPU" in _plano(columna["significado"])


def test_f177_r23_en_fact_compras_linea_nulo_fuera_de_albaranes() -> None:
    columna = _columna("compras", "fact_compras_linea", "clase_albaran")
    assert "CONTRATO" in _plano(columna.get("nulo_significa"))


COLUMNAS_VISTA = [
    "obra_id", "codigo_obra", "proveedor_id", "proveedor_nombre", "importe_previsto",
    "importe_anulado", "importe_prevision_viva", "num_albaranes", "fecha_primera_prevision",
    "fecha_ultima_prevision", "dias_desde_ultima_prevision", "empresa_id", "clave_obra",
]


def test_f177_r23_la_ficha_de_la_vista_de_previsiones_vivas() -> None:
    ficha = _ficha("compras", "v_previsiones_vivas")
    assert ficha["tipo"] == "vista"
    assert list(ficha["columnas"]) == COLUMNAS_VISTA
    texto = _plano(ficha["descripcion"])
    for dato in ("NEGATIVA", "R-ALBARAN-ABSURDO"):
        assert dato in texto, dato


#: Ciclo 1 de la review: cada cifra de la vista, con la consulta de la vista que la
#: reproduce. La columna va CON SIGNO: sumarla da 12,62; 13,50 es solo lo positivo.
CIFRAS_DE_LA_VISTA = (
    "sum(importe_prevision_viva)` da 12,62 M EUR",
    "`importe_prevision_viva > 0` dan 13,50",
    "139 filas negativas suman -0,88",
)


def test_f177_r23_las_cifras_de_la_vista_salen_de_la_vista() -> None:
    texto = _plano(_ficha("compras", "v_previsiones_vivas")["descripcion"])
    for trozo in CIFRAS_DE_LA_VISTA:
        assert trozo in texto, trozo
    # El 7,04 salio de un FIFO linea a linea por fecha: la vista no lo da.
    assert "7,04" not in texto


def test_f177_r25_la_nota_de_prevision_da_la_cifra_con_signo() -> None:
    nota = _plano(" ".join(_termino("prevision")["notas"]))
    assert "12,62 M€ sumando `importe_prevision_viva` con signo" in nota
    assert "13,50 solo las filas > 0" in nota
    assert "7,04" not in nota


def _doc_azure_apps() -> Path:
    """Junto al repositorio o a un ancestro: los worktrees viven en `.claude/worktrees/`."""
    for base in (RAIZ, *RAIZ.parents):
        candidato = base.parent / "azure-apps" / "datamart_seg_anual.md"
        if candidato.exists():
            return candidato
    return RAIZ.parent / "azure-apps" / "datamart_seg_anual.md"


DOC_AZURE_APPS = _doc_azure_apps()


@pytest.mark.skipif(not DOC_AZURE_APPS.exists(), reason="azure-apps no esta junto a este repositorio")
def test_f177_r23_azure_apps_da_la_cifra_de_la_vista() -> None:
    fila = next(linea for linea in DOC_AZURE_APPS.read_text(encoding="utf-8").splitlines()
                if linea.startswith("| `compras.v_previsiones_vivas` (nueva)"))
    assert "12,62 M€ sumando con signo" in fila and "13,50 solo las filas > 0" in fila
    assert "7,04" not in fila


def test_f177_r23_la_ficha_de_la_vista_sin_facturar() -> None:
    texto = _plano(_ficha("compras", "v_pbi_albaranes_sin_facturar")["descripcion"])
    for dato in ("clase_albaran", "NORMAL", "27,8", "300,9", "v_previsiones_vivas"):
        assert dato in texto, dato


def test_f177_r23_la_ficha_del_consumo_de_contrato() -> None:
    columna = _plano(_columna("compras", "v_pbi_contrato_consumo",
                              "importe_albaranado_sin_facturar")["significado"])
    assert "NORMAL" in columna and "8,20" in columna and "11,81" in columna


COLUMNAS_TABLA = [
    "obra_id", "empresa_id", "clave_obra", "proveedor_id", "contrato_id", "mes_prevision",
    "importe_previsto", "importe_anulado", "importe_compensado", "importe_prevision_neta",
    "meses_antiguedad", "tras_cierre",
]


def test_f177_r23_la_ficha_de_previsiones_vivas_neto() -> None:
    ficha = _ficha("tesoreria", "previsiones_vivas_neto")
    assert ficha["tipo"] == "tabla"
    assert list(ficha["columnas"]) == COLUMNAS_TABLA
    texto = _plano(ficha["descripcion"])
    for dato in ("H31", "5,188", "5,159", "No disponible para el perfil restringido"):
        assert dato in texto, dato


def test_f177_r23_la_ficha_de_albaranes_pendientes_neto() -> None:
    texto = _plano(_ficha("tesoreria", "albaranes_pendientes_neto")["descripcion"])
    for dato in ("F-177", "NORMAL", "previsiones_vivas_neto", "5,063"):
        assert dato in texto, dato


@pytest.mark.parametrize("objeto", ["hipotesis_caja", "hipotesis_caja_obra"])
def test_f177_r23_tesoreria_dice_31_y_no_30(objeto: str) -> None:
    ficha = _ficha("tesoreria", objeto)
    texto = _plano(f"{ficha['descripcion']} {ficha['grano']}")
    assert "31 hipotesis" in texto
    assert "30 hipotesis" not in texto


# ===========================================================================
# R24 · 00_global.yaml
# ===========================================================================


def test_f177_r24_version_95_con_su_nota() -> None:
    texto = (DICC / "00_global.yaml").read_text(encoding="utf-8")
    assert _yaml("00_global.yaml")["version"] == 95
    assert "# version 95 (F-177, 2026-12-25)" in texto


def _regla(codigo: str) -> dict:
    return next(r for r in _yaml("00_global.yaml")["reglas"] if r["codigo"] == codigo)


def test_f177_r24_r_caja_hipotesis_nombra_las_previsiones() -> None:
    regla = _regla("R-CAJA-HIPOTESIS")
    assert "tesoreria.previsiones_vivas_neto" in regla["ambito"]
    texto = _plano(regla["regla"])
    assert "`tesoreria.previsiones_vivas_neto`" in texto and "H31" in texto


def test_f177_r24_ninguna_regla_dura_nueva() -> None:
    """25 en el YAML el 2026-12-25 (24 publicadas y una `fuera_mcp`)."""
    codigos = [r["codigo"] for r in _yaml("00_global.yaml")["reglas"]]
    assert len(codigos) == 25, codigos


def test_f177_r24_el_orden_de_magnitud_del_pendiente_de_facturar() -> None:
    magnitudes = _yaml("00_global.yaml")["ordenes_de_magnitud"]
    fila = next(m for m in magnitudes if m["concepto"].startswith("Entregado y pendiente"))
    assert fila["valor_aproximado"] == 27800000
    assert "F-177" in _plano(fila["fuente"]) and "2026-12-25" in _plano(fila["fuente"])


@pytest.mark.parametrize("pregunta", ["P5", "P12"])
def test_f177_r24_p5_y_p12_saben_de_la_clase(pregunta: str) -> None:
    fila = next(p for p in _yaml("00_global.yaml")["preguntas_aceptacion"] if p["id"] == pregunta)
    texto = _plano(fila["respuesta_correcta"])
    assert "clase_albaran" in texto and "NORMAL" in texto, pregunta


# ===========================================================================
# R25 · el glosario
# ===========================================================================

TERMINOS = ("cierre_mensual", "prevision", "reimputacion")


def _termino(id_termino: str) -> dict:
    return _yaml("glosario.yaml")["terminos"][id_termino]


@pytest.mark.parametrize("id_termino", TERMINOS)
def test_f177_r25_sin_discrepancias_de_f177_y_con_nota(id_termino: str) -> None:
    termino = _termino(id_termino)
    assert not [d for d in termino.get("discrepancias") or [] if d.get("resuelve") == "F-177"]
    assert termino["contraste"] == "con_nota"
    notas = _plano(" ".join(termino.get("notas") or []))
    assert "clase_albaran" in notas, id_termino


@pytest.mark.parametrize("id_termino", TERMINOS)
def test_f177_r25_el_donde_usa_la_clase(id_termino: str) -> None:
    donde = _termino(id_termino)["donde"]
    assert any("clase_albaran" in (d.get("columnas") or []) for d in donde), id_termino


@pytest.mark.parametrize("id_termino", ["prevision", "reimputacion"])
def test_f177_r25_la_consulta_de_ejemplo_usa_la_clase(id_termino: str) -> None:
    consulta = _termino(id_termino)["consulta_ejemplo"]
    assert "clase_albaran" in consulta
    assert "referencia_proveedor" not in consulta and "LIKE" not in consulta.upper()


def test_f177_r25_donde_esta_la_prevision_viva_y_la_reimputacion_que_no_suma() -> None:
    prevision = _plano(" ".join(_termino("prevision")["notas"]))
    assert "compras.v_previsiones_vivas" in prevision
    assert "tesoreria.previsiones_vivas_neto" in prevision
    reimputacion = _plano(" ".join(_termino("reimputacion")["notas"]))
    assert "clase_albaran = 'REIMPUTACION' AND round(importe_neto, 2) <> 0" in reimputacion


@pytest.mark.parametrize("id_termino", TERMINOS)
def test_f177_r25_ningun_texto_literal_cambia(id_termino: str) -> None:
    """Los campos literales de Control de Costes, igual que en la base de la rama."""
    import subprocess

    base = subprocess.run(
        ["git", "show", "8c17212:config/diccionario/glosario.yaml"],
        capture_output=True, text=True, encoding="utf-8", cwd=RAIZ, check=False,
    )
    if base.returncode != 0:
        pytest.skip("sin el commit base en este clon")
    antes = yaml.safe_load(base.stdout)["terminos"][id_termino]
    ahora = _termino(id_termino)
    for campo in ("termino", "significado", "sinonimos_texto", "cuando", "trampas",
                  "fuente", "numero", "definicion"):
        assert ahora.get(campo) == antes.get(campo), (id_termino, campo)


def test_f177_r25_la_consulta_de_prevision_filtra_como_la_vista() -> None:
    """Ciclo 1 (observacion 5): la misma suma que `compras.v_previsiones_vivas`,
    con su filtro de tipo y el de `R-ALBARAN-ABSURDO`."""
    consulta = _plano(_termino("prevision")["consulta_ejemplo"])
    for trozo in ("a.clase_albaran = 'PREVISION'", "a.tipo_documento IN ('ALBARAN', 'PROFORMA')",
                  "abs(l.importe) < 1e8", "abs(l.importe_pendiente_facturar) < 1e8"):
        assert trozo in consulta, trozo
