"""
Gestor central del Modo Tutorial (TutorialManager) y Director de Diálogos de Combate.

Administra:
- Carga de lecciones e interludio desde src/data/tutorial/tutorial_stages.json.
- Persistencia idempotente en user_profile.json:
  * tutorial_completed_steps
  * tutorial_claimed_rewards
- Entrega de recompensas únicas (monedas, tickets, esencia, cartas y sobre clásico gratis 1-59).
- Evaluación de disparadores no bloqueantes durante los combates y pantallas de metajuego.
"""

import json
import os
from src.infrastructure.path_manager import PathManager


LESSON_IDS = ["lesson_1", "lesson_2", "lesson_3", "lesson_4"]


class TutorialManager:
    _cached_data = None

    @classmethod
    def get_stages_file_path(cls) -> str:
        rel = os.path.join("src", "data", "tutorial", "tutorial_stages.json")
        asset_path = PathManager.get_asset_path(rel)
        if os.path.exists(asset_path):
            return asset_path
        return PathManager.get_data_file_path("tutorial_stages.json")

    @classmethod
    def load_tutorial_data(cls, force_reload: bool = False) -> dict:
        if cls._cached_data is not None and not force_reload:
            return cls._cached_data
        path = cls.get_stages_file_path()
        data = PathManager.load_json(path)
        if not isinstance(data, dict):
            data = {"lessons": [], "interlude": {}}
        cls._cached_data = data
        return data

    @classmethod
    def get_lessons(cls) -> list:
        return list(cls.load_tutorial_data().get("lessons", []))

    @classmethod
    def get_lesson_by_id(cls, lesson_id: str) -> dict | None:
        for lesson in cls.get_lessons():
            if lesson.get("id") == lesson_id:
                return lesson
        return None

    @classmethod
    def get_lesson_by_index(cls, index: int) -> dict | None:
        lessons = cls.get_lessons()
        if 0 <= index < len(lessons):
            return lessons[index]
        return None

    @classmethod
    def get_interlude_config(cls) -> dict:
        return dict(cls.load_tutorial_data().get("interlude", {}))

    @classmethod
    def load_profile(cls, profile_path: str = None) -> tuple[dict, str]:
        path = profile_path or PathManager.get_user_profile_path()
        if not os.path.exists(path):
            PathManager.get_user_profile_path()
        data = PathManager.load_json(path)
        if not isinstance(data, dict):
            data = {}
        data.setdefault("tutorial_completed_steps", [])
        data.setdefault("tutorial_claimed_rewards", [])
        data.setdefault("coins", 0)
        data.setdefault("craft_essence", 0)
        data.setdefault("tickets", 0)
        data.setdefault("inventory", {})
        data.setdefault("decks", {})
        return data, path

    @classmethod
    def save_profile(cls, data: dict, profile_path: str) -> bool:
        currencies = data.setdefault("currencies", {})
        currencies["coins"] = data.get("coins", 0)
        currencies["essence"] = data.get("craft_essence", 0)
        currencies["tickets"] = data.get("tickets", 0)
        return PathManager.save_json(profile_path, data)

    @classmethod
    def get_completed_steps(cls, profile_path: str = None) -> list:
        perfil, _ = cls.load_profile(profile_path)
        return list(perfil.get("tutorial_completed_steps", []))

    @classmethod
    def get_claimed_rewards(cls, profile_path: str = None) -> list:
        perfil, _ = cls.load_profile(profile_path)
        return list(perfil.get("tutorial_claimed_rewards", []))

    @classmethod
    def is_step_completed(cls, step_id: str, profile_path: str = None) -> bool:
        return step_id in cls.get_completed_steps(profile_path)

    @classmethod
    def mark_step_completed(cls, step_id: str, profile_path: str = None) -> bool:
        perfil, path = cls.load_profile(profile_path)
        steps = perfil.setdefault("tutorial_completed_steps", [])
        if step_id not in steps:
            steps.append(step_id)
            return cls.save_profile(perfil, path)
        return True

    @classmethod
    def get_completed_lessons_count(cls, profile_path: str = None) -> int:
        completed = set(cls.get_completed_steps(profile_path))
        return sum(1 for lid in LESSON_IDS if lid in completed)

    @classmethod
    def is_lesson_unlocked(cls, index: int, profile_path: str = None) -> bool:
        if index <= 0:
            return True
        completed = set(cls.get_completed_steps(profile_path))
        prev_id = LESSON_IDS[index - 1]
        if prev_id not in completed:
            return False
        return True

    @classmethod
    def is_interlude_pending(cls, profile_path: str = None) -> bool:
        completed = set(cls.get_completed_steps(profile_path))
        return (
            "lesson_3" in completed
            and "lesson_4" not in completed
            and "interlude_deckbuilder" not in completed
        )

    @classmethod
    def is_free_classic_pack_available(cls, profile_path: str = None) -> bool:
        perfil, _ = cls.load_profile(profile_path)
        completed = set(perfil.get("tutorial_completed_steps", []))
        claimed = set(perfil.get("tutorial_claimed_rewards", []))
        return "lesson_3" in completed and "interlude_free_pack" not in claimed

    @classmethod
    def get_interlude_stage(cls, profile_path: str = None) -> str:
        """
        Retorna la etapa actual del interludio post-Lección 3:
        - 'none': aún no desbloqueado o ya completado
        - 'shop': toca abrir el sobre gratuito 1-59 en Tienda/Banners
        - 'collection': ya abrió el sobre y recibió 400 Esencia; toca ir a Colección / fabricar
        - 'deckbuilder': visitó Colección o cerró Colección; toca ver reglas del Deckbuilder
        """
        perfil, _ = cls.load_profile(profile_path)
        completed = set(perfil.get("tutorial_completed_steps", []))
        claimed = set(perfil.get("tutorial_claimed_rewards", []))

        if "lesson_3" not in completed:
            return "none"
        if "interlude_deckbuilder" in completed or "lesson_4" in completed:
            return "none"
        if "interlude_free_pack" not in claimed:
            return "shop"
        if "interlude_collection" not in completed:
            return "collection"
        return "deckbuilder"

    @classmethod
    def claim_lesson_reward(cls, lesson_id: str, profile_path: str = None) -> dict:
        """
        Marca la lección como completada y entrega su recompensa una sola vez.
        """
        lesson = cls.get_lesson_by_id(lesson_id)
        if not lesson:
            return {"success": False, "already_claimed": False, "reward": {}}

        perfil, path = cls.load_profile(profile_path)
        steps = perfil.setdefault("tutorial_completed_steps", [])
        if lesson_id not in steps:
            steps.append(lesson_id)

        claimed = perfil.setdefault("tutorial_claimed_rewards", [])
        already_claimed = lesson_id in claimed
        reward = dict(lesson.get("reward", {}))

        granted = {"coins": 0, "tickets": 0, "essence": 0, "cards": []}
        if not already_claimed:
            coins = int(reward.get("coins", 0))
            tickets = int(reward.get("tickets", 0))
            essence = int(reward.get("essence", 0))
            cards = list(reward.get("cards", []))

            perfil["coins"] = int(perfil.get("coins", 0)) + coins
            perfil["tickets"] = int(perfil.get("tickets", 0)) + tickets
            perfil["craft_essence"] = int(perfil.get("craft_essence", 0)) + essence

            inv = perfil.setdefault("inventory", {})
            for cid in cards:
                cid_str = str(int(cid))
                inv[cid_str] = int(inv.get(cid_str, 0)) + 1

            claimed.append(lesson_id)
            granted = {"coins": coins, "tickets": tickets, "essence": essence, "cards": cards}

        cls.save_profile(perfil, path)
        return {
            "success": True,
            "already_claimed": already_claimed,
            "reward": granted,
        }

    @classmethod
    def grant_interlude_essence(cls, amount: int = 400, profile_path: str = None) -> dict:
        """
        Entrega una única vez los 400 de Esencia del interludio (exacto para 4x #56 Margarita Vintage).
        """
        perfil, path = cls.load_profile(profile_path)
        claimed = perfil.setdefault("tutorial_claimed_rewards", [])
        steps = perfil.setdefault("tutorial_completed_steps", [])
        if "interlude_shop" not in steps:
            steps.append("interlude_shop")

        already_claimed = "interlude_essence_400" in claimed
        granted_amount = 0
        if not already_claimed:
            perfil["craft_essence"] = int(perfil.get("craft_essence", 0)) + int(amount)
            claimed.append("interlude_essence_400")
            granted_amount = int(amount)

        cls.save_profile(perfil, path)
        return {
            "already_claimed": already_claimed,
            "essence_granted": granted_amount,
            "total_essence": int(perfil.get("craft_essence", 0)),
        }

    @classmethod
    def build_game_settings_for_lesson(cls, lesson_or_id, profile_path: str = None) -> dict | None:
        lesson = (
            cls.get_lesson_by_id(lesson_or_id)
            if isinstance(lesson_or_id, str)
            else lesson_or_id
        )
        if not lesson:
            return None

        p1_deck = lesson.get("player_deck", "starter")
        p1_origin = "perfil" if isinstance(p1_deck, str) and not p1_deck.endswith(".json") else "archivo"
        ai_deck = lesson.get("ai_deck", [])
        ai_origin = "archivo" if isinstance(ai_deck, str) else "inline"

        return {
            "mode": "tutorial",
            "lesson_id": lesson["id"],
            "lesson_index": int(lesson.get("index", 0)),
            "lesson_title": lesson.get("title", "Tutorial"),
            "base_hp": int(lesson.get("base_hp", 20)),
            "opening_hand": list(lesson.get("opening_hand", [])) if lesson.get("opening_hand") else None,
            "starting_energy": lesson.get("starting_energy"),
            "initial_board": list(lesson.get("initial_board", [])) if lesson.get("initial_board") else None,
            "first_player_id": 0,
            "stage_data": {
                "lesson_id": lesson["id"],
                "ai_type": lesson.get("ai_type", "IA Tutorial"),
                "ai_deck": ai_deck,
                "ai_deck_origin": ai_origin,
                "reward": lesson.get("reward", {}),
            },
            "p1": {
                "tipo": "Humano",
                "mazo": p1_deck,
                "origen": p1_origin,
                "deck_label": "Mazo Starter (40 cartas)" if p1_deck == "starter" else lesson.get("title", "Mazo Práctica"),
            },
            "p2": {
                "tipo": lesson.get("ai_type", "IA Tutorial"),
                "mazo": ai_deck,
                "origen": ai_origin,
                "deck_label": "Anuario de 4° Medio" if isinstance(ai_deck, str) and "anuario" in ai_deck else "Mazo Práctica IA",
            },
        }


