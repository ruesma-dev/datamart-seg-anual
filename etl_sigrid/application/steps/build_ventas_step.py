# etl_sigrid/application/steps/build_ventas_step.py
"""
Step que materializa los esquemas `ventas` y `ventas_restringida` (F-040).

Encadena los archivos SQL en orden:
    00_guarda_entrada.sql  - F-169: la guarda R31 (`raw.cypcyp` y
                             `retenciones.apuntes_contables_cliente`), antes
                             de que ningun sub-paso tire nada
    00_setup.sql           - los dos esquemas y las funciones locales (fecha,
                             CIF normalizado, persona física, CIF válido y
                             clase de recargo, con los literales del dominio)
    01_clientes.sql        - `clientes` (el CIF de la persona física a NULL)
    02_facturas.sql        - `facturas`, `factura_lineas` y `factura_recargos`
    03_certificaciones.sql - `certificaciones` y `certificacion_recargos`
    04_enlace.sql          - `certificacion_factura` y `cobertura_enlace`
    04b_cobro_agrupado.sql - F-169: lo cobrado por AGR y DIV, atribuido a las
                             facturas de sus originales por `raw.cypcyp`
                             (`cobro_agrupado_factura`)
    05_vistas.sql          - las vistas del cobro, el seguimiento y el contraste
    06_restringida.sql     - `ventas_restringida`: lo personal del cliente
    06b_retencion_cliente.sql - F-104: la retencion de cliente factura a
                             factura (`retencion_factura`; desde F-169, con lo
                             de sus AGR y DIV)
    06c_contraste.sql      - F-160: el contraste producido / certificado /
                             facturado de todas las obras (`contraste_partida`,
                             `contraste_contrato`, `contraste_obra` y las dos
                             vistas de cobertura)
    06d_conciliacion_retencion.sql - F-169: la retencion de cliente conciliada
                             partida a partida (`retencion_conciliacion`) y por
                             cuenta, cliente y obra (`retencion_cuenta`,
                             `v_retencion_cliente`, `v_retencion_obra`)
    06e_contratos.sql      - F-099: los contratos de obra con el cliente
                             (`contratos`) y sus cinco pestañas
    06f_partida_contrato.sql - F-099: el contrato de cada partida
                             (`partida_contrato`) y la venta por contrato
                             (`v_venta_contrato`)
    06g_documento_adjuntos.sql - F-099: el contrato firmado y las adendas de
                             cada obra (`documento_adjuntos`)
    07_guardas.sql         - la guarda R24/R25 (recuentos, base, recargos y
                             nada personal en `ventas`), las igualdades del
                             contraste (F-160, R21) y los recuentos de los
                             contratos (F-099, R20)

Las tablas solo leen `raw` (y `maestro.centros_coste`, una vista de SQL puro
sobre `raw`, y lo que este mismo paso acaba de construir). Las VISTAS de
`05_vistas.sql` leen `tesoreria` en tiempo de consulta: no hace falta que
`build_tesoreria` se haya construido antes, solo que sus tablas existan. Por
eso `depends_on = ["ingest_raw"]`.

F-104: `06b_retencion_cliente.sql` LEE `retenciones` (`cuentas_cliente`,
`movimientos`, `v_cuadre_cliente`) de la MISMA noche: `build_retenciones` corre
antes en `run-all` por su POSICION en `build_pipeline_steps`, y NO se declara
en `depends_on` a proposito (precedente de `build_retenciones_step`): un fallo
de `retenciones` no debe dejar sin construir `ventas`. Si esa noche falla, se
leen sus tablas de la anterior; si ni existen, la guarda de `06b` tumba el
sub-paso con su nombre antes de borrar nada. Son TABLAS, no vistas, porque
`retenciones/01_movimientos.sql` tira la suya con CASCADE cada noche.

F-169: `04b_cobro_agrupado.sql` lee `raw.cypcyp` (las agrupaciones y divisiones
de efectos, que ingiere `ingest_raw`) y `tesoreria.fn_serie`, y
`06d_conciliacion_retencion.sql` lee de `retenciones` lo mismo que `06b` mas
`apuntes_contables_cliente`, tambien por POSICION. Si falta `raw.cypcyp` o
`retenciones.apuntes_contables_cliente`, la guarda R31 de `00_guarda_entrada.sql`
(el PRIMER sub-paso, decision (b) del humano, 2026-12-11) tumba el paso con los
dos nombres antes de que `01`-`04` tiren nada: las vistas de `05` de la noche
anterior sobreviven. `04b` y `06d` repiten la guarda en cabeza (defensa en
profundidad).

F-160: `06c_contraste.sql` LEE `stg` (`presupuesto`, `fases`) y `mart`
(`fact_seguimiento_mensual`) de la MISMA noche, tambien por POSICION en
`run-all` (`build_stg` y `build_mart` corren antes) y sin declararlos en
`depends_on`, por el mismo motivo: si esas capas fallan, se leen sus tablas de
la noche anterior; si no existen, su guarda de entrada tumba el sub-paso
`contraste` con el nombre de lo que falta antes de borrar nada.

F-099: `06f_partida_contrato.sql` lee `stg.partidas` y `stg.presupuesto` igual,
por POSICION y con su guarda de cabeza; las tablas de `raw` que leen `06e`-`06g`
(nueve nuevas en la ingesta) las vigila la guarda R10 de `00_guarda_entrada.sql`
antes de tirar nada.

POR QUÉ ES UN ESQUEMA MÓDULO (patrón de `postventa` y `contabilidad`): **ningún
paso declara `build_ventas` en su `depends_on`**, así que si falla la nocturna
continúa y termina, y `R-FRESCURA` avisa de que sus dos esquemas vienen de una
noche anterior. Y los permisos se dan POR ESQUEMA: lo personal del cliente
vive en `ventas_restringida` para darlo solo al perfil total (D2, D6).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config.settings import Settings
from etl_sigrid.application.steps.base import PipelineStep
from etl_sigrid.domain.entities import StepResult, StepStatus
from etl_sigrid.infrastructure.logging_config import get_logger
from etl_sigrid.infrastructure.postgres.client_factory import build_postgres_client

logger = get_logger(__name__)

#: Donde viven los dieciséis SQL del módulo.
DIR_SQL_VENTAS: Path = (
    Path(__file__).resolve().parents[2] / "infrastructure" / "postgres" / "sql" / "ventas"
)


@dataclass(slots=True, frozen=True)
class _SubStep:
    name: str
    sql_file: str
    target_schema: str | None = None
    target_table: str | None = None


#: Los dieciséis ficheros SQL, EN ORDEN, y de qué tabla se cuentan filas. Es DATO,
#: como en `build_postventa_step`: sustituirlo en un test es lo que permite
#: ejercitar el recuento. `guarda_entrada`, `setup`, `vistas` y `guardas` no
#: cuentan filas.
SUB_PASOS: tuple[_SubStep, ...] = (
    # F-169 (R31, decision (b) del humano): antes de que nada se tire
    _SubStep(name="guarda_entrada", sql_file="00_guarda_entrada.sql"),
    _SubStep(name="setup", sql_file="00_setup.sql"),
    _SubStep(name="clientes", sql_file="01_clientes.sql",
             target_schema="ventas", target_table="clientes"),
    _SubStep(name="facturas", sql_file="02_facturas.sql",
             target_schema="ventas", target_table="facturas"),
    _SubStep(name="certificaciones", sql_file="03_certificaciones.sql",
             target_schema="ventas", target_table="certificaciones"),
    _SubStep(name="enlace", sql_file="04_enlace.sql",
             target_schema="ventas", target_table="certificacion_factura"),
    # F-169: antes de las vistas, que leen lo atribuido (v_factura_cobro)
    _SubStep(name="cobro_agrupado", sql_file="04b_cobro_agrupado.sql",
             target_schema="ventas", target_table="cobro_agrupado_factura"),
    _SubStep(name="vistas", sql_file="05_vistas.sql"),
    _SubStep(name="restringida", sql_file="06_restringida.sql",
             target_schema="ventas_restringida", target_table="clientes_contacto"),
    # F-104: antes de la guarda, que asi ve tambien sus columnas
    _SubStep(name="retencion_cliente", sql_file="06b_retencion_cliente.sql",
             target_schema="ventas", target_table="retencion_factura"),
    # F-160: el contraste, tambien antes de la guarda (sus igualdades, R21)
    _SubStep(name="contraste", sql_file="06c_contraste.sql",
             target_schema="ventas", target_table="contraste_obra"),
    # F-169: la conciliacion de la retencion de cliente, antes de la guarda
    _SubStep(name="conciliacion_retencion", sql_file="06d_conciliacion_retencion.sql",
             target_schema="ventas", target_table="retencion_conciliacion"),
    # F-099: los contratos de obra, sus partidas y sus adjuntos, antes de la
    # guarda (sus recuentos, R20)
    _SubStep(name="contratos", sql_file="06e_contratos.sql",
             target_schema="ventas", target_table="contratos"),
    _SubStep(name="partida_contrato", sql_file="06f_partida_contrato.sql",
             target_schema="ventas", target_table="partida_contrato"),
    _SubStep(name="documento_adjuntos_venta", sql_file="06g_documento_adjuntos.sql",
             target_schema="ventas", target_table="documento_adjuntos"),
    _SubStep(name="guardas", sql_file="07_guardas.sql"),
)


class BuildVentasStep(PipelineStep):
    """Construye `ventas` (general) y `ventas_restringida` (lo personal del cliente)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def name(self) -> str:
        return "build_ventas"

    @property
    def stage(self) -> str:
        return "build_aux"

    @property
    def depends_on(self) -> list[str]:
        # Las tablas solo leen `raw`; las vistas leen `tesoreria` al consultar.
        # F-104: `06b` lee `retenciones` de la misma noche por POSICION en
        # `run-all`; no se declara `build_retenciones` (ver el docstring).
        # F-160: `06c` lee `stg` y `mart` igual; tampoco se declaran.
        # F-169: `04b` y `06d` leen `raw.cypcyp` y `retenciones` igual.
        # F-099: `06f` lee `stg` igual.
        return ["ingest_raw"]

    def run(self) -> StepResult:
        result = self._new_result()
        pg = build_postgres_client(self._settings)

        total_rows = 0
        for sub in SUB_PASOS:
            sql_path = DIR_SQL_VENTAS / sub.sql_file
            if not sql_path.exists():
                result.status = StepStatus.FAILED
                result.error_message = f"SQL file no encontrado: {sql_path}"
                result.finished_at = datetime.utcnow()
                return result

            t0 = datetime.utcnow()
            try:
                pg.execute_sql_file(sql_path)
            except Exception as e:  # captura amplia a propósito: el fallo sale
                # con el nombre del sub-paso y la cifra de la guarda (R25)
                duration = (datetime.utcnow() - t0).total_seconds()
                logger.error(
                    "ventas_substep_failed",
                    sub_step=sub.name, duration_s=duration, exc_info=True,
                )
                result.status = StepStatus.FAILED
                result.error_message = f"Fallo en {sub.name}: {e}"
                result.finished_at = datetime.utcnow()
                return result

            rows = 0
            if sub.target_schema and sub.target_table:
                rows = pg.count_rows(sub.target_schema, sub.target_table)
                total_rows += rows
            logger.info(
                "ventas_substep_done",
                sub_step=sub.name, rows=rows,
                duration_s=round((datetime.utcnow() - t0).total_seconds(), 2),
            )

        result.status = StepStatus.SUCCESS
        result.rows_processed = total_rows
        result.finished_at = datetime.utcnow()
        return result
