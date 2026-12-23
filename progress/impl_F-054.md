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
