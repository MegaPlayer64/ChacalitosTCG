"""
Pantalla y Modal interactivo y colorido de Calendario Semanal de Recompensas.
- Día 7 otorga la carta N°99 Richi (Discurso) + 500 monedas extra.
- Muestra barra de racha semanal, tarjetas codificadas por color según recompensa,
  badge de recolección automática y tarjeta destacada del premio actual/siguiente.
"""

from kivy.animation import Animation
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.modalview import ModalView
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, RoundedRectangle, Line

from src.domain.weekly_calendar_manager import WeeklyCalendarManager
from src.domain.grid_background import FondoCuadriculado
from src.domain.audio_manager import AudioManager


_TYPE_ACCENT = {
    "coins": ((1.00, 0.78, 0.18, 1), "ffd700"),
    "essence": ((0.28, 0.80, 1.00, 1), "66d9ff"),
    "craft_essence": ((0.28, 0.80, 1.00, 1), "66d9ff"),
    "tickets": ((0.98, 0.42, 0.74, 1), "ff80bf"),
    "card": ((0.98, 0.64, 0.16, 1), "ffcc33"),
}


class TarjetaDiaCalendario(BoxLayout):
    """Tarjeta vibrante individual para cada uno de los 7 días del calendario."""
    def __init__(self, day_info, on_claim_callback=None, **kwargs):
        is_grand = day_info.get("is_grand_prize", False)
        target_width = 186 if is_grand else 124

        super().__init__(
            orientation='vertical',
            size_hint=(None, 1),
            width=target_width,
            padding=[10, 10, 10, 10],
            spacing=6,
            **kwargs,
        )
        self.day_info = day_info
        self.on_claim_callback = on_claim_callback
        self._build_card()

    def _build_card(self):
        self.clear_widgets()
        status = self.day_info.get("status", "locked")
        is_grand = self.day_info.get("is_grand_prize", False)
        day_num = self.day_info.get("day", 1)
        r_type = self.day_info.get("type", "coins")
        accent_rgba, accent_hex = _TYPE_ACCENT.get(r_type, ((0.55, 0.65, 0.85, 1), "99ccff"))

        self.canvas.before.clear()
        with self.canvas.before:
            if status == "claimed":
                Color(0.11, 0.27, 0.19, 0.96)
            elif status == "available":
                if is_grand:
                    Color(0.32, 0.16, 0.48, 0.99)
                else:
                    Color(0.16, 0.30, 0.56, 0.99)
            elif is_grand:
                Color(0.22, 0.13, 0.34, 0.96)
            else:
                Color(0.11, 0.14, 0.20, 0.94)
            self.bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[14, 14, 14, 14])

            if is_grand:
                Color(1.0, 0.84, 0.10, 0.95)
                self.bg_line = Line(rounded_rectangle=[self.x, self.y, self.width, self.height, 14], width=2.2)
            elif status == "available":
                Color(*accent_rgba)
                self.bg_line = Line(rounded_rectangle=[self.x, self.y, self.width, self.height, 14], width=2.0)
            elif status == "claimed":
                Color(0.18, 0.82, 0.46, 0.72)
                self.bg_line = Line(rounded_rectangle=[self.x, self.y, self.width, self.height, 14], width=1.4)
            else:
                Color(0.28, 0.32, 0.40, 0.55)
                self.bg_line = Line(rounded_rectangle=[self.x, self.y, self.width, self.height, 14], width=1.1)

        self.bind(pos=self._update_geom, size=self._update_geom)

        # Franja superior de color por tipo de premio
        stripe = BoxLayout(size_hint_y=None, height=7)
        with stripe.canvas.before:
            Color(*accent_rgba)
            s_rect = RoundedRectangle(pos=stripe.pos, size=stripe.size, radius=[4, 4, 4, 4])
        stripe.bind(
            pos=lambda inst, v, r=s_rect: setattr(r, 'pos', inst.pos),
            size=lambda inst, v, r=s_rect: setattr(r, 'size', inst.size),
        )
        self.add_widget(stripe)

        # Cabecera del día
        if is_grand:
            lbl_day = Label(
                text="[color=ffd700][b]⭐ DÍA 7 ⭐[/b][/color]\n[size=10sp][color=fff3cd]GRAN PREMIO[/color][/size]",
                markup=True,
                font_size='14sp',
                halign='center',
                size_hint_y=0.22,
            )
        else:
            lbl_day = Label(
                text=f"[color={accent_hex}][b]DÍA {day_num}[/b][/color]",
                markup=True,
                font_size='14sp',
                size_hint_y=0.16,
            )
        self.add_widget(lbl_day)

        # Ícono central o miniatura de Richi (Discurso)
        if is_grand:
            art_added = False
            try:
                from src.interfaces.widgets.card_art_widget import CardArtWidget
                card_art = CardArtWidget(card_id="99", is_detail=False, size_hint=(None, None), size=(82, 82))
                box_art = BoxLayout(size_hint_y=0.40, padding=[0, 2, 0, 2])
                box_art.add_widget(card_art)
                self.add_widget(box_art)
                art_added = True
            except Exception:
                pass
            if not art_added:
                self.add_widget(Label(text="🎴", font_size='40sp', size_hint_y=0.40))
        else:
            self.add_widget(Label(text=self.day_info.get("icon", "🎁"), font_size='38sp', size_hint_y=0.38))

        # Etiqueta de recompensa
        extra_txt = "\n[size=10sp][color=ffd700]+500 🪙 bonus[/color][/size]" if is_grand else ""
        lbl_reward = Label(
            text=f"[b]{self.day_info.get('label', 'Recompensa')}[/b]{extra_txt}",
            markup=True,
            font_size='12sp',
            halign='center',
            valign='middle',
            size_hint_y=0.24,
        )
        lbl_reward.bind(size=lbl_reward.setter('text_size'))
        self.add_widget(lbl_reward)

        # Estado / acción
        if status == "claimed":
            lbl_status = Label(
                text="[color=00ff88][b]✓ Reclamado[/b][/color]",
                markup=True,
                font_size='11sp',
                size_hint_y=0.18,
            )
            self.add_widget(lbl_status)
        elif status == "available":
            btn_mini = Button(
                text="🎁 Reclamar",
                bold=True,
                background_color=(0.15, 0.84, 0.40, 1),
                font_size='12sp',
                size_hint_y=None,
                height=34,
            )
            if self.on_claim_callback:
                btn_mini.bind(on_release=lambda _x: self.on_claim_callback())
            self.add_widget(btn_mini)
            anim = Animation(opacity=0.82, duration=0.7) + Animation(opacity=1.0, duration=0.7)
            anim.repeat = True
            anim.start(btn_mini)
        else:
            self.add_widget(Label(
                text="[color=7a8599]🔒 Próximo[/color]",
                markup=True,
                font_size='11sp',
                size_hint_y=0.18,
            ))

    def _update_geom(self, *_args):
        if hasattr(self, 'bg_rect'):
            self.bg_rect.pos = self.pos
            self.bg_rect.size = self.size
        if hasattr(self, 'bg_line') and self.bg_line:
            self.bg_line.rounded_rectangle = [self.x, self.y, self.width, self.height, 14]


