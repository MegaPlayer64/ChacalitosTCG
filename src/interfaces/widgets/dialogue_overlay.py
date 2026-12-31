"""
Motor de Diálogos Secuenciales (DialogueOverlay) para el Modo Tutorial y Escenas.

Características:
- Cola de nodos y cola interna de líneas cortas ("lines": ["...", "..."]).
- Retrato de Dante vía CardArtLoader.get_card_art_path(7) (con fallback seguro a placeholder.png).
- Totalmente no bloqueante: nunca congela Clock ni interrumpe animaciones; los clics fuera
  de la caja de diálogo pasan directamente al tablero o botones subyacentes.
- Resaltado visual animado (highlight) sobre elementos de UI registrados por clave.
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label

from src.infrastructure.loaders.card_art_loader import CardArtLoader
from src.interfaces.widgets.card_art_widget import CardArtWidget


class _ClickableDialogueBox(ButtonBehavior, BoxLayout):
    """Caja de diálogo clicable sin bloquear el resto de la pantalla."""
    pass


class DialogueOverlay(FloatLayout):
    """
    Overlay reutilizable en Kivy para mostrar diálogos guiados de Dante paso a paso.
    """

    def __init__(
        self,
        default_anchor="bottom",
        position=None,
        bottom_offset=None,
        top_hint=0.96,
        highlight_resolver=None,
        **kwargs,
    ):
        super().__init__(size_hint=(1, 1), pos_hint={"x": 0, "y": 0}, **kwargs)
        self.default_anchor = position or default_anchor
        self.bottom_offset = dp(95) if bottom_offset is None else bottom_offset
        self.top_hint = top_hint
        self.highlight_resolver = highlight_resolver

        self._node_queue: list[dict] = []
        self._current_node: dict | None = None
        self._current_lines: list[str] = []
        self._line_index: int = 0
        self._on_step_closed = None
        self._is_visible = False

        # Capa canvas para rectángulos de resaltado (highlight)
        self._highlight_widgets: list = []
        self._pulse_anim = None

        # Caja principal del diálogo
        self.box_dialogue = _ClickableDialogueBox(
            orientation="horizontal",
            padding=[dp(12), dp(8), dp(12), dp(8)],
            spacing=dp(10),
            size_hint=(0.94, None),
            height=dp(96),
            pos_hint={"center_x": 0.5, "top": self.top_hint}
            if self.default_anchor == "top"
            else {"center_x": 0.5, "y": 0.02},
        )
        self.box_dialogue.bind(on_release=lambda *_: self.advance())

        with self.box_dialogue.canvas.before:
            self._bg_color = Color(0.07, 0.09, 0.14, 0.94)
            self._bg_rect = RoundedRectangle(
                pos=self.box_dialogue.pos, size=self.box_dialogue.size, radius=[dp(12)]
            )
            self._border_color = Color(0.96, 0.78, 0.24, 1.0)
            self._border_line = Line(
                rounded_rectangle=[
                    self.box_dialogue.x,
                    self.box_dialogue.y,
                    self.box_dialogue.width,
                    self.box_dialogue.height,
                    dp(12),
                ],
                width=dp(1.6),
            )
        self.box_dialogue.bind(pos=self._sync_box_canvas, size=self._sync_box_canvas)

        # Retrato del personaje (CardArtWidget usando CardArtLoader)
        self.portrait_box = BoxLayout(size_hint=(None, 1), width=dp(72), padding=dp(2))
        with self.portrait_box.canvas.before:
            Color(0.14, 0.19, 0.28, 1.0)
            self._portrait_bg = RoundedRectangle(
                pos=self.portrait_box.pos, size=self.portrait_box.size, radius=[dp(8)]
            )
        self.portrait_box.bind(
            pos=lambda inst, val: setattr(self._portrait_bg, "pos", val),
            size=lambda inst, val: setattr(self._portrait_bg, "size", val),
        )
        self.portrait_art = CardArtWidget(card_id=7, is_detail=False)
        self.portrait_box.add_widget(self.portrait_art)
        self.box_dialogue.add_widget(self.portrait_box)

        # Columna central: Nombre + Texto
        col_texto = BoxLayout(orientation="vertical", spacing=dp(4), size_hint_x=1)
        header_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(22), spacing=dp(6))

        self.lbl_speaker = Label(
            text="[b]Dante[/b]",
            markup=True,
            font_size="14sp",
            color=(1.0, 0.84, 0.30, 1.0),
            halign="left",
            valign="middle",
        )
        self.lbl_speaker.bind(size=self.lbl_speaker.setter("text_size"))

        self.lbl_progress = Label(
            text="",
            markup=True,
            font_size="11sp",
            color=(0.70, 0.78, 0.88, 1.0),
            size_hint_x=None,
            width=dp(48),
            halign="right",
            valign="middle",
        )
        self.lbl_progress.bind(size=self.lbl_progress.setter("text_size"))

        header_row.add_widget(self.lbl_speaker)
        header_row.add_widget(self.lbl_progress)

        self.lbl_text = Label(
            text="",
            markup=True,
            font_size="13sp",
            color=(0.95, 0.97, 1.0, 1.0),
            halign="left",
            valign="top",
        )
        self.lbl_text.bind(size=self.lbl_text.setter("text_size"))

        col_texto.add_widget(header_row)
        col_texto.add_widget(self.lbl_text)
        self.box_dialogue.add_widget(col_texto)

        # Columna derecha: Botón ocultar ("✕") arriba + "Continuar" abajo
        col_btn = BoxLayout(orientation="vertical", size_hint=(None, 1), width=dp(112), spacing=dp(6))
        top_btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(24))
        top_btn_row.add_widget(BoxLayout())
        self.btn_close = Button(
            text="✕",
            font_size="12sp",
            bold=True,
            size_hint=(None, None),
            size=(dp(28), dp(24)),
            background_color=(0.35, 0.22, 0.24, 0.95),
        )
        self.btn_close.bind(on_release=lambda *_: self.clear_all())
        top_btn_row.add_widget(self.btn_close)

        self.btn_continue = Button(
            text="Continuar ▸",
            font_size="12sp",
            bold=True,
            background_color=(0.20, 0.56, 0.86, 1.0),
        )
        self.btn_continue.bind(on_release=lambda *_: self.advance())

        col_btn.add_widget(top_btn_row)
        col_btn.add_widget(self.btn_continue)
        self.box_dialogue.add_widget(col_btn)

        # Estado inicial oculto
        self._set_visible(False)
        self.add_widget(self.box_dialogue)

    def on_touch_down(self, touch):
        if (
            not self._is_visible
            or self.opacity <= 0
            or self.disabled
            or self.box_dialogue.opacity <= 0
            or self.box_dialogue.disabled
        ):
            return False

        if self.box_dialogue.collide_point(*touch.pos):
            super().on_touch_down(touch)
            return True

        return False

    def on_touch_move(self, touch):
        if not self._is_visible or self.opacity <= 0 or self.disabled:
            return False
        if self.box_dialogue.collide_point(*touch.pos):
            return super().on_touch_move(touch)
        return False

    def on_touch_up(self, touch):
        if not self._is_visible or self.opacity <= 0 or self.disabled:
            return False
        if self.box_dialogue.collide_point(*touch.pos):
            return super().on_touch_up(touch)
        return False

    def _sync_box_canvas(self, inst, _val):
        self._bg_rect.pos = inst.pos
        self._bg_rect.size = inst.size
        self._border_line.rounded_rectangle = [inst.x, inst.y, inst.width, inst.height, dp(12)]

    def _set_visible(self, visible: bool):
        self._is_visible = visible
        self.box_dialogue.opacity = 1.0 if visible else 0.0
        self.box_dialogue.disabled = not visible
        if not visible:
            self._clear_highlights()

    @property
    def is_active(self) -> bool:
        return self._is_visible

    def clear_all(self):
        """Limpia la cola y oculta el overlay inmediatamente."""
        self._node_queue.clear()
        self._current_node = None
        self._current_lines = []
        self._line_index = 0
        self._set_visible(False)

    def enqueue_steps(self, nodes: list[dict], on_step_closed=None):
        """Agrega uno o más pasos de diálogo a la cola y comienza si estaba inactivo."""
        if on_step_closed is not None:
            self._on_step_closed = on_step_closed
        if not nodes:
            return
        self._node_queue.extend(nodes)
        if not self._is_visible:
            self._show_next_node()

    def enqueue_step(self, node: dict, on_step_closed=None):
        if node:
            self.enqueue_steps([node], on_step_closed=on_step_closed)

    def _show_next_node(self):
        if not self._node_queue:
            self._current_node = None
            self._current_lines = []
            self._line_index = 0
            self._set_visible(False)
            return

        self._current_node = self._node_queue.pop(0)
        lines = self._current_node.get("lines")
        if not lines:
            single = self._current_node.get("text", "")
            lines = [single] if single else []
        self._current_lines = [str(line) for line in lines if str(line).strip()]
        if not self._current_lines:
            self._show_next_node()
            return

        self._line_index = 0
        self._render_current_line()
        self._set_visible(True)

    def _render_current_line(self):
        if not self._current_node or not self._current_lines:
            return

        speaker = self._current_node.get("speaker", "Dante")
        card_id = self._current_node.get("speaker_card_id", 7)
        self.lbl_speaker.text = f"[b]{speaker}[/b]"

        # Retrato con fallback seguro vía CardArtLoader
        art_path = CardArtLoader.get_card_art_path(card_id)
        if not art_path:
            art_path = CardArtLoader.get_card_art_path(7)
        if art_path:
            self.portrait_art.set_card_id(card_id)
            self.portrait_box.opacity = 1.0
        else:
            self.portrait_box.opacity = 0.0

        total = len(self._current_lines)
        idx = self._line_index
        self.lbl_text.text = self._current_lines[idx]
        self.lbl_progress.text = f"{idx + 1}/{total}"
        self.btn_continue.text = "Entendido ✓" if (idx == total - 1 and not self._node_queue) else "Continuar ▸"

        self._apply_anchor_and_highlights()

    def _apply_anchor_and_highlights(self):
        highlights = self._current_node.get("highlight") or []
        if isinstance(highlights, str):
            highlights = [highlights]

        anchor = self._current_node.get("anchor")
        if not anchor:
            # Si vamos a resaltar zona inferior ("hand" / "deploy_zone") anclamos arriba para no taparla
            if any(h in ("hand", "deploy_zone") for h in highlights):
                anchor = "top"
            else:
                anchor = self.default_anchor

        if anchor == "top":
            self.box_dialogue.pos_hint = {"center_x": 0.5, "top": self.top_hint}
            self.box_dialogue.y = self.box_dialogue.y
        else:
            if self.bottom_offset and self.bottom_offset > 0:
                self.box_dialogue.pos_hint = {"center_x": 0.5}
                self.box_dialogue.y = self.bottom_offset
            else:
                self.box_dialogue.pos_hint = {"center_x": 0.5, "y": 0.02}

        self._clear_highlights()
        if highlights and self.highlight_resolver:
            # Diferir un frame para garantizar que pos/size de Kivy estén actualizados
            Clock.schedule_once(lambda _dt: self._draw_highlights(highlights), 0)

    def _clear_highlights(self):
        if self._pulse_anim:
            self._pulse_anim.cancel_all(self)
            self._pulse_anim = None
        for w in self._highlight_widgets:
            if w.parent is self:
                self.remove_widget(w)
        self._highlight_widgets.clear()

    def _draw_highlights(self, highlight_keys: list[str]):
        self._clear_highlights()
        if not self._is_visible or not self.highlight_resolver:
            return

        rects = []
        for key in highlight_keys:
            resolved = self.highlight_resolver(key)
            if not resolved:
                continue
            items = resolved if isinstance(resolved, (list, tuple)) and resolved and not isinstance(resolved[0], (int, float)) else [resolved]
            for item in items:
                if item is None:
                    continue
                if isinstance(item, (tuple, list)) and len(item) == 4:
                    rects.append(tuple(float(v) for v in item))
                elif hasattr(item, "to_window") and hasattr(item, "size"):
                    wx, wy = item.to_window(item.x, item.y)
                    lx, ly = self.to_widget(wx, wy)
                    rects.append((lx, ly, item.width, item.height))

        for (rx, ry, rw, rh) in rects:
            if rw <= 0 or rh <= 0:
                continue
            marker = FloatLayout(size_hint=(None, None), pos=(rx - 3, ry - 3), size=(rw + 6, rh + 6))
            with marker.canvas.before:
                c_fill = Color(1.0, 0.85, 0.25, 0.14)
                RoundedRectangle(pos=marker.pos, size=marker.size, radius=[10])
                Color(1.0, 0.84, 0.20, 0.95)
                Line(rounded_rectangle=[marker.x, marker.y, marker.width, marker.height, 10], width=2.4)
            anim = (
                Animation(opacity=0.45, duration=0.55) + Animation(opacity=1.0, duration=0.55)
            )
            anim.repeat = True
            anim.start(marker)
            self.add_widget(marker, index=len(self.children))
            self._highlight_widgets.append(marker)

    def advance(self):
        """Avanza a la siguiente línea de texto o cierra el nodo actual."""
        if not self._is_visible:
            return

        self._line_index += 1
        if self._line_index < len(self._current_lines):
            self._render_current_line()
            return

        closed_node = self._current_node
        closed_id = closed_node.get("step_id") if closed_node else None
        self._current_node = None
        self._current_lines = []
        self._line_index = 0

        if self._on_step_closed and closed_id:
            self._on_step_closed(closed_id, closed_node)

        if self._node_queue:
            self._show_next_node()
        else:
            self._set_visible(False)
