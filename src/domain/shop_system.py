import os
import random
from datetime import datetime
from src.infrastructure.path_manager import PathManager


class ShopSystem:
    DESCUENTO_TIENDA_DIARIA = 0.20

    @staticmethod
    def obtener_rotacion_diaria(csv_path=None):
        """Genera 3 cartas fijas para el día de hoy usando la fecha como semilla."""
        from src.infrastructure.loaders.card_loader import CardLoader

        csv_path = csv_path or PathManager.get_data_file_path("cards.csv")
        todas_las_cartas = CardLoader.load_units(csv_path)
        if not todas_las_cartas:
            return []

        # RNG aislado por rotación: evita contaminar gacha, recompensas o partidas
        fecha_hoy = datetime.now().strftime("%Y%m%d")
        rng = random.Random(int(fecha_hoy))

        # Seleccionamos 3 cartas al azar del pool total para el día de hoy
        # Usamos sample para que no se repitan entre sí en la misma vitrina
        cantidad_ofertas = min(3, len(todas_las_cartas))
        cartas_hoy = rng.sample(todas_las_cartas, cantidad_ofertas)

        # Precios base en esencias según rareza (con 20% de descuento diario)
        precios = {
            "Común": 40,
            "Especial": 100,
            "Épica": 400,
            "Excelencia": 1600
        }
        descuento = ShopSystem.DESCUENTO_TIENDA_DIARIA
        descuento_pct = int(round(descuento * 100))

        ofertas = []
        for carta in cartas_hoy:
            rareza = getattr(carta, 'rarity', 'Común')
            precio_original = precios.get(rareza, 40)
            precio_descuento = max(1, int(round(precio_original * (1.0 - descuento))))
            ofertas.append({
                "id": carta.id,
                "nombre": carta.name,
                "rareza": rareza,
                "coste_energia": carta.cost,
                "tipo": 'unit' if hasattr(carta, 'attack') else getattr(carta, 'card_type', 'unit'),
                "precio_esencia": precio_descuento,
                "precio_original": precio_original,
                "descuento_pct": descuento_pct
            })

        return ofertas

    @staticmethod
    def comprar_carta_tienda(card_id, precio_esencia, ruta_perfil=None):
        """Procesa la compra deduciendo la esencia artesanal y añadiendo la ID al inventario."""
        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        if not os.path.exists(ruta_perfil):
            return {"exito": False, "mensaje": "Perfil no encontrado"}

        try:
            perfil = PathManager.load_json(ruta_perfil)

            if perfil.get("craft_essence", 0) < precio_esencia:
                return {"exito": False, "mensaje": "Esencia insuficiente ✨"}

            # Verificar el tope técnico de 4 copias
            inventario = perfil.get("inventory", {})
            card_id_str = str(card_id)
            cantidad_actual = int(inventario.get(card_id_str, 0))

            if cantidad_actual >= 4:
                return {"exito": False, "mensaje": "¡Ya tienes el límite máximo de 4 copias de esta carta!"}

            # Aplicar transacción
            perfil["craft_essence"] -= precio_esencia
            inventario[card_id_str] = cantidad_actual + 1
            perfil["inventory"] = inventario

            if not PathManager.save_profile_atomic(ruta_perfil, perfil):
                return {"exito": False, "mensaje": "Error al procesar el archivo de guardado"}

            return {"exito": True, "nueva_esencia": perfil["craft_essence"]}

        except Exception as e:
            print(f"[!] Error en ShopSystem: {e}")
            return {"exito": False, "mensaje": "Error al procesar el archivo de guardado"}