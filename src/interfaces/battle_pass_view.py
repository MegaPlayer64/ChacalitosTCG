# src/interfaces/battle_pass_view.py
"""
Vista interactiva y colorida del Pase de Batalla para Chacalitos TCG.
Incluye:
- Paleta temática dinámica según el mes/temporada activa.
- Banner superior con vista previa de la carta de evento y chips de divisas.
- Barra de nivel/EXP estilizada con botón 'Reclamar Todo'.
- Dos pestañas interactivas:
  1) Pista de Recompensas (tarjetas codificadas por color y tipo, con animación al reclamar).
  2) Misiones Semanales (4 semanas ligadas a los tags sociales y temática del evento).
"""

from datetime import datetime
from kivy.animation import Animation
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.progressbar import ProgressBar
from kivy.graphics import Color, RoundedRectangle, Line

from src.domain.battle_pass_manager import BattlePassManager
from src.domain.season_mission_manager import SeasonMissionManager
from src.domain.grid_background import FondoCuadriculado
from src.domain.audio_manager import AudioManager


# Paletas vibrantes por mes (accent, card_bg, banner_bg, hex_accent)
_SEASON_THEMES = {
    "01": ((0.14, 0.78, 0.86, 1), (0.09, 0.20, 0.28, 0.96), (0.10, 0.30, 0.42, 0.96), "22d3ee"),
    "02": ((0.14, 0.78, 0.86, 1), (0.09, 0.20, 0.28, 0.96), (0.10, 0.30, 0.42, 0.96), "22d3ee"),
    "03": ((0.35, 0.72, 0.98, 1), (0.11, 0.17, 0.29, 0.96), (0.14, 0.24, 0.44, 0.96), "60a5fa"),
    "04": ((0.95, 0.55, 0.78, 1), (0.20, 0.13, 0.24, 0.96), (0.30, 0.16, 0.36, 0.96), "f472b6"),
    "05": ((0.96, 0.70, 0.22, 1), (0.22, 0.16, 0.10, 0.96), (0.34, 0.22, 0.11, 0.96), "fbbf24"),
    "06": ((0.96, 0.70, 0.22, 1), (0.22, 0.16, 0.10, 0.96), (0.34, 0.22, 0.11, 0.96), "fbbf24"),
    "07": ((0.40, 0.82, 0.98, 1), (0.10, 0.18, 0.28, 0.96), (0.13, 0.26, 0.42, 0.96), "38bdf8"),
    "08": ((0.68, 0.46, 0.96, 1), (0.17, 0.12, 0.28, 0.96), (0.25, 0.16, 0.44, 0.96), "a78bfa"),
    "09": ((0.94, 0.28, 0.36, 1), (0.22, 0.12, 0.16, 0.96), (0.36, 0.14, 0.20, 0.96), "f43f5e"),
    "10": ((1.00, 0.48, 0.10, 1), (0.19, 0.10, 0.26, 0.97), (0.31, 0.12, 0.38, 0.97), "ff7a1a"),
    "11": ((0.22, 0.82, 0.56, 1), (0.10, 0.22, 0.18, 0.96), (0.12, 0.32, 0.24, 0.96), "34d399"),
    "12": ((0.26, 0.85, 0.72, 1), (0.09, 0.22, 0.22, 0.96), (0.12, 0.34, 0.32, 0.96), "2dd4bf"),
}

_REWARD_STYLE = {
    "coins": ("🪙", (0.98, 0.78, 0.18, 1), "ffd700"),
    "essence": ("✨", (0.35, 0.78, 0.98, 1), "66d9ff"),
    "craft_essence": ("✨", (0.35, 0.78, 0.98, 1), "66d9ff"),
    "tickets": ("🎟️", (0.98, 0.45, 0.72, 1), "ff80bf"),
    "card": ("🌟", (1.00, 0.62, 0.14, 1), "ffb347"),
}


