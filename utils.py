import json
import time
import config

def send_telegram_notifications(items):
    """
    Envía notificaciones a Telegram para una lista de ítems.
    Requiere que config.py tenga TELEGRAM_TOKEN y TELEGRAM_CHAT_ID.
    """
    try:
        import requests
        import config
    except ImportError:
        print("⚠️ 'requests' no instalado o problema importando config. Ejecuta: pip install requests")
        return

    # Validaciones básicas
    if not items:
        return

    if not getattr(config, "TELEGRAM_TOKEN", None) or "TU_TOKEN" in config.TELEGRAM_TOKEN:
        print("ℹ️ Token de Telegram no configurado correctamente en config.py.")
        return

    print(f"📨 Enviando {len(items)} notificación(es) a Telegram...")

    for item in items:
        # Si ya se envió, saltamos este anuncio
        if item.get("telegram_sent", False):
            continue
            
        # Extraemos datos con valores por defecto para evitar fallos
        title = item.get("title", "Sin título")
        price = item.get("price")
        price_str = f"{price}€" if price else "Sin precio"
        location = item.get("location", "Ubicación desconocida")
        url_link = item.get("url", "")
        km_est = item.get("estimated_km")
        km_str = f"{km_est} km" if km_est else "No detectados"
        image_url = item.get("image_url")
        images_list = item.get("images", [])
        
        # Si no hay lista "images" pero hay "image_url", lo metemos en lista
        if not images_list and image_url:
            images_list = [image_url]
            
        # Mensaje base (HTML)
        msg_text = (
            f"🚀 <b>¡Nuevo Anuncio!</b>\n\n"
            f"🏍 <b>{title}</b>\n"
            f"💰 {price_str}\n"
            f"📏 KM Estimados: {km_str}\n"
            f"📍 {location}\n\n"
            f"🔗 <a href='{url_link}'>Ver anuncio</a>"
        )
        
        try:
            if images_list and len(images_list) > 1:
                # -------------------------------------------------
                # Opción A: Enviar álbum de fotos (sendMediaGroup)
                # -------------------------------------------------
                # Telegram permite entre 2 y 10 fotos en un grupo
                subset = images_list[:10]
                
                media_group = []
                for idx, img_src in enumerate(subset):
                    media_item = {
                        "type": "photo",
                        "media": img_src
                    }
                    # El caption va SOLO en el primer elemento
                    if idx == 0:
                        media_item["caption"] = msg_text
                        media_item["parse_mode"] = "HTML"
                    
                    media_group.append(media_item)
                
                target_url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMediaGroup"
                payload = {
                    "chat_id": config.TELEGRAM_CHAT_ID,
                    "media": media_group
                }
                
                r = requests.post(target_url, json=payload, timeout=20)
                
            elif images_list and len(images_list) == 1:
                # -------------------------------------------------
                # Opción B: Enviar una sola foto (sendPhoto)
                # -------------------------------------------------
                target_url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendPhoto"
                payload = {
                    "chat_id": config.TELEGRAM_CHAT_ID,
                    "photo": images_list[0],
                    "caption": msg_text,
                    "parse_mode": "HTML"
                }
                r = requests.post(target_url, json=payload, timeout=10)
                
            else:
                # -------------------------------------------------
                # Opción C: Enviar solo texto (sendMessage)
                # -------------------------------------------------
                target_url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage"
                payload = {
                    "chat_id": config.TELEGRAM_CHAT_ID,
                    "text": msg_text,
                    "parse_mode": "HTML"
                }
                r = requests.post(target_url, json=payload, timeout=10)
            
            if r.status_code == 200:
                item["telegram_sent"] = True
                print(f"   ✅ Notificación enviada para: {title}")
            elif r.status_code == 429:
                # Caso de Too Many Requests
                try:
                    error_data = r.json()
                    retry_after = error_data.get("parameters", {}).get("retry_after", 30)
                    print(f"   ⚠️ Telegram API Rate Limit (429). Esperando {retry_after} segundos...")
                    time.sleep(retry_after)
                    # Reintentar una vez tras la espera? Por sencillez ahora solo esperamos,
                    # el siguiente ítem de la lista sufrirá el delay también.
                except:
                    print(f"   ⚠️ Error 429 de Telegram. Esperando 60s por defecto.")
                    time.sleep(45)
            else:
                print(f"   ❌ Fallo al enviar Telegram: {r.text} ({r.status_code})")
                
        except Exception as e:
            print(f"   ❌ Excepción al conectar con Telegram: {e}")
        
        # Delay de 1 segundo entre mensajes para evitar el 429
        time.sleep(1.0)

    # --- PERSISTENCIA ---
    # Al terminar, guardamos el estado en el archivo para que no se pierda nada
    try:
        if not getattr(config, "OUTPUT_FILE", None):
            return

        with open(config.OUTPUT_FILE, "r", encoding="utf-8") as f:
            full_data = json.load(f)
        
        # Mapeamos los estados enviados para actualizar el archivo completo
        status_map = {it["id"]: it.get("telegram_sent", False) for it in items if "id" in it}
        
        any_change = False
        for it in full_data:
            it_id = it.get("id")
            if it_id in status_map and it.get("telegram_sent") != status_map[it_id]:
                it["telegram_sent"] = status_map[it_id]
                any_change = True
        
        if any_change:
            with open(config.OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(full_data, f, ensure_ascii=False, indent=4)
            print(f"💾 Estado de Telegram persistido en {config.OUTPUT_FILE}")
            
    except Exception as e:
        print(f"⚠️ Error al intentar persistir el estado en el archivo: {e}")



def extract_and_check_km(description, title):
    """
    Busca patrones de kilómetros en la descripción o título.
    Retorna el valor numérico si lo encuentra, o None si no.
    Imprime aviso si es menor a config.MAX_KM.
    """
    import re
    import config
    
    if not description:
        description = ""
    if not title:
        title = ""
        
    text_to_search = (title + " " + description).lower()
    
    # Patrón: número (con posibles puntos/comas) seguido de "km", "kms", "kilometros"
    # Ejemplos: "20000km", "20.000 km", "20,000 kilometros", "35 k km"
    pattern = r"(\d+(?:[.,]\d+)?)\s*(?:k\s*)?(?:km|kms|kilómetros|kilometros)"
    
    matches = re.finditer(pattern, text_to_search)
    
    valid_kms = []
    
    for match in matches:
        num_str = match.group(1)
        # Limpiamos puntos y comas para convertir a int
        # Cuidado con decimales "1.5 km" (raro en coches/motos para venta total, suele ser miles).
        # Asumimos que si hay punto es miles, salvo que sea muy bajo.
        # Mejor estrategia simple: eliminar "." y "," y tratar como entero. 
        # Si alguien pone "15.500", al quitar punto queda 15500.
        clean_num_str = num_str.replace(".", "").replace(",", "")
        
        try:
            val = int(clean_num_str)
        
            # Utilizar umbral mínimo del config
            if val >= config.MIN_KM: 
                valid_kms.append(val)
                
        except ValueError:
            pass
            
    if valid_kms:
        # Cogemos el mayor valor encontrado
        max_km = max(valid_kms)

        return max_km
    return None
            
def process_and_save_data(driver, filename="wallapop_data.json", start_index=0, order_by=None, initial_ids=None):
    """
    Busca en el historial de peticiones de red, extrae productos y guarda en JSON.
    Si se proporciona initial_ids, los items NO presentes en ese set (nuevos de esta sesión)
    se colocarán al principio del archivo (antes de los initial_ids).
    """
    # Capturamos requests actuales
    all_requests = list(driver.requests)
    current_len = len(all_requests)
    
    if current_len <= start_index:
        return current_len, False

    print(f"📡 Analizando tráfico de red ({start_index} -> {current_len}) para {filename}...")
    stop_scrolling = False
    
    try:
        # 1. Cargar datos existentes
        try:
            with open(filename, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            existing_data = []

        # 2. Organizar datos (Session vs Previous)
        # Si initial_ids es None, tratamos todo como "Session" (comportamiento append normal)
        # Si initial_ids tiene datos, separamos lo antiguo de lo nuevo para prepender lo nuevo.
        
        session_items = []
        previous_items = []
        
        # Mapeo para acceso rápido y actualizaciones
        # Nota: iteramos la lista cargada para preservar su orden relativo inicial
        items_map = {}
        
        check_ids = initial_ids if initial_ids is not None else set()
        
        for item in existing_data:
            i_id = item["id"]
            items_map[i_id] = item
            if initial_ids is not None and i_id in check_ids:
                previous_items.append(item)
            else:
                session_items.append(item)
        
        initial_count = len(items_map)

        # 3. Recorrer peticiones nuevas
        requests_found = 0
        items_to_notify = []
        for i in range(start_index, current_len):
            request = all_requests[i]
            if (
                request.response
                and "api.wallapop.com/api/v3/search/section" in request.url
            ):
                requests_found += 1
                try:
                    body = request.response.body.decode("utf-8")
                    data = json.loads(body)
                    
                    section = data.get("data", {}).get("section", {})
                    for item in section.get("items", []):
                        item_id = item.get("id")
                        if item_id:
                            # Stop condition
                            if order_by == "newest" and initial_ids is not None and item_id in check_ids:
                                stop_scrolling = True
                            
                            # Extraer imágenes (medium) - Todas las disponibles
                            raw_images = item.get("images", [])
                            extracted_images = []
                            for img in raw_images:
                                m_url = img.get("urls", {}).get("medium")
                                if m_url:
                                    extracted_images.append(m_url)
                            
                            image_url = extracted_images[0] if extracted_images else None
                            
                            new_obj = {
                                "id": item_id,
                                "title": item.get("title"),
                                "description": item.get("description"),
                                "price": item.get("price", {}).get("amount"),
                                "location": item.get("location", {}).get("city"),
                                "url": f"https://es.wallapop.com/item/{item.get('web_slug')}",
                                "image_url": image_url,
                                "images": extracted_images,
                                "telegram_sent": False # Por defecto no enviado
                            }
                            
                            # Chequeo de KM si está activo
                            estimated_km = None
                            if config.COMP_KM:
                                estimated_km = extract_and_check_km(new_obj.get("description", ""), new_obj.get("title", ""))
                            
                            new_obj["estimated_km"] = estimated_km

                            # Evaluar si cumple requisitos para notificar
                            should_notify = True
                            if config.COMP_KM and estimated_km is not None:
                                if estimated_km > config.MAX_KM:
                                    should_notify = False
                                    print(f"   ⏩ Saltando notificación: {item_id} tiene demasiados KM ({estimated_km})")
                            
                            if item_id in items_map:
                                # Update existing
                                existing_item = items_map[item_id]
                                
                                # Comprobamos si ha habido cambios REALES (ignorando telegram_sent)
                                old_check = existing_item.copy()
                                old_check.pop("telegram_sent", None)
                                
                                new_check = new_obj.copy()
                                new_check.pop("telegram_sent", None)
                                
                                if old_check != new_check:
                                    print(f"   🔄 Item {item_id} modificado. Reseteando aviso.")
                                    existing_item.update(new_obj)
                                    existing_item["telegram_sent"] = False
                                    if should_notify:
                                        items_to_notify.append(existing_item)
                                else:
                                    pass
                            else:
                                # Insert new
                                items_map[item_id] = new_obj
                                session_items.append(new_obj)
                                if should_notify:
                                    items_to_notify.append(new_obj)
                                
                except Exception as e:
                    print(f"   ⚠️ Error leyendo un paquete de datos: {e}")

        # 3b. Enviar notificaciones de este lote
        if items_to_notify:
            # Filtramos los que tengan telegram_sent=True por si acaso antes de enviar
            to_send = [it for it in items_to_notify if not it.get("telegram_sent", False)]
            if to_send:
                send_telegram_notifications(to_send)

        # 4. Guardar mezcla de listas
        # Orden resultante: [Nuevos de esta sesión ordenados por aparición] + [Antiguos]
        full_list = session_items + previous_items
        
        if len(full_list) > initial_count or requests_found > 0:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(full_list, f, ensure_ascii=False, indent=4)
            
            new_items_count = len(full_list) - initial_count
            print(f"💾 Guardado. Total: {len(full_list)} (Nuevos añadidos: {new_items_count})")
            if stop_scrolling:
                print("   🛑 ID repetido detectado (mode=newest).")

    except Exception as e:
        print(f"❌ Error general en process_and_save_data: {e}")
        return current_len, False
    
    return current_len, stop_scrolling
