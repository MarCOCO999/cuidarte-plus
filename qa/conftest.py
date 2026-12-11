"""
Configuración común de las pruebas automatizadas de Cuidarte+.

Variables de entorno (opcionales):
  FRONT_URL        URL del frontend            (por defecto http://localhost:3333)
  API_URL          URL de la API               (por defecto http://localhost:4444)
  SELENIUM_REMOTE  URL de un Selenium Grid     (lo usa Jenkins; en local se deja vacío)
  HEADLESS         "1" para no abrir ventana   (por defecto 0 en local)
"""
import os
import time
import pytest
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

FRONT_URL = os.getenv("FRONT_URL", "http://localhost:3333").strip().rstrip("/")
API_URL = os.getenv("API_URL", "http://localhost:4444").strip().rstrip("/")
SELENIUM_REMOTE = os.getenv("SELENIUM_REMOTE", "").strip()
HEADLESS = os.getenv("HEADLESS", "0") == "1"

EVIDENCIA_DIR = os.path.join(os.path.dirname(__file__), "reports", "evidencias")
os.makedirs(EVIDENCIA_DIR, exist_ok=True)

USUARIOS = {
    "admin": ("admin", "admin"),
    "medico": ("medico", "medico"),
    "paciente": ("paciente", "paciente"),
}


@pytest.fixture
def driver(request):
    opts = Options()
    if HEADLESS or SELENIUM_REMOTE:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    # Evita el diálogo nativo de Chrome "contraseña filtrada" (admin/admin, medico/medico),
    # que bloquea los clics en la página cuando el navegador corre con ventana.
    opts.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "profile.password_manager_leak_detection": False,
    })
    if SELENIUM_REMOTE:
        drv = webdriver.Remote(command_executor=SELENIUM_REMOTE, options=opts)
    else:
        drv = webdriver.Chrome(options=opts)  # Selenium Manager descarga el driver
    drv.implicitly_wait(2)
    yield drv
    # Captura de evidencia al final de cada prueba (pasó o falló)
    nombre = request.node.name.replace("/", "_")
    drv.save_screenshot(os.path.join(EVIDENCIA_DIR, f"{nombre}.png"))
    drv.quit()


def api_login(usuario):
    """Devuelve el token JWT de uno de los usuarios semilla."""
    user, pwd = USUARIOS[usuario]
    r = requests.post(f"{API_URL}/autenticacion/login",
                      json={"nombre_usuario": user, "password": pwd}, timeout=30)
    r.raise_for_status()
    return r.json()["token"]


def unico(prefijo):
    """Nombre único por ejecución para no chocar con datos anteriores."""
    return f"{prefijo}_{int(time.time() * 1000) % 10_000_000}"


@pytest.fixture
def token_admin():
    return api_login("admin")


@pytest.fixture
def token_medico():
    return api_login("medico")


@pytest.fixture
def token_paciente():
    return api_login("paciente")
