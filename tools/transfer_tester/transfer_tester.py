#!/usr/bin/env python3
"""
Ejecutor de casos de prueba de Transferencias
Lee `report.csv` en la misma carpeta y ejecuta cada caso contra
el endpoint de transferencias configurado.
Genera `report_results.csv` con el resultado de cada caso.

Uso:
    python transfer_tester.py

Nota: usa solo librerías estándar.
"""
import csv
import json
import time
import urllib.request
import urllib.error
import threading
from pathlib import Path

BASE_URL = "http://localhost:8000"
TRANSFER_ENDPOINT = "/api/transferencias/transferir"  # Cambiar si el endpoint es distinto
TIMEOUT = 10

HERE = Path(__file__).parent
INPUT_CSV = HERE / "report.csv"
OUTPUT_CSV = HERE / "report_results.csv"

# Campos esperados en input CSV: ID,Escenario,Pre-condiciones,Pasos,Validaciones,Resultado Esperado,Datos Prueba


def parse_data_prueba(s: str):
    # formato esperado ejemplo: "origen:1001(saldo100000);destino:2001;monto:30000"
    out = {}
    if not s:
        return out
    parts = [p.strip() for p in s.split(";") if p.strip()]
    for p in parts:
        if ":" in p:
            k, v = p.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def make_payload(parsed):
    # Build a JSON payload for transfer. Fields: origen, destino, monto, otp, hora, notes
    payload = {}
    if "origen" in parsed:
        payload["origen"] = parsed["origen"].split("(")[0]
    if "destino" in parsed:
        payload["destino"] = parsed["destino"].split("(")[0]
    if "monto" in parsed:
        # try to parse numeric
        m = parsed["monto"].replace("$", "").replace(",", "")
        try:
            if "." in m:
                payload["monto"] = float(m)
            else:
                payload["monto"] = int(m)
        except Exception:
            payload["monto"] = m
    if "otp" in parsed:
        payload["otp"] = parsed["otp"]
    if "hora" in parsed:
        payload["hora"] = parsed["hora"]
    # include raw notes for traceability
    if "notes" in parsed:
        payload["notes"] = parsed["notes"]
    return payload


def do_request(payload, timeout=TIMEOUT, endpoint=TRANSFER_ENDPOINT):
    url = payload.get("endpoint_override") or (BASE_URL + endpoint)
    headers = {"Content-Type": "application/json"}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            elapsed = time.time() - start
            status = resp.getcode()
            raw = resp.read().decode("utf-8")
            try:
                body = json.loads(raw) if raw else None
            except Exception:
                body = None
            return {"status": status, "body": body, "raw": raw, "elapsed": elapsed, "error": None}
    except urllib.error.HTTPError as e:
        elapsed = time.time() - start
        try:
            raw = e.read().decode("utf-8")
            body = json.loads(raw) if raw else None
        except Exception:
            raw = ""
            body = None
        return {"status": e.code, "body": body, "raw": raw, "elapsed": elapsed, "error": None}
    except Exception as e:
        elapsed = time.time() - start
        return {"status": None, "body": None, "raw": str(e), "elapsed": elapsed, "error": str(e)}


def run_test_case(row):
    tc_id = row.get("ID")
    datos = row.get("Datos Prueba", "")
    parsed = parse_data_prueba(datos)
    payload = make_payload(parsed)

    # For concurrency case TC-T11 we expect two transfers concurrently
    if tc_id == "TC-T11":
        # Construct two payloads
        p1 = payload.copy()
        p2 = payload.copy()
        # Try to read destinoA/destinoB
        if "destinoA" in parsed and "destinoB" in parsed:
            p1["destino"] = parsed["destinoA"]
            p2["destino"] = parsed["destinoB"]
        else:
            # fallback: append suffixes
            p1["destino"] = payload.get("destino")
            p2["destino"] = payload.get("destino")
        results = [None, None]

        def worker(idx, p):
            results[idx] = do_request(p)

        t1 = threading.Thread(target=worker, args=(0, p1))
        t2 = threading.Thread(target=worker, args=(1, p2))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        # return summaries concatenated
        note = f"Concurrent results: r1={results[0].get('status')} r2={results[1].get('status')}"
        ok = (results[0].get("status") is not None and results[1].get("status") is not None)
        return results[0], note, ok

    # Normal single request
    result = do_request(payload)
    note = ""
    ok = True
    expected = row.get("Resultado Esperado", "").strip()
    # simple expected status check if numeric in expected
    exp_status = None
    for token in expected.replace("/"," ").split():
        try:
            n = int(token)
            exp_status = n
            break
        except Exception:
            continue
    if exp_status is not None:
        if result.get("status") != exp_status:
            ok = False
            note = f"Expected HTTP {exp_status} but got {result.get('status')}"
    else:
        # if expected not numeric, just note status
        note = f"Status {result.get('status')}"
    if result.get("error"):
        ok = False
        note = (note + "; ") if note else ""
        note += f"Error: {result.get('error')}"
    return result, note, ok


def main():
    rows = []
    # Read input CSV
    with open(INPUT_CSV, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)

    out_rows = []
    summary = {"total": 0, "passed": 0, "failed": 0}

    for r in rows:
        summary["total"] += 1
        tc_id = r.get("ID")
        print(f"Running {tc_id}: {r.get('Escenario')}")
        result, note, ok = run_test_case(r)
        if ok:
            summary["passed"] += 1
        else:
            summary["failed"] += 1

        out_rows.append({
            "ID": tc_id,
            "Escenario": r.get("Escenario"),
            "Resultado Esperado": r.get("Resultado Esperado"),
            "Datos Prueba": r.get("Datos Prueba"),
            "HTTP Status": result.get("status") if result else None,
            "Tiempo(s)": round(result.get("elapsed", 0), 3) if result else None,
            "OK": ok,
            "Notas": note or (result.get("raw") if result else ""),
        })

    # write output CSV
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ["ID", "Escenario", "Resultado Esperado", "Datos Prueba", "HTTP Status", "Tiempo(s)", "OK", "Notas"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for orow in out_rows:
            writer.writerow(orow)

    print('\n--- Summary ---')
    print(f"Total: {summary['total']} Passed: {summary['passed']} Failed: {summary['failed']}")
    print(f"Report saved to: {OUTPUT_CSV}")


if __name__ == '__main__':
    main()
