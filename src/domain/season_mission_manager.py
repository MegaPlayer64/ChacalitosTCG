"""
Gestor de Misiones Semanales de Temporada del Pase de Batalla (SeasonMissionManager).

Genera automáticamente 4 semanas de misiones ligadas directamente al personaje de evento,
sus tags sociales reales (principal y secundario) y la temática de la temporada activa:
- Semana 1: Tag social principal del personaje de evento (ej. Octubre -> Jackpots).
- Semana 2: Tag social secundario (ej. Octubre -> Mish-Neo).
- Semana 3: Temática de temporada (ej. Octubre -> Temporada de Noche de Brujas / Halloween).
- Semana 4: El propio personaje de evento y recta final de temporada.
"""

from datetime import datetime
from src.domain.battle_pass_manager import BattlePassManager
from src.infrastructure.path_manager import PathManager


# Metadatos respaldados directamente en src/data/cards.csv por si CardLoader no está cargado aún
_SEASON_FALLBACK_META = {
    "136": {"name": "Crisby (Caballo)", "groups": ["Mish-Neo", "Nuevo"], "theme": "Juegos Tradicionales"},
    "137": {"name": "Prueba del Libro Complementario", "groups": ["Literatura"], "theme": "Día del Libro"},
    "123": {"name": "Escuadrón Conejo", "groups": ["PlaceHolder"], "theme": "Pascua de Resurrección"},
    "102": {"name": "Ricardo (Wonka)", "groups": ["Derma-patch"], "theme": "Día del Libro"},
    "124": {"name": "Chino (Armadura de Parkas)", "groups": ["Cabezal de Tren", "Futboleros"], "theme": "Invierno"},
    "116": {"name": "Ariana (Rapera)", "groups": ["Tralaleros", "Músico", "Artista"], "theme": "Alianzas IV (2026)"},
    "85": {"name": "Nico (Cóndor)", "groups": ["Mish-OG", "Deportistas"], "theme": "La Tirana"},
    "90": {"name": "Dante (Slasher)", "groups": ["Jackpots", "Mish-Neo", "Artista", "Músico", "Tecnológico"], "theme": "Halloween 2025"},
    "93": {"name": "Naty (Gallinita Ciega)", "groups": ["3_NAI", "Danza"], "theme": "Juegos Tradicionales"},
    "96": {"name": "Iara (Metralleta de Agua)", "groups": ["Tralaleros", "Músico", "Tecnológico"], "theme": "Dinosaurios"},
}


