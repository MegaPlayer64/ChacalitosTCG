import os
from src.infrastructure.path_manager import PathManager


class CraftSystem:
    COSTOS_FABRICACION = {
        "Común": 40,
        "Especial": 100,
        "Épica": 400,
        "Excelencia": 1600,
    }
    RAREZAS_NO_FABRICABLES = {"Ficha", "Evento"}

    @classmethod
    def obtener_costo_fabricacion(cls, rareza: str):
        if rareza in cls.RAREZAS_NO_FABRICABLES:
            return None
        return cls.COSTOS_FABRICACION.get(rareza, 40)

    @classmethod
    def fabricar_carta(cls, card_id, cantidad=1, ruta_perfil=None):
        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        from src.infrastructure.loaders.card_loader import CardLoader

        if not os.path.exists(ruta_perfil):
            return {"exito": False, "mensaje": "Perfil no encontrado"}

        try:
            cid_int = int(card_id)
            cantidad = int(cantidad)
            if cantidad <= 0:
                return {"exito": False, "mensaje": "Cantidad inválida"}

            carta_obj = CardLoader.get_card_stats_by_id(cid_int)
            if not carta_obj:
                return {"exito": False, "mensaje": f"Carta #{cid_int} no encontrada"}

            rareza = str(getattr(carta_obj, "rarity", "Común")).strip()
            tipo = str(getattr(carta_obj, "card_type", "unit")).strip()
            if rareza in cls.RAREZAS_NO_FABRICABLES or rareza.lower() == "ficha" or tipo.lower() == "ficha":
                return {
                    "exito": False,
                    "mensaje": f"No se pueden fabricar cartas de tipo/rareza '{rareza}'.",
                }

            costo_unitario = cls.obtener_costo_fabricacion(rareza)
            costo_total = costo_unitario * cantidad

            perfil = PathManager.load_json(ruta_perfil)

            perfil.setdefault("craft_essence", 0)
            inventario = dict(perfil.get("inventory", {}))
            cid_str = str(cid_int)
            cantidad_actual = int(inventario.get(cid_str, 0))

            if cantidad_actual >= 4:
                return {
                    "exito": False,
                    "mensaje": "¡Ya tienes el límite máximo de 4 copias de esta carta!",
                }

            if cantidad_actual + cantidad > 4:
                restantes = 4 - cantidad_actual
                return {
                    "exito": False,
                    "mensaje": f"Solo puedes fabricar {restantes} copia(s) más (máx. 4).",
                }

            if int(perfil.get("craft_essence", 0)) < costo_total:
                return {
                    "exito": False,
                    "mensaje": f"Esencia insuficiente (necesitas {costo_total} ✨).",
                }

            perfil["craft_essence"] = int(perfil.get("craft_essence", 0)) - costo_total
            currencies = perfil.setdefault("currencies", {})
            currencies["essence"] = perfil["craft_essence"]
            inventario[cid_str] = cantidad_actual + cantidad
            perfil["inventory"] = inventario

            if not PathManager.save_profile_atomic(ruta_perfil, perfil):
                return {"exito": False, "mensaje": "Error al guardar el perfil atómicamente."}

            return {
                "exito": True,
                "card_id": cid_int,
                "nombre": carta_obj.name,
                "costo_total": costo_total,
                "nueva_cantidad": inventario[cid_str],
                "nueva_esencia": perfil["craft_essence"],
                "mensaje": f"¡Fabricaste x{cantidad} {carta_obj.name} (-{costo_total} ✨)!",
            }
        except Exception as e:
            import traceback
            print(f"[!] ERROR EN CRAFTSYSTEM (fabricar): {type(e).__name__}: {e}")
            traceback.print_exc()
            return {"exito": False, "mensaje": f"Error al fabricar: {type(e).__name__}: {e}"}

    @staticmethod
    def reciclar_excesos(ruta_perfil=None):
        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        # Importación local para evitar dependencias cíclicas con Kivy
        from src.infrastructure.loaders.card_loader import CardLoader

        if not os.path.exists(ruta_perfil):
            print(f"[!] CraftSystem: No se encontró el perfil en {ruta_perfil}")
            return {"exito": False, "mensaje": "Perfil no encontrado"}

        try:
            perfil = PathManager.load_json(ruta_perfil)

            # Inicializar la clave de esencia si no existe
            if "craft_essence" not in perfil:
                perfil["craft_essence"] = 0

            # Forzar copia explícita del inventario para asegurar la mutación
            inventario = dict(perfil.get("inventory", {}))
            total_recicladas = 0
            esencia_ganada = 0

            valores_esencia = {
                "Común": 10,
                "Especial": 25,
                "Épica": 100,
                "Excelencia": 400
            }

            # Procesamos las cartas buscando excesos mayores al límite técnico de 4 copias
            for card_id_str, cantidad in list(inventario.items()):
                cantidad_int = int(cantidad)
                if cantidad_int > 4:
                    exceso = cantidad_int - 4
                    carta_obj = CardLoader.get_card_stats_by_id(int(card_id_str))

                    if carta_obj:
                        rareza = str(getattr(carta_obj, 'rarity', 'Común')).strip()
                        tipo = str(getattr(carta_obj, 'card_type', 'unit')).strip()
                        if rareza.lower() == "ficha" or tipo.lower() == "ficha":
                            inventario.pop(card_id_str, None)
                            continue
                        valor = valores_esencia.get(rareza, 10)

                        esencia_ganada += (exceso * valor)
                        total_recicladas += exceso
                        inventario[card_id_str] = 4  # Ajustamos al tope de copias permitidas

            if total_recicladas == 0:
                return {"exito": False, "mensaje": "No tienes cartas repetidas (más de 4 copias) para reciclar."}

            # ASIGNACIÓN DIRECTA Y ABSOLUTA AL DICCIONARIO PRINCIPAL
            perfil["craft_essence"] = int(perfil.get("craft_essence", 0)) + esencia_ganada
            currencies = perfil.setdefault("currencies", {})
            currencies["essence"] = perfil["craft_essence"]
            perfil["inventory"] = inventario

            # ESCRITURA ATÓMICA EN DISCO
            if not PathManager.save_profile_atomic(ruta_perfil, perfil):
                return {"exito": False, "mensaje": "Error al guardar el perfil atómicamente."}

            print(f"[+] CraftSystem: JSON guardado exitosamente. Esencia actual: {perfil['craft_essence']}")

            return {
                "exito": True,
                "cartas_rotas": total_recicladas,
                "esencia_obtenida": esencia_ganada,
                "total_esencia": perfil["craft_essence"]
            }

        except Exception as e:
            # Imprime directamente en la terminal de VS Code para capturar fallos de sintaxis o IO
            print(f"[!] ERROR CRÍTICO EN CRAFTSYSTEM: {e}")
            return {"exito": False, "mensaje": f"Error en el proceso: {e}"}