# F-171 · Informe del implementer (`critico`) · perfil ADMINISTRATIVO por permisos de columna

Rama `feature/F-171-rol-administrativo-partes`. Spec aprobada el 2026-11-26 (D2 b, D4 b, D6 b; el
resto, a).

## Fase RED (T1)

Comando exacto, antes de escribir una línea de código de producción:

```
$ .venv/Scripts/python.exe -m pytest tests/test_f171_perfil_administrativo.py tests/test_f171_roles_sql.py -q -p no:cacheprovider --tb=line -rA
...
E   ImportError: cannot import name 'DEFAULT_PERFIL_ADMINISTRATIVO_GROUP' from 'config.settings'
E   AttributeError: 'PostgresSettings' object has no attribute 'perfil_administrativo_group'
E   ImportError: cannot import name 'PATRON_COLUMNA_PROHIBIDA_ADMINISTRATIVO' from 'etl_sigrid.infrastructure.postgres.grants'
E   ImportError: cannot import name 'columnas_administrativo_en_conflicto' from 'etl_sigrid.infrastructure.postgres.grants'
E   AttributeError: 'PostgresClient' object has no attribute 'apply_columnas_administrativo'
tests\test_f171_perfil_administrativo.py:520: AssertionError: assert 'SUCCESS' == 'FAILED'   (R4: el grupo igual a otro rol no para)
tests\test_f171_perfil_administrativo.py:531: KeyError: 'rol_administrativo'                  (R1/R11: el bloque no existe)
tests\test_f171_perfil_administrativo.py:784: ValueError: not enough values to unpack (expected 1, got 0)  (R14: sin veto al grupo)
tests\test_f171_roles_sql.py:55: assert '\\getenv administrativo_pwd ADMINISTRATIVO_PWD' in "...   (R15)
tests\test_f171_roles_sql.py:98: assert 'GRANT CONNECT ON DATABASE sigrid_dm TO sigrid_dm_perfil_administrativo_ro;' in "...
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r2_la_lista_exacta
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r12_la_consulta_de_lecturas_cuenta_los_permisos_de_columna
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r6_el_bloque_detras_del_postventa_y_en_orden
FAILED tests/test_f171_perfil_administrativo.py::test_f171_r8_una_columna_fuera_de_la_lista_falla_con_la_lista[mcp_sigrid_dm_administrativo]
FAILED tests/test_f171_roles_sql.py::test_f171_r15_las_columnas_son_las_de_r2_y_van_detras_del_veto
135 failed, 5 passed, 74 warnings in 2.13s
```

Los 5 que ya pasaban en RED fijan lo que F-171 NO debe cambiar: el job sin variables nuevas (R1),
la invariancia de los otros perfiles (R13: sin el bloque, trivialmente igual), el SQL de
`personal` sin `SECURITY DEFINER` (R16, con su barrido de control) y ninguna contraseña escrita.
Ningún fallo es de importación del módulo de test: todos son nombres, claves o texto que faltan.
