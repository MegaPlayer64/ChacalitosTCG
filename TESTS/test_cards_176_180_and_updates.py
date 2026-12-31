import ast
from src.infrastructure.loaders.card_loader import CardLoader
from src.domain.game_state import GameState
from src.domain.player import Player
from src.domain.action import Action, ActionType
from src.domain.ability_manager import AbilityManager
from src.domain.environment import Environment


def make_gs():
    p0 = Player(0, "P0")
    p1 = Player(1, "P1")
    deck = [1] * 20
    gs = GameState([p0, p1], deck, deck, seed=123, first_player_id=0)
    gs.current_player_id = 0
    return gs, p0, p1


def test_ast_all():
    for path in [
        "src/domain/unit.py",
        "src/domain/game_state.py",
        "src/domain/ability_manager.py",
        "src/interfaces/game_screen.py",
        "src/interfaces/controllers/ai_controller.py",
    ]:
        with open(path, "r", encoding="utf-8") as f:
            ast.parse(f.read(), filename=path)
    print("[OK] AST válido en los 5 archivos.")


def test_tag_renames_and_reworks():
    # --- 33 Pan con Mayo (Jackpots + +1 SPD + safe null) ---
    gs, p0, p1 = make_gs()
    c4 = CardLoader.get_card_stats_by_id(4)  # Melsizis (Jackpots)
    c4.owner_id = 0
    c4.health = 1
    c4.max_health = 20
    gs.board.set_unit_at(0, 0, c4)
    c33 = CardLoader.get_card_stats_by_id(33)
    assert AbilityManager._spell_33_effect(c33, (2, 2), gs) is False
    assert AbilityManager._spell_33_effect(c33, (0, 0), gs) is True
    assert c4.health == 13
    assert gs.get_effective_stats(c4)["speed"] == c4.speed + 1

    # --- 38 Farmeo de Aura (músico + retorna True si no coincide) ---
    c2 = CardLoader.get_card_stats_by_id(2)  # Chino (no Danza/Músico)
    c2.owner_id = 0
    c2.health = 5
    gs.board.set_unit_at(1, 0, c2)
    c38 = CardLoader.get_card_stats_by_id(38)
    assert AbilityManager._spell_38_effect(c38, (1, 0), gs) is True
    assert c2.health == 9

    # --- 52 Zona de Juegos (Jackpots +4 HP / +1 ATK) ---
    c52 = CardLoader.get_card_stats_by_id(52)
    gs.active_environment = Environment(c52, 0)
    p0.hand = [CardLoader.get_card_stats_by_id(4)]
    p0.current_energy = 10
    act = Action(ActionType.PLAY_CARD, 0, {'card_index': 0, 'to': (0, 2)})
    assert gs.apply_action(act)
    u4 = gs.board.get_unit_at(0, 2)
    assert u4.max_health == 13 and u4.attack == 5

    # --- 57 Ami (Presidenta) aura estática ---
    gs, p0, p1 = make_gs()
    ami = CardLoader.get_card_stats_by_id(57)
    ami.owner_id = 0
    gs.board.set_unit_at(0, 0, ami)
    ally = CardLoader.get_card_stats_by_id(1)
    ally.owner_id = 0
    gs.board.set_unit_at(0, 1, ally)
    assert gs.get_effective_stats(ally)["attack"] == ally.attack + 1
    assert gs.get_effective_stats(ami)["attack"] == ami.attack
    # Atacar NO debe apilar buff_all_attack
    AbilityManager.trigger_on_attack(ami, gs)
    assert gs.get_effective_stats(ally)["attack"] == ally.attack + 1

    # --- 62 Diego S. (Mish-OG, tope +4) ---
    gs, p0, p1 = make_gs()
    diego = CardLoader.get_card_stats_by_id(62)
    diego.owner_id = 0
    gs.board.set_unit_at(0, 0, diego)
    for idx in range(5):
        m = CardLoader.get_card_stats_by_id(25)  # Nico (Mish-OG)
        m.owner_id = 0
        gs.board.set_unit_at(1 + (idx % 3), idx // 3, m)
    assert gs.get_effective_stats(diego)["attack"] == diego.attack + 4

    # --- 70 Dragón Menor (turno 2, fila opuesta, 10 daño a enemigos en fila) ---
    gs, p0, p1 = make_gs()
    drg = CardLoader.get_card_stats_by_id(70)
    drg.owner_id = 0
    gs.board.set_unit_at(1, 2, drg)
    e1 = CardLoader.get_card_stats_by_id(2)
    e1.owner_id = 1
    e1.health = 18
    gs.board.set_unit_at(3, 2, e1)
    e2 = CardLoader.get_card_stats_by_id(2)
    e2.owner_id = 1
    e2.health = 18
    gs.board.set_unit_at(5, 2, e2)
    AbilityManager.trigger_on_turn_start(drg, gs)
    assert drg.pos_x == 1
    AbilityManager.trigger_on_turn_start(drg, gs)
    assert e1.health == 8 and e2.health == 8
    assert drg.pos_x == 5 and drg.pos_y == 2

    # --- 78 Margaret (turno impar bloqueado, par permitido) ---
    gs, p0, p1 = make_gs()
    marg = CardLoader.get_card_stats_by_id(78)
    marg.owner_id = 0
    gs.board.set_unit_at(0, 0, marg)
    gs.turn_number = 1
    assert not gs.validate_action(Action(ActionType.MOVE, 0, {'from': (0, 0), 'to': (1, 0)}))
    gs.turn_number = 2
    assert gs.validate_action(Action(ActionType.MOVE, 0, {'from': (0, 0), 'to': (1, 0)}))

    # --- 88 Dante (Olimpiadas) mantiene drawn_card.cost // 2 ---
    gs, p0, p1 = make_gs()
    d88 = CardLoader.get_card_stats_by_id(88)
    d88.owner_id = 0
    p0.deck.insert(0, CardLoader.get_card_stats_by_id(25))  # coste 7 -> +3E
    p0.current_energy = 1
    AbilityManager.trigger_on_enter(d88, gs)
    assert p0.current_energy == 4, f"Esperado 4E (1 + 7//2), obtenido {p0.current_energy}"

    # --- 117-119 Caporal (+4 PV a la unidad fusionada, NO a la base) ---
    gs, p0, p1 = make_gs()
    p0.health = 50
    c118 = CardLoader.get_card_stats_by_id(118)
    c118.owner_id = 0
    c118.health = 5
    gs.board.set_unit_at(1, 1, c118)
    c119 = CardLoader.get_card_stats_by_id(119)
    c119.owner_id = 0
    c119.health = 6
    gs.board.set_unit_at(1, 2, c119)
    AbilityManager.trigger_on_activate(c118, gs)
    cap = gs.board.get_unit_at(1, 1)
    assert int(cap.id) == 117 and cap.health == 15  # 5 + 6 + 4
    assert p0.health == 50  # base intacta

    # --- 120 Melsizis (Ping Pong) evolución sobre 4 + +4 daño a rango >= 2 ---
    gs, p0, p1 = make_gs()
    base4 = CardLoader.get_card_stats_by_id(4)
    base4.owner_id = 0
    gs.board.set_unit_at(0, 0, base4)
    p0.hand = [CardLoader.get_card_stats_by_id(120)]
    p0.current_energy = 10
    assert gs.apply_action(Action(ActionType.PLAY_CARD, 0, {'card_index': 0, 'to': (0, 0)}))
    m120 = gs.board.get_unit_at(0, 0)
    assert m120.evolution is True
    target = CardLoader.get_card_stats_by_id(2)
    target.owner_id = 1
    target.health = 40
    gs.board.set_unit_at(2, 0, target)  # dist = 2
    assert gs.apply_action(Action(ActionType.ATTACK, 0, {'from': (0, 0), 'target': (2, 0)}))
    assert target.health == 40 - (13 + 4)

    # --- 137 Libro Complementario (immobile=2, duration=1) ---
    gs, p0, p1 = make_gs()
    lit = CardLoader.get_card_stats_by_id(19)
    lit.owner_id = 0
    gs.board.set_unit_at(0, 0, lit)
    en = CardLoader.get_card_stats_by_id(2)
    en.owner_id = 1
    gs.board.set_unit_at(4, 0, en)
    AbilityManager._spell_137_effect(CardLoader.get_card_stats_by_id(137), None, gs)
    assert en.immobile_turns == 2
    assert any(b['amount'] == -2 and b['duration'] == 1 for b in en.temporary_buffs)

    # --- 142 Carta de Comunismo (mish-og lowercase + cap 3) ---
    gs, p0, p1 = make_gs()
    for x in range(6):
        m = CardLoader.get_card_stats_by_id(25)  # Mish-OG
        m.owner_id = 0
        gs.board.set_unit_at(x, 0, m)
    for y in (1, 2):
        m = CardLoader.get_card_stats_by_id(25)
        m.owner_id = 0
        gs.board.set_unit_at(0, y, m)
    hand_before = len(p0.hand)
    AbilityManager._spell_142_effect(CardLoader.get_card_stats_by_id(142), None, gs)
    assert len(p0.hand) - hand_before == 3

    # --- 146 Duelo de Katanas (rework: 2 aliados, al menos 1 PH/Jackpots, ≤2 casillas, daño spell) ---
    gs, p0, p1 = make_gs()
    a1 = CardLoader.get_card_stats_by_id(4)   # Jackpots, ATK 4
    a1.owner_id = 0
    gs.board.set_unit_at(0, 0, a1)
    a2 = CardLoader.get_card_stats_by_id(1)   # ATK 6
    a2.owner_id = 0
    gs.board.set_unit_at(4, 0, a2)
    e_kat = CardLoader.get_card_stats_by_id(79)  # Axel (no debe activar +1 ATK porque no es attack)
    e_kat.owner_id = 1
    e_kat.health = 25
    gs.board.set_unit_at(5, 0, e_kat)  # dist 1 desde a2
    assert AbilityManager._spell_146_effect(CardLoader.get_card_stats_by_id(146), (5, 0), gs)
    assert e_kat.health == 15  # 25 - (4 + 6)
    assert e_kat.attack == 10  # no ganó ataque

    # --- 21 Iara (-2 daño con >= 2 Tralaleros) & 150 Pedro (-1 melee) & 172 unblockable ---
    gs, p0, p1 = make_gs()
    i21 = CardLoader.get_card_stats_by_id(21)
    i21.owner_id = 0
    i21.health = 18
    gs.board.set_unit_at(0, 0, i21)
    t2 = CardLoader.get_card_stats_by_id(18)
    t2.owner_id = 0
    gs.board.set_unit_at(0, 1, t2)
    i21.take_damage(5, gs, source="attack")
    assert i21.health == 15  # 18 - (5 - 2)

    p150 = CardLoader.get_card_stats_by_id(150)
    p150.owner_id = 0
    p150.health = 18
    gs.board.set_unit_at(2, 2, p150)
    atk_m = CardLoader.get_card_stats_by_id(1)
    atk_m.owner_id = 1
    gs.board.set_unit_at(2, 3, atk_m)
    p150.take_damage(5, gs, source="attack", attacker=atk_m)
    assert p150.health == 14  # 18 - (5 - 1)

    c61 = CardLoader.get_card_stats_by_id(61)
    c61.owner_id = 1
    c61.health = 21
    gs.board.set_unit_at(3, 3, c61)
    c172 = CardLoader.get_card_stats_by_id(172)
    c172.owner_id = 0
    gs.board.set_unit_at(2, 3, c172)
    assert gs.apply_action(Action(ActionType.ATTACK, 0, {'from': (2, 3), 'target': (3, 3)}))
    assert c61.health == 21 - 14  # atraviesa inmunidad de Chino 61

    print("[OK] Renombres de tags, bugfixes y reworks 1-175 verificados.")


def test_new_cards_176_to_180():
    # --- 176 Ariana & Margarita (Teatrales) ---
    gs, p0, p1 = make_gs()
    ari = CardLoader.get_card_stats_by_id(20)
    ari.owner_id = 0
    gs.board.set_unit_at(0, 0, ari)
    mar = CardLoader.get_card_stats_by_id(18)
    mar.owner_id = 0
    gs.board.set_unit_at(0, 1, mar)
    p0.hand = [CardLoader.get_card_stats_by_id(176)]
    p0.current_energy = 10
    assert gs.apply_action(Action(ActionType.PLAY_CARD, 0, {'card_index': 0, 'to': (0, 0)}))
    u176 = gs.board.get_unit_at(0, 0)
    assert int(u176.id) == 176

    # Activa Zona Foco sobre aliado Tralaleros en (0, 2) (Manhattan dist 2)
    tral = CardLoader.get_card_stats_by_id(18)
    tral.owner_id = 0
    tral.health = 10
    tral.max_health = 15
    gs.board.set_unit_at(0, 2, tral)
    assert gs.apply_action(Action(ActionType.ACTIVATE_ABILITY, 0, {'from': (0, 0)}))
    assert gs.apply_action(Action(ActionType.RESOLVE_ABILITY, 0, {'target': (0, 2)}))
    assert len(gs.focus_zones) == 1
    assert u176.zona_foco_used_this_turn is True
    # No permite crear una segunda en el mismo turno
    assert not gs.validate_action(Action(ActionType.ACTIVATE_ABILITY, 0, {'from': (0, 0)}))

    # Al cambiar turno a P1 (sigue activa): tral cura +2 (10 -> 12)
    gs._end_turn()
    assert len(gs.focus_zones) == 1  # decrementó 2 -> 1 al finalizar turno 1 del creador
    assert tral.health == 12
    # Al volver a P0: tral cura +2 nuevamente (12 -> 14) y gana +2 ATK
    gs._end_turn()
    assert tral.health == 14
    assert gs.get_effective_stats(tral)["attack"] == tral.attack + 2
    gs._end_turn()
    assert len(gs.focus_zones) == 0  # expiró tras 2 turnos del creador

    # Zona Foco automática al atacar a un enemigo
    en_f = CardLoader.get_card_stats_by_id(2)
    en_f.owner_id = 1
    en_f.health = 18
    gs.board.set_unit_at(1, 0, en_f)
    gs._end_turn()  # volver a turno de P0
    assert gs.apply_action(Action(ActionType.ATTACK, 0, {'from': (0, 0), 'target': (1, 0)}))
    assert any(z['pos'] == (1, 0) for z in gs.focus_zones)
    hp_before_zone = en_f.health
    gs._end_turn()  # inicia turno de P1 -> enemigo en Zona Foco recibe 3 daño directo
    assert en_f.health == hp_before_zone - 3

    # --- 177 Calles a Oscuras ---
    gs, p0, p1 = make_gs()
    gs.active_environment = Environment(CardLoader.get_card_stats_by_id(177), 0)
    u_ok = CardLoader.get_card_stats_by_id(2)
    u_ok.owner_id = 0
    u_ok.health = 18
    gs.board.set_unit_at(0, 0, u_ok)
    u_low = CardLoader.get_card_stats_by_id(179)  # Isabella 3 HP -> muere por 4 de daño
    u_low.owner_id = 0
    gs.board.set_unit_at(0, 1, u_low)
    gs._start_turn()
    assert u_ok.health == 14
    assert gs.get_effective_stats(u_ok)["attack"] == u_ok.attack + 2
    assert gs.get_effective_stats(u_ok)["speed"] == u_ok.speed + 1
    assert gs.board.get_unit_at(0, 1) is None

    # --- 178 Zapato Perdido (solo enemigo, inmovil 4, +6 daño si Tecnológico) ---
    gs, p0, p1 = make_gs()
    c178 = CardLoader.get_card_stats_by_id(178)
    ally_t = CardLoader.get_card_stats_by_id(5)  # Joel (Tecnológico)
    ally_t.owner_id = 0
    gs.board.set_unit_at(0, 0, ally_t)
    enemy_t = CardLoader.get_card_stats_by_id(5)
    enemy_t.owner_id = 1
    enemy_t.health = 20
    gs.board.set_unit_at(4, 0, enemy_t)
    assert AbilityManager._spell_178_effect(c178, (0, 0), gs) is False  # no fuego amigo
    assert AbilityManager._spell_178_effect(c178, (4, 0), gs) is True
    assert enemy_t.immobile_turns == 4
    assert enemy_t.health == 14  # 20 - 6

    # --- 179 Isabella & 180 Dante & Isabella (Duales) ---
    gs, p0, p1 = make_gs()
    isa = CardLoader.get_card_stats_by_id(179)
    assert isa.cost == 0 and isa.max_health == 3 and isa.attack == 3 and isa.speed == 3 and isa.range_atk == 1
    isa.owner_id = 0
    gs.board.set_unit_at(0, 1, isa)
    dan = CardLoader.get_card_stats_by_id(7)
    dan.owner_id = 0
    gs.board.set_unit_at(0, 0, dan)
    p0.hand = [CardLoader.get_card_stats_by_id(180)]
    p0.current_energy = 10
    assert gs.apply_action(Action(ActionType.PLAY_CARD, 0, {'card_index': 0, 'to': (0, 0)}))
    u180 = gs.board.get_unit_at(0, 0)
    assert int(u180.id) == 180 and u180.dual_mode == 'base'
    assert (u180.attack, u180.speed, u180.range_atk) == (9, 2, 1)

    # Activa sin mode desde base -> abre selector pending_ability
    assert gs.apply_action(Action(ActionType.ACTIVATE_ABILITY, 0, {'from': (0, 0)}))
    assert gs.pending_ability and gs.pending_ability['ability'] == 'dante_isabella_mode'
    assert gs.apply_action(Action(ActionType.RESOLVE_ABILITY, 0, {'mode': 'rango'}))
    assert u180.dual_mode == 'rango'
    assert (u180.attack, u180.speed, u180.range_atk) == (9, 1, 2)

    # Buff permanente +2 ATK se preserva al alternar
    u180.attack += 2
    u180.ability_used_this_turn = False
    assert gs.apply_action(Action(ActionType.ACTIVATE_ABILITY, 0, {'from': (0, 0)}))
    assert u180.dual_mode == 'velocidad'
    assert (u180.attack, u180.speed, u180.range_atk) == (9, 3, 1)  # (7+2, 3, 1)

    print("[OK] Cartas nuevas 176-180 verificadas al 100%.")


def test_new_cards_181_to_183():
    # --- 181 Yotnier (Ventilador) ---
    gs, p0, p1 = make_gs()
    yv = CardLoader.get_card_stats_by_id(181)
    yv.owner_id = 0
    yv.health = 10
    yv.max_health = 22
    gs.board.set_unit_at(0, 0, yv)
    en = CardLoader.get_card_stats_by_id(2)
    en.owner_id = 1
    en.health = 5
    en.max_health = 18
    gs.board.set_unit_at(4, 0, en)
    # Rival intenta curar 5 PV -> redirige ceil(5/2)=3 a Yotnier (10->13) y 2 al rival (5->7)
    healed_en = en.heal(5, gs)
    assert healed_en == 2 and en.health == 7
    assert yv.health == 13
    # Segunda curación en el mismo turno NO se redirige
    healed_en2 = en.heal(4, gs)
    assert healed_en2 == 4 and en.health == 11
    assert yv.health == 13

    # --- 182 Cuerpo Falso (spell) y 183 Cuerpo Falso (ficha) ---
    gs, p0, p1 = make_gs()
    tec = CardLoader.get_card_stats_by_id(5)  # Tecnológico
    tec.owner_id = 0
    gs.board.set_unit_at(1, 1, tec)
    c182 = CardLoader.get_card_stats_by_id(182)
    assert AbilityManager._spell_182_effect(c182, (1, 1), gs) is False  # ocupada
    assert AbilityManager._spell_182_effect(c182, (1, 2), gs) is True   # adyacente a tec -> +4 PV
    ficha = gs.board.get_unit_at(1, 2)
    assert int(ficha.id) == 183 and ficha.health == 20 and ficha.max_health == 20
    # No puede moverse ni atacar
    assert not gs.validate_action(Action(ActionType.MOVE, 0, {'from': (1, 2), 'to': (2, 2)}))
    atk_en = CardLoader.get_card_stats_by_id(2)
    atk_en.owner_id = 1
    atk_en.health = 18
    gs.board.set_unit_at(2, 2, atk_en)
    assert not gs.validate_action(Action(ActionType.ATTACK, 0, {'from': (1, 2), 'target': (2, 2)}))
    # Rebote de 2 de daño al recibir ataque (1 vez por turno)
    ficha.take_damage(5, gs, source="attack", attacker=atk_en)
    assert ficha.health == 15 and atk_en.health == 16
    ficha.take_damage(5, gs, source="attack", attacker=atk_en)
    assert ficha.health == 10 and atk_en.health == 16  # no rebota segunda vez en el mismo turno
    print("[OK] Cartas nuevas 181-183 verificadas al 100%.")


if __name__ == "__main__":
    test_ast_all()
    test_tag_renames_and_reworks()
    test_new_cards_176_to_180()
    test_new_cards_181_to_183()
    print("\n🎉 TODAS LAS PRUEBAS PASARON 🎉")
