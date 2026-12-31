"""
Widget reutilizable de carta TCG dinámica para ChacalitosTCG (LBSB Engine v2).

Renderiza cartas a partir de sus artes limpios (sin texto/marco) y metadatos
reales de cards.csv, manteniendo la proporción fija 621x925 px sin deformarse.
"""

import re
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.properties import BooleanProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import escape_markup

from src.domain.card_styles import (
    get_rarity_color,
    normalize_card_type_key,
    normalize_rarity_key,
)
from src.infrastructure.loaders.card_art_loader import CardArtLoader


def _split_name_variant(raw_name: str):
    """Separa 'Melsizis (DT)' -> ('Melsizis', 'DT'); si no hay paréntesis retorna (raw_name, '')."""
    text = str(raw_name or "").strip()
    match = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", text)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return text, ""


def _format_groups(raw_groups) -> str:
    if not raw_groups:
        return ""
    if isinstance(raw_groups, (list, tuple, set)):
        items = [str(g).strip() for g in raw_groups if str(g).strip() not in ("", "-")]
        return " · ".join(items)
    items = [
        g.strip()
        for g in str(raw_groups).replace("\n", ",").split(",")
        if g.strip() not in ("", "-")
    ]
    return " · ".join(items)


def _safe_int(value, default: int = 0) -> int:
    if value is None or value == "":
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


