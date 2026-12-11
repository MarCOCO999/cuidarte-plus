# Material de apoyo para el informe EFT – Cuidarte+ (Caso B)

Insumos ordenados según los apartados del encargo. Las cifras corresponden a ejecuciones
reales del 10 y 11 de diciembre de 2026 sobre dos versiones del código:

| Versión | Rama Git | Descripción |
|---|---|---|
| **EP3** | `main` (commit `14c7ace`) | Código base evaluado en la EP3 |
| **EFT** | `eft/correcciones-criticas` | Código con las correcciones críticas aplicadas |

---

## Apartado 3 – Ajustes del plan de pruebas

### Cambios respecto del plan de la EP3

1. **Se agregó una suite de regresión** (`qa/tests/test_api_correcciones_eft.py`, 15 casos) que verifica
   cada corrección aplicada y queda integrada en el pipeline de Jenkins.
2. **Estrategia de doble ejecución (antes y después):** cada caso nuevo se ejecutó contra la versión
   EP3 y contra la versión EFT. Un caso que falla en EP3 y pasa en EFT demuestra la corrección; uno que
   pasa en ambas es una prueba de regresión que protege un control que ya funcionaba.
3. **Datos de prueba autónomos:** los casos crean y eliminan sus propios exámenes y documentos, por lo
   que funcionan sobre una base de datos recién inicializada (requisito para la ejecución en CI).
4. **Pruebas de tokens forjados:** se construyen JWT manualmente (sin librerías) para simular a un
   atacante que conoce el secreto por defecto, que elimina la firma (`alg: none`) o que altera el payload.

### Herramientas por tipo de prueba

| Tipo de prueba | Enfoque | Herramienta | Etapa del pipeline |
|---|---|---|---|
| Secretos en el código | Estático | Gitleaks | 2 |
| Dependencias vulnerables (SCA) | Estático | npm audit | 3 |
| Análisis estático (SAST) y calidad | Estático | SonarQube | 4 |
| Funcional y seguridad de API | Dinámico, caja negra | pytest + requests | 6 |
| Funcional de interfaz y responsividad | Dinámico, caja negra | Selenium | 6 |
| Escaneo dinámico (DAST) | Dinámico | OWASP ZAP baseline | 7 |
| Rendimiento: carga, estrés y pico | No funcional | Apache JMeter | manual |

### Criterios de aceptación

| Criterio | Umbral | Fuente |
|---|---|---|
| Control de acceso por rol | 0 accesos indebidos (401/403 esperados) | ERS, OWASP A01 |
| Secretos en el repositorio | 0 hallazgos en Gitleaks | OWASP A02 |
| Contraseñas almacenadas | 100% con hash bcrypt | Ley 21.719, OWASP A02 |
| Tiempo de respuesta CRUD | < 300 ms promedio | NFR-PERF-1 |
| Quality Gate | Aprobado | SonarQube "Sonar way" |
| Hallazgos DAST | 0 FAIL | OWASP ZAP |

---

## Apartado 4 – Diseño de casos de prueba nuevos

Archivo: `qa/tests/test_api_correcciones_eft.py`. Usuarios semilla: `admin`, `medico`, `paciente`
(el usuario `paciente` está asociado a la ficha RUT 11111111-1).

