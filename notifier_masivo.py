import json
import config
from utils import send_telegram_notifications

def main():
    print(f"📂 Cargando datos de {config.OUTPUT_FILE}...")
    
    try:
        with open(config.OUTPUT_FILE, "r", encoding="utf-8") as f:
            items = json.load(f)
    except FileNotFoundError:
        print(f"❌ No se encontró el archivo {config.OUTPUT_FILE}")
        return
    except json.JSONDecodeError:
        print(f"❌ Error al leer el archivo JSON.")
        return

    # Filtrar según los parámetros del config (KM si está activo)
    pending_items = []
    for item in items:
        # Solo procesamos si no ha sido enviado
        if not item.get("telegram_sent", False):
            # Comprobar filtro de KM
            estimated_km = item.get("estimated_km")
            should_notify = True
            
            if config.COMP_KM and estimated_km is not None:
                if estimated_km > config.MAX_KM:
                    should_notify = False
            
            if should_notify:
                pending_items.append(item)

    if not pending_items:
        print("✅ No hay anuncios pendientes que cumplan con los requisitos.")
        return

    print(f"🚀 Iniciando envío masivo de {len(pending_items)} anuncios filtrados...")
    send_telegram_notifications(pending_items)
    print("🏁 Fin del proceso de envío masivo.")

if __name__ == "__main__":
    main()
