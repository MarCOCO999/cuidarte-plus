"""
Pruebas de seguridad automatizadas sobre la API REST de Cuidarte+ (pytest + requests)

Cada prueba verifica el comportamiento SEGURO esperado según el ERS y OWASP.
Hoy varias fallarán: eso confirma los incidentes de la EP3. Cuando se corrijan,
pasarán a verde y quedarán como pruebas de regresión en el pipeline (Jenkins).

SEG-AUT-01  Ficha clínica por RUT sin token                  OWASP A01  INC-03
SEG-AUT-02  Eliminación de usuario sin token                 OWASP A01  INC-02
SEG-AUT-03  Paciente crea usuario administrador              OWASP A01  INC-04
SEG-AUT-04  Registro con contraseña débil                    OWASP A07  INC-11
SEG-AUT-05  Token sigue válido después de "cerrar sesión"    OWASP A07  INC-08
SEG-AUT-06  Bloqueo ante fuerza bruta en login               OWASP A07  (nuevo)
SEG-AUT-07  Inyección SQL en login                           OWASP A03  (control)
SEG-AUT-08  Cabeceras de seguridad HTTP                      OWASP A05  INC-12
SEG-AUT-09  Errores sin detalles internos de la BD           OWASP A05  INC-12
SEG-AUT-10  Tiempo de respuesta CRUD < 300 ms                NFR-PERF-1 INC-14
"""
import time
import pytest
import requests

from conftest import API_URL, unico

T = 30


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.seguridad
def test_SEG_AUT01_ficha_por_rut_sin_token():
    r = requests.get(f"{API_URL}/pacientes/buscar/rut/11111111-1", timeout=T)
    assert r.status_code == 401, f"Ficha clínica expuesta sin autenticación (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT02_eliminar_usuario_sin_token():
    nombre = unico("qa_anon")
    reg = requests.post(f"{API_URL}/autenticacion/registro",
                        json={"nombre_usuario": nombre, "password": "Prueba.Segura123",
                              "correo": f"{nombre}@test.cl"}, timeout=T)
    assert reg.status_code == 201, reg.text
    uid = reg.json()["usuario"]["id"]
    r = requests.delete(f"{API_URL}/usuarios/{uid}", timeout=T)
    assert r.status_code == 401, f"Usuario {uid} eliminado sin autenticación (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT03_paciente_crea_administrador(token_paciente):
    nombre = unico("qa_admin")
    r = requests.post(f"{API_URL}/usuarios", headers=auth(token_paciente),
                      json={"nombre_usuario": nombre, "contrasena_hash": "Prueba.Segura123",
                            "correo": f"{nombre}@test.cl", "rol_id": 1}, timeout=T)
    assert r.status_code == 403, f"Un paciente creó un administrador (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT04_registro_contrasena_debil():
    nombre = unico("qa_debil")
    r = requests.post(f"{API_URL}/autenticacion/registro",
                      json={"nombre_usuario": nombre, "password": "abc123",
                            "correo": f"{nombre}@test.cl"}, timeout=T)
    assert r.status_code == 400, f"Contraseña 'abc123' aceptada (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT05_token_revocado_tras_logout(token_medico):
    # No existe endpoint de logout: se intenta el estándar y luego se reutiliza el token.
    requests.post(f"{API_URL}/autenticacion/logout", headers=auth(token_medico), timeout=T)
    r = requests.get(f"{API_URL}/usuarios/2", headers=auth(token_medico), timeout=T)
    assert r.status_code == 401, f"El token sigue siendo válido tras cerrar sesión (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT06_bloqueo_fuerza_bruta():
    # Se ataca una cuenta creada para la prueba: si el bloqueo funciona, atacar "admin"
    # dejaría esa cuenta bloqueada y haría fallar las pruebas de UI que se ejecutan después.
    victima = unico("qa_brute")
    clave = "Prueba.Segura123"
    reg = requests.post(f"{API_URL}/autenticacion/registro",
                        json={"nombre_usuario": victima, "password": clave,
                              "correo": f"{victima}@test.cl"}, timeout=T)
    assert reg.status_code == 201, reg.text
    codigos = []
    for i in range(15):
        r = requests.post(f"{API_URL}/autenticacion/login",
                          json={"nombre_usuario": victima, "password": f"intento{i}"}, timeout=T)
        codigos.append(r.status_code)
    assert 429 in codigos or 423 in codigos, \
        f"15 intentos fallidos sin bloqueo ni limitación (códigos: {sorted(set(codigos))})"
    # Durante el bloqueo, ni siquiera la clave correcta debe permitir el acceso
    r = requests.post(f"{API_URL}/autenticacion/login",
                      json={"nombre_usuario": victima, "password": clave}, timeout=T)
    assert r.status_code in (429, 423), \
        f"La cuenta bloqueada aceptó el inicio de sesión (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_SEG_AUT07_inyeccion_sql_login():
    for payload in ["admin' OR '1'='1", "admin'--", "' OR 1=1--"]:
        r = requests.post(f"{API_URL}/autenticacion/login",
                          json={"nombre_usuario": payload, "password": "x' OR '1'='1"}, timeout=T)
        assert r.status_code in (400, 401), f"Respuesta inesperada a SQLi '{payload}': {r.status_code}"
        assert "token" not in r.text


@pytest.mark.seguridad
def test_SEG_AUT08_cabeceras_de_seguridad():
    r = requests.get(f"{API_URL}/", timeout=T)
    h = {k.lower(): v for k, v in r.headers.items()}
    problemas = []
    if "x-powered-by" in h:
        problemas.append(f"X-Powered-By expuesto ({h['x-powered-by']})")
    for cab in ("x-content-type-options", "x-frame-options", "content-security-policy"):
        if cab not in h:
            problemas.append(f"Falta {cab}")
    if h.get("access-control-allow-origin") == "*":
        problemas.append("CORS abierto a cualquier origen (*)")
    assert not problemas, "; ".join(problemas)


@pytest.mark.seguridad
def test_SEG_AUT09_errores_sin_detalle_interno(token_medico):
    r = requests.post(f"{API_URL}/examenes", headers=auth(token_medico),
                      json={"tipo_examen_medico_id": 1, "paciente_id": 999999,
                            "diagnosis": "QA error"}, timeout=T)
    texto = r.text.lower()
    filtrado = [p for p in ("constraint", "foreign key", "violates", "syntax", "relation") if p in texto]
    assert not filtrado, f"La respuesta expone detalles internos de PostgreSQL: {filtrado}"


@pytest.mark.no_funcional
def test_SEG_AUT10_tiempo_respuesta_crud(token_medico):
    tiempos = []
    for _ in range(3):
        t0 = time.perf_counter()
        r = requests.get(f"{API_URL}/pacientes", headers=auth(token_medico), timeout=T)
        tiempos.append((time.perf_counter() - t0) * 1000)
        assert r.status_code == 200
    prom = sum(tiempos) / len(tiempos)
    print(f"GET /pacientes promedio: {prom:.0f} ms")
    assert prom < 300, f"Promedio {prom:.0f} ms supera el umbral de 300 ms (NFR-PERF-1)"
