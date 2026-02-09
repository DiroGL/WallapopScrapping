# 🏍️ Wallapop Scraper con notificaciones en Telegram

Este proyecto es una herramienta automatizada para monitorizar búsquedas en **Wallapop** (específicamente configurado para motos por defecto, pero adaptable) y recibir notificaciones instantáneas en **Telegram** con los nuevos anuncios.

## 🚀 Funcionalidades

- **Scraping Inteligente**: Utiliza `selenium-wire` para interceptar el tráfico de la API de Wallapop, obteniendo datos limpios (JSON) en lugar de parsear HTML propenso a errores.
- **Detección de Kilometraje**: Analiza e interpreta descripciones y títulos para extraer el kilometraje real del vehículo y filtrar "ruido" o anuncios con muchos km.
- **Notificaciones en Telegram**:
  - Envío de título, precio, ubicación y enlace.
  - **Álbumes de fotos**: Envía hasta 10 fotos del producto agrupadas.
  - Gestión de límites de tasa (Rate Limiting) de la API de Telegram.
- **Filtrado Avanzado**: Configura rango de precios (mín/máx) y límite de kilómetros.
- **Persistencia**: Guarda el historial de anuncios en `wallapop_data.json` para evitar duplicados y reenvíos.

## 📋 Requisitos

- **Python 3.8+**
- **Google Chrome** instalado (el navegador que controla Selenium).

### Librerías Python

Es recomendable utilizar un **entorno virtual** para no afectar a tu instalación global de Python.

1.  **Crear el entorno virtual** (solo la primera vez):
    ```bash
    python -m venv venv
    ```

2.  **Activar el entorno virtual** (en Windows):
    ```bash
    venv\Scripts\activate
    ```

3.  **Instalar dependencias**:
    ```bash
    pip install -r requirements.txt
    ```

> **Nota**: `selenium-wire` instalará automáticamente sus dependencias, incluyendo `selenium`.

## ⚙️ Configuración (`config.py`)

Antes de ejecutar, edita el archivo `config.py` con tus preferencias:

1.  **Búsqueda**:
    ```python
    SEARCH_PARAMS = {
        "min_sale_price": "1500",    # Precio mínimo
        "max_sale_price": "3000",    # Precio máximo
        "keywords": "Kawasaki ER6N", # Lo que quieres buscar
        "order_by": "newest"         # Orden
    }
    ```

2.  **Filtros de Kilómetros**:
    ```python
    COMP_KM = True       # Activar filtro inteligente de KM
    MAX_KM = 55000       # Ignorar anuncios con más de estos KM
    ```

3.  **Telegram**:
    Necesitas crear un bot con @BotFather en Telegram para obtener el `TOKEN` y averiguar tu `CHAT_ID`.
    ```python
    TELEGRAM_TOKEN = "TU_TOKEN_AQUI"
    TELEGRAM_CHAT_ID = "TU_CHAT_ID_AQUI"
    ```

## ▶️ Uso

### 1. Ejecutar el Scraper
Este es el script principal. Abre el navegador, busca resultados, guarda los nuevos y envía notificaciones automáticamente.

```bash
python wallapop_selenium.py
```

- El navegador se abrirá automáticamente.
- Aceptará cookies y hará scroll para cargar resultados.
- Si detecta items nuevos que cumplen tus filtros, te los enviará a Telegram.

### 2. Notificador Masivo (Opcional)
Si tienes anuncios guardados en `wallapop_data.json` que por alguna razón no se enviaron (o si quieres reenviarlos tras cambiar filtros), usa:

```bash
python notifier_masivo.py
```

## 📂 Estructura del Proyecto

- `config.py`: Archivo de configuración central.
- `wallapop_selenium.py`: Script principal de extracción de datos.
- `notifier_masivo.py`: Script auxiliar para enviar notificaciones pendientes.
- `utils.py`: Lógica compartida (procesamiento de datos, envío a Telegram, extracción de KM).
- `wallapop_data.json`: Base de datos local (creada automáticamente).

## ⚠️ Advertencia de uso

Este software es para fines educativos y de uso personal. El scraping automatizado puede ir en contra de los Términos de Servicio de Wallapop. Úsalo bajo tu propia responsabilidad y sé respetuoso con la frecuencia de las peticiones para no saturar sus servidores.
