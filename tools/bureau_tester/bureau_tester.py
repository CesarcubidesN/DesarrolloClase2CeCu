#!/usr/bin/env python3
"""
Mini tester para la API Bureau
Genera: report.csv en la misma carpeta
Uso: python bureau_tester.py
"""
import urllib.request
import urllib.error
import json
import time
import csv
import ssl
from pathlib import Path

BASE_URL = "http://localhost:8000"
OUT_CSV = Path(__file__).parent / "report.csv"

TEST_CASES = [
    {
        "id": "TC-01",
        "scenario": "Path feliz: cliente con buen historial",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 123},
        "expected_code": 200,
        "priority": "Alta",
        "notes": "Esperar score >=700, tiene_historial true",
    },
    {
        "id": "TC-02",
        "scenario": "Cliente con deudas activas",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 201},
        "expected_code": 200,
        "priority": "Alta",
        "notes": "deudas_activas >= 1, monto_deudas > 0",
    },
    {
        "id": "TC-03",
        "scenario": "Cliente con múltiples deudas y alto monto",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 305},
        "expected_code": 200,
        "priority": "Alta",
        "notes": ">3 deudas, monto alto, score medio/bajo",
    },
    {
        "id": "TC-04",
        "scenario": "Cliente en lista de riesgo CIFIN (bloqueado)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 666},
        "expected_code": 403,
        "priority": "Crítica",
        "notes": "Debe retornar 403 y mensaje 'Cliente bloqueado'",
    },
    {
        "id": "TC-05",
        "scenario": "Sin historial: cliente nuevo",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 909},
        "expected_code": 200,
        "priority": "Media",
        "notes": "score=0, tiene_historial=false",
    },
    {
        "id": "TC-06",
        "scenario": "Validación documento: formato correcto (flujo previo)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 150},
        "expected_code": 200,
        "priority": "Alta",
        "notes": "Verifica que no devuelva 422",
    },
    {
        "id": "TC-07",
        "scenario": "Validación documento: formato incorrecto",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": "ABC"},
        "expected_code": 422,
        "priority": "Alta",
        "notes": "ID inválido -> 422 Validation Error (si la API valida)",
    },
    {
        "id": "TC-08",
        "scenario": "Servicio caído (API down)",
        "method": "POST",
        "endpoint": "http://localhost:9999/api/bureau/consultar",
        "payload": {"cliente_id": 321},
        "expected_code": None,
        "priority": "Crítica",
        "notes": "Conexión rechazada o 5xx; probar manejo de error",
    },
    {
        "id": "TC-09",
        "scenario": "Timeout a 5 segundos",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 322},
        "expected_code": None,
        "priority": "Crítica",
        "timeout": 5,
        "notes": "Si la respuesta tarda >5s debe marcar timeout",
    },
    {
        "id": "TC-10",
        "scenario": "Respuesta inválida (schema mismatch)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 323},
        "expected_code": 200,
        "priority": "Alta",
        "notes": "Si falta keys esperadas, marcar schema_mismatch",
    },
    {
        "id": "TC-11",
        "scenario": "Límite consultas 24h (rate limit)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 124},
        "expected_code": 429,
        "priority": "Alta",
        "notes": "Si ya se consultó en <24h, esperar 429",
    },
    {
        "id": "TC-12",
        "scenario": "Documento duplicado (homonimia)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 510},
        "expected_code": 200,
        "priority": "Media",
        "notes": "Verificar consistencia y alert de duplicidad",
    },
    {
        "id": "TC-13",
        "scenario": "Cliente extranjero (pasaporte)",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 700, "documento_tipo": "PAS"},
        "expected_code": 200,
        "priority": "Media",
        "notes": "Puede devolver sin historial o resultado válido",
    },
    {
        "id": "TC-14",
        "scenario": "GET última consulta (persistencia/mock)",
        "method": "GET",
        "endpoint": "/api/bureau/123",
        "payload": None,
        "expected_code": 200,
        "priority": "Media",
        "notes": "Comparar con último POST realizado (si aplica)",
    },
    {
        "id": "TC-15",
        "scenario": "Datos extremos: score límites",
        "method": "POST",
        "endpoint": "/api/bureau/consultar",
        "payload": {"cliente_id": 999},
        "expected_code": 200,
        "priority": "Alta",
        "notes": "Verificar score en [0,900] para casos extremos",
    },
]