class CardWidget(RelativeLayout):
    """Carta TCG dinámica con proporción fija 621x925 px."""

    BASE_WIDTH = 621.0
    BASE_HEIGHT = 925.0
    ASPECT_RATIO = BASE_WIDTH / BASE_HEIGHT  # ~0.67135

    card_id = StringProperty("")
    name = StringProperty("")
    cost = NumericProperty(0)
    rarity = StringProperty("Común")
    card_type = StringProperty("unit")
    hp = NumericProperty(0)
    atk = NumericProperty(0)
    spd = NumericProperty(0)
    rng = NumericProperty(1)
    groups = StringProperty("")
    ability = StringProperty("")
    art_path = StringProperty("")
    mode = StringProperty("full")  # "full" | "compact"
    discounted = BooleanProperty(False)
    original_cost = NumericProperty(-1)
    is_selected = BooleanProperty(False)

    def __init__(self, card_data=None, compact=None, **kwargs):
        card_keys = (
            "card_id", "name", "cost", "rarity", "card_type",
            "hp", "atk", "spd", "rng", "groups", "ability", "art_path",
            "mode", "discounted", "original_cost", "is_selected",
        )
        prop_overrides = {k: kwargs.pop(k) for k in list(kwargs.keys()) if k in card_keys}
        if compact is not None:
            prop_overrides["mode"] = "compact" if compact else "full"

        super().__init__(**kwargs)

        # Marco interno que mantiene la proporción exacta 621x925 centrado
        self._frame = RelativeLayout(size_hint=(None, None))
        self.add_widget(self._frame)

        # (a) Fondo y borde exterior redondeado por rareza
        with self._frame.canvas.before:
            self._border_color = Color(0.45, 0.50, 0.58, 1.0)
            self._outer_rect = RoundedRectangle(pos=(0, 0), size=(100, 150), radius=[18])
            self._bg_color = Color(0.12, 0.14, 0.18, 1.0)
            self._inner_rect = RoundedRectangle(pos=(4, 4), size=(92, 142), radius=[14])

        # (b) Arte base limpio
        self._art_image = Image(
            allow_stretch=True,
            keep_ratio=True,
            size_hint=(None, None),
        )
        self._frame.add_widget(self._art_image)

        # (d) Cabecera superior (tags + nombre + variante)
        self._header_box = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            padding=(6, 3, 6, 3),
            spacing=1,
        )
        with self._header_box.canvas.before:
            self._header_bg_color = Color(0.06, 0.08, 0.12, 0.88)
            self._header_bg = RoundedRectangle(pos=(0, 0), size=(100, 40), radius=[8])
            self._header_line_color = Color(0.45, 0.50, 0.58, 0.9)
            self._header_line = Line(rounded_rectangle=(0, 0, 100, 40, 8), width=1.2)

        self._lbl_groups = Label(
            text="",
            markup=True,
            halign="center",
            valign="middle",
            color=(0.76, 0.84, 0.94, 1.0),
            size_hint_y=None,
            height=0,
            shorten=True,
            shorten_from="right",
        )
        self._lbl_title = Label(
            text="",
            markup=True,
            bold=True,
            halign="center",
            valign="middle",
            color=(1.0, 1.0, 1.0, 1.0),
            size_hint_y=None,
            height=18,
            shorten=True,
            shorten_from="right",
        )
        self._lbl_variant = Label(
            text="",
            markup=True,
            halign="center",
            valign="middle",
            color=(0.98, 0.84, 0.42, 1.0),
            size_hint_y=None,
            height=0,
            shorten=True,
            shorten_from="right",
        )
        self._header_box.add_widget(self._lbl_groups)
        self._header_box.add_widget(self._lbl_title)
        self._header_box.add_widget(self._lbl_variant)
        self._frame.add_widget(self._header_box)

        # (c) Badge de coste (esquina superior izquierda)
        self._cost_badge = RelativeLayout(size_hint=(None, None))
        with self._cost_badge.canvas.before:
            self._cost_border_color = Color(0.95, 0.80, 0.30, 1.0)
            self._cost_outer = RoundedRectangle(pos=(0, 0), size=(36, 36), radius=[18])
            self._cost_fill_color = Color(0.08, 0.11, 0.18, 0.96)
            self._cost_inner = RoundedRectangle(pos=(2, 2), size=(32, 32), radius=[16])

        self._lbl_cost = Label(
            text="0",
            bold=True,
            markup=True,
            halign="center",
            valign="middle",
            color=(1.0, 0.96, 0.82, 1.0),
            size_hint=(1, 1),
        )
        self._cost_badge.add_widget(self._lbl_cost)
        self._frame.add_widget(self._cost_badge)

        # (e) Panel inferior semitransparente con stats + habilidad
        self._bottom_panel = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            padding=(8, 6, 8, 6),
            spacing=4,
        )
        with self._bottom_panel.canvas.before:
            self._panel_bg_color = Color(0.05, 0.07, 0.11, 0.90)
            self._panel_bg = RoundedRectangle(pos=(0, 0), size=(100, 60), radius=[10])
            self._panel_line_color = Color(0.45, 0.50, 0.58, 0.85)
            self._panel_line = Line(rounded_rectangle=(0, 0, 100, 60, 10), width=1.1)

        self._stats_bar = Label(
            text="",
            markup=True,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=22,
            shorten=True,
            shorten_from="right",
        )
        self._bottom_panel.add_widget(self._stats_bar)

        self._ability_scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self._lbl_ability = Label(
            text="",
            markup=True,
            halign="center",
            valign="top",
            color=(0.94, 0.95, 0.98, 1.0),
            size_hint_y=None,
        )
        self._lbl_ability.bind(
            texture_size=lambda inst, val: setattr(
                inst, "height", max(val[1] + 4, self._ability_scroll.height)
            )
        )
        self._ability_scroll.bind(
            height=lambda inst, val: setattr(
                self._lbl_ability,
                "height",
                max(self._lbl_ability.texture_size[1] + 4, val),
            )
        )
        self._ability_scroll.add_widget(self._lbl_ability)
        self._bottom_panel.add_widget(self._ability_scroll)
        self._frame.add_widget(self._bottom_panel)

        # Vincular cambios de tamaño/posición y propiedades
        self.bind(pos=self._update_layout, size=self._update_layout)
        self._header_box.bind(pos=self._update_header_canvas, size=self._update_header_canvas)
        self._bottom_panel.bind(pos=self._update_panel_canvas, size=self._update_panel_canvas)
        self._cost_badge.bind(pos=self._update_cost_canvas, size=self._update_cost_canvas)

        for prop_name in card_keys:
            self.bind(**{prop_name: self._refresh_content})

        if card_data is not None:
            self.set_card_data(card_data)
        if prop_overrides:
            for k, v in prop_overrides.items():
                if k == "card_id":
                    v = "" if v is None else str(v)
                elif k == "groups":
                    v = _format_groups(v)
                elif k in ("name", "rarity", "card_type", "ability", "art_path"):
                    v = "" if v is None else str(v)
                setattr(self, k, v)

        self._refresh_content()
        self._update_layout()

    def set_card_data(self, card_data: dict):
        """Carga los datos desde un diccionario estilo cards.csv o inventario."""
        obj = card_data.get("objeto")

        cid = card_data.get("card_id", card_data.get("id", getattr(obj, "id", "")))
        self.card_id = str(cid) if cid is not None else ""
        self.name = str(
            card_data.get("name", card_data.get("nombre", getattr(obj, "name", ""))) or ""
        )
        self.cost = _safe_int(
            card_data.get("cost", card_data.get("coste", getattr(obj, "cost", 0))), 0
        )
        self.rarity = str(
            card_data.get("rarity", card_data.get("rareza", getattr(obj, "rarity", "Común")))
            or "Común"
        )
        self.card_type = normalize_card_type_key(
            card_data.get("card_type", card_data.get("tipo", getattr(obj, "card_type", "unit")))
        )
        self.hp = _safe_int(
            card_data.get("hp", getattr(obj, "max_health", getattr(obj, "health", 0))), 0
        )
        self.atk = _safe_int(
            card_data.get("atk", getattr(obj, "attack", 0)), 0
        )
        self.spd = _safe_int(
            card_data.get("spd", getattr(obj, "speed", 0)), 0
        )
        self.rng = _safe_int(
            card_data.get("rng", getattr(obj, "range_atk", getattr(obj, "range", 1))), 1
        )
        self.groups = _format_groups(
            card_data.get("groups", card_data.get("grupos", getattr(obj, "groups", "")))
        )
        self.ability = str(
            card_data.get("ability", card_data.get("description", getattr(obj, "description", "")))
            or ""
        ).strip()
        self.art_path = str(card_data.get("art_path", "") or "")
        self.discounted = bool(card_data.get("discounted", card_data.get("descuento", False)))
        raw_orig = card_data.get("original_cost", card_data.get("coste_original", -1))
        self.original_cost = _safe_int(raw_orig, -1) if raw_orig not in (None, "", "?") else -1

    def _refresh_content(self, *args):
        rarity_key = normalize_rarity_key(self.rarity)
        border_rgba = (
            (0.98, 0.82, 0.22, 1.0)
            if self.is_selected
            else get_rarity_color(rarity_key, mode="border")
        )
        bg_rgba = get_rarity_color(rarity_key, mode="bg")
        is_compact = str(self.mode).strip().lower() == "compact"

        self._border_color.rgba = border_rgba
        self._bg_color.rgba = (bg_rgba[0] * 0.55, bg_rgba[1] * 0.55, bg_rgba[2] * 0.55, 1.0)
        self._header_line_color.rgba = (border_rgba[0], border_rgba[1], border_rgba[2], 0.90)
        self._panel_line_color.rgba = (border_rgba[0], border_rgba[1], border_rgba[2], 0.85)
        self._cost_border_color.rgba = border_rgba

        # Arte limpio (usa art_path explícito o CardArtLoader por card_id)
        src = self.art_path
        if not src and self.card_id:
            src = CardArtLoader.get_card_art_path(self.card_id)
        if src and self._art_image.source != src:
            self._art_image.source = src

        # Coste (resalta en verde cuando hay descuento activo)
        cost_val = _safe_int(self.cost, 0)
        if self.discounted:
            self._lbl_cost.text = f"[color=00ff88][b]{cost_val}[/b][/color]"
        else:
            self._lbl_cost.text = f"[b]{cost_val}[/b]"

        # Cabecera (nombre, variante y tags escapados para evitar rupturas de markup)
        base_name, variant = _split_name_variant(self.name)
        safe_name = escape_markup(base_name or f"#{self.card_id}")
        safe_variant = escape_markup(variant)
        safe_groups = escape_markup(self.groups)

        self._lbl_title.text = f"[b]{safe_name}[/b]"
        if is_compact:
            self._lbl_groups.text = ""
            self._lbl_variant.text = f"[i]({safe_variant})[/i]" if safe_variant else ""
        else:
            self._lbl_variant.text = f"[i]({safe_variant})[/i]" if safe_variant else ""
            self._lbl_groups.text = safe_groups if safe_groups else ""

        # Stats (solo si es unidad)
        c_type = normalize_card_type_key(self.card_type)
        if c_type == "unit":
            hp_val = _safe_int(self.hp, 0)
            atk_val = _safe_int(self.atk, 0)
            spd_val = _safe_int(self.spd, 0)
            rng_val = _safe_int(self.rng, 1)
            if is_compact:
                self._stats_bar.text = (
                    f"[color=66ff88][b]♥{hp_val}[/b][/color]  "
                    f"[color=ff6b6b][b]⚔{atk_val}[/b][/color]"
                )
            else:
                self._stats_bar.text = (
                    f"[color=66ff88][b]HP {hp_val}[/b][/color]  "
                    f"[color=ff6b6b][b]ATQ {atk_val}[/b][/color]  "
                    f"[color=55eeff][b]VEL {spd_val}[/b][/color]  "
                    f"[color=ffee55][b]RNG {rng_val}[/b][/color]"
                )
            self._stats_bar.opacity = 1.0
        else:
            tipo_label = "TRUCO" if c_type == "spell" else "ENTORNO"
            self._stats_bar.text = f"[color=c8b6ff][b]{tipo_label}[/b][/color]"
            self._stats_bar.opacity = 0.9

        # Habilidad (oculta completamente en modo compacto)
        if is_compact:
            self._lbl_ability.text = ""
            self._ability_scroll.opacity = 0.0
            self._ability_scroll.disabled = True
        else:
            self._ability_scroll.opacity = 1.0
            self._ability_scroll.disabled = False
            if self.ability:
                self._lbl_ability.text = escape_markup(self.ability)
            else:
                self._lbl_ability.text = "[i]Sin habilidad especial.[/i]"

        self._update_layout()

    def _update_header_canvas(self, *args):
        x, y = self._header_box.pos
        w, h = self._header_box.size
        r = max(4.0, h * 0.14)
        self._header_bg.pos = (x, y)
        self._header_bg.size = (w, h)
        self._header_bg.radius = [r]
        self._header_line.rounded_rectangle = (x, y, w, h, r)

    def _update_panel_canvas(self, *args):
        x, y = self._bottom_panel.pos
        w, h = self._bottom_panel.size
        r = max(5.0, min(w, h) * 0.08)
        self._panel_bg.pos = (x, y)
        self._panel_bg.size = (w, h)
        self._panel_bg.radius = [r]
        self._panel_line.rounded_rectangle = (x, y, w, h, r)

    def _update_cost_canvas(self, *args):
        w, h = self._cost_badge.size
        bw = max(1.5, w * 0.07)
        self._cost_outer.pos = (0, 0)
        self._cost_outer.size = (w, h)
        self._cost_outer.radius = [w / 2.0]
        self._cost_inner.pos = (bw, bw)
        self._cost_inner.size = (max(0, w - 2 * bw), max(0, h - 2 * bw))
        self._cost_inner.radius = [max(0, (w - 2 * bw) / 2.0)]

    def _update_layout(self, *args):
        cw, ch = self.size
        if cw <= 0 or ch <= 0:
            return

        # Ajustar _frame manteniendo estrictamente la proporción 621:925
        frame_h = min(ch, cw / self.ASPECT_RATIO)
        frame_w = frame_h * self.ASPECT_RATIO
        frame_x = (cw - frame_w) / 2.0
        frame_y = (ch - frame_h) / 2.0

        self._frame.pos = (frame_x, frame_y)
        self._frame.size = (frame_w, frame_h)

        is_compact = str(self.mode).strip().lower() == "compact"
        border_mult = 0.036 if self.is_selected else (0.030 if is_compact else 0.022)
        border = max(2.5, frame_w * border_mult)
        outer_r = max(6.0, frame_w * 0.045)
        inner_r = max(4.0, outer_r - border)

        self._outer_rect.pos = (0, 0)
        self._outer_rect.size = (frame_w, frame_h)
        self._outer_rect.radius = [outer_r]
        self._inner_rect.pos = (border, border)
        self._inner_rect.size = (frame_w - 2 * border, frame_h - 2 * border)
        self._inner_rect.radius = [inner_r]

        # Arte base (ocupa todo el interior del marco sin deformarse)
        self._art_image.pos = (border, border)
        self._art_image.size = (frame_w - 2 * border, frame_h - 2 * border)

        # Badge de coste (esquina superior izquierda)
        badge_size = frame_w * (0.20 if is_compact else 0.165)
        pad = frame_w * 0.032
        self._cost_badge.size = (badge_size, badge_size)
        self._cost_badge.pos = (border + pad * 0.4, frame_h - border - badge_size - pad * 0.4)
        self._lbl_cost.font_size = max(10.0, badge_size * 0.56)

        # Cabecera (derecha del badge de coste)
        header_x = self._cost_badge.right + pad * 0.35
        header_w = max(16.0, frame_w - border - pad * 0.4 - header_x)
        header_h = frame_h * (0.145 if is_compact else 0.125)
        header_y = frame_h - border - header_h - pad * 0.4
        self._header_box.pos = (header_x, header_y)
        self._header_box.size = (header_w, header_h)
        pad_h = max(2.0, pad * 0.25)
        self._header_box.padding = (pad_h, pad_h * 0.6, pad_h, pad_h * 0.6)
        inner_header_w = max(12.0, header_w - 2 * pad_h)
        inner_header_h = max(10.0, header_h - 2 * pad_h * 0.6)

        has_variant = bool(self._lbl_variant.text)
        if is_compact:
            self._lbl_groups.opacity = 0.0
            self._lbl_groups.height = 0
            if has_variant:
                title_h = inner_header_h * 0.62
                var_h = inner_header_h * 0.38
            else:
                title_h = inner_header_h
                var_h = 0
            self._lbl_title.height = title_h
            self._lbl_variant.height = var_h
            self._lbl_variant.opacity = 1.0 if has_variant else 0.0
            self._lbl_title.font_size = max(8.5, min(title_h * 0.72, frame_w * 0.095))
            self._lbl_variant.font_size = max(7.0, min(var_h * 0.72, frame_w * 0.068))
        else:
            groups_h = inner_header_h * 0.28
            title_h = inner_header_h * 0.46
            var_h = inner_header_h * 0.26 if has_variant else 0
            if not has_variant:
                title_h += inner_header_h * 0.26
            self._lbl_groups.opacity = 1.0
            self._lbl_groups.height = groups_h
            self._lbl_title.height = title_h
            self._lbl_variant.height = var_h
            self._lbl_variant.opacity = 1.0 if has_variant else 0.0
            self._lbl_groups.font_size = max(8.0, min(groups_h * 0.75, frame_w * 0.032))
            self._lbl_title.font_size = max(10.0, min(title_h * 0.72, frame_w * 0.056))
            self._lbl_variant.font_size = max(8.5, min(var_h * 0.72, frame_w * 0.038))

        self._lbl_groups.text_size = (inner_header_w, self._lbl_groups.height)
        self._lbl_title.text_size = (inner_header_w, self._lbl_title.height)
        self._lbl_variant.text_size = (inner_header_w, self._lbl_variant.height)

        # Panel inferior (compacto: solo stats mínimos sin ScrollView; completo: stats + habilidad)
        is_unit = normalize_card_type_key(self.card_type) == "unit"
        panel_h = frame_h * (0.145 if is_compact else (0.285 if is_unit else 0.255))
        panel_w = frame_w - 2 * (border + pad * 0.4)
        panel_x = border + pad * 0.4
        panel_y = border + pad * 0.4

        self._bottom_panel.pos = (panel_x, panel_y)
        self._bottom_panel.size = (panel_w, panel_h)
        pad_p = max(2.0, pad * 0.35)
        self._bottom_panel.padding = (pad_p, pad_p * 0.6, pad_p, pad_p * 0.6)
        inner_panel_w = max(12.0, panel_w - 2 * pad_p)

        if is_compact:
            stats_h = max(12.0, panel_h - 2 * pad_p * 0.6)
            self._stats_bar.height = stats_h
            self._stats_bar.font_size = max(8.5, min(stats_h * 0.72, frame_w * 0.095))
            self._stats_bar.text_size = (inner_panel_w, stats_h)
            self._ability_scroll.size_hint_y = None
            self._ability_scroll.height = 0
        else:
            stats_h = max(16.0, panel_h * 0.22)
            self._stats_bar.height = stats_h
            self._stats_bar.font_size = max(9.0, min(stats_h * 0.76, frame_w * 0.041))
            self._stats_bar.text_size = (inner_panel_w, stats_h)

            self._ability_scroll.size_hint_y = 1
            ability_w = max(12.0, inner_panel_w - 4.0)
            self._lbl_ability.font_size = max(8.5, frame_w * 0.036)
            self._lbl_ability.text_size = (ability_w, None)
            self._lbl_ability.height = max(
                self._lbl_ability.texture_size[1] + 4,
                self._ability_scroll.height,
            )


