import os
from src.infrastructure.path_manager import PathManager


class DeckSystem:
    @staticmethod
    def guardar_mazo(nombre_mazo, lista_ids, ruta_perfil=None):
        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        if not os.path.exists(ruta_perfil):
            return False

        try:
            perfil = PathManager.load_json(ruta_perfil)

            # BLINDAJE: Si 'decks' no existe en el JSON, lo inicializamos como diccionario vacío
            if "decks" not in perfil:
                perfil["decks"] = {}

            # Guardamos las IDs como enteros limpios
            perfil["decks"][nombre_mazo] = [int(cid) for cid in lista_ids]

            return PathManager.save_profile_atomic(ruta_perfil, perfil)
        except Exception as e:
            print(f"[!] Error al guardar mazo: {e}")
            return False