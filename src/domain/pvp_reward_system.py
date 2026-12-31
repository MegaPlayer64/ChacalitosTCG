"""
Sistema de Décimas y Tienda de Canjeo PvP para ChacalitosTCG.

Otorga Décimas al finalizar partidas PvP (online) — más por victoria que por derrota —
y permite canjearlas por un lote de monedas, tickets o la carta Excelencia
Bichots & Melsizis (Policías) [ID 185].
"""

import os
from src.infrastructure.path_manager import PathManager


DECIMAS_VICTORIA_RANKED = 30
DECIMAS_DERROTA_RANKED = 10
DECIMAS_VICTORIA_CASUAL = 20
DECIMAS_DERROTA_CASUAL = 8

EXCELENCIA_PVP_CARD_ID = 185
MAX_CARD_COPIES = 4

CATALOGO_CANJE_PVP = [
    {
        "item_id": "lote_monedas",
        "nombre": "Lote de Monedas (+250)",
        "descripcion": "Suma 250 monedas a tu perfil.",
        "costo_decimas": 50,
        "tipo": "coins",
        "cantidad": 250,
        "rareza": "Común",
    },
    {
        "item_id": "ticket_pvp",
        "nombre": "Ticket de Invocación (x1)",
        "descripcion": "Suma 1 ticket para el banner.",
        "costo_decimas": 80,
        "tipo": "tickets",
        "cantidad": 1,
        "rareza": "Especial",
    },
    {
        "item_id": "excelencia_185",
        "nombre": "Bichots & Melsizis (Policías)",
        "descripcion": "Carta Excelencia de fusión (ID 185). Máx. 4 copias.",
        "costo_decimas": 400,
        "tipo": "card",
        "card_id": EXCELENCIA_PVP_CARD_ID,
        "cantidad": 1,
        "rareza": "Excelencia",
    },
]


class PvPRewardSystem:
    @staticmethod
    def _sync_currencies(perfil: dict) -> dict:
        currencies = perfil.setdefault("currencies", {})
        decimas = int(perfil.get("decimas", currencies.get("decimas", 0)) or 0)
        coins = int(perfil.get("coins", currencies.get("coins", 0)) or 0)
        tickets = int(perfil.get("tickets", currencies.get("tickets", 0)) or 0)
        essence = int(perfil.get("craft_essence", currencies.get("essence", 0)) or 0)

        perfil["decimas"] = decimas
        perfil["coins"] = coins
        perfil["tickets"] = tickets
        perfil["craft_essence"] = essence
        currencies["decimas"] = decimas
        currencies["coins"] = coins
        currencies["tickets"] = tickets
        currencies["essence"] = essence
        return perfil

    @classmethod
    def obtener_decimas(cls, ruta_perfil=None) -> int:
        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        if not os.path.exists(ruta_perfil):
            return 0
        perfil = PathManager.load_json(ruta_perfil) or {}
        currencies = perfil.get("currencies") or {}
        return int(perfil.get("decimas", currencies.get("decimas", 0)) or 0)

    @classmethod
    def otorgar_decimas_partida(cls, won: bool, is_ranked: bool = True, ruta_perfil=None) -> dict:
        """Suma Décimas por una partida PvP (más por victoria y por Ranked)."""
        if is_ranked:
            ganadas = DECIMAS_VICTORIA_RANKED if won else DECIMAS_DERROTA_RANKED
        else:
            ganadas = DECIMAS_VICTORIA_CASUAL if won else DECIMAS_DERROTA_CASUAL

        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        perfil = PathManager.load_json(ruta_perfil) if os.path.exists(ruta_perfil) else {}
        cls._sync_currencies(perfil)

        perfil["decimas"] += ganadas
        perfil["currencies"]["decimas"] = perfil["decimas"]

        ok = PathManager.save_profile_atomic(ruta_perfil, perfil)
        return {
            "exito": bool(ok),
            "decimas_ganadas": ganadas,
            "decimas_totales": perfil["decimas"],
        }

    @classmethod
    def obtener_catalogo(cls) -> list[dict]:
        return [dict(item) for item in CATALOGO_CANJE_PVP]

    @classmethod
    def canjear_item_pvp(cls, item_id: str, ruta_perfil=None) -> dict:
        """Canjea un ítem de la tienda PvP descontando Décimas de forma atómica."""
        item = next((i for i in CATALOGO_CANJE_PVP if i["item_id"] == item_id), None)
        if not item:
            return {"exito": False, "mensaje": "Artículo de canje PvP no encontrado."}

        ruta_perfil = ruta_perfil or PathManager.get_user_profile_path()
        if not os.path.exists(ruta_perfil):
            return {"exito": False, "mensaje": "Perfil no encontrado."}

        perfil = PathManager.load_json(ruta_perfil) or {}
        cls._sync_currencies(perfil)

        costo = int(item["costo_decimas"])
        if perfil["decimas"] < costo:
            return {
                "exito": False,
                "mensaje": f"Décimas insuficientes (tienes {perfil['decimas']}, necesitas {costo}).",
            }

        tipo = item["tipo"]
        cantidad = int(item.get("cantidad", 1))

        if tipo == "card":
            cid_str = str(item["card_id"])
            inventario = perfil.setdefault("inventory", {})
            actuales = int(inventario.get(cid_str, 0) or 0)
            if actuales >= MAX_CARD_COPIES:
                return {
                    "exito": False,
                    "mensaje": f"¡Ya tienes el máximo de {MAX_CARD_COPIES} copias de {item['nombre']}!",
                }
            inventario[cid_str] = actuales + 1
            perfil["inventory"] = inventario
        elif tipo == "coins":
            perfil["coins"] += cantidad
            perfil["currencies"]["coins"] = perfil["coins"]
        elif tipo == "tickets":
            perfil["tickets"] += cantidad
            perfil["currencies"]["tickets"] = perfil["tickets"]

        perfil["decimas"] -= costo
        perfil["currencies"]["decimas"] = perfil["decimas"]

        if not PathManager.save_profile_atomic(ruta_perfil, perfil):
            return {"exito": False, "mensaje": "Error al guardar el perfil tras el canje."}

        return {
            "exito": True,
            "mensaje": f"¡Canjeado {item['nombre']}!",
            "decimas_restantes": perfil["decimas"],
            "item": dict(item),
        }
