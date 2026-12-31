"""
Smoke test automatizado para ChacalitosTCG (ejecutable con pytest o python directo).
Valida:
1. Carga completa de cards.csv (IDs 1..186) sin errores.
2. Integridad de GameState.DUAL_PAIRS y GameState.EVOLUTIONS.
3. Ausencia de excepciones y bucles infinitos en AIController (incluyendo Nico 25 inmóvil,
   Crisby Airsoft 59 tras moverse y Stefano 12 a 1 PV).
4. Priorización de Fusiones Duales y Evoluciones por AIController.
"""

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


def _make_state(seed=42, energy=10):
    CardLoader.load_units()
    p1 = Player(0, "Bot P1")
    p2 = Player(1, "Bot P2")
    deck = [1] * 40
    gs = GameState([p1, p2], deck, deck, seed=seed, base_hp=80, first_player_id=0)
    p1.max_energy = energy
    p1.current_energy = energy
    p2.max_energy = energy
    p2.current_energy = energy
    return gs


def test_all_cards_load_and_registry_valid():
    cards_dict = CardLoader.load_units()
    assert len(cards_dict) >= 186, f"Se esperaban >=186 cartas, hay {len(cards_dict)}"

    for fid, (id_a, id_b, _, _) in GameState.DUAL_PAIRS.items():
        for cid in (fid, id_a, id_b):
            assert CardLoader.get_card_stats_by_id(cid) is not None, f"Fusión {fid} referencia ID inexistente {cid}"

    for eid, (base_id, _) in GameState.EVOLUTIONS.items():
        for cid in (eid, base_id):
            assert CardLoader.get_card_stats_by_id(cid) is not None, f"Evolución {eid} referencia ID inexistente {cid}"


def test_no_bot_infinite_loop_nico_crisby_stefano():
    gs = _make_state(seed=7, energy=10)
    bot = AIController(player_id=0, difficulty="HARD", delay=0)

    # Nico (25) inmóvil -> no debe intentar activar habilidad
    nico = CardLoader.get_card_stats_by_id(25)
    nico.owner_id = 0
    nico.immobile_turns = 2
    gs.board.set_unit_at(1, 1, nico)

    # Crisby Airsoft (59) ya movido junto a enemigo -> no debe intentar activar habilidad
    crisby = CardLoader.get_card_stats_by_id(59)
    crisby.owner_id = 0
    crisby.has_moved = True
    gs.board.set_unit_at(1, 2, crisby)

    enemy = CardLoader.get_card_stats_by_id(1)
    enemy.owner_id = 1
    gs.board.set_unit_at(2, 2, enemy)

    # Stefano (12) con 1 PV -> no debe intentar activar habilidad
    stefano = CardLoader.get_card_stats_by_id(12)
    stefano.owner_id = 0
    stefano.health = 1
    gs.board.set_unit_at(1, 3, stefano)

    for coords, uid in [((1, 1), 25), ((1, 2), 59), ((1, 3), 12)]:
        act = Action(ActionType.ACTIVATE_ABILITY, 0, {"from": coords})
        assert not gs.validate_action(act), f"validate_action no debió permitir activar ID {uid} en {coords}"
        unit = gs.board.get_unit_at(*coords)
        assert not bot._can_unit_use_ability(unit, coords[0], coords[1], gs), f"AIController no debió proponer ID {uid}"


def test_ai_prioritizes_fusion_and_evolution():
    # Fusión 185 (Bichots 31 + Melsizis 4)
    gs = _make_state(seed=11, energy=10)
    bot = AIController(player_id=0, difficulty="HARD", delay=0)

    bichots = CardLoader.get_card_stats_by_id(31)
    bichots.owner_id = 0
    melsizis = CardLoader.get_card_stats_by_id(4)
    melsizis.owner_id = 0
    gs.board.set_unit_at(0, 1, bichots)
    gs.board.set_unit_at(0, 2, melsizis)

    fusion_card = CardLoader.get_card_stats_by_id(185)
    gs.players[0].hand = [fusion_card]
    action = bot.get_action(gs)
    assert action.type == ActionType.PLAY_CARD and action.payload["to"] in ((0, 1), (0, 2)), (
        f"El bot debía priorizar Fusión 185, eligió: {action}"
    )

    # Evolución 88 (Dante Olimpiadas sobre Dante 7)
    gs2 = _make_state(seed=13, energy=10)
    bot2 = AIController(player_id=0, difficulty="HARD", delay=0)
    dante = CardLoader.get_card_stats_by_id(7)
    dante.owner_id = 0
    gs2.board.set_unit_at(1, 2, dante)

    evo_card = CardLoader.get_card_stats_by_id(88)
    gs2.players[0].hand = [evo_card]
    action2 = bot2.get_action(gs2)
    assert action2.type == ActionType.PLAY_CARD and action2.payload["to"] == (1, 2), (
        f"El bot debía priorizar Evolución 88 sobre Dante (1,2), eligió: {action2}"
    )


def test_smoke_all_units_effective_stats_and_ai_turn():
    cards_dict = CardLoader.load_units()
    for cid in sorted(int(k) for k in cards_dict.keys()):
        card = CardLoader.get_card_stats_by_id(cid)
        if not card or getattr(card, "card_type", "").lower() != "unit":
            continue
        gs = _make_state(seed=cid, energy=10)
        card.owner_id = 0
        gs.board.set_unit_at(1, 2, card)
        stats = gs.get_effective_stats(card)
        assert isinstance(stats, dict) and "attack" in stats and "speed" in stats and "range_atk" in stats

        bot = AIController(player_id=0, difficulty="HARD", delay=0)
        action = bot.get_action(gs)
        assert isinstance(action, Action)


if __name__ == "__main__":
    test_all_cards_load_and_registry_valid()
    test_no_bot_infinite_loop_nico_crisby_stefano()
    test_ai_prioritizes_fusion_and_evolution()
    test_smoke_all_units_effective_stats_and_ai_turn()
    print(">> [OK] Todos los smoke tests pasaron correctamente.")