class PantallaCalendario(Screen):
    """Pantalla interactiva y colorida del Calendario Semanal de Recompensas."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.calendar_manager = WeeklyCalendarManager()

        fondo = FondoCuadriculado(size=self.size)
        self.add_widget(fondo, index=0)

        self._build_ui()

    def _style_box(self, widget, bg_color, border_color=None, radius=12, line_width=1.5):
        widget.canvas.before.clear()
        with widget.canvas.before:
            Color(*bg_color)
            bg_rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius] * 4)
            line_obj = None
            if border_color:
                Color(*border_color)
                line_obj = Line(
                    rounded_rectangle=[widget.x, widget.y, widget.width, widget.height, radius],
                    width=line_width,
                )

        def _upd(inst, _v):
            bg_rect.pos = inst.pos
            bg_rect.size = inst.size
            if line_obj is not None:
                line_obj.rounded_rectangle = [inst.x, inst.y, inst.width, inst.height, radius]

        widget.bind(pos=_upd, size=_upd)

    def on_enter(self):
        self.calendar_manager = WeeklyCalendarManager()
        self.refresh_ui()

    def _build_ui(self):
        self.main_layout = BoxLayout(orientation='vertical', padding=[18, 12, 18, 12], spacing=10)

        # 1. HEADER BANNER COLORIDO
        self.header_card = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=88,
            padding=[16, 10, 16, 10],
            spacing=12,
        )
        self._style_box(
            self.header_card,
            (0.11, 0.22, 0.34, 0.96),
            border_color=(0.24, 0.80, 0.62, 0.9),
            radius=14,
            line_width=1.8,
        )

        box_titles = BoxLayout(orientation='vertical', size_hint_x=0.60, spacing=2)
        self.lbl_title = Label(
            text="[color=5eead4][b]📅 CALENDARIO SEMANAL DE RECOMPENSAS[/b][/color]",
            markup=True,
            font_size='20sp',
            halign='left',
            valign='middle',
        )
        self.lbl_title.bind(size=self.lbl_title.setter('text_size'))
        self.lbl_subtitle = Label(
            text="[color=CFE8F3]Reclamo automático al entrar al juego · ¡Completa los 7 días para ganar a Richi (Discurso)![/color]",
            markup=True,
            font_size='12sp',
            halign='left',
            valign='middle',
        )
        self.lbl_subtitle.bind(size=self.lbl_subtitle.setter('text_size'))
        box_titles.add_widget(self.lbl_title)
        box_titles.add_widget(self.lbl_subtitle)

        self.lbl_currencies = Label(
            text="🪙 0 | ✨ 0 | 🎟️ 0",
            markup=True,
            font_size='15sp',
            size_hint_x=0.40,
            halign='right',
            valign='middle',
        )
        self.lbl_currencies.bind(size=self.lbl_currencies.setter('text_size'))

        self.header_card.add_widget(box_titles)
        self.header_card.add_widget(self.lbl_currencies)
        self.main_layout.add_widget(self.header_card)

        # 2. BARRA DE RACHA SEMANAL
        self.streak_card = BoxLayout(
            orientation='vertical',
            size_hint_y=None,
            height=52,
            padding=[14, 6, 14, 6],
            spacing=4,
        )
        self._style_box(self.streak_card, (0.10, 0.14, 0.22, 0.94), border_color=(0.30, 0.56, 0.82, 0.6), radius=10)
        self.lbl_streak = Label(
            text="Racha de la semana: 0 / 7 días",
            markup=True,
            font_size='13sp',
            halign='left',
            valign='middle',
        )
        self.lbl_streak.bind(size=self.lbl_streak.setter('text_size'))
        self.pb_streak = ProgressBar(max=7, value=0, size_hint_y=None, height=14)
        self.streak_card.add_widget(self.lbl_streak)
        self.streak_card.add_widget(self.pb_streak)
        self.main_layout.add_widget(self.streak_card)

        # 3. TARJETAS HORIZONTALES (Días 1..7)
        self.scroll_days = ScrollView(size_hint_y=1, do_scroll_x=True, do_scroll_y=False)
        self.box_cards = BoxLayout(orientation='horizontal', spacing=12, size_hint_x=None, padding=[6, 6, 6, 6])
        self.box_cards.bind(minimum_width=self.box_cards.setter('width'))
        self.scroll_days.add_widget(self.box_cards)
        self.main_layout.add_widget(self.scroll_days)

        # 4. SPOTLIGHT + ACCIÓN
        self.action_card = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=66,
            padding=[14, 8, 14, 8],
            spacing=12,
        )
        self._style_box(self.action_card, (0.12, 0.16, 0.24, 0.95), border_color=(0.32, 0.72, 0.54, 0.65), radius=12)

        self.lbl_message = Label(
            text="",
            markup=True,
            font_size='13sp',
            halign='left',
            valign='middle',
            size_hint_x=0.62,
        )
        self.lbl_message.bind(size=self.lbl_message.setter('text_size'))

        self.btn_claim_main = Button(
            text="🎁 RECLAMAR HOY",
            size_hint_x=0.38,
            bold=True,
            background_color=(0.15, 0.78, 0.38, 1),
            font_size='14sp',
        )
        self.btn_claim_main.bind(on_release=lambda _x: self.claim_today())
        self.action_card.add_widget(self.lbl_message)
        self.action_card.add_widget(self.btn_claim_main)
        self.main_layout.add_widget(self.action_card)

        # 5. FOOTER
        footer = BoxLayout(size_hint_y=None, height=44)
        self.btn_back = Button(
            text="← Volver al Menú Principal",
            size_hint=(0.38, 1),
            pos_hint={'center_x': 0.5},
            bold=True,
            background_color=(0.74, 0.22, 0.26, 1),
            font_size='14sp',
        )
        self.btn_back.bind(on_release=self.go_back)
        footer.add_widget(self.btn_back)
        self.main_layout.add_widget(footer)

        self.add_widget(self.main_layout)

    def refresh_ui(self):
        st = self.calendar_manager.get_status()
        coins = st.get("coins", 0)
        essence = st.get("essence", 0)
        tickets = st.get("tickets", 0)
        cycle = st.get("current_cycle", 1)
        cur_day = st.get("current_day", 1)
        can_claim = st.get("can_claim_today", False)
        claimed_days = st.get("claimed_days", [])
        days_info = st.get("days_info", [])

        self.lbl_subtitle.text = (
            f"[color=ffd700][b]CICLO #{cycle}[/b][/color]  ·  "
            f"[color=CFE8F3]Se recoge automáticamente al entrar al juego · Día 7: Richi [Discurso][/color]"
        )
        self.lbl_currencies.text = (
            f"[color=ffd700][b]🪙 {coins}[/b][/color]   "
            f"[color=66d9ff][b]✨ {essence}[/b][/color]   "
            f"[color=ff80bf][b]🎟️ {tickets}[/b][/color]"
        )

        count_claimed = len(claimed_days)
        self.pb_streak.value = min(7, count_claimed)
        self.lbl_streak.text = (
            f"[color=5eead4][b]Progreso semanal: {count_claimed} / 7 días[/b][/color]"
            + ("   [color=ffd700]🎉 ¡Ciclo completado![/color]" if count_claimed >= 7 else f"   [color=cccccc](Siguiente premio: Día {min(7, count_claimed + 1)})[/color]")
        )

        self.box_cards.clear_widgets()
        for day_info in days_info:
            card = TarjetaDiaCalendario(day_info=day_info, on_claim_callback=self.claim_today)
            self.box_cards.add_widget(card)

        if can_claim:
            cur_reward = next((d for d in days_info if d["day"] == cur_day), {})
            reward_label = cur_reward.get("label", "Recompensa")
            desc = cur_reward.get("description", "")
            self.btn_claim_main.text = f"🎁 Reclamar Día {cur_day}: {reward_label}"
            self.btn_claim_main.disabled = False
            self.btn_claim_main.background_color = (0.15, 0.82, 0.38, 1)
            self.lbl_message.text = f"[color=00ff88][b]¡Día {cur_day} listo![/b][/color] {desc}"
        else:
            if count_claimed >= 7:
                self.btn_claim_main.text = "🎉 ¡Semana Completada!"
                self.lbl_message.text = "[color=ffd700][b]¡Completaste los 7 días![/b][/color] Mañana inicia un nuevo ciclo automáticamente."
            else:
                next_day = min(7, cur_day + 1)
                next_info = next((d for d in days_info if d["day"] == next_day), {})
                self.btn_claim_main.text = f"✓ Reclamado hoy (Mañana: Día {next_day})"
                self.lbl_message.text = (
                    f"[color=5eead4]✓ Premio de hoy recogido.[/color]  "
                    f"Mañana toca: [b]{next_info.get('icon', '🎁')} {next_info.get('label', '')}[/b]"
                )
            self.btn_claim_main.disabled = True
            self.btn_claim_main.background_color = (0.28, 0.34, 0.42, 0.88)

    def claim_today(self):
        res = self.calendar_manager.claim_today()
        if res.get("success"):
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
            self.refresh_ui()
            self.lbl_message.text = f"[color=00ff88][b]🎉 {res.get('message', '¡Recompensa reclamada!')}[/b][/color]"
            anim = Animation(opacity=0.7, duration=0.08) + Animation(opacity=1.0, duration=0.14)
            anim.start(self.action_card)
        else:
            try:
                AudioManager().play_sfx("error1")
            except Exception:
                pass
            self.lbl_message.text = f"[color=ff6666]{res.get('message', 'No se pudo reclamar.')}[/color]"

    def go_back(self, instance=None):
        try:
            AudioManager().play_sfx("select1")
        except Exception:
            pass
        if self.manager:
            if 'menu_screen' in self.manager.screen_names:
                self.manager.current = 'menu_screen'
            else:
                self.manager.current = 'main_menu'


class WeeklyCalendarModal(ModalView):
    """Modal emergente opcional para desplegar el calendario sobre cualquier pantalla."""
    def __init__(self, **kwargs):
        super().__init__(size_hint=(0.95, 0.9), auto_dismiss=True, **kwargs)
        self.calendar_manager = WeeklyCalendarManager()

        self.box_content = BoxLayout(orientation='vertical', padding=16, spacing=10)
        with self.box_content.canvas.before:
            Color(0.10, 0.14, 0.22, 0.98)
            self.bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[14, 14, 14, 14])
            Color(0.24, 0.80, 0.62, 0.85)
            self.bg_line = Line(rounded_rectangle=[self.x, self.y, self.width, self.height, 14], width=1.6)

        def _upd(inst, _v):
            self.bg_rect.pos = inst.pos
            self.bg_rect.size = inst.size
            self.bg_line.rounded_rectangle = [inst.x, inst.y, inst.width, inst.height, 14]

        self.box_content.bind(pos=_upd, size=_upd)

        header = BoxLayout(orientation='horizontal', size_hint_y=0.14)
        lbl_mtitle = Label(
            text="[color=5eead4][b]📅 CALENDARIO SEMANAL DE RECOMPENSAS[/b][/color]",
            markup=True,
            font_size='18sp',
            halign='left',
        )
        lbl_mtitle.bind(size=lbl_mtitle.setter('text_size'))
        header.add_widget(lbl_mtitle)
        self.box_content.add_widget(header)

        self.scroll = ScrollView(size_hint_y=0.60, do_scroll_x=True, do_scroll_y=False)
        self.box_days = BoxLayout(orientation='horizontal', spacing=10, size_hint_x=None)
        self.box_days.bind(minimum_width=self.box_days.setter('width'))
        self.scroll.add_widget(self.box_days)
        self.box_content.add_widget(self.scroll)

        self.btn_claim = Button(
            text="🎁 Reclamar Recompensa de Hoy",
            size_hint=(0.6, 0.13),
            pos_hint={'center_x': 0.5},
            bold=True,
            background_color=(0.15, 0.80, 0.38, 1),
        )
        self.btn_claim.bind(on_release=lambda _x: self._on_claim())
        self.box_content.add_widget(self.btn_claim)

        btn_close = Button(
            text="Cerrar",
            size_hint=(0.3, 0.11),
            pos_hint={'center_x': 0.5},
            bold=True,
            background_color=(0.68, 0.22, 0.24, 1),
        )
        btn_close.bind(on_release=self.dismiss)
        self.box_content.add_widget(btn_close)

        self.add_widget(self.box_content)
        self.refresh()

    def refresh(self):
        st = self.calendar_manager.get_status()
        self.box_days.clear_widgets()
        for d in st.get("days_info", []):
            card = TarjetaDiaCalendario(day_info=d, on_claim_callback=self._on_claim)
            self.box_days.add_widget(card)

        if st.get("can_claim_today"):
            self.btn_claim.disabled = False
            cur_day = st.get("current_day", 1)
            self.btn_claim.text = f"🎁 Reclamar Recompensa del Día {cur_day}"
        else:
            self.btn_claim.disabled = True
            self.btn_claim.text = "✓ Recompensa de hoy ya reclamada"

    def _on_claim(self):
        res = self.calendar_manager.claim_today()
        if res.get("success"):
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
            self.refresh()
