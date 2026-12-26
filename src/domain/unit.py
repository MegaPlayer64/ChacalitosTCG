from .card import Card

class Unit(Card):
    def __init__(self, id, name, cost, health, attack, speed, range_atk, groups, rarity, description):
        # Pasamos los datos a la clase madre Card
        super().__init__(
            id=id, 
            name=name, 
            card_type="unit", 
            cost=cost, 
            groups=groups, 
            rarity=rarity, 
            description=description
        )
        # Atributos específicos de la unidad en el tablero 5x6
        self.max_health = health
        self.health = health
        self.attack = attack
        self.speed = speed
        self.range_atk = range_atk
        self.has_shield = False
        
        # Habilidades estáticas
        self.static_abilities = []
        if str(self.id) == "56" or self.name == 'Margarita (Vintage)':
            self.static_abilities.append({"type": "buff_tag_attack", "tag": ["tralaleros", "artista"], "amount": 1})
        elif str(self.id) == "57" or self.name in ('Ami (Presidenta)', 'Amira (Presidenta)'):
            self.static_abilities.append({"type": "buff_other_allies_attack", "amount": 1})
        elif str(self.id) == "60" or self.name == 'Melsizis (DT)':
            self.static_abilities.append({"type": "buff_tag_attack", "tag": "jackpots", "amount": 1})
            self.static_abilities.append({"type": "buff_tag_speed_if_tag_present", "target_tag": "jackpots", "condition_tag": "cabezal de tren", "amount": 1})
        elif str(self.id) == "84" or self.name == 'Stefano (Viejo)':
            self.static_abilities.append({"type": "buff_tag_speed", "tag": ["cabezal de tren", "ex-estudiantes"], "amount": 1})
            self.static_abilities.append({"type": "buff_tag_attack", "tag": "ex-estudiantes", "amount": 1})
        elif str(self.id) == "106":
            self.static_abilities.append({"type": "buff_adj_attack", "amount": 2})
        elif str(self.id) == "160" or self.name == 'Dario (Pianista)':
            self.static_abilities.append({"type": "buff_tag_attack", "tag": ["mish-neo", "músico", "musico"], "amount": 1})
        elif str(self.id) == "170" or self.name == 'Capzy (Director de Coro)':
            self.static_abilities.append({"type": "buff_tag_speed", "tag": "cabezal de tren", "amount": 1})
            self.static_abilities.append({"type": "buff_tag_attack_if_tag_present", "target_tag": "cabezal de tren", "condition_tag": "jackpots", "amount": 1})
        elif str(self.id) == "171" or self.name == 'Sabch (Jazz-guitar)':
            self.sabch_mode = 'soporte'
            self.static_abilities.append({
                "type": "buff_tag_attack",
                "tag": ["sucesores", "jackpots", "tecnológico", "tecnologico"],
                "amount": 1
            })
        elif str(self.id) == "180" or self.name == 'Dante & Isabella (Duales)':
            self.dual_mode = 'base'
        self._immobile_turns = 0
        self.evolution = False
        self.has_first_move_buff = False
        self.fuse_cooldown = 0

        self.ability_used_this_turn = False
        self.zona_foco_used_this_turn = False
        self.naty_gallinita_hit_ids = set()
        self.axel_bonus_count = 0
        self.steam_first_turn_applied = False
        self.ventilador_used_this_turn = False
        self.rebound_used_this_turn = False
        # Buffs temporales (Hechizos y estados por turnos)
        self.temporary_buffs = []
        
        # Posición inicial (fuera del tablero)
        self.pos_x = -1
        self.pos_y = -1

    @property
    def immobile_turns(self) -> int:
        return getattr(self, '_immobile_turns', 0)

    @immobile_turns.setter
    def immobile_turns(self, value: int):
        if int(getattr(self, 'id', -1)) == 127 and value > 0:
            print(f">> [Inmunidad Emi Dermapatch] ¡{self.name} es inmune a la inmovilización!")
            self._immobile_turns = 0
            return
        if getattr(self, 'stat_immunity_turns', 0) > 0 and value > 0:
            print(f">> [Inmunidad] ¡{self.name} es inmune a la inmovilización!")
            self._immobile_turns = 0
            return
        self._immobile_turns = max(0, value)

    def take_damage(self, amount: int, game_state, source: str = "attack", attacker = None, is_redirected: bool = False, unblockable: bool = False) -> bool:
        # """Resta vida y devuelve True si la unidad murió."""
        # Carta 152: Ami (Pesadillas) Clon al recibir daño
        if getattr(self, 'is_clone', False) and int(getattr(self, 'id', -1)) == 152:
            print(f">> [Ami Pesadillas - Clon] ¡El clon de {self.name} recibe daño y explota!")
            if attacker:
                attacker.take_damage(5, game_state, source="clon_explosion")
                print(f">> [Ami Pesadillas - Clon] ¡Explosión inflige 5 de daño a {attacker.name}!")
            elif game_state:
                # Daño al enemigo más cercano o adyacente
                enemy_id = 1 - getattr(self, 'owner_id', 0)
                for u in game_state.board.get_all_units(enemy_id):
                    if abs(u.pos_x - self.pos_x) + abs(u.pos_y - self.pos_y) <= 1:
                        u.take_damage(5, game_state, source="clon_explosion")
                        print(f">> [Ami Pesadillas - Clon] ¡Explosión inflige 5 de daño a {u.name}!")
                        break
            if game_state and self.pos_x != -1 and self.pos_y != -1:
                game_state.board.remove_unit(self.pos_x, self.pos_y)
            return True

        # Carta 130: Vicente (Portero) - Guardaespaldas
        if not is_redirected and not unblockable and game_state and getattr(self, 'owner_id', None) is not None and int(getattr(self, 'id', -1)) != 130:
            vicentes = [u for u in game_state.board.get_all_units(self.owner_id)
                        if int(u.id) == 130 and u.health > 0 and (abs(u.pos_x - self.pos_x) + abs(u.pos_y - self.pos_y) <= 1)]
            if vicentes:
                portero = vicentes[0]
                print(f">> [Guardaespaldas] ¡{portero.name} intercepta el daño y protege a {self.name}!")
                return portero.take_damage(amount, game_state, source=source, attacker=attacker, is_redirected=True)

        from src.domain.ability_manager import AbilityManager
        # Reducción por pasivas antes de aplicar daño (ej. Iara 21; Chino 61 se gestiona abajo salvo unblockable)
        if int(getattr(self, 'id', -1)) == 21 and not unblockable and game_state:
            amount = AbilityManager._iara_on_damage_received(self, amount, game_state)
        elif int(getattr(self, 'id', -1)) == 61 and not unblockable and not getattr(self, 'ability_used_this_turn', False) and game_state:
            AbilityManager.trigger_on_damage_received(self, amount, game_state, source=source, attacker=attacker)
        
        # Entorno ID 73: Escenario de Baile
        active_env = getattr(game_state, 'active_environment', None)
        if active_env and int(active_env.card.id) == 73:
            tags = str(getattr(self, 'groups', '')).lower()
            if '3_nai' in tags or 'músico' in tags or 'musico' in tags or 'danza' in tags or int(self.id) == 22:
                amount = max(0, amount - 1)

        # Entorno ID 54: La Fundación (-1 de daño recibido a Tralaleros)
        if active_env and int(active_env.card.id) == 54:
            tags = str(getattr(self, 'groups', '')).lower()
            if 'tralaleros' in tags or int(self.id) == 22:
                amount = max(0, amount - 1)

        # Entorno ID 55: Sala STEAM (-1 de daño de ataque recibido a Derma-patch, mín 1)
        if active_env and int(active_env.card.id) == 55 and source == 'attack':
            tags = str(getattr(self, 'groups', '')).lower()
            if 'derma-patch' in tags or 'dermapatch' in tags or int(self.id) in (22, 106):
                amount = max(1, amount - 1)

        # Carta 150: Pedro - Reduce en 1 el daño recibido de ataques cuerpo a cuerpo
        if int(getattr(self, 'id', -1)) == 150 and source == 'attack' and attacker is not None:
            dist = abs(getattr(attacker, 'pos_x', self.pos_x) - self.pos_x) + abs(getattr(attacker, 'pos_y', self.pos_y) - self.pos_y)
            if dist <= 1:
                amount = max(0, amount - 1)
                print(f">> [Pasiva Pedro] ¡Reduce en 1 el daño cuerpo a cuerpo! Daño recibido: {amount}")

        # Reducción permanente de daño (Dante Destacado Académico / Tralaleros-Danza)
        if getattr(self, 'permanent_dmg_reduction', 0) > 0 and source == 'attack':
            amount = max(0, amount - self.permanent_dmg_reduction)

        # Estado "Mojado" (Cartas 162, 163): +1 de daño recibido por ataque
        if getattr(self, 'wet_turns', 0) > 0 and source == 'attack':
            amount += 1

        # Carta 126: Richi (Dermapatch) - Reduce en 3 daño de ataques a distancia
        if int(getattr(self, 'id', -1)) == 126 and attacker is not None:
            dist = abs(getattr(attacker, 'pos_x', self.pos_x) - self.pos_x) + abs(getattr(attacker, 'pos_y', self.pos_y) - self.pos_y)
            if getattr(attacker, 'range_atk', 1) >= 2 or dist >= 2:
                amount = max(0, amount - 3)
                print(f">> [Pasiva Richi Dermapatch] ¡Reduce el daño a distancia en 3! Daño recibido: {amount}")

        # Carta 127: Emi (Dermapatch) - Reduce en 3 daño de Trucos/Hechizos enemigos
        if int(getattr(self, 'id', -1)) == 127 and source in ('spell', 'truco'):
            amount = max(0, amount - 3)
            print(f">> [Pasiva Emi Dermapatch] ¡Reduce el daño de Truco en 3! Daño recibido: {amount}")
                
        old_hp = self.health
        if self.has_shield and not unblockable:
            damage_taken = (amount + 1) // 2 if int(getattr(self, 'id', -1)) in (17, 126) else amount // 2
            self.health -= damage_taken
            print(f">> {self.name} recibió {amount} de daño, pero su escudo lo redujo a {damage_taken}! (Vida restante: {self.health})")
            self.has_shield = False
        elif int(getattr(self, 'id', -1)) == 61 and not unblockable and not getattr(self, 'ability_used_this_turn', False):
            damage_taken = 0
            print(f">> {self.name} recibió {amount} de daño, pero su inmunidad lo protegió! (Vida restante: {self.health})")
            self.ability_used_this_turn = True
        else:
            damage_taken = amount
            self.health -= amount
            print(f">> {self.name} recibió {amount} de daño! (Vida restante: {self.health})")

        actual_damage = max(0, old_hp - max(0, self.health))
        if game_state and int(getattr(self, 'id', -1)) in (79, 89):
            AbilityManager.trigger_on_damage_received(
                self, actual_damage, game_state, source=source, attacker=attacker
            )

        # Carta 183: Cuerpo Falso - 2 de daño de rebote al recibir daño de ataque o Truco rival (1 vez por turno)
        if (
            game_state
            and int(getattr(self, 'id', -1)) == 183
            and actual_damage > 0
            and source in ('attack', 'spell', 'truco')
            and not getattr(self, 'rebound_used_this_turn', False)
        ):
            self.rebound_used_this_turn = True
            target_enemy = None
            if attacker is not None and getattr(attacker, 'owner_id', None) != getattr(self, 'owner_id', None) and getattr(attacker, 'health', 0) > 0:
                target_enemy = attacker
            else:
                enemy_id = 1 - int(getattr(self, 'owner_id', 0))
                enemies = [u for u in game_state.board.get_all_units(enemy_id) if u.health > 0]
                if enemies:
                    target_enemy = min(
                        enemies,
                        key=lambda u: abs(u.pos_x - self.pos_x) + abs(u.pos_y - self.pos_y),
                    )
            if target_enemy is not None:
                print(f">> [Cuerpo Falso] ¡Rebota 2 de daño a {target_enemy.name}!")
                died_reb = target_enemy.take_damage(2, game_state, source="rebound")
                if died_reb:
                    if getattr(target_enemy, 'rarity', '') == "Excelencia":
                        game_state.excelenciaactive -= 1
                    game_state.board.remove_unit(target_enemy.pos_x, target_enemy.pos_y)

        if self.health <= 0:
            AbilityManager.trigger_on_death(self, game_state)
            return True
        return False

    def heal(self, amount: int, game_state=None, is_redirected_heal: bool = False) -> int:
        """Cura vida respetando efectos anti-curación y devuelve la cantidad efectivamente curada."""
        if amount <= 0:
            return 0
        if hasattr(self, 'temporary_buffs'):
            for buff in self.temporary_buffs:
                if buff.get('type') == 'cant_heal' and buff.get('duration', 0) > 0:
                    print(f">> [!] {self.name} no puede curarse (efecto anti-curación activo).")
                    return 0
        if game_state and getattr(self, 'owner_id', None) is not None:
            player = game_state.players[self.owner_id]
            if getattr(player, 'cant_heal_turns', 0) > 0:
                print(f">> [!] {self.name} no puede curarse (efecto anti-curación del jugador).")
                return 0
            # Carta 181: Yotnier (Ventilador) - redirige 50% (redondeado hacia arriba) de la primera curación rival por turno
            if not is_redirected_heal:
                enemy_id = 1 - int(self.owner_id)
                yotniers = [
                    u for u in game_state.board.get_all_units(enemy_id)
                    if int(getattr(u, 'id', -1)) == 181
                    and u.health > 0
                    and not getattr(u, 'ventilador_used_this_turn', False)
                ]
                if yotniers:
                    import math
                    yv = yotniers[0]
                    yv.ventilador_used_this_turn = True
                    redirect = math.ceil(amount / 2)
                    amount -= redirect
                    candidates = [
                        u for u in game_state.board.get_all_units(enemy_id)
                        if u.health > 0 and (
                            u is yv
                            or 'ex-estudiantes' in str(getattr(u, 'groups', '')).lower()
                            or int(getattr(u, 'id', -1)) in (22, 106)
                        )
                    ]
                    damaged_cands = [u for u in candidates if u.health < u.max_health]
                    target_heal = min(damaged_cands, key=lambda u: u.health) if damaged_cands else yv
                    healed_redir = target_heal.heal(redirect, game_state, is_redirected_heal=True)
                    print(f">> [Yotnier Ventilador] ¡Redirige {redirect} PV de curación a {target_heal.name}! (Curado: {healed_redir})")
        old_hp = self.health
        self.health = min(self.max_health, self.health + amount)
        healed = self.health - old_hp
        return healed

    def reset_turn_state(self, is_owner: bool = True):
        # """Limpia las banderas al inicio/fin del turno."""
        self.has_moved = False
        self.has_attacked = False
        self.ability_used_this_turn = False
        self.zona_foco_used_this_turn = False
        self.attacks_made = 0
        self.truco_buff_used_this_turn = False
        self.naty_gallinita_hit_ids = set()
        self.ventilador_used_this_turn = False
        self.rebound_used_this_turn = False
        if getattr(self, 'immobile_turns', 0) > 0:
            self.immobile_turns -= 1
        if is_owner and getattr(self, 'fuse_cooldown', 0) > 0:
            self.fuse_cooldown -= 1
        if is_owner and getattr(self, 'wet_turns', 0) > 0:
            self.wet_turns -= 1
        if is_owner and getattr(self, 'stat_immunity_turns', 0) > 0:
            self.stat_immunity_turns -= 1

    def on_enter(self, game_state):
        from src.domain.ability_manager import AbilityManager
        AbilityManager.trigger_on_enter(self, game_state)

    def on_attack(self, game_state):
        from src.domain.ability_manager import AbilityManager
        AbilityManager.trigger_on_attack(self, game_state)

    def on_activate(self, game_state):
        from src.domain.ability_manager import AbilityManager
        AbilityManager.trigger_on_activate(self, game_state)

