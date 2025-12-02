Mini tester para la API Bureau

Instrucciones:

1. Asegúrate de tener Python 3 instalado en el equipo.
2. Ejecuta desde PowerShell en la raíz del repo:

```powershell
python .\tools\bureau_tester\bureau_tester.py
```

Salida:
- `report.csv` en `tools/bureau_tester/` con resultados de los 15 casos.

Notas:
- El script usa solo librerías estándar (no necesita pip install).
- Algunos casos simulan servicio caído redirigiendo a `localhost:9999`.
- El script mide tiempos y marca errores de timeout/HTTP/schema.