| ID | Descripción | Entrada | Salida esperada | EP3 | EFT | Tipo |
|---|---|---|---|---|---|---|
| EFT-01 | Paciente consulta la ficha de un RUT ajeno | Token paciente, `GET /pacientes/buscar/rut/16789456-K` | 403 | ❌ 200 | ✅ 403 | Corrección |
| EFT-02 | Paciente consulta su propia ficha | Token paciente, RUT 11111111-1 | 200 con su ficha | ✅ | ✅ | Regresión |
| EFT-03 | Médico consulta cualquier ficha | Token médico, RUT 16789456-K | 200 | ✅ | ✅ | Regresión |
| EFT-04 | Médico asigna rol administrador a otro usuario | Token médico, `PUT /usuarios/{id}` con `rol_id: 1` | 403 | ✅ | ✅ | Regresión |
| EFT-05 | Administrador se elimina a sí mismo | Token admin, `DELETE /usuarios/1` | 400 | ❌ 500 (y la cuenta se borró) | ✅ 400 | Corrección |
| EFT-06 | Administrador cambia su propio rol | Token admin, `PUT /usuarios/1` con `rol_id: 3` | 400 | ❌ 200 (quedó como paciente) | ✅ 400 | Corrección |
| EFT-07 | Paciente crea un rol | Token paciente, `POST /roles` | 403 | ❌ 500 (el rol se creó) | ✅ 403 | Corrección |
| EFT-08 | Ruta estática de documentos | `GET /files/documentos/` sin token | 404 | ✅ | ✅ | Regresión |
| EFT-09 | Paciente descarga su propio documento | Token paciente, `GET /documentos/{id}` propio | 200, PDF | ✅ | ✅ | Regresión |
| EFT-10 | Paciente descarga documento ajeno | Token paciente, documento de otro paciente | 403 | ✅ | ✅ | Regresión |
| EFT-11 | Paciente lista documentos de examen ajeno | Token paciente, `GET /documentos/examen/{id}` ajeno | 403 | ✅ | ✅ | Regresión |
| EFT-12a | Token firmado con `"inseguro"` | JWT de admin firmado con el valor por defecto del código | 401 | ✅ | ✅ | Regresión |
| EFT-12b | Token firmado con el secreto de `docker-compose.yml` | JWT de admin firmado con `your-secret-key-change-in-production` | 401 | ❌ aceptado (403 por rol, firma válida) | ✅ 401 | Corrección |
| EFT-13 | Token sin firma | JWT con `alg: none` | 401 | ✅ | ✅ | Regresión |
| EFT-14 | Token con payload alterado | Token de paciente con payload de admin | 401 | ✅ | ✅ | Regresión |
| EFT-15 | Registro e inicio de sesión | Usuario nuevo, clave `Prueba.Segura123` | 201 / 200, sin la clave en la respuesta | ✅ | ✅ | Regresión |

**Resultado:** EP3 = 11 pasan / 5 fallan · EFT = 16 de 16 pasan (EFT-12 corre con 2 secretos).

> **Nota para la captura de EP3:** en la ejecución completa, EFT-06 aparece como ERROR (401 al iniciar
> sesión como admin) y no como FAILED. Esto ocurre porque EFT-05 se ejecuta antes y, en EP3, el
> administrador sí logra borrar su propia cuenta. El error es la consecuencia visible de la vulnerabilidad
> de EFT-05. Ejecutado por separado sobre una base limpia, EFT-06 falla con "El administrador pudo cambiar
> su propio rol (HTTP 200)" y el admin queda con rol paciente (ver `evidencia_bd_eft.txt`, sección 6).

> **Para la defensa:** EFT-05 y EFT-06 muestran un riesgo de disponibilidad. En EP3 el único
> administrador podía borrarse o degradarse a paciente, y el sistema quedaba sin nadie capaz de
> gestionar usuarios. EFT-12b muestra que el secreto JWT estaba publicado en el repositorio: cualquier
> persona podía firmar un token válido.

---

## Apartado 5 y 6 – Ejecución, resultados y evidencias

### Comparación global

