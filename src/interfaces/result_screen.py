from kivy.metrics import dp
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from src.domain.rewards_system import RewardsSystem


class PantallaResultado(Screen):
    """Pantalla de Victoria / Derrota que muestra las recompensas obtenidas."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.layout = BoxLayout(orientation='vertical', padding=dp(24), spacing=dp(12))
        
        self.victoria_local = True 
        self.turn_count = 1
        
        self.lbl_titulo = Label(
            text="",
            font_size='34sp',
            markup=True,
            size_hint_y=0.22,
            halign='center',
            valign='middle',
        )
        self.lbl_titulo.bind(size=self.lbl_titulo.setter('text_size'))
        self.lbl_detalle = Label(
            text="",
            font_size='15sp',
            markup=True,
            size_hint_y=0.44,
            halign='center',
            valign='middle',
        )
        self.lbl_detalle.bind(size=self.lbl_detalle.setter('text_size'))

        self.btn_accion_principal = Button(
            text="REVANCHA",
            font_size='15sp',
            size_hint_y=None,
            height=dp(48),
            background_color=(0.2, 0.6, 0.9, 1)
        )

        btn_menu = Button(
            text="MENÚ PRINCIPAL",
            font_size='15sp',
            size_hint_y=None,
            height=dp(46),
            background_color=(0.4, 0.4, 0.4, 1)
        )
        btn_menu.bind(on_release=lambda x: self._ir_a('menu_screen'))

        self.layout.add_widget(self.lbl_titulo)
        self.layout.add_widget(self.lbl_detalle)
        self.layout.add_widget(self.btn_accion_principal)
        self.layout.add_widget(btn_menu)
        self.add_widget(self.layout)

    def on_enter(self):
        settings = getattr(self.manager.app, 'game_settings', {}) or {}
        mode = settings.get('mode', 'normal')

        if mode == 'arcade':
            self._procesar_resultado_arcade(settings)
        elif mode == 'tutorial':
            self._procesar_resultado_tutorial(settings)
        else:
            self._procesar_resultado_estandar(settings)

    def _procesar_resultado_tutorial(self, settings):
        from src.domain.tutorial_manager import TutorialManager

        if hasattr(self, '_callback_actual'):
            self.btn_accion_principal.unbind(on_release=self._callback_actual)

        lesson_id = settings.get('lesson_id', 'lesson_1')
        lesson_index = int(settings.get('lesson_index', 0))
        lessons = TutorialManager.get_lessons()

        if self.victoria_local:
            res_claim = TutorialManager.claim_lesson_reward(lesson_id)
            rew = res_claim.get('reward', {})
            if res_claim.get('already_claimed'):
                self.lbl_detalle.text += (
                    "\n\n[color=ffd54f][b]✓ LECCIÓN REJUGADA[/b][/color]\n"
                    "Las recompensas únicas de esta lección ya habían sido reclamadas."
                )
            else:
                partes = []
                if rew.get('coins', 0) > 0:
                    partes.append(f"+{rew['coins']} 🪙 Monedas")
                if rew.get('tickets', 0) > 0:
                    partes.append(f"+{rew['tickets']} 🎟️ Ticket")
                if rew.get('essence', 0) > 0:
                    partes.append(f"+{rew['essence']} ✨ Esencia")
                if rew.get('cards'):
                    partes.append(f"+{len(rew['cards'])}x #58 Dante (Economista)")
                resumen_rew = "  |  ".join(partes) if partes else "Lección completada"
                self.lbl_detalle.text += f"\n\n[color=00ff88][b]🎁 RECOMPENSA DE TUTORIAL[/b][/color]\n{resumen_rew}"

            if lesson_index == 2:
                # Fin de Lección 3 -> ir al Menú para iniciar el interludio guiado
                self.btn_accion_principal.text = "CONTINUAR AL RECORRIDO GUIADO (TIENDA) ➔"
                self.btn_accion_principal.background_color = (0.18, 0.68, 0.42, 1)
                self._callback_actual = lambda _x: self._ir_a('menu_screen')
            elif lesson_index + 1 < len(lessons):
                next_lesson = lessons[lesson_index + 1]
                self.btn_accion_principal.text = f"SIGUIENTE LECCIÓN ({lesson_index + 2}/{len(lessons)}) ➔"
                self.btn_accion_principal.background_color = (0.2, 0.8, 0.25, 1)
                self._callback_actual = lambda _x, nl=next_lesson: self._lanzar_leccion_tutorial(nl)
            else:
                self.lbl_titulo.text = "[color=ffdd44][b]🎓 ¡TUTORIAL COMPLETADO![/b][/color]"
                self.btn_accion_principal.text = "🗼 IR AL MODO TORRE (ARCADE)"
                self.btn_accion_principal.background_color = (0.54, 0.30, 0.68, 1)
                self._callback_actual = lambda _x: self._ir_a('arcade_screen')
        else:
            lesson_obj = TutorialManager.get_lesson_by_id(lesson_id)
            self.lbl_detalle.text += (
                "\n\n[color=ffd54f][b]💡 CONSEJO DE DANTE[/b][/color]\n"
                "Revisa el coste de Energía de tus cartas y aprovecha los rangos y Trucos. ¡Puedes reintentar ahora mismo!"
            )
            self.btn_accion_principal.text = "REINTENTAR LECCIÓN 🔄"
            self.btn_accion_principal.background_color = (0.9, 0.3, 0.3, 1)
            self._callback_actual = lambda _x, l_obj=lesson_obj: self._lanzar_leccion_tutorial(l_obj)

        self.btn_accion_principal.bind(on_release=self._callback_actual)

    def _lanzar_leccion_tutorial(self, lesson_obj):
        from src.domain.tutorial_manager import TutorialManager
        if not lesson_obj:
            self._ir_a('tutorial_screen')
            return
        settings = TutorialManager.build_game_settings_for_lesson(lesson_obj)
        if settings:
            self.manager.app.game_settings = settings
            self._ir_a('vs_screen')
        else:
            self._ir_a('tutorial_screen')

    def _procesar_resultado_arcade(self, settings):
        stage_data = settings.get('stage_data', {})
        stage_index = settings.get('stage_index', 0)
        p1_info = settings.get('p1', {})
        
        # Desvincular handlers previos
        if hasattr(self, '_callback_actual'):
            self.btn_accion_principal.unbind(on_release=self._callback_actual)

        if self.victoria_local:
            base_reward = stage_data.get('reward', 50)
            is_random = p1_info.get('is_random', False)
            mult_extra = 1.5 if is_random else 1.0
            
            # Otorgar recompensa centralizada
            premios = RewardsSystem.otorgar_recompensa(
                victoria=True,
                dificultad_rival=stage_data.get('ai_type', 'IA Normal'),
                monedas_base_override=base_reward,
                mult_extra=mult_extra,
                turn_count=self.turn_count
            )

            if premios:
                bonus_text = " [color=ffbb33](¡Bono 1.5x Mazo Random!)[/color]" if is_random else ""
                msg_ticket = f"  |  +{premios['tickets']} 🎟️ Tickets" if premios['tickets'] > 0 else ""
                msg_exp = f"  |  +{premios.get('exp_pase', 0)} 🎖️ EXP Pase"
                msg_lvl = f"\n[color=ffd700][b]🎉 ¡NUEVO NIVEL EN EL PASE: Nivel {premios['new_level']}! 🎉[/b][/color]" if premios.get('level_up') else ""
                
                self.lbl_detalle.text += (
                    f"\n\n[color=00ff88][b]¡RECOMPENSA DE PISO![/b][/color]\n"
                    f"+{premios['monedas']} 🪙 Monedas{bonus_text}  |  +{premios['esencia']} ✨ Esencia{msg_ticket}{msg_exp}{msg_lvl}"
                )

            # Control de flujo de la torre
            pantalla_arcade = self.manager.get_screen('arcade_screen')
            total_stages = len(pantalla_arcade.stages) if hasattr(pantalla_arcade, 'stages') else 4

            if stage_index + 1 < total_stages:
                self.btn_accion_principal.text = "SIGUIENTE PISO ➔"
                self.btn_accion_principal.background_color = (0.2, 0.8, 0.2, 1)
                self._callback_actual = lambda x: self._avanzar_piso_arcade(pantalla_arcade, stage_index + 1)
            else:
                self.lbl_titulo.text = "[color=ffbb33][b]¡TORRE COMPLETADA![/b][/color]"
                self.btn_accion_principal.text = "VOLVER A TORRE ARCADE"
                self.btn_accion_principal.background_color = (0.8, 0.6, 0.1, 1)
                self._callback_actual = lambda x: self._ir_a('arcade_screen')

            self.btn_accion_principal.bind(on_release=self._callback_actual)

        else:
            # Derrota en Modo Arcade
            premios = RewardsSystem.otorgar_recompensa(
                victoria=False,
                dificultad_rival=stage_data.get('ai_type', 'IA Normal'),
                turn_count=self.turn_count
            )
            if premios:
                msg_exp = f"  |  +{premios.get('exp_pase', 0)} 🎖️ EXP Pase"
                self.lbl_detalle.text += (
                    f"\n\n[color=ff6666][b]RECOMPENSA DE CONSOLACIÓN[/b][/color]\n"
                    f"+{premios['monedas']} 🪙 Monedas  |  +{premios['esencia']} ✨ Esencia{msg_exp}"
                )

            self.btn_accion_principal.text = "REINTENTAR TORRE 🔄"
            self.btn_accion_principal.background_color = (0.9, 0.3, 0.3, 1)
            self._callback_actual = lambda x: self._reiniciar_torre_arcade()
            self.btn_accion_principal.bind(on_release=self._callback_actual)

    def _procesar_resultado_estandar(self, settings):
        if hasattr(self, '_callback_actual'):
            self.btn_accion_principal.unbind(on_release=self._callback_actual)

        is_online = getattr(self.manager, 'is_online_game', False)
        tipo_rival = "Jugador Online" if is_online else (settings.get('p2', {}).get('tipo', 'IA Normal') if settings else "IA Normal")
        premios = RewardsSystem.otorgar_recompensa(victoria=self.victoria_local, dificultad_rival=tipo_rival, turn_count=self.turn_count)

        try:
            from src.domain.season_mission_manager import SeasonMissionManager
            SeasonMissionManager.track_match(won=self.victoria_local)
        except Exception:
            pass

        if premios:
            msg_ticket = f"  |  +{premios['tickets']} 🎟️ Ticket" if premios['tickets'] > 0 else ""
            msg_exp = f"  |  +{premios.get('exp_pase', 0)} 🎖️ EXP Pase"
            msg_lvl = f"\n[color=ffd700][b]🎉 ¡NUEVO NIVEL EN EL PASE: Nivel {premios['new_level']}! 🎉[/b][/color]" if premios.get('level_up') else ""
            self.lbl_detalle.text += (
                f"\n\n[color=00ff88][b]¡BOTÍN DE GUERRA![/b][/color]\n"
                f"+{premios['monedas']} 🪙 Monedas  |  +{premios['esencia']} ✨ Esencia{msg_ticket}{msg_exp}{msg_lvl}"
            )

        if is_online:
            from src.domain.pvp_reward_system import PvPRewardSystem
            ctrl = getattr(self.manager, 'online_controller', None)
            match_mode = getattr(self.manager, 'online_match_mode', 'casual')
            res_decimas = PvPRewardSystem.otorgar_decimas_partida(
                won=self.victoria_local,
                is_ranked=(match_mode == 'ranked'),
            )
            if res_decimas.get("exito"):
                self.lbl_detalle.text += (
                    f"\n[color=80d8ff][b]+{res_decimas['decimas_ganadas']} 🏅 Décimas PvP[/b] "
                    f"(Total: {res_decimas['decimas_totales']})[/color]"
                )
            if match_mode == 'ranked' and ctrl:
                if ctrl.last_ranked_update:
                    self._mostrar_actualizacion_ranked(ctrl.last_ranked_update)
                else:
                    ctrl.on_ranked_updated = self._mostrar_actualizacion_ranked
                    ctrl.on_ranked_conflict = lambda m: self._agregar_texto_ranked(
                        f"\n[color=ffaa44]{m.get('message', 'Sin cambios de ELO por conflicto.')}[/color]"
                    )

            self.btn_accion_principal.text = "VOLVER AL LOBBY ONLINE"
            self.btn_accion_principal.background_color = (0.2, 0.6, 0.9, 1)
            self._callback_actual = lambda x: self._ir_a('online_lobby_screen')
            self.btn_accion_principal.bind(on_release=self._callback_actual)
        else:
            self.btn_accion_principal.text = "REVANCHA\n(Volver a selección)"
            self.btn_accion_principal.background_color = (0.2, 0.6, 0.9, 1)
            self._callback_actual = lambda x: self._ir_a('selection_screen')
            self.btn_accion_principal.bind(on_release=self._callback_actual)

    def _mostrar_actualizacion_ranked(self, data: dict):
        elo = data.get("elo", 1000)
        delta = int(data.get("delta", 0))
        rango = data.get("rango", "Bronce")
        wins = data.get("wins", 0)
        losses = data.get("losses", 0)
        signo = "+" if delta >= 0 else ""
        color = "00ff88" if delta >= 0 else "ff6666"
        self._agregar_texto_ranked(
            f"\n\n[color=ffd700][b]🏆 RESULTADO COMPETITIVO[/b][/color]\n"
            f"Rango: [b]{rango}[/b]  |  ELO: [b]{elo}[/b] [color={color}]({signo}{delta})[/color]  |  V/D: {wins}/{losses}"
        )

    def _agregar_texto_ranked(self, texto: str):
        if "RESULTADO COMPETITIVO" not in self.lbl_detalle.text:
            self.lbl_detalle.text += texto

    def _avanzar_piso_arcade(self, pantalla_arcade, siguiente_piso):
        pantalla_arcade.current_stage_index = siguiente_piso
        self._ir_a('arcade_screen')

    def _reiniciar_torre_arcade(self):
        pantalla_arcade = self.manager.get_screen('arcade_screen')
        pantalla_arcade.current_stage_index = 0
        self._ir_a('arcade_screen')

    def configurar(self, ganador_nombre: str, perdedor_nombre: str, jugador_local_id: int, ganador_id: int, turn_count: int = 1):
        self.victoria_local = (jugador_local_id == ganador_id) or jugador_local_id < 0
        self.turn_count = max(1, turn_count)
        
        if self.victoria_local:
            self.lbl_titulo.text = "[color=00ff88][b]¡VICTORIA![/b][/color]"
        else:
            self.lbl_titulo.text = "[color=ff4444][b]DERROTA[/b][/color]"
            
        self.lbl_detalle.text = (
            f"[b]{ganador_nombre}[/b] ganó la partida.\n"
            f"La base de [b]{perdedor_nombre}[/b] fue destruida."
        )

    def _ir_a(self, pantalla):
        self.manager.is_online_game = False
        if pantalla == 'menu_screen':
            ctrl = getattr(self.manager, 'online_controller', None)
            if ctrl and ctrl.connected:
                ctrl.disconnect()
        self.manager.current = pantalla