# Configuración del Scraper

# Archivo de salida por defecto
OUTPUT_FILE = "wallapop_data.json"

# Configuración de la URL
BASE_URL = "https://es.wallapop.com/search"

# Parámetros de búsqueda (Modificadores)
SEARCH_PARAMS = {
    "min_sale_price": "1500",    # Precio mínimo
    "max_sale_price": "3000",    # Precio máximo
    "keywords": "Kawasaki ER6N", # Términos de búsqueda
    "order_by": "newest"         # Orden (newest, price_low_to_high, etc)
}

# Configuración de Kilometros (Opcional)
COMP_KM = True       # Activar comprobación de KM en descripción
MAX_KM = 55000       # Límite para el aviso
MIN_KM = 5000        # Mínimo para considerar real (evitar "0 km" o errores)

# Configuración de Telegram
# Sustituye "TU_TOKEN_AQUI" por el token que te dio BotFather
TELEGRAM_TOKEN = "8072359971:AAH9UyDZtSaVT-ErypbYYFKIhYJg6fFWZ-I"
TELEGRAM_CHAT_ID = "5860599748"

def get_full_url():
    """Construye la URL completa con los parámetros."""
    from urllib.parse import urlencode
    query_string = urlencode(SEARCH_PARAMS)
    return f"{BASE_URL}?{query_string}"
