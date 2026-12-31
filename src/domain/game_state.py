# src/domain/game_state.py
from kivy import context
from typing import List
# Imports directos ya que están en la misma carpeta domain/
from src.domain.player import Player
from src.domain.action import Action
from src.domain.action_type import ActionType
from src.domain.board import Board
from src.infrastructure.loaders.card_loader import CardLoader
from src.domain.audio_manager import AudioManager

class GameState:
    DUAL_PAIRS = {
        69: (8, 9, "Naty", "Ami"),
        86: (17, 13, "Richi", "Emi"),
        87: (22, 16, "Rin", "Martina"),
        89: (19, 20, "Camila", "Ariana"),
        110: (18, 26, "Margarita", "Helen"),
        111: (5, 31, "Joel", "Bichots"),
        117: (28, 30, "Cristóbal", "Josefa A"),
        159: (13, 14, "Emi", "Sofi"),
        172: (167, 5, "Yotnier", "Joel"),
        176: (20, 18, "Ariana", "Margarita"),
        180: (7, 179, "Dante", "Isabella"),
        185: (31, 4, "Bichots", "Melsizis"),
    }
    EVOLUTIONS = {
        88: (7, "Dante"),
        106: (22, "Rin"),
        107: (57, "Ami (Presidenta)"),
        108: (11, "Ale"),
        109: (68, "Dante (Yukata)"),
        120: (4, "Melsizis"),
        131: (6, "Vicente"),
        140: (59, "Crisby (Airsoft)"),
        160: (27, "Dario"),
        175: (56, "Margarita (Vintage)"),
    }

    def compute_sync_hash(self) -> str:
        """Retorna un checksum corto determinista del estado visible para detectar desincronización online."""
        import hashlib
        import json as _json

        units = []
        for y in range(self.board.height):
            for x in range(self.board.width):
                u = self.board.get_unit_at(x, y)
                if u is not None:
                    units.append([
                        x, y,
                        int(getattr(u, "id", 0)),
                        int(getattr(u, "owner_id", -1)),
                        int(getattr(u, "health", 0)),
                        int(getattr(u, "attack", 0)),
                    ])

        snapshot = {
            "turn": int(getattr(self, "turn", 1)),
            "active": int(getattr(self, "current_player_id", 0)),
            "players": [
                {
                    "id": int(p.id),
                    "hp": int(p.health),
                    "e": int(p.current_energy),
                    "em": int(p.max_energy),
                    "h": len(p.hand),
                    "d": len(p.deck),
                }
                for p in self.players
            ],
            "units": units,
        }
        raw = _json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def __init__(self, players: List[Player], deck1, deck2, seed=None, base_hp=80, opening_hand_p1=None, first_player_id=None):
        import random
        self.rng = random.Random(seed)
            
        self.players = players
        self.board = Board(width=6, height=5) # El tablero se inicia limpio (vacío)
        self.turn = 1
        self.turn_number = 1
        self.game_over = False
        self.active_environment = None
        self.pending_ability = None
        self.focus_zones = []
        self.excelenciaactive = 0
        self.base_max_hp = int(base_hp) if base_hp is not None else 80

        # --- Inicialización de la Partida ---
        for p in self.players:
            # Verificar vida inicial (80 HP por defecto o personalizada)
            p.health = self.base_max_hp
            p.max_energy = 0
            p.current_energy = 0
            
            # Cargar mazos
            if p == self.players[0]:
                p.deck = CardLoader.load_deck(deck1)
            elif p == self.players[1]:
                p.deck = CardLoader.load_deck(deck2)
            
            p.hand = [] # Limpiar por si acaso
            if p == self.players[0] and opening_hand_p1:
                # Extraer instancias específicas del mazo antes de mezclar el resto
                for target_cid in opening_hand_p1:
                    idx_match = next(
                        (i for i, c in enumerate(p.deck) if int(getattr(c, 'id', -1)) == int(target_cid)),
                        None,
                    )
                    if idx_match is not None and len(p.hand) < 10:
                        p.hand.append(p.deck.pop(idx_match))
                p.shuffle_deck(self.rng)
                while len(p.hand) < 4 and p.deck:
                    p.hand.append(p.deck.pop(0))
            else:
                # Mezclar mazo
                p.shuffle_deck(self.rng)
                
                # Robar 4 cartas (Mano Inicial)
                for _ in range(4):
                    if p.deck and len(p.hand) < 10:
                        p.hand.append(p.deck.pop(0))

        # --- Sorteo de turno inicial (Coin Flip o Determinista en Tutorial) ---
        if first_player_id is not None:
            self.coin_flip_winner = int(first_player_id)
        else:
            self.coin_flip_winner = self.rng.choice([0, 1])

        self.first_player_id = self.coin_flip_winner
        self.current_player_id = self.coin_flip_winner
        winner_name = self.players[self.coin_flip_winner].name
        print(f">> [COIN FLIP] ¡{winner_name} ganó el sorteo y empieza el turno 1!")

        # Dar 1 de energía inicial al jugador que abre el turno 1
        self.players[self.current_player_id].refresh_energy()

        # Iniciar el turno 1 oficialmente
        self._start_turn()

    def get_current_player(self) -> Player:
        return self.players[self.current_player_id]

    def get_effective_stats(self, unit) -> dict:
        """Calcula el ataque, velocidad y rango efectivos basándose en las habilidades estáticas y temporales."""
        effective_attack = unit.attack
        effective_speed = unit.speed
        effective_range = getattr(unit, 'range_atk', 1)
        
        unit_tags = []
        if getattr(unit, 'groups', None):
            if isinstance(unit.groups, str):
                unit_tags = [g.strip().lower() for g in unit.groups.split(',') if g.strip()]
            elif isinstance(unit.groups, list):
                unit_tags = [g.lower() for g in unit.groups if g]

        # Entorno ID 67: Casa de Nico
        env_id = None
        if getattr(self, 'active_environment', None):
            env_id = int(self.active_environment.card.id)
            if env_id == 67:
                for i in range(len(unit_tags)):
                    if unit_tags[i] in ['mish-og', 'mish-neo']:
                        unit_tags[i] = 'mish'
                if 'mish-og' in unit_tags or 'mish-neo' in unit_tags:
                    unit_tags.append('mish')
            
        board_ally_tags = set()
        for y in range(self.board.height):
            for x in range(self.board.width):
                ally = self.board.get_unit_at(x, y)
                if ally and getattr(ally, 'owner_id', None) == getattr(unit, 'owner_id', None):
                    if getattr(ally, 'groups', None):
                        if isinstance(ally.groups, str):
                            board_ally_tags.update([g.strip().lower() for g in ally.groups.split(',') if g.strip()])
                        elif isinstance(ally.groups, list):
                            board_ally_tags.update([g.lower() for g in ally.groups if g])

        for y in range(self.board.height):
            for x in range(self.board.width):
                ally = self.board.get_unit_at(x, y)
                if ally and getattr(ally, 'owner_id', None) == getattr(unit, 'owner_id', None):
                    static_abilities = getattr(ally, 'static_abilities', [])
                    for ability in static_abilities:
                        if ability['type'] == 'buff_all_attack':
                            effective_attack += ability['amount']
                        elif ability['type'] == 'buff_other_allies_attack':
                            if unit is not ally:
                                effective_attack += ability['amount']
                        elif ability['type'] == 'buff_tag_attack':
                            tag = ability['tag']
                            if (isinstance(tag, str) and (tag in unit_tags or int(unit.id) == 22)) or \
                               (isinstance(tag, list) and (any(t in unit_tags for t in tag) or int(unit.id) == 22)):
                                effective_attack += ability['amount']
                        elif ability['type'] == 'buff_tag_speed':
                            tag = ability['tag']
                            if (isinstance(tag, str) and (tag in unit_tags or int(unit.id) == 22)) or \
                               (isinstance(tag, list) and (any(t in unit_tags for t in tag) or int(unit.id) == 22)):
                                effective_speed += ability['amount']
                        elif ability['type'] == 'buff_tag_speed_if_tag_present':
                            t_tag = ability['target_tag']
                            c_tag = ability['condition_tag']
                            t_match = (isinstance(t_tag, str) and (t_tag in unit_tags or int(unit.id) == 22)) or \
                                      (isinstance(t_tag, list) and (any(t in unit_tags for t in t_tag) or int(unit.id) == 22))
                            c_match = (isinstance(c_tag, str) and c_tag in board_ally_tags) or \
                                      (isinstance(c_tag, list) and any(c in board_ally_tags for c in c_tag))
                            if t_match and c_match:
                                effective_speed += ability['amount']
                        elif ability['type'] == 'buff_tag_attack_if_tag_present':
                            t_tag = ability['target_tag']
                            c_tag = ability['condition_tag']
                            t_match = (isinstance(t_tag, str) and (t_tag in unit_tags or int(unit.id) == 22)) or \
                                      (isinstance(t_tag, list) and (any(t in unit_tags for t in t_tag) or int(unit.id) == 22))
                            c_match = any(c_tag in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)
                                          for u in self.board.get_all_units())
                            if t_match and c_match:
                                effective_attack += ability['amount']
                        elif ability['type'] == 'buff_adj_attack':
                            # Buff only adjacent allies
                            if unit is not ally:
                                ax, ay = getattr(ally, 'pos_x', -99), getattr(ally, 'pos_y', -99)
                                ux, uy = getattr(unit, 'pos_x', -99), getattr(unit, 'pos_y', -99)
                                if abs(ax - ux) + abs(ay - uy) <= 1:
                                    effective_attack += ability['amount']

        # Procesar buffs temporales (Hechizos)
        if hasattr(unit, 'temporary_buffs'):
            for buff in unit.temporary_buffs:
                if buff.get('delay', 0) > 0:
                    continue
                if buff['type'] == 'attack':
                    effective_attack += buff['amount']
                elif buff['type'] == 'speed':
                    effective_speed += buff['amount']
                elif buff['type'] == 'speed_set':
                    effective_speed = buff['value']
                elif buff['type'] == 'attack_set':
                    effective_attack = buff['value']
                elif buff['type'] == 'range_atk':
                    effective_range += buff['amount']

        # Efectos estáticos de Entorno Activo
        if getattr(self, 'active_environment', None):
            env_id = int(self.active_environment.card.id)
            if env_id == 53: # Cancha de Futbol
                if 'futboleros' in unit_tags and not getattr(unit, 'has_attacked', False):
                    effective_speed += 1
                elif int(unit.id) in (22, 106):
                    effective_speed += 1
            elif env_id == 54: # La Fundación
                # El rival no puede recibir bonificaciones ni aumentos de Ataque mientras controles al menos una unidad Tralaleros
                has_tralaleros = any('tralaleros' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)
                                     for u in self.board.get_all_units(self.active_environment.owner_id))
                if has_tralaleros and getattr(unit, 'owner_id', None) is not None and unit.owner_id != self.active_environment.owner_id:
                    if effective_attack > unit.attack:
                        effective_attack = unit.attack
            elif env_id == 80: # Biblioteca Escolar
                if 'literatura' in unit_tags or int(unit.id) in (22, 106):
                    effective_range += 1
            elif env_id == 134: # Gimnasio
                if 'deportistas' in unit_tags or int(unit.id) in (22, 106):
                    if effective_speed < unit.speed:
                        effective_speed = unit.speed
                    if getattr(unit, '_immobile_turns', 0) > 0:
                        unit._immobile_turns = 0
            elif env_id == 67: # Casa de Nico
                if 'mish' in unit_tags:
                    effective_attack += 1

        # Pasivas Personales (ID 62, 69)
        if int(unit.id) == 62: #Diego S.
            mish_count = 0
            for y in range(self.board.height):
                for x in range(self.board.width):
                    u = self.board.get_unit_at(x, y)
                    if u and u is not unit and getattr(u, 'owner_id', None) == unit.owner_id:
                        tags = str(getattr(u, 'groups', '')).lower()
                        if 'mish-og' in tags or 'mish' in tags or (env_id == 67 and 'mish-neo' in tags):
                            mish_count += 1
            effective_attack += min(4, mish_count)
        
        if int(unit.id) == 69: #Ami&Naty Duales
            has_adj = False
            for nx, ny in self.board.get_neighbors(unit.pos_x, unit.pos_y):
                adj = self.board.get_unit_at(nx, ny)
                if adj and adj.owner_id == unit.owner_id:
                    adj_tags = str(getattr(adj, 'groups', '')).lower()
                    if 'danza' in adj_tags or '3_nai' in adj_tags:
                        has_adj = True
                        break
            if has_adj:
                effective_attack += 1
                effective_speed += 1

        if int(unit.id) == 70: #Dragon Menor Alianzas
            # No puede ser afectada por bonificaciones de velocidad
            effective_speed = unit.speed

        # Joel & Bichots Rubias (111): +1 ATK por tag diferente en aliados (máx +5)
        if int(unit.id) == 111:
            unique_tags = set()
            for u in self.board.get_all_units(unit.owner_id):
                if getattr(u, 'groups', ''):
                    for g in str(u.groups).split(','):
                        g = g.strip()
                        if g:
                            unique_tags.add(g.lower())
            bonus = min(5, len(unique_tags))
            effective_attack += bonus

        # Dante Fuerza Estelar (109): +1 velocidad en el primer movimiento
        if getattr(unit, 'has_first_move_buff', False):
            effective_speed += 1

        # El Nuevo Testamento Mini (122): +1 de daño extra durante 5 turnos
        if getattr(unit, 'owner_id', None) is not None:
            p_owner = self.players[unit.owner_id]
            if getattr(p_owner, 'extra_damage_turns', 0) > 0:
                effective_attack += getattr(p_owner, 'extra_damage_amount', 1)

        # Helen (Jazz Star) (158): Aliados que renuncien/no hayan usado su fase de movimiento ganan +1 Rango y +1 Ataque
        if getattr(unit, 'owner_id', None) is not None and not getattr(unit, 'has_moved', False):
            has_jazz_star = any(int(u.id) == 158 for u in self.board.get_all_units(unit.owner_id))
            if has_jazz_star:
                effective_range += 1
                effective_attack += 1

        # Alex (165): Gana +2 de Ataque mientras controles otro Sucesores o Deportistas
        if int(unit.id) == 165 and getattr(unit, 'owner_id', None) is not None:
            has_other_dep = any(
                (
                    'sucesores' in str(getattr(u, 'groups', '')).lower()
                    or 'deportistas' in str(getattr(u, 'groups', '')).lower()
                    or int(u.id) in (22, 106)
                )
                for u in self.board.get_all_units(unit.owner_id) if u is not unit
            )
            if has_other_dep:
                effective_attack += 2

        # Evitar valores negativos
        effective_attack = max(0, effective_attack)
        effective_speed = max(0, effective_speed)
        effective_range = max(1, effective_range)

        return {"attack": effective_attack, "speed": effective_speed, "range_atk": effective_range}

    def draw_card(self, player) -> bool:
        if player.deck and len(player.hand) < 10:
            drawn_card = player.deck.pop(0)
            player.hand.append(drawn_card)
            print(f">> {player.name} ha robado: {drawn_card.name}")
            
            # Fire triggers for the drawing player
            try:
                from src.domain.ability_manager import AbilityManager
                for y in range(self.board.height):
                    for x in range(self.board.width):
                        unit = self.board.get_unit_at(x, y)
                        if unit and unit.owner_id == player.id:
                            if hasattr(AbilityManager, 'trigger_on_draw_card'):
                                AbilityManager.trigger_on_draw_card(unit, drawn_card, self)
            except Exception as e:
                print(f"[!] Error triggering on_draw_card: {e}")
            return drawn_card
        return None

    def validate_summon(self, player_id, x, y):
        if not self.board.is_within_bounds(x, y):
            return False
        if int(player_id) == 0:
            return x < 2
        elif int(player_id) == 1:
            return x > 3
        return False

    def validate_action(self, action: Action) -> bool:
        if self.game_over: return False
        if int(action.player_id) != int(self.current_player_id): return False

        if getattr(self, 'pending_ability', None):
            if action.type.name not in ("RESOLVE_ABILITY", "CANCEL_ABILITY"):
                print(">> [!] Tienes una habilidad pendiente. Selecciona el objetivo o cancela.")
                return False

        if action.type.name in ("END_TURN", "CANCEL_ABILITY", "RESOLVE_ABILITY"):
            return True

        if action.type.name == "PLAY_CARD":
            card_index = action.payload.get('card_index')
            tx, ty = action.payload.get('to', (-1, -1))
            
            player = self.get_current_player()
            if not (0 <= card_index < len(player.hand)):
                print(">> [!] Índice de carta inválido.")
                return False
                
            card = player.hand[card_index]

            # Descuento de Crisby
            crisby_active = getattr(player, 'crisby_cost_reduction_active', False)
            if crisby_active and card.cost <= 4:
                final_cost = max(1, int(card.cost) - 1)
            else:
                final_cost = int(card.cost)

            if player.current_energy < final_cost:
                print(f">> [!] Energía insuficiente. Necesitas {final_cost}, tienes {player.current_energy}.")
                return False
                
            if card.card_type.lower() == 'unit':
                dual_pairs = self.DUAL_PAIRS
                evolution = self.EVOLUTIONS
                card_id_int = int(card.id)

                # --- CASO A: FUSIONES DUALES ---
                if card_id_int in dual_pairs:
                    id_a, id_b, name_a, name_b = dual_pairs[card_id_int]
                    pos_a = None
                    pos_b = None
                    for y in range(self.board.height):
                        for x in range(self.board.width):
                            u = self.board.get_unit_at(x, y)
                            if u and int(u.owner_id) == int(action.player_id):
                                u_card_id = int(getattr(u, 'card_id', getattr(u, 'id', 0)))
                                if u_card_id == id_a and pos_a is None:
                                    pos_a = (x, y)
                                elif u_card_id == id_b and pos_b is None:
                                    pos_b = (x, y)
                    if not pos_a or not pos_b:
                        print(f">> [!] Faltan {name_a} o {name_b} en el tablero para la invocación Dual.")
                        return False
                    if (tx, ty) not in (pos_a, pos_b):
                        print(f">> [!] Debes invocar encima de la ubicación de {name_a} o {name_b}.")
                        return False

                # --- CASO B: EVOLUCIONES ---
                elif card_id_int in evolution:
                    precursor_id, precursor_name = evolution[card_id_int]
                    target_unit = self.board.get_unit_at(tx, ty)

                    # Si la casilla está ocupada, DEBE ser por el precursor aliado
                    if target_unit:
                        u_card_id = int(getattr(target_unit, 'card_id', getattr(target_unit, 'id', 0)))
                        is_owner = int(target_unit.owner_id) == int(action.player_id)
                        if not (is_owner and u_card_id == precursor_id):
                            print(f">> [!] Casilla ocupada. Para evolucionar debes seleccionar un {precursor_name} aliado.")
                            return False
                    else:
                        # Si está vacía, debe ser en zona de invocación válida
                        if not self.validate_summon(action.player_id, tx, ty):
                            print(f">> [!] Zona de invocación inválida para el jugador {action.player_id}.")
                            return False

                # --- CASO C: UNIDADES ESTÁNDAR ---
                else:
                    if self.board.is_occupied(tx, ty):
                        print(f">> [!] La casilla ({tx}, {ty}) ya está ocupada.")
                        return False
                    if not self.validate_summon(action.player_id, tx, ty):
                        print(f">> [!] Zona de invocación inválida para el jugador {action.player_id}.")
                        return False
            
            return True

        if action.type.name == "PLAY_SPELL":
            card_index = action.payload.get('card_index')
            target = action.payload.get('target')
            
            player = self.get_current_player()
            if not (0 <= card_index < len(player.hand)):
                print(">> [!] Índice de carta inválido.")
                return False
                
            card = player.hand[card_index]
            
            # Busca primero los descuentos activos, posteriormente aplica el descuento de Crisby y luego el descuento de Dante Economista, aplicando la propiedad de coste 4 o menor de Crisby y solo para trucos de Dante Economista
            crisby_active = getattr(player, 'crisby_cost_reduction_active', False)
            d_economia_active = getattr(player, 'd_economia_cost_reduction_active', False)
            
            final_cost = int(card.cost)

            if crisby_active and card.cost <= 4: 
                final_cost = max(1, int(final_cost) - 1)

            if d_economia_active:
                final_cost = max(1, int(final_cost) - 1)
                
            if player.current_energy < final_cost:
                print(f">> [!] Energía insuficiente. Necesitas {card.cost}, tienes {player.current_energy}.")
                return False
            
            if target != 'G' and isinstance(target, tuple):
                tx, ty = target
                if not self.board.is_within_bounds(tx, ty):
                    print(">> [!] Objetivo fuera del tablero.")
                    return False

            return True

        if action.type.name == "MOVE":
            fx, fy = action.payload['from']
            tx, ty = action.payload['to']

            # 1. ¿Está dentro del mapa (0-4)?
            if not self.board.is_within_bounds(tx, ty):
                print(f">> [!] Fuera del tablero: ({tx}, {ty})")
                return False

            # 2. ¿Hay alguien en el origen?
            unit = self.board.get_unit_at(fx, fy)
            if not unit:
                print(f">> [!] No hay unidad en ({fx}, {fy})")
                return False

            # 2.5. Lobo (Cabeza Cono) (174) y Cuerpo Falso (183) no pueden moverse manualmente
            if int(getattr(unit, 'id', -1)) in (174, 183):
                print(f">> [!] {unit.name} no puede moverse de forma manual.")
                return False

            # 3. ¿La unidad ya se movió este turno?
            if getattr(unit, 'has_moved', False):
                print(f">> [!] {unit.name} ya se movió en este turno.")
                return False

            # 4. ¿La casilla de destino está ocupada?
            if self.board.is_occupied(tx, ty):
                can_crisby_push = False
                if int(getattr(unit, 'id', -1)) == 136:
                    occupant = self.board.get_unit_at(tx, ty)
                    if occupant and occupant.owner_id != unit.owner_id:
                        push_dir = 1 if occupant.owner_id == 1 else -1
                        push_x = tx + push_dir
                        push_y = ty
                        if self.board.is_within_bounds(push_x, push_y) and not self.board.is_occupied(push_x, push_y):
                            can_crisby_push = True
                if not can_crisby_push:
                    print(f">> [!] Casilla ({tx}, {ty}) ya está ocupada.")
                    return False

            # 5. ¿Tiene suficiente velocidad (Manhattan Distance)?
            dist = abs(fx - tx) + abs(fy - ty)
            effective_speed = self.get_effective_stats(unit)["speed"]
            if dist > effective_speed:
                print(f">> [!] {unit.name} no llega. Distancia: {dist}, Velocidad: {effective_speed}")
                return False
            
            # 6. ¿No tiene paralisis de algun tipo?
            if getattr(unit, 'immobile_turns', 0) > 0:
                print(">> [!] La unidad está inmovilizada")
                return False 

            # 7. ¿Es Margaret en turno impar?
            if int(getattr(unit, "id", -1)) == 78 and self.turn_number % 2 != 0:
                print(f">> [!] {unit.name} no se puede mover. Es turno impar y es Margaret. (Esta comiendo o durmiendo)")
                return False 

            # 8. Joel Hombre Arácnido (101) anclado: enemigos no pueden ocupar casillas superiores o inferiores
            enemy_id = 1 - unit.owner_id
            for u in self.board.get_all_units(enemy_id):
                if int(u.id) == 101 and getattr(u, 'is_anchored', False):
                    if tx == u.pos_x and abs(ty - u.pos_y) == 1:
                        print(f">> [!] Casilla ({tx}, {ty}) bloqueada por Joel (Hombre Arácnido) anclado en ({u.pos_x}, {u.pos_y}).")
                        return False

            return True

        elif action.type.name == "END_TURN":
            self._end_turn()
            return True
        
        if action.type.name == "ATTACK":
            fx, fy = action.payload['from']
            attacker = self.board.get_unit_at(fx, fy)
            
            if action.payload['target'] == 'B':
                tx = 'B'
                ty = None
                target = None
            else:
                tx, ty = action.payload['target']
                target = self.board.get_unit_at(tx, ty)

            # 1. ¿Existe el atacante?
            if not attacker:
                print(">> [!] Atacante inexistente.")
                return False

            if getattr(attacker, 'card_type', '') != 'unit' or not hasattr(attacker, 'health'):
                print(f">> [!] {attacker.name} no es una unidad que pueda atacar.")
                return False

            if attacker.owner_id != action.player_id:
                print(">> [!] No puedes ordenar atacar a una unidad que no es tuya.")
                return False

            if int(attacker.id) in (93, 183):
                print(f">> [!] {attacker.name} no puede declarar ataques.")
                return False

            # 3. ¿Ya atacó?
            if getattr(attacker, 'has_attacked', False):
                if int(attacker.id) == 120 and getattr(attacker, 'attacks_made', 1) < 2:
                    pass
                else:
                    print(f">> [!] {attacker.name} ya agotó su ataque este turno.")
                    return False

            if getattr(attacker, 'immobile_turns', 0) > 0:
                print(">> [!] La unidad está inmovilizada y no puede atacar")
                return False

            if tx == 'B':
                # Ataque a la base enemiga
                if action.player_id == 0:
                    if fx not in [4, 5]:
                        print(">> [!] Debes estar en la columna 4 o 5 para atacar la Base Enemiga.")
                        return False
                    dist = max(abs(fx - 6), 0)
                    eff_range = self.get_effective_stats(attacker)["range_atk"]
                    if dist > eff_range:
                        print(f">> [!] La base está fuera de rango. Rango: {eff_range}")
                        return False
                elif action.player_id == 1:
                    if fx not in [0, 1]:
                        print(">> [!] Debes estar en la columna 0 o 1 para atacar la Base Enemiga.")
                        return False
                    dist = max(abs(fx - (-1)), 0)
                    eff_range = self.get_effective_stats(attacker)["range_atk"]
                    if dist > eff_range:
                        print(f">> [!] La base está fuera de rango. Rango: {eff_range}")
                        return False
                return True

            target = self.board.get_unit_at(tx, ty)
            if not target:
                print(">> [!] Blanco inexistente.")
                return False

            if getattr(target, 'card_type', '') != 'unit' or not hasattr(target, 'health'):
                print(f">> [!] {target.name} no puede ser objetivo de ataques.")
                return False

            if target.owner_id == action.player_id:
                print(">> [!] ¡Fuego amigo! No puedes atacar a tus aliados.")
                return False

            # 4. ¿Está en rango (Manhattan)?
            dist = abs(fx - tx) + abs(fy - ty)
            eff_range = self.get_effective_stats(attacker)["range_atk"]
            if dist > eff_range:
                print(f">> [!] Objetivo fuera de rango. Distancia: {dist}, Rango: {eff_range}")
                return False

            # ID 173: Isidora (Inmune si tiene aliados adyacentes)
            if int(target.id) in (173,):
                if any(
                    self.board.get_unit_at(nx, ny) and self.board.get_unit_at(nx, ny).owner_id == target.owner_id
                    for nx, ny in self.board.get_neighbors(tx, ty)
                ):
                    print(">> [!] Isidora no puede ser objetivo de ataques mientras tenga aliados adyacentes.")
                    return False 

            if dist > 1 and ("Danza" in target.groups or "Alianza Azulada" in target.groups):
                # Buscar si Ale (11) o Ale Alianza Azulada (108) está adyacente al defensor
                for nx, ny in self.board.get_neighbors(tx, ty):
                    vecino = self.board.get_unit_at(nx, ny)
                    if vecino and int(vecino.id) in (11, 108):
                        print(f">> [!] {target.name} está protegido de ataques a distancia por {vecino.name}.")
                        return False 
            return True
        # --- VALIDACIÓN PARA ACTIVAR HABILIDADES MANUALES ---
        if action.type.name == "ACTIVATE_ABILITY":
            fx, fy = action.payload['from']
            unit = self.board.get_unit_at(fx, fy)
            
            # 1. ¿Existe la unidad en esa casilla?
            if not unit:
                print(f">> [!] No hay ninguna unidad en ({fx}, {fy}) para activar una habilidad.")
                return False
                
            # 2. ¿La unidad es del jugador que intenta activarla?
            if int(unit.owner_id) != int(action.player_id):
                print(f">> [!] No puedes activar la habilidad de una unidad enemiga.")
                return False
                
            # 3. ¿Ya se usó la habilidad de esta unidad en este turno?
            if getattr(unit, 'ability_used_this_turn', False):
                print(f">> [!] {unit.name} ya usó su habilidad activa en este turno.")
                return False

            # 4. Cooldown de fusión / separación (Caporal 117-119)
            if getattr(unit, 'fuse_cooldown', 0) > 0 and int(unit.id) in (117, 118, 119):
                print(f">> [!] {unit.name} tiene un cooldown de {unit.fuse_cooldown} turno(s) para fusionarse/separarse.")
                return False

            # 5. Ariana & Margarita (176): solo 1 Zona Foco por turno (compartido entre ataque y activa)
            if int(unit.id) == 176 and getattr(unit, 'zona_foco_used_this_turn', False):
                print(f">> [!] {unit.name} ya proyectó una Zona Foco en este turno.")
                return False

            # 6. Nico (25): no activable si ya está inmóvil
            if int(unit.id) == 25 and getattr(unit, 'immobile_turns', 0) > 0:
                print(f">> [!] {unit.name} no puede activar su habilidad mientras esté inmóvil.")
                return False

            # 7. Crisby Airsoft (59): no activable si ya se movió
            if int(unit.id) == 59 and getattr(unit, 'has_moved', False):
                print(f">> [!] {unit.name} no puede activar su habilidad después de moverse.")
                return False

            # 8. Stefano (12): requiere más de 1 PV para sacrificar
            if int(unit.id) == 12 and getattr(unit, 'health', 0) <= 1:
                print(f">> [!] {unit.name} no tiene suficiente vida para activar su habilidad.")
                return False
                
            return True
            
        return False
    
    def apply_action(self, action: Action) -> bool:
        evolutioncompleted = False
        
        if not self.validate_action(action):
            return False

        if action.type.name == "CANCEL_ABILITY":
            self.pending_ability = None
            print(">> [!] Habilidad cancelada.")
            return True
            
        if action.type.name == "RESOLVE_ABILITY":
            from src.domain.ability_manager import AbilityManager
            old_pending = self.pending_ability
            result = AbilityManager.resolve_pending_ability(self, action.payload)
            # Solo limpiar si la resolución fue exitosa y la habilidad pendiente NO cambió
            if result and self.pending_ability == old_pending:
                self.pending_ability = None
            return result

        if action.type.name == "PLAY_CARD":
            from src.domain.ability_manager import AbilityManager

            card_index = action.payload['card_index']
            tx, ty = action.payload.get('to', (-1, -1))
            
            player = self.get_current_player()
            card = player.hand[card_index]

            crisby_active = getattr(player, 'crisby_cost_reduction_active', False)
            if crisby_active and card.cost <= 4:
                final_cost = max(1, int(card.cost) - 1)
                player.crisby_cost_reduction_active = False
            else:
                final_cost = int(card.cost)

            card = player.hand.pop(card_index)
            player.current_energy -= final_cost
            
            if card.card_type.lower() == 'unit':
                dual_pairs = self.DUAL_PAIRS
                evolution = self.EVOLUTIONS
                card_id_int = int(card.id)

                # --- 1. CASO FUSIÓN DUAL ---
                if card_id_int in dual_pairs:
                    id_a, id_b, name_a, name_b = dual_pairs[card_id_int]
                    pos_a = None
                    pos_b = None
                    for y in range(self.board.height):
                        for x in range(self.board.width):
                            u = self.board.get_unit_at(x, y)
                            if u and int(u.owner_id) == int(player.id):
                                u_card_id = int(getattr(u, 'card_id', getattr(u, 'id', 0)))
                                if u_card_id == id_a and pos_a is None:
                                    pos_a = (x, y)
                                elif u_card_id == id_b and pos_b is None:
                                    pos_b = (x, y)

                    if pos_a:
                        self.board.remove_unit(pos_a[0], pos_a[1])
                        print(f">> [Sacrificio Dual] {name_a} eliminada en {pos_a}")
                        
                    if pos_b:
                        self.board.remove_unit(pos_b[0], pos_b[1])
                        print(f">> [Sacrificio Dual] {name_b} eliminada en {pos_b}")

                # --- 2. CASO EVOLUCIÓN ---
                elif card_id_int in evolution:
                    precursor_id, precursor_name = evolution[card_id_int]
                    target_unit = self.board.get_unit_at(tx, ty)

                    # Si hay una unidad en la casilla de destino y coincide con el precursor aliado:
                    if target_unit and int(getattr(target_unit, 'card_id', getattr(target_unit, 'id', 0))) == precursor_id:
                        self.board.remove_unit(tx, ty)
                        evolutioncompleted = True
                        
                        
                        print(f">> [EVOLUCIÓN] ¡{player.name} evolucionó a {precursor_name} en {card.name}!")
                        

                # --- 3. INVOCACIÓN EN TABLERO ---
                card.owner_id = int(player.id)
                self.board.set_unit_at(tx, ty, card)
                print(f">> ¡{player.name} invocó a {card.name} en ({tx}, {ty})!")

                # --- 4. DISPARAR HABILIDAD DE ENTRADA (On Enter) ---
                if evolutioncompleted:
                    card.evolution = True
                    AbilityManager.trigger_on_evolve(card, self)
                    
                AbilityManager.trigger_on_enter(card, self)

                if card.rarity == "Excelencia":
                    self.excelenciaactive += 1

                # Efectos pasivos de Entornos al invocar
                if getattr(self, 'active_environment', None):
                    env_id = int(self.active_environment.card.id)
                    card_tags = str(getattr(card, 'groups', '')).lower()
                    if env_id == 52: # Zona de Juegos (+4 PV Max Health, +1 ATK)
                        if 'jackpots' in card_tags or int(card.id) in (22, 106):
                            card.max_health += 4
                            card.health += 4
                            card.attack += 1
                            print(f">> [Zona de Juegos] ¡{card.name} obtiene +4 de Vida Máxima y +1 de Ataque al invocarse! (ATK: {card.attack}, Vida actual: {card.health})")
                    elif env_id == 133: # Taller de Artes (+2 ATK y +2 PV)
                        if 'artista' in card_tags:
                            card.attack += 2
                            card.max_health += 2
                            card.health += 2
                            print(f">> [Taller de Artes] ¡{card.name} obtiene +2 de Ataque y +2 de Vida al invocarse! (ATK: {card.attack}, Vida: {card.health})")
                    elif env_id == 134: # Gimnasio (+2 PV Max Health)
                        if 'deportistas' in card_tags:
                            card.max_health += 2
                            card.health += 2
                            print(f">> [Gimnasio] ¡{card.name} obtiene +2 de Vida Máxima al invocarse! (Vida actual: {card.health})")
                    elif env_id == 166: # Recinto Militar (+3 PV Max Health, +2 ATK)
                        if 'ex-estudiantes' in card_tags or int(card.id) in (22, 106):
                            card.max_health += 3
                            card.health += 3
                            card.attack += 2
                            print(f">> [Recinto Militar] ¡{card.name} obtiene +3 de Vida Máxima y +2 de Ataque al invocarse! (ATK: {card.attack}, Vida: {card.health})")
                
                # Presencia de Isidora (173): Todos los aliados reciben +3 PV de Vida Máxima
                if any(int(u.id) == 173 for u in self.board.get_all_units(player.id) if u is not card):
                    card.max_health += 3
                    card.health += 3
                    print(f">> [Isidora] ¡{card.name} obtiene +3 PV de Vida Máxima por la presencia de Isidora!")
                        
            elif card.card_type.lower() in ('environment', 'building'):
                from domain.environment import Environment
                self.active_environment = Environment(card, player.id)
                print(f">> ¡El entorno ha cambiado a {card.name}!")
            else:
                print(f">> ¡{player.name} jugó la carta {card.name}!")
        
        if action.type.name == "PLAY_SPELL":
            # 1. Recuperar índices y datos
            card_index = action.payload['card_index']
            target = action.payload.get('target') 
            player = self.get_current_player()
            
            # 2. VALIDACIÓN (Para evitar que la IA juegue cartas que no tiene)
            if card_index < 0 or card_index >= len(player.hand):
                print(f">> [!] ERROR: Índice de carta inválido: {card_index}")
                return False

            card = player.hand[card_index]

            crisby_active = getattr(player, 'crisby_cost_reduction_active', False)
            d_economia_active = getattr(player, 'd_economia_cost_reduction_active', False)
            
            final_cost = int(card.cost)
            if crisby_active and card.cost <= 4: 
                final_cost = max(1, int(final_cost) - 1)
                player.crisby_cost_reduction_active = False
            if d_economia_active:
                final_cost = max(1, int(final_cost) - 1)
                player.d_economia_cost_reduction_active = False

            # 3. Consumir carta y energía
            card = player.hand.pop(card_index)
            player.current_energy -= final_cost
            print(f">> ¡{player.name} lanzó el hechizo {card.name}!")

            # 4. EJECUTAR EL EFECTO
            from src.domain.ability_manager import AbilityManager
            success = AbilityManager.execute_spell(card, target, self)
            
            if success:
                print(f">> [Hechizo]: Efecto de {card.name} aplicado.")
                # Entorno 132: Laboratorio de Computación
                if getattr(self, 'active_environment', None) and int(self.active_environment.card.id) == 132:
                    if getattr(self.active_environment, 'owner_id', None) == action.player_id:
                        has_tec = any('tecnológico' in str(getattr(u, 'groups', '')).lower() or 'tecnologico' in str(getattr(u, 'groups', '')).lower()
                                      or int(u.id) in (22, 106) for u in self.board.get_all_units(action.player_id))
                        if has_tec:
                            player.current_energy += 1
                            print(f">> [Laboratorio de Computación] ¡Recuperas +1 de energía! (Energía actual: {player.current_energy})")

                # Tammy (Vestido Chino) (169): La primera vez en cada turno que juegues un Truco
                for u in self.board.get_all_units(action.player_id):
                    if int(u.id) == 169 and not getattr(u, 'truco_buff_used_this_turn', False):
                        u.truco_buff_used_this_turn = True
                        u.temporary_buffs.append({'type': 'attack', 'amount': 2, 'duration': 1})
                        c_tags = str(getattr(card, 'groups', '')).lower()
                        if 'placeholder' in c_tags or int(card.id) in (22, 106):
                            u.temporary_buffs.append({'type': 'speed', 'amount': 1, 'duration': 1})
                        print(f">> [Tammy Vestido Chino] ¡Gana bono por jugar un Truco este turno! (+2 ATK)")
                return True
            else:
                print(f">> [!] El hechizo {card.name} falló. Devolviendo energía y carta.")
                player.current_energy += final_cost
                player.hand.insert(card_index, card)
                return False

        if action.type.name == "MOVE":
            fx, fy = action.payload['from']
            tx, ty = action.payload['to']
            
            # Realizamos el movimiento en el tablero
            unit = self.board.get_unit_at(fx, fy)

            # Mecánica Crisby Caballo (ID 136): Puede moverse sobre casilla ocupada por tropa enemiga, empujándola 1 casilla hacia atrás e inmovilizándola 1 turno
            if int(getattr(unit, 'id', -1)) == 136 and self.board.is_occupied(tx, ty):
                occupant = self.board.get_unit_at(tx, ty)
                if occupant and occupant.owner_id != unit.owner_id:
                    push_dir = 1 if occupant.owner_id == 1 else -1
                    push_x = tx + push_dir
                    push_y = ty
                    if self.board.is_within_bounds(push_x, push_y) and not self.board.is_occupied(push_x, push_y):
                        self.board.move_unit(tx, ty, push_x, push_y)
                        occupant.immobile_turns = max(getattr(occupant, 'immobile_turns', 0), 1)
                        print(f">> [Crisby Caballo] ¡Empuja a {occupant.name} a ({push_x}, {push_y}) e inmoviliza por 1 turno!")
            
            # Mecánica Nico Cóndor (ID 85): Inflige 4 de daño a los enemigos que sobrevuela
            if int(unit.id) == 85:
                passed_coords = set()
                cur_x, cur_y = fx, fy
                step_x = 1 if tx > fx else (-1 if tx < fx else 0)
                step_y = 1 if ty > fy else (-1 if ty < fy else 0)
                while cur_x != tx:
                    cur_x += step_x
                    if (cur_x, cur_y) != (tx, ty):
                        passed_coords.add((cur_x, cur_y))
                while cur_y != ty:
                    cur_y += step_y
                    if (cur_x, cur_y) != (tx, ty):
                        passed_coords.add((cur_x, cur_y))
                
                for px, py in passed_coords:
                    enemy_on_path = self.board.get_unit_at(px, py)
                    if enemy_on_path and enemy_on_path.owner_id != unit.owner_id:
                        print(f">> [Nico Cóndor] ¡Vuela sobre {enemy_on_path.name} e inflige 4 de daño!")
                        murio = enemy_on_path.take_damage(4, self)
                        if action.player_id == 0:
                            try:
                                from src.domain.mission_manager import MissionManager
                                MissionManager.track_damage(0, 4, getattr(unit, 'groups', ''))
                                if murio:
                                    MissionManager.track_kill(0, getattr(unit, 'groups', ''), getattr(enemy_on_path, 'groups', ''))
                            except Exception:
                                pass
                        if murio:
                            print(f">> ¡{enemy_on_path.name} ha sido derrotado por el sobrevuelo de Nico Cóndor!")
                            if enemy_on_path.rarity == "Excelencia":
                                self.excelenciaactive -= 1
                            self.board.remove_unit(px, py)

            self.board.move_unit(fx, fy, tx, ty)
            
            # Marcamos la unidad como "ya movida"
            unit.has_moved = True
            if getattr(unit, 'has_first_move_buff', False):
                unit.has_first_move_buff = False
            print(f">> {unit.name} se movió a ({tx}, {ty})")

            # Naty (Gallinita Ciega) (93): cuando un enemigo se mueve a o desde una casilla adyacente (1 vez por enemigo por turno)
            for naty in list(self.board.get_all_units(1 - unit.owner_id)):
                if int(naty.id) == 93 and naty.health > 0 and unit.health > 0:
                    adj_from = max(abs(fx - naty.pos_x), abs(fy - naty.pos_y)) <= 1
                    adj_to = max(abs(tx - naty.pos_x), abs(ty - naty.pos_y)) <= 1
                    if adj_from or adj_to:
                        if not hasattr(naty, 'naty_gallinita_hit_ids'):
                            naty.naty_gallinita_hit_ids = set()
                        u_key = id(unit)
                        if u_key not in naty.naty_gallinita_hit_ids:
                            naty.naty_gallinita_hit_ids.add(u_key)
                            naty_dmg = self.get_effective_stats(naty)["attack"]
                            print(f">> [Naty Gallinita Ciega] ¡{unit.name} se movió junto a {naty.name} y recibe {naty_dmg} de daño!")
                            murio_naty = unit.take_damage(naty_dmg, self, source="naty_counter", attacker=naty)
                            if murio_naty:
                                if unit.rarity == "Excelencia":
                                    self.excelenciaactive -= 1
                                self.board.remove_unit(tx, ty)
                                break

        elif action.type.name == "ATTACK":
            fx, fy = action.payload['from']
            attacker = self.board.get_unit_at(fx, fy)
            self.current_attacker = attacker
            attacker.attacks_made = getattr(attacker, 'attacks_made', 0) + 1
            if attacker.attacks_made >= (2 if int(attacker.id) == 120 else 1):
                attacker.has_attacked = True

            # Ami (Reina) (107) Evolucionada: Antes de declarar un ataque, todos los aliados ganan +1 de Ataque este turno
            if int(attacker.id) == 107 and getattr(attacker, 'evolution', False):
                for ally_u in self.board.get_all_units(attacker.owner_id):
                    ally_u.temporary_buffs.append({"type": "attack", "amount": 1, "duration": 1})
                print(f">> [Ami Reina Evolucionada] ¡Todos los aliados ganan +1 de Ataque antes del ataque!")
            
            effective_attack = self.get_effective_stats(attacker)["attack"]
            
            if action.payload['target'] == 'B':
                tx = 'B'
                ty = None
            else:
                tx, ty = action.payload['target']
            
            if tx == 'B':
                # Emi & Sofi (159): Al declarar ataque, restaura 2 PV a unidades aliadas adyacentes
                if int(attacker.id) == 159:
                    for nx, ny in self.board.get_neighbors(fx, fy):
                        adj = self.board.get_unit_at(nx, ny)
                        if adj and adj.owner_id == attacker.owner_id:
                            adj.heal(2, self)

                enemy_id = 1 - action.player_id
                enemy = self.players[enemy_id]
                
                # Chequeo pasiva Emi & Richi (ID 86) del defensor
                # "Mientras esta unidad esté en juego, cualquier daño que vaya a recibir la Base se reduce en 5. Si la Base recibe daño de todas formas, esta unidad gana +1 de ataque permanentemente."
                damage_to_base = effective_attack
                demonios_units = [u for u in self.board.get_all_units(enemy_id) if int(u.id) == 86]
                if demonios_units:
                    damage_to_base = max(0, damage_to_base - 5)
                    print(f">> [Emi & Richi] ¡El daño a la base se redujo en 5! (Daño final: {damage_to_base})")
                    if damage_to_base > 0:
                        for d_unit in demonios_units:
                            d_unit.attack += 1
                            print(f">> [Emi & Richi] ¡{d_unit.name} gana +1 de ataque permanente por el daño recibido en la Base! (Ataque actual: {d_unit.attack})")
                
                enemy.health -= damage_to_base
                print(f">>> ¡{attacker.name} ataca la Base Enemiga y causa {damage_to_base} de daño! (Vida enemiga: {enemy.health}) <<<")
                
                # --- EVENT TRACKING: DAÑO A BASE ---
                if action.player_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_damage(0, damage_to_base, getattr(attacker, 'groups', ''))
                    except Exception as e:
                        print(f"[!] Error en tracking de misiones (Daño Base): {e}")
            else:
                target = self.board.get_unit_at(tx, ty)
                
                # Emi & Sofi (159): Al declarar ataque, restaura 2 PV a unidades aliadas adyacentes
                if int(attacker.id) == 159:
                    for nx, ny in self.board.get_neighbors(fx, fy):
                        adj = self.board.get_unit_at(nx, ny)
                        if adj and adj.owner_id == attacker.owner_id:
                            adj.heal(2, self)

                # Daniela (Muñeca Diabólica) (155): El primer ataque contra cada unidad enemiga inflige +4 de daño adicional
                atk_damage = effective_attack
                dist_atk = abs(fx - tx) + abs(fy - ty)

                # Daniela (15) / Daniela Dermapatch (129): +2 / +3 al atacar a la unidad enemiga con más PV en el tablero
                if int(attacker.id) in (15, 129):
                    enemies_board = self.board.get_all_units(1 - attacker.owner_id)
                    if enemies_board:
                        max_enemy_hp = max(e.health for e in enemies_board)
                        if target.health >= max_enemy_hp:
                            bonus_d = 3 if int(attacker.id) == 129 else 2
                            atk_damage += bonus_d
                            print(f">> [{attacker.name}] ¡Ataca al enemigo con más PV ({target.health}) y gana +{bonus_d} de Ataque en este ataque!")

                # Melsizis (Ping Pong) (120) Evolucionada: +4 de daño al golpear a Rango 2 o más
                if int(attacker.id) == 120 and getattr(attacker, 'evolution', False) and dist_atk >= 2:
                    atk_damage += 4
                    print(f">> [Melsizis Ping Pong - Evolución] ¡Golpe a distancia ({dist_atk}) inflige +4 de daño!")

                if int(attacker.id) == 155:
                    if not hasattr(attacker, 'daniela_attacked_targets'):
                        attacker.daniela_attacked_targets = set()
                    t_key = id(target)
                    if t_key not in attacker.daniela_attacked_targets:
                        attacker.daniela_attacked_targets.add(t_key)
                        atk_damage += 4
                        print(f">> [Daniela Muñeca Diabólica] ¡Primer ataque contra {target.name} inflige +4 de daño adicional! (Ataque: {atk_damage})")

                # Check for Vampira Lifesteal
                margaritas = [u for u in self.board.get_all_units(action.player_id) if int(u.id) == 91]
                is_unblockable = (int(attacker.id) == 172)
                
                health_before = target.health
                # Aplicar daño
                murió = target.take_damage(atk_damage, self, source="attack", attacker=attacker, unblockable=is_unblockable)
                damage_dealt = max(0, health_before - target.health) if not murió else health_before
                
                if margaritas and damage_dealt > 0:
                    import math
                    heal = math.ceil(damage_dealt / 2)
                    friendly_base = self.players[action.player_id]
                    if friendly_base.health < 80:
                        old_hp = friendly_base.health
                        friendly_base.health = min(80, friendly_base.health + heal)
                        print(f">> [Margarita Vampira] ¡El ataque recupera {friendly_base.health - old_hp} PV a la Base aliada! (Vida Base: {friendly_base.health}/80)")
                        
                if int(attacker.id) == 126 and murió:
                    friendly_base = self.players[action.player_id]
                    old_hp = friendly_base.health
                    friendly_base.health = min(80, friendly_base.health + 3)
                    print(f">> [Richi Dermapatch] ¡Al derrotar a un enemigo, restaura {friendly_base.health - old_hp} PV a la Base aliada! (Vida Base: {friendly_base.health}/80)")

                if int(attacker.id) == 90 and murió:
                    excess = atk_damage - health_before
                    if excess > 0:
                        enemy_id = 1 - action.player_id
                        self.players[enemy_id].health -= excess
                        print(f">> [Dante Slasher] ¡Inflige {excess} de daño extra a la base rival por daño excedente!")
                        
                if int(attacker.id) == 92 and not murió:
                    target.temporary_buffs.append({"type": "cant_heal", "duration": 2})
                    print(f">> [Helen Payasa] ¡{target.name} no podrá curarse por 2 turnos!")
                    
                if int(attacker.id) == 116 and not murió:
                    target.temporary_buffs.append({"type": "attack", "amount": -3, "duration": 1})
                    print(f">> [Ariana Rapera] ¡Reduce el ataque de {target.name} en 3!")

                # Carta 162: Diego S. (Mojados) - Aplica estado Mojado por 1 turno
                if int(attacker.id) == 162 and not murió:
                    target.wet_turns = 1
                    print(f">> [Diego S. Mojados] ¡Aplica estado Mojado a {target.name} por 1 turno!")

                # Carta 172: Yotnier & Joel (Quemadores) - Al eliminar, lanzamiento adicional de 8 de daño en rango
                if int(attacker.id) == 172 and murió:
                    eff_r = self.get_effective_stats(attacker)["range_atk"]
                    candidates = [
                        u for u in self.board.get_all_units(1 - attacker.owner_id)
                        if u is not target and (abs(u.pos_x - fx) + abs(u.pos_y - fy)) <= eff_r
                    ]
                    if candidates:
                        extra_target = candidates[0]
                        print(f">> [Yotnier & Joel Quemadores] ¡Lanzamiento adicional inflige 8 de daño a {extra_target.name}!")
                        ex_died = extra_target.take_damage(8, self, source="attack", attacker=attacker, unblockable=True)
                        if ex_died:
                            if extra_target.rarity == "Excelencia":
                                self.excelenciaactive -= 1
                            self.board.remove_unit(extra_target.pos_x, extra_target.pos_y)

                # Carta 176: Ariana & Margarita (Teatrales) - Al atacar, proyecta Zona Foco sobre la casilla objetivo (1/turno)
                if int(attacker.id) == 176 and not getattr(attacker, 'zona_foco_used_this_turn', False):
                    attacker.zona_foco_used_this_turn = True
                    self.focus_zones.append({
                        'pos': (tx, ty),
                        'owner_id': attacker.owner_id,
                        'turns_remaining': 2
                    })
                    print(f">> [Ariana & Margarita - Zona Foco] ¡Proyecta una Zona Foco en ({tx}, {ty}) por 2 turnos!")

                # ID 140: Crisby (Bunker de guerra)
                # Al declarar un ataque, inflige su Ataque al objetivo principal y 4 de daño en área a todas las unidades enemigas adyacentes al objetivo.
                if int(attacker.id) == 140 and tx != 'B':
                    for nx, ny in self.board.get_neighbors(tx, ty):
                        adj_u = self.board.get_unit_at(nx, ny)
                        if adj_u and adj_u.owner_id != attacker.owner_id and adj_u is not target:
                            adj_died = adj_u.take_damage(4, self)
                            print(f">> [Crisby Bunker de Guerra] ¡Inflige 4 de daño en área a {adj_u.name} en ({nx}, {ny})!")
                            if action.player_id == 0:
                                try:
                                    from src.domain.mission_manager import MissionManager
                                    MissionManager.track_damage(0, 4, getattr(attacker, 'groups', ''))
                                    if adj_died:
                                        MissionManager.track_kill(0, getattr(attacker, 'groups', ''), getattr(adj_u, 'groups', ''))
                                except Exception:
                                    pass
                            if adj_died:
                                print(f">>> ¡{adj_u.name} ha sido derrotado por el daño en área! <<<")
                                if adj_u.rarity == "Excelencia":
                                    self.excelenciaactive -= 1
                                self.board.remove_unit(nx, ny)
                    
                dist = abs(fx - tx) + abs(fy - ty)
                if int(attacker.id) == 112 and dist >= 2 and not murió:
                    step_x = 1 if fx > tx else (-1 if fx < tx else 0)
                    step_y = 1 if fy > ty else (-1 if fy < ty else 0)
                    nx, ny = tx + step_x, ty + step_y
                    if self.board.is_within_bounds(nx, ny) and not self.board.is_occupied(nx, ny):
                        self.board.move_unit(tx, ty, nx, ny)
                        tx, ty = nx, ny
                        target = self.board.get_unit_at(tx, ty)
                    target.immobile_turns = max(getattr(target, 'immobile_turns', 0), 1)
                    print(f">> [José Pelea] ¡Atrae a su objetivo y lo inmoviliza!")
                
                # --- EVENT TRACKING: DAÑO A UNIDAD Y BAJAS ---
                if action.player_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_damage(0, effective_attack, getattr(attacker, 'groups', ''))
                        if murió:
                            MissionManager.track_kill(0, getattr(attacker, 'groups', ''), getattr(target, 'groups', ''))
                    except Exception as e:
                        print(f"[!] Error en tracking de misiones (Ataque): {e}")
                        
                if murió:
                    print(f">>> ¡{target.name} ha sido derrotado! <<<")
                    
                    if target.rarity == "Excelencia":
                        self.excelenciaactive -= 1
                        
                    self.board.remove_unit(tx, ty)
                    
                    # Chequeo de buff "draw_on_kill"
                    if hasattr(attacker, 'temporary_buffs'):
                        for buff in attacker.temporary_buffs:
                            if buff.get('type') == 'draw_on_kill':
                                self.draw_card(self.players[attacker.owner_id])
                                break
            attacker.on_attack(self)
            
            # Naty Gallinita Ciega (93) extra attack
            if tx != 'B':
                for nx, ny in self.board.get_neighbors(fx, fy):
                    adj_ally = self.board.get_unit_at(nx, ny)
                    if adj_ally and int(adj_ally.id) == 93 and not getattr(adj_ally, 'has_attacked', False):
                        target_now = self.board.get_unit_at(tx, ty)
                        if target_now and (abs(nx - tx) + abs(ny - ty)) <= 1:
                            print(f">> [Naty Gallinita Ciega] ¡Ataca automáticamente a {target_now.name}!")
                            adj_ally.has_attacked = True
                            if target_now.take_damage(self.get_effective_stats(adj_ally)["attack"], self):
                                self.board.remove_unit(tx, ty)
            self.current_attacker = None
        
        elif action.type.name == "ACTIVATE_ABILITY":
            fx, fy = action.payload['from']
            unit = self.board.get_unit_at(fx, fy)

            if unit:
                print(f">> [DEBUG] Intentando activar habilidad manual de {unit.name} (ID: {unit.id})")
                
                # =========================================================
                # 🔌 CABLE 2: ¡PUENTE DE ACTIVACIONES MANUALES!
                # =========================================================
                from src.domain.ability_manager import AbilityManager
                AbilityManager.trigger_on_activate(unit, self, payload=action.payload)
                # =========================================================
            else:
                print(f">> [!] No hay unidad en ({fx}, {fy}) para activar habilidad.")

        elif action.type.name == "END_TURN":
            self._end_turn()
        
        # Handle pending summons from on-death effects (Richi Discurso 99, Cerdo 105)
        pending_summon = getattr(self, '_pending_summon_on_death', None)
        if pending_summon:
            card = pending_summon['card']
            px, py = pending_summon['pos']
            if not self.board.is_occupied(px, py):
                self.board.set_unit_at(px, py, card)
                print(f">> [Invocación Post-Muerte] ¡{card.name} apareció en ({px}, {py})!")
            self._pending_summon_on_death = None

        # Check Win Condition after any action
        for p in self.players:
            if p.health <= 0:
                self.game_over = True
                winner = self.players[1 - p.id]
                print("\n" + "="*40)
                print(f" ¡VICTORIA PARA {winner.name.upper()}! ")
                print(f" La base de {p.name} ha sido destruida.")
                print("="*40 + "\n")
                break

        if self.excelenciaactive > 0: 
            AudioManager().play_bgm("bradinsky.ogg")
        else:
            AudioManager().play_bgm('tetrisjavasong.ogg')
        return True

        
    
    def _start_turn(self):
        current_player = self.get_current_player()
        
        # Robar carta al inicio del turno
        self.draw_card(current_player)

        # Carta 176: Resolver Zonas Foco al inicio de cada turno
        if getattr(self, 'focus_zones', None):
            for zone in list(self.focus_zones):
                zx, zy = zone['pos']
                z_owner = zone['owner_id']
                occupant = self.board.get_unit_at(zx, zy)
                if occupant:
                    if int(occupant.owner_id) != int(z_owner):
                        print(f">> [Zona Foco] ¡{occupant.name} en ({zx}, {zy}) recibe 3 de daño directo!")
                        died = occupant.take_damage(3, self, source="focus_zone")
                        if died:
                            if occupant.rarity == "Excelencia":
                                self.excelenciaactive -= 1
                            self.board.remove_unit(zx, zy)
                    else:
                        tags = str(getattr(occupant, 'groups', '')).lower()
                        bonus_atk = 2 if ('tralaleros' in tags or int(occupant.id) in (22, 106)) else 1
                        occupant.temporary_buffs = [
                            b for b in getattr(occupant, 'temporary_buffs', [])
                            if b.get('source') != 'focus_zone'
                        ]
                        occupant.temporary_buffs.append({
                            "type": "attack",
                            "amount": bonus_atk,
                            "duration": 1,
                            "source": "focus_zone",
                        })
                        if bonus_atk == 2:
                            healed = occupant.heal(2, self)
                            print(f">> [Zona Foco] ¡{occupant.name} (Tralaleros) gana +2 ATK y restaura {healed} PV!")
                        else:
                            print(f">> [Zona Foco] ¡{occupant.name} gana +1 ATK este turno!")

        # Entorno ID 177: Calles a Oscuras (Universal)
        if getattr(self, 'active_environment', None) and int(self.active_environment.card.id) == 177:
            for unit in list(self.board.get_all_units(self.current_player_id)):
                unit.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
                unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
                print(f">> [Calles a Oscuras] {unit.name} gana +2 ATK y +1 VEL este turno a cambio de 4 PV.")
                died = unit.take_damage(4, self, source="environment")
                if died:
                    if unit.rarity == "Excelencia":
                        self.excelenciaactive -= 1
                    self.board.remove_unit(unit.pos_x, unit.pos_y)
            
        # Llamar trigger_on_turn_start de AbilityManager
        try:
            from src.domain.ability_manager import AbilityManager
            for unit in list(self.board.get_all_units(self.current_player_id)):
                AbilityManager.trigger_on_turn_start(unit, self)
        except ImportError:
            pass

        # Entorno ID 135: El Casino
        if getattr(self, 'active_environment', None) and int(self.active_environment.card.id) == 135:
            if getattr(self.active_environment, 'owner_id', None) == self.current_player_id:
                nuevos = [u for u in self.board.get_all_units(self.current_player_id)
                          if 'nuevo' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)]
                if nuevos:
                    damaged_nuevos = sorted([u for u in nuevos if u.health < u.max_health], key=lambda u: u.health)
                    if damaged_nuevos:
                        for lowest in damaged_nuevos[:2]:
                            lowest.heal(4, self)
                            print(f">> [El Casino] Restaura 4 PV a {lowest.name} (Vida: {lowest.health}/{lowest.max_health}).")
                    else:
                        print(">> [El Casino] Todos los aliados Nuevos tienen la vida llena. ¡Robas 1 carta!")
                        self.draw_card(current_player)
        
    def _end_turn(self):
        # 1. Resetear el estado de todas las unidades antes de cambiar de jugador
        for y in range(self.board.height):
            for x in range(self.board.width):
                unit = self.board.get_unit_at(x, y)
                if unit:
                    unit.reset_turn_state(is_owner=(unit.owner_id == self.current_player_id))
                    
                    # 1.5. Decrementar duración de buffs temporales si la unidad pertenece al jugador que termina su turno
                    if unit.owner_id == self.current_player_id and hasattr(unit, 'temporary_buffs'):
                        buffs_to_keep = []
                        for buff in unit.temporary_buffs:
                            if buff.get('delay', 0) > 0:
                                buff['delay'] -= 1
                                buffs_to_keep.append(buff)
                            else:
                                buff['duration'] -= 1
                                if buff['duration'] > 0:
                                    buffs_to_keep.append(buff)
                        unit.temporary_buffs = buffs_to_keep

        # Pasiva de Fin de Turno: Martina & Rin Ángeles (ID 87)
        # "Al final de tu turno, restaura 2 PV a cada aliado adyacente. Además, si tu Base ha recibido daño durante ese turno, restaura 4 PV a tu Base."
        ending_player = self.get_current_player()
        for y in range(self.board.height):
            for x in range(self.board.width):
                unit_m_r = self.board.get_unit_at(x, y)
                if unit_m_r and int(unit_m_r.id) == 87 and unit_m_r.owner_id == ending_player.id:
                    # Siempre restaura 2 PV a cada aliado adyacente
                    for nx, ny in self.board.get_neighbors(x, y):
                        adj_ally = self.board.get_unit_at(nx, ny)
                        if adj_ally and adj_ally.owner_id == ending_player.id and getattr(ending_player, 'cant_heal_turns', 0) == 0:
                            if adj_ally.health < adj_ally.max_health:
                                adj_ally.health = min(adj_ally.max_health, adj_ally.health + 2)
                                print(f">> [Martina & Rin]: Cura 2 PV a {adj_ally.name} (Vida: {adj_ally.health}/{adj_ally.max_health}).")
                                if ending_player.id == 0:
                                    try:
                                        from src.domain.mission_manager import MissionManager
                                        MissionManager.track_heal(0, 2, getattr(adj_ally, 'groups', ''))
                                    except Exception:
                                        pass
                    # Además, si la Base ha recibido daño (< 80 PV)
                    if ending_player.health < 80:
                        heal_base = min(4, 80 - ending_player.health)
                        if heal_base > 0 and getattr(ending_player, 'cant_heal_turns', 0) == 0:
                            ending_player.health += heal_base
                            print(f">> [Martina & Rin]: Restaura {heal_base} PV a la Base (Vida Base: {ending_player.health}/80).")
                            if ending_player.id == 0:
                                try:
                                    from src.domain.mission_manager import MissionManager
                                    MissionManager.track_heal(0, heal_base, "Base")
                                except Exception:
                                    pass

        # Entorno ID 166: Recinto Militar (Restaura 2 PV a un Ex-estudiante si controlas 2 o más)
        if getattr(self, 'active_environment', None) and int(self.active_environment.card.id) == 166:
            if getattr(self.active_environment, 'owner_id', None) == ending_player.id:
                ex_est = [u for u in self.board.get_all_units(ending_player.id)
                          if 'ex-estudiantes' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)]
                if len(ex_est) >= 2:
                    damaged_ex = [u for u in ex_est if u.health < u.max_health]
                    if damaged_ex:
                        lowest_ex = min(damaged_ex, key=lambda u: u.health)
                        lowest_ex.heal(2, self)
                        print(f">> [Recinto Militar] Restaura 2 PV a {lowest_ex.name} (Vida: {lowest_ex.health}/{lowest_ex.max_health}).")

        # Decrementar penalización de curación
        current_p = self.get_current_player()
        if hasattr(current_p, 'cant_heal_turns') and current_p.cant_heal_turns > 0:
            current_p.cant_heal_turns -= 1         
        
        if hasattr(current_p, 'extra_damage_turns') and current_p.extra_damage_turns > 0:
            current_p.extra_damage_turns -= 1
        
        current_p.crisby_cost_reduction_active = False
        current_p.d_economia_cost_reduction_active = False

        # Decrementar duración de Zonas Foco al final de cada turno del creador (incluye el turno en que se invocó)
        if getattr(self, 'focus_zones', None):
            remaining_zones = []
            for zone in self.focus_zones:
                if int(zone['owner_id']) == int(self.current_player_id):
                    zone['turns_remaining'] -= 1
                if zone['turns_remaining'] > 0:
                    remaining_zones.append(zone)
                else:
                    print(f">> [Zona Foco] La Zona Foco en {zone['pos']} se ha disipado.")
            self.focus_zones = remaining_zones
        
        # 2. Cambiar de jugador
        self.current_player_id = 1 - self.current_player_id
        if self.current_player_id == getattr(self, 'first_player_id', getattr(self, 'coin_flip_winner', 0)):
            self.turn_number += 1
            self.turn += 1
        
        next_player = self.get_current_player()
        next_player.failed_spells_this_turn.clear()
            
        next_player.refresh_energy()
        print(f"\n--- Turno finalizado. Ahora es el turno de {next_player.name} ---")
        self._start_turn()

# Actualiza Git