class SeasonMissionManager:
    @classmethod
    def _normalize_tags(cls, tags) -> list[str]:
        if not tags:
            return []
        if isinstance(tags, str):
            return [t.strip() for t in tags.replace("\n", ",").split(",") if t.strip() and t.strip() != "-"]
        if isinstance(tags, (list, tuple, set)):
            return [str(t).strip() for t in tags if str(t).strip() and str(t).strip() != "-"]
        return []

    @classmethod
    def _tag_matches(cls, target_tag: str, entity_tags) -> bool:
        if not target_tag or str(target_tag).strip().lower() in ("todos", "any", "all", "*", ""):
            return True
        target = str(target_tag).strip().lower()
        norm = [t.lower() for t in cls._normalize_tags(entity_tags)]
        for t in norm:
            if target == t:
                return True
            if target == "mish" and ("mish" in t or t.startswith("mish-")):
                return True
            if target in t or t in target:
                return True
        return False

    @classmethod
    def _get_featured_meta(cls, season_config: dict) -> dict:
        card_id = str(season_config.get("featured_card_id", "")).strip()
        fallback = _SEASON_FALLBACK_META.get(card_id, {})

        name = fallback.get("name", f"Carta #{card_id}" if card_id else "Carta de Evento")
        groups = list(fallback.get("groups", []))
        theme = fallback.get("theme", season_config.get("season_name", "Temporada"))

        if card_id:
            try:
                from src.infrastructure.loaders.card_loader import CardLoader
                card_obj = CardLoader.get_card_stats_by_id(int(card_id))
                if card_obj is not None:
                    name = getattr(card_obj, "name", name) or name
                    raw_groups = getattr(card_obj, "groups", None)
                    parsed_groups = cls._normalize_tags(raw_groups)
                    if parsed_groups:
                        groups = parsed_groups
                    raw_theme = getattr(card_obj, "theme", None) or getattr(card_obj, "tematica", None)
                    if raw_theme:
                        theme = str(raw_theme).strip()
            except Exception:
                pass

        primary_tag = groups[0] if len(groups) >= 1 else "todos"
        secondary_tag = groups[1] if len(groups) >= 2 else primary_tag
        return {
            "featured_card_id": card_id,
            "featured_name": name,
            "groups": groups,
            "primary_tag": primary_tag,
            "secondary_tag": secondary_tag,
            "theme": theme,
        }

    @classmethod
    def get_current_week(cls) -> int:
        """Retorna la semana desbloqueada (1..4) según el día del mes actual."""
        day = datetime.now().day
        if day <= 7:
            return 1
        if day <= 14:
            return 2
        if day <= 21:
            return 3
        return 4

    @classmethod
    def _build_weekly_missions(cls, season_key: str, season_name: str, meta: dict) -> list[dict]:
        p_tag = meta["primary_tag"]
        s_tag = meta["secondary_tag"]
        f_name = meta["featured_name"]
        theme = meta["theme"]

        p_label = p_tag if p_tag != "todos" else "cualquier grupo"
        s_label = s_tag if s_tag != "todos" else "cualquier grupo"
        has_distinct_secondary = (s_tag.lower() != p_tag.lower())

        missions = [
            # --- SEMANA 1: Tag social principal ---
            {
                "id": f"{season_key}_w1_dmg",
                "week": 1,
                "focus": f"Tag Principal: {p_label}",
                "description": f"Inflige 35 de daño con unidades {p_label}",
                "type": "deal_damage",
                "target_tag": p_tag,
                "required_amount": 35,
                "reward_exp": 90,
                "reward_coins": 120,
                "reward_essence": 20,
            },
            {
                "id": f"{season_key}_w1_kill",
                "week": 1,
                "focus": f"Tag Principal: {p_label}",
                "description": f"Elimina 3 unidades rivales con {p_label}",
                "type": "kill_unit_with_tag",
                "target_tag": p_tag,
                "required_amount": 3,
                "reward_exp": 110,
                "reward_coins": 150,
                "reward_essence": 25,
            },
            {
                "id": f"{season_key}_w1_match",
                "week": 1,
                "focus": f"Tag Principal: {p_label}",
                "description": f"Juega 2 partidas en la {season_name}",
                "type": "play_match",
                "target_tag": "todos",
                "required_amount": 2,
                "reward_exp": 80,
                "reward_coins": 100,
                "reward_essence": 15,
            },
            # --- SEMANA 2: Tag social secundario ---
            {
                "id": f"{season_key}_w2_dmg",
                "week": 2,
                "focus": (f"Tag Secundario: {s_label}" if has_distinct_secondary else f"Maestría {p_label}"),
                "description": (
                    f"Inflige 45 de daño con unidades {s_label}"
                    if has_distinct_secondary
                    else f"Inflige 50 de daño con unidades {p_label}"
                ),
                "type": "deal_damage",
                "target_tag": s_tag,
                "required_amount": 45 if has_distinct_secondary else 50,
                "reward_exp": 100,
                "reward_coins": 140,
                "reward_essence": 25,
            },
            {
                "id": f"{season_key}_w2_heal",
                "week": 2,
                "focus": (f"Tag Secundario: {s_label}" if has_distinct_secondary else f"Soporte {p_label}"),
                "description": f"Restaura 18 PV en combate ({s_label} o aliados)",
                "type": "heal_hp",
                "target_tag": "todos",
                "required_amount": 18,
                "reward_exp": 95,
                "reward_coins": 130,
                "reward_essence": 25,
            },
            {
                "id": f"{season_key}_w2_win",
                "week": 2,
                "focus": f"Dominio: {s_label}",
                "description": f"Gana 2 partidas durante la semana de {s_label}",
                "type": "win_match",
                "target_tag": "todos",
                "required_amount": 2,
                "reward_exp": 130,
                "reward_coins": 180,
                "reward_essence": 30,
            },
            # --- SEMANA 3: Temática de temporada ---
            {
                "id": f"{season_key}_w3_dmg",
                "week": 3,
                "focus": f"Temática: {theme}",
                "description": f"Inflige 65 de daño total en batallas de {theme}",
                "type": "deal_damage",
                "target_tag": "todos",
                "required_amount": 65,
                "reward_exp": 120,
                "reward_coins": 160,
                "reward_essence": 30,
            },
            {
                "id": f"{season_key}_w3_kill",
                "week": 3,
                "focus": f"Temática: {theme}",
                "description": f"Derrota 5 unidades rivales en la {season_name}",
                "type": "kill_unit_with_tag",
                "target_tag": "todos",
                "required_amount": 5,
                "reward_exp": 130,
                "reward_coins": 180,
                "reward_essence": 35,
            },
            {
                "id": f"{season_key}_w3_play",
                "week": 3,
                "focus": f"Temática: {theme}",
                "description": f"Completa 3 partidas temáticas ({theme})",
                "type": "play_match",
                "target_tag": "todos",
                "required_amount": 3,
                "reward_exp": 110,
                "reward_coins": 150,
                "reward_essence": 25,
            },
            # --- SEMANA 4: Personaje de evento y cierre ---
            {
                "id": f"{season_key}_w4_dmg",
                "week": 4,
                "focus": f"Evento: {f_name}",
                "description": f"Inflige 55 de daño con {f_name} o aliados {p_label}",
                "type": "deal_damage",
                "target_tag": p_tag,
                "required_amount": 55,
                "reward_exp": 150,
                "reward_coins": 220,
                "reward_essence": 40,
            },
            {
                "id": f"{season_key}_w4_kill",
                "week": 4,
                "focus": f"Evento: {f_name}",
                "description": f"Elimina 6 enemigos en honor a {f_name}",
                "type": "kill_unit_with_tag",
                "target_tag": "todos",
                "required_amount": 6,
                "reward_exp": 160,
                "reward_coins": 240,
                "reward_essence": 45,
            },
            {
                "id": f"{season_key}_w4_win",
                "week": 4,
                "focus": f"Cierre: {f_name}",
                "description": f"Gana 3 partidas en el cierre de {season_name}",
                "type": "win_match",
                "target_tag": "todos",
                "required_amount": 3,
                "reward_exp": 180,
                "reward_coins": 280,
                "reward_essence": 50,
            },
        ]

        for m in missions:
            m["progress"] = 0
            m["completed"] = False
            m["claimed"] = False
        return missions

    @classmethod
    def get_or_create_season_missions(cls, profile_path=None) -> dict:
        path = profile_path or PathManager.get_user_profile_path()
        bp_mgr = BattlePassManager(profile_path=path)
        profile = bp_mgr.profile_data
        season_cfg = bp_mgr.season_config
        season_key = profile.get("battle_pass", {}).get("current_season", "")
        season_name = season_cfg.get("season_name", "Temporada Actual")
        meta = cls._get_featured_meta(season_cfg)

        sm = profile.setdefault("season_missions", {})
        if sm.get("season_key") != season_key or not sm.get("missions"):
            sm = {
                "season_key": season_key,
                "season_name": season_name,
                "featured_meta": meta,
                "missions": cls._build_weekly_missions(season_key, season_name, meta),
            }
            profile["season_missions"] = sm
            PathManager.save_profile_atomic(path, profile)

        current_week = cls.get_current_week()
        return {
            "season_key": season_key,
            "season_name": season_name,
            "featured_meta": sm.get("featured_meta", meta),
            "current_week": current_week,
            "missions": sm.get("missions", []),
        }

    @classmethod
    def _advance(cls, m_type: str, amount: int, tags=None, profile_path=None):
        if amount <= 0:
            return
        path = profile_path or PathManager.get_user_profile_path()
        data = cls.get_or_create_season_missions(path)
        current_week = data["current_week"]

        profile = PathManager.load_json(path) or {}
        sm = profile.get("season_missions", {})
        missions = sm.get("missions", [])
        changed = False

        for m in missions:
            if int(m.get("week", 1)) > current_week:
                continue
            if m.get("completed", False) or m.get("claimed", False):
                continue
            if m.get("type") != m_type:
                continue
            if not cls._tag_matches(m.get("target_tag", "todos"), tags):
                continue
            m["progress"] = min(int(m["required_amount"]), int(m.get("progress", 0)) + int(amount))
            if m["progress"] >= int(m["required_amount"]):
                m["completed"] = True
                print(f"🏆 ¡Misión de Temporada Completada (Sem {m['week']}): {m['description']}!")
            changed = True

        if changed:
            sm["missions"] = missions
            profile["season_missions"] = sm
            PathManager.save_profile_atomic(path, profile)

    @classmethod
    def track_damage(cls, player_id: int, amount: int, tags=None, profile_path=None):
        if player_id == 0:
            cls._advance("deal_damage", amount, tags=tags, profile_path=profile_path)

    @classmethod
    def track_heal(cls, player_id: int, amount: int, tags=None, profile_path=None):
        if player_id == 0:
            cls._advance("heal_hp", amount, tags=tags, profile_path=profile_path)

    @classmethod
    def track_kill(cls, killer_player_id: int, killer_tags=None, profile_path=None):
        if killer_player_id == 0:
            cls._advance("kill_unit_with_tag", 1, tags=killer_tags, profile_path=profile_path)

    @classmethod
    def track_match(cls, won: bool, profile_path=None):
        cls._advance("play_match", 1, tags="todos", profile_path=profile_path)
        if won:
            cls._advance("win_match", 1, tags="todos", profile_path=profile_path)

    @classmethod
    def claim_mission(cls, mission_id: str, profile_path=None) -> dict:
        path = profile_path or PathManager.get_user_profile_path()
        cls.get_or_create_season_missions(path)
        profile = PathManager.load_json(path) or {}
        sm = profile.get("season_missions", {})
        missions = sm.get("missions", [])

        for m in missions:
            if m.get("id") != mission_id:
                continue
            if not m.get("completed", False):
                return {"success": False, "message": "Misión aún en progreso."}
            if m.get("claimed", False):
                return {"success": False, "message": "Ya reclamaste esta misión."}

            coins = int(m.get("reward_coins", 0))
            essence = int(m.get("reward_essence", 0))
            exp_gain = int(m.get("reward_exp", 0))

            currencies = profile.setdefault("currencies", {})
            profile["coins"] = int(profile.get("coins", 0)) + coins
            profile["craft_essence"] = int(profile.get("craft_essence", 0)) + essence
            currencies["coins"] = profile["coins"]
            currencies["essence"] = profile["craft_essence"]
            m["claimed"] = True

            sm["missions"] = missions
            profile["season_missions"] = sm
            PathManager.save_profile_atomic(path, profile)

            # Otorgar EXP en el Pase de Batalla
            bp_mgr = BattlePassManager(profile_path=path)
            exp_res = bp_mgr.add_bonus_exp(exp_gain)

            return {
                "success": True,
                "message": f"+{exp_gain} EXP  +{coins} 🪙  +{essence} ✨",
                "exp_gained": exp_gain,
                "level_up": exp_res.get("level_up", False),
                "new_level": exp_res.get("new_level", 1),
                "coins": coins,
                "essence": essence,
            }

        return {"success": False, "message": "Misión no encontrada."}
