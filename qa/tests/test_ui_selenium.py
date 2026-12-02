"""
Pruebas funcionales automatizadas de interfaz (Selenium WebDriver) – Cuidarte+

AUT-01  Inicio de sesión exitoso                       RF-1.1 / NFR-SEG-9
AUT-02  Inicio de sesión con credenciales inválidas    RF-1.1
AUT-03  Ruta protegida sin sesión redirige a login     NFR-SEG-4
AUT-04  Paciente no accede a gestión de usuarios       RB-1 / NFR-SEG-4
AUT-05  Cierre de sesión elimina la sesión del cliente RF-1.2
AUT-06  Registro rechaza contraseña débil              ERS 2.4 / NFR-SEG-2
AUT-07  Vista de exámenes responsiva en móvil          NFR-COMPAT-2
"""
import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from conftest import FRONT_URL, USUARIOS, unico

ESPERA = 15


def login_ui(driver, usuario):
    user, pwd = USUARIOS[usuario]
    driver.get(f"{FRONT_URL}/login")
    w = WebDriverWait(driver, ESPERA)
    w.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='input-nombre-usuario']"))).send_keys(user)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='input-password']").send_keys(pwd)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='button-login']").click()
    w.until(EC.url_contains("/home"))


def token_en_navegador(driver):
    return driver.execute_script("return window.localStorage.getItem('token');")


@pytest.mark.funcional
def test_AUT01_login_exitoso(driver):
    """El usuario admin inicia sesión y llega al panel con un JWT guardado."""
    inicio = time.time()
    login_ui(driver, "admin")
    assert "/home" in driver.current_url
    token = token_en_navegador(driver)
    assert token and token.count(".") == 2, "No se generó un token JWT"
    print(f"Tiempo de login: {time.time() - inicio:.2f} s")


@pytest.mark.funcional
def test_AUT02_login_credenciales_invalidas(driver):
    """Con contraseña incorrecta no se inicia sesión ni se emite token."""
    driver.get(f"{FRONT_URL}/login")
    w = WebDriverWait(driver, ESPERA)
    w.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='input-nombre-usuario']"))).send_keys("admin")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='input-password']").send_keys("clave-incorrecta")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='button-login']").click()
    w.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'Credenciales inválidas')]")))
    assert "/login" in driver.current_url
    assert token_en_navegador(driver) is None


@pytest.mark.seguridad
def test_AUT03_ruta_protegida_sin_sesion(driver):
    """Sin sesión, /pacientes debe redirigir al login."""
    driver.get(f"{FRONT_URL}/login")
    driver.execute_script("window.localStorage.clear();")
    driver.get(f"{FRONT_URL}/pacientes")
    WebDriverWait(driver, ESPERA).until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


@pytest.mark.seguridad
def test_AUT04_paciente_no_accede_a_usuarios(driver):
    """Un paciente que escribe /usuarios en la barra recibe 'No autorizado'."""
    login_ui(driver, "paciente")
    driver.get(f"{FRONT_URL}/usuarios")
    WebDriverWait(driver, ESPERA).until(
        EC.presence_of_element_located((By.XPATH, "//*[contains(text(),'No autorizado')]")))


@pytest.mark.funcional
def test_AUT05_cierre_de_sesion(driver):
    """Al cerrar sesión se elimina el token del navegador y se vuelve al login."""
    login_ui(driver, "medico")
    w = WebDriverWait(driver, ESPERA)
    w.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[aria-label='Menú de usuario']"))).click()
    w.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[aria-label='Cerrar sesión']"))).click()
    w.until(EC.url_contains("/login"))
    assert token_en_navegador(driver) is None
    # Nota: la revocación del token en el servidor se prueba en SEG-AUT-05 (API).


@pytest.mark.seguridad
def test_AUT06_registro_rechaza_contrasena_debil(driver):
    """La política del ERS exige 12 caracteres con complejidad; 'abc123' debe rechazarse."""
    usuario = unico("qa_debil")
    driver.get(f"{FRONT_URL}/registro")
    w = WebDriverWait(driver, ESPERA)
    w.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "[data-testid='input-registro-nombre-usuario']"))).send_keys(usuario)
    driver.find_element(By.CSS_SELECTOR, "[data-testid='input-registro-correo']").send_keys(f"{usuario}@test.cl")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='input-registro-password']").send_keys("abc123")
    driver.find_element(By.CSS_SELECTOR, "[data-testid='button-registro-crear-cuenta']").click()
    time.sleep(3)
    # Esperado (seguro): seguir en /registro con mensaje de error de política.
    assert "/registro" in driver.current_url, \
        "El sistema aceptó la contraseña débil 'abc123' (incumple política de 12 caracteres)"


@pytest.mark.no_funcional
def test_AUT07_examenes_responsivo_movil(driver):
    """En 375x667 la vista de exámenes no debe generar scroll horizontal de página."""
    login_ui(driver, "medico")
    # Chrome de escritorio no reduce la ventana bajo ~500 px: se emula el viewport móvil real.
    if hasattr(driver, "execute_cdp_cmd"):
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride",
                               {"width": 375, "height": 667, "deviceScaleFactor": 2, "mobile": True})
    else:  # Selenium Grid (Jenkins): Chrome headless sí admite 375 px
        driver.set_window_size(375, 667)
    driver.get(f"{FRONT_URL}/examenes")
    # el listado tiene un retardo de 5 s en la API: se espera a que termine de cargar
    WebDriverWait(driver, 30).until(
        lambda d: "Cargando" not in d.find_element(By.TAG_NAME, "body").text)
    time.sleep(1)
    ancho_pagina = driver.execute_script("return document.documentElement.scrollWidth;")
    ancho_ventana = driver.execute_script("return window.innerWidth;")
    assert ancho_pagina <= ancho_ventana + 1, \
        f"Desborde horizontal: página {ancho_pagina}px vs ventana {ancho_ventana}px"
