# DesarrolloClase2CeCu — Test Tools & Casos de Prueba

Resumen
-------
Este repositorio contiene herramientas y artefactos usados para validar dos integraciones críticas de ejemplo:

- **Bureau de Crédito**: scripts y casos de prueba para consultar el historial crediticio de clientes (endpoint `/api/bureau/...`).
- **Transferencias**: casos de prueba y un runner que simula escenarios de transferencia bancaria (endpoint por defecto `/api/transferencias/transferir`).

Objetivo
--------
Proveer un conjunto reproducible de casos de prueba (manuales y automáticos) y utilidades para ejecutar y reportar resultados localmente contra una API en `localhost`.

Estructura del repositorio
--------------------------
tools/
- bureau_tester/
  - `bureau_tester.py` — runner que ejecuta 15 casos definidos para la API Bureau y genera `report.csv` (resultados).
  - `README.md` — instrucciones específicas del tester de Bureau.
  - `report.csv` — tabla de casos (entrada) usada por `bureau_tester.py`.
- transfer_tester/
  - `transfer_tester.py` — ejecutor que lee `report.csv` y prueba 15 casos de transferencias, genera `report_results.csv`.
  - `README.md` — instrucciones específicas del tester de transferencias.
  - `report.csv` — casos de transferencia (entrada).
  - `report_results.csv` — resultados generados por `transfer_tester.py` tras la ejecución.

Cómo se generaron los Test Cases
--------------------------------
- Partí de las historias de usuario y de la especificación OpenAPI disponible en `http://localhost:8000/docs` y `http://localhost:8000/openapi.json`.
- Identifiqué endpoints relevantes (`POST /api/bureau/consultar`, `GET /api/bureau/{id}`, y un endpoint de transferencias de ejemplo) y las reglas de negocio declaradas (límites, errores esperados, validaciones).
- Para cada área (Bureau y Transferencias) definí 15 casos que cubren:
  - Path feliz
  - Límites y validaciones (diarios, mensuales, formatos)
  - Manejo de errores (403, 429, 5xx, timeouts)
  - Edge cases (montos mínimos/negativos/decimales)
  - Concurrencia y recuperación/rollback
- Los casos se documentaron en `tools/*/report.csv` y fueron consumidos por scripts Python creados en `tools/*/`.

Formato de salida
-----------------
Los runners generan CSV con las siguientes columnas (ejemplo `tools/bureau_tester/report.csv` y `tools/transfer_tester/report_results.csv`):

- `ID`: Identificador del caso (p. ej. `TC-01`, `TC-T11`).
- `Escenario`: Breve título del caso.
- `Pre-condiciones`: Estados previos necesarios para que el caso sea válido.
- `Pasos`: Pasos resumidos para ejecutar el caso.
- `Resultado Esperado`: Código HTTP esperado o mensaje esperado.
- `Prioridad`: Prioridad del caso (Alta/Media/Crítica).
- `Datos Prueba`: Datos usados en la ejecución (IDs de cuentas, montos, OTP, etc.).
- `HTTP Status`: Código HTTP retornado por la API durante la ejecución.
- `Tiempo(s)`: Tiempo de respuesta medido en segundos.
- `OK`: Booleano `True/False` si el resultado coincide con la expectativa básica.
- `Notas`: Mensajes adicionales, errores de parsing o mismatches de esquema.

Ejecutar los scripts (Windows PowerShell)
----------------------------------------
1) Asegúrate de tener Python 3 instalado.
2) Ejecutar el tester de Bureau:

```powershell
python .\tools\bureau_tester\bureau_tester.py
```

3) Ejecutar el tester de Transferencias:

```powershell
python .\tools\transfer_tester\transfer_tester.py
```

Notas de configuración
----------------------
- Si el endpoint real de transferencias difiere, edita `TRANSFER_ENDPOINT` en `tools/transfer_tester/transfer_tester.py`.
- Los scripts asumen `http://localhost:8000` como `BASE_URL`. Modifica la constante `BASE_URL` si tu API corre en otro host/puerto.
- Los scripts usan solo librerías estándar de Python (no requiere `pip install`).

Diagrama: vista general (ASCII)
-------------------------------
Repositorio - Artefactos principales

  +----------------------+       +--------------------------+
  |  tools/bureau_tester |       | tools/transfer_tester    |
  |  - report.csv        |       | - report.csv             |
  |  - bureau_tester.py  |       | - transfer_tester.py     |
  +----------+-----------+       +------------+-------------+
             |                                |
             | reads CSV                      | reads CSV
             |                                |
    +--------v---------+              +-------v---------+
    | Local API (OAS)  |              | Local API       |
    | localhost:8000   |              | localhost:8000  |
    +--------+---------+              +-------+---------+
             |                                |
         responses                         responses
             |                                |
         CSV results                       CSV results


Secuencia de ejecución (Mermaid)
--------------------------------
```mermaid
sequenceDiagram
    participant QA as Runner (Python)
    participant CSV as TestCases CSV
    participant API as Local API
    participant Repo as Git

    QA->>CSV: Leer casos
    QA->>API: Ejecutar requests (POST/GET)
    API-->>QA: HTTP responses (200/4xx/5xx)
    QA->>QA: Evaluar resultado vs esperado
    QA->>CSV: Escribir `report_results.csv`
    QA->>Repo: Commit/push (opcional)
```

Buenas prácticas y recomendaciones
----------------------------------
- Mantener datos de prueba (IDs/saldos) en el ambiente de testing, no en producción.
- Para pruebas que requieren OTP o servicios externos, usar mocks que permitan simular respuestas determinísticas.
- Para tests de concurrencia use herramientas específicas (k6, locust, JMeter) o scripts multihilo bien instrumentados.
- Registrar logs y auditoría: para entornos regulados, conservar trazas (request id, timestamps, respuestas) en formato inmutable (JSONL) y asociarlas a los reportes CSV.

Historial de cambios
--------------------
- Inicial: Añadidos testers para Bureau y Transferencias (scripts, CSVs y READMEs).

Contacto
-------
Para dudas o datos de prueba concretos, actualiza los CSVs en `tools/*/report.csv` o contáctame para que adapte los scripts al entorno de test.