BUREAU_KEYS = {"cliente_id", "score", "deudas_activas", "monto_deudas", "puntualidad", "tiene_historial", "fecha_consulta", "mensaje"}

ssl._create_default_https_context = ssl._create_unverified_context


def do_request(case):
    url = case.get("endpoint")
    if not url.startswith("http"):
        url = BASE_URL + url
    method = case.get("method", "GET").upper()
    data = case.get("payload")
    timeout = case.get("timeout", 5)

    headers = {"Content-Type": "application/json"}
    req = None
    body = ""
    start = time.time()
    try:
        if method == "POST":
            raw = json.dumps(data).encode("utf-8") if data is not None else b""
            req = urllib.request.Request(url, data=raw, headers=headers, method="POST")
        else:
            req = urllib.request.Request(url, headers=headers, method="GET")

        with urllib.request.urlopen(req, timeout=timeout) as resp:
            elapsed = time.time() - start
            status = resp.getcode()
            body = resp.read().decode("utf-8")
            try:
                j = json.loads(body) if body else None
            except Exception:
                j = None
            return {
                "status": status,
                "body": j,
                "raw_body": body,
                "elapsed": elapsed,
                "error": None,
            }

    except urllib.error.HTTPError as e:
        elapsed = time.time() - start
        try:
            raw = e.read().decode("utf-8")
            body = raw
            j = json.loads(raw) if raw else None
        except Exception:
            j = None
        return {"status": e.code, "body": j, "raw_body": body, "elapsed": elapsed, "error": None}
    except Exception as e:
        elapsed = time.time() - start
        return {"status": None, "body": None, "raw_body": str(e), "elapsed": elapsed, "error": str(e)}


def evaluate(case, result):
    expected = case.get("expected_code")
    notes = []
    passed = True

    if expected is not None:
        if result["status"] != expected:
            passed = False
            notes.append(f"Expected HTTP {expected} but got {result['status']}")
    else:
        # no specific expected code: ensure no exception
        if result["status"] is None:
            passed = False
            notes.append(f"Request error: {result['error']}")

    # If we expect a 200 with BureauResponse, perform basic schema checks
    if expected == 200 and result["body"] is not None:
        keys = set(result["body"].keys()) if isinstance(result["body"], dict) else set()
        if not BUREAU_KEYS.issubset(keys):
            passed = False
            notes.append(f"Schema mismatch: missing keys {BUREAU_KEYS - keys}")
        else:
            # additional checks: score range
            score = result["body"].get("score")
            if score is not None:
                try:
                    if not (0 <= int(score) <= 900):
                        passed = False
                        notes.append(f"Score fuera de rango: {score}")
                except Exception:
                    passed = False
                    notes.append(f"Score no es entero: {score}")
    elif expected == 200 and result["body"] is None:
        passed = False
        notes.append("Expected JSON body but got none or invalid JSON")

    # Timeout and network errors
    if result.get("error"):
        notes.append(f"Error: {result['error']}")

    return passed, "; ".join(notes)


def main():
    rows = []
    summary = {"total": 0, "passed": 0, "failed": 0}

    for case in TEST_CASES:
        print(f"Running {case['id']}: {case['scenario']}")
        result = do_request(case)
        passed, note = evaluate(case, result)
        summary["total"] += 1
        if passed:
            summary["passed"] += 1
        else:
            summary["failed"] += 1

        rows.append({
            "ID": case["id"],
            "Escenario": case["scenario"],
            "Pre-condiciones": case.get("notes", ""),
            "Pasos": f"{case.get('method')} {case.get('endpoint')} payload={case.get('payload')}",
            "Resultado Esperado": case.get("expected_code"),
            "Prioridad": case.get("priority"),
            "Datos de Prueba": json.dumps(case.get("payload")),
            "HTTP Status": result.get("status"),
            "Tiempo(s)": round(result.get("elapsed", 0), 3),
            "OK": passed,
            "Notas": note or "",
        })

    # Write CSV
    with open(OUT_CSV, "w", newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["ID", "Escenario", "Pre-condiciones", "Pasos", "Resultado Esperado", "Prioridad", "Datos de Prueba", "HTTP Status", "Tiempo(s)", "OK", "Notas"])
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

    print("\n--- Summary ---")
    print(f"Total: {summary['total']}  Passed: {summary['passed']}  Failed: {summary['failed']}")
    print(f"Report saved to: {OUT_CSV}")


if __name__ == '__main__':
    main()