| Control | EP3 (`main`) | EFT (`eft/correcciones-criticas`) |
|---|---|---|
| Gitleaks | Secreto JWT en `README.md` | 0 hallazgos ("no leaks found") |
| Suite EP3 (17 casos, Selenium + API) | 7 pasan / 10 fallan | 11 pasan / 6 fallan (SEG-AUT-06 corregido) |
| Suite EFT nueva (15 casos) | 11 pasan / 5 fallan | 16 de 16 pasan |
| Contraseñas en BD | Texto plano (`admin`, `medico`, `paciente`) | bcrypt costo 12 (`$2a$12$…`) |
| Auditoría de consulta de ficha por RUT | No existía | Registro `PACIENTES_CONSULTAR_RUT` |
| Resultado Jenkins | UNSTABLE | UNSTABLE (build #7: 33 pruebas, 27 pasan / 6 fallan; Gitleaks, ambiente QA y ZAP en verde) |
| JMeter (6 900 peticiones) | 0% errores | 0,10% errores (tras corregir la regresión de bcrypt) |
| SonarQube Quality Gate | — (completar con Activity) | Failed: cobertura 0% y duplicación 13.6% (0 issues nuevos) |
| OWASP ZAP | — (completar con EP3) | 0 FAIL, 10 WARN frontend / 6 WARN API |

### Rendimiento (JMeter): regresión detectada, corregida y verificada

Mismo plan (`qa/jmeter/cuidarte_carga_estres.jmx`): A = 10 usuarios × 20 iteraciones, B = estrés de 0 a 500
usuarios en 5 min, C = pico de 200 usuarios en 10 s. Cada iteración hace login, `GET /tipo-examen` y
`GET /examenes`. Se ejecutó sobre tres versiones:

| Métrica | EP3 (texto plano) | EFT v1 (`bcryptjs`) | EFT v2 (`bcrypt` nativo + bloqueo) |
|---|---|---|---|
| Errores totales (6 900 peticiones) | 0% | **87,9%** | **0,10%** |
| Login promedio, carga y estrés (A, B) | 11–18 ms | hasta 30 s (timeout) | 373–413 ms |
| Login promedio, pico (C) | 13 ms | 100% timeout | 7,3 s (3 timeouts) |
| `GET /tipo-examen`, mediana | 4 ms | 30 s | 5 ms |
| Throughput total | 15,4 req/s | 7,7 req/s | 14,2 req/s |

Reportes HTML: `qa/reports/jmeter/` (EP3), `jmeter-eft/` (v1), `jmeter-eft-v3/` (v2).

**1. Detección (v1).** La corrección de contraseñas usaba `bcryptjs` con costo 12. Esa librería está escrita
en JavaScript puro y se ejecuta en el único hilo de Node.js. Mediciones:

| Medición | Valor |
|---|---|
| Login individual EP3 / EFT v1 | 11–32 ms / 405–428 ms |
| `bcryptjs.compare`, costo 10 / 11 / 12 | 99 / 226 / 519 ms |
| Capacidad con `bcryptjs` costo 12 | ~2 logins/s (toda la API bloqueada mientras calcula) |
| Capacidad con `bcrypt` nativo costo 12, 4 hilos | ~9 logins/s (sin bloquear la API) |

Mientras calculaba hashes, el backend no atendía ninguna otra petición: por eso fallaban también
endpoints sin relación, como `/tipo-examen`. Tras la prueba siguió 4 minutos al 100% de CPU. En la
práctica, unas pocas peticiones de login por segundo bastaban para dejar la API sin servicio
(denegación de servicio, OWASP API4).

**2. Corrección.**
- `bcryptjs` se reemplazó por `bcrypt` nativo, que calcula en el pool de hilos de libuv sin bloquear
  el event loop, y el pool se amplió a 8 hilos (`UV_THREADPOOL_SIZE=8` en el Dockerfile).
- Se mantuvo el costo 12: bajarlo no acelera a los usuarios existentes, porque la verificación usa el
  costo con que se guardó cada hash.
- Se agregó bloqueo temporal por IP + usuario tras 5 intentos fallidos en 15 minutos (429), con
  alerta en la auditoría. Esto corrige además SEG-AUT-06 (fuerza bruta) y evita que un atacante
  consuma CPU con intentos masivos.

**3. Hallazgo en la verificación.** Una primera versión del bloqueo con `express-rate-limit` rechazó con 429
el 99% del escenario de pico: esa librería cuenta las peticiones en curso, y 200 logins *correctos*
simultáneos de una cuenta superaban el límite. Se reemplazó por un contador propio que suma solo los
intentos fallidos. La tercera ejecución confirmó la corrección.

**Lectura para el informe:** caso típico de compromiso entre seguridad y disponibilidad. Cerrar una
vulnerabilidad crítica (contraseñas en texto plano) introdujo una regresión de rendimiento que solo
apareció en la prueba no funcional de regresión. El ciclo detectar → corregir → verificar se repitió
dos veces, lo que justifica mantener JMeter dentro del plan de pruebas.

**Riesgo residual:** en el pico, el login promedia 7,3 s por el costo de bcrypt. Se acepta, porque en uso
real cada usuario inicia sesión una vez por jornada (el token dura 2 h), no en cada petición como en el
plan de JMeter. Si se requiere más capacidad, la opción es escalar horizontalmente el backend.

### Evidencias generadas (en `qa/reports/`, no versionadas)

| Archivo | Contenido |
|---|---|
| `evidencia_bd_eft.txt` | Contraseñas EP3 vs EFT, usuarios aún sin hash, auditoría, admin degradado en EP3 |
| `pruebas_eft.html` | Reporte pytest de la suite EP3 sobre la versión EFT |
| `jmeter-eft/reporte-jmeter/index.html` | JMeter sobre EFT v1 (`bcryptjs`), con la regresión |
| `jmeter-eft-v3/reporte-jmeter/index.html` | JMeter sobre EFT v2 (`bcrypt` nativo + bloqueo), corregida |
| `jmeter/reporte-jmeter/index.html` | Reporte HTML de JMeter de la EP3 (línea base) |
| Artefactos del build #5 en Jenkins | gitleaks.json, npm-audit-*.json, junit.xml, pruebas.html, zap-*.html |

### Capturas pendientes

- [ ] Jenkins: Stage View del build #5 (EFT) y del build de `main`.
- [ ] Jenkins: gráfico *Test Result Trend* y detalle de pruebas del build #5.
- [ ] SonarQube: Overview, Summary y pestaña Activity (ya se tienen las dos primeras).
- [ ] GitHub: comparación `main...eft/correcciones-criticas` (pestaña *Files changed*).
- [ ] Terminal: ejecución de `test_api_correcciones_eft.py` contra ambas versiones.
- [ ] Reporte HTML de JMeter (gráfico de tiempos de respuesta).

---

## Apartado 7 – Propuesta de mejora (riesgo residual priorizado)

| Prioridad | Hallazgo | Evidencia | Propuesta | Norma |
|---|---|---|---|---|
| ✅ Corregido | No había bloqueo ante fuerza bruta | SEG-AUT-06 pasaba de 15 intentos con 401 a 429 desde el sexto | Implementado: bloqueo de 15 min por IP + usuario tras 5 fallos, con alerta en la auditoría. Pendiente: llevar el contador a Redis si se escala a varias réplicas | OWASP A07 |
| Alta | Contraseñas débiles aceptadas | SEG-AUT-04 y AUT-06: `abc123` aceptada | Validar mínimo 12 caracteres con mayúscula, número y símbolo en registro y en la creación de usuarios | OWASP A07, ERS |
| Alta | El token sigue válido tras cerrar sesión | SEG-AUT-05 | Endpoint `/logout` con lista de revocación (tabla o Redis) y expiración corta con refresh token | OWASP A07 |
| Media | Faltan cabeceras de seguridad y CORS abierto | SEG-AUT-08, ZAP (10020, 10021, 10038, 10037), SonarQube | `helmet()`, `app.disable('x-powered-by')`, CORS limitado al dominio del frontend; cabeceras equivalentes en nginx | OWASP A05 |
| Media | Errores con detalle interno de PostgreSQL | SEG-AUT-09 | Manejador de errores central que registre el detalle en el log y responda un mensaje genérico | OWASP A05 |
| Media | Retardo artificial de 5 s | SEG-AUT-10: 5015 ms; JMeter `GET /examenes` | Eliminar `delayMiddleware(5000)` en pacientes y exámenes | NFR-PERF-1 |
| Media | 16 usuarios antiguos con clave en texto plano | `evidencia_bd_eft.txt`, sección 3 | Script de migración que aplique hash a todas las claves, o forzar un restablecimiento | Ley 21.719 |
| Media | Los accesos denegados no se auditan | La auditoría solo registra consultas exitosas | Registrar los 401/403 como alertas de seguridad en el módulo de auditoría | ERS (módulo de auditoría), Ley 20.584 |
| Baja | Dependencias vulnerables | npm audit (etapa 3) | `npm audit fix` y actualización planificada; Dependabot en el repositorio | OWASP A06 |
| Baja | Contenedores ejecutados como root | SonarQube (2 issues Docker) | Instrucción `USER node` en el Dockerfile del backend | CIS Docker Benchmark |
| Baja | Cobertura 0% y duplicación 13.6% | Quality Gate de SonarQube | Pruebas unitarias con Jest y reporte LCOV hacia SonarQube; extraer el código de roles duplicado a un middleware común (ya iniciado en `middleware/auth.js`) | ISO/IEC 25010 (mantenibilidad) |

---

## Apartado 9 / IL 3.2 – Diagrama de controles automatizados

Diagrama en Mermaid. Se puede pegar en https://mermaid.live para exportarlo como imagen.

```mermaid
flowchart LR
    DEV[Desarrollador<br/>git push] --> GH[(GitHub<br/>cuidarte-plus)]
    GH --> J[Jenkins<br/>job cuidarte-devsecops]

    subgraph P[Pipeline DevSecOps]
        direction LR
        S1[1. Checkout<br/>limpieza del workspace] --> S2[2. Gitleaks<br/>secretos]
        S2 --> S3[3. npm audit<br/>SCA dependencias]
        S3 --> S4[4. SonarQube<br/>SAST + Quality Gate]
        S4 --> S5[5. Verificar<br/>ambiente QA]
        S5 --> S6[6. pytest<br/>Selenium + API<br/>32 casos]
        S6 --> S7[7. OWASP ZAP<br/>DAST baseline]
    end

    J --> S1
    S7 --> R{Resultado}
    R -->|sin hallazgos| OK[SUCCESS]
    R -->|hallazgos o pruebas fallidas| UN[UNSTABLE<br/>revisar reportes]
    R -->|ambiente caído o error| KO[FAILURE]

    S6 -.-> APP[Ambiente QA Docker<br/>frontend :3333<br/>API :4444<br/>PostgreSQL :15442]
    S7 -.-> APP
    S4 -.-> SQ[(SonarQube :9000)]
    R --> ART[Artefactos archivados<br/>gitleaks.json, npm-audit, junit.xml,<br/>pruebas.html, zap-*.html]

    classDef norma fill:#fff3cd,stroke:#b8860b
    N1[OWASP A02<br/>Ley 21.719]:::norma -.- S2
    N2[OWASP A06]:::norma -.- S3
    N3[ISO 25010<br/>OWASP Top 10]:::norma -.- S4
    N4[OWASP A01/A07<br/>Ley 20.584]:::norma -.- S6
    N5[OWASP A05]:::norma -.- S7
```

---

## IE11 – Plan de mantenimiento (borrador)

| Tipo de mantenimiento | Acción | Frecuencia | Responsable | Control automatizado |
|---|---|---|---|---|
| Correctivo | Corregir los hallazgos residuales de la tabla del apartado 7, empezando por los de prioridad alta | Siguiente iteración | Equipo de desarrollo | La prueba que hoy falla debe pasar (pytest) |
| Preventivo | Ejecutar el pipeline completo en cada push y en un build nocturno | Cada cambio y diario | Jenkins | Pipeline completo |
| Preventivo | Revisar y actualizar dependencias | Mensual o ante CVE crítico | Equipo de desarrollo | npm audit, Dependabot |
| Preventivo | Rotar `JWT_SECRET` y la clave de la base de datos | Cada 90 días o ante filtración | Responsable de infraestructura | Gitleaks (evita que el secreto vuelva al repositorio) |
| Adaptativo | Revisar las exigencias de la Ley 21.719 (vigente desde diciembre de 2026) y las instrucciones de la nueva Agencia de Protección de Datos y en la normativa de salud | Semestral | Encargado de cumplimiento | Lista de verificación normativa |
| Perfectivo | Subir la cobertura de pruebas unitarias hasta aprobar el Quality Gate | Por iteración | Equipo de QA | SonarQube |
| Regresión | Mantener las suites EP3 y EFT en el pipeline; todo incidente nuevo agrega su caso de prueba | Permanente | Equipo de QA | pytest en etapa 6 |
| Auditoría | Revisar los registros de auditoría y las alertas de acceso denegado | Semanal | Encargado de seguridad | Consulta a la tabla `auditoria` |

**Riesgo operativo detectado en esta iteración:** el permiso del socket de Docker y los archivos de
`root` en el workspace de Jenkins se pierden o se acumulan con cada reinicio. Se dejó documentado el
procedimiento (`chmod 666 /var/run/docker.sock` y `skipDefaultCheckout` en el Jenkinsfile) y se
recomienda reemplazarlo por un agente de Jenkins dedicado con el usuario en el grupo `docker`.
