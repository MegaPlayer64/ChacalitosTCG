"""
Pantalla Hub del Modo Tutorial (PantallaTutorial), basada en la arquitectura de PantallaArcade.
Permite ver el progreso de las 4 lecciones guiadas por Dante, acceder al interludio de economía
(Tienda -> Colección -> Deckbuilder) y rejugar cualquier lección ya desbloqueada.
"""

from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen

from src.domain.grid_background import FondoCuadriculado
from src.domain.tutorial_manager import TutorialManager
from src.interfaces.widgets.dialogue_overlay import DialogueOverlay


class PantallaTutorial(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.leccion_seleccionada = None
        self.add_widget(FondoCuadriculado(size=self.size), index=0)

        layout_global = BoxLayout(orientation="vertical", padding=[20, 14, 20, 14], spacing=10)

        # Cabecera
        self.lbl_titulo = Label(
            text="[b]MODO TUTORIAL — ACADEMIA DE CHACALITOS[/b]",
            font_size="21sp",
            markup=True,
            size_hint_y=None,
            height=38,
        )
        self.lbl_subtitulo = Label(
            text="Aprende todas las mecánicas de combate junto a Dante y desbloquea recompensas únicas.",
            font_size="13sp",
            color=(0.78, 0.86, 0.95, 1),
            size_hint_y=None,
            height=24,
        )
        layout_global.add_widget(self.lbl_titulo)
        layout_global.add_widget(self.lbl_subtitulo)

        # Barra rápida de interludio (visible si el jugador completó Lección 3)
        self.panel_interludio = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height=40)
        self.lbl_interludio = Label(
            text="[b]Recorrido de Economía:[/b]",
            markup=True,
            font_size="13sp",
            size_hint_x=0.34,
            halign="left",
            valign="middle",
        )
        self.lbl_interludio.bind(size=self.lbl_interludio.setter("text_size"))

        self.btn_interludio_tienda = Button(
            text="🎁 Sobre Gratis (1–59)",
            font_size="12sp",
            size_hint_x=0.22,
            background_color=(0.18, 0.56, 0.78, 1),
        )
        self.btn_interludio_tienda.bind(on_release=lambda *_: self._ir_a("banner_screen"))

        self.btn_interludio_col = Button(
            text="✨ Colección / Craft",
            font_size="12sp",
            size_hint_x=0.22,
            background_color=(0.22, 0.58, 0.44, 1),
        )
        self.btn_interludio_col.bind(on_release=lambda *_: self._ir_a("inventory_screen"))

        self.btn_interludio_deck = Button(
            text="🃏 Deckbuilder",
            font_size="12sp",
            size_hint_x=0.22,
            background_color=(0.54, 0.36, 0.72, 1),
        )
        self.btn_interludio_deck.bind(on_release=lambda *_: self._ir_a("deck_builder_screen"))

        self.panel_interludio.add_widget(self.lbl_interludio)
        self.panel_interludio.add_widget(self.btn_interludio_tienda)
        self.panel_interludio.add_widget(self.btn_interludio_col)
        self.panel_interludio.add_widget(self.btn_interludio_deck)
        layout_global.add_widget(self.panel_interludio)

        # Grilla 2x2 de las 4 lecciones
        self.grilla_lecciones = GridLayout(cols=2, rows=2, spacing=12, size_hint_y=1)
        layout_global.add_widget(self.grilla_lecciones)

        # Botonera inferior
        layout_botones = BoxLayout(orientation="horizontal", spacing=16, size_hint_y=None, height=52)
        btn_volver = Button(
            text="VOLVER AL MENÚ",
            size_hint_x=0.35,
            background_color=(0.75, 0.22, 0.22, 1),
            font_size="15sp",
        )
        btn_volver.bind(on_release=lambda *_: self._ir_a("menu_screen"))

        self.btn_iniciar = Button(
            text="SELECCIONA UNA LECCIÓN",
            disabled=True,
            size_hint_x=0.65,
            background_color=(0.30, 0.32, 0.38, 1),
            font_size="16sp",
            bold=True,
        )
        self.btn_iniciar.bind(on_release=self.iniciar_combate)

        layout_botones.add_widget(btn_volver)
        layout_botones.add_widget(self.btn_iniciar)
        layout_global.add_widget(layout_botones)

        root_float = FloatLayout()
        root_float.add_widget(layout_global)
        self.tutorial_overlay = DialogueOverlay(
            position="top",
            top_hint=0.96,
            highlight_resolver=self._resolver_highlight_tutorial,
        )
        root_float.add_widget(self.tutorial_overlay)
        self.add_widget(root_float)

    def _resolver_highlight_tutorial(self, key: str):
        if key == "shop_btn":
            return self.btn_interludio_tienda
        if key == "collection_btn":
            return self.btn_interludio_col
        if key == "deckbuilder_btn":
            return self.btn_interludio_deck
        return None

    def on_enter(self):
        self.leccion_seleccionada = None
        self.tutorial_overlay.clear_all()
        self.renderizar_lecciones()
        Clock.schedule_once(self._verificar_interludio, 0.2)

    def _verificar_interludio(self, _dt):
        stage = TutorialManager.get_interlude_stage()
        if stage == "shop" and not TutorialManager.is_step_completed("interlude_intro_seen"):
            interlude = TutorialManager.get_interlude_config()
            node = interlude.get("shop_intro")
            if node:
                self.tutorial_overlay.enqueue_step(
                    node,
                    on_step_closed=lambda _sid, _n: TutorialManager.mark_step_completed("interlude_intro_seen"),
                )

    def renderizar_lecciones(self):
        self.grilla_lecciones.clear_widgets()
        lessons = TutorialManager.get_lessons()
        completed = set(TutorialManager.get_completed_steps())
        claimed = set(TutorialManager.get_claimed_rewards())

        done_count = TutorialManager.get_completed_lessons_count()
        self.lbl_titulo.text = f"[b]MODO TUTORIAL ({done_count}/4 COMPLETADAS)[/b]"

        # Mostrar barra del interludio una vez completada la Lección 3
        l3_done = "lesson_3" in completed
        self.panel_interludio.opacity = 1.0 if l3_done else 0.0
        self.panel_interludio.disabled = not l3_done

        stage = TutorialManager.get_interlude_stage()
        if stage == "shop":
            self.lbl_interludio.text = "[color=ffd54f][b]Interludio:[/b] Abre el Sobre Gratis (1–59)[/color]"
        elif stage == "collection":
            self.lbl_interludio.text = "[color=ffd54f][b]Interludio:[/b] Fabrica Margarita en Colección[/color]"
        elif stage == "deckbuilder":
            self.lbl_interludio.text = "[color=ffd54f][b]Interludio:[/b] Revisa tu mazo en Deckbuilder[/color]"
        elif l3_done:
            self.lbl_interludio.text = "[color=69f0ae][b]✓ Recorrido de Economía listo[/b][/color]"

        siguiente_sugerida = None

        for idx, lesson in enumerate(lessons):
            lid = lesson["id"]
            unlocked = TutorialManager.is_lesson_unlocked(idx)
            is_done = lid in completed
            is_claimed = lid in claimed

            reward = lesson.get("reward", {})
            rew_parts = []
            if reward.get("coins"):
                rew_parts.append(f"+{reward['coins']} 🪙")
            if reward.get("tickets"):
                rew_parts.append(f"+{reward['tickets']} 🎟️")
            if reward.get("cards"):
                rew_parts.append(f"+{len(reward['cards'])}x Dante (Economista)")
            rew_str = " | ".join(rew_parts) if rew_parts else "Práctica"
            if is_claimed:
                rew_str += " [color=69f0ae](Reclamado ✓)[/color]"

            if is_done:
                estado_lbl = "[color=69f0ae][b]✓ COMPLETADA[/b][/color] (Rejugable)"
                bg_card = (0.10, 0.22, 0.16, 0.94)
            elif unlocked:
                estado_lbl = "[color=ffd54f][b]▶ DISPONIBLE[/b][/color]"
                bg_card = (0.12, 0.18, 0.28, 0.94)
                if siguiente_sugerida is None:
                    siguiente_sugerida = lesson
            else:
                estado_lbl = "[color=90a4ae][b]🔒 BLOQUEADA[/b][/color]"
                bg_card = (0.12, 0.12, 0.14, 0.80)

            card = BoxLayout(orientation="vertical", padding=12, spacing=6)
            with card.canvas.before:
                Color(*bg_card)
                bg_rect = RoundedRectangle(pos=card.pos, size=card.size, radius=[10])
            card.bind(
                pos=lambda inst, val, r=bg_rect: setattr(r, "pos", val),
                size=lambda inst, val, r=bg_rect: setattr(r, "size", val),
            )

            info_txt = (
                f"[b]{lesson['title']}[/b]\n"
                f"{estado_lbl}  |  Base: {lesson.get('base_hp', 20)} HP  |  {lesson.get('ai_type', 'IA')}\n"
                f"[size=12sp][color=cfd8dc]{lesson.get('desc', '')}[/color][/size]\n"
                f"[size=12sp]Premio único: {rew_str}[/size]"
            )
            lbl = Label(text=info_txt, markup=True, font_size="13sp", halign="left", valign="top")
            lbl.bind(size=lbl.setter("text_size"))

            btn_sel = Button(
                text=("Rejugar Lección" if is_done else ("Seleccionar" if unlocked else "Bloqueada")),
                disabled=not unlocked,
                size_hint_y=None,
                height=36,
                background_color=(0.20, 0.58, 0.84, 1) if unlocked else (0.30, 0.30, 0.32, 1),
                font_size="13sp",
                bold=True,
            )
            btn_sel.bind(on_release=lambda _inst, l_data=lesson, b_ref=btn_sel: self.seleccionar_leccion(l_data, b_ref))

            card.add_widget(lbl)
            card.add_widget(btn_sel)
            self.grilla_lecciones.add_widget(card)

        if siguiente_sugerida:
            self.seleccionar_leccion(siguiente_sugerida, None)
        else:
            self.btn_iniciar.disabled = True
            self.btn_iniciar.text = "SELECCIONA UNA LECCIÓN"
            self.btn_iniciar.background_color = (0.30, 0.32, 0.38, 1)

    def seleccionar_leccion(self, lesson_data: dict, _btn_ref=None):
        self.leccion_seleccionada = lesson_data
        self.btn_iniciar.disabled = False
        self.btn_iniciar.text = f"▶ INICIAR: {lesson_data['title'].upper()}"
        self.btn_iniciar.background_color = (0.18, 0.72, 0.38, 1)

    def iniciar_combate(self, _instance=None):
        if not self.leccion_seleccionada:
            return
        settings = TutorialManager.build_game_settings_for_lesson(self.leccion_seleccionada)
        if not settings:
            return
        self.tutorial_overlay.clear_all()
        self.manager.app.game_settings = settings
        self.manager.current = "vs_screen"

    def _ir_a(self, screen_name: str):
        self.tutorial_overlay.clear_all()
        self.manager.current = screen_name
