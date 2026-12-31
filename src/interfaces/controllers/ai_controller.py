import random
import time
from domain.action import Action
from domain.action_type import ActionType


class AIController:
    def __init__(self, player_id, difficulty="HARD", delay=1.5):
        self.player_id = player_id
        self.difficulty = difficulty.upper()
        self.delay = delay
        self.turn_energy_spent = 0
        self.turn_cards_played = 0
        self.abilitiestried = 0
        self.failed_abilities_this_turn = set()  # Guarda coordenadas (x, y) de habilidades fallidas en el turno
        self._ability_attempts_this_turn = {}  # Freno por casilla para habilidades instantáneas (excluye Cutiño 63)

    def update_policy(self, result: str):
        """Stub para futura implementación de Reinforcement Learning."""
        pass

    def _get_forward_dir(self) -> int:
        """Devuelve +1 si el bot avanza hacia la derecha (player 0) o -1 hacia la izquierda (player 1)."""
        return 1 if self.player_id == 0 else -1

    def _get_effective_range(self, game_state, unit) -> int:
        try:
            stats = game_state.get_effective_stats(unit)
            if isinstance(stats, dict) and "range_atk" in stats:
                return stats["range_atk"]
        except Exception:
            pass
        return getattr(unit, 'range_atk', 1)

    def _log_and_return_action(self, action: Action, game_state) -> Action:
        if action.type != ActionType.END_TURN:
            if action.type == ActionType.PLAY_CARD:
                card_index = action.payload['card_index']
                card = game_state.players[self.player_id].hand[card_index]
                self.turn_cards_played += 1
                try:
                    cost = int(card.cost)
                except Exception:
                    cost = 0
                self.turn_energy_spent += cost
                detalle = f"Carta '{getattr(card, 'name', 'Desconocida')}' (Coste: {cost}) -> {action.payload.get('to')}"
            elif action.type == ActionType.PLAY_SPELL:
                card_index = action.payload['card_index']
                card = game_state.players[self.player_id].hand[card_index]
                self.turn_cards_played += 1
                try:
                    cost = int(card.cost)
                except Exception:
                    cost = 0
                self.turn_energy_spent += cost
                detalle = f"Hechizo '{getattr(card, 'name', 'Desconocido')}' -> {action.payload.get('target')}"
            elif action.type == ActionType.ATTACK:
                detalle = f"Ataque desde {action.payload.get('from')} a {action.payload.get('target')}"
            elif action.type == ActionType.MOVE:
                detalle = f"Movimiento de {action.payload.get('from')} a {action.payload.get('to')}"
            elif action.type == ActionType.ACTIVATE_ABILITY:
                coords = action.payload.get('from')
                if coords is not None:
                    key = tuple(coords)
                    self._ability_attempts_this_turn[key] = self._ability_attempts_this_turn.get(key, 0) + 1
                detalle = str(action.payload)
            else:
                detalle = str(action.payload)

            print(f">> [IA] [{action.type.name}]: {detalle}")
        else:
            print(f">> [IA] [Resumen de Turno]: Energía gastada: {self.turn_energy_spent}, Cartas jugadas: {self.turn_cards_played}")
            # RESET DE ESTADOS DE TURNO
            self.turn_energy_spent = 0
            self.turn_cards_played = 0
            self.abilitiestried = 0
            self.failed_abilities_this_turn.clear()
            self._ability_attempts_this_turn.clear()

        return action

    def get_action(self, game_state) -> Action:
        if self.delay > 0:
            time.sleep(self.delay)

        try:
            # 1. INTERCEPTAR HABILIDADES PENDIENTES EN RESOLUCIÓN
            if getattr(game_state, 'pending_ability', None):
                pending = game_state.pending_ability
                action = self._resolve_pending_ability_ai(game_state)
                if action.type == ActionType.CANCEL_ABILITY:
                    self.abilitiestried += 1
                    coords = pending.get('source_coords') or pending.get('unit_coords')
                    if coords:
                        self.failed_abilities_this_turn.add(tuple(coords))
                return self._log_and_return_action(action, game_state)

            # 2. OBTENER Y FILTRAR ACCIONES LEGALES
            legal_actions = self._get_all_legal_actions(game_state)

            if not legal_actions:
                return self._log_and_return_action(Action(ActionType.END_TURN, self.player_id, {}), game_state)

            if self.difficulty == "EASY":
                action = self._get_easy_action(legal_actions)
                return self._log_and_return_action(action, game_state)

            elif self.difficulty == "MEDIUM":
                action = self._get_medium_action(game_state, legal_actions)
                return self._log_and_return_action(action, game_state)

            elif self.difficulty == "HARD":
                action = self._get_hard_action(game_state, legal_actions)
                return self._log_and_return_action(action, game_state)

        except Exception as e:
            import traceback
            print(f">> [IA ERROR CRÍTICO] Excepción al decidir acción: {e}")
            traceback.print_exc()
            return self._log_and_return_action(Action(ActionType.END_TURN, self.player_id, {}), game_state)

        return self._log_and_return_action(Action(ActionType.END_TURN, self.player_id, {}), game_state)

    def _resolve_pending_ability_ai(self, game_state) -> Action:
        pending = game_state.pending_ability
        ability_name = pending.get('ability', '')
        forward = self._get_forward_dir()
        enemy_id = 1 - self.player_id

        # 1. encore: mover la unidad a una casilla adyacente tácticamente favorable
        if ability_name == 'encore':
            fx, fy = pending['unit_coords']
            unit = game_state.board.get_unit_at(fx, fy)
            best_tile = None
            best_score = -float('inf')
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                tx, ty = fx + dx, fy + dy
                if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                    score = self._evaluate_tile_position(game_state, unit, tx, ty) if unit else (tx - fx) * forward
                    if score > best_score:
                        best_score = score
                        best_tile = (tx, ty)
            if best_tile:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 2. daiaodama: hacer daño a un enemigo a rango 3 (priorizando remates)
        elif ability_name == 'daiaodama':
            fx, fy = pending['source_coords']
            ability_dmg = pending.get('damage', 2)
            best_target = None
            max_value = -1
            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    u = game_state.board.get_unit_at(x, y)
                    if u and u.owner_id == enemy_id:
                        dist = max(abs(fx - x), abs(fy - y))
                        if dist <= 3:
                            lethal_bonus = 50.0 if u.health <= ability_dmg else 0.0
                            val = u.attack * 2 + u.health + lethal_bonus
                            if val > max_value:
                                max_value = val
                                best_target = (x, y)
            if best_target:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_target})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 3. josefa_a: escudo a un aliado valioso o en peligro
        elif ability_name == 'josefa_a':
            best_target = None
            best_score = -float('inf')
            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    u = game_state.board.get_unit_at(x, y)
                    if u and u.owner_id == self.player_id:
                        danger_bonus = 12.0 if u.health <= 3 else 0.0
                        score = (u.attack * 2.5) + danger_bonus + (u.health * 0.5)
                        if score > best_score:
                            best_score = score
                            best_target = (x, y)
            if best_target:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_target})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 4 y 9. kapsi_retreat / chino_quemadas: retroceder hacia su propia base y alejarse de enemigos
        elif ability_name in ('kapsi_retreat', 'chino_quemadas'):
            fx, fy = pending['unit_coords']
            speed = 1 if ability_name == 'kapsi_retreat' else pending.get('speed', 1)
            retreat_dir = -forward
            best_tile = None
            best_score = -float('inf')

            for dx in range(-speed, speed + 1):
                for dy in range(-speed, speed + 1):
                    dist = abs(dx) + abs(dy) if ability_name == 'chino_quemadas' else max(abs(dx), abs(dy))
                    if 0 < dist <= speed:
                        tx, ty = fx + dx, fy + dy
                        if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                            # Premiar retroceso hacia base propia + distancia mínima a enemigos cercanos
                            min_enemy_dist = 10
                            for ey in range(game_state.board.height):
                                for ex in range(game_state.board.width):
                                    eu = game_state.board.get_unit_at(ex, ey)
                                    if eu and eu.owner_id == enemy_id:
                                        min_enemy_dist = min(min_enemy_dist, max(abs(tx - ex), abs(ty - ey)))
                            score = ((tx - fx) * retreat_dir * 10.0) + (min_enemy_dist * 3.0)
                            if score > best_score:
                                best_score = score
                                best_tile = (tx, ty)

            if best_tile:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 5. cutino_summon: invocar a Gandan en casilla adyacente vacía priorizando avance y bloqueo de carril
        elif ability_name == 'cutino_summon':
            sx, sy = pending['source_coords']
            best_tile = None
            best_score = -float('inf')
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
                tx, ty = sx + dx, sy + dy
                if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                    enemies_in_lane = sum(
                        1 for ex in range(game_state.board.width)
                        if (u := game_state.board.get_unit_at(ex, ty)) and u.owner_id == enemy_id
                    )
                    score = ((tx - sx) * forward * 6.0) + (enemies_in_lane * 5.0)
                    if score > best_score:
                        best_score = score
                        best_tile = (tx, ty)
            if best_tile:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 6. zander_move_1: seleccionar aliado que más mejore su posición al desplazarse
        elif ability_name == 'zander_move_1':
            sx, sy = pending['source_coords']
            best_target = None
            best_gain = -float('inf')
            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    u = game_state.board.get_unit_at(x, y)
                    if u and u.owner_id == self.player_id and (x, y) != (sx, sy):
                        curr_pos_score = self._evaluate_tile_position(game_state, u, x, y)
                        best_adj_score = -float('inf')
                        has_empty_adj = False
                        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                            nx, ny = x + dx, y + dy
                            if game_state.board.is_within_bounds(nx, ny) and not game_state.board.is_occupied(nx, ny):
                                has_empty_adj = True
                                best_adj_score = max(best_adj_score, self._evaluate_tile_position(game_state, u, nx, ny))
                        if has_empty_adj:
                            gain = (best_adj_score - curr_pos_score) + (u.attack * 1.5)
                            if gain > best_gain:
                                best_gain = gain
                                best_target = (x, y)
            if best_target:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_target})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 7. zander_move_2: mover al aliado seleccionado a su mejor casilla adyacente
        elif ability_name == 'zander_move_2':
            tux, tuy = pending['target_unit']
            target_unit = game_state.board.get_unit_at(tux, tuy)
            best_tile = None
            best_score = -float('inf')
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                tx, ty = tux + dx, tuy + dy
                if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                    score = (
                        self._evaluate_tile_position(game_state, target_unit, tx, ty)
                        if target_unit else (tx - tux) * forward
                    )
                    if score > best_score:
                        best_score = score
                        best_tile = (tx, ty)
            if best_tile:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 8. dante_yukata_attack: atacar a un enemigo en rango + 1 (priorizando remates y amenazas)
        elif ability_name == 'dante_yukata_attack':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit:
                return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

            eff_range = self._get_effective_range(game_state, unit)
            best_target = None
            best_score = -float('inf')

            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    u = game_state.board.get_unit_at(x, y)
                    if u and u.owner_id == enemy_id:
                        dist = max(abs(sx - x), abs(sy - y))
                        if dist <= (eff_range + 1):
                            lethal_bonus = 50.0 if u.health <= unit.attack else 0.0
                            score = (u.attack * 3.0) + lethal_bonus
                            if score > best_score:
                                best_score = score
                                best_target = (x, y)
            if best_target:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_target})

            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 10. dante_isabella_mode: elige 'rango' o 'velocidad'
        elif ability_name == 'dante_isabella_mode':
            sx, sy = pending.get('source_coords', (0, 0))
            prefer_range = any(
                u.owner_id == enemy_id and (abs(cx - sx) + abs(cy - sy)) == 2
                for (cx, cy), u in game_state.board.grid.items()
            )
            chosen_mode = 'rango' if prefer_range else 'velocidad'
            return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'mode': chosen_mode})

        # 11. zona_foco_select: casilla a distancia Manhattan <= 2 (prioriza enemigo > aliado)
        elif ability_name == 'zona_foco_select':
            sx, sy = pending.get('source_coords', (0, 0))
            best_tile = None
            best_score = -float('inf')
            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    if abs(x - sx) + abs(y - sy) <= 2:
                        u = game_state.board.get_unit_at(x, y)
                        if u and int(u.owner_id) == enemy_id:
                            score = 30.0 + u.attack
                        elif u and int(u.owner_id) == self.player_id:
                            score = 15.0 + u.attack
                        else:
                            score = 1.0
                        if score > best_score:
                            best_score = score
                            best_tile = (x, y)
            if best_tile:
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 12. curaciones y buffs aliados: isa_vaca_heal, crisby_mozo_heal, vicente_conejo_malo_buff
        elif ability_name in ('isa_vaca_heal', 'crisby_mozo_heal', 'vicente_conejo_malo_buff'):
            allies = [
                ((x, y), u) for (x, y), u in game_state.board.grid.items()
                if int(u.owner_id) == self.player_id
            ]
            if not allies:
                return Action(ActionType.CANCEL_ABILITY, self.player_id, {})
            if ability_name == 'vicente_conejo_malo_buff':
                best_pos, _ = max(allies, key=lambda item: (item[1].attack, item[1].health))
            else:
                best_pos, _ = max(allies, key=lambda item: (item[1].max_health - item[1].health, item[1].attack))
            return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_pos})

        # 13. margaret_circe / margarita_psiquica_select: prioriza enemigo más peligroso
        elif ability_name in ('margaret_circe', 'margarita_psiquica_select'):
            enemies = [
                ((x, y), u) for (x, y), u in game_state.board.grid.items()
                if int(u.owner_id) == enemy_id
            ]
            if enemies:
                best_pos, _ = max(enemies, key=lambda item: (item[1].attack, item[1].health))
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_pos})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 14. mision_imposible_1: elige aliado de mayor ataque
        elif ability_name == 'mision_imposible_1':
            allies = [
                ((x, y), u) for (x, y), u in game_state.board.grid.items()
                if int(u.owner_id) == self.player_id
            ]
            if allies:
                best_pos, _ = max(allies, key=lambda item: (item[1].attack, item[1].health))
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_pos})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        # 15. destinos vacíos: margarita_psiquica_dest, mision_imposible_2, caporal_split, helen_cientifica, reciclaje
        elif ability_name in ('margarita_psiquica_dest', 'mision_imposible_2', 'caporal_split', 'helen_cientifica', 'reciclaje'):
            sx, sy = pending.get('source_coords', (0 if self.player_id == 0 else 5, 2))
            if ability_name == 'caporal_split':
                candidates = [
                    (nx, ny) for nx, ny in game_state.board.get_neighbors(sx, sy)
                    if not game_state.board.is_occupied(nx, ny)
                ]
            else:
                candidates = [
                    (x, y)
                    for y in range(game_state.board.height)
                    for x in range(game_state.board.width)
                    if not game_state.board.is_occupied(x, y)
                ]
            if candidates:
                best_tile = max(candidates, key=lambda pos: (pos[0] * forward))
                return Action(ActionType.RESOLVE_ABILITY, self.player_id, {'target': best_tile})
            return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

        return Action(ActionType.CANCEL_ABILITY, self.player_id, {})

    # --- CLASIFICADOR DE HECHIZOS ---
    def _get_spell_type(self, card) -> str:
        if hasattr(card, 'effect_type') and card.effect_type:
            return card.effect_type.upper()

        card_id = str(getattr(card, 'id', ''))
        heals = {
            '33', '38', '39', '40', '41', '43', '50',
            '71', '77', '82', '115', '121', '125',
            '141', '147', '164', '168'
        }

        buffs = {
            '34', '36', '38', '41', '47', '48', '72',
            '76', '82', '97', '113', '114', '121',
            '125', '148', '149', '156', '168'
        }

        damages = {
            '42', '51', '122', '146', '163'
        }

        debuffs = {
            '32', '35', '37', '43', '48', '49',
            '122', '137', '163', '178'
        }

        draws = {
            '40', '44', '45', '77', '123', '142'
        }

        if card_id in heals:
            return 'HEAL'
        if card_id in buffs:
            return 'BUFF'
        if card_id in damages:
            return 'DAMAGE'
        if card_id in debuffs:
            return 'DEBUFF'
        if card_id in draws:
            return 'DRAW'
        return 'UTILITY'

    # --- PRE-VALIDACIÓN DE REQUISITOS DE HABILIDAD ---
    def _can_unit_use_ability(self, unit, x, y, game_state) -> bool:
        """Verifica si la unidad cumple los requisitos tácticos reales antes de proponer ACTIVATE_ABILITY."""
        unit_id = int(unit.id)
        player = game_state.players[self.player_id]
        enemy_id = 1 - self.player_id

        if (x, y) in self.failed_abilities_this_turn or self.abilitiestried >= 3:
            return False
        if unit_id != 63 and self._ability_attempts_this_turn.get((x, y), 0) >= 3:
            return False

        # Dante Yukata (68): Requiere al menos UN enemigo en rango + 1
        if unit_id == 68:
            eff_range = self._get_effective_range(game_state, unit)
            for ey in range(game_state.board.height):
                for ex in range(game_state.board.width):
                    target = game_state.board.get_unit_at(ex, ey)
                    if target and target.owner_id == enemy_id:
                        if max(abs(x - ex), abs(y - ey)) <= (eff_range + 1):
                            return True
            return False

        # D. Cutiño (63): Requiere 3 de energía y espacio vacío adyacente
        elif unit_id == 63:
            if player.current_energy < 3:
                return False
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
                tx, ty = x + dx, y + dy
                if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                    return True
            return False

        # Zander (64): Requiere otro aliado en tablero con espacio adyacente vacío
        elif unit_id == 64:
            for ey in range(game_state.board.height):
                for ex in range(game_state.board.width):
                    ally = game_state.board.get_unit_at(ex, ey)
                    if ally and ally.owner_id == self.player_id and (ex, ey) != (x, y):
                        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                            nx, ny = ex + dx, ey + dy
                            if game_state.board.is_within_bounds(nx, ny) and not game_state.board.is_occupied(nx, ny):
                                return True
            return False

        # Crisby Airsoft (59): No haberse movido y requiere enemigo adyacente (8 vecinos)
        elif unit_id == 59:
            if getattr(unit, 'has_moved', False):
                return False
            for nx, ny in game_state.board.get_neighbors(x, y):
                target = game_state.board.get_unit_at(nx, ny)
                if target and target.owner_id == enemy_id:
                    return True
            return False

        # Stefano (12): Requiere más de 1 PV para sacrificar
        elif unit_id == 12:
            return getattr(unit, 'health', 0) > 1

        # Nico (25): No activable si está inmóvil
        elif unit_id == 25:
            return getattr(unit, 'immobile_turns', 0) == 0

        return False

    def _get_summon_special_bonus(self, game_state, card, tx: int, ty: int) -> float:
        """Otorga puntaje alto cuando bajar una carta ejecuta una Fusión Dual o Evolución."""
        try:
            cid = int(getattr(card, 'id', -1))
        except (TypeError, ValueError):
            return 0.0

        target = game_state.board.get_unit_at(tx, ty)
        if not target or int(target.owner_id) != int(self.player_id):
            return 0.0

        target_id = int(getattr(target, 'id', -1))
        dual_pairs = getattr(game_state, 'DUAL_PAIRS', {})
        if cid in dual_pairs:
            id_a, id_b, _, _ = dual_pairs[cid]
            if target_id in (int(id_a), int(id_b)):
                return 120.0

        evolutions = getattr(game_state, 'EVOLUTIONS', {})
        if cid in evolutions:
            base_id, _ = evolutions[cid]
            if target_id == int(base_id):
                return 95.0

        return 0.0

    # --- GENERACIÓN DE ACCIONES LEGALES ---
    def _get_all_legal_actions(self, game_state) -> list:
        actions = []
        player = game_state.players[self.player_id]

        # 1. Cartas de la Mano
        for i, card in enumerate(player.hand):
            try:
                cost = int(card.cost)
            except Exception:
                cost = 0

            if player.current_energy < cost:
                continue

            card_type = card.card_type.lower()

            if card_type == 'unit':
                try:
                    cid = int(getattr(card, 'id', -1))
                except (TypeError, ValueError):
                    cid = -1

                dual_pairs = getattr(game_state, 'DUAL_PAIRS', {})
                evolutions = getattr(game_state, 'EVOLUTIONS', {})

                # Fusión Dual: solo válida sobre uno de los componentes si ambos están en mesa
                if cid in dual_pairs:
                    id_a, id_b, _, _ = dual_pairs[cid]
                    pos_a = [
                        (cx, cy) for (cx, cy), u in game_state.board.grid.items()
                        if int(u.owner_id) == int(self.player_id) and int(getattr(u, 'id', -1)) == int(id_a)
                    ]
                    pos_b = [
                        (cx, cy) for (cx, cy), u in game_state.board.grid.items()
                        if int(u.owner_id) == int(self.player_id) and int(getattr(u, 'id', -1)) == int(id_b)
                    ]
                    if pos_a and pos_b:
                        for tx, ty in pos_a + pos_b:
                            action = Action(ActionType.PLAY_CARD, self.player_id, {'card_index': i, 'to': (tx, ty)})
                            if game_state.validate_action(action):
                                actions.append(action)
                else:
                    # Evolución sobre unidad base existente
                    if cid in evolutions:
                        base_id, _ = evolutions[cid]
                        for (cx, cy), u in game_state.board.grid.items():
                            if int(u.owner_id) == int(self.player_id) and int(getattr(u, 'id', -1)) == int(base_id):
                                action = Action(ActionType.PLAY_CARD, self.player_id, {'card_index': i, 'to': (cx, cy)})
                                if game_state.validate_action(action):
                                    actions.append(action)

                    # Invocación normal en casilla vacía
                    for x in range(game_state.board.width):
                        for y in range(game_state.board.height):
                            if not game_state.board.is_occupied(x, y) and game_state.validate_summon(self.player_id, x, y):
                                action = Action(ActionType.PLAY_CARD, self.player_id, {'card_index': i, 'to': (x, y)})
                                if game_state.validate_action(action):
                                    actions.append(action)

            elif card_type in ('spell', 'trick'):
                if i in getattr(player, 'failed_spells_this_turn', set()):
                    continue

                spell_type = self._get_spell_type(card)

                for target_g in ['G', 'B']:
                    action = Action(ActionType.PLAY_SPELL, self.player_id, {'card_index': i, 'target': target_g})
                    if game_state.validate_action(action):
                        actions.append(action)

                for x in range(game_state.board.width):
                    for y in range(game_state.board.height):
                        unit = game_state.board.get_unit_at(x, y)

                        if spell_type in ('DAMAGE', 'DEBUFF') and unit and unit.owner_id != self.player_id:
                            action = Action(ActionType.PLAY_SPELL, self.player_id, {'card_index': i, 'target': (x, y)})
                            if game_state.validate_action(action):
                                actions.append(action)

                        elif spell_type in ('HEAL', 'BUFF') and unit and unit.owner_id == self.player_id:
                            action = Action(ActionType.PLAY_SPELL, self.player_id, {'card_index': i, 'target': (x, y)})
                            if game_state.validate_action(action):
                                actions.append(action)

                        elif spell_type in ('DRAW', 'UTILITY') and unit:
                            action = Action(ActionType.PLAY_SPELL, self.player_id, {'card_index': i, 'target': (x, y)})
                            if game_state.validate_action(action):
                                actions.append(action)

            elif card_type in ('environment', 'building'):
                action = Action(ActionType.PLAY_CARD, self.player_id, {'card_index': i, 'to': (-1, -1)})
                if game_state.validate_action(action):
                    actions.append(action)

        # 2. Movimiento, Ataques y Habilidades en Tablero
        for x in range(game_state.board.width):
            for y in range(game_state.board.height):
                unit = game_state.board.get_unit_at(x, y)
                if unit and getattr(unit, 'owner_id', None) == self.player_id:
                    # Ataques
                    if not getattr(unit, 'has_attacked', False):
                        action_base = Action(ActionType.ATTACK, self.player_id, {'from': (x, y), 'target': 'B'})
                        if game_state.validate_action(action_base):
                            actions.append(action_base)

                        for tx in range(game_state.board.width):
                            for ty in range(game_state.board.height):
                                target = game_state.board.get_unit_at(tx, ty)
                                if target and target.owner_id != self.player_id:
                                    action_atk = Action(ActionType.ATTACK, self.player_id, {'from': (x, y), 'target': (tx, ty)})
                                    if game_state.validate_action(action_atk):
                                        actions.append(action_atk)

                    # Movimientos
                    if not getattr(unit, 'has_moved', False):
                        speed = getattr(unit, 'speed', 1)
                        for dx in range(-speed, speed + 1):
                            for dy in range(-speed, speed + 1):
                                if 0 < abs(dx) + abs(dy) <= speed:
                                    tx, ty = x + dx, y + dy
                                    if game_state.board.is_within_bounds(tx, ty):
                                        action_mv = Action(ActionType.MOVE, self.player_id, {'from': (x, y), 'to': (tx, ty)})
                                        if game_state.validate_action(action_mv):
                                            actions.append(action_mv)

                    # Habilidades Activas: Con pre-validación de objetivos
                    if not getattr(unit, 'ability_used_this_turn', False):
                        if self._can_unit_use_ability(unit, x, y, game_state):
                            action_act = Action(ActionType.ACTIVATE_ABILITY, self.player_id, {'from': (x, y)})
                            if game_state.validate_action(action_act):
                                actions.append(action_act)

        actions.append(Action(ActionType.END_TURN, self.player_id, {}))
        return actions

    # --- EVALUACIÓN ESPACIAL Y DE COMBATE ---
    def _evaluate_tile_position(self, game_state, unit_or_card, tx: int, ty: int) -> float:
        """Evalúa la calidad táctica de una casilla según carril (y), avance y rol (melee vs rango)."""
        score = 0.0
        forward = self._get_forward_dir()
        enemy_id = 1 - self.player_id
        atk_range = self._get_effective_range(game_state, unit_or_card)

        enemies_in_lane = 0
        closest_enemy_dist = 99
        for ex in range(game_state.board.width):
            for ey in range(game_state.board.height):
                u = game_state.board.get_unit_at(ex, ey)
                if u and u.owner_id == enemy_id:
                    dist = max(abs(tx - ex), abs(ty - ey))
                    closest_enemy_dist = min(closest_enemy_dist, dist)
                    if ey == ty:
                        enemies_in_lane += 1

        # Bonificar defender/contestar carriles ocupados por enemigos
        score += enemies_in_lane * 5.0

        # Posicionamiento relativo a su propia base (0 = retaguardia propia, width-1 = frente enemigo)
        relative_x = tx if forward == 1 else (game_state.board.width - 1 - tx)
        if atk_range > 1:
            # Unidades de rango prefieren retaguardia pero con enemigos dentro de su alcance
            score -= relative_x * 2.0
            if closest_enemy_dist <= atk_range:
                score += 12.0
        else:
            # Unidades cuerpo a cuerpo prefieren ganar terreno hacia el frente
            score += relative_x * 2.5

        return score

    def _can_attack_from(self, game_state, unit, tx: int, ty: int) -> bool:
        """Comprueba si una unidad tendría al menos un objetivo enemigo o la base en rango desde (tx, ty)."""
        eff_range = self._get_effective_range(game_state, unit)
        enemy_id = 1 - self.player_id

        # Proximidad al borde de la base enemiga
        enemy_edge_x = game_state.board.width - 1 if self.player_id == 0 else 0
        if abs(tx - enemy_edge_x) < eff_range:
            return True

        for ex in range(game_state.board.width):
            for ey in range(game_state.board.height):
                target = game_state.board.get_unit_at(ex, ey)
                if target and target.owner_id == enemy_id:
                    if max(abs(tx - ex), abs(ty - ey)) <= eff_range:
                        return True
        return False

    # --- DIFICULTADES ---
    def _get_easy_action(self, legal_actions) -> Action:
        non_end = [a for a in legal_actions if a.type != ActionType.END_TURN]
        if non_end:
            # 15% de probabilidad de terminar temprano para simular un jugador novato sin quedarse inactivo
            if random.random() < 0.15:
                return Action(ActionType.END_TURN, self.player_id, {})
            return random.choice(non_end)
        return Action(ActionType.END_TURN, self.player_id, {})

    def _get_medium_action(self, game_state, legal_actions) -> Action:
        player = game_state.players[self.player_id]

        # 1. Invocaciones: elige la unidad con mayor ataque y la mejor casilla táctica
        summons = [
            a for a in legal_actions
            if a.type == ActionType.PLAY_CARD
            and player.hand[a.payload['card_index']].card_type.lower() == 'unit'
        ]
        if summons:
            best_summon = None
            best_score = -float('inf')
            for a in summons:
                card = player.hand[a.payload['card_index']]
                tx, ty = a.payload['to']
                special_bonus = self._get_summon_special_bonus(game_state, card, tx, ty)
                score = (getattr(card, 'attack', 0) * 4.0) + self._evaluate_tile_position(game_state, card, tx, ty) + special_bonus
                if score > best_score:
                    best_score = score
                    best_summon = a
            if best_summon:
                return best_summon

        # 2. Hechizos
        spell_actions = [a for a in legal_actions if a.type == ActionType.PLAY_SPELL]
        if spell_actions:
            best_spell = max(spell_actions, key=lambda a: self._evaluate_spell_action(game_state, a))
            if self._evaluate_spell_action(game_state, best_spell) > 0:
                return best_spell

        # 3. Habilidades Activas
        activations = [a for a in legal_actions if a.type == ActionType.ACTIVATE_ABILITY]
        if activations:
            return activations[0]

        # 4. Entornos / Edificios
        env_actions = [
            a for a in legal_actions
            if a.type == ActionType.PLAY_CARD
            and player.hand[a.payload['card_index']].card_type.lower() in ('environment', 'building')
        ]
        if env_actions:
            return env_actions[0]

        # 5. Movimientos tácticos que mejoren la posición
        moves = [a for a in legal_actions if a.type == ActionType.MOVE]
        if moves:
            best_move = None
            best_gain = 0.0
            for a in moves:
                fx, fy = a.payload['from']
                tx, ty = a.payload['to']
                unit = game_state.board.get_unit_at(fx, fy)
                if unit:
                    gain = (
                        self._evaluate_tile_position(game_state, unit, tx, ty)
                        - self._evaluate_tile_position(game_state, unit, fx, fy)
                    )
                    if gain > best_gain:
                        best_gain = gain
                        best_move = a
            if best_move:
                return best_move

        # 6. Ataques favorables (evitando suicidios gratuitos)
        attacks = [a for a in legal_actions if a.type == ActionType.ATTACK]
        if attacks:
            best_attack = max(attacks, key=lambda a: self._evaluate_attack_action(game_state, a))
            if self._evaluate_attack_action(game_state, best_attack) > 10.0:
                return best_attack

        return Action(ActionType.END_TURN, self.player_id, {})

    def _get_hard_action(self, game_state, legal_actions) -> Action:
        best_action = Action(ActionType.END_TURN, self.player_id, {})
        max_score = -float('inf')
        player = game_state.players[self.player_id]
        forward = self._get_forward_dir()

        for action in legal_actions:
            score = 0.0

            if action.type == ActionType.END_TURN:
                score = 5.0

            elif action.type == ActionType.ATTACK:
                score = self._evaluate_attack_action(game_state, action)

            elif action.type == ActionType.PLAY_SPELL:
                score = self._evaluate_spell_action(game_state, action)

            elif action.type == ActionType.PLAY_CARD:
                idx = action.payload.get('card_index')
                if idx is not None and idx < len(player.hand):
                    card = player.hand[idx]
                    card_type = card.card_type.lower()

                    if card_type == 'unit':
                        tx, ty = action.payload['to']
                        pos_score = self._evaluate_tile_position(game_state, card, tx, ty)
                        special_bonus = self._get_summon_special_bonus(game_state, card, tx, ty)
                        score = 25.0 + (getattr(card, 'attack', 0) * 3.0) + (getattr(card, 'health', 0) * 2.0) + pos_score + special_bonus
                    elif card_type in ('environment', 'building'):
                        score = 22.0

            elif action.type == ActionType.ACTIVATE_ABILITY:
                score = 48.0  # Alta prioridad si pasó la pre-validación

            elif action.type == ActionType.MOVE:
                fx, fy = action.payload['from']
                tx, ty = action.payload['to']
                unit = game_state.board.get_unit_at(fx, fy)
                if unit:
                    pos_gain = (
                        self._evaluate_tile_position(game_state, unit, tx, ty)
                        - self._evaluate_tile_position(game_state, unit, fx, fy)
                    )
                    progress = (tx - fx) * forward
                    score = pos_gain + (progress * 5.0)

                    # Si aún no ha atacado y este movimiento lo deja a tiro de ataque, priorizar antes que atacar/pasar
                    if not getattr(unit, 'has_attacked', False) and self._can_attack_from(game_state, unit, tx, ty):
                        score += 38.0
                else:
                    score = (tx - fx) * forward * 8.0

            score += random.uniform(0.0, 0.5)

            if score > max_score:
                max_score = score
                best_action = action

        return best_action

    def _evaluate_spell_action(self, game_state, action) -> float:
        player = game_state.players[self.player_id]
        card = player.hand[action.payload['card_index']]
        spell_type = self._get_spell_type(card)
        target = action.payload.get('target')

        if target in ('G', 'B'):
            return 30.0 if spell_type == 'DRAW' else 25.0

        if isinstance(target, tuple):
            unit = game_state.board.get_unit_at(*target)
            if not unit:
                return -50.0

            is_enemy = (unit.owner_id != self.player_id)

            if spell_type == 'DAMAGE':
                if not is_enemy:
                    return -100.0
                dmg = getattr(card, 'value', getattr(card, 'damage', 2))
                return 55.0 if unit.health <= dmg else 30.0

            elif spell_type == 'HEAL':
                if is_enemy:
                    return -100.0
                max_hp = getattr(unit, 'max_health', unit.health)
                missing_hp = max_hp - unit.health
                return (30.0 + missing_hp * 2.0) if missing_hp > 0 else -20.0

            elif spell_type == 'BUFF':
                if is_enemy:
                    return -100.0
                # Si el aliado aún no ha atacado, lanzar el buff ANTES del combate
                pre_combat_bonus = 42.0 if not getattr(unit, 'has_attacked', False) else 0.0
                return 28.0 + pre_combat_bonus

            elif spell_type == 'DEBUFF':
                if not is_enemy:
                    return -100.0
                return 32.0

            elif spell_type in ('DRAW', 'UTILITY'):
                return 24.0

        return 0.0

    def _evaluate_attack_action(self, game_state, action) -> float:
        target = action.payload['target']
        fx, fy = action.payload['from']
        attacker = game_state.board.get_unit_at(fx, fy)
        if not attacker:
            return 0.0

        if target == 'B':
            enemy_player = game_state.players[1 - self.player_id]
            enemy_hp = getattr(enemy_player, 'health', getattr(enemy_player, 'base_hp', 999))
            return 200.0 if enemy_hp <= attacker.attack else 60.0

        tx, ty = target
        defender = game_state.board.get_unit_at(tx, ty)
        if not defender:
            return 0.0

        score = 20.0
        kills_defender = defender.health <= attacker.attack
        attacker_dies = attacker.health <= getattr(defender, 'attack', 0)

        if kills_defender:
            score += 40.0 + (defender.attack * 2.0)
        if attacker_dies and not kills_defender:
            score -= 25.0  # Evita suicidios sin llevarse al enemigo

        return score