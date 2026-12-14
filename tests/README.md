# Tests de OSSLAB

Pruebas automáticas de `index.html` con un navegador real (Chromium, vía Playwright).
No modifican `index.html`: abren una copia temporal con un gancho de pruebas.

| Archivo | Qué comprueba |
|---|---|
| `test_basico.py` | La app carga sin errores, el alta funciona, se abren las 5 pestañas y las vistas de la academia |
| `test_vinculacion.py` | Alta en academia por código (`OSS-ELECTI`), aceptación del profesor, una clase **no cuenta hasta que el profesor la valida**, QR, privacidad y regla de **dejar la academia** (lo pendiente queda como no validado) |
| `test_ejercicios.py` | Plan → Ejercicios: Fácil/Base, vista tabla y que se guarda al recargar |
| `test_contraste.py` | Recorre 26 pantallas y falla si algún texto tiene poco contraste |

## Cómo ejecutarlos
```bash
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m pytest tests -q
```
Tardan unos 2 minutos. Para guardar capturas del test de contraste:
`OSSLAB_SHOTS=capturas python -m pytest tests/test_contraste.py`.

En GitHub se ejecutan solos en cada push y en cada pull request (pestaña **Actions**).

Nota: la parte de "el profesor acepta la clase" solo se ejecuta si ese día de la semana hay clase en el horario de Guardia Electi.
