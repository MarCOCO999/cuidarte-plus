# Borrador – Apartados 1, 2 y 8 del informe EFT (Cuidarte+, Caso B)

> Texto en registro formal técnico, listo para adaptar al formato del informe (Arial 14 / 11, interlineado 1,5).
> Los estados de cumplimiento del apartado 2 se basan en la evidencia generada en esta iteración
> (pruebas automatizadas, JMeter, SonarQube, ZAP y revisión del código fuente).

---

## 1. Introducción y contexto del sistema

### 1.1 Descripción de la empresa

CreaLab SpA es una empresa especializada en soluciones tecnológicas para pequeñas y medianas empresas.
Su departamento de desarrollo construye Cuidarte+, una plataforma web integral que permite a clínicas y
centros médicos gestionar la información de sus pacientes y poner a disposición los resultados de exámenes
médicos. Dado que el sistema trata datos de salud, que la legislación chilena califica como datos personales
sensibles, la organización enfrenta exigencias crecientes en materia de seguridad, privacidad y cumplimiento
regulatorio.

### 1.2 Objetivos del sistema

- Permitir a los médicos registrar y gestionar pacientes y exámenes médicos, incluidos sus documentos clínicos.
- Permitir a los pacientes consultar y descargar únicamente su propia información clínica.
- Permitir a los administradores gestionar usuarios y roles, y supervisar el uso del sistema mediante auditoría.
- Garantizar la confidencialidad de la información clínica mediante control de acceso por rol, autenticación
  segura y trazabilidad de las acciones críticas.
- Ofrecer una experiencia accesible y responsiva en computadores, tablets y móviles, con especial atención a
  usuarios adultos mayores.

### 1.3 Módulos y perfiles de usuario

| Módulo | Función principal |
|---|---|
| Autenticación | Inicio y cierre de sesión mediante JWT; registro de nuevos usuarios con rol paciente por defecto |
| Gestión de pacientes | Creación, edición, eliminación y búsqueda de pacientes (incluida la búsqueda por RUT) |
| Exámenes médicos | Registro de exámenes y carga o descarga de documentos clínicos (PDF e imágenes) |
| Auditoría | Registro de acciones de los usuarios y alertas de seguridad |
| Gestión de usuarios | Administración de cuentas y asignación de roles |

| Perfil | Permisos según el ERS |
|---|---|
| Administrador | Acceso completo: usuarios, roles, exámenes y auditoría (RB-2) |
| Médico | Registra y gestiona pacientes y exámenes; ve la información clínica de cualquier paciente (RB-3) |
| Paciente | Solo lectura de sus propios exámenes y documentos (RB-1) |
| Visitante | Solo accede al flujo de registro, sin acceso a datos |

### 1.4 Arquitectura

Cuidarte+ es una aplicación web de tres capas:

- **Frontend:** SPA en React 19 con Material UI 7 y Tailwind 3, que consume la API mediante axios. Se sirve con nginx.
- **Backend:** API REST en Node.js con Express 4. Autentica con JSON Web Tokens (jsonwebtoken 9) firmados
  con HS256 y valida las entradas con esquemas yup.
- **Base de datos:** PostgreSQL 15. Almacena usuarios, roles, pacientes, exámenes, documentos y registros de auditoría.

Para las pruebas, el sistema se ejecuta en contenedores Docker Compose: frontend en el puerto 3333, API en el
4444 y PostgreSQL en el 15442. El control de calidad automatizado corre en un servidor Jenkins con SonarQube
(puerto 9000), integrado según el diagrama del pipeline DevSecOps (ver Anexos).

### 1.5 Contexto de esta iteración

En la Evaluación Parcial 3 (EP3) se automatizaron las pruebas del sistema y se identificaron incidentes de
seguridad críticos: control de acceso deficiente sobre la ficha clínica y la gestión de usuarios, contraseñas
almacenadas en texto plano y secretos publicados en el repositorio.

Para esta evaluación, el enunciado indica que Cuidarte+ fue modificado con nuevas funcionalidades, corrección
de vulnerabilidades y un fuerte control de acceso por roles. Como la versión modificada no fue entregada al
equipo, las correcciones críticas fueron implementadas por el propio equipo. Se conservaron ambas versiones en
el repositorio para comparar los resultados:

| Versión | Rama Git | Descripción |
|---|---|---|
| EP3 | `main` | Código base evaluado en la EP3 |
| EFT | `eft/correcciones-criticas` | Código con las correcciones críticas y una nueva suite de regresión |

El objetivo de este informe es documentar la nueva iteración del control de calidad, seguridad y cumplimiento
normativo sobre la versión EFT: verificar las correcciones, detectar regresiones y priorizar el riesgo residual.

