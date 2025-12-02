# Transfer Tester — Casos de Prueba de Transferencias

Descripción
- Sistema: Banca Online
- Usuario: Cliente con cuenta activa
- Límites: $50.000 diarios, $5.000.000 mensuales
- Seguridad: Token OTP obligatorio para montos > $1.000.000
- Horario: 24/7, mantenimiento 01:00-03:00

Objetivo
- Documentar 15 casos de prueba para transferencias (funcionales, límites, seguridad, edge cases, concurrencia y validaciones). Este README contiene la tabla con los escenarios y sirve como referencia para el equipo de QA.

Tabla de Casos de Prueba (Transferencias)

| ID | Escenario | Pre-condiciones | Pasos | Validaciones | Resultado Esperado | Datos Prueba |
|----|-----------|-----------------|-------|--------------|--------------------|--------------|
| TC-T01 | Path feliz: transferencia exitosa dentro de límites | Cuenta origen con saldo > monto; destinatario válido; día normal; límites no excedidos | 1) Login 2) Iniciar transferencia por $30.000 3) Confirmar OTP si aplica 4) Verificar movimiento | Comprobación saldo débito, crédito destino, notificación | 200 OK, débito origen, crédito destino, notificación al cliente | origen: 1001 (saldo 100000), destino: 2001, monto: 30000 |
| TC-T02 | Exceder límite diario | Origen ha consumido $30.000 hoy; intento adicional que supera $50.000 diario | 1) Intentar transferencia por $25.001 | Validar cálculo sumas diarias antes de autorizar | 429 / 400 con mensaje "Límite diario excedido"; no débito | origen: 1002 (saldo 100000), previoHoy:30000, monto:25001 |
| TC-T03 | Exceder límite mensual | Origen tiene movimientos este mes que suman $4.900.000; intento que supera $5.000.000 mensual | 1) Intentar transferencia por $200001 | Validar sumas mensuales | 429 / 400 "Límite mensual excedido"; no débito | origen:1003, previoMes:4900000, monto:200001 |
| TC-T04 | Saldo insuficiente | Origen con saldo $10.000; intento mayor | 1) Intentar transferencia por $20.000 | Validar saldo disponible contra monto+fees | 402 / 400 "Saldo insuficiente"; no débito | origen:1004 (saldo 10000), destino:2004, monto:20000 |
| TC-T05 | Token OTP inválido para montos altos | Monto > $1.000.000 requiere OTP; usuario ingresa OTP incorrecto | 1) Iniciar transferencia $1.200.000 2) Ingresar OTP inválido | Validar OTP vs servicio de autenticación | 401 / 400 "OTP inválido"; no débito | origen:1005 (saldo 5000000), destino:2005, monto:1200000, otp:000000 |
| TC-T06 | Transferencia en horario de mantenimiento | Horario: 01:30 (dentro de mantenimiento) | 1) Intentar transferencia por $1.000 | Validar ventana de mantenimiento bloquea ciertas operaciones | 503 / 423 "Mantenimiento"; operación rechazada o en cola según política | origen:1006, destino:2006, monto:1000, hora:01:30 |
| TC-T07 | Cuenta destino inválida o inexistente | Número cuenta destino no existe o formato inválido | 1) Intentar transferencia | Validar formato de cuenta y existencia en core bancario | 404 / 400 "Cuenta destino no encontrada"; no débito; mensaje al cliente | origen:1007, destino:99999999 (no existe), monto:1000 |
| TC-T08 | Edge: transferencia $0.01 (mínimo) | Política permite mínimo $0.01 | 1) Intentar transferencia por $0.01 | Validar montos mínimos y precisión decimal | 200 OK o 400 si mínimo no permitido; si OK, débito correcto | origen:1008, destino:2008, monto:0.01 |
| TC-T09 | Edge: monto negativo | Usuario envía monto -$100 | 1) Intentar transferencia con monto negativo | Validar input sanitization | 422 / 400 "Monto inválido"; no débito | origen:1009, destino:2009, monto:-100 |
| TC-T10 | Edge: decimales excesivos | Monto con más de 2 decimales, p.ej. 100.1234 | 1) Intentar transferencia | Validar normalización a 2 decimales o rechazo | 400/422 o truncamiento a 2 decimales; comportamiento definido y documentado | origen:1010, destino:2010, monto:100.1234 |
| TC-T11 | Concurrencia: 2 transferencias simultáneas agotando saldo | Origen con saldo $50.000; dos transferencias concurrentes por $30.000 c/u | 1) Lanzar 2 peticiones simultáneas 2) Verificar lock/concurrency handling | Validar atomicidad y control de saldo (locking, rollback) | Una transferencia OK (debita 30k), la otra falla por saldo insuficiente; no doble gasto | origen:1011 (saldo 50000), destinoA:2011 (30000), destinoB:2012 (30000) |
| TC-T12 | Validación: cuentas bloqueadas | Cuenta origen o destino bloqueada por compliance | 1) Intentar transferencia | Validar estado de cuenta antes de procesar | 403 / 423 "Cuenta bloqueada"; no débito; registro de auditoría | origen:1012 (bloqueada), destino:2013, monto:1000 |
| TC-T13 | Validación: cuenta origen == destino | Intento de transferencia a misma cuenta | 1) Intentar transferencia donde origen==destino | Validar rechazo por operación inválida | 400 "Origen y destino iguales"; no operación realizada | origen/destino:1014, monto:1000 |
| TC-T14 | Latencia/Timeout de core bancario | Core tardío o sin respuesta (timeout) | 1) Intentar transferencia 2) Medir tiempo y policy de reintento | 504/502; no débito confirmado; transacción en estado pendiente o rollback | origen:1015, destino:2015, monto:1000, core timeout simulada |
| TC-T15 | Reversión por fallo post-debito (idempotencia) | Sistema debita pero al creditar destino falla | 1) Forzar fallo en crédito destino 2) Verificar compensación/reintento | Sistema debe ejecutar reversión (refund) o conciliación automática; alertas | Estado final: operación revertida y ambos saldos consistentes; registro de incidencia | origen:1016 (saldo alto), destino:2016, monto:50000, simulate credit failure |


Notas:
- Códigos de respuesta propuestos (400, 401, 402, 403, 404, 422, 429, 503) deben mapearse a implementaciones del API.
- Para pruebas de concurrencia (TC-T11) recomendamos usar herramientas que permiten solicitudes paralelas (k6, locust, scripts multithreaded).
- Para TC-T05, integrar con el servicio de OTP de seguridad o mockearlo en entorno de pruebas.

Archivos generados:
- `report.csv` contiene la tabla anterior en formato CSV para importación a herramientas de test o gestión.
