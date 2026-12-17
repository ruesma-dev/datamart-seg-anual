# tests/test_f160_pipeline.py
"""F-160 · El sub-paso `contraste` de `build_ventas` (R19), sin red ni BBDD.

`06c_contraste.sql` corre tras `retencion_cliente` y antes de `guardas` (que así
ve también sus columnas y sus igualdades, R21-R22), cuenta filas de
`ventas.contraste_obra` y NO cambia el `depends_on`: lee `stg` y `mart` de la
misma noche por POSICIÓN en `run-all`, como `06b` lee `retenciones`.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tests.test_f040_pipeline import _PgFalso


def test_f160_r19_contraste_tras_retencion_cliente_y_antes_de_guardas() -> None:
    from etl_sigrid.application.steps import build_ventas_step

    nombres = [s.name for s in build_ventas_step.SUB_PASOS]
    i = nombres.index("contraste")
    assert nombres[i - 1] == "retencion_cliente"
    # F-169 mete `conciliacion_retencion` entre el contraste y la guarda, y
    # F-099 sus tres sub-pasos de contratos.
    assert nombres[i + 1:] == ["conciliacion_retencion", "contratos", "partida_contrato",
                               "documento_adjuntos_venta", "guardas"]
    sub = build_ventas_step.SUB_PASOS[i]
    assert sub.sql_file == "06c_contraste.sql"
    assert (sub.target_schema, sub.target_table) == ("ventas", "contraste_obra")
    assert (build_ventas_step.DIR_SQL_VENTAS / sub.sql_file).exists()


def test_f160_r19_depends_on_no_cambia() -> None:
    from etl_sigrid.application.steps.build_ventas_step import BuildVentasStep

    assert BuildVentasStep(SimpleNamespace()).depends_on == ["ingest_raw"]


def test_f160_r19_docstring_explica_la_lectura_por_posicion() -> None:
    from etl_sigrid.application.steps import build_ventas_step

    doc = build_ventas_step.__doc__ or ""
    assert "06c_contraste.sql" in doc and "F-160" in doc
    assert "stg" in doc and "mart" in doc and "POSICION" in doc


def test_f160_r19_el_paso_ejecuta_el_contraste_y_lo_cuenta(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from etl_sigrid.application.steps import build_ventas_step
    from etl_sigrid.application.steps.build_ventas_step import BuildVentasStep
    from etl_sigrid.domain.entities import StepStatus

    pg = _PgFalso()
    monkeypatch.setattr(build_ventas_step, "build_postgres_client", lambda _s: pg)
    resultado = BuildVentasStep(SimpleNamespace()).run()
    assert resultado.status == StepStatus.SUCCESS
    # F-169: 06d tras el contraste; F-099: 06e-06g delante de la guarda
    assert pg.ejecutados[-6:] == ["06c_contraste.sql", "06d_conciliacion_retencion.sql",
                                  "06e_contratos.sql", "06f_partida_contrato.sql",
                                  "06g_documento_adjuntos.sql", "07_guardas.sql"]
    assert pg.contados[-5] == ("ventas", "contraste_obra")


def test_f160_r20_un_fallo_del_contraste_sale_con_su_nombre(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from etl_sigrid.application.steps import build_ventas_step
    from etl_sigrid.application.steps.build_ventas_step import BuildVentasStep
    from etl_sigrid.domain.entities import StepStatus

    pg = _PgFalso(falla_en="06c_contraste.sql")
    monkeypatch.setattr(build_ventas_step, "build_postgres_client", lambda _s: pg)
    resultado = BuildVentasStep(SimpleNamespace()).run()
    assert resultado.status == StepStatus.FAILED
    assert resultado.error_message.startswith("Fallo en contraste: ")
    assert pg.ejecutados[-1] == "06c_contraste.sql", "la guarda no corre tras el fallo"
