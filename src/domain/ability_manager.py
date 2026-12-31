from src.domain import unit
from src.domain.game_state import GameState
from src.domain.audio_manager import AudioManager

class AbilityManager:

    @staticmethod
    def trigger_on_enter(unit, game_state):
        uid = int(unit.id)
        # if uid == 31:
            # AbilityManager._martina_nueva_on_enter(unit, game_state)
        if uid == 28:
            AbilityManager._cristobal_on_enter(unit, game_state)
        elif uid == 24:
            AbilityManager._josefa_g_on_enter(unit, game_state)
        elif uid == 29:
            AbilityManager._crisby_on_enter(unit, game_state)
        elif uid == 30:
            AbilityManager._josefa_a_on_enter(unit, game_state)
        elif uid == 17:
            AbilityManager._richi_on_enter(unit, game_state)
        elif uid == 70:
            unit.turns_alive = 0
        elif uid == 58:
            AbilityManager._dante_economista_main_ability(unit, game_state)
        elif uid == 88:
            AbilityManager._dante_olimpiadas_on_enter(unit, game_state)
        elif uid == 103:
            unit.revive_available = True
            unit.dead_musicians_after_entry = []
        elif uid == 109:
            unit.has_first_move_buff = True
        elif uid == 138:
            AbilityManager._m_ogrodnik_on_enter(unit, game_state)
        elif uid == 152:
            AbilityManager._ami_pesadillas_on_enter(unit, game_state)
        elif uid == 154:
            AbilityManager._helen_sovietica_on_enter(unit, game_state)
        elif uid == 157:
            AbilityManager._dante_destacado_on_enter(unit, game_state)
        elif uid == 165:
            AbilityManager._alex_on_enter(unit, game_state)
        elif uid == 167:
            AbilityManager._yotnier_on_enter(unit, game_state)
        elif uid == 171:
            if not hasattr(unit, 'sabch_mode'):
                unit.sabch_mode = 'soporte'
            has_aura = any(ab.get('type') == 'buff_tag_attack' and ab.get('tag') == ["sucesores", "jackpots", "tecnológico", "tecnologico"]
                           for ab in getattr(unit, 'static_abilities', []))
            if unit.sabch_mode == 'soporte' and not has_aura:
                unit.static_abilities.append({
                    "type": "buff_tag_attack",
                    "tag": ["sucesores", "jackpots", "tecnológico", "tecnologico"],
                    "amount": 1
                })
        elif uid == 173:
            AbilityManager._isidora_on_enter(unit, game_state)
        elif uid == 175:
            has_aura = any(
                ab.get('type') == 'buff_tag_attack' and ab.get('tag') == ["artista", "tralaleros", "danza"]
                for ab in getattr(unit, 'static_abilities', [])
            )
            if not has_aura:
                unit.static_abilities.append({
                    "type": "buff_tag_attack",
                    "tag": ["artista", "tralaleros", "danza"],
                    "amount": 2
                })
        elif uid == 184:
            AbilityManager._martin_on_enter(unit, game_state)
        elif uid == 185:
            AbilityManager._melsizis_bichots_on_enter(unit, game_state)

    @staticmethod
    def trigger_on_activate(unit, game_state, payload=None):
        if int(unit.id) == 12:
            AbilityManager._stefano_on_activate(unit, game_state)
        elif int(unit.id) == 25:
            AbilityManager._nico_on_activate(unit, game_state)
        elif int(unit.id) == 59:
            AbilityManager._crisby_airsoft_on_activate(unit, game_state)
        elif int(unit.id) == 63:
            AbilityManager._cutino_on_activate(unit, game_state)
        elif int(unit.id) == 64:
            AbilityManager._zander_on_activate(unit, game_state)
        elif int(unit.id) == 68:
            AbilityManager._dante_yukata_on_activate(unit, game_state)
        elif int(unit.id) == 83:
            AbilityManager._jose_oso_on_activate(unit, game_state)
        elif int(unit.id) == 101:
            AbilityManager._joel_aracnido_on_activate(unit, game_state)
        elif int(unit.id) == 102:
            AbilityManager._ricardo_wonka_on_activate(unit, game_state)
        elif int(unit.id) == 103:
            AbilityManager._helen_cientifica_on_activate(unit, game_state)
        elif int(unit.id) == 104:
            AbilityManager._margaret_circe_on_activate(unit, game_state)
        elif int(unit.id) == 109 and getattr(unit, 'evolution', False):
            AbilityManager._dante_yukata_on_activate(unit, game_state)
        elif int(unit.id) in (117, 118, 119):
            AbilityManager._caporal_on_activate(unit, game_state)
        elif int(unit.id) == 131:
            AbilityManager._vicente_conejo_malo_on_activate(unit, game_state)
        elif int(unit.id) == 139:
            AbilityManager._margarita_psiquica_on_activate(unit, game_state)
        elif int(unit.id) == 153:
            AbilityManager._isa_vaca_on_activate(unit, game_state)
        elif int(unit.id) == 161:
            AbilityManager._crisby_mozo_on_activate(unit, game_state)
        elif int(unit.id) == 171:
            AbilityManager._sabch_on_activate(unit, game_state)
        elif int(unit.id) == 176:
            AbilityManager._ariana_margarita_on_activate(unit, game_state)
        elif int(unit.id) == 180:
            AbilityManager._dante_isabella_on_activate(unit, game_state, payload=payload)

    @staticmethod
    def trigger_on_attack(unit, game_state):
        if int(unit.id) == 3:
            AbilityManager._kapsi_on_attack(unit, game_state)
        elif int(unit.id) == 15:
            AbilityManager._daniela_on_attack(unit, game_state)
        elif int(unit.id) == 81:
            AbilityManager._jose_enmascarado_on_attack(unit, game_state)
        elif int(unit.id) == 75:
            AbilityManager._rafa_on_attack(unit, game_state)
        elif int(unit.id) == 96:
            AbilityManager._iara_metralleta_on_attack(unit, game_state)
        elif int(unit.id) == 107:
            AbilityManager._ami_reina_on_attack(unit, game_state)
        elif int(unit.id) == 110:
            AbilityManager._margarita_helen_lienzos_on_attack(unit, game_state)

    @staticmethod
    def trigger_on_damage_received(unit, damage, game_state, source="attack", attacker=None):
        if int(unit.id) == 61:
            AbilityManager._chino_quemadas_on_damage_received(unit, damage, game_state)
        elif int(unit.id) == 21:
            return AbilityManager._iara_on_damage_received(unit, damage, game_state)
        elif int(unit.id) == 79:
            AbilityManager._axel_on_damage_receaved(unit, game_state, source=source)
        elif int(unit.id) == 89:
            AbilityManager._ariana_camila_counter(unit, damage, game_state, source=source, attacker=attacker)
        return damage
  
    @staticmethod
    def trigger_on_turn_start(unit, game_state):
        active_env = getattr(game_state, 'active_environment', None)
        env_id = int(active_env.card.id) if active_env else None

        if env_id == 55:
            AbilityManager._STEAM_on_turn_start(unit, game_state)

        if int(unit.id) == 25:
            AbilityManager._nico_on_turn_start(unit, game_state)
        elif int(unit.id) == 14:
            AbilityManager._sofi_on_turn_start(unit, game_state)
        elif int(unit.id) == 58:
            AbilityManager._dante_economista_main_ability(unit, game_state)
        elif int(unit.id) == 70:
            AbilityManager._dragon_menor_on_turn_start(unit, game_state)
        elif int(unit.id) == 96:
            AbilityManager._iara_metralleta_on_turn_start(unit, game_state)
        elif int(unit.id) == 128:
            AbilityManager._sofi_dermapatch_on_turn_start(unit, game_state)
        elif int(unit.id) == 159:
            AbilityManager._emi_sofi_heal_adj(unit, game_state)
        elif int(unit.id) == 174:
            AbilityManager._lobo_cabeza_cono_on_turn_start(unit, game_state)
        elif int(unit.id) == 186:
            AbilityManager._robot_bailarin_on_turn_start(unit, game_state)

    @staticmethod
    def trigger_on_death(unit, game_state):
        if int(unit.id) == 65:
            AbilityManager._gandan_on_death(unit, game_state)
        elif int(unit.id) == 99:
            AbilityManager._richi_discurso_on_death(unit, game_state)
        elif int(unit.id) == 105:
            AbilityManager._cerdo_on_death(unit, game_state)
        
        # Track dead musicians for Helen Científica (103)
        tags = str(getattr(unit, 'groups', '')).lower()
        if 'músico' in tags or 'musico' in tags:
            for y in range(game_state.board.height):
                for x in range(game_state.board.width):
                    h = game_state.board.get_unit_at(x, y)
                    if h and int(h.id) == 103 and h.owner_id == unit.owner_id:
                        if getattr(h, 'dead_musicians_after_entry', None) is not None:
                            h.dead_musicians_after_entry.append({
                                'id': unit.id,
                                'name': unit.name,
                                'pos': (unit.pos_x, unit.pos_y)
                            })

    @staticmethod
    def trigger_on_evolve(unit, game_state):
        if int(unit.id) == 88:
            AbilityManager._dante_on_evolve(unit, game_state)
        elif int(unit.id) == 106:
            AbilityManager._rin_rey_on_evolve(unit, game_state)
        elif int(unit.id) == 107:
            AbilityManager._ami_reina_on_evolve(unit, game_state)
        elif int(unit.id) == 108:
            AbilityManager._ale_alianza_on_evolve(unit, game_state)
        elif int(unit.id) == 109:
            AbilityManager._dante_fuerza_estelar_on_evolve(unit, game_state)
        elif int(unit.id) == 131:
            AbilityManager._vicente_conejo_malo_on_evolve(unit, game_state)
        elif int(unit.id) == 140:
            AbilityManager._crisby_bunker_on_evolve(unit, game_state)
        elif int(unit.id) == 160:
            unit.has_shield = True
            print(f">> [Dario Pianista - Evolución] ¡Adquiere un escudo que reduce a la mitad el primer daño recibido!")
        elif int(unit.id) == 175:
            AbilityManager._margarita_excelencia_on_evolve(unit, game_state)

    @staticmethod
    def _lobo_cabeza_cono_on_turn_start(unit, game_state):
        import random
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        for step in range(2):
            cx, cy = unit.pos_x, unit.pos_y
            valid_moves = [
                (cx + dx, cy + dy)
                for dx, dy in directions
                if game_state.board.is_within_bounds(cx + dx, cy + dy)
                and not game_state.board.is_occupied(cx + dx, cy + dy)
            ]
            if not valid_moves:
                print(f">> [Lobo Cabeza Cono] No hay casillas disponibles para el desplazamiento #{step + 1}.")
                break
            nx, ny = random.choice(valid_moves)
            game_state.board.move_unit(cx, cy, nx, ny)
            print(f">> [Lobo Cabeza Cono] Se desplaza automáticamente (#{step + 1}) a ({nx}, {ny}).")

    @staticmethod
    def _margarita_excelencia_on_evolve(unit, game_state):
        for ally in game_state.board.get_all_units(unit.owner_id):
            tags = str(getattr(ally, 'groups', '')).lower()
            if 'artista' in tags or int(ally.id) in (22, 106):
                ally.has_shield = True
                print(f">> [Margarita Excelencia Artística] ¡{ally.name} obtiene un escudo de un uso!")
        player = game_state.players[unit.owner_id]
        game_state.draw_card(player)

    @staticmethod
    def trigger_on_draw_card(unit, drawn_card, game_state):
        uid = int(unit.id)
        if uid == 94:
            unit.attack += 2
            print(f">> [Crisby Dinosaurio] ¡{unit.name} gana +2 de daño permanente al robar una carta! (ATK: {unit.attack})")
        elif uid == 95:
            healed = unit.heal(2, game_state)
            if healed > 0:
                print(f">> [Dante Dinosaurio] ¡{unit.name} se cura {healed} PV al robar una carta! (Vida: {unit.health}/{unit.max_health})")

    @staticmethod
    def resolve_pending_ability(game_state, payload):
        pending = game_state.pending_ability
        if not pending: return False

        if pending['ability'] == 'dante_isabella_mode':
            mode = payload.get('mode')
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit or mode not in ('velocidad', 'rango'):
                return False
            return AbilityManager._apply_dante_isabella_mode(unit, mode, game_state)
        
        target = payload.get('target')
        if not isinstance(target, tuple): return False
        tx, ty = target
        
        if pending['ability'] == 'encore':
            fx, fy = pending['unit_coords']
            unit = game_state.board.get_unit_at(fx, fy)
            if not unit: return False
            
            if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                dist = abs(fx - tx) + abs(fy - ty)
                if dist <= 1:
                    game_state.board.move_unit(fx, fy, tx, ty)
                    print(f">> {unit.name} se movió a ({tx}, {ty}).")
                    return True
                else:
                    print(">> [!] Distancia mayor a 1 para Encore.")
        elif pending['ability'] == 'daiaodama':
            fx, fy = pending['source_coords']
            unit = game_state.board.get_unit_at(fx, fy)
            if not unit: return False
            
            caster_id = pending.get('owner_id', unit.owner_id)
            enemy_unit = game_state.board.get_unit_at(tx, ty)
            dist = max(abs(fx - tx), abs(fy - ty))
            if enemy_unit and enemy_unit.owner_id != caster_id and dist <= 3:
                murio = enemy_unit.take_damage(4, game_state, source="spell")
                if unit.owner_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_damage(0, 4, getattr(unit, 'groups', ''))
                        if murio:
                            MissionManager.track_kill(0, getattr(unit, 'groups', ''), getattr(enemy_unit, 'groups', ''))
                    except Exception:
                        pass
                if murio:
                    print(f">> ¡{enemy_unit.name} ha sido destruido por Daiaodama!")
                    game_state.board.remove_unit(tx, ty)
                return True
            else:
                print(">> [!] Objetivo inválido o fuera de rango (Máximo 3).")
            return False
            
        elif pending['ability'] == 'josefa_a':
            target_unit = game_state.board.get_unit_at(tx, ty)
            if target_unit and target_unit.owner_id == pending['owner_id']:
                target_unit.has_shield = True
                print(f">> ¡{target_unit.name} recibió el Escudo de Josefa A!")
                return True
            else:
                print(">> No se seleccionó un aliado válido. Toca un aliado.")
            return False
            
        elif pending['ability'] == 'kapsi_retreat':
            fx, fy = pending['unit_coords']
            if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                # Permite moverse a casillas adyacentes (rango 1 en x y y)
                if abs(fx - tx) <= 1 and abs(fy - ty) <= 1:
                    game_state.board.move_unit(fx, fy, tx, ty)
                    print(f">> Kapsi se retiró a ({tx}, {ty})")
                    return True
            return False

        elif pending['ability'] == 'cutino_summon':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            if max(abs(tx - sx), abs(ty - sy)) <= 1 and not game_state.board.is_occupied(tx, ty):
                player = game_state.players[unit.owner_id]
                player.current_energy -= 3
                from src.infrastructure.loaders.card_loader import CardLoader
                gandan_card = CardLoader.get_card_stats_by_id(65)
                gandan_card.owner_id = unit.owner_id
                game_state.board.set_unit_at(tx, ty, gandan_card)
                unit.ability_used_this_turn = True
                print(f">> [Cutiño] ¡Gandan fue invocado en ({tx}, {ty})!")
                AudioManager().play_sfx("gundam1")
                return True
            else:
                print(">> [Cutiño] Debes invocar a Gandan en una casilla adyacente vacía.")
                return False

        elif pending['ability'] == 'police_summon':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            if max(abs(tx - sx), abs(ty - sy)) <= 1 and not game_state.board.is_occupied(tx, ty):
                player = game_state.players[unit.owner_id]
                from src.infrastructure.loaders.card_loader import CardLoader
                dancingrobot_card = CardLoader.get_card_stats_by_id(186)
                dancingrobot_card.owner_id = unit.owner_id
                game_state.board.set_unit_at(tx, ty, dancingrobot_card)
                print(f">> [Policias] ¡Robot Bailarían fue invocado en ({tx}, {ty})!")
                AudioManager().play_sfx("gundam1")
                return True
            else:
                print(">> [Policias] Debes invocar a Robot Bailarín en una casilla adyacente vacía.")
            return False

        elif pending['ability'] == 'zander_move_1':
            ally = game_state.board.get_unit_at(tx, ty)
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if ally and ally.owner_id == unit.owner_id:
                game_state.pending_ability = {
                    'ability': 'zander_move_2',
                    'source_coords': (sx, sy),
                    'target_unit': (tx, ty)
                }
                print(f">> [Zander] Ahora selecciona una casilla adyacente vacía para mover a {ally.name}.")
                return True
            else:
                print(">> [Zander] Selecciona un aliado válido.")
                return False

        elif pending['ability'] == 'zander_move_2':
            tux, tuy = pending['target_unit']
            ally = game_state.board.get_unit_at(tux, tuy)
            if ally and not game_state.board.is_occupied(tx, ty):
                if max(abs(tx - tux), abs(ty - tuy)) <= 1:
                    game_state.board.move_unit(tux, tuy, tx, ty)
                    
                    sx, sy = pending['source_coords']
                    unit = game_state.board.get_unit_at(sx, sy)
                    if unit:
                        unit.ability_used_this_turn = True
                        
                    print(f">> [Zander] ¡{ally.name} fue movido a ({tx}, {ty})!")
                    return True
            print(">> [Zander] Movimiento inválido.")
            return False

        elif pending['ability'] == 'margarita_psiquica_select':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            enemy = game_state.board.get_unit_at(tx, ty)
            if enemy and enemy.owner_id != unit.owner_id:
                dist = max(abs(tx - sx), abs(ty - sy))
                if dist <= 2:
                    game_state.pending_ability = {
                        'ability': 'margarita_psiquica_dest',
                        'source_coords': (sx, sy),
                        'target_coords': (tx, ty)
                    }
                    print(f">> [Margarita Psíquica] Seleccionaste a {enemy.name}. Ahora selecciona una casilla vacía a 1 casilla de distancia para desplazarlo.")
                    return True
                else:
                    print(f">> [Margarita Psíquica] {enemy.name} está fuera de alcance (distancia: {dist}, máx: 2 casillas).")
                    return False
            else:
                print(">> [Margarita Psíquica] Debes seleccionar una unidad enemiga.")
                return False

        elif pending['ability'] == 'margarita_psiquica_dest':
            ex, ey = pending['target_coords']
            enemy = game_state.board.get_unit_at(ex, ey)
            if not enemy: return False
            if not game_state.board.is_occupied(tx, ty) and game_state.board.is_within_bounds(tx, ty):
                dist = max(abs(tx - ex), abs(ty - ey))
                if dist <= 1:
                    game_state.board.move_unit(ex, ey, tx, ty)
                    sx, sy = pending['source_coords']
                    unit = game_state.board.get_unit_at(sx, sy)
                    if unit:
                        unit.ability_used_this_turn = True
                    game_state.pending_ability = None
                    print(f">> [Margarita Psíquica] ¡{enemy.name} ha sido desplazado a ({tx}, {ty})!")
                    return True
                else:
                    print(">> [Margarita Psíquica] El destino debe estar a hasta 1 casilla de distancia de la unidad objetivo.")
                    return False
            else:
                print(">> [Margarita Psíquica] La casilla de destino debe estar libre y dentro del tablero.")
                return False

        elif pending['ability'] == 'dante_yukata_attack':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            
            enemy_unit = game_state.board.get_unit_at(tx, ty)
            dist = max(abs(sx - tx), abs(sy - ty))
            eff_range = game_state.get_effective_stats(unit)["range_atk"]
            if enemy_unit and enemy_unit.owner_id != unit.owner_id and dist <= (eff_range + 1):
                miku_dmg = 6 if (int(unit.id) == 109 and getattr(unit, 'evolution', False)) else 5
                murio = enemy_unit.take_damage(miku_dmg, game_state)
                if unit.owner_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_damage(0, miku_dmg, getattr(unit, 'groups', ''))
                        if murio:
                            MissionManager.track_kill(0, getattr(unit, 'groups', ''), getattr(enemy_unit, 'groups', ''))
                    except Exception:
                        pass
                if murio:
                    print(f">> ¡{enemy_unit.name} ha sido destruido por el Miku Peluche!")
                    game_state.board.remove_unit(tx, ty)
                AudioManager().play_sfx("yukatamiku")
                unit.ability_used_this_turn = True
                game_state.pending_ability = None
                return True
            else:
                print(">> [Dante Yukata] Objetivo inválido o fuera de rango.")
                return False

        elif pending['ability'] == 'isa_vaca_heal':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            target_unit = game_state.board.get_unit_at(tx, ty)
            if target_unit and target_unit.owner_id == unit.owner_id:
                heal_amt = pending.get('heal_amount', 0)
                healed = target_unit.heal(heal_amt, game_state)
                tags = str(getattr(target_unit, 'groups', '')).lower()
                if '3_nai' in tags or 'danza' in tags or int(target_unit.id) in (22, 106):
                    target_unit.temporary_buffs.append({"type": "attack", "amount": 1, "duration": 1})
                    print(f">> [Isacovic Vaca] ¡{target_unit.name} recibe +1 de Ataque este turno!")
                unit.ability_used_this_turn = True
                game_state.pending_ability = None
                print(f">> [Isa Vaca] ¡Restaura {healed} PV a {target_unit.name}! (Vida: {target_unit.health}/{target_unit.max_health})")
                return True
            else:
                print(">> [Isa Vaca] Debes seleccionar una unidad aliada válida.")
                return False

        elif pending['ability'] == 'crisby_mozo_heal':
            sx, sy = pending['source_coords']
            unit = game_state.board.get_unit_at(sx, sy)
            if not unit: return False
            target_unit = game_state.board.get_unit_at(tx, ty)
            if target_unit and target_unit.owner_id == unit.owner_id:
                unit.health -= 2
                healed = target_unit.heal(7, game_state)
                unit.ability_used_this_turn = True
                game_state.pending_ability = None
                print(f">> [Crisby Mozo de Panes] ¡Pierde 2 PV y restaura {healed} PV a {target_unit.name}! (Vida Crisby: {unit.health}, Vida {target_unit.name}: {target_unit.health}/{target_unit.max_health})")
                return True
            else:
                print(">> [Crisby Mozo de Panes] Debes seleccionar una unidad aliada válida.")
                return False
            

        elif pending['ability'] == 'chino_quemadas':
            fx, fy = pending['unit_coords']
            effective_speed = pending['speed']
            dist = abs(fx - tx) + abs(fy - ty)
            
            if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty) and dist <= effective_speed:
                game_state.board.move_unit(fx, fy, tx, ty)
                print(f">> ¡ESQUIVA! Chino se movió a ({tx}, {ty}) y anuló el daño.")
                AudioManager().play_sfx("quemadasdodge")
                return True
            else:
                print(">> [!] Casilla de escape inválida.")
            return False
        elif pending['ability'] == 'mision_imposible_1':
            ally = game_state.board.get_unit_at(tx, ty)
            if ally and ally.owner_id == game_state.current_player_id:
                game_state.pending_ability = {
                    'ability': 'mision_imposible_2',
                    'unit_coords': (tx, ty),
                    'moves_left': 3
                }
                print(f">> [Misión Imposible] Ahora selecciona la casilla destino para {ally.name} (hasta 3 casillas).")
                return True
            print(">> [Misión Imposible] Selecciona un aliado válido.")
            return False

        elif pending['ability'] == 'mision_imposible_2':
            fx, fy = pending['unit_coords']
            ally = game_state.board.get_unit_at(fx, fy)
            if not ally: return False
            dist = abs(fx - tx) + abs(fy - ty)
            if dist <= 3 and game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                game_state.board.move_unit(fx, fy, tx, ty)
                print(f">> [Misión Imposible] ¡{ally.name} se movió a ({tx}, {ty})!")
                for nx, ny in game_state.board.get_neighbors(tx, ty):
                    adj = game_state.board.get_unit_at(nx, ny)
                    if adj and adj.owner_id == ally.owner_id and adj.health < adj.max_health:
                        adj.health = min(adj.max_health, adj.health + 4)
                        print(f">> [Misión Imposible] ¡{adj.name} recupera 4 PV! (Vida: {adj.health})")
                return True
            print(">> [Misión Imposible] Destino inválido o fuera de rango (máx 3).")
            return False

        elif pending['ability'] == 'margaret_circe':
            target_unit = game_state.board.get_unit_at(tx, ty)
            sx, sy = pending['source_coords']
            source = game_state.board.get_unit_at(sx, sy)
            if not source: return False
            if target_unit and target_unit.owner_id != source.owner_id and (abs(sx - tx) + abs(sy - ty)) <= 1:
                player = game_state.players[source.owner_id]
                if player.current_energy < 3:
                    print(">> [Margaret Circe] Energía insuficiente (necesitas 3).")
                    return False
                player.current_energy -= 3
                target_unit._original_card_data = {
                    'id': target_unit.id, 'name': target_unit.name,
                    'attack': target_unit.attack, 'health': target_unit.health,
                    'max_health': target_unit.max_health, 'speed': target_unit.speed,
                    'range_atk': target_unit.range_atk, 'groups': target_unit.groups,
                    'rarity': target_unit.rarity, 'cost': target_unit.cost
                }
                target_unit.id = '105'
                target_unit.name = 'Cerdo'
                target_unit.attack = 4
                target_unit.max_health = 4
                target_unit.health = 4
                target_unit.speed = 1
                target_unit.range_atk = 1
                target_unit.rarity = 'Ficha'
                target_unit.cost = 1
                target_unit.groups = ''
                target_unit.static_abilities = []
                target_unit.temporary_buffs = []
                print(f">> [Margaret Circe] ¡Enemigo transformado en Cerdo!")
                source.ability_used_this_turn = True
                return True
            print(">> [Margaret Circe] Selecciona un enemigo adyacente válido.")
            return False

        elif pending['ability'] == 'helen_cientifica':
            sx, sy = pending['source_coords']
            source = game_state.board.get_unit_at(sx, sy)
            if not source: return False
            deployment_x = 0 if source.owner_id == 0 else 5
            if tx == deployment_x and game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty):
                dead_list = getattr(source, 'dead_musicians_after_entry', [])
                if dead_list:
                    revived_data = dead_list.pop(0)
                    from src.infrastructure.loaders.card_loader import CardLoader
                    revived = CardLoader.get_card_stats_by_id(int(revived_data['id']))
                    revived.owner_id = source.owner_id
                    game_state.board.set_unit_at(tx, ty, revived)
                    source.revive_available = False
                    source.ability_used_this_turn = True
                    print(f">> [Helen Científica] ¡{revived.name} ha sido revivido en ({tx}, {ty})!")
                    return True
            print(">> [Helen Científica] Selecciona una casilla vacía en tu fila de despliegue.")
            return False

        elif pending['ability'] == 'vicente_conejo_malo_buff':
            target_unit = game_state.board.get_unit_at(tx, ty)
            sx, sy = pending['source_coords']
            source = game_state.board.get_unit_at(sx, sy)
            if not source: return False
            if target_unit and target_unit.owner_id == source.owner_id:
                tags = str(getattr(target_unit, 'groups', '')).lower()
                is_special = ('jackpots' in tags or 'músico' in tags or 'musico' in tags 
                              or 'danza' in tags or int(target_unit.id) in (22, 106))
                buff_amount = 3 if is_special else 1
                target_unit.temporary_buffs.append({"type": "attack", "amount": buff_amount, "duration": 1})
                source.ability_used_this_turn = True
                print(f">> [Vicente Conejo Malo] ¡{target_unit.name} gana +{buff_amount} de Ataque este turno!")
                return True
            print(">> [Vicente Conejo Malo] Selecciona un aliado válido.")
            return False

        elif pending['ability'] == 'zona_foco_select':
            sx, sy = pending['source_coords']
            source = game_state.board.get_unit_at(sx, sy)
            if not source: return False
            if getattr(source, 'zona_foco_used_this_turn', False):
                print(">> [Zona Foco] Ya proyectaste una Zona Foco este turno.")
                return False
            dist = abs(tx - sx) + abs(ty - sy)
            if game_state.board.is_within_bounds(tx, ty) and dist <= 2:
                game_state.focus_zones.append({
                    'pos': (tx, ty),
                    'owner_id': source.owner_id,
                    'turns_remaining': 2
                })
                source.zona_foco_used_this_turn = True
                source.ability_used_this_turn = True
                print(f">> [Ariana & Margarita - Zona Foco] ¡Proyecta una Zona Foco en ({tx}, {ty}) por 2 turnos!")
                return True
            print(">> [Zona Foco] Selecciona una casilla dentro de alcance 2 (Manhattan).")
            return False

        elif pending['ability'] == 'caporal_split':
            sx, sy = pending['source_coords']
            source = game_state.board.get_unit_at(sx, sy)
            if not source: return False
            if game_state.board.is_within_bounds(tx, ty) and not game_state.board.is_occupied(tx, ty) and (abs(sx - tx) + abs(sy - ty)) <= 1:
                half_hp = max(1, source.health // 2)
                from src.infrastructure.loaders.card_loader import CardLoader
                cris = CardLoader.get_card_stats_by_id(118)
                cris.owner_id = source.owner_id
                cris.health = half_hp
                cris.max_health = 15
                cris.fuse_cooldown = 1
                cris.has_moved = getattr(source, 'has_moved', False)
                cris.has_attacked = getattr(source, 'has_attacked', False)
                cris.ability_used_this_turn = True

                josefa = CardLoader.get_card_stats_by_id(119)
                josefa.owner_id = source.owner_id
                josefa.health = half_hp
                josefa.max_health = 15
                josefa.fuse_cooldown = 1
                josefa.has_moved = getattr(source, 'has_moved', False)
                josefa.has_attacked = getattr(source, 'has_attacked', False)
                josefa.ability_used_this_turn = True

                game_state.board.remove_unit(sx, sy)
                game_state.board.set_unit_at(sx, sy, cris)
                game_state.board.set_unit_at(tx, ty, josefa)
                print(f">> [Caporal] ¡Se separaron! Cristóbal en ({sx},{sy}) y Josefa en ({tx},{ty}) con {half_hp} PV cada uno.")
                return True
            print(">> [Caporal] Selecciona una casilla adyacente vacía.")
            return False

        elif pending['ability'] == 'reciclaje':
            target_unit = game_state.board.get_unit_at(tx, ty)
            if target_unit and target_unit.owner_id == game_state.current_player_id:
                player = game_state.players[game_state.current_player_id]
                cost_refund = int(target_unit.cost)
                player.current_energy += cost_refund
                player.hand.append(target_unit)
                game_state.board.remove_unit(tx, ty)
                print(f">> [Reciclaje] ¡{target_unit.name} volvió a tu mano! Recuperaste {cost_refund} de energía.")
                return True
            print(">> [Reciclaje] Selecciona una unidad aliada en el tablero.")
            return False

        return False
        
        return False

    @staticmethod
    def execute_spell(card, target, game_state):
        print(f">> [Hechizo]: Ejecutando efecto de {card.name}")
        
        # Inmunidad de Feña (ID 66) a hechizos enemigos
        if target != 'G' and isinstance(target, tuple):
            target_unit = game_state.board.get_unit_at(*target)
            if target_unit and int(target_unit.id) == 66 and int(target_unit.owner_id) != int(game_state.current_player_id):
                aliados = [u for u in game_state.board.get_all_units() if u.owner_id == target_unit.owner_id and u is not target_unit]
                if aliados:
                    print(f">> [Feña] ¡Es inmune a hechizos enemigos mientras tenga aliados vivos!")
                    return False

        effect_methods = {
            32: AbilityManager._spell_32_effect,
            33: AbilityManager._spell_33_effect,
            34: AbilityManager._spell_34_effect,
            35: AbilityManager._spell_35_effect,
            36: AbilityManager._spell_36_effect,
            37: AbilityManager._spell_37_effect,
            38: AbilityManager._spell_38_effect,
            39: AbilityManager._spell_39_effect,
            40: AbilityManager._spell_40_effect,
            41: AbilityManager._spell_41_effect,
            42: AbilityManager._spell_42_effect,
            43: AbilityManager._spell_43_effect,
            44: AbilityManager._spell_44_effect,
            45: AbilityManager._spell_45_effect,
            46: AbilityManager._spell_46_effect,
            47: AbilityManager._spell_47_effect,
            48: AbilityManager._spell_48_effect,
            49: AbilityManager._spell_49_effect,
            50: AbilityManager._spell_50_effect,
            51: AbilityManager._spell_51_effect,
            71: AbilityManager._spell_71_effect,
            72: AbilityManager._spell_72_effect,
            76: AbilityManager._spell_76_effect,
            77: AbilityManager._spell_77_effect,
            82: AbilityManager._spell_82_effect,
            97: AbilityManager._spell_97_effect,
            98: AbilityManager._spell_98_effect,
            113: AbilityManager._spell_113_effect,
            114: AbilityManager._spell_114_effect,
            115: AbilityManager._spell_115_effect,
            121: AbilityManager._spell_121_effect,
            122: AbilityManager._spell_122_effect,
            123: AbilityManager._spell_123_effect,
            125: AbilityManager._spell_125_effect,
            137: AbilityManager._spell_137_effect,
            141: AbilityManager._spell_141_effect,
            142: AbilityManager._spell_142_effect,
            146: AbilityManager._spell_146_effect,
            147: AbilityManager._spell_147_effect,
            148: AbilityManager._spell_148_effect,
            149: AbilityManager._spell_149_effect,
            156: AbilityManager._spell_156_effect,
            163: AbilityManager._spell_163_effect,
            164: AbilityManager._spell_164_effect,
            168: AbilityManager._spell_168_effect,
            178: AbilityManager._spell_178_effect,
            182: AbilityManager._spell_182_effect,
        }
        
        method = effect_methods.get(int(card.id))
        if method:
            return method(card, target, game_state)
        else:
            print(f">> [Hechizo]: Efecto para ID {card.id} no implementado.")
            return False

    @staticmethod
    def _spell_32_effect(card, target, game_state):
        # Ida al Casino / Llamado de otro punto:
        # Atrae una unidad en el tablero (aliada o enemiga) hasta 2 casillas hacia tu unidad aliada más cercana.
        
        # 1. Normalizar target (Aceptar tanto tuplas como listas [x, y])
        if isinstance(target, list):
            target = tuple(target)
        if not isinstance(target, tuple) or len(target) < 2: 
            return False
            
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        
        # 2. Debe ser una unidad válida en el tablero
        if not target_unit:
            print(">> [Llamado de otro punto] Debes seleccionar una unidad en el tablero.")
            return False
        
        # 3. Buscar unidades aliadas en el tablero
        todos_los_aliados = game_state.board.get_all_units(game_state.current_player_id)
        
        # Si el objetivo es una unidad aliada propia, la excluimos para no atraerla hacia sí misma
        aliados_destino = [u for u in todos_los_aliados if u is not target_unit]
        
        if not aliados_destino:
            print(">> [Llamado de otro punto] No tienes otra unidad aliada en el tablero hacia la cual atraer el objetivo.")
            return False
            
        # Buscar la unidad aliada de destino más cercana (Manhattan distance)
        aliado_cercano = min(aliados_destino, key=lambda u: abs(u.pos_x - target_unit.pos_x) + abs(u.pos_y - target_unit.pos_y))
        
        # 4. Calcular vector de dirección
        dx = aliado_cercano.pos_x - target_unit.pos_x
        dy = aliado_cercano.pos_y - target_unit.pos_y
        
        step_x = 1 if dx > 0 else (-1 if dx < 0 else 0)
        step_y = 1 if dy > 0 else (-1 if dy < 0 else 0)
        
        # Priorizar el eje principal si no están alineados
        if step_x != 0 and step_y != 0:
            if abs(dx) >= abs(dy):
                step_y = 0
            else:
                step_x = 0
        
        # 5. Mover hasta 2 casillas hacia el destino mientras las casillas estén vacías
        board = game_state.board
        casillas_movidas = 0
        current_x, current_y = target_unit.pos_x, target_unit.pos_y
        
        for _ in range(2):
            next_x = current_x + step_x
            next_y = current_y + step_y
            
            # Verificar límites de tablero y que la casilla esté libre
            if board.is_within_bounds(next_x, next_y) and not board.is_occupied(next_x, next_y):
                current_x, current_y = next_x, next_y
                casillas_movidas += 1
            else:
                break
        
        # 6. Actualizar posición si se movió
        if casillas_movidas > 0:
            board.remove_unit(target_unit.pos_x, target_unit.pos_y)
            board.set_unit_at(current_x, current_y, target_unit)
            print(f">> [Ida al casino] ¡{target_unit.name} fue atraído a ({current_x}, {current_y})!")
        else:
            print(f">> [Ida al casino] {target_unit.name} no se pudo desplazar (bloqueado o adyacente).")
        
        # 7. Condición de robo: Si la unidad objetivo tiene la etiqueta/tag "Nuevo"
        if hasattr(target_unit, 'groups') and target_unit.groups:
            groups_str = str(target_unit.groups).lower()
            if 'nuevo' in groups_str:
                player = game_state.get_current_player()
                if len(player.hand) < 10 and player.deck:
                    drawn_card = player.deck.pop(0)
                    player.hand.append(drawn_card)
                    print(f">> [Ida al casino] ¡Objetivo con etiqueta 'Nuevo'! Robaste: {drawn_card.name}")
        
        return True

    @staticmethod
    def _spell_33_effect(card, target, game_state):
        if not isinstance(target, tuple): 
            return False
            
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit or target_unit.owner_id != game_state.current_player_id:
            return False
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        is_bonus = ('jackpots' in tags or 'cabezal de tren' in tags or int(target_unit.id) in (22, 106))
        heal_amount = 12 if is_bonus else 10
        
        player = game_state.players[target_unit.owner_id]
        if getattr(player, 'cant_heal_turns', 0) > 0:
            print(f">> [!] {player.name} está bajo un efecto que impide la curación.")
        else:
            target_unit.health = min(target_unit.max_health, target_unit.health + heal_amount)
            print(f">> ¡{target_unit.name} ha sido curado por {heal_amount} PV! (Vida actual: {target_unit.health})")
            if target_unit.owner_id == 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_heal(0, heal_amount, getattr(target_unit, 'groups', ''))
                except Exception:
                    pass
        if is_bonus:
            target_unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
            print(f">> [Pan con Mayo] ¡{target_unit.name} gana +1 de Velocidad este turno!")
        return True

    @staticmethod
    def _spell_34_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        target_unit.temporary_buffs.append({"type": "attack", "amount": 3, "duration": 2})
        print(f">> ¡{target_unit.name} obtiene +3 de daño por 2 turnos!")
        return True

    @staticmethod
    def _spell_35_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        amount = -2 if ('tecnológico' in tags or 'tecnologico' in tags) else -4
        
        target_unit.temporary_buffs.append({"type": "attack", "amount": amount, "duration": 1})
        print(f">> ¡{target_unit.name} pierde {abs(amount)} de daño este turno!")
        return True

    @staticmethod
    def _spell_36_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        target_unit.temporary_buffs.append({"type": "attack", "amount": 3, "duration": 1})
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'futbolero' in tags:
            target_unit.temporary_buffs.append({"type": "draw_on_kill", "duration": 1})
        print(f">> ¡{target_unit.name} obtiene +3 de daño este turno! (Si elimina una unidad, robas 1 carta).")
        return True

    @staticmethod
    def _spell_37_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        target_unit.temporary_buffs.append({"type": "speed_set", "value": 0, "duration": 2})
        print(f">> ¡La velocidad de {target_unit.name} se redujo a 0 por un turno!")
        return True

    @staticmethod
    def _spell_38_effect(card, target, game_state):
        # Curar 4, si es Danza o Músico, mueve 1 casilla
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        heal_amount = 4
        player = game_state.players[target_unit.owner_id]
        if getattr(player, 'cant_heal_turns', 0) > 0:
            print(f">> [!] {player.name} está bajo un efecto que impide la curación.")
        else:
            target_unit.health = min(target_unit.max_health, target_unit.health + heal_amount)
            print(f">> ¡{target_unit.name} ha sido curado por {heal_amount} PV! (Vida actual: {target_unit.health})")
            if target_unit.owner_id == 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_heal(0, heal_amount, getattr(target_unit, 'groups', ''))
                except Exception:
                    pass
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'danza' in tags or 'músico' in tags or 'musico' in tags or int(target_unit.id) in (22, 106):
            fx, fy = target
            
            player = game_state.players[target_unit.owner_id]
            if getattr(player, 'is_ai', False):
                dx = 1 if target_unit.owner_id == 0 else -1
                if game_state.board.is_within_bounds(fx + dx, fy) and not game_state.board.is_occupied(fx + dx, fy):
                    tx, ty = fx + dx, fy
                    game_state.board.move_unit(fx, fy, tx, ty)
                    print(f">> {target_unit.name} se movió a ({tx}, {ty}).")
                return True
            else:
                game_state.pending_ability = {
                    'ability': 'encore',
                    'unit_coords': (fx, fy),
                    'unit_name': target_unit.name
                }
                print(f">> [Farmeo de aura!] Selecciona la casilla a la que moverás a {target_unit.name} (Distancia máx 1).")
                return True
        else:
            print(">> [!] La unidad seleccionada no es Danza ni Músico.")
        return True

    @staticmethod
    def _spell_39_effect(card, target, game_state):
        # Cura 3 por cada 3_NAI o Derma-patch a la base.
        count = 0
        player_id = game_state.current_player_id
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                ally = game_state.board.get_unit_at(x, y)
                if ally and ally.owner_id == player_id:
                    tags = str(getattr(ally, 'groups', '')).lower()
                    if '3_nai' in tags or 'derma-patch' in tags:
                        count += 1
        
        player = game_state.get_current_player()
        if count > 0:
            if getattr(player, 'cant_heal_turns', 0) > 0:
                print(f">> [!] {player.name} está bajo un efecto que impide la curación. No se curó la base.")
            else:
                heal_amt = count * 2
                player.health = min(80, player.health + heal_amt)
                print(f">> [Tik-Toks] Curó {heal_amt} PV a tu Base. Vida de la base: {player.health}/80")
        else:
            print(">> [Tik-Toks] No tienes aliados 3_NAI o Dermapatch en el tablero. No curó nada.")
        if count >= 4:
            game_state.draw_card(player)
            print(">> [Tik-Toks] ¡Controlas 4 o más unidades 3_NAI / Derma-patch! Robas 1 carta.")
        return True

    @staticmethod
    def _spell_40_effect(card, target, game_state):
        # Entrada a la Gala: Robas 1 carta. Si es unidad, restaura 4 PV a la Base.
        player = game_state.get_current_player()
        drawn = game_state.draw_card(player)
        if drawn:
            if getattr(drawn, 'card_type', '').lower() == 'unit':
                if getattr(player, 'cant_heal_turns', 0) == 0:
                    player.health = min(80, player.health + 4)
                    print(f">> [Entrada a la Gala] ¡La carta robada es una unidad ({drawn.name})! Restaura 4 PV a tu Base (Vida Base: {player.health}/80).")
            return True
        return False

    @staticmethod
    def _spell_41_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        player = game_state.players[target_unit.owner_id]
        if getattr(player, 'cant_heal_turns', 0) == 0:
            target_unit.health = min(target_unit.max_health, target_unit.health + 12)
            print(f">> ¡{target_unit.name} ha sido curado por 12 PV! (Vida actual: {target_unit.health})")
            if target_unit.owner_id == 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_heal(0, 12, getattr(target_unit, 'groups', ''))
                except Exception:
                    pass
        else:
            print(f">> [!] {player.name} está bajo un efecto que impide la curación.")
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'derma-patch' in tags or 'dermapatch' in tags or int(target_unit.id) in (22, 106):
            target_unit.attack += 2
            print(f">> ¡Al ser Derma-patch, gana +2 de Ataque permanentemente!")
            
        return True

    @staticmethod
    def _spell_42_effect(card, target, game_state):
        # Todos enemigos pierden 3 PV. Si son 3 o más enemigos, pierden 4.
        enemy_id = 1 - game_state.current_player_id
        enemies_on_board = []
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                u = game_state.board.get_unit_at(x, y)
                if u and u.owner_id == enemy_id:
                    enemies_on_board.append((x, y, u))
        
        damage = 4 if len(enemies_on_board) >= 3 else 3
        print(f">> [Reacción Explosiva] Hay {len(enemies_on_board)} enemigos. Todos recibirán {damage} de daño.")
        
        for x, y, u in enemies_on_board:
            murio = u.take_damage(damage, game_state, source="spell")
            if game_state.current_player_id == 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_damage(0, damage, getattr(card, 'groups', ''))
                    if murio:
                        MissionManager.track_kill(0, getattr(card, 'groups', ''), getattr(u, 'groups', ''))
                except Exception:
                    pass
            if murio:
                print(f">> ¡{u.name} ha sido destruido por la explosión!")
                game_state.board.remove_unit(x, y)
        return True

    @staticmethod
    def _spell_43_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        player = game_state.players[target_unit.owner_id]
        if getattr(player, 'cant_heal_turns', 0) == 0:
            healed = target_unit.heal(10, game_state)
            print(f">> ¡{target_unit.name} ha sido curado por {healed} PV! (Vida actual: {target_unit.health})")
            if target_unit.owner_id == 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_heal(0, healed, getattr(target_unit, 'groups', ''))
                except Exception:
                    pass
        else:
            print(f">> [!] {player.name} está bajo un efecto que impide la curación.")
        
        target_unit.temporary_buffs.append({"type": "attack", "amount": -3, "duration": 1})
        print(f">> [Chapulín] ¡{target_unit.name} pierde 3 de daño este turno!")
        return True

    @staticmethod
    def _spell_44_effect(card, target, game_state):
        # Roba 2 cartas. Si tienes 7 o más en mano, roba 1.
        player = game_state.get_current_player()
        print(f">> DIAGNÓSTICO: Cartas en mazo={len(player.deck)}, Cartas en mano={len(player.hand)}") # <-- AGREGA ESTO
        
        cards_to_draw = 1 if len(player.hand) >= 7 else 2
        drawn_count = 0
        
        for _ in range(cards_to_draw):
            if player.deck and len(player.hand) < 10:
                drawn_card = player.deck.pop(0)
                player.hand.append(drawn_card)
                drawn_count += 1
                print(f">> [Robo Disimulado] Robaste: {drawn_card.name}")
        
        if drawn_count == 0:
            print(">> No pudiste robar cartas (mazo vacío o mano llena).")
            
        return True


    @staticmethod
    def _spell_45_effect(card, target, game_state):
        # Roba 2 cartas. Si controlas 2 o más Futboleros, roba 1 carta adicional.
        player = game_state.get_current_player()
        
        futbolero_count = 0
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                ally = game_state.board.get_unit_at(x, y)
                if ally and ally.owner_id == player.id:
                    tags = str(getattr(ally, 'groups', '')).lower()
                    if 'futboleros' in tags or 'futbolero' in tags:
                        futbolero_count += 1
                        
        cards_to_draw = 3 if futbolero_count >= 2 else 2
        drawn_count = 0
        
        for _ in range(cards_to_draw):
            if player.deck and len(player.hand) < 10:
                drawn_card = player.deck.pop(0)
                player.hand.append(drawn_card)
                drawn_count += 1
                print(f">> [Combo de cartas] Robaste: {drawn_card.name}")
                
        return True

    @staticmethod
    def _spell_46_effect(card, target, game_state):
        # Normalizar target (soporta tuplas y listas [x, y])
        if isinstance(target, list):
            target = tuple(target)
        if not isinstance(target, tuple) or len(target) < 2:
            return False

        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)

        # 1. Validar que la casilla no esté vacía PRIMERO
        if not target_unit:
            print(">> [Expulsión de clase] Debes seleccionar una unidad en el tablero.")
            return False

        # 2. Impedir seleccionar unidades propias
        if target_unit.owner_id == game_state.current_player_id:
            print(">> [Expulsión de clase] No puedes destruir una unidad aliada.")
            return False

        effective_attack = game_state.get_effective_stats(target_unit)["attack"]

        # 3. Validar tope de ataque (9 según CSV)
        if effective_attack <= 9:
            print(f">> [Expulsión de clase] ¡{target_unit.name} (ATK: {effective_attack}) ha sido destruida!")
            
            # Guardar tags para las Misiones Diarias
            victim_tags = str(getattr(target_unit, 'groups', '')).lower()
            
            game_state.board.remove_unit(tx, ty)

            # Notificar la baja al tracker
            try:
                from src.domain.mission_manager import MissionManager
                MissionManager.track_kill(
                    killer_player_id=game_state.current_player_id,
                    killer_tags="hechizo",
                    victim_tags=victim_tags
                )
            except Exception:
                pass
            return True
        else:
            print(f">> [Expulsión de clase] {target_unit.name} tiene más de 9 de ataque ({effective_attack}). Inmune.")
            return False

    @staticmethod
    def _spell_47_effect(card, target, game_state):
        # Todos los aliados ganan +2 daño este turno.
        player_id = game_state.current_player_id
        count = 0
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                ally = game_state.board.get_unit_at(x, y)
                if ally and ally.owner_id == player_id:
                    ally.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
                    count += 1
                    
        print(f">> [Charla Vocacional] {count} aliados ganaron +2 de daño este turno.")
        return True

    @staticmethod
    def _spell_48_effect(card, target, game_state):
        # Cafe Frio: +1 velocidad este turno. Si no es Tralaleros, debuff de -1 velocidad el siguiente turno.
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        
        target_unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
        print(f">> [Cafe Frio] {target_unit.name} gana +1 de velocidad este turno.")
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'tralaleros' not in tags:
            # Debuff para el siguiente turno
            target_unit.temporary_buffs.append({"type": "speed", "amount": -1, "duration": 1, "delay": 1})
            print(f">> [Cafe Frio] Al no ser Tralaleros, {target_unit.name} perderá 1 de velocidad el próximo turno (Subidón de azúcar).")
            
        return True

    @staticmethod
    def _spell_49_effect(card, target, game_state):
        # Almuerzo Pesado: El rival no puede curar durante 2 turnos.
        enemy_id = 1 - game_state.current_player_id
        enemy = game_state.players[enemy_id]
        enemy.cant_heal_turns = 2
        print(f">> [Almuerzo Pesado] El jugador {enemy.name} no podrá curar a sus unidades ni a su base por los próximos 2 turnos.")
        return True

    @staticmethod
    def _spell_50_effect(card, target, game_state):
        # Escuadrón Paramédico: Si tiene 2 aliados adyacentes, cura 15 PV.
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit: return False
        
        adj_count = 0
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0: continue
                nx, ny = tx + dx, ty + dy
                if game_state.board.is_within_bounds(nx, ny):
                    u = game_state.board.get_unit_at(nx, ny)
                    if u and u.owner_id == target_unit.owner_id:
                        adj_count += 1
                        
        if adj_count >= 2:
            player = game_state.players[target_unit.owner_id]
            if getattr(player, 'cant_heal_turns', 0) == 0:
                target_unit.health = min(target_unit.max_health, target_unit.health + 10)
                print(f">> [Escuadrón Paramédico] {target_unit.name} ha sido curado por 10 PV por tener {adj_count} aliados cerca. Vida actual: {target_unit.health}")
                if target_unit.owner_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_heal(0, 10, getattr(target_unit, 'groups', ''))
                    except Exception:
                        pass
            else:
                print(f">> [!] {player.name} está bajo un efecto que impide la curación.")
        else:
            print(f">> [Escuadrón Paramédico] {target_unit.name} solo tiene {adj_count} aliados cerca. El efecto falla.")
        return True

    @staticmethod
    def _spell_51_effect(card, target, game_state):
        # Daiaodama: Selecciona una unidad aliada, ataque directo de 4 de daño a un enemigo en rango 3.
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        current_player_id = game_state.get_current_player().id
        if not target_unit or target_unit.owner_id != current_player_id:
            print(">> [!] Debes seleccionar una unidad aliada para lanzar Daiaodama.")
            return False

        fx, fy = target
        print(f">> [Daiaodama] {target_unit.name} se prepara para lanzar un gran ataque (Rango 3, Daño 4).")

        game_state.pending_ability = {
            'ability': 'daiaodama',
            'source_coords': (fx, fy),
            'owner_id': current_player_id,
            'damage': 4,
        }
        print(">> [Daiaodama] Selecciona una unidad enemiga a 3 casillas o menos.")
        return True

    @staticmethod
    def _cristobal_on_enter(unit, game_state):
        # Robar carta. Si es truco, cura 4 a un aliado.
        player = game_state.players[unit.owner_id]
        if player.deck:
            drawn_card = player.deck.pop(0)
            player.hand.append(drawn_card)
            print(f">> [Habilidad Cristobal]: Robaste {drawn_card.name}")
            if drawn_card.card_type.lower() in ('spell', 'trick'):
                # Curación de 4 a un aliado. Por simplicidad, se cura a sí mismo por ahora.
                if getattr(player, 'cant_heal_turns', 0) == 0:
                    unit.health += 4
                    print(f">> ¡La carta es un truco! Cristobal se curó 4 HP. Vida actual: {unit.health}")
                else:
                    print(">> [!] El jugador no puede ser curado.")
        else:
            print(">> [Habilidad Cristobal]: Mazo vacío, no se puede robar.")

    @staticmethod
    def _josefa_g_on_enter(unit, game_state):
        # Mirar 3 cartas del mazo enemigo, poner 1 al fondo.
        enemy_id = 1 - unit.owner_id
        enemy = game_state.players[enemy_id]
        if len(enemy.deck) > 0:
            top_cards = enemy.deck[:3]
            print(">> [Habilidad Najib]: Cartas en el tope del mazo enemigo:")
            for i, c in enumerate(top_cards):
                print(f"[{i}] {c.name}")
            
            player = game_state.players[unit.owner_id]
            if getattr(player, 'is_ai', False):
                card_to_bottom = top_cards.pop(0)
                enemy.deck.remove(card_to_bottom)
                enemy.deck.append(card_to_bottom)
                print(f">> {card_to_bottom.name} enviada al fondo del mazo enemigo.")    
            else:
                print(">> [UI Móvil] TODO: Mostrar popup con las 3 cartas y elegir 1.")
                print(">> [Auto-resolución por ahora] Eligiendo la primera carta automáticamente.")
                card_to_bottom = top_cards.pop(0)
                enemy.deck.remove(card_to_bottom)
                enemy.deck.append(card_to_bottom)
                print(f">> {card_to_bottom.name} enviada al fondo del mazo enemigo.")
        
    @staticmethod
    def _crisby_on_enter(unit, game_state):
        # Crisby enciende la bandera de descuento para su jugador
        player = game_state.players[unit.owner_id]
        player.crisby_cost_reduction_active = True 
        print(f">> [Habilidad Crisby]: Tu próxima carta de coste 4 o menos costará 1 menos este turno.")

    @staticmethod
    def _josefa_a_on_enter(unit, game_state):
        print(">> [Habilidad Josefa A]: Buscando aliado para proteger...")
        game_state.pending_ability = {
            'ability': 'josefa_a',
            'owner_id': unit.owner_id
        }
        print(">> [Josefa A] Selecciona un aliado para darle Escudo.")

    @staticmethod
    def _richi_on_enter(unit, game_state):
        # Escudo a si mismo
        unit.has_shield = True
        print(f">> ¡{unit.name} ha recibido un Escudo (mitad de daño en el próximo ataque)!")

    @staticmethod
    def _kapsi_on_attack(unit, game_state):
        print(f">> [Habilidad Kapsi]: Reubicación táctica activada.")
        pos = None
        for y in range(5):
            for x in range(6):
                if game_state.board.get_unit_at(x, y) is unit:
                    pos = (x, y)
                    break
            if pos: break
            
        if not pos: return
        fx, fy = pos
        game_state.pending_ability = {
            'ability': 'kapsi_retreat',
            'unit_coords': (fx, fy)
        }
        print(">> [Kapsi] Selecciona una casilla adyacente para retirarte.")

    @staticmethod
    def _amira_presidenta_on_attack(unit, game_state):
        # Da +1 de daño a todas las unidades aliadas
        unit.static_abilities.append({"type": "buff_all_attack", "amount": 1})

    @staticmethod
    def _stefano_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Habilidad Stefano]: Stefano ya usó su habilidad este turno.")
            return

        if unit.health > 1:
            unit.health -= 1
            unit.attack += 1
            unit.ability_used_this_turn = True
            print(f">> [Habilidad Stefano]: Stefano sacrificó 1 HP. ATK actual: {unit.attack}, HP actual: {unit.health}")
        else:
            print(">> [Habilidad Stefano]: Stefano no tiene suficiente vida para sacrificar.")

    @staticmethod
    def _jose_oso_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(f">> [Habilidad Jose Oso]: {unit.name} ya usó su habilidad en este turno.")
            return False

        if unit.health > 4:
            unit.health -= 4
            unit.attack += 4
            unit.ability_used_this_turn = True
            print(f">> [Habilidad Jose Oso]: {unit.name} sacrificó 4 PV y ganó +4 de Ataque permanentemente. (HP: {unit.health}, ATK: {unit.attack})")
            return True
        else:
            print(f">> [Habilidad Jose Oso]: {unit.name} no tiene suficiente vida para activar su habilidad (requiere más de 4 PV).")
            return False

    @staticmethod
    def _jose_enmascarado_on_attack(unit, game_state):
        unit.attack = max(1, unit.attack // 2) # Reduce el daño base a la mitad, mínimo 1
        
        # Después de su primer ataque, su rango de ataque vuelve a 1
        if getattr(unit, 'range_atk', 1) > 1:
            unit.range_atk = 1
        
        print(f">> [Habilidad Jose Enmascarado]: Efecto post-ataque. Daño reducido a {unit.attack}. Rango ajustado a {unit.range_atk}.")

    @staticmethod
    def _chino_quemadas_on_damage_received(unit, damage, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            return damage
        
        # Definimos el origen (donde está Chino ahora) 
        pos = None
        for y in range(5):
            for x in range(6):
                if game_state.board.get_unit_at(x, y) is unit:
                    pos = (x, y)
                    break
            if pos: break

        if not pos:
            return damage # Por si acaso no se encuentra
            
        fx, fy = pos # ¡Ahora sí tenemos fx y fy!
        effective_speed = game_state.get_effective_stats(unit)["speed"]

        # --- Lógica de Decisión ---
        tx, ty = None, None

        player = game_state.players[unit.owner_id]
        if getattr(player, 'is_ai', False):
            # LA IA BUSCA ESCAPAR: Busca la primera casilla válida en su rango de velocidad
            print(f">> [IA] Chino Quemadas está calculando una ruta de escape...")
            for dx in range(-effective_speed, effective_speed + 1):
                for dy in range(-effective_speed, effective_speed + 1):
                    temp_tx, temp_ty = fx + dx, fy + dy
                    dist = abs(fx - temp_tx) + abs(fy - temp_ty)
                    
                    if dist <= effective_speed and dist > 0:
                        if game_state.board.is_within_bounds(temp_tx, temp_ty) and not game_state.board.is_occupied(temp_tx, temp_ty):
                            tx, ty = temp_tx, temp_ty
                            break # Encontró un lugar y se escapa
                if tx is not None: break
                
            if tx is not None and ty is not None:
                game_state.board.move_unit(fx, fy, tx, ty)
                print(f">> ¡ESQUIVA! Chino se movió a ({tx}, {ty}) y anuló los {damage} de daño.")
                unit.ability_used_this_turn = True
                return 0
        else:
            # JUGADOR HUMANO
            game_state.pending_ability = {
                'ability': 'chino_quemadas',
                'unit_coords': (fx, fy),
                'speed': effective_speed
            }
            print(f">> [Habilidad Chino Quemadas]: ¡Recibiste daño! Selecciona una casilla para esquivar (anula daño).")
            AudioManager.play_sfx('quemadasdodge')
            unit.ability_used_this_turn = True
            return 0
        
        return damage
    @staticmethod
    def _STEAM_on_turn_start(unit, game_state):
        tags = str(getattr(unit, 'groups', '')).lower()
        if 'derma-patch' in tags or 'dermapatch' in tags or int(unit.id) in (22, 106):
            if unit.health < unit.max_health:
                healed = unit.heal(2, game_state)
                if healed > 0:
                    print(f">> [Habilidad STEAM]: {unit.name} ha recibido {healed} HP de curación.")
                    if unit.owner_id == 0:
                        try:
                            from src.domain.mission_manager import MissionManager
                            MissionManager.track_heal(0, healed, getattr(unit, 'groups', ''))
                        except Exception:
                            pass
            if not getattr(unit, 'steam_first_turn_applied', False):
                unit.steam_first_turn_applied = True
                unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
                print(f">> [Habilidad STEAM]: {unit.name} gana +1 de Velocidad en su primer turno en el tablero.")
    
    @staticmethod
    def _nico_on_turn_start(unit, game_state):
        if getattr(unit, 'immobile_turns', 0) > 0:
            print(f">> [Habilidad Nico]: {unit.name} tiene {unit.immobile_turns} turnos de parálisis restantes.")
            if unit.immobile_turns == 0:
                print(f">> [Habilidad Nico]: {unit.name} se ha recuperado de la parálisis.")
    
    @staticmethod
    def _sofi_on_turn_start(unit, game_state):
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            target = game_state.board.get_unit_at(nx, ny)
            if target and target.owner_id == unit.owner_id and target.health < target.max_health:
                t_groups = str(getattr(target, 'groups', '')).lower()
                heal_amt = 3 if ('derma-patch' in t_groups or 'dermapatch' in t_groups or int(target.id) in (22, 106)) else 2
                target.health = min(target.max_health, target.health + heal_amt)
                print(f">> [Habilidad Sofi]: {target.name} ha recibido {heal_amt} HP de curación.")
                if unit.owner_id == 0:
                    try:
                        from src.domain.mission_manager import MissionManager
                        MissionManager.track_heal(0, heal_amt, getattr(target, 'groups', ''))
                    except Exception:
                        pass
                break
                
    @staticmethod
    def _iara_on_damage_received(unit, damage, game_state):
        count = sum(
            1 for u in game_state.board.get_all_units(unit.owner_id)
            if 'tralaleros' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)
        )
        if count >= 2:
            reduced = max(0, damage - 2)
            print(f">> [Iara] Reduce el daño recibido en 2 ({damage} -> {reduced}).")
            return reduced
        return damage
    
    @staticmethod
    def _daniela_on_attack(unit, game_state):
        # La bonificación +2 de Daniela ahora se aplica únicamente durante el ataque
        # al enemigo con más PV en game_state.py (no permanente).
        return 

    @staticmethod
    def _dante_economista_main_ability(unit, game_state):
        player = game_state.get_current_player()
        player.d_economia_cost_reduction_active = True
    
    @staticmethod
    def _martina_nueva_on_enter(unit, game_state):
        # Da +3 de vida máxima a TODAS las unidades aliadas
        for u in game_state.board.get_all_units():
            if u.id != unit.id and u.owner_id == unit.owner_id: # No modificarse a sí misma y no curar a enemigos
                u.max_health += 3
                u.health = min(u.max_health, u.health + 3) # Si ya tenía vida, se la aumenta
                print(f">> [Habilidad Martina Nueva]: {u.name} ha ganado +3 de vida máxima.")
                
    @staticmethod
    def _martina_nueva_on_damage_received(unit, damage, game_state):
        # Mientras tenga al menos un aliado adyacente, reduce en 2 todo el daño recibido.
        has_adj = False
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            adj = game_state.board.get_unit_at(nx, ny)
            if adj and adj.owner_id == unit.owner_id:
                has_adj = True
                break
        if has_adj:
            print(f">> [Habilidad Martina Nueva]: {unit.name} ha reducido el daño recibido en 2.")
            return max(0, damage - 2)
        return damage

    @staticmethod
    def _nico_on_activate(unit, game_state):
        if unit.immobile_turns == 0:
            unit.immobile_turns = 3
            unit.attack += 2
            unit.ability_used_this_turn = True
            print(f">> [Habilidad Nico]: {unit.name} no puede moverse por 2 turnos y ha ganado +2 de daño.")
        else:
            print(f">> [Habilidad Nico]: {unit.name} no puede moverse. Ya tiene {unit.immobile_turns} turnos inmovil restantes.")
    
    @staticmethod
    def _crisby_airsoft_on_activate(unit, game_state):
        if getattr(unit, 'has_moved', False):
            print(f">> [Habilidad Crisby Airsoft]: No se puede activar debido a que ya se ha movido esta unidad.")
            return
            
        pos = None
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                if game_state.board.get_unit_at(x, y) is unit:
                    pos = (x, y)
                    break
            if pos: break
            
        if not pos: return
        fx, fy = pos
        
        for nx, ny in game_state.board.get_neighbors(fx, fy):
            target = game_state.board.get_unit_at(nx, ny)
            if target and target.owner_id != unit.owner_id:
                target.immobile_turns = 2
                unit.ability_used_this_turn = True
                print(f">> [Habilidad Crisby Airsoft]: {target.name} no puede moverse por 1 turno.")
                break

    @staticmethod
    def _cutino_on_activate(unit, game_state):
        player = game_state.players[unit.owner_id]
        if player.current_energy < 3: return False
        
        game_state.pending_ability = {
            'ability': 'cutino_summon',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Cutiño] Selecciona una casilla adyacente vacía para invocar a Gandan.")
        return True

    @staticmethod
    def _zander_on_activate(unit, game_state):
        game_state.pending_ability = {
            'ability': 'zander_move_1',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Zander] Selecciona al aliado que quieres mover (Paso 1/2).")
        if game_state.pending_ability:
            unit.ability_used_this_turn = True
        return True

    @staticmethod
    def _dante_yukata_on_activate(unit, game_state):
        game_state.pending_ability = {
            'ability': 'dante_yukata_attack',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        eff_range = game_state.get_effective_stats(unit)["range_atk"]
        print(f">> [Dante Yukata] Selecciona a un enemigo a rango {eff_range + 1} para atacar con Miku Peluche.")
        if game_state.pending_ability:
            unit.ability_used_this_turn = True
        return True

    @staticmethod
    def _dragon_menor_on_turn_start(unit, game_state):
        unit.turns_alive = getattr(unit, 'turns_alive', 0) + 1
        
        if unit.turns_alive == 2:
            cx, cy = unit.pos_x, unit.pos_y
            target_x = 5 if unit.owner_id == 0 else 0

            # Inflige 10 de daño directo a cada unidad enemiga en esa fila (y = cy)
            for ex in range(game_state.board.width):
                enemy_u = game_state.board.get_unit_at(ex, cy)
                if enemy_u and int(enemy_u.owner_id) != int(unit.owner_id):
                    print(f">> [Dragón Menor] ¡Inflige 10 de daño directo a {enemy_u.name} en ({ex}, {cy})!")
                    murio = enemy_u.take_damage(10, game_state, source="ability")
                    if murio:
                        if enemy_u.rarity == "Excelencia":
                            game_state.excelenciaactive -= 1
                        game_state.board.remove_unit(ex, cy)
            
            if target_x != cx:
                occupant = game_state.board.get_unit_at(target_x, cy)
                se_puede_mover = True
                
                if occupant:
                    dx = 1 if unit.owner_id == 0 else -1
                    new_occ_x = target_x + dx
                    
                    # 1. Intentar empujar a la casilla trasera
                    if game_state.board.is_within_bounds(new_occ_x, cy) and not game_state.board.is_occupied(new_occ_x, cy):
                        game_state.board.move_unit(target_x, cy, new_occ_x, cy)
                        print(f">> [Dragón] ¡Empujó a {occupant.name} a ({new_occ_x}, {cy})!")
                    
                    # 2. Si no hay espacio, intentar desplazar a una casilla adyacente en su columna
                    else:
                        moved = False
                        for dy in (-1, 1):
                            ny = cy + dy
                            if game_state.board.is_within_bounds(target_x, ny) and not game_state.board.is_occupied(target_x, ny):
                                game_state.board.move_unit(target_x, cy, target_x, ny)
                                print(f">> [Dragón] ¡Desplazó a {occupant.name} a ({target_x}, {ny})!")
                                moved = True
                                break
                        if not moved:
                            se_puede_mover = False
                            print(f">> [Dragón] {occupant.name} no pudo ser desplazado y bloqueó el avance.")
                
                # 3. Solo avanza si la casilla destino está vacía
                if se_puede_mover:
                    game_state.board.move_unit(cx, cy, target_x, cy)
                    print(f">> [Dragón] ¡Se abalanzó al extremo opuesto de la fila ({target_x}, {cy})!")

    @staticmethod
    def _gandan_on_death(unit, game_state):
        print(f">> [Gandan] ¡Gandan explotó en ({unit.pos_x}, {unit.pos_y})!")
        for nx, ny in list(game_state.board.get_neighbors(unit.pos_x, unit.pos_y)):
            target = game_state.board.get_unit_at(nx, ny)
            if target:
                murio = target.take_damage(3, game_state)
                if murio:
                    game_state.board.remove_unit(nx, ny)

    @staticmethod
    def _spell_71_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        _, ty = target
        
        has_3nai = False
        allies = []
        for x in range(game_state.board.width):
            u = game_state.board.get_unit_at(x, ty)
            if u and u.owner_id == game_state.current_player_id:
                allies.append(u)
                if '3_nai' in str(getattr(u, 'groups', '')).lower():
                    has_3nai = True
                    
        heal_amt = 5
        for u in allies:
            healed = u.heal(heal_amt, game_state)
            print(f">> [Tren] {u.name} se curó {healed} PV.")
            if '3_nai' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106):
                u.temporary_buffs.append({"type": "attack", "amount": 1, "duration": 1})
                print(f">> [Tren] {u.name} (3_NAI) gana además +1 de Ataque este turno.")
            if game_state.current_player_id == 0 and healed > 0:
                try:
                    from src.domain.mission_manager import MissionManager
                    MissionManager.track_heal(0, healed, getattr(u, 'groups', ''))
                except Exception:
                    pass
        return True

    @staticmethod
    def _spell_72_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit: return False
        
        musico_count = 0
        for y in range(game_state.board.height):
            for x in range(game_state.board.width):
                u = game_state.board.get_unit_at(x, y)
                if u and u.owner_id == game_state.current_player_id:
                    if 'músico' in str(getattr(u, 'groups', '')).lower() or 'musico' in str(getattr(u, 'groups', '')).lower():
                        musico_count += 1
                        
        if musico_count > 0:
            boost = musico_count * 2
            target_unit.temporary_buffs.append({"type": "attack", "amount": boost, "duration": 1})
            print(f">> [Trombón] {target_unit.name} gana +{boost} de Ataque este turno (+2 por cada uno de los {musico_count} Músicos).")
        return True

    @staticmethod
    def _rafa_on_attack(unit, game_state):
        unit.immobile_turns = 3
        print(f">> [Rafa] Debe recargar, estará inmovilizado por 1 turno.")

    @staticmethod
    def _spell_76_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit: return False
        
        target_unit.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'artista' in tags:
            target_unit.temporary_buffs.append({"type": "range_atk", "amount": 1, "duration": 1})
            print(f">> [Lienzo de Arte] {target_unit.name} gana +2 Ataque y +1 Rango este turno.")
        else:
            print(f">> [Lienzo de Arte] {target_unit.name} gana +2 Ataque este turno.")
        return True

    @staticmethod
    def _spell_77_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit or target_unit.owner_id != game_state.current_player_id: 
            return False
        
        target_unit.health = min(target_unit.max_health, target_unit.health + 6)
        print(f">> [Ensayo PAES] {target_unit.name} recuperó 6 PV.")
        if target_unit.owner_id == 0:
            try:
                from src.domain.mission_manager import MissionManager
                MissionManager.track_heal(0, 6, getattr(target_unit, 'groups', ''))
            except Exception:
                pass
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'literatura' in tags or 'tecnológico' in tags or 'tecnologico' in tags or 'nuevo' in tags:
            player = game_state.players[game_state.current_player_id]
            if player.deck and len(player.hand) < 10:
                drawn = player.deck.pop(0)
                player.hand.append(drawn)
                print(f">> [Ensayo PAES] ¡Robaste a {drawn.name}!")
        return True

    @staticmethod
    def _axel_on_damage_receaved(unit, game_state, source="attack"):
        if source != "attack":
            return
        cur_bonus = getattr(unit, 'axel_bonus_count', 0)
        if cur_bonus >= 4:
            print(f">> [Habilidad Axel]: {unit.name} ya alcanzó el máximo de +4 de Ataque.")
            return
        unit.attack += 1
        unit.axel_bonus_count = cur_bonus + 1
        print(f">> [Habilidad Axel]: {unit.name} ha ganado +1 de daño permanente ({unit.axel_bonus_count}/4).")

    @staticmethod
    def _spell_82_effect(card, target, game_state):
        # Da más 6 de vida máxima a una unidad. (Curando esa cantidad)
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit: return False
        
        target_unit.max_health += 6
        target_unit.health = min(target_unit.max_health, target_unit.health + 6)
        print(f">> [Gorro Soviético] {target_unit.name} ha ganado +6 de vida máxima.")
        return True

    @staticmethod
    def _dante_olimpiadas_on_enter(unit, game_state):
        # Robar carta. Y obtiene el 50% de energia del costo de la carta
        player = game_state.players[unit.owner_id]
        if player.deck:
            drawn_card = player.deck.pop(0)
            player.hand.append(drawn_card)
            print(f">> [Habilidad Dante Olimpiadas]: Robaste {drawn_card.name}")
            player.current_energy += (drawn_card.cost // 2)
            print(f">> [Habilidad Dante Olimpiadas]: Obtuvo {drawn_card.cost // 2} de energia.")
        else:
            print(">> [Habilidad Dante Olimpiadas]: Mazo vacío, no se puede robar.")

    @staticmethod
    def _dante_on_evolve(unit, game_state):
        # Gana +1 de velocidad y devuelve 1 de energia.
        unit.speed += 1
        game_state.players[unit.owner_id].current_energy += 1
        print(f">> [Habilidad Dante]: {unit.name} ha ganado +1 de velocidad y devuelve 1 de energia.")

    # =============================================
    # NUEVAS HABILIDADES: CARTAS 89-122
    # =============================================

    # --- CONTRAATAQUE: Ariana & Camila (89) ---
    @staticmethod
    def _ariana_camila_counter(unit, damage, game_state, source="attack", attacker=None):
        if source != "attack" or damage <= 0:
            return
        counter_dmg = int(damage * 35 // 100)
        if counter_dmg <= 0:
            return
        target_attacker = attacker or getattr(game_state, 'current_attacker', None)
        if target_attacker and target_attacker.owner_id != unit.owner_id and target_attacker.health > 0:
            print(f">> [Ariana & Camila] ¡Contraataque! Devuelve {counter_dmg} de daño (35% de {damage}) a {target_attacker.name}!")
            if target_attacker.take_damage(counter_dmg, game_state, source="counter"):
                print(f">> ¡{target_attacker.name} ha sido derrotado por el contraataque!")
                game_state.board.remove_unit(target_attacker.pos_x, target_attacker.pos_y)
            return

    # --- IARA METRALLETA (96) ---
    @staticmethod
    def _iara_metralleta_on_turn_start(unit, game_state):
        unit.attack = max(0, unit.attack + 2)
        print(f">> [Iara Metralleta] ¡{unit.name} gana +2 de daño este turno!")

    @staticmethod
    def _iara_metralleta_on_attack(unit, game_state):
        unit.attack = max(0, unit.attack - 4)
        print(f">> [Iara Metralleta] ¡{unit.name} pierde 4 de daño tras atacar! (ATK: {unit.attack})")

    # --- HECHIZO 97: Huevos de Dinosaurio ---
    @staticmethod
    def _spell_97_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'tralaleros' in tags:
            target_unit.has_shield = True
            print(f">> [Huevos de Dinosaurio] ¡{target_unit.name} recibió un Escudo (reduce mitad de daño en próximo ataque)!")
        else:
            print(f">> [Huevos de Dinosaurio] {target_unit.name} no es Tralaleros. Sin efecto de escudo.")
        return True

    # --- HECHIZO 98: Reciclaje ---
    @staticmethod
    def _spell_98_effect(card, target, game_state):
        game_state.pending_ability = {
            'ability': 'reciclaje'
        }
        print(">> [Reciclaje] Selecciona una unidad aliada para devolverla a tu mano.")
        return True

    # --- RICHI DISCURSO (99) ---
    @staticmethod
    def _richi_discurso_on_death(unit, game_state):
        from src.infrastructure.loaders.card_loader import CardLoader
        dante_discurso = CardLoader.get_card_stats_by_id(100)
        dante_discurso.owner_id = unit.owner_id
        pos_x, pos_y = unit.pos_x, unit.pos_y
        # Se invoca en la misma posición donde murió Richi
        # (trigger_on_death se llama antes de remove_unit en unit.take_damage, pero
        # la unidad ya se va a quitar, así que programamos la invocación post-muerte)
        game_state._pending_summon_on_death = {
            'card': dante_discurso,
            'pos': (pos_x, pos_y)
        }
        print(f">> [Richi Discurso] Al morir, invocará a Dante (Discurso) en ({pos_x}, {pos_y})!")

    # --- CERDO (105) ---
    @staticmethod
    def _cerdo_on_death(unit, game_state):
        original = getattr(unit, '_original_card_data', None)
        if original:
            from src.infrastructure.loaders.card_loader import CardLoader
            restored = CardLoader.get_card_stats_by_id(int(original['id']))
            restored.owner_id = unit.owner_id
            game_state._pending_summon_on_death = {
                'card': restored,
                'pos': (unit.pos_x, unit.pos_y)
            }
            print(f">> [Cerdo] Al destruirse, {original['name']} volverá a la vida!")

    # --- JOEL HOMBRE ARÁCNIDO (101) ---
    @staticmethod
    def _joel_aracnido_on_activate(unit, game_state):
        if getattr(unit, 'is_anchored', False):
            unit.is_anchored = False
            print(f">> [Joel Arácnido] ¡{unit.name} se ha desanclado! Puede moverse normalmente.")
        else:
            unit.is_anchored = True
            unit.temporary_buffs.append({"type": "speed_set", "value": 0, "duration": 99})
            print(f">> [Joel Arácnido] ¡{unit.name} se ha anclado! Velocidad = 0. Bloquea movimiento enemigo.")
        unit.ability_used_this_turn = True

    # --- RICARDO WONKA (102) ---
    @staticmethod
    def _ricardo_wonka_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Ricardo Wonka] Ya has usado la habilidad este turno.")
            return
        player = game_state.players[unit.owner_id]
        if getattr(player, 'cant_heal_turns', 0) == 0:
            healed = unit.heal(4, game_state)
            print(f">> [Ricardo Wonka] ¡Se curó {healed} PV! (Vida: {unit.health}/{unit.max_health})")
        else:
            print(">> [Ricardo Wonka] No puede curarse (efecto anti-curación activo).")
        unit.attack += 1
        unit.ability_used_this_turn = True
        print(f">> [Ricardo Wonka] ¡Gana +1 de Ataque permanentemente! (ATK: {unit.attack})")

    # --- HELEN CIENTÍFICA (103) ---
    @staticmethod
    def _helen_cientifica_on_activate(unit, game_state):
        if not getattr(unit, 'revive_available', False):
            print(">> [Helen Científica] Ya usó su habilidad de revivir en esta partida.")
            return
        dead_list = getattr(unit, 'dead_musicians_after_entry', [])
        if not dead_list:
            print(">> [Helen Científica] No hay Músicos muertos que revivir (deben haber muerto después de su invocación).")
            return
        game_state.pending_ability = {
            'ability': 'helen_cientifica',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        names = ', '.join([d['name'] for d in dead_list])
        print(f">> [Helen Científica] Músicos disponibles para revivir: {names}. Selecciona una casilla vacía.")

    # --- MARGARET CIRCE (104) ---
    @staticmethod
    def _margaret_circe_on_activate(unit, game_state):
        player = game_state.players[unit.owner_id]
        if player.current_energy < 3:
            print(">> [Margaret Circe] Energía insuficiente (necesitas 3).")
            return
        game_state.pending_ability = {
            'ability': 'margaret_circe',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Margaret Circe] Selecciona un enemigo adyacente para convertirlo en Cerdo.")

    # --- EVOLUCIONES ---
    @staticmethod
    def _rin_rey_on_evolve(unit, game_state):
        # Rin (22) base ability: effects of environment regardless of tag
        # Rin Rey evolves that: keeps it and adds +2 adj damage aura
        unit.static_abilities.append({"type": "buff_adj_attack", "amount": 2})
        print(f">> [Evolución Rin Rey] ¡{unit.name} gana aura +2 Daño a adyacentes!")

    @staticmethod
    def _ami_reina_on_evolve(unit, game_state):
        # Evolución de Ami (Presidenta): Al entrar evolucionando, robas 1 carta.
        # Antes de declarar un ataque, todos los aliados ganan +1 de Ataque (gestionado en game_state.py).
        player = game_state.players[unit.owner_id]
        game_state.draw_card(player)
        print(f">> [Evolución Ami Reina] ¡Robas 1 carta! Antes de atacar, todos los aliados ganan +1 de Ataque.")

    @staticmethod
    def _ale_alianza_on_evolve(unit, game_state):
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            adj = game_state.board.get_unit_at(nx, ny)
            if adj and adj.owner_id == unit.owner_id:
                if 'alianza azulada' not in str(getattr(adj, 'groups', '')).lower():
                    adj.groups = (str(adj.groups) + ", Alianza Azulada").strip(", ")
                adj.max_health += 2
                adj.heal(2, game_state)
                print(f">> [Evolución Ale Alianza] ¡{adj.name} añadió la etiqueta 'Alianza Azulada' y ganó +2 Vida Máxima!")
        player = game_state.players[unit.owner_id]
        game_state.draw_card(player)
        print(f">> [Evolución Ale Alianza] ¡Robas 1 carta!")

    @staticmethod
    def _dante_fuerza_estelar_on_evolve(unit, game_state):
        unit.has_first_move_buff = True
        print(f">> [Evolución Dante Fuerza Estelar] ¡+1 de Velocidad en su primer movimiento!")

    # --- AMI REINA (107) ON ATTACK ---
    @staticmethod
    def _ami_reina_on_attack(unit, game_state):
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            adj = game_state.board.get_unit_at(nx, ny)
            if adj and adj.owner_id == unit.owner_id and adj.health < adj.max_health:
                adj.health = min(adj.max_health, adj.health + 2)
                print(f">> [Ami Reina] ¡{adj.name} recuperó 2 PV al atacar! (Vida: {adj.health})")

    # --- MARGARITA & HELEN LIENZOS (110) ON ATTACK ---
    @staticmethod
    def _margarita_helen_lienzos_on_attack(unit, game_state):
        for u in game_state.board.get_all_units(unit.owner_id):
            tags = str(getattr(u, 'groups', '')).lower()
            if ('artista' in tags or 'literatura' in tags) and u.health < u.max_health:
                u.health = min(u.max_health, u.health + 2)
                print(f">> [Margarita & Helen Lienzos] ¡{u.name} recuperó 2 PV!")

    # --- HECHIZO 113: Armadura Esponja ---
    @staticmethod
    def _spell_113_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        target_unit.max_health += 6
        target_unit.health += 6
        target_unit.has_shield = True
        print(f">> [Armadura Esponja] ¡{target_unit.name} ganó +6 de Vida y un Escudo!")
        return True

    # --- HECHIZO 114: Armadura Plancton ---
    @staticmethod
    def _spell_114_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        target_unit = game_state.board.get_unit_at(*target)
        if not target_unit: return False
        target_unit.speed += 1
        print(f">> [Armadura Plancton] ¡{target_unit.name} ganó +1 de Velocidad permanente! (Velocidad: {target_unit.speed})")
        return True

    # --- HECHIZO 115: Misión Imposible ---
    @staticmethod
    def _spell_115_effect(card, target, game_state):
        game_state.pending_ability = {
            'ability': 'mision_imposible_1'
        }
        print(">> [Misión Imposible] Selecciona una unidad aliada para moverla (hasta 3 casillas).")
        return True

    # --- CAPORAL (117) ---
    @staticmethod
    def _caporal_on_activate(unit, game_state):
        uid = int(unit.id)
        if uid == 117:
            if getattr(unit, 'fuse_cooldown', 0) > 0:
                print(f">> [Caporal] {unit.name} tiene un cooldown de {unit.fuse_cooldown} turno(s) antes de poder separarse.")
                return
            # Separarse
            game_state.pending_ability = {
                'ability': 'caporal_split',
                'source_coords': (unit.pos_x, unit.pos_y)
            }
            print(">> [Caporal] Selecciona una casilla adyacente vacía para separarse.")
        elif uid in (118, 119):
            if getattr(unit, 'fuse_cooldown', 0) > 0:
                print(f">> [Caporal] {unit.name} tiene un cooldown de {unit.fuse_cooldown} turno(s) antes de poder fusionarse.")
                return
            # Reunirse: Buscar si el otro Caporal está adyacente
            other_id = 119 if uid == 118 else 118
            for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
                other = game_state.board.get_unit_at(nx, ny)
                if other and int(other.id) == other_id and other.owner_id == unit.owner_id:
                    if getattr(other, 'fuse_cooldown', 0) > 0:
                        print(f">> [Caporal] La otra mitad ({other.name}) tiene un cooldown de {other.fuse_cooldown} turno(s) antes de poder fusionarse.")
                        return
                    combined_hp = unit.health + other.health
                    from src.infrastructure.loaders.card_loader import CardLoader
                    caporal = CardLoader.get_card_stats_by_id(117)
                    caporal.owner_id = unit.owner_id
                    caporal.health = min(caporal.max_health, combined_hp + 4)
                    caporal.fuse_cooldown = 1
                    caporal.has_moved = True
                    caporal.has_attacked = True
                    caporal.ability_used_this_turn = True
                    game_state.board.remove_unit(nx, ny)
                    game_state.board.remove_unit(unit.pos_x, unit.pos_y)
                    game_state.board.set_unit_at(unit.pos_x, unit.pos_y, caporal)
                    print(f">> [Caporal] ¡Reunidos! Vida combinada + 4 PV de curación: {caporal.health}/{caporal.max_health}.")
                    return
            print(">> [Caporal] No hay otra mitad adyacente para reunirse.")

    # --- HECHIZO 121: Sesión de Manicure ---
    @staticmethod
    def _spell_121_effect(card, target, game_state):
        player = game_state.players[game_state.current_player_id]
        if getattr(player, 'cant_heal_turns', 0) == 0:
            player.health = min(80, player.health + 4)
            print(f">> [Sesión de Manicure] ¡Tu Base recuperó 4 PV! (Vida Base: {player.health}/80)")
        else:
            print(f">> [Sesión de Manicure] No se puede curar (efecto anti-curación activo).")
        
        if isinstance(target, tuple):
            target_unit = game_state.board.get_unit_at(*target)
            if target_unit and target_unit.owner_id == game_state.current_player_id:
                tags = str(getattr(target_unit, 'groups', '')).lower()
                if 'jackpots' in tags or 'tecnológico' in tags or 'tecnologico' in tags or int(target_unit.id) in (22, 106):
                    target_unit.temporary_buffs.append({"type": "attack", "amount": 5, "duration": 1})
                    print(f">> [Sesión de Manicure] ¡{target_unit.name} también gana +5 de Ataque este turno!")
        jackpot_count = sum(
            1 for u in game_state.board.get_all_units(game_state.current_player_id)
            if 'jackpots' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)
        )
        if jackpot_count >= 2:
            game_state.draw_card(player)
            print(f">> [Sesión de Manicure] ¡Controlas {jackpot_count} unidades Jackpots! Robas 1 carta.")
        return True

    # --- HECHIZO 122: El Nuevo Testamento Mini ---
    @staticmethod
    def _spell_122_effect(card, target, game_state):
        player = game_state.players[game_state.current_player_id]
        if target == 'B':
            enemy_id = 1 - game_state.current_player_id
            enemy_player = game_state.players[enemy_id]
            enemy_player.health -= 4
            print(f">> [Nuevo Testamento Mini] ¡Inflige 4 de daño a la Base enemiga! (Vida Base: {enemy_player.health}/80)")
        elif isinstance(target, tuple):
            target_unit = game_state.board.get_unit_at(*target)
            if not target_unit or target_unit.owner_id == game_state.current_player_id:
                return False
            murio = target_unit.take_damage(4, game_state)
            print(f">> [Nuevo Testamento Mini] ¡{target_unit.name} recibió 4 de daño!")
            if murio:
                game_state.board.remove_unit(*target)
        else:
            return False

        # Si tienes 2 o más Literatura, haces 1 de daño extra durante 5 turnos
        lit_count = 0
        for u in game_state.board.get_all_units(game_state.current_player_id):
            tags = str(getattr(u, 'groups', '')).lower()
            if 'literatura' in tags:
                lit_count += 1
        if lit_count >= 2:
            player.extra_damage_turns = 5
            player.extra_damage_amount = 1
            print(f">> [Nuevo Testamento Mini] ¡Tienes {lit_count} cartas de Literatura! Tus unidades infligen +1 de daño extra durante 5 turnos.")
        return True

    # --- HECHIZO 123: Escuadrón Conejo ---
    @staticmethod
    def _spell_123_effect(card, target, game_state):
        player = game_state.get_current_player()
        player.bonus_energy_next_turn = getattr(player, 'bonus_energy_next_turn', 0) + 2
        print(f">> [Escuadrón Conejo] ¡Generarás +2 de Energía en tu siguiente turno!")
        
        has_required_ally = any(
            'placeholder' in str(getattr(u, 'groups', '')).lower() or int(getattr(u, 'id', -1)) in (22, 106)
            for u in game_state.board.get_all_units(game_state.current_player_id)
        )
        if has_required_ally:
            game_state.draw_card(player)
            print(f">> [Escuadrón Conejo] ¡Controlas un aliado PlaceHolder! Has robado 1 carta.")
        return True

    # --- HECHIZO 125: Competencia Internacional ---
    @staticmethod
    def _spell_125_effect(card, target, game_state):
        if not isinstance(target, tuple): return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit or target_unit.owner_id != game_state.current_player_id:
            print(">> [Competencia Internacional] Selecciona una unidad aliada válida.")
            return False
            
        trans_map = {
            17: 126, # Richi -> Richi (Dermapatch)
            13: 127, # Emi -> Emi (Dermapatch)
            14: 128, # Sofi -> Sofi (Dermapatch)
            15: 129  # Daniela -> Daniela (Dermapatch)
        }
        target_id = int(target_unit.id)
        if target_id not in trans_map:
            print(">> [Competencia Internacional] El objetivo debe ser Richi (17), Emi (13), Sofi (14) o Daniela (15).")
            return False
            
        new_id = trans_map[target_id]
        from src.infrastructure.loaders.card_loader import CardLoader
        new_unit = CardLoader.get_card_stats_by_id(new_id)
        new_unit.owner_id = target_unit.owner_id
        new_unit.health = new_unit.max_health
        new_unit.has_moved = getattr(target_unit, 'has_moved', False)
        new_unit.has_attacked = getattr(target_unit, 'has_attacked', False)
        if int(new_id) == 126:
            new_unit.has_shield = True
        game_state.board.set_unit_at(tx, ty, new_unit)
        game_state.draw_card(game_state.players[game_state.current_player_id])
        print(f">> [Competencia Internacional] ¡{target_unit.name} ha sido transformado en {new_unit.name} con PV completos ({new_unit.health}/{new_unit.max_health}) y robas 1 carta!")
        return True

    # --- HECHIZO 137: Prueba del Libro Complementario ---
    @staticmethod
    def _spell_137_effect(card, target, game_state):
        import random
        enemy_id = 1 - game_state.current_player_id
        enemies = game_state.board.get_all_units(enemy_id)
        if not enemies:
            print(">> [Prueba del Libro Complementario] El rival no tiene unidades en el tablero.")
            return True
            
        selected_enemies = random.sample(enemies, min(2, len(enemies)))
        has_lit = any('literatura' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)
                      for u in game_state.board.get_all_units(game_state.current_player_id))
        
        for e in selected_enemies:
            e.immobile_turns = max(getattr(e, 'immobile_turns', 0), 2)
            print(f">> [Prueba del Libro Complementario] {e.name} ha sido inmovilizado por 1 turno.")
            if has_lit:
                e.temporary_buffs.append({"type": "attack", "amount": -2, "duration": 1})
                print(f">> [Prueba del Libro Complementario] Al controlar aliados de Literatura, reduce el Ataque de {e.name} en -2 por 1 turno.")
        return True

    # --- UNIDAD 128: Sofi (Dermapatch) ---
    @staticmethod
    def _sofi_dermapatch_on_turn_start(unit, game_state):
        allies = [u for u in game_state.board.get_all_units(unit.owner_id) if u.health < u.max_health]
        if allies:
            lowest = min(allies, key=lambda u: u.health)
            healed = lowest.heal(5, game_state)
            print(f">> [Sofi Dermapatch] Restaura {healed} PV al aliado más herido: {lowest.name} (Vida: {lowest.health}/{lowest.max_health}).")

    # --- UNIDAD 131: Vicente (Conejo Malo) ---
    @staticmethod
    def _vicente_conejo_malo_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Vicente Conejo Malo] Ya has usado la habilidad este turno.")
            return False
        game_state.pending_ability = {
            'ability': 'vicente_conejo_malo_buff',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Vicente Conejo Malo] Selecciona una unidad aliada para otorgar bonificación de Ataque (+3 si es FEV/Músico/Danza, sino +1).")
        return True

    @staticmethod
    def _vicente_conejo_malo_on_evolve(unit, game_state):
        enemy_id = 1 - unit.owner_id
        for e in game_state.board.get_all_units(enemy_id):
            e.immobile_turns = max(getattr(e, 'immobile_turns', 0), 1)
        print(f">> [Vicente Conejo Malo - Evolución] ¡Todas las unidades enemigas han sido inmovilizadas por 1 turno!")

    # --- UNIDAD 138: M. Ogrodnik ---
    @staticmethod
    def _m_ogrodnik_on_enter(unit, game_state):
        player = game_state.players[unit.owner_id]
        has_other_group = False
        for u in game_state.board.get_all_units(unit.owner_id):
            if u is not unit:
                groups_val = getattr(u, 'groups', None)
                if groups_val:
                    if isinstance(groups_val, list):
                        raw_tags = [str(g).strip().lower() for g in groups_val if str(g).strip()]
                    else:
                        raw_tags = [g.strip().lower() for g in str(groups_val).split(',') if g.strip()]
                    if any(t != 'nuevo' for t in raw_tags):
                        has_other_group = True
                        break
        if has_other_group:
            game_state.draw_card(player)
            print(f">> [M. Ogrodnik] ¡Controlas aliados de otros grupos sociales! Has robado 1 carta.")

    # --- UNIDAD 139: Margarita (Psíquica) ---
    @staticmethod
    def _margarita_psiquica_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Margarita Psíquica] Ya has usado la habilidad este turno.")
            return False
        if getattr(unit, 'immobile_turns', 0) > 0:
            print(">> [Margarita Psíquica] No puedes usar la habilidad mientras estás inmovilizada.")
            return False
        game_state.pending_ability = {
            'ability': 'margarita_psiquica_select',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Margarita Psíquica] Selecciona una unidad enemiga ubicada a hasta 2 casillas de distancia.")
        return True

    # --- UNIDAD 140: Crisby (Bunker de guerra) - Evolución ---
    @staticmethod
    def _crisby_bunker_on_evolve(unit, game_state):
        unit.range_atk += 1
        unit.attack += 3
        print(f">> [Crisby Bunker de Guerra - Evolución] ¡Gana +1 de Rango y +3 de Daño! (Rango: {unit.range_atk}, Ataque: {unit.attack})")

    # --- HECHIZO 141: Curis Graciosos ---
    @staticmethod
    def _spell_141_effect(card, target, game_state):
        player = game_state.players[game_state.current_player_id]
        allies = game_state.board.get_all_units(player.id)
        healed_count = 0
        for u in allies:
            tags = str(getattr(u, 'groups', '')).lower()
            if 'mish-neo' in tags or 'mish' in tags or int(u.id) in (22, 106):
                healed = u.heal(3, game_state)
                healed_count += 1
                print(f">> [Curis Graciosos] Restaura {healed} PV a {u.name} (Vida: {u.health}/{u.max_health}).")
        if healed_count == 0:
            print(">> [Curis Graciosos] No controlas unidades Mish-Neo o Mish en el tablero.")
        return True

    # --- HECHIZO 142: Carta de Comunismo ---
    @staticmethod
    def _spell_142_effect(card, target, game_state):
        player = game_state.players[game_state.current_player_id]
        allies = game_state.board.get_all_units(player.id)
        mish_count = 0
        for u in allies:
            tags = str(getattr(u, 'groups', '')).lower()
            if 'mish-og' in tags or 'mish' in tags or int(u.id) in (22, 106):
                mish_count += 1
        
        cards_to_draw = min(3, mish_count // 2)
        print(f">> [Carta de Comunismo] Controlas {mish_count} unidades Mish-OG / Mish en el campo.")
        if cards_to_draw > 0:
            for _ in range(cards_to_draw):
                game_state.draw_card(player)
            print(f">> [Carta de Comunismo] ¡Has robado {cards_to_draw} carta(s)!")
        else:
            print(">> [Carta de Comunismo] No controlas suficientes unidades Mish-OG / Mish (mínimo 2) para robar cartas.")
        return True

    # --- HECHIZO 146: Duelo de Katanas ---
    @staticmethod
    def _spell_146_effect(card, target, game_state):
        player_id = game_state.current_player_id
        enemy_id = 1 - player_id
        allies = game_state.board.get_all_units(player_id)
        enemies = game_state.board.get_all_units(enemy_id)

        if len(allies) < 2 or not enemies:
            print(">> [Duelo de Katanas] Necesitas al menos 2 aliados y 1 enemigo en el tablero.")
            return False

        def is_ph_or_jackpot(u):
            tags = str(getattr(u, 'groups', '')).lower()
            return 'placeholder' in tags or 'jackpots' in tags or int(u.id) in (22, 106)

        if not any(is_ph_or_jackpot(u) for u in allies):
            print(">> [Duelo de Katanas] Al menos una unidad aliada debe ser PlaceHolder o Jackpots.")
            return False

        # Determinar objetivo enemigo y pareja aliada opcional
        target_enemy = None
        forced_allies = None
        if isinstance(target, tuple) and len(target) == 2:
            u_at_target = game_state.board.get_unit_at(*target)
            if u_at_target and u_at_target.owner_id == enemy_id:
                target_enemy = u_at_target
        elif isinstance(target, dict):
            epos = target.get('enemy')
            if epos and isinstance(epos, tuple):
                u_at_target = game_state.board.get_unit_at(*epos)
                if u_at_target and u_at_target.owner_id == enemy_id:
                    target_enemy = u_at_target
            apos = target.get('allies')
            if isinstance(apos, (list, tuple)) and len(apos) == 2:
                u1 = game_state.board.get_unit_at(*apos[0])
                u2 = game_state.board.get_unit_at(*apos[1])
                if u1 and u2 and u1 is not u2 and u1.owner_id == player_id and u2.owner_id == player_id:
                    forced_allies = (u1, u2)

        candidate_enemies = [target_enemy] if target_enemy else enemies
        best_combo = None

        for e in candidate_enemies:
            ex, ey = e.pos_x, e.pos_y
            pairs = [forced_allies] if forced_allies else [
                (allies[i], allies[j]) for i in range(len(allies)) for j in range(i + 1, len(allies))
            ]
            for a1, a2 in pairs:
                if not (is_ph_or_jackpot(a1) or is_ph_or_jackpot(a2)):
                    continue
                d1 = abs(a1.pos_x - ex) + abs(a1.pos_y - ey)
                d2 = abs(a2.pos_x - ex) + abs(a2.pos_y - ey)
                if d1 <= 2 or d2 <= 2:
                    atk_total = (game_state.get_effective_stats(a1)["attack"] +
                                 game_state.get_effective_stats(a2)["attack"])
                    if best_combo is None or atk_total > best_combo[0]:
                        best_combo = (atk_total, a1, a2, e)

        if not best_combo:
            print(">> [Duelo de Katanas] No hay pareja aliada válida (con PlaceHolder/Jackpots) a ≤ 2 casillas de un enemigo.")
            return False

        total_damage, chosen_a1, chosen_a2, chosen_enemy = best_combo
        atk_1 = game_state.get_effective_stats(chosen_a1)["attack"]
        atk_2 = game_state.get_effective_stats(chosen_a2)["attack"]

        print(f">> [Duelo de Katanas] ¡{chosen_a1.name} ({atk_1} ATK) y {chosen_a2.name} ({atk_2} ATK) ejecutan un golpe coordinado sobre {chosen_enemy.name}!")
        murio = chosen_enemy.take_damage(total_damage, game_state, source="spell")
        print(f">> [Duelo de Katanas] {chosen_enemy.name} recibió {total_damage} de daño no-ataque.")

        if murio:
            print(f">>> ¡{chosen_enemy.name} ha sido derrotado! <<<")
            if chosen_enemy.rarity == "Excelencia":
                game_state.excelenciaactive -= 1
            game_state.board.remove_unit(chosen_enemy.pos_x, chosen_enemy.pos_y)
        return True

    # --- HECHIZO 147: Kiosco Clandestino ---
    @staticmethod
    def _spell_147_effect(card, target, game_state):
        player = game_state.players[game_state.current_player_id]
        allies = game_state.board.get_all_units(player.id)
        if not allies:
            print(">> [Kiosco Clandestino] No tienes unidades aliadas en el tablero.")
            return True
        for u in allies:
            tags = str(getattr(u, 'groups', '')).lower()
            is_ph = 'placeholder' in tags or int(u.id) in (22, 106)
            heal_amt = 4 if is_ph else 2
            healed = u.heal(heal_amt, game_state)
            if is_ph:
                u.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
                print(f">> [Kiosco Clandestino] {u.name} (PlaceHolder) restaura {healed} PV y gana +2 de Ataque este turno.")
            else:
                print(f">> [Kiosco Clandestino] {u.name} restaura {healed} PV (Vida: {u.health}/{u.max_health}).")
        return True

    # --- HECHIZO 148: Regreso Inesperado ---
    @staticmethod
    def _spell_148_effect(card, target, game_state):
        player_id = game_state.current_player_id
        target_unit = None
        if isinstance(target, tuple) and len(target) == 2:
            tx, ty = target
            u = game_state.board.get_unit_at(tx, ty)
            if u and u.owner_id == player_id:
                target_unit = u
            else:
                print(">> [Regreso Inesperado] Debes seleccionar una unidad aliada válida.")
                return False
        else:
            allies = game_state.board.get_all_units(player_id)
            if not allies:
                print(">> [Regreso Inesperado] No hay unidades aliadas en el tablero.")
                return False
            # Priorizar aliados Ex-estudiantes
            ex_allies = [u for u in allies if 'ex-estudiantes' in str(getattr(u, 'groups', '')).lower() or 'ex-estudiante' in str(getattr(u, 'groups', '')).lower()]
            target_unit = ex_allies[0] if ex_allies else allies[0]

        target_unit.attack += 2
        print(f">> [Regreso Inesperado] ¡{target_unit.name} gana +2 de Ataque permanentemente! (Ataque actual: {target_unit.attack})")
        
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'ex-estudiantes' in tags or 'ex-estudiante' in tags or int(target_unit.id) in (22, 106):
            target_unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
            print(f">> [Regreso Inesperado] Al ser Ex-estudiante, ¡{target_unit.name} gana además +1 de Velocidad este turno!")
        return True

    # --- HECHIZO 149: NicoNicoNi ---
    @staticmethod
    def _spell_149_effect(card, target, game_state):
        player_id = game_state.current_player_id
        target_unit = None
        if isinstance(target, tuple) and len(target) == 2:
            tx, ty = target
            u = game_state.board.get_unit_at(tx, ty)
            if not u or u.owner_id != player_id:
                print(">> [NicoNicoNi] Debes seleccionar una unidad aliada.")
                return False
            tags = str(getattr(u, 'groups', '')).lower()
            if not ('mish-og' in tags or 'mish' in tags or int(u.id) in (22, 106)):
                print(f">> [!] {u.name} no pertenece al grupo Mish-OG o Mish.")
                return False
            target_unit = u
        else:
            allies = game_state.board.get_all_units(player_id)
            mish_allies = [u for u in allies if 'mish-og' in str(getattr(u, 'groups', '')).lower() or 'mish' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106)]
            if not mish_allies:
                print(">> [NicoNicoNi] No controlas unidades Mish-OG o Mish en el tablero.")
                return False
            target_unit = mish_allies[0]

        target_unit.temporary_buffs.append({"type": "attack", "amount": 4, "duration": 1})
        eff_atk = game_state.get_effective_stats(target_unit)["attack"]
        print(f">> [NicoNicoNi] ¡{target_unit.name} recibe +4 de daño (Ataque) por 1 turno! (Ataque efectivo: {eff_atk})")
        return True

    # --- UNIDAD 171: Sabch (Jazz-guitar) ---
    @staticmethod
    def _sabch_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Sabch] Ya has usado la habilidad este turno.")
            return False
        if getattr(unit, 'immobile_turns', 0) > 0:
            print(">> [Sabch] No puedes cambiar de modalidad mientras estás inmovilizado.")
            return False

        current_mode = getattr(unit, 'sabch_mode', 'soporte')
        if current_mode == 'soporte':
            # Cambiar a modalidad Ataque: Adquiere +1 de rango y +4 de daño
            unit.sabch_mode = 'ataque'
            # Remover aura de soporte
            unit.static_abilities = [ab for ab in getattr(unit, 'static_abilities', [])
                                     if not (ab.get('type') == 'buff_tag_attack' and ab.get('tag') == ["sucesores", "jackpots", "tecnológico", "tecnologico"])]
            unit.range_atk += 1
            unit.attack += 4
            unit.ability_used_this_turn = True
            eff_stats = game_state.get_effective_stats(unit)
            print(f">> [Sabch] ¡Cambió a modalidad ATAQUE! (+1 Rango, +4 Daño -> Rango: {eff_stats['range_atk']}, Ataque: {eff_stats['attack']})")
        else:
            # Cambiar a modalidad Soporte: Da +1 de daño a todas las unidades Sucesores, Jackpots y Tecnológico
            unit.sabch_mode = 'soporte'
            unit.range_atk = max(1, unit.range_atk - 1)
            unit.attack = max(1, unit.attack - 4)
            # Reincorporar aura de soporte si no está
            has_aura = any(ab.get('type') == 'buff_tag_attack' and ab.get('tag') == ["sucesores", "jackpots", "tecnológico", "tecnologico"]
                           for ab in getattr(unit, 'static_abilities', []))
            if not has_aura:
                unit.static_abilities.append({
                    "type": "buff_tag_attack",
                    "tag": ["sucesores", "jackpots", "tecnológico", "tecnologico"],
                    "amount": 1
                })
            unit.ability_used_this_turn = True
            eff_stats = game_state.get_effective_stats(unit)
            print(f">> [Sabch] ¡Cambió a modalidad SOPORTE! (Otorga +1 de Ataque a unidades Sucesores, Jackpots y Tecnológico. Rango: {eff_stats['range_atk']}, Ataque: {eff_stats['attack']})")

        return True

