"""
Simulación headless IA vs IA para ChacalitosTCG.
Ejecuta partidas completas usando mazos reales de `src/data/premade_decks/arcade/`
para detectar excepciones, cuelgues o bucles infinitos.

Ejecutable con `pytest test_ai_vs_ai_headless.py` o `python test_ai_vs_ai_headless.py`.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
for p in (ROOT, SRC):
    if p not in sys.path:
        sys.path.insert(0, p)

from src.domain.action import Action
from src.domain.action_type import ActionType
from src.domain.game_state import GameState
from src.domain.player import Player
from src.infrastructure.loaders.card_loader import CardLoader
from src.interfaces.controllers.ai_controller import AIController

ARCADE_DECKS_DIR = os.path.join(ROOT, "src", "data", "premade_decks", "arcade")

# Pares de mazos variados para cubrir mecánicas, fusiones, evoluciones y hechizos
MATCHUPS = [
    ("losoriginales_deck.json", "dantemania_deck.json", 101),
    ("futboleros_rush_remaster.json", "dermapatch_avanzado_remaster.json", 202),
    ("3nai_coreografia_remaster.json", "crisbymania_deck.json", 303),
    ("misha_enjambre_deck.json", "mishb_control_deck.json", 404),
]

MAX_ACTIONS_PER_GAME = 350
MAX_CONSECUTIVE_FAILS = 5


def _load_deck(filename: str) -> list[int]:
    path = os.path.join(ARCADE_DECKS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [int(cid) for cid in data]


def _simulate_match(deck_a_file: str, deck_b_file: str, seed: int) -> dict:
    CardLoader.load_units()
    deck_a = _load_deck(deck_a_file)
    deck_b = _load_deck(deck_b_file)

    p1 = Player(0, f"IA_1 ({deck_a_file})")
    p2 = Player(1, f"IA_2 ({deck_b_file})")
    gs = GameState([p1, p2], deck_a, deck_b, seed=seed, base_hp=80, first_player_id=0)

    bots = {
        0: AIController(player_id=0, difficulty="HARD", delay=0),
        1: AIController(player_id=1, difficulty="HARD", delay=0),
    }

    actions_executed = 0
    consecutive_fails = 0
    forced_end_turns = 0

    while not gs.game_over and actions_executed < MAX_ACTIONS_PER_GAME:
        active_player = gs.get_current_player()
        bot = bots[active_player.id]

        if consecutive_fails >= MAX_CONSECUTIVE_FAILS:
            action = Action(ActionType.END_TURN, active_player.id, {})
            gs.apply_action(action)
            consecutive_fails = 0
            forced_end_turns += 1
            actions_executed += 1
            continue

        action = bot.get_action(gs)
        ok = gs.apply_action(action)
        actions_executed += 1

        if action.type == ActionType.END_TURN:
            consecutive_fails = 0
        elif ok:
            consecutive_fails = 0
        else:
            consecutive_fails += 1
            if action.type == ActionType.PLAY_SPELL and "card_index" in action.payload:
                active_player.failed_spells_this_turn.add(action.payload["card_index"])

    return {
        "matchup": f"{deck_a_file} vs {deck_b_file}",
        "seed": seed,
        "game_over": gs.game_over,
        "winner": getattr(gs, "winner", None),
        "turn": getattr(gs, "turn_number", getattr(gs, "turn", 0)),
        "actions": actions_executed,
        "forced_end_turns": forced_end_turns,
        "hp": (gs.players[0].health, gs.players[1].health),
    }


def test_ai_vs_ai_headless_matchups():
    results = []
    for deck_a, deck_b, seed in MATCHUPS:
        res = _simulate_match(deck_a, deck_b, seed)
        results.append(res)
        assert res["actions"] > 0, f"Partida sin acciones: {res}"
        assert res["forced_end_turns"] <= 3, (
            f"Demasiados turnos forzados por fallos consecutivos en {res['matchup']}: {res}"
        )
    return results


if __name__ == "__main__":
    summary = test_ai_vs_ai_headless_matchups()
    for r in summary:
        print(
            f"[OK] {r['matchup']} | seed={r['seed']} | fin={r['game_over']} | "
            f"turnos={r['turn']} | acciones={r['actions']} | hp={r['hp']} | "
            f"forced_end={r['forced_end_turns']}"
        )
    print(f"\nSimulación headless completada ({len(summary)}/{len(summary)} partidas sin excepciones).")