---

## 2. Clasificación de requerimientos

Leyenda de estado: ✅ Cumple · ⚠️ Cumple parcialmente · ❌ No cumple · — No verificado en esta iteración.

### 2.1 Requerimientos funcionales

| ID | Requerimiento (ERS) | Módulo | Estado | Evidencia |
|---|---|---|---|---|
| RF-1.1 | Autenticación con nombre de usuario y contraseña | Autenticación | ✅ | AUT-01, EFT-15 |
| RF-1.2 | Cierre de sesión y revocación de tokens | Autenticación | ❌ | SEG-AUT-05: el token sigue válido tras el logout (no existe endpoint de revocación) |
| RF-2.1 | Registro rápido con rol paciente por defecto | Autenticación | ✅ | EFT-15, SEG-AUT-02 |
| RF-2.2 | Médico o administrador busca pacientes | Pacientes | ✅ | EFT-03 |
| RF-2.3 | Médico o administrador registra pacientes | Pacientes | — | Sin caso automatizado en esta iteración |
| RF-2.4 | Médico o administrador edita pacientes | Pacientes | — | Sin caso automatizado en esta iteración |
| RF-2.5 | Médico o administrador visualiza pacientes | Pacientes | ✅ | EFT-03, SEG-AUT-10 (respuesta 200) |
| RF-2.6 | Administrador visualiza usuarios | Usuarios | — | AUT-04 verifica que el paciente no accede; el acceso del administrador no tiene caso automatizado |
| RF-2.7 | Administrador edita usuarios y roles | Usuarios | ✅ | EFT-04 y EFT-06: solo el admin cambia roles y no puede cambiar el suyo |
| RF-2.8 | Administrador elimina usuarios | Usuarios | ✅ | SEG-AUT-02 y EFT-05: sin token 401; el admin no puede eliminarse a sí mismo |
| RF-3.1 | Médico registra exámenes | Exámenes | ✅ | Fixtures de EFT-09/10/11 crean exámenes como médico (201) |
| RF-3.2 | Médico edita exámenes y documentos | Exámenes | — | Sin caso automatizado en esta iteración |
| RF-3.3 | Médico elimina exámenes o documentos, con eliminación lógica y confirmación | Exámenes | ⚠️ | La eliminación existe, pero es física (`DELETE FROM examen_medico` y `documentos_examen`), no lógica como exige el criterio de aceptación |
| RF-4.1 | Paciente visualiza sus exámenes | Exámenes | ✅ | EFT-09; EFT-10 y EFT-11 impiden ver los ajenos |
| RF-4.2 | Paciente descarga sus documentos | Exámenes | ✅ | EFT-09 (descarga de PDF propio, 200) |
| RF-4.3 | Adjuntar documento en PDF, DOC, PPT, JPG o PNG | Exámenes | ⚠️ | El backend acepta solo PDF, JPG y PNG (`fileFilter` en `documentos.js`); DOC y PPT se rechazan |
| RF-4.4 | Documentos en almacenamiento interno, referenciados en la BD | Exámenes | ❌ | Los archivos se guardan dentro de la BD (columna `BYTEA`), no en un almacenamiento separado |
| RF-5.1 | Auditar acciones críticas, incluidas la subida y la descarga de documentos | Auditoría | ⚠️ | Se auditan login, consulta de ficha por RUT, subida y eliminación de documentos y bloqueos de login; la **descarga** de documentos no se audita |

### 2.2 Requerimientos no funcionales

| ID | Requerimiento | Tipo | Estado | Evidencia |
|---|---|---|---|---|
| NFR-PERF-1 | CRUD simple < 300 ms bajo carga normal | Rendimiento | ❌ | SEG-AUT-10: `GET /pacientes` 5 015 ms por un retardo artificial de 5 s en el código; `GET /tipo-examen` cumple (5 ms) |
| NFR-PERF-2 | Página principal < 2 s en móvil | Rendimiento | — | No medido (se propone Lighthouse) |
| NFR-PERF-3 | 200 usuarios concurrentes | Rendimiento | ⚠️ | JMeter, pico de 200 usuarios en 10 s: 0,10% de errores, pero login promedio de 7,3 s |
| Criterio RF-4 | Subida y descarga en ≤ 10 s | Rendimiento | ✅ | La subida tarda ~5 s (retardo artificial); la descarga, < 1 s |
| NFR-USAB-1 a 4 | Legibilidad, flujos claros, ayuda, acceso paciente → exámenes | Usabilidad | — | Requiere pruebas con usuarios adultos mayores (5 usuarios, según el ERS) |
| NFR-DIS-1 | Disponibilidad de 99,5% mensual | Disponibilidad | — | No medible en ambiente QA; el estrés con `bcryptjs` evidenció un riesgo de indisponibilidad, ya corregido |
| NFR-DIS-2 | Ventana de mantenimiento y migración segura | Mantenibilidad | ⚠️ | La migración de contraseñas a hash es transparente, pero quedan 16 cuentas antiguas sin migrar |
| NFR-COMPAT-1 | Últimas 2 versiones de Chrome, Firefox, Safari y Edge | Compatibilidad | ⚠️ | Solo se automatizó Chrome (Selenium) |
| NFR-COMPAT-2 | Responsivo en móviles y tablets | Compatibilidad | ✅ | AUT-07 (vista móvil de exámenes) |