class CardBackWidget(RelativeLayout):
    """Dorso de carta TCG con la misma proporción 621x925, diseño invertido y logo del juego."""

    BASE_WIDTH = 621.0
    BASE_HEIGHT = 925.0
    ASPECT_RATIO = BASE_WIDTH / BASE_HEIGHT

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self._frame = RelativeLayout(size_hint=(None, None))
        self.add_widget(self._frame)

        with self._frame.canvas.before:
            self._border_color = Color(0.58, 0.50, 0.85, 1.0)
            self._outer_rect = RoundedRectangle(pos=(0, 0), size=(100, 150), radius=[18])
            self._bg_color = Color(0.09, 0.11, 0.17, 1.0)
            self._inner_rect = RoundedRectangle(pos=(4, 4), size=(92, 142), radius=[14])
            self._deco_color = Color(0.76, 0.68, 0.96, 0.45)
            self._deco_line = Line(rounded_rectangle=(10, 10, 80, 130, 10), width=1.4)

        logo_path = self._resolve_logo_path()
        self._logo = Image(
            source=logo_path or "",
            allow_stretch=True,
            keep_ratio=True,
            size_hint=(None, None),
            opacity=1.0 if logo_path else 0.0,
        )
        self._frame.add_widget(self._logo)

        self.bind(pos=self._update_layout, size=self._update_layout)
        self._update_layout()

    @staticmethod
    def _resolve_logo_path() -> str:
        import os
        from src.infrastructure.path_manager import PathManager

        for rel in ("images/app_icon.png", "images/BetaLogo.png"):
            candidate = PathManager.get_asset_path(rel)
            if os.path.exists(candidate):
                return candidate
            alt = PathManager.get_asset_path(os.path.join("src", rel))
            if os.path.exists(alt):
                return alt
        return ""

    def _update_layout(self, *args):
        cw, ch = self.size
        if cw <= 0 or ch <= 0:
            return

        frame_h = min(ch, cw / self.ASPECT_RATIO)
        frame_w = frame_h * self.ASPECT_RATIO
        frame_x = (cw - frame_w) * 0.5
        frame_y = (ch - frame_h) * 0.5

        self._frame.size = (frame_w, frame_h)
        self._frame.pos = (frame_x, frame_y)

        border = max(2.0, frame_w * 0.022)
        outer_r = max(6.0, frame_w * 0.055)
        inner_r = max(4.0, outer_r - border * 0.6)

        self._outer_rect.pos = (0, 0)
        self._outer_rect.size = (frame_w, frame_h)
        self._outer_rect.radius = [outer_r]

        self._inner_rect.pos = (border, border)
        self._inner_rect.size = (max(0, frame_w - 2 * border), max(0, frame_h - 2 * border))
        self._inner_rect.radius = [inner_r]

        inset = max(5.0, border + frame_w * 0.045)
        self._deco_line.rounded_rectangle = (
            inset,
            inset,
            max(0, frame_w - 2 * inset),
            max(0, frame_h - 2 * inset),
            max(3.0, inner_r * 0.75),
        )
        self._deco_line.width = max(1.0, frame_w * 0.008)

        logo_size = frame_w * 0.68
        self._logo.size = (logo_size, logo_size)
        self._logo.pos = ((frame_w - logo_size) * 0.5, (frame_h - logo_size) * 0.5)