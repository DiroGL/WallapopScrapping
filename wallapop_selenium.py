from seleniumwire import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import config # Importamos la configuración
from utils import process_and_save_data
import json
import os

# -------------------------
# Configuración selenium-wire
# -------------------------
options = {
    'disable_encoding': True  # necesario para leer JSON
}

# Inicializamos el driver
driver = webdriver.Chrome(seleniumwire_options=options)

# -------------------------
# INICIO DEL FLUJO
# -------------------------

# Construimos la URL usando la config
url = config.get_full_url()
output_file = config.OUTPUT_FILE

# Cargamos IDs iniciales para control de duplicados y orden
initial_ids = set()
if os.path.exists(output_file):
    try:
        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            initial_ids = {item["id"] for item in data}
    except:
        pass
print(f"ℹ️ {len(initial_ids)} items ya existentes en el archivo.")

driver.get(url)

# --- 1. PRIMERA RECOGIDA (Datos iniciales al cargar la web) ---

print("⏳ Esperando 5s para carga inicial...")
time.sleep(3) 
last_req_idx = 0
last_req_idx, stop_scrolling = process_and_save_data(driver, output_file, start_index=last_req_idx, order_by=config.SEARCH_PARAMS.get("order_by"), initial_ids=initial_ids)
if stop_scrolling:
    print("🛑 Duplicados encontrados al inicio. Finalizando.")
    driver.quit()
    exit()


# --- INTERACCIÓN CON EL DOM ---

# A. Cookies
try:
    print("🍪 Intentando cerrar cookies...")
    cookie_btn = WebDriverWait(driver, 5).until(
        EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler"))
    )
    cookie_btn.click()
    print("✅ Cookies aceptadas.")
    time.sleep(1) 
except:
    print("ℹ️ No salió banner de cookies o no se pudo clickear.")

# B. Botón "Cargar más"
try:
    print("⬇️ Bajando para asegurar visibilidad del botón...")
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(3)

    print("🔎 Buscando botón de 'Ver más productos'...")
    xpath_list = [
        "//div[contains(@class, 'walla-button')]",
        "//button[contains(@class, 'walla-button')]",
        "//walla-button",
        "//button[@id='btn-load-more']",
        "//button[contains(., 'Ver más productos')]",
        "//div[contains(text(), 'Ver más productos')]",
        "//button[contains(., 'Cargar más')]"
    ]
    
    load_more_button = None
    for xpath in xpath_list:
        try:
            elements = driver.find_elements(By.XPATH, xpath)
            if elements:
                # Cogemos el último visible
                for el in reversed(elements):
                    if el.is_displayed():
                        load_more_button = el
                        print(f"   -> Encontrado botón con selector: {xpath}")
                        break
            if load_more_button: break
        except: continue
            
    if load_more_button:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", load_more_button)
        time.sleep(1)
        try:
            load_more_button.click()
            print("✅ Botón clickeado (Click normal).")
        except:
            print("⚠️ Click normal falló, intentando JavaScript...")
            driver.execute_script("arguments[0].click();", load_more_button)
            print("✅ Botón clickeado (JS Force).")
    else:
        print("⚠️ No se encontró el botón, quizás no hace falta o ya cargó todo.")

except Exception as e:
    print(f"❌ Error buscando botón: {e}")

# C. Scroll Infinito
print("⬇️ Scroleando hasta encontrar 'Similares a tu búsqueda'...")
time.sleep(2)

found_text = False
scroll_attempts = 0
max_attempts = 1000 

while not found_text and scroll_attempts < max_attempts:
    try:
        element = driver.find_element(By.XPATH, "//*[contains(text(), 'Similares a tu búsqueda')]")
        if element.is_displayed():
            print("✅ Texto 'Similares a tu búsqueda' encontrado. Fin del scroll.")
            found_text = True
            driver.execute_script("arguments[0].scrollIntoView();", element)
        else:
            raise Exception("No visible")
    except:
        driver.execute_script("window.scrollBy(0, 500);")
        time.sleep(2.0) # Aumentamos tiempo de espera para asegurar carga
        # Chequeo de nuevos datos y parada
        if len(driver.requests) > last_req_idx:
            last_req_idx, stop_scrolling = process_and_save_data(
                driver, 
                output_file, 
                start_index=last_req_idx, 
                order_by=config.SEARCH_PARAMS.get("order_by"),
                initial_ids=initial_ids
            )
            if stop_scrolling:
                print("🛑 Fin del scroll detectado por duplicados.")
                break
        scroll_attempts += 1

if not found_text:
    print("⚠️ Se alcanzó el límite de scrolls sin encontrar el texto final.")
else:
    # Si encontramos "Similares a tu búsqueda", significa que los últimos items
    # cargados (aprox. 16) son sugerencias y no resultados reales de la búsqueda.
    # Los eliminamos de la lista guardada.
    print("🧹 Eliminando los últimos 16 items (sugerencias 'Similares a tu búsqueda')...")
    try:
        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Eliminar los últimos 16
        if len(data) > 16:
            data = data[:-16]
            
            # Guardamos de nuevo
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
            print(f"✅ Se han eliminado 16 items. Total actual: {len(data)}")
        else:
            print("ℹ️ No hay suficientes items para eliminar 16.")
    except Exception as e:
        print(f"❌ Error al intentar limpiar similares: {e}")


# --- 2. SEGUNDA RECOGIDA (Datos finales tras todo el scroll) ---
print("⏳ Esperando unos segundos extra para asegurar que carguen las últimas peticiones...")
time.sleep(5)
process_and_save_data(driver, output_file, start_index=last_req_idx, order_by=config.SEARCH_PARAMS.get("order_by"), initial_ids=initial_ids)

print("🏁 Proceso finalizado. Cerrando navegador.")
driver.quit()