### 2.3 Requerimientos de seguridad

| ID | Requerimiento | Estado | Evidencia |
|---|---|---|---|
| NFR-SEG-1 | TLS en todas las comunicaciones | ❌ | El ambiente sirve solo HTTP (puertos 3333 y 4444), sin certificado ni redirección a HTTPS |
| NFR-SEG-2 | Contraseñas con hash bcrypt | ✅ | bcrypt nativo, costo 12 (`evidencia_bd_eft.txt`); en EP3 estaban en texto plano |
| NFR-SEG-3 | Cifrado de datos sensibles en reposo | ❌ | Fichas y documentos clínicos se almacenan sin cifrar en PostgreSQL |
| NFR-SEG-4 | Control de acceso por rol en el backend | ✅ | Middleware `checkRole`; EFT-01, 04 a 07 y 10, 11; SEG-AUT-01 a 03 |
| NFR-SEG-5 | Protección contra CSRF, XSS y SQLi; validación de entradas | ⚠️ | SQLi controlada (SEG-AUT-07); validación con yup; ZAP sin FAIL, pero sin CSP ni cabeceras anti-clickjacking (SEG-AUT-08) |
| NFR-SEG-6 | Gestión de logs segura | ⚠️ | Auditoría con alertas de bloqueo; los errores exponen detalles internos de PostgreSQL (SEG-AUT-09) |
| NFR-SEG-7 | Políticas de respaldo y recuperación | — | No evidenciadas en el ambiente entregado |
| NFR-SEG-8 | Cumplimiento de normativa de protección de datos | ⚠️ | Ver 2.4 |
| NFR-SEG-9 | Sesión mediante JWT | ⚠️ | JWT HS256 con secreto obligatorio de ≥ 32 caracteres y expiración de 2 h; falta revocación y refresh token (RF-1.2) |
| Restricción 2.4 | Contraseña de mínimo 12 caracteres con mayúscula, minúscula, número y símbolo | ❌ | SEG-AUT-04 y AUT-06: `abc123` es aceptada |
| (Hallazgo) | Bloqueo ante fuerza bruta | ✅ | SEG-AUT-06: 429 desde el sexto intento fallido, con alerta en la auditoría |

### 2.4 Requerimientos normativos y estándares aplicables

| Norma o estándar | Exigencia relevante para Cuidarte+ | Requerimientos relacionados | Estado |
|---|---|---|---|
| **Ley 20.584** (derechos y deberes de los pacientes) | La ficha clínica es reservada: solo acceden el paciente, su equipo tratante y las personas autorizadas | NFR-SEG-4, RB-1, RB-3, RF-4.1 | ✅ Corregido en EFT: el paciente ya no accede a fichas ajenas (EFT-01, EFT-10, EFT-11) |
| **Ley 19.628**, modificada por la **Ley 21.719** (protección de datos personales, vigente desde diciembre de 2026) | Los datos de salud son sensibles; se exigen medidas de seguridad apropiadas, confidencialidad, trazabilidad y notificación de brechas | NFR-SEG-2, 3, 6, 8; RF-5.1 | ⚠️ Hash de contraseñas y auditoría implementados; faltan cifrado en reposo (NFR-SEG-3) y auditoría de descargas |
| **Ley 21.663** (Ley Marco de Ciberseguridad) | Gestión de riesgos y reporte de incidentes en servicios esenciales, como los prestadores de salud | NFR-SEG-6, NFR-SEG-7 | ⚠️ Existen alertas de seguridad en la auditoría; no hay procedimiento de respaldo ni de reporte de incidentes |
| **OWASP Top 10 (2021)** | A01 control de acceso, A02 fallas criptográficas, A05 configuración, A06 componentes vulnerables, A07 autenticación | NFR-SEG-1 a 9 | ⚠️ A01, A02 y A07 corregidos en lo crítico; A05 y A06 pendientes |
| **ISO/IEC 25010** | Modelo de calidad: adecuación funcional, eficiencia de desempeño, seguridad, mantenibilidad, usabilidad y compatibilidad | Todos los NFR | ⚠️ Mantenibilidad observada por SonarQube (cobertura 0%, duplicación 13,6%) |
| **WCAG 2.1** (nivel AA) | Contraste, tamaño de controles, etiquetas ARIA y navegación por teclado | 3.1.1 del ERS, NFR-USAB-1 | — Pendiente de auditoría de accesibilidad |

