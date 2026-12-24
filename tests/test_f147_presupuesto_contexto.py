# tests/test_f147_presupuesto_contexto.py
"""
F-147 · La puerta de tamaño del contexto del MCP (R17-R20).

`contexto_bbdd()` de `mcp-bbdd` se sirve ENTERO en cada conversación, antes de
la primera pregunta, y se queda en el historial de todos los mensajes
siguientes. Con la v58 eran ~86.000 caracteres. Esta puerta mide desde los
YAML —sin red ni BBDD— lo que se servirá entero, y falla si crece en silencio.

Qué se mide (R17), con la misma lectura que publica (`filas_contexto`):

* reglas publicables: `codigo + titulo + resumen`, y `regla + motivo` de las
  `entera`;
* enrutado: `esquema.objeto` y sus 2 primeras `ejemplos_preguntas`, por ficha
  recomendada (`MAX_PREGUNTAS_ENRUTADO`, contrato con `mcp-bbdd`);
* el `texto` de todas las filas de `_meta.diccionario_contexto`.

Qué NO se mide: los rótulos y epígrafes de `mcp-bbdd`, que son suyos y
constantes. El tope se fija sobre esta misma medida: compara igual con igual.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from etl_sigrid.domain import diccionario as dominio
from etl_sigrid.domain.diccionario import (
    HOLGURA_TRINQUETE,
    MAX_PREGUNTAS_ENRUTADO,
    PresupuestoContexto,
    presupuesto_contexto,
    veredicto_presupuesto,
)
from tests.test_f006_formato import _dicc, _ficha, _regla

#: EL TOPE de lo que `contexto_bbdd` sirve entero, en caracteres, con la
#: fórmula de R17. Solo baja (trinquete: R19 falla si sobra más de
#: `HOLGURA_TRINQUETE`). Historia, de la más reciente a la más antigua:
#:
#: * 41.760 · 2026-12-24, F-054 (diccionario v94 en el arbol), SUBIDO EXACTAMENTE
#:   lo medido (R16 de F-054): +260 sobre la medida de la v93 (40.575 -> 40.835),
#:   asi que la holgura del humano (+925) se conserva. Bloques 10.298 (+199: la
#:   convencion `glosario`, que manda buscar la jerga en `_meta.glosario`, que
#:   NO se sirve entero); enrutado 22.134 (+51: la ficha recomendada
#:   `_meta.glosario` con una sola pregunta corta); reglas 8.403 (+10: el
#:   `resumen` de `R-VENTA-COEFICIENTES` dice «Imp+Coe», no «lo facturado»).
#: * 41.500 · 2026-12-18, F-099, HOLGURA pedida por el humano («si sube el tope
#:   y dejale un poco mas»): la medida de la v93 es 40.575; el tope queda +925
#:   (2,3 %) por encima para que la proxima ficha recomendada no lo rompa.
#: * 40.575 · 2026-12-17, F-099 (diccionario v93 en el arbol), SUBIDO con
#:   motivo: los contratos de obra con el cliente (D1-D9 del humano).
#:   Enrutado 22.083 (+658: nueve fichas recomendadas nuevas de `ventas`,
#:   `contratos` con dos preguntas cortas y sus cinco pestanas,
#:   `partida_contrato`, `v_venta_contrato` y `documento_adjuntos` con una; sin
#:   ellas «que contratos tiene la obra X», «de que contrato es la partida» y
#:   «donde esta el contrato firmado» no llegan a ningun objeto). Recortadas de
#:   +1.213 a +658 antes de subir. Reglas 8.393 y bloques 10.099 sin cambio.
#: * 39.917 · 2026-12-16, F-176 (diccionario v92 en el arbol), SUBIDO con
#:   motivo: el historial de procesos de los efectos (D1-D7 del humano).
#:   Enrutado 21.425 (+264: dos fichas recomendadas nuevas,
#:   `tesoreria.efecto_procesos` y `tesoreria_restringida.efecto_procesos`, con
#:   dos preguntas cortas cada una; sin ellas «quien emitio el pagare X y
#:   cuando» acaba en `compras.documento_procesos`, que solo tiene la factura).
#:   Reglas 8.393 (los `resumen` no cambian) y bloques 10.099 sin cambio.
#: * 39.653 · 2026-12-14, F-166 (diccionario v91 en el arbol), SUBIDO con
#:   motivo: la ficha de obra completa (D1-D7 del humano). Enrutado 21.161
#:   (+106: una ficha recomendada nueva, `personal.obra_personas`, con dos
#:   preguntas cortas; sin ella «quien es el delegado de la obra X» acaba en
#:   `maestro.obras`, que solo tiene el identificador). La tercera pregunta de
#:   `maestro.obras` («Que obras hay en cada delegacion») no se sirve y no
#:   suma. Reglas 8.393 (los `resumen` no cambian) y bloques 10.099 sin cambio.
#: * 39.547 · 2026-12-11, F-169 (diccionario v89 en el arbol), SUBIDO con
#:   motivo: lo cobrado por AGR y DIV, atribuido, y la retencion de cliente
#:   conciliada (D3 y D6 del humano). Enrutado 21.055 (+187: tres fichas
#:   recomendadas nuevas con una pregunta corta cada una,
#:   `ventas.cobro_agrupado_factura`, `retencion_conciliacion` y
#:   `v_retencion_obra`; sin ellas «que facturas cobra el AGR X» y «por que no
#:   cuadra la retencion, partida a partida» no llegan a la tabla).
#:   `retenciones.apuntes_contables_cliente` y `raw.cypcyp` no son
#:   recomendadas y no suman. Reglas 8.393 (los `resumen` no cambian) y
#:   bloques 10.099 sin cambio.
#: * 39.360 · 2026-12-10, F-160 (diccionario v87 en el arbol), SUBIDO con
#:   motivo: el contraste producido / certificado de todas las obras (D1-D14
#:   del humano). Enrutado 20.868 (+622: cinco fichas recomendadas nuevas,
#:   `ventas.contraste_obra`, `contraste_contrato` y `contraste_partida` con dos
#:   preguntas cortas cada una y las dos vistas de cobertura con una; sin ellas
#:   «cuanto le queda por certificar a la obra X» acaba en
#:   `ventas.v_contraste_certificado_obra`, que solo cubre las obras de la caja
#:   y reaplica el coeficiente). Las cuatro funciones no son recomendadas y no
#:   suman. Reglas 8.393 (los `resumen` no cambian) y bloques 10.099 sin cambio.
#: * 38.739 · 2026-11-23, F-168 (diccionario v82 en el arbol), SUBIDO con
#:   motivo: el texto largo de la partida y del flujo de obra (D1-D9 del
#:   humano). Enrutado 20.246 (+220: dos fichas recomendadas nuevas,
#:   `stg.partida_texto` y `compras.v_linea_texto`, dos preguntas cortas cada
#:   una; sin ellas «que incluye la partida X» acaba en la descripcion corta de
#:   `stg.partidas`). `compras.linea_texto`, `compras.textos` y
#:   `descompuestos.textos` NO son recomendadas (se leen por la vista o desde
#:   las lineas) y no suman. Reglas 8.394 y bloques 10.099 sin cambio.
#: * 38.519 · 2026-11-20, F-127 (diccionario v81), SUBIDO con motivo: el
#:   mayor analitico (D1-D8 del humano). Reglas 8.394 (+18: `R-PERFILES`, que
#:   se sirve entera, dice que las cuentas de contrapartida de los trabajadores
#:   solo estan en `contabilidad_restringida.mayor_analitico`; su motivo pierde
#:   «Lo que falta, en cada ficha» para caber en sus 1.000), enrutado 20.026
#:   (+587: cinco fichas recomendadas nuevas, dos preguntas cortas cada una;
#:   sin ellas «saldo de la CP del recurso X en la obra Y» no llega a la tabla),
#:   bloques 10.099 sin cambio.
#: * 37.914 · 2026-11-19, F-104 (diccionario v80), SUBIDO con motivo: la
#:   retencion de cliente saneada (+558). Reglas 8.376 sin cambio, enrutado 19.439
#:   (seis fichas recomendadas nuevas, una pregunta corta cada una:
#:   `retenciones.cuentas_cliente`, `saldo_contable_cliente` y `v_cuadre_cliente`
#:   enrutan «cuenta de retencion del cliente», «retencion de clientes segun la
#:   contabilidad» y «que clientes no cuadran»; `ventas.retencion_factura`,
#:   `retencion_cuenta` y `v_retencion_cliente`, la explicacion por factura,
#:   por cuenta y por cliente), bloques 10.099 (la version y el orden de
#:   magnitud de cliente partido en dos: contabilidad y efectos).
#: * 37.356 · 2026-11-13, F-161 (diccionario v77), SUBIDO con motivo: el
#:   catalogo completo de versiones master (D5-D14 del humano). Reglas 8.376
#:   (`R-VERSION-MASTER` dice que solo rigen las de `tiene_reparto` y donde esta
#:   el ultimo cierre), enrutado 18.918 (cuatro fichas recomendadas nuevas,
#:   dos preguntas cortas cada una: `mart.v_master_version_partida` y
#:   `mart.master_importe_mensual` enrutan «cuanto es la version V» y «ultimo
#:   cierre frente a la temporal»; `stg.master_versiones` y `stg.v_master_lineas`
#:   son consultables por la regla de F-079), bloques 10.062 sin cambio.
#: * 37.042 · 2026-11-09, F-040 (diccionario v75), SUBIDO con motivo: el lado
#:   de ingresos, dos esquemas nuevos. Reglas 8.464 (+660: las nuevas
#:   `R-VENTAS-TRES-CIFRAS` y `R-VENTAS-RESTRINGIDA`, bloqueantes, con resumen,
#:   y `ventas` en `R-PERFILES`, que se sirve entera, y en `R-FRESCURA`),
#:   enrutado 18.516 (+1.337: catorce fichas recomendadas nuevas, once de
#:   `ventas` y tres de `ventas_restringida`, una o dos preguntas cada una: sin
#:   ellas «cuales son los diez mayores clientes» o «que certificaciones estan
#:   sin cobrar» no llegan a ningun objeto), bloques 10.062 (+792: las dos
#:   entradas de `esquemas`). Mismo orden que el alta de postventa (F-156).
#: * 34.253 · 2026-11-06, F-157 (diccionario v73 en el arbol), SUBIDO con
#:   motivo: la fase 0 repartida en el tiempo. Enrutado 17.179 (+197: dos
#:   fichas recomendadas nuevas de `stg`, `plan_mensual_fase0` con dos preguntas
#:   y `v_plan_mensual_fase0_cobertura` con una, ya acortadas: sin ellas «como
#:   reparte por meses la venta de hoy de la obra X» no llega a la tabla y el
#:   agente la busca en `stg.plan_mensual`); reglas 7.804 y bloques 9.270 sin
#:   cambio (`R-IMPORTE-MES` gana un objeto en su `ambito`, que no se sirve).
#: * 34.056 · 2026-11-05, F-156 review pasada 1 (v71 en el arbol), SUBIDO con
#:   motivo: la mascara de postventa es heuristica y la regla lo tiene que
#:   decir. Reglas 7.804 (+16: `R-POSTVENTA-RESTRINGIDA` deja de prometer «sin
#:   personas»), bloques 9.270 (+34: el esquema `postventa` igual), enrutado
#:   16.982 sin cambio.
#: * 34.006 · 2026-11-04, F-156 (diccionario v71 en el arbol), SUBIDO con
#:   motivo: postventa, dos esquemas nuevos. Reglas 7.788 (+364: la nueva
#:   `R-POSTVENTA-RESTRINGIDA`, bloqueante, con resumen, y el cuarto perfil en
#:   `R-PERFILES`, que se sirve entera), enrutado 16.982 (+1.561: trece fichas
#:   recomendadas nuevas, diez de `postventa` y tres de `postventa_restringida`,
#:   dos preguntas cada una: sin ellas «que incidencias tiene abiertas la obra X»
#:   no llega a ningun objeto), bloques 9.236 (+794: las dos entradas de
#:   `esquemas`).
#: * 31.287 · 2026-10-31, F-150 N17 (diccionario v67 en el arbol), SUBIDO con
#:   motivo: el coste pendiente por contrato de compra. Enrutado 15.421 (+158:
#:   la ficha recomendada nueva `tesoreria.devengo_pendiente_contrato_mes` y sus
#:   dos preguntas, que enrutan «que parte del coste pendiente va por contrato» y
#:   «a que proveedores pagara la obra X» a ella y no a H02 por categoria);
#:   reglas 7.424 y bloques 8.442 sin cambio.
#: * 31.129 · 2026-10-30, F-150 N14 (diccionario v64 en el arbol), SUBIDO con
#:   motivo: el saldo de partida. Enrutado 15.263 (+114: la ficha recomendada
#:   nueva `tesoreria.saldo_partida_obra` y sus dos preguntas, que enrutan
#:   «cuanto ha cobrado y pagado ya la obra X» a sus piezas y no a sumar la
#:   cartera a mano); reglas 7.424 y bloques 8.442 sin cambio.
#: * 31.015 · 2026-10-29, F-150 N11 (diccionario v64), SUBIDO con motivo: los
#:   albaranes netos por proveedor. Enrutado 15.149 (+151: la ficha recomendada
#:   nueva `tesoreria.albaranes_pendientes_neto` y sus dos preguntas, que enrutan
#:   «cuanto queda de verdad por facturar de albaranes en la obra X» lejos de la
#:   vista de compras, que suma 56,9 M EUR donde quedan 8,76); reglas 7.424 y
#:   bloques 8.442 sin cambio (el `resumen` de `R-CAJA-HIPOTESIS` no cambia). La
#:   v63 medía 30.864.
#: * 30.873 · 2026-10-25, F-140 (diccionario v62), SUBIDO con motivo: los
#:   ingredientes de la caja. Reglas 7.431 (+325: `R-CAJA-HIPOTESIS`, bloqueante,
#:   con resumen: sin ella el agente da una caja sin declarar sus hipotesis),
#:   enrutado 15.000 (+1.099: nueve fichas recomendadas nuevas de `tesoreria`,
#:   dos preguntas cada una, que son las que enrutan «que caja necesitara la
#:   obra X»), bloques 8.442 (-9). La v61 medía 29.458.
#: * 29.504 · 2026-10-22, F-147 T12-T15 (diccionario v59): reglas 7.107 (20
#:   publicadas; `R-PERFILES` entera), enrutado 13.901 (114 fichas, 2 preguntas
#:   cada una como mucho), bloques 8.496 (`esquemas` 5.931). Antes de F-147,
#:   con la misma fórmula y lo que servía el MCP de entonces (reglas enteras,
#:   todas las preguntas): 78.057.
#: * 29.787 · 2026-10-22, F-147 T5: PROVISIONAL, la medida de T2 sobre la v58
#:   (sin resúmenes todavía: reglas 2.233, enrutado 13.886, bloques 13.668).
PRESUPUESTO_MAX = 41_760


def _medir(dicc) -> PresupuestoContexto:
    """La medida con la MISMA función que publica los bloques (no otra lectura)."""
    from etl_sigrid.infrastructure.postgres.diccionario_sql import filas_contexto

    return presupuesto_contexto(dicc, [fila[3] for fila in filas_contexto(dicc)])


def _diccionario_real():
    from tests.test_f006_publicacion import _diccionario_real as real

    return real()[0]


# ---------------------------------------------------------------------------
# R17 · Qué se mide
# ---------------------------------------------------------------------------


def test_f147_r17_el_enrutado_son_dos_preguntas_por_objeto() -> None:
    """D8: el número es contrato con `mcp-bbdd` (lo recorta su F-029)."""
    assert MAX_PREGUNTAS_ENRUTADO == 2


def test_f147_r17_las_reglas_cuentan_resumen_y_las_enteras_todo() -> None:
    resumen = _regla("R-A", titulo="Tit A", resumen="r" * 50)
    entera = _regla("R-BB", titulo="Tit B", resumen="s" * 60, regla="x" * 70, motivo="y" * 80)
    entera = replace(entera, entrega="entera")
    fuera = replace(_regla("R-CCC", resumen="t" * 90, regla="z" * 500), entrega="fuera_mcp")

    medida = presupuesto_contexto(_dicc(fichas=[], reglas=[resumen, entera, fuera]), [])

    assert medida.reglas == (3 + 5 + 50) + (4 + 5 + 60 + 70 + 80)
    assert medida.enrutado == 0 and medida.bloques == 0


def test_f147_r17_el_enrutado_cuenta_clave_y_dos_primeras_de_las_recomendadas() -> None:
    preguntas = ("p" * 30, "q" * 31, "r" * 32)
    recomendada = _ficha(objeto="uno", ejemplos_preguntas=preguntas)
    otra = _ficha(objeto="dos", ejemplos_preguntas=("s" * 40,))
    no_recomendada = _ficha(
        objeto="tres", consumo_recomendado=False, ejemplos_preguntas=("t" * 50,)
    )

    medida = presupuesto_contexto(
        _dicc(fichas=[recomendada, otra, no_recomendada], reglas=[]), []
    )

    assert medida.enrutado == (len("mart.uno") + 30 + 31) + (len("mart.dos") + 40)


def test_f147_r17_los_bloques_cuentan_su_texto_entero() -> None:
    medida = presupuesto_contexto(_dicc(fichas=[], reglas=[]), ["abc", "de", ""])

    assert medida.bloques == 5
    assert medida.total == 5


def test_f147_r17_el_total_es_la_suma_de_las_tres_partes() -> None:
    assert PresupuestoContexto(reglas=1, enrutado=20, bloques=300).total == 321


# ---------------------------------------------------------------------------
# R18, R19 · El veredicto de la puerta
# ---------------------------------------------------------------------------


def test_f147_r18_por_encima_del_tope_dice_cuanto_sobra_y_el_desglose() -> None:
    medida = PresupuestoContexto(reglas=6_000, enrutado=14_000, bloques=9_000)

    mensaje = veredicto_presupuesto(medida, tope=28_500)

    assert mensaje is not None
    # Exacto: un «"500" in mensaje» lo daba por bueno también con 57.500 (el
    # superviviente 18 de la campaña de mutación, `total + tope`).
    assert "sobran 500 (" in mensaje, "cuánto sobra"
    for parte, cifra in (("reglas", "6000"), ("enrutado", "14000"), ("bloques", "9000")):
        assert parte in mensaje and cifra in mensaje.replace(".", ""), mensaje


def test_f147_r18_en_el_tope_justo_pasa() -> None:
    medida = PresupuestoContexto(reglas=1, enrutado=2, bloques=3)

    assert veredicto_presupuesto(medida, tope=6) is None


def test_f147_r19_con_mas_holgura_que_la_permitida_pide_bajar_el_tope() -> None:
    medida = PresupuestoContexto(reglas=0, enrutado=0, bloques=10_000)

    mensaje = veredicto_presupuesto(medida, tope=10_000 + HOLGURA_TRINQUETE + 1)

    assert mensaje is not None and "baja" in mensaje.lower(), mensaje
    assert "10000" in mensaje.replace(".", ""), "dice a cuánto bajarlo"


def test_f147_r19_la_holgura_justa_pasa() -> None:
    medida = PresupuestoContexto(reglas=0, enrutado=0, bloques=10_000)

    assert veredicto_presupuesto(medida, tope=10_000 + HOLGURA_TRINQUETE) is None
    assert HOLGURA_TRINQUETE == 1_000


# ---------------------------------------------------------------------------
# R20 · Un bloque nuevo del contexto cuenta solo
# ---------------------------------------------------------------------------


def test_f147_r20_un_bloque_nuevo_de_diccionario_contexto_cuenta(monkeypatch) -> None:
    """Se mide con `filas_contexto`, que DERIVA los bloques de
    `CONTEXTO_PUBLICADO`: publicar uno nuevo lo suma sin tocar la puerta."""
    real = _diccionario_real()
    antes = _medir(real)

    publicado = dict(dominio.CONTEXTO_PUBLICADO, bloque_de_prueba="Un bloque nuevo.")
    monkeypatch.setattr(dominio, "CONTEXTO_PUBLICADO", publicado)
    import etl_sigrid.infrastructure.postgres.diccionario_sql as publicacion

    monkeypatch.setattr(publicacion, "CONTEXTO_PUBLICADO", publicado)
    texto = "x" * 1_234
    despues = _medir(
        replace(real, global_raw={**real.global_raw, "bloque_de_prueba": {"una": texto}})
    )

    assert despues.bloques - antes.bloques == len(f"una: {texto}")
    assert despues.total > antes.total


# ---------------------------------------------------------------------------
# LA PUERTA sobre el diccionario del árbol
# ---------------------------------------------------------------------------


def test_f147_r18_r19_el_contexto_del_arbol_cabe_en_su_tope() -> None:
    medida = _medir(_diccionario_real())

    mensaje = veredicto_presupuesto(medida, tope=PRESUPUESTO_MAX)

    assert mensaje is None, mensaje


@pytest.mark.parametrize("parte", ["reglas", "enrutado", "bloques"])
def test_f147_r17_ninguna_parte_del_arbol_mide_cero(parte: str) -> None:
    """Una medida a cero es una puerta ciega: lo que no se mide no se frena."""
    assert getattr(_medir(_diccionario_real()), parte) > 0
