from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path

capturas = Path('capturas_telas')
capturas.mkdir(exist_ok=True)

options = Options()
options.add_argument('--headless=new')
options.add_argument('--window-size=1280,900')
options.add_argument('--force-device-scale-factor=1')

driver = webdriver.Chrome(options=options)
try:
    driver.get('http://127.0.0.1:5000/login')
    campo_login = driver.find_element(By.NAME, 'login')
    campo_senha = driver.find_element(By.NAME, 'senha')
    campo_login.clear(); campo_login.send_keys('admin')
    campo_senha.clear(); campo_senha.send_keys('admin123')
    driver.find_element(By.CSS_SELECTOR, 'form button[type="submit"]').click()
    WebDriverWait(driver, 10).until(EC.url_contains('/dashboard'))

    driver.get('http://127.0.0.1:5000/ordem/nova')
    WebDriverWait(driver, 10).until(EC.url_contains('/ordem/nova'))
    driver.save_screenshot(str(capturas / 'Figura_09_Abertura_OS.png'))

    driver.get('http://127.0.0.1:5000/ordens')
    WebDriverWait(driver, 10).until(EC.url_contains('/ordens'))
    driver.save_screenshot(str(capturas / 'Figura_10_Consulta_OS.png'))

    driver.get('http://127.0.0.1:5000/relatorios')
    WebDriverWait(driver, 10).until(EC.url_contains('/relatorios'))
    driver.save_screenshot(str(capturas / 'Figura_11_Relatorios.png'))
finally:
    driver.quit()