class TutorialBattleDirector:
    """
    Evalúa la secuencia de diálogos de una lección en combate sin acoplar lógica de UI.
    Mantiene cola ordenada y evita disparos duplicados o bloqueos (soft-lock) mediante fallback_turn.
    """

    def __init__(self, lesson_data: dict):
        self.lesson_data = lesson_data or {}
        self.steps = list(self.lesson_data.get("dialogues", []))
        self.triggered_ids: set[str] = set()
        self.closed_ids: set[str] = set()

    def handle_event(self, event_name: str, game_state=None, **kwargs) -> list[dict]:
        """
        Retorna la lista de nodos de diálogo nuevos que deben encolarse para mostrarse.
        Soporta:
          on_match_start
          on_dialog_closed (step_id)
          on_turn_start (turn, side, game_state)
          on_unit_summoned (card_id, side)
          on_unit_moved (card_id, side)
          on_attack_declared (target_type, side)
          on_ally_damaged (card_id)
          on_spell_played (card_id, side)
          on_building_played (card_id, side)
          on_active_ability_used (card_id, side)
          on_evolution (card_id, side)
          on_fusion (card_id, side)
          on_match_end (result)
        """
        if event_name == "on_dialog_closed":
            closed_step = kwargs.get("step_id")
            if closed_step:
                self.closed_ids.add(closed_step)

        matched = []
        for step in self.steps:
            sid = step.get("step_id")
            if not sid or sid in self.triggered_ids:
                continue

            if self._matches_step(step, event_name, game_state, **kwargs):
                self.triggered_ids.add(sid)
                matched.append(step)

        return matched

    def _matches_step(self, step: dict, event_name: str, game_state, **kwargs) -> bool:
        trigger = step.get("trigger")

        # 1. Coincidencia directa con el disparador principal
        if trigger == event_name:
            if event_name == "on_dialog_closed":
                return kwargs.get("step_id") == step.get("after_step")

            if event_name == "on_turn_start":
                req_turn = step.get("turn")
                req_side = step.get("side")
                if req_turn is not None and kwargs.get("turn") != req_turn:
                    return False
                if req_side is not None and kwargs.get("side") != req_side:
                    return False
                return True

            if event_name == "on_match_end":
                req_res = step.get("result")
                return req_res is None or kwargs.get("result") == req_res

            if event_name == "on_attack_declared":
                if kwargs.get("side", "player") != "player":
                    return False
                req_target_type = step.get("target_type")
                return req_target_type is None or kwargs.get("target_type") == req_target_type

            if event_name in (
                "on_unit_summoned",
                "on_unit_moved",
                "on_spell_played",
                "on_building_played",
                "on_active_ability_used",
                "on_evolution",
                "on_fusion",
            ):
                if kwargs.get("side", "player") != "player":
                    return False
                cid = kwargs.get("card_id")
                if step.get("card_id") is not None and cid != int(step["card_id"]):
                    return False
                if step.get("card_ids") and cid not in [int(x) for x in step["card_ids"]]:
                    return False
                return True

            if event_name == "on_ally_damaged":
                cid = kwargs.get("card_id")
                if step.get("card_id") is not None and cid != int(step["card_id"]):
                    return False
                return True

            return True

        # 2. Disparador de respaldo (fallback_turn) para evitar soft-locks
        fallback = step.get("fallback_turn")
        if event_name == "on_turn_start" and fallback:
            if isinstance(fallback, int):
                fb_turn, fb_side, req_injured = fallback, "player", None
            else:
                fb_turn = fallback.get("turn")
                fb_side = fallback.get("side", "player")
                req_injured = fallback.get("require_injured_card_id")

            turn_now = kwargs.get("turn", 1)
            side_now = kwargs.get("side", "player")
            if side_now != fb_side or fb_turn is None or turn_now < fb_turn:
                return False

            if req_injured is not None and game_state is not None:
                injured_found = False
                for u in game_state.board.get_all_units(0):
                    if int(getattr(u, "id", -1)) == int(req_injured) and u.health < u.max_health:
                        injured_found = True
                        break
                if injured_found:
                    return True
                # Si exige que esté herida pero ya pasaron turnos posteriores, permitir continuar igual si force_if_untriggered
                if not fallback.get("force_if_untriggered", False) or turn_now <= fb_turn:
                    return False
                return True

            return True

        return False
