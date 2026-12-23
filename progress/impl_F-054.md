<!-- progress/impl_F-054.md -->
# F-054 · Informe del implementer (`estandar`)

## Fase RED

### T1 · R1-R13 (carga, validación, publicación), antes de escribir código

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_carga.py tests/test_f054_validacion.py tests/test_f054_publicacion.py -q`

```
_________________ ERROR collecting tests/test_f054_carga.py __________________
E   ImportError: cannot import name 'FICHERO_GLOSARIO' from 'etl_sigrid.infrastructure.diccionario.cargador_yaml'
_______________ ERROR collecting tests/test_f054_validacion.py ________________
E   ModuleNotFoundError: No module named 'etl_sigrid.domain.glosario'
_______________ ERROR collecting tests/test_f054_publicacion.py _______________
E   ModuleNotFoundError: No module named 'etl_sigrid.domain.glosario'
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!
3 errors in 3.37s
```

### T5/T6 · R13 (`check-diccionario`), con T5 hecho y T6 sin hacer

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_publicacion.py -k r13_cli -q`

```
E       AssertionError: assert 'OK   el glosario publicado ES el del arbol' in 'Diccionario contra el catalogo real de Postgres\n  fichas: 376   objetos en la base: 376\n\nOK   biyeccion exacta: ...\n\nOK   lo publicado ES lo del arbol (version 94, hash 4d7f473fafc3)\n'
E       assert 0 == 1
E        +  where 0 = <Result okay>.exit_code
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_glosario_al_dia_y_consultas_que_explican
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_glosario_distinto_sale_con_uno
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_sin_tabla_publicada_sale_con_uno
FAILED tests/test_f054_publicacion.py::test_f054_r13_cli_una_consulta_que_no_explica_se_lista_y_sale_con_uno
4 failed, 37 deselected in 71.26s (0:01:11)
```

### T7 · R15-R24, R26 (contexto y contenido), antes del YAML

Comando: `.venv/Scripts/python.exe -m pytest tests/test_f054_contexto.py tests/test_f054_contenido.py tests/test_f149_mcp_sin_reglas_no_publicadas.py -q`

```
E       AssertionError: assert ('moneda', 'i...tidad_sigrid') == ('moneda', 'i...', 'glosario')
E         Right contains one more item: 'glosario'
FAILED tests/test_f054_contexto.py::test_f054_r15_convenciones_gana_solo_la_clave_glosario
FAILED tests/test_f054_contexto.py::test_f054_r18_la_version_es_la_94_con_su_motivo
FAILED tests/test_f054_contenido.py::test_f054_r20_un_termino_por_cada_numero_del_1_al_41
FAILED tests/test_f054_contenido.py::test_f054_r23_ninguna_ficha_de_compras_llama_incurrido_al_coste_documental
FAILED tests/test_f054_contenido.py::test_f054_r23_nada_publicado_llama_a_la_venta_con_coeficientes_lo_que_se_factura
FAILED tests/test_f054_contenido.py::test_f054_r26_los_documentos_nombran_el_glosario[CLAUDE.md]
...
146 failed, 20 passed in 39.58s
```
R21, un término (`-k "r21_los_textos_son_literales_de_09[13]"`): `E       KeyError: 13` · `1 failed in 8.86s`.
El parser de `09` ya da las 41 secciones con sus rótulos (`test_f054_la_fuente_da_41_secciones_con_sus_rotulos` pasa).