### 2.5 Reglas de negocio

| ID | Regla | Estado | Evidencia |
|---|---|---|---|
| RB-1 | El paciente solo tiene permisos de lectura | ✅ | SEG-AUT-03 (no crea usuarios), EFT-07 (no crea roles) |
| RB-2 | El administrador tiene acceso completo | ✅ | Con dos salvaguardas añadidas: no puede eliminarse ni cambiar su propio rol (EFT-05, EFT-06), para no dejar el sistema sin administrador |
| RB-3 | El médico ve la información clínica de cualquier paciente | ✅ | EFT-03 |

---

## 8. Conclusiones sobre calidad, seguridad y cumplimiento normativo

**Sobre la seguridad.** La iteración cumplió su objetivo principal: los incidentes críticos de la EP3 fueron
corregidos y verificados con evidencia reproducible. La suite de regresión creada para esta evaluación falló en
5 de 16 ejecuciones sobre la versión EP3 y pasó en las 16 sobre la versión EFT. Ese contraste demuestra, entre
otros puntos, que un paciente ya no puede acceder a la ficha clínica de otra persona y que el secreto JWT ya no
es público. Las contraseñas pasaron de texto plano a hash bcrypt, Gitleaks dejó de detectar secretos en el
repositorio y se incorporó un bloqueo ante fuerza bruta con alertas en la auditoría. En el pipeline de Jenkins,
la versión EFT pasa 27 de 33 pruebas.

**Sobre la calidad y el rendimiento.** La iteración también mostró que corregir no basta: hay que volver a
verificar. La corrección de contraseñas introdujo una regresión de rendimiento que no detectó ninguna prueba
funcional y que solo apareció en la prueba de estrés con JMeter: 87,9% de errores y la API completa bloqueada,
un vector de denegación de servicio. La causa fue identificada y medida (la librería `bcryptjs` bloqueaba el hilo
de Node.js). Tras corregirla, la tasa de errores bajó a 0,10%. En la verificación se detectó un segundo defecto,
en el limitador de intentos, que también fue corregido. Este ciclo de detectar, corregir y verificar, repetido
dos veces, confirma el valor de mantener pruebas no funcionales dentro del plan de regresión, y no solo pruebas
de seguridad o funcionales. El Quality Gate de SonarQube sigue fallando por cobertura de pruebas unitarias (0%) y
duplicación de código (13,6%). Son deudas de mantenibilidad heredadas, no vulnerabilidades, y el análisis del
código nuevo no registró issues nuevos.

**Sobre el cumplimiento normativo.** El cumplimiento de la Ley 20.584 en cuanto a la reserva de la ficha clínica
mejoró sustancialmente, porque el control de acceso ahora se aplica en el backend según el rol. Sin embargo, el
sistema todavía no cumple exigencias relevantes de la Ley 21.719, ya vigente, y del propio ERS:

- Las comunicaciones no usan TLS.
- Los datos clínicos no están cifrados en reposo.
- La descarga de documentos no queda auditada.
- La política de contraseñas no se aplica.
- Las sesiones no se pueden revocar.

Además, la revisión contra el ERS reveló brechas funcionales que las pruebas automatizadas no cubrían: la
eliminación física en lugar de lógica, los formatos DOC y PPT no admitidos y los documentos guardados dentro de
la base de datos. Con estos pendientes, Cuidarte+ **aún no está en condiciones de operar con datos reales de
pacientes**. El riesgo residual está identificado, priorizado y cubierto por pruebas que hoy fallan y que
pasarán a verde cuando se corrija cada punto.

**Reflexión final.** La calidad y la seguridad no se alcanzan con una corrección puntual, sino con un proceso
continuo y verificable. El pipeline DevSecOps (Gitleaks, npm audit, SonarQube, pytest con Selenium y OWASP ZAP),
sumado a las pruebas de rendimiento, permitió medir objetivamente el avance entre la EP3 y la EFT, detectar
efectos colaterales de las propias correcciones y dejar una base de regresión para las siguientes iteraciones.
En un sistema de salud, donde un error de autorización expone información sensible de personas reales, esa
trazabilidad entre requerimiento, prueba, hallazgo y corrección es tanto una exigencia técnica como una
obligación ética y legal.
