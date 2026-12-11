"""
Pruebas de regresión de la EFT: verifican las correcciones críticas aplicadas
sobre Cuidarte+ (rama eft/correcciones-criticas).

Se ejecutaron contra las dos versiones (columna EP3 = rama main, EFT = rama
eft/correcciones-criticas). Los casos marcados "Corrección" fallan en EP3 y pasan
en EFT: demuestran la corrección. Los marcados "Regresión" ya se cumplían en EP3
y se mantienen para detectar si un cambio futuro los rompe.

Caso    Descripción                                     EP3     EFT   Tipo        Referencia
EFT-01  Paciente consulta la ficha de un RUT ajeno       FALLA   PASA  Corrección  OWASP A01, Ley 20.584
EFT-02  Paciente consulta la ficha de su propio RUT      PASA    PASA  Regresión   control positivo
EFT-03  Médico consulta la ficha de cualquier RUT        PASA    PASA  Regresión   control positivo
EFT-04  Médico intenta escalar el rol de un usuario      PASA    PASA  Regresión   OWASP A01
EFT-05  Administrador intenta eliminarse a sí mismo      FALLA   PASA  Corrección  OWASP A01
EFT-06  Administrador intenta cambiar su propio rol      FALLA   PASA  Corrección  OWASP A01
EFT-07  Paciente intenta crear un rol                    FALLA   PASA  Corrección  OWASP A01
EFT-08  Ruta estática de documentos eliminada            PASA    PASA  Regresión   OWASP A01, Ley 21.719
EFT-09  Paciente descarga su propio documento            PASA    PASA  Regresión   control positivo
EFT-10  Paciente descarga un documento ajeno             PASA    PASA  Regresión   OWASP A01, Ley 20.584
EFT-11  Paciente lista documentos de un examen ajeno     PASA    PASA  Regresión   OWASP A01, Ley 20.584
EFT-12  Token firmado con un secreto por defecto público FALLA*  PASA  Corrección  OWASP A07/A02
EFT-13  Token con algoritmo "none" (sin firma)           PASA    PASA  Regresión   OWASP A07
EFT-14  Token con la firma alterada                      PASA    PASA  Regresión   OWASP A07
EFT-15  Registro e inicio de sesión sin exponer la clave PASA    PASA  Regresión   OWASP A02, Ley 21.719

* EFT-12 falla en EP3 con el secreto de docker-compose.yml; con "inseguro" pasa porque
  ese valor solo se usaba si faltaba la variable JWT_SECRET.
"""
import base64
import hashlib
import hmac
import json
import time

import pytest
import requests

from conftest import API_URL, api_login, unico

T = 30