# --- UNIDAD 152: Ami (Pesadillas) ---
    @staticmethod
    def _ami_pesadillas_on_enter(unit, game_state):
        if getattr(unit, 'is_clone', False):
            return
        ox, oy = unit.pos_x, unit.pos_y
        sym_x = ox
        sym_y = (game_state.board.height - 1) - oy
        if not game_state.board.is_within_bounds(sym_x, sym_y):
            return
        if game_state.board.is_occupied(sym_x, sym_y):
            occupant = game_state.board.get_unit_at(sym_x, sym_y)
            print(f">> [Ami Pesadillas] ¡Casilla simétrica ({sym_x}, {sym_y}) ocupada por {occupant.name}! El clon explota e inflige 5 de daño.")
            occupant.take_damage(5, game_state, source="clon_explosion")
        else:
            import copy
            clone = copy.deepcopy(unit)
            clone.is_clone = True
            clone.owner_id = unit.owner_id
            clone.pos_x = sym_x
            clone.pos_y = sym_y
            game_state.board.set_unit_at(sym_x, sym_y, clone)
            print(f">> [Ami Pesadillas] ¡Crea un clon de {unit.name} en la casilla simétrica ({sym_x}, {sym_y})!")
            
    # --- UNIDAD 153: Isa (Vaca) ---
    @staticmethod
    def _isa_vaca_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Isa Vaca] Ya has usado la habilidad este turno.")
            return False
        adj_count = 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0: continue
                nx, ny = unit.pos_x + dx, unit.pos_y + dy
                if game_state.board.is_within_bounds(nx, ny) and game_state.board.is_occupied(nx, ny):
                    adj_count += 1
        heal_amt = adj_count * 3
        print(f">> [Isa Vaca] Hay {adj_count} unidades adyacentes. Curará {heal_amt} PV al aliado seleccionado.")
        game_state.pending_ability = {
            'ability': 'isa_vaca_heal',
            'source_coords': (unit.pos_x, unit.pos_y),
            'heal_amount': heal_amt
        }
        return True

    # --- UNIDAD 154: Helen (Soviética) ---
    @staticmethod
    def _helen_sovietica_on_enter(unit, game_state):
        player = game_state.players[unit.owner_id]
        gorro_idx = -1
        for idx, c in enumerate(player.deck):
            if c.name == "Gorro Soviético" or int(c.id) == 82:
                gorro_idx = idx
                break
        if gorro_idx != -1 and len(player.hand) < 10:
            gorro_card = player.deck.pop(gorro_idx)
            player.hand.append(gorro_card)
            print(f">> [Helen Soviética] ¡Buscó y añadió a tu mano '{gorro_card.name}' del mazo!")
        else:
            print(">> [Helen Soviética] No quedan cartas 'Gorro Soviético' en el mazo. Robas 1 carta.")
            game_state.draw_card(player)

    # --- HECHIZO 156: Pintacaritas ---
    @staticmethod
    def _spell_156_effect(card, target, game_state):
        player_id = game_state.current_player_id
        target_unit = None
        if isinstance(target, tuple):
            target_unit = game_state.board.get_unit_at(*target)
        if not target_unit or target_unit.owner_id != player_id:
            allies = game_state.board.get_all_units(player_id)
            if not allies:
                print(">> [Pintacaritas] No hay aliados disponibles.")
                return False
            target_unit = allies[0]
        target_unit.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'placeholder' in tags or int(target_unit.id) in (22, 106):
            target_unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
            game_state.draw_card(game_state.players[player_id])
            print(f">> [Pintacaritas] ¡{target_unit.name} (PlaceHolder) gana +2 de Ataque, +1 de Velocidad este turno y robas 1 carta!")
        else:
            print(f">> [Pintacaritas] ¡{target_unit.name} gana +2 de Ataque este turno!")
        return True

    # --- UNIDAD 157: Dante (Destacado Académico) ---
    @staticmethod
    def _dante_destacado_on_enter(unit, game_state):
        allies = game_state.board.get_all_units(unit.owner_id)
        print(f">> [Dante Destacado Académico] ¡Otorga bonificaciones a {len(allies)} aliados según sus grupos!")
        for ally in allies:
            tags = str(getattr(ally, 'groups', '')).lower()
            is_ph = 'placeholder' in tags or int(ally.id) in (22, 106)
            if 'mish-og' in tags or 'deportistas' in tags or is_ph:
                ally.attack += 1
            if 'derma-patch' in tags or 'dermapatch' in tags or '3_nai' in tags or is_ph:
                ally.heal(6, game_state)
            if 'jackpots' in tags or 'literatura' in tags or is_ph:
                eff_r = game_state.get_effective_stats(ally)["range_atk"]
                if eff_r < 2:
                    ally.temporary_buffs.append({"type": "range_atk", "amount": 1, "duration": 1})
            if 'cabezal de tren' in tags or 'futboleros' in tags or is_ph:
                eff_s = game_state.get_effective_stats(ally)["speed"]
                if eff_s < 3:
                    ally.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
            if 'mish-neo' in tags or 'tecnológico' in tags or 'tecnologico' in tags or is_ph:
                ally.max_health += 3
                ally.health += 3
            if is_ph or 'nuevo' in tags:
                ally.has_shield = True
            if 'artista' in tags or 'músico' in tags or 'musico' in tags or is_ph:
                ally.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 2})
            if 'tralaleros' in tags or 'danza' in tags or is_ph:
                ally.permanent_dmg_reduction = getattr(ally, 'permanent_dmg_reduction', 0) + 1
            if 'sucesores' in tags or 'ex-estudiantes' in tags or is_ph:
                ally.stat_immunity_turns = max(getattr(ally, 'stat_immunity_turns', 0), 2)

    # --- UNIDAD 159: Emi & Sofi (Viento-Metal) ---
    @staticmethod
    def _emi_sofi_heal_adj(unit, game_state):
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            adj = game_state.board.get_unit_at(nx, ny)
            if adj and adj.owner_id == unit.owner_id:
                healed = adj.heal(2, game_state)
                if healed > 0:
                    print(f">> [Emi & Sofi Viento-Metal] Restaura 2 PV a {adj.name} (Vida: {adj.health}/{adj.max_health})")

    # --- UNIDAD 161: Crisby (Mozo de Panes) ---
    @staticmethod
    def _crisby_mozo_on_activate(unit, game_state):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Crisby Mozo de Panes] Ya has usado la habilidad este turno.")
            return False
        if unit.health <= 2:
            print(">> [Crisby Mozo de Panes] Vida insuficiente para usar la habilidad (necesitas más de 2 PV).")
            return False
        game_state.pending_ability = {
            'ability': 'crisby_mozo_heal',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Crisby Mozo de Panes] Selecciona una unidad aliada para restaurarle 7 PV.")
        return True

    # --- HECHIZO 163: Cooler Mojado ---
    @staticmethod
    def _spell_163_effect(card, target, game_state):
        player_id = game_state.current_player_id
        enemy_id = 1 - player_id
        if not isinstance(target, tuple):
            enemies = game_state.board.get_all_units(enemy_id)
            if enemies:
                target = (enemies[0].pos_x, enemies[0].pos_y)
            else:
                target = (2, 2)
        cx, cy = target
        print(f">> [Cooler Mojado] ¡Explosión de agua en área 3x3 centrada en ({cx}, {cy})!")
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = cx + dx, cy + dy
                if game_state.board.is_within_bounds(nx, ny):
                    u = game_state.board.get_unit_at(nx, ny)
                    if u and u.owner_id == enemy_id:
                        u.take_damage(3, game_state, source="spell")
                        u.wet_turns = 2
                        print(f">> [Cooler Mojado] {u.name} recibe 3 de daño y queda Mojado por 2 turnos.")
        return True

    # --- HECHIZO 164: Banquete ---
    @staticmethod
    def _spell_164_effect(card, target, game_state):
        player_id = game_state.current_player_id
        allies = game_state.board.get_all_units(player_id)
        suc_count = 0
        for ally in allies:
            tags = str(getattr(ally, 'groups', '')).lower()
            is_suc = ('sucesores' in tags or int(ally.id) in (22, 106))
            if is_suc:
                suc_count += 1
            heal_amt = 7 if is_suc else 5
            healed = ally.heal(heal_amt, game_state)
            print(f">> [Banquete] {ally.name} restaura {healed} PV (Vida: {ally.health}/{ally.max_health}).")
        if suc_count >= 2:
            game_state.draw_card(game_state.players[player_id])
            print(f">> [Banquete] ¡Controlas {suc_count} unidades Sucesores! Robas 1 carta.")
        return True

    # --- UNIDAD 165: Alex ---
    @staticmethod
    def _alex_on_enter(unit, game_state):
        allies = game_state.board.get_all_units(unit.owner_id)
        deportistas = [u for u in allies if u is not unit and ('deportistas' in str(getattr(u, 'groups', '')).lower() or int(u.id) in (22, 106))]
        if deportistas:
            target_dep = deportistas[0]
            target_dep.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
            print(f">> [Alex] ¡Controlas otro aliado Deportistas! {target_dep.name} gana +1 de Velocidad este turno.")

    # --- UNIDAD 167: Yotnier ---
    @staticmethod
    def _yotnier_on_enter(unit, game_state):
        allies = game_state.board.get_all_units(unit.owner_id)
        for ally in allies:
            tags = str(getattr(ally, 'groups', '')).lower()
            if 'ex-estudiantes' in tags or int(ally.id) in (22, 106):
                ally.temporary_buffs.append({"type": "attack", "amount": 2, "duration": 1})
                print(f">> [Yotnier] {ally.name} (Ex-estudiante) gana +2 de Ataque este turno.")
        active_env = getattr(game_state, 'active_environment', None)
        if active_env:
            env_tags = str(getattr(active_env.card, 'groups', '')).lower()
            if 'ex-estudiantes' in env_tags or int(active_env.card.id) == 166:
                unit.temporary_buffs.append({"type": "speed", "amount": 1, "duration": 1})
                print(f">> [Yotnier] ¡Entorno Ex-estudiantes activo! Yotnier gana +1 de Velocidad este turno.")

    # --- HECHIZO 168: Licenciatura ---
    @staticmethod
    def _spell_168_effect(card, target, game_state):
        player_id = game_state.current_player_id
        target_unit = None
        if isinstance(target, tuple):
            target_unit = game_state.board.get_unit_at(*target)
        if not target_unit or target_unit.owner_id != player_id:
            allies = game_state.board.get_all_units(player_id)
            if not allies:
                print(">> [Licenciatura] No hay aliados disponibles.")
                return False
            target_unit = allies[0]
        target_unit.max_health += 12
        target_unit.heal(12, game_state)
        target_unit.immobile_turns = 0
        target_unit.temporary_buffs = [b for b in target_unit.temporary_buffs if b.get('amount', 0) >= 0]
        print(f">> [Licenciatura] ¡{target_unit.name} recibe +12 PV Máximos, se cura 12 PV y elimina efectos negativos! (Vida: {target_unit.health}/{target_unit.max_health})")
        return True

    # --- UNIDAD 173: Isidora ---
    @staticmethod
    def _isidora_on_enter(unit, game_state):
        allies = game_state.board.get_all_units(unit.owner_id)
        for ally in allies:
            ally.max_health += 3
            ally.health += 3
        print(f">> [Isidora] ¡Todas las unidades aliadas obtienen +3 PV de Vida Máxima! (Total aliados afectados: {len(allies)})")

    # --- UNIDAD 176: Ariana & Margarita (Teatrales) ---
    @staticmethod
    def _ariana_margarita_on_activate(unit, game_state):
        if getattr(unit, 'zona_foco_used_this_turn', False):
            print(">> [Ariana & Margarita] Ya proyectaste una Zona Foco este turno.")
            return False
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Ariana & Margarita] Ya usaste la habilidad activa este turno.")
            return False
        game_state.pending_ability = {
            'ability': 'zona_foco_select',
            'source_coords': (unit.pos_x, unit.pos_y)
        }
        print(">> [Ariana & Margarita - Zona Foco] Selecciona una casilla a alcance 2 (Manhattan) para proyectar la Zona Foco.")
        return True

    # --- HECHIZO 178: Zapato Perdido ---
    @staticmethod
    def _spell_178_effect(card, target, game_state):
        if isinstance(target, list):
            target = tuple(target)
        if not isinstance(target, tuple) or len(target) < 2:
            print(">> [Zapato Perdido] Debes seleccionar una casilla válida.")
            return False
        tx, ty = target
        target_unit = game_state.board.get_unit_at(tx, ty)
        if not target_unit:
            print(">> [Zapato Perdido] No hay unidad en esa casilla.")
            return False
        if int(target_unit.owner_id) == int(game_state.current_player_id):
            print(">> [Zapato Perdido] Solo puede apuntar a unidades enemigas (sin fuego amigo).")
            return False
        # 2 turnos reales del afectado bajo la convención actual (reset en ambos turnos)
        target_unit.immobile_turns = max(getattr(target_unit, 'immobile_turns', 0), 4)
        print(f">> [Zapato Perdido] ¡{target_unit.name} ha sido inmovilizado por 2 turnos!")
        tags = str(getattr(target_unit, 'groups', '')).lower()
        if 'tecnológico' in tags or 'tecnologico' in tags or int(target_unit.id) in (22, 106):
            murio = target_unit.take_damage(6, game_state, source="spell")
            print(f">> [Zapato Perdido] ¡Al ser Tecnológico, {target_unit.name} recibe 6 de daño!")
            if murio:
                if target_unit.rarity == "Excelencia":
                    game_state.excelenciaactive -= 1
                game_state.board.remove_unit(tx, ty)
        return True

    # --- UNIDAD 180: Dante & Isabella (Duales) ---
    @staticmethod
    def _apply_dante_isabella_mode(unit, new_mode, game_state):
        mode_offsets = {
            'base': (0, 0, 0),          # 9 ATK, 2 SPD, 1 RNG
            'velocidad': (-2, 1, 0),    # 7 ATK, 3 SPD, 1 RNG
            'rango': (0, -1, 1),        # 9 ATK, 1 SPD, 2 RNG
        }
        old_mode = getattr(unit, 'dual_mode', 'base')
        if new_mode not in ('velocidad', 'rango'):
            return False
        if old_mode == new_mode:
            return False
        oa, os, orng = mode_offsets.get(old_mode, (0, 0, 0))
        na, ns, nrng = mode_offsets[new_mode]
        unit.attack = max(0, unit.attack - oa + na)
        unit.speed = max(0, unit.speed - os + ns)
        unit.range_atk = max(1, unit.range_atk - orng + nrng)
        unit.dual_mode = new_mode
        unit.ability_used_this_turn = True
        eff = game_state.get_effective_stats(unit)
        print(f">> [Dante & Isabella] ¡Cambiaron a modo {new_mode.upper()}! (ATK: {eff['attack']}, VEL: {eff['speed']}, RNG: {eff['range_atk']})")
        return True

    @staticmethod
    def _dante_isabella_on_activate(unit, game_state, payload=None):
        if getattr(unit, 'ability_used_this_turn', False):
            print(">> [Dante & Isabella] Ya cambiaste de modalidad este turno.")
            return False
        if getattr(unit, 'immobile_turns', 0) > 0:
            print(">> [Dante & Isabella] No pueden cambiar de modalidad mientras están inmovilizados.")
            return False

        requested_mode = payload.get('mode') if isinstance(payload, dict) else None
        if requested_mode in ('velocidad', 'rango'):
            return AbilityManager._apply_dante_isabella_mode(unit, requested_mode, game_state)

        current_mode = getattr(unit, 'dual_mode', 'base')
        if current_mode == 'base':
            game_state.pending_ability = {
                'ability': 'dante_isabella_mode',
                'source_coords': (unit.pos_x, unit.pos_y)
            }
            print(">> [Dante & Isabella] Elige modalidad inicial: 'velocidad' (7 ATK / 3 VEL / 1 RNG) o 'rango' (9 ATK / 1 VEL / 2 RNG).")
            return True

        next_mode = 'rango' if current_mode == 'velocidad' else 'velocidad'
        return AbilityManager._apply_dante_isabella_mode(unit, next_mode, game_state)

    # --- HECHIZO 182: Cuerpo Falso ---
    @staticmethod
    def _spell_182_effect(card, target, game_state):
        if isinstance(target, list):
            target = tuple(target)
        if not isinstance(target, tuple) or len(target) < 2:
            print(">> [Cuerpo Falso] Debes seleccionar una casilla vacía válida.")
            return False
        tx, ty = target
        if not game_state.board.is_within_bounds(tx, ty) or game_state.board.is_occupied(tx, ty):
            print(">> [Cuerpo Falso] La casilla debe estar dentro del tablero y vacía.")
            return False
        from src.infrastructure.loaders.card_loader import CardLoader
        ficha = CardLoader.get_card_stats_by_id(183)
        ficha.owner_id = game_state.current_player_id
        # Verificar si entra adyacente a un aliado Tecnológico
        adj_tec = False
        for nx, ny in game_state.board.get_neighbors(tx, ty):
            adj = game_state.board.get_unit_at(nx, ny)
            if adj and int(adj.owner_id) == int(ficha.owner_id):
                tags = str(getattr(adj, 'groups', '')).lower()
                if 'tecnológico' in tags or 'tecnologico' in tags or int(getattr(adj, 'id', -1)) in (22, 106):
                    adj_tec = True
                    break
        if adj_tec:
            ficha.max_health += 4
            ficha.health += 4
            print(f">> [Cuerpo Falso] ¡Entra adyacente a un aliado Tecnológico y gana +4 PV! (Vida: {ficha.health}/{ficha.max_health})")
        game_state.board.set_unit_at(tx, ty, ficha)
        print(f">> [Cuerpo Falso] ¡Ficha Cuerpo Falso invocada en ({tx}, {ty})!")
        return True

    # --- UNIDAD 184: Martín ---
    @staticmethod
    def _martin_on_enter(unit, game_state):
        allies = game_state.board.get_all_units(unit.owner_id)
        target_tags = ('sucesores', 'cabezal de tren', 'futboleros')
        has_ally = any(
            u is not unit and (
                any(t in str(getattr(u, 'groups', '')).lower() for t in target_tags)
                or int(getattr(u, 'id', -1)) in (22, 106)
            )
            for u in allies
        )
        if has_ally:
            unit.temporary_buffs.append({"type": "attack", "amount": 1, "duration": 1})
            print(f">> [Martín] ¡Hay otro aliado Sucesores, Cabezal de Tren o Futboleros! {unit.name} gana +1 de Ataque este turno.")

    # --- UNIDAD 185: Bichots & Melsizis (Policías) ---
    @staticmethod
    def _melsizis_bichots_on_enter(unit, game_state):
        from src.infrastructure.loaders.card_loader import CardLoader
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            if not game_state.board.is_occupied(nx, ny):
                ficha = CardLoader.get_card_stats_by_id(186)
                ficha.owner_id = unit.owner_id
                game_state.board.set_unit_at(nx, ny, ficha)
                print(f">> [Bichots & Melsizis (Policías)] ¡Invoca automáticamente una ficha Robot Bailarín en ({nx}, {ny})!")
                return True
        print(">> [Bichots & Melsizis (Policías)] No hay casillas adyacentes vacías para invocar a Robot Bailarín.")
        return False

    # --- UNIDAD 186: Robot Bailarín ---
    @staticmethod
    def _robot_bailarin_on_turn_start(unit, game_state):
        for nx, ny in game_state.board.get_neighbors(unit.pos_x, unit.pos_y):
            ally = game_state.board.get_unit_at(nx, ny)
            if ally and int(ally.owner_id) == int(unit.owner_id):
                tags = str(getattr(ally, 'groups', '')).lower()
                is_police = int(getattr(ally, 'id', -1)) == 185
                is_valid_tag = (
                    'tecnológico' in tags
                    or 'tecnologico' in tags
                    or 'danza' in tags
                    or int(getattr(ally, 'id', -1)) in (22, 106)
                )
                if is_police or is_valid_tag:
                    ally.temporary_buffs.append({"type": "attack", "amount": 1, "duration": 1})
                    print(f">> [Robot Bailarín] ¡Otorga +1 de Ataque este turno a {ally.name} en ({nx}, {ny})!")