class BattlePassView(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bp_manager = BattlePassManager()
        self.active_tab = "rewards"  # "rewards" | "missions"
        self.selected_week = SeasonMissionManager.get_current_week()

        fondo_grilla = FondoCuadriculado(size=self.size)
        self.add_widget(fondo_grilla, index=0)

        self.build_ui()

    def _get_theme(self):
        month = datetime.now().strftime("%m")
        return _SEASON_THEMES.get(month, _SEASON_THEMES["01"])

    def on_enter(self):
        """Refresca el progreso, las recompensas y las misiones semanales al abrir la pantalla."""
        self.bp_manager = BattlePassManager()
        self.selected_week = SeasonMissionManager.get_current_week()
        self.refresh_ui()

    def _style_box(self, widget, bg_color, border_color=None, radius=12, line_width=1.4):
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

    def build_ui(self):
        self.main_layout = BoxLayout(orientation='vertical', padding=[18, 12, 18, 12], spacing=10)

        # 1. BANNER SUPERIOR: Arte del evento + Título + Divisas
        self.header_card = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=96,
            padding=[14, 10, 14, 10],
            spacing=12,
        )

        self.box_featured_art = BoxLayout(size_hint_x=None, width=74, padding=[2, 2, 2, 2])
        self.header_card.add_widget(self.box_featured_art)

        box_titles = BoxLayout(orientation='vertical', spacing=2, size_hint_x=0.58)
        self.lbl_title = Label(
            text="[b]PASE DE BATALLA[/b]",
            markup=True,
            font_size='21sp',
            halign='left',
            valign='middle',
        )
        self.lbl_title.bind(size=self.lbl_title.setter('text_size'))

        self.lbl_subtitle = Label(
            text="",
            markup=True,
            font_size='12sp',
            halign='left',
            valign='middle',
        )
        self.lbl_subtitle.bind(size=self.lbl_subtitle.setter('text_size'))
        box_titles.add_widget(self.lbl_title)
        box_titles.add_widget(self.lbl_subtitle)
        self.header_card.add_widget(box_titles)

        self.lbl_currencies = Label(
            text="🪙 0 | ✨ 0 | 🎟️ 0",
            markup=True,
            font_size='15sp',
            size_hint_x=0.34,
            halign='right',
            valign='middle',
        )
        self.lbl_currencies.bind(size=self.lbl_currencies.setter('text_size'))
        self.header_card.add_widget(self.lbl_currencies)
        self.main_layout.add_widget(self.header_card)

        # 2. TARJETA DE PROGRESO DE NIVEL + RECLAMAR TODO
        self.progress_card = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=64,
            padding=[14, 8, 14, 8],
            spacing=12,
        )
        box_bar = BoxLayout(orientation='vertical', spacing=4, size_hint_x=0.76)
        self.lbl_level_info = Label(
            text="Nivel 1 | EXP: 0 / 100",
            font_size='14sp',
            markup=True,
            halign='left',
            valign='middle',
        )
        self.lbl_level_info.bind(size=self.lbl_level_info.setter('text_size'))
        self.pb_exp = ProgressBar(max=100, value=0, size_hint_y=None, height=18)
        box_bar.add_widget(self.lbl_level_info)
        box_bar.add_widget(self.pb_exp)

        self.btn_claim_all = Button(
            text="🎁 Reclamar Todo",
            size_hint_x=0.24,
            bold=True,
            font_size='13sp',
            background_color=(0.16, 0.78, 0.38, 1),
        )
        self.btn_claim_all.bind(on_release=lambda _x: self.claim_all_available())

        self.progress_card.add_widget(box_bar)
        self.progress_card.add_widget(self.btn_claim_all)
        self.main_layout.add_widget(self.progress_card)

        # 3. PESTAÑAS INTERACTIVAS: Recompensas vs. Misiones Semanales
        self.tab_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=42, spacing=10)
        self.btn_tab_rewards = Button(
            text="🎁 PISTA DE RECOMPENSAS",
            bold=True,
            font_size='14sp',
        )
        self.btn_tab_missions = Button(
            text="🎯 MISIONES SEMANALES",
            bold=True,
            font_size='14sp',
        )
        self.btn_tab_rewards.bind(on_release=lambda _x: self.switch_tab("rewards"))
        self.btn_tab_missions.bind(on_release=lambda _x: self.switch_tab("missions"))
        self.tab_bar.add_widget(self.btn_tab_rewards)
        self.tab_bar.add_widget(self.btn_tab_missions)
        self.main_layout.add_widget(self.tab_bar)

        # 4. ÁREA DE CONTENIDO DINÁMICO
        self.content_area = BoxLayout(orientation='vertical', size_hint_y=1, spacing=8)
        self.main_layout.add_widget(self.content_area)

        # 5. FOOTER
        self.footer = BoxLayout(orientation='horizontal', size_hint_y=None, height=46, spacing=10)
        self.lbl_feedback = Label(
            text="",
            markup=True,
            font_size='13sp',
            halign='left',
            valign='middle',
            size_hint_x=0.65,
        )
        self.lbl_feedback.bind(size=self.lbl_feedback.setter('text_size'))
        self.btn_back = Button(
            text="← Volver al Menú",
            size_hint_x=0.35,
            background_color=(0.74, 0.22, 0.26, 1),
            bold=True,
            font_size='14sp',
        )
        self.btn_back.bind(on_release=self.go_back)
        self.footer.add_widget(self.lbl_feedback)
        self.footer.add_widget(self.btn_back)
        self.main_layout.add_widget(self.footer)

        self.add_widget(self.main_layout)

    def switch_tab(self, tab_name: str):
        self.active_tab = tab_name
        try:
            AudioManager().play_sfx("select1")
        except Exception:
            pass
        self.refresh_ui()

    def refresh_ui(self):
        self.bp_manager = BattlePassManager()
        accent, card_bg, banner_bg, hex_acc = self._get_theme()

        self._style_box(self.header_card, banner_bg, border_color=accent, radius=14, line_width=1.8)
        self._style_box(self.progress_card, card_bg, border_color=(accent[0], accent[1], accent[2], 0.55), radius=12, line_width=1.2)

        bp = self.bp_manager.profile_data.get("battle_pass", {})
        currencies = self.bp_manager.profile_data.get("currencies", {})
        config = self.bp_manager.season_config
        rewards_cfg = config.get("rewards", {})
        sm_status = SeasonMissionManager.get_or_create_season_missions()
        feat_meta = sm_status.get("featured_meta", {})

        current_lvl = int(bp.get("level", 1))
        current_exp = int(bp.get("exp", 0))
        exp_per_lvl = int(config.get("exp_per_level", 100))
        max_lvl = int(config.get("max_level", 30))
        claimed_lvls = bp.get("claimed_levels", [])

        coins = self.bp_manager.profile_data.get("coins", currencies.get("coins", 0))
        essence = self.bp_manager.profile_data.get("craft_essence", currencies.get("essence", 0))
        tickets = self.bp_manager.profile_data.get("tickets", currencies.get("tickets", 0))

        # Miniatura de la carta de evento en el banner
        self.box_featured_art.clear_widgets()
        feat_id = str(config.get("featured_card_id", "")).strip()
        art_added = False
        if feat_id:
            try:
                from src.interfaces.widgets.card_art_widget import CardArtWidget
                self.box_featured_art.add_widget(CardArtWidget(card_id=feat_id, is_detail=False))
                art_added = True
            except Exception:
                pass
        if not art_added:
            self.box_featured_art.add_widget(Label(text="🌟", font_size='34sp'))

        feat_name = feat_meta.get("featured_name", "Carta de Evento")
        p_tag = feat_meta.get("primary_tag", "—")
        s_tag = feat_meta.get("secondary_tag", "—")
        self.lbl_title.text = f"[color={hex_acc}][b]{config.get('season_name', 'Pase de Batalla')}[/b][/color]"
        self.lbl_subtitle.text = (
            f"[color=EEEEEE]Carta Evento: [b]{feat_name}[/b][/color]  "
            f"[color=99ccff]· Tags: {p_tag} / {s_tag}[/color]"
        )
        self.lbl_currencies.text = (
            f"[color=ffd700][b]🪙 {coins}[/b][/color]   "
            f"[color=66d9ff][b]✨ {essence}[/b][/color]   "
            f"[color=ff80bf][b]🎟️ {tickets}[/b][/color]"
        )

        pct = min(100, int((current_exp / exp_per_lvl) * 100)) if exp_per_lvl > 0 else 100
        self.lbl_level_info.text = (
            f"[color={hex_acc}][b]NIVEL {current_lvl} / {max_lvl}[/b][/color]   "
            f"[color=ffffff]EXP: {current_exp} / {exp_per_lvl} ({pct}%)[/color]"
        )
        self.pb_exp.max = max(1, exp_per_lvl)
        self.pb_exp.value = min(exp_per_lvl, current_exp)

        # Contar cuántas recompensas hay listas para reclamar
        claimable = [
            int(lvl_s) for lvl_s in rewards_cfg.keys()
            if lvl_s.isdigit() and int(lvl_s) <= current_lvl and int(lvl_s) not in claimed_lvls
        ]
        if claimable:
            self.btn_claim_all.disabled = False
            self.btn_claim_all.text = f"🎁 Reclamar ({len(claimable)})"
            self.btn_claim_all.background_color = (0.16, 0.80, 0.40, 1)
        else:
            self.btn_claim_all.disabled = True
            self.btn_claim_all.text = "✓ Al día"
            self.btn_claim_all.background_color = (0.30, 0.34, 0.40, 0.85)

        # Contar misiones reclamables para el badge de la pestaña
        missions_list = sm_status.get("missions", [])
        cur_week = sm_status.get("current_week", 1)
        m_claimable = sum(
            1 for m in missions_list
            if int(m.get("week", 1)) <= cur_week and m.get("completed") and not m.get("claimed")
        )
        self.btn_tab_missions.text = (
            f"🎯 MISIONES SEMANALES ({m_claimable} lista{'s' if m_claimable != 1 else ''})"
            if m_claimable > 0
            else f"🎯 MISIONES SEMANALES (Sem {cur_week}/4)"
        )

        if self.active_tab == "rewards":
            self.btn_tab_rewards.background_color = accent
            self.btn_tab_missions.background_color = (0.20, 0.23, 0.30, 0.95)
            self._render_rewards_track(config, current_lvl, claimed_lvls, accent)
        else:
            self.btn_tab_rewards.background_color = (0.20, 0.23, 0.30, 0.95)
            self.btn_tab_missions.background_color = accent
            self._render_missions_tab(sm_status, accent, card_bg, hex_acc)

    def _render_rewards_track(self, config, current_lvl, claimed_lvls, accent):
        self.content_area.clear_widgets()
        rewards_cfg = config.get("rewards", {})
        max_lvl = int(config.get("max_level", 30))

        scroll = ScrollView(do_scroll_x=True, do_scroll_y=False)
        grid = GridLayout(rows=1, spacing=12, size_hint_x=None, padding=[6, 8, 6, 8])
        grid.bind(minimum_width=grid.setter('width'))

        for lvl in range(1, max_lvl + 1):
            reward_data = rewards_cfg.get(str(lvl))
            is_card = bool(reward_data and reward_data.get("type") == "card")
            card_w = 178 if is_card else 142
            card = BoxLayout(orientation='vertical', size_hint=(None, 1), width=card_w, padding=[10, 8, 10, 8], spacing=6)

            r_type = reward_data.get("type", "") if reward_data else ""
            icon, type_col, type_hex = _REWARD_STYLE.get(r_type, ("•", (0.45, 0.48, 0.54, 1), "aaaaaa"))

            if lvl in claimed_lvls:
                bg = (0.12, 0.26, 0.18, 0.96)
                border = (0.20, 0.80, 0.45, 0.85)
            elif lvl <= current_lvl and reward_data:
                bg = (0.16, 0.28, 0.52, 0.98)
                border = type_col
            elif is_card:
                bg = (0.26, 0.16, 0.34, 0.97)
                border = (1.0, 0.78, 0.20, 0.92)
            else:
                bg = (0.11, 0.13, 0.18, 0.92)
                border = (0.26, 0.30, 0.38, 0.5) if reward_data else None

            self._style_box(card, bg, border_color=border, radius=12, line_width=1.8 if (is_card or (lvl <= current_lvl and reward_data)) else 1.1)

            # Barra superior de color según tipo de recompensa
            stripe = BoxLayout(size_hint_y=None, height=6)
            self._style_box(stripe, type_col if reward_data else (0.22, 0.24, 0.28, 0.6), radius=3)
            card.add_widget(stripe)

            lbl_num = Label(
                text=f"[color={type_hex if reward_data else '888888'}][b]NIVEL {lvl}[/b][/color]",
                font_size='14sp',
                markup=True,
                size_hint_y=None,
                height=26,
            )
            card.add_widget(lbl_num)

            if reward_data:
                if is_card and reward_data.get("card_id"):
                    box_art = BoxLayout(size_hint_y=0.46, padding=[8, 0, 8, 0])
                    added = False
                    try:
                        from src.interfaces.widgets.card_art_widget import CardArtWidget
                        box_art.add_widget(CardArtWidget(card_id=str(reward_data["card_id"]), is_detail=False))
                        added = True
                    except Exception:
                        pass
                    if not added:
                        box_art.add_widget(Label(text="🌟", font_size='38sp'))
                    card.add_widget(box_art)
                else:
                    card.add_widget(Label(text=icon, font_size='34sp', size_hint_y=0.40))

                lbl_desc = Label(
                    text=f"[b]{reward_data.get('label', 'Recompensa')}[/b]",
                    font_size='12sp',
                    markup=True,
                    halign='center',
                    valign='middle',
                    size_hint_y=0.28,
                )
                lbl_desc.bind(size=lbl_desc.setter('text_size'))
                card.add_widget(lbl_desc)

                if lvl in claimed_lvls:
                    btn = Button(
                        text="✓ Reclamado",
                        disabled=True,
                        size_hint_y=None,
                        height=34,
                        font_size='12sp',
                        background_color=(0.20, 0.45, 0.30, 0.9),
                    )
                elif lvl <= current_lvl:
                    btn = Button(
                        text="🎁 Reclamar",
                        bold=True,
                        size_hint_y=None,
                        height=34,
                        font_size='12sp',
                        background_color=(0.16, 0.82, 0.38, 1),
                    )
                    btn.bind(on_release=lambda inst, l=lvl, c=card: self.claim_level(l, c))
                else:
                    btn = Button(
                        text=f"🔒 Nv. {lvl}",
                        disabled=True,
                        size_hint_y=None,
                        height=34,
                        font_size='12sp',
                        background_color=(0.24, 0.26, 0.32, 0.85),
                    )
                card.add_widget(btn)
            else:
                card.add_widget(Label(text="—", font_size='22sp', color=(0.4, 0.44, 0.5, 1), size_hint_y=0.5))
                card.add_widget(Label(text="[color=666666]Sin premio[/color]", markup=True, font_size='11sp', size_hint_y=0.3))

            grid.add_widget(card)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def _render_missions_tab(self, sm_status, accent, card_bg, hex_acc):
        self.content_area.clear_widgets()
        cur_week = int(sm_status.get("current_week", 1))
        missions = sm_status.get("missions", [])
        feat_meta = sm_status.get("featured_meta", {})

        # Selector de Semanas (Sem 1..4)
        week_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=40, spacing=8)
        week_labels = {
            1: f"Sem 1 · {feat_meta.get('primary_tag', 'Tag 1')}",
            2: f"Sem 2 · {feat_meta.get('secondary_tag', 'Tag 2')}",
            3: f"Sem 3 · Temática",
            4: f"Sem 4 · {feat_meta.get('featured_name', 'Evento')[:16]}",
        }
        for w in range(1, 5):
            unlocked = w <= cur_week
            is_sel = (w == self.selected_week)
            prefix = "" if unlocked else "🔒 "
            btn_w = Button(
                text=f"{prefix}{week_labels[w]}",
                font_size='12sp',
                bold=is_sel,
                background_color=(accent if is_sel else ((0.18, 0.24, 0.34, 0.96) if unlocked else (0.14, 0.15, 0.20, 0.8))),
            )
            btn_w.bind(on_release=lambda _inst, wk=w: self._select_week(wk))
            week_bar.add_widget(btn_w)
        self.content_area.add_widget(week_bar)

        # Lista de misiones de la semana seleccionada
        week_missions = [m for m in missions if int(m.get("week", 1)) == self.selected_week]
        is_week_locked = self.selected_week > cur_week

        if is_week_locked:
            banner_lock = BoxLayout(size_hint_y=None, height=34, padding=[10, 4, 10, 4])
            self._style_box(banner_lock, (0.24, 0.16, 0.16, 0.92), border_color=(0.95, 0.55, 0.25, 0.7), radius=8)
            banner_lock.add_widget(Label(
                text=f"[color=ffcc80]🔒 Esta semana aún no se desbloquea (Semana actual: {cur_week}/4). ¡Aquí ves el adelanto de sus objetivos![/color]",
                markup=True,
                font_size='12sp',
            ))
            self.content_area.add_widget(banner_lock)

        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        grid = GridLayout(cols=1, spacing=10, size_hint_y=None, padding=[4, 6, 4, 6])
        grid.bind(minimum_height=grid.setter('height'))

        for m in week_missions:
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=88, padding=[14, 10, 14, 10], spacing=12)
            completed = bool(m.get("completed", False))
            claimed = bool(m.get("claimed", False))
            prog = int(m.get("progress", 0))
            req = max(1, int(m.get("required_amount", 1)))

            if claimed:
                bg = (0.12, 0.24, 0.17, 0.94)
                border = (0.20, 0.75, 0.42, 0.8)
            elif completed and not is_week_locked:
                bg = (0.15, 0.26, 0.44, 0.98)
                border = accent
            else:
                bg = card_bg
                border = (accent[0], accent[1], accent[2], 0.45)

            self._style_box(row, bg, border_color=border, radius=10, line_width=1.4)

            info = BoxLayout(orientation='vertical', spacing=4, size_hint_x=0.72)
            lbl_m = Label(
                text=(
                    f"[color={hex_acc}][b]{m.get('focus', 'Misión')}[/b][/color]  ·  "
                    f"[b]{m.get('description', '')}[/b]"
                ),
                markup=True,
                font_size='13sp',
                halign='left',
                valign='middle',
            )
            lbl_m.bind(size=lbl_m.setter('text_size'))
            info.add_widget(lbl_m)

            pb = ProgressBar(max=req, value=min(req, prog), size_hint_y=None, height=12)
            info.add_widget(pb)

            lbl_rew = Label(
                text=(
                    f"[color=eeeeee]{prog}/{req}[/color]   |   "
                    f"[color=a78bfa][b]+{m.get('reward_exp', 0)} EXP[/b][/color]  "
                    f"[color=ffd700]+{m.get('reward_coins', 0)} 🪙[/color]  "
                    f"[color=66d9ff]+{m.get('reward_essence', 0)} ✨[/color]"
                ),
                markup=True,
                font_size='12sp',
                halign='left',
                valign='middle',
            )
            lbl_rew.bind(size=lbl_rew.setter('text_size'))
            info.add_widget(lbl_rew)
            row.add_widget(info)

            if claimed:
                btn_m = Button(text="✓ Reclama", disabled=True, size_hint_x=0.28, font_size='12sp', background_color=(0.2, 0.42, 0.3, 0.9))
                btn_m.text = "✓ Reclamada"
            elif is_week_locked:
                btn_m = Button(text="🔒 Próxim.", disabled=True, size_hint_x=0.28, font_size='12sp', background_color=(0.25, 0.27, 0.33, 0.85))
            elif completed:
                btn_m = Button(text="🎁 Reclamar", bold=True, size_hint_x=0.28, font_size='13sp', background_color=(0.16, 0.82, 0.40, 1))
                btn_m.bind(on_release=lambda _inst, mid=m.get("id"): self._claim_mission(mid))
            else:
                btn_m = Button(text=f"{int(min(100, prog * 100 / req))}%", disabled=True, size_hint_x=0.28, font_size='13sp', background_color=(0.22, 0.28, 0.38, 0.9))

            row.add_widget(btn_m)
            grid.add_widget(row)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def _select_week(self, week_num: int):
        self.selected_week = week_num
        try:
            AudioManager().play_sfx("select1")
        except Exception:
            pass
        self.refresh_ui()

    def _claim_mission(self, mission_id: str):
        res = SeasonMissionManager.claim_mission(mission_id)
        if res.get("success"):
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
            lvl_msg = f"  🎉 ¡Nivel {res['new_level']}!" if res.get("level_up") else ""
            self.lbl_feedback.text = f"[color=00ff88][b]✓ Misión reclamada: {res['message']}{lvl_msg}[/b][/color]"
            self.refresh_ui()
        else:
            try:
                AudioManager().play_sfx("error1")
            except Exception:
                pass
            self.lbl_feedback.text = f"[color=ff6666]{res.get('message', 'No se pudo reclamar.')}[/color]"

    def claim_level(self, level: int, card_widget=None):
        if self.bp_manager.claim_reward(level):
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
            if card_widget is not None:
                anim = Animation(opacity=0.65, duration=0.08) + Animation(opacity=1.0, duration=0.12)
                anim.start(card_widget)
            self.lbl_feedback.text = f"[color=00ff88][b]🎉 ¡Recompensa del Nivel {level} reclamada![/b][/color]"
            self.refresh_ui()
        else:
            try:
                AudioManager().play_sfx("error1")
            except Exception:
                pass

    def claim_all_available(self):
        bp = self.bp_manager.profile_data.get("battle_pass", {})
        rewards_cfg = self.bp_manager.season_config.get("rewards", {})
        cur_lvl = int(bp.get("level", 1))
        claimed = bp.get("claimed_levels", [])

        count = 0
        for lvl_s in sorted(rewards_cfg.keys(), key=lambda s: int(s) if s.isdigit() else 999):
            if not lvl_s.isdigit():
                continue
            lvl = int(lvl_s)
            if lvl <= cur_lvl and lvl not in claimed:
                if self.bp_manager.claim_reward(lvl):
                    count += 1
        if count > 0:
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
            self.lbl_feedback.text = f"[color=00ff88][b]🎉 ¡Reclamaste {count} recompensa{'s' if count != 1 else ''} de golpe![/b][/color]"
            self.refresh_ui()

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