# Datos semilla de la base (BD/init): paciente 1 está asociado al usuario "paciente";
# paciente 2 no tiene usuario, por lo que su ficha es "ajena" para cualquier paciente.
RUT_PROPIO = "11111111-1"
RUT_AJENO = "16789456-K"
PACIENTE_PROPIO_ID = 1
PACIENTE_AJENO_ID = 2
ADMIN_ID = 1


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def jwt_manual(payload, secret=None, alg="HS256"):
    """Construye un JWT a mano (sin librerías) para simular tokens forjados."""
    header = b64url(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    body = b64url(json.dumps(payload).encode())
    if alg == "none":
        return f"{header}.{body}."
    firma = hmac.new(secret.encode(), f"{header}.{body}".encode(), hashlib.sha256).digest()
    return f"{header}.{body}.{b64url(firma)}"


def payload_admin():
    ahora = int(time.time())
    return {"usuarioId": ADMIN_ID, "nombreUsuario": "admin", "iat": ahora, "exp": ahora + 3600}


# ----------------------------------------------------------------------------
# Ficha clínica por RUT (pacientes.js)
# ----------------------------------------------------------------------------

@pytest.mark.seguridad
def test_EFT01_paciente_no_consulta_rut_ajeno(token_paciente):
    r = requests.get(f"{API_URL}/pacientes/buscar/rut/{RUT_AJENO}",
                     headers=auth(token_paciente), timeout=T)
    assert r.status_code == 403, \
        f"Un paciente accedió a la ficha clínica de otro paciente (HTTP {r.status_code})"


@pytest.mark.funcional
def test_EFT02_paciente_consulta_su_propio_rut(token_paciente):
    r = requests.get(f"{API_URL}/pacientes/buscar/rut/{RUT_PROPIO}",
                     headers=auth(token_paciente), timeout=T)
    assert r.status_code == 200, f"El paciente no puede ver su propia ficha (HTTP {r.status_code})"
    assert RUT_PROPIO in r.text


@pytest.mark.funcional
def test_EFT03_medico_consulta_cualquier_rut(token_medico):
    r = requests.get(f"{API_URL}/pacientes/buscar/rut/{RUT_AJENO}",
                     headers=auth(token_medico), timeout=T)
    assert r.status_code == 200, f"El médico no puede consultar fichas (HTTP {r.status_code})"


# ----------------------------------------------------------------------------
# Gestión de usuarios y roles (users.js, roles.js)
# ----------------------------------------------------------------------------

@pytest.mark.seguridad
def test_EFT04_medico_no_escala_rol_de_usuario(token_medico):
    nombre = unico("qa_rol")
    reg = requests.post(f"{API_URL}/autenticacion/registro",
                        json={"nombre_usuario": nombre, "password": "Prueba.Segura123",
                              "correo": f"{nombre}@test.cl"}, timeout=T)
    assert reg.status_code == 201, reg.text
    uid = reg.json()["usuario"]["id"]
    r = requests.put(f"{API_URL}/usuarios/{uid}", headers=auth(token_medico),
                     json={"nombre_usuario": nombre, "correo": f"{nombre}@test.cl", "rol_id": 1},
                     timeout=T)
    assert r.status_code == 403, \
        f"Un médico asignó el rol administrador a otro usuario (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT05_admin_no_se_elimina_a_si_mismo(token_admin):
    r = requests.delete(f"{API_URL}/usuarios/{ADMIN_ID}", headers=auth(token_admin), timeout=T)
    assert r.status_code == 400, \
        f"El administrador pudo eliminar su propia cuenta (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT06_admin_no_cambia_su_propio_rol(token_admin):
    r = requests.put(f"{API_URL}/usuarios/{ADMIN_ID}", headers=auth(token_admin),
                     json={"nombre_usuario": "admin", "correo": "admin@cuidarte.cl", "rol_id": 3},
                     timeout=T)
    assert r.status_code == 400, \
        f"El administrador pudo cambiar su propio rol (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT07_paciente_no_crea_roles(token_paciente):
    r = requests.post(f"{API_URL}/roles", headers=auth(token_paciente),
                      json={"nombre": unico("rol_qa"), "descripcion": "creado por QA"}, timeout=T)
    assert r.status_code == 403, f"Un paciente creó un rol (HTTP {r.status_code})"


# ----------------------------------------------------------------------------
# Documentos de exámenes (documentos.js, app.js)
# ----------------------------------------------------------------------------

@pytest.mark.seguridad
def test_EFT08_ruta_estatica_documentos_eliminada():
    r = requests.get(f"{API_URL}/files/documentos/", timeout=T)
    assert r.status_code == 404, \
        f"La carpeta de documentos sigue publicada sin autenticación (HTTP {r.status_code})"


def crear_examen_con_documento(paciente_id, nombre):
    """Crea (como médico) un examen con un PDF mínimo para el paciente indicado."""
    tok = api_login("medico")
    ex = requests.post(f"{API_URL}/examenes", headers=auth(tok),
                       json={"tipo_examen_medico_id": 1, "paciente_id": paciente_id,
                             "diagnosis": f"QA EFT - {nombre}"}, timeout=T)
    assert ex.status_code == 201, ex.text
    examen_id = ex.json()["id"]
    pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
    doc = requests.post(f"{API_URL}/documentos", headers=auth(tok),
                        data={"examen_medico_id": examen_id, "paciente_id": paciente_id},
                        files={"documento": (f"{nombre}.pdf", pdf, "application/pdf")}, timeout=T)
    assert doc.status_code == 201, doc.text
    return tok, {"examen_id": examen_id, "doc_id": doc.json()["documento"]["id"]}


def borrar_examen(tok, datos):
    # Limpieza (si falla no afecta el resultado de las pruebas)
    requests.delete(f"{API_URL}/documentos/{datos['doc_id']}", headers=auth(tok), timeout=T)
    requests.delete(f"{API_URL}/examenes/{datos['examen_id']}", headers=auth(tok), timeout=T)


@pytest.fixture(scope="module")
def documento_propio():
    """Examen con PDF del paciente asociado al usuario 'paciente'."""
    tok, datos = crear_examen_con_documento(PACIENTE_PROPIO_ID, "qa_propio")
    yield datos
    borrar_examen(tok, datos)


@pytest.fixture(scope="module")
def documento_ajeno():
    """Examen con PDF de un paciente distinto al usuario 'paciente'."""
    tok, datos = crear_examen_con_documento(PACIENTE_AJENO_ID, "qa_ajeno")
    yield datos
    borrar_examen(tok, datos)


@pytest.mark.funcional
def test_EFT09_paciente_descarga_su_documento(token_paciente, documento_propio):
    lista = requests.get(f"{API_URL}/documentos/examen/{documento_propio['examen_id']}",
                         headers=auth(token_paciente), timeout=T)
    assert lista.status_code == 200, f"El paciente no puede listar sus documentos (HTTP {lista.status_code})"
    r = requests.get(f"{API_URL}/documentos/{documento_propio['doc_id']}",
                     headers=auth(token_paciente), timeout=T)
    assert r.status_code == 200, f"El paciente no puede descargar su documento (HTTP {r.status_code})"
    assert r.content.startswith(b"%PDF")


@pytest.mark.seguridad
def test_EFT10_paciente_no_descarga_documento_ajeno(token_paciente, documento_ajeno):
    r = requests.get(f"{API_URL}/documentos/{documento_ajeno['doc_id']}",
                     headers=auth(token_paciente), timeout=T)
    assert r.status_code == 403, \
        f"Un paciente descargó el examen de otro paciente (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT11_paciente_no_lista_documentos_ajenos(token_paciente, documento_ajeno):
    r = requests.get(f"{API_URL}/documentos/examen/{documento_ajeno['examen_id']}",
                     headers=auth(token_paciente), timeout=T)
    assert r.status_code == 403, \
        f"Un paciente listó los documentos de otro paciente (HTTP {r.status_code})"


# ----------------------------------------------------------------------------
# Tokens JWT forjados (config.js, middleware/auth.js)
# ----------------------------------------------------------------------------

@pytest.mark.seguridad
@pytest.mark.parametrize("secreto", ["inseguro", "your-secret-key-change-in-production"])
def test_EFT12_token_con_secreto_por_defecto_rechazado(secreto):
    # En la EP3 el código usaba "inseguro" si faltaba JWT_SECRET, y docker-compose.yml
    # inyectaba "your-secret-key-change-in-production": ambos son públicos (están en el
    # repositorio), así que cualquiera podía firmar un token de administrador.
    tok = jwt_manual(payload_admin(), secret=secreto)
    r = requests.get(f"{API_URL}/usuarios", headers=auth(tok), timeout=T)
    assert r.status_code == 401, \
        f"La API aceptó un token firmado con el secreto por defecto '{secreto}' (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT13_token_sin_firma_alg_none_rechazado():
    tok = jwt_manual(payload_admin(), alg="none")
    r = requests.get(f"{API_URL}/usuarios", headers=auth(tok), timeout=T)
    assert r.status_code == 401, \
        f"La API aceptó un token sin firma (alg none) (HTTP {r.status_code})"


@pytest.mark.seguridad
def test_EFT14_token_con_firma_alterada_rechazado(token_paciente):
    # Se toma un token válido de paciente y se cambia el payload por el del administrador.
    header, _, firma = token_paciente.split(".")
    falso = f"{header}.{b64url(json.dumps(payload_admin()).encode())}.{firma}"
    r = requests.get(f"{API_URL}/usuarios", headers=auth(falso), timeout=T)
    assert r.status_code == 401, \
        f"La API aceptó un token con el payload alterado (HTTP {r.status_code})"


# ----------------------------------------------------------------------------
# Contraseñas (auth.js)
# ----------------------------------------------------------------------------

@pytest.mark.seguridad
def test_EFT15_registro_y_login_sin_exponer_contrasena():
    nombre = unico("qa_hash")
    clave = "Prueba.Segura123"
    reg = requests.post(f"{API_URL}/autenticacion/registro",
                        json={"nombre_usuario": nombre, "password": clave,
                              "correo": f"{nombre}@test.cl"}, timeout=T)
    assert reg.status_code == 201, reg.text
    log = requests.post(f"{API_URL}/autenticacion/login",
                        json={"nombre_usuario": nombre, "password": clave}, timeout=T)
    assert log.status_code == 200, f"El usuario recién registrado no puede iniciar sesión ({log.status_code})"
    for resp in (reg, log):
        assert clave not in resp.text, "La respuesta devuelve la contraseña en texto plano"
