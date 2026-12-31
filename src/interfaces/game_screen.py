from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp, sp
from src.interfaces.widgets.card_widget import CardWidget, CardBackWidget

from src.domain import unit
from src.domain.action import Action, ActionType
from src.domain.audio_manager import AudioManager
from src.domain.card_styles import apply_card_background, apply_card_theme, get_rarity_markup
from src.domain.game_state import GameState
from src.domain.player import Player
from src.infrastructure.loaders.card_loader import CardLoader
from src.interfaces.widgets.card_art_widget import CardArtWidget


def _extraer_card_id(obj):
    raw_id = getattr(obj, 'id', getattr(obj, 'card_id', None))
    if raw_id is None:
        return None
    try:
        return int(raw_id)
    except (TypeError, ValueError):
        return raw_id


# =========================================================
# BOTÓN TÁCTIL CON DETECCIÓN DE MANTENER PRESIONADO (MOBILE)
# =========================================================


class BotonLargo(Button):
    class _OverlayPasivo(BoxLayout):
        def on_touch_down(self, touch):
            return False

        def on_touch_move(self, touch):
            return False

        def on_touch_up(self, touch):
            return False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._timer_largo = None
        self.fue_presion_larga = False
        self.callback_largo = None

        # Contenedor horizontal interno para unidades en el tablero (solo visible si hay unidad)
        self._box_unidad = self._OverlayPasivo(
            orientation='horizontal',
            padding=[dp(4), dp(3), dp(4), dp(3)],
            spacing=dp(5),
            opacity=0.0,
        )

        self._art_slot = BoxLayout(size_hint=(None, 1), width=dp(44))
        self._art_widget = None

        self._lbl_unidad = Label(
            text="",
            markup=True,
            font_size='11sp',
            halign='left',
            valign='middle',
            shorten=False,
        )
        self._lbl_unidad.bind(size=self._lbl_unidad.setter('text_size'))

        self._box_unidad.add_widget(self._art_slot)
        self._box_unidad.add_widget(self._lbl_unidad)
        super().add_widget(self._box_unidad)

        self.bind(pos=self._sync_overlay_geom, size=self._sync_overlay_geom)

    def _sync_overlay_geom(self, *_args):
        self._box_unidad.pos = self.pos
        self._box_unidad.size = self.size
        arte_w = max(dp(32), min(dp(64), self.width * 0.34))
        self._art_slot.width = arte_w

    def set_unidad_visual(self, unidad_obj=None, texto_stats="", card_id=None, border_rgba=None):
        """Alterna entre celda vacía/foco y vista horizontal compacta con arte."""
        if unidad_obj is None:
            self._box_unidad.opacity = 0.0
            self._art_slot.clear_widgets()
            self._art_widget = None
            self._lbl_unidad.text = ""
            return

        self.text = ""
        self._box_unidad.opacity = 1.0
        self._lbl_unidad.text = texto_stats

        actual_cid = getattr(self._art_widget, 'card_id', None) if self._art_widget else None
        if card_id is not None and actual_cid != card_id:
            self._art_slot.clear_widgets()
            try:
                art = CardArtWidget(
                    card_id=card_id,
                    is_detail=False,
                    size_hint=(1, 1),
                )
                self._art_slot.add_widget(art)
                self._art_widget = art
            except Exception:
                self._art_slot.clear_widgets()
                self._art_widget = None
                self._art_slot.add_widget(
                    Label(text=f"#{card_id}", font_size='10sp', color=(0.8, 0.85, 0.95, 1))
                )
        elif card_id is None:
            self._art_slot.clear_widgets()
            self._art_widget = None

        if border_rgba and self._art_widget is not None:
            apply_card_background(
                self._art_widget,
                bg_color=(0.08, 0.10, 0.15, 0.95),
                border_color=border_rgba,
                border_width=1.5,
                radius=4,
            )

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.fue_presion_larga = False
            self._timer_largo = Clock.schedule_once(self._ejecutar_presion_larga, 0.4)
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self._timer_largo:
            Clock.unschedule(self._timer_largo)
            self._timer_largo = None
        if self.fue_presion_larga:
            return True
        return super().on_touch_up(touch)

    def _ejecutar_presion_larga(self, dt):
        self.fue_presion_larga = True
        if self.callback_largo:
            self.callback_largo(self)


# =========================================================
# BOTÓN DE CARTA EN MANO CON CardWidget COMPACTO Y ZOOM
# =========================================================
class BotonCartaMano(ButtonBehavior, BoxLayout):
    DRAG_CANCEL_THRESHOLD = dp(12)

    def __init__(self, **kwargs):
        kwargs.setdefault('orientation', 'vertical')
        kwargs.setdefault('padding', [2, 2, 2, 2])
        kwargs.setdefault('spacing', 2)
        super().__init__(**kwargs)
        self._timer_largo = None
        self._touch_start_pos = None
        self._active_touch_uid = None
        self.fue_presion_larga = False
        self.zoom_activo = False
        self.callback_largo = None
        self.callback_zoom_cerrar = None
        self.indice_mano = 0
        self.card_widget = None

    def _cancelar_timer(self):
        if self._timer_largo:
            Clock.unschedule(self._timer_largo)
            self._timer_largo = None

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self._cancelar_timer()
            self.fue_presion_larga = False
            self.zoom_activo = False
            self._touch_start_pos = touch.pos
            self._active_touch_uid = touch.uid
            if getattr(touch, 'button', None) == 'right':
                self._ejecutar_presion_larga(0)
                return True
            self._timer_largo = Clock.schedule_once(self._ejecutar_presion_larga, 0.4)
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.uid == self._active_touch_uid and self._touch_start_pos and self._timer_largo:
            dx = touch.pos[0] - self._touch_start_pos[0]
            dy = touch.pos[1] - self._touch_start_pos[1]
            if (dx * dx + dy * dy) ** 0.5 > self.DRAG_CANCEL_THRESHOLD:
                self._cancelar_timer()
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.uid == self._active_touch_uid:
            self._cancelar_timer()
            self._active_touch_uid = None
            self._touch_start_pos = None
            if self.zoom_activo or self.fue_presion_larga:
                self.zoom_activo = False
                self.fue_presion_larga = False
                if self.callback_zoom_cerrar:
                    self.callback_zoom_cerrar()
                return True
        return super().on_touch_up(touch)

    def _ejecutar_presion_larga(self, _dt):
        self._timer_largo = None
        self.fue_presion_larga = True
        self.zoom_activo = True
        if self.callback_largo:
            self.callback_largo(self)


# =========================================================
# CAPA MODAL FLOTANTE DE INSPECCIÓN DURANTE EL COMBATE
# =========================================================
class ModalDetalleCartaJuego(ModalView):
    def __init__(self, objeto_carta_o_unidad, game_state=None, es_unidad_tablero=False, **kwargs):
        super().__init__(size_hint=(0.68, 0.86), auto_dismiss=True, background_color=(0, 0, 0, 0.65), **kwargs)

        obj = objeto_carta_o_unidad
        contenedor = BoxLayout(orientation='vertical', padding=10, spacing=8)

        is_unit = hasattr(obj, 'attack') or getattr(obj, 'card_type', '') == 'unit'
        rareza = getattr(obj, 'rarity', getattr(obj, 'rareza', 'Común'))
        coste = getattr(obj, 'cost', getattr(obj, 'coste', 0))
        cid = _extraer_card_id(obj)

        if is_unit:
            if es_unidad_tablero and game_state:
                stats_eff = game_state.get_effective_stats(obj)
                atk = stats_eff["attack"]
                spd = stats_eff["speed"]
                rng = stats_eff["range_atk"]
                hp_val = getattr(obj, 'health', getattr(obj, 'max_health', 0))
            else:
                atk = getattr(obj, 'attack', 0)
                spd = getattr(obj, 'speed', 0)
                rng = getattr(obj, 'range_atk', 1)
                hp_val = getattr(obj, 'max_health', getattr(obj, 'health', 0))
        else:
            atk = spd = rng = hp_val = 0

        grupos_raw = getattr(obj, 'groups', getattr(obj, 'grupos', ''))
        tags_str = ", ".join(grupos_raw) if isinstance(grupos_raw, (list, tuple)) else str(grupos_raw or '')
        desc = getattr(obj, 'description', getattr(obj, 'descripcion', 'Sin efecto especial.'))

        try:
            card_full = CardWidget(
                card_id=cid if cid is not None else '',
                name=getattr(obj, 'name', ''),
                cost=coste,
                rarity=rareza,
                card_type=getattr(obj, 'card_type', 'unit' if is_unit else 'spell'),
                hp=hp_val,
                atk=atk,
                spd=spd,
                rng=rng,
                groups=tags_str,
                ability=desc,
                mode="full",
            )
            contenedor.add_widget(card_full)
        except Exception:
            # Fallback compacto si CardWidget completo no admite algún campo
            scroll = ScrollView(size_hint_y=0.88)
            lbl = Label(
                text=f"[b]{getattr(obj, 'name', 'Carta')}[/b]\n{desc}",
                markup=True,
                size_hint_y=None,
            )
            lbl.bind(texture_size=lambda inst, val: setattr(inst, 'height', val[1]))
            scroll.add_widget(lbl)
            contenedor.add_widget(scroll)

        if es_unidad_tablero and getattr(obj, 'immobile_turns', 0) > 0:
            contenedor.add_widget(
                Label(
                    text=f"[color=00e5ff][b]🧊 Inmovilizado por {obj.immobile_turns} turno(s)[/b][/color]",
                    markup=True,
                    size_hint_y=None,
                    height=dp(26),
                    font_size='13sp',
                )
            )

        btn_close = Button(
            text="CERRAR",
            size_hint_y=None,
            height=dp(40),
            background_color=(0.8, 0.2, 0.2, 1),
        )
        btn_close.bind(on_release=self.dismiss)
        contenedor.add_widget(btn_close)

        self.add_widget(contenedor)


# =========================================================
# PANTALLA PRINCIPAL DE COMBATE
# =========================================================
class PantallaJuego(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        layout_tablero_global = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.unidad_seleccionada_coords = None
        self._combat_log = []

        # --- 1. BARRA SUPERIOR (Datos de la partida y Turno) ---
        barra_info = BoxLayout(orientation='horizontal', size_hint_y=0.14, spacing=dp(4))

        self.lbl_j1 = Label(text="J1 (Tú): 80 HP\nEnergía: 1/1", halign='left', valign='middle', markup=True, font_size='12sp', size_hint_x=0.15)
        self.lbl_j1.bind(size=self.lbl_j1.setter('text_size'))
        self.lbl_turno = Label(text="[b]TURNO 1[/b]", halign='center', valign='middle', markup=True, font_size='14sp', size_hint_x=0.18)
        self.lbl_turno.bind(size=self.lbl_turno.setter('text_size'))
        self.lbl_j2 = Label(text="J2 (Rival): 80 HP\nEnergía: 1/1", halign='right', valign='middle', markup=True, font_size='12sp', size_hint_x=0.15)
        self.lbl_j2.bind(size=self.lbl_j2.setter('text_size'))

        btn_rendirse = Button(text="Rendirse", size_hint_x=0.09, font_size='11sp', halign='center', valign='middle', background_color=(0.5, 0.2, 0.2, 1))
        btn_rendirse.bind(size=btn_rendirse.setter('text_size'))
        btn_rendirse.bind(on_release=lambda x: self.volver_al_menu())

        self.btn_pasar_turno = Button(text="Pasar\nTurno", size_hint_x=0.09, font_size='11sp', halign='center', valign='middle', background_color=(0.8, 0.6, 0.1, 1))
        self.btn_pasar_turno.bind(size=self.btn_pasar_turno.setter('text_size'))
        self.btn_pasar_turno.bind(on_release=self.pasar_turno)

        self.btn_atacar_base = Button(text="Atacar\nBase", size_hint_x=0.09, font_size='11sp', halign='center', valign='middle', background_color=(0.8, 0.2, 0.2, 1))
        self.btn_atacar_base.bind(size=self.btn_atacar_base.setter('text_size'))
        self.btn_atacar_base.bind(on_release=self.atacar_base)

        btn_cancelar = Button(text="Cancelar\nAcción", size_hint_x=0.09, font_size='11sp', halign='center', valign='middle', background_color=(0.5, 0.5, 0.5, 1))
        btn_cancelar.bind(size=btn_cancelar.setter('text_size'))
        btn_cancelar.bind(on_release=self.cancelar_accion)

        btn_log = Button(text="Log", size_hint_x=0.06, font_size='11sp', halign='center', valign='middle', background_color=(0.22, 0.42, 0.62, 1))
        btn_log.bind(size=btn_log.setter('text_size'))
        btn_log.bind(on_release=self.abrir_historial_combate)

        btn_habilidad = Button(text="Usar\nHabilidad", size_hint_x=0.10, font_size='11sp', halign='center', valign='middle', background_color=(0.6, 0.2, 0.8, 1))
        btn_habilidad.bind(size=btn_habilidad.setter('text_size'))
        btn_habilidad.bind(on_release=self.activar_habilidad_unidad)
        self.btn_habilidad = btn_habilidad

        barra_info.add_widget(self.lbl_j1)
        barra_info.add_widget(btn_rendirse)
        barra_info.add_widget(btn_habilidad)
        barra_info.add_widget(btn_log)
        barra_info.add_widget(self.lbl_turno)
        barra_info.add_widget(self.btn_atacar_base)
        barra_info.add_widget(self.btn_pasar_turno)
        barra_info.add_widget(btn_cancelar)
        barra_info.add_widget(self.lbl_j2)

        layout_tablero_global.add_widget(barra_info)

        # --- 1.5. BARRA DE ENTORNO/EDIFICIO ---
        self.lbl_entorno = Label(
            text="[color=888888][b]Entorno Activo:[/b] Ninguno[/color]",
            markup=True,
            halign='center',
            size_hint_y=0.06,
            font_size='14sp',
        )
        layout_tablero_global.add_widget(self.lbl_entorno)

        # --- 2. CUADRÍCULA DE JUEGO (6x5) ---
        grilla_tablero = GridLayout(cols=6, rows=5, spacing=4, size_hint_y=0.55)
        self.celdas_graficas = {}

        for y in range(5):
            for x in range(6):
                btn_celda = BotonLargo(text=".", font_size='14sp', markup=True)
                btn_celda.coordenadas = (x, y)
                btn_celda.bind(on_release=self.celda_clickeada)
                btn_celda.callback_largo = self.inspeccionar_celda_tablero

                grilla_tablero.add_widget(btn_celda)
                self.celdas_graficas[(x, y)] = btn_celda

        layout_tablero_global.add_widget(grilla_tablero)

        # --- 3. ZONA INFERIOR (Mano) ---
        self.layout_mano = BoxLayout(orientation='horizontal', size_hint_y=0.24, spacing=5)
        self.layout_mano.add_widget(Label(text="[Zona de Mano - Esperando Cartas]", markup=True))

        layout_tablero_global.add_widget(self.layout_mano)
        self.add_widget(layout_tablero_global)

        # --- 4. CAPA OVERLAY DE ANIMACIONES Y AVISOS FLOTANTES (No bloquea clics) ---
        self.capa_efectos = FloatLayout()
        self.add_widget(self.capa_efectos)

        self.banner_aviso = Label(
            text="",
            markup=True,
            font_size='18sp',
            bold=True,
            size_hint=(None, None),
            size=(440, 46),
            pos_hint={'center_x': 0.5, 'top': 0.84},
            opacity=0.0,
            halign='center',
            valign='middle',
        )
        self.banner_aviso.bind(size=self.banner_aviso.setter('text_size'))
        with self.banner_aviso.canvas.before:
            self._banner_color = Color(0.08, 0.11, 0.18, 0.92)
            self._banner_bg = RoundedRectangle(
                pos=self.banner_aviso.pos, size=self.banner_aviso.size, radius=[12]
            )
        self.banner_aviso.bind(
            pos=lambda inst, val: setattr(self._banner_bg, 'pos', val),
            size=lambda inst, val: setattr(self._banner_bg, 'size', val),
        )
        self.capa_efectos.add_widget(self.banner_aviso)

        # --- 5. CAPA OVERLAY DE DIÁLOGOS DE TUTORIAL (No bloqueante) ---
        from src.interfaces.widgets.dialogue_overlay import DialogueOverlay
        self.tutorial_overlay = DialogueOverlay(
            position="top",
            top_hint=0.84,
            highlight_resolver=self._resolver_highlight_tutorial,
        )
        self.add_widget(self.tutorial_overlay)

        self.game_state = None
        self.ai_controller = None
        self.carta_seleccionada_index = None
        self.tutorial_director = None
        self._finalizando_partida = False
        self._pendiente_fin_tutorial = None
        self._zoom_modal = None

    # =========================================================================
    # MOTOR DE ANIMACIONES LEVES (FEEDBACK VISUAL SIN BLOQUEAR INPUT)
    # =========================================================================
    def _capturar_estado_visual(self) -> dict:
        if not self.game_state:
            return {}

        unidades = {}
        for (cx, cy), u in self.game_state.board.grid.items():
            unidades[id(u)] = {
                "pos": (cx, cy),
                "health": getattr(u, "health", 0),
                "max_health": getattr(u, "max_health", 0),
                "name": getattr(u, "name", "Unidad"),
                "owner_id": getattr(u, "owner_id", 0),
            }

        p1 = self.game_state.players[0]
        p2 = self.game_state.players[1]
        env = getattr(self.game_state, "active_environment", None)
        env_name = getattr(getattr(env, "card", None), "name", None)

        return {
            "unidades": unidades,
            "p1_hp": getattr(p1, "health", 80),
            "p2_hp": getattr(p2, "health", 80),
            "current_player_id": self.game_state.current_player_id,
            "env_name": env_name,
        }

    def mostrar_banner_flotante(self, texto: str, color_fondo=(0.08, 0.12, 0.20, 0.92), duracion=1.25):
        Animation.cancel_all(self.banner_aviso, 'opacity', 'pos_hint')
        self._banner_color.rgba = color_fondo
        self.banner_aviso.text = texto
        self.banner_aviso.opacity = 0.0
        self.banner_aviso.pos_hint = {'center_x': 0.5, 'top': 0.86}

        anim_in = Animation(opacity=1.0, pos_hint={'center_x': 0.5, 'top': 0.835}, duration=0.18, t='out_quad')
        anim_hold = Animation(opacity=1.0, duration=max(0.3, duracion - 0.45))
        anim_out = Animation(opacity=0.0, pos_hint={'center_x': 0.5, 'top': 0.82}, duration=0.27, t='in_quad')
        (anim_in + anim_hold + anim_out).start(self.banner_aviso)

    def _texto_flotante_en_widget(self, widget, texto: str, offset_y=0):
        if not widget or not self.capa_efectos:
            return

        win_x, win_y = widget.to_window(*widget.center)
        local_x, local_y = self.capa_efectos.to_widget(win_x, win_y)

        lbl = Label(
            text=texto,
            markup=True,
            font_size='16sp',
            bold=True,
            size_hint=(None, None),
            size=(190, 34),
            center=(local_x, local_y + offset_y),
            opacity=1.0,
        )
        self.capa_efectos.add_widget(lbl)

        anim = Animation(center_y=local_y + offset_y + 38, opacity=0.0, duration=0.95, t='out_quad')
        anim.bind(on_complete=lambda *_: self.capa_efectos.remove_widget(lbl))
        anim.start(lbl)

    def _animar_pulso_celda(self, coords, color_destello, duracion=0.48):
        btn = self.celdas_graficas.get(coords)
        if not btn:
            return

        color_final = [float(c) for c in btn.background_color]
        Animation.cancel_all(btn, 'background_color', 'font_size')
        btn.background_color = color_destello
        btn.font_size = sp(16)

        anim = Animation(
            background_color=color_final,
            font_size=sp(14),
            duration=duracion,
            t='out_quad',
        )
        anim.start(btn)

    def _animar_sacudida_widget(self, widget, intensidad=7):
        if not widget:
            return
        Animation.cancel_all(widget, 'x')
        x_orig = widget.x
        anim = (
            Animation(x=x_orig - intensidad, duration=0.045)
            + Animation(x=x_orig + intensidad, duration=0.045)
            + Animation(x=x_orig - (intensidad * 0.5), duration=0.04)
            + Animation(x=x_orig, duration=0.04)
        )
        anim.start(widget)

    def _animar_cambio_turno(self):
        if not self.game_state:
            return

        jugador = self.game_state.get_current_player()
        turno = getattr(self.game_state, 'turn', getattr(self.game_state, 'turn_number', 1))
        es_mio = self.is_my_turn()

        if es_mio:
            texto = f"[color=76ff03]⚔️ TU TURNO[/color]  [size=14sp](Turno {turno})[/size]"
            color_bg = (0.08, 0.22, 0.14, 0.94)
        else:
            texto = f"[color=ffd54f]⏳ TURNO DE {jugador.name.upper()}[/color]  [size=14sp](Turno {turno})[/size]"
            color_bg = (0.24, 0.14, 0.10, 0.94)

        self.mostrar_banner_flotante(texto, color_fondo=color_bg, duracion=1.35)

        Animation.cancel_all(self.lbl_turno, 'font_size')
        self.lbl_turno.font_size = sp(21)
        Animation(font_size=sp(18), duration=0.35, t='out_quad').start(self.lbl_turno)

        lbl_activo = self.lbl_j1 if self.game_state.current_player_id == 0 else self.lbl_j2
        self._animar_sacudida_widget(lbl_activo, intensidad=4)

    def _reproducir_animaciones_diff(self, snap_antes: dict, accion: Action, carta_jugada=None):
        if not snap_antes or not self.game_state:
            return

        if self.game_state.current_player_id != snap_antes.get("current_player_id"):
            self._animar_cambio_turno()

        unidades_prev = snap_antes.get("unidades", {})
        unidades_actuales = {id(u): ((cx, cy), u) for (cx, cy), u in self.game_state.board.grid.items()}

        for uid, (pos_nueva, u_obj) in unidades_actuales.items():
            if uid not in unidades_prev:
                self._animar_pulso_celda(pos_nueva, (0.20, 0.95, 0.65, 1.0), duracion=0.55)
                btn_dest = self.celdas_graficas.get(pos_nueva)
                self._texto_flotante_en_widget(
                    btn_dest, f"[color=69f0ae]✨ {getattr(u_obj, 'name', 'Unidad')}[/color]", offset_y=12
                )

        for uid, prev_info in unidades_prev.items():
            if uid in unidades_actuales:
                pos_nueva, u_obj = unidades_actuales[uid]
                pos_vieja = prev_info["pos"]

                if pos_nueva != pos_vieja:
                    self._animar_pulso_celda(pos_vieja, (0.18, 0.35, 0.60, 0.85), duracion=0.40)
                    self._animar_pulso_celda(pos_nueva, (0.30, 0.78, 1.00, 1.0), duracion=0.50)
                    self._texto_flotante_en_widget(
                        self.celdas_graficas.get(pos_nueva), "[color=80d8ff]➔ Movido[/color]", offset_y=14
                    )

                hp_ahora = getattr(u_obj, "health", 0)
                delta_hp = hp_ahora - prev_info["health"]
                btn_celda = self.celdas_graficas.get(pos_nueva)

                if delta_hp < 0:
                    self._animar_pulso_celda(pos_nueva, (1.0, 0.22, 0.22, 1.0), duracion=0.50)
                    self._animar_sacudida_widget(btn_celda, intensidad=7)
                    self._texto_flotante_en_widget(
                        btn_celda, f"[color=ff5252]{delta_hp} HP[/color]", offset_y=6
                    )
                elif delta_hp > 0:
                    self._animar_pulso_celda(pos_nueva, (0.22, 0.95, 0.45, 1.0), duracion=0.50)
                    self._texto_flotante_en_widget(
                        btn_celda, f"[color=69f0ae]+{delta_hp} HP[/color]", offset_y=6
                    )
            else:
                pos_caida = prev_info["pos"]
                self._animar_pulso_celda(pos_caida, (0.95, 0.15, 0.15, 1.0), duracion=0.55)
                self._texto_flotante_en_widget(
                    self.celdas_graficas.get(pos_caida), "[color=ff5252]💥 ¡Derrotado![/color]", offset_y=8
                )

        p1_hp_ahora = getattr(self.game_state.players[0], "health", 80)
        p2_hp_ahora = getattr(self.game_state.players[1], "health", 80)

        diff_p1 = p1_hp_ahora - snap_antes.get("p1_hp", p1_hp_ahora)
        if diff_p1 != 0:
            self._animar_sacudida_widget(self.lbl_j1, intensidad=8)
            color_p1 = "ff5252" if diff_p1 < 0 else "69f0ae"
            signo = "" if diff_p1 < 0 else "+"
            self._texto_flotante_en_widget(
                self.lbl_j1, f"[color={color_p1}]{signo}{diff_p1} HP Base[/color]", offset_y=-10
            )

        diff_p2 = p2_hp_ahora - snap_antes.get("p2_hp", p2_hp_ahora)
        if diff_p2 != 0:
            self._animar_sacudida_widget(self.lbl_j2, intensidad=8)
            color_p2 = "ff5252" if diff_p2 < 0 else "69f0ae"
            signo = "" if diff_p2 < 0 else "+"
            self._texto_flotante_en_widget(
                self.lbl_j2, f"[color={color_p2}]{signo}{diff_p2} HP Base[/color]", offset_y=-10
            )

        if accion.type == ActionType.PLAY_SPELL:
            target = accion.payload.get("target")
            if isinstance(target, tuple):
                self._animar_pulso_celda(target, (0.76, 0.32, 0.98, 1.0), duracion=0.55)
            nombre_truco = getattr(carta_jugada, "name", "Carta Truco")
            self.mostrar_banner_flotante(
                f"[color=e040fb]⚡ TRUCO:[/color] [b]{nombre_truco}[/b]",
                color_fondo=(0.20, 0.08, 0.28, 0.92),
                duracion=1.10,
            )

        env = getattr(self.game_state, "active_environment", None)
        env_actual = getattr(getattr(env, "card", None), "name", None)
        if env_actual and env_actual != snap_antes.get("env_name"):
            self.mostrar_banner_flotante(
                f"[color=ffca28]🏟️ ENTORNO ACTIVO:[/color] [b]{env_actual}[/b]",
                color_fondo=(0.24, 0.18, 0.06, 0.92),
                duracion=1.25,
            )
            self._animar_sacudida_widget(self.lbl_entorno, intensidad=4)

        if accion.type in (ActionType.ACTIVATE_ABILITY, ActionType.RESOLVE_ABILITY):
            coord_hab = accion.payload.get("target") or accion.payload.get("from")
            if isinstance(coord_hab, tuple):
                self._animar_pulso_celda(coord_hab, (0.68, 0.28, 0.92, 1.0), duracion=0.50)
                self._texto_flotante_en_widget(
                    self.celdas_graficas.get(coord_hab), "[color=ea80fc]✦ Habilidad[/color]", offset_y=12
                )

        self._emitir_eventos_tutorial_diff(snap_antes, accion, carta_jugada)

    # =========================================================================
    # LÓGICA DE TURNO, RED Y EVENTOS DE TABLERO
    # =========================================================================
    def is_my_turn(self) -> bool:
        if not self.game_state:
            return False
        if not getattr(self.manager, 'is_online_game', False):
            jugador_actual = self.game_state.get_current_player()
            return not getattr(jugador_actual, 'is_ai', False)
        role = getattr(self.manager, 'online_role', None)
        return self.game_state.current_player_id == role

    def aplicar_accion_y_notificar(self, accion, carta_jugada=None):
        snap_antes = self._capturar_estado_visual()
        exito = self.game_state.apply_action(accion)
        if exito:
            self._registrar_evento_log(accion, carta_jugada)
            if getattr(self.manager, 'is_online_game', False):
                payload = accion.payload.copy()
                self.manager.online_controller.send_action(accion.type.name, payload)
            self._ultimo_snap_anim = (snap_antes, accion, carta_jugada)
        else:
            self._ultimo_snap_anim = None
        return exito

    def _registrar_evento_log(self, accion, carta_jugada=None):
        if not hasattr(self, '_combat_log'):
            self._combat_log = []
        turno = getattr(self.game_state, 'turn', getattr(self.game_state, 'turn_number', 1)) if self.game_state else 1
        jugador_lbl = f"J{int(accion.player_id) + 1}"
        t_name = accion.type.name
        p = accion.payload or {}
        nombre_c = getattr(carta_jugada, 'name', 'Carta') if carta_jugada is not None else 'Carta'

        if t_name == "PLAY_CARD":
            msg = f"T{turno} · {jugador_lbl} jugó [b]{nombre_c}[/b] en {p.get('to')}"
        elif t_name == "PLAY_SPELL":
            msg = f"T{turno} · {jugador_lbl} lanzó [b]{nombre_c}[/b] → {p.get('target')}"
        elif t_name == "ATTACK":
            msg = f"T{turno} · {jugador_lbl} atacó {p.get('from')} → {p.get('target')}"
        elif t_name == "ATTACK_BASE":
            msg = f"T{turno} · {jugador_lbl} atacó la Base desde {p.get('from')}"
        elif t_name == "MOVE":
            msg = f"T{turno} · {jugador_lbl} movió {p.get('from')} → {p.get('to')}"
        elif t_name == "ACTIVATE_ABILITY":
            msg = f"T{turno} · {jugador_lbl} activó habilidad en {p.get('from')}"
        elif t_name == "END_TURN":
            msg = f"T{turno} · {jugador_lbl} pasó turno"
        else:
            msg = f"T{turno} · {jugador_lbl} {t_name}"

        self._combat_log.append(msg)
        if len(self._combat_log) > 40:
            self._combat_log = self._combat_log[-40:]

    def abrir_historial_combate(self, *_args):
        modal = ModalView(size_hint=(0.72, 0.72), auto_dismiss=True)
        cont = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))
        apply_card_background(cont, bg_color=(0.08, 0.10, 0.15, 0.96), border_color=(0.35, 0.55, 0.85, 1), border_width=1.5, radius=8)

        cont.add_widget(Label(text="[b]HISTORIAL DE COMBATE[/b]", markup=True, size_hint_y=None, height=dp(28), font_size='16sp'))

        scroll = ScrollView(size_hint=(1, 1))
        log_text = "\n".join(self._combat_log) if getattr(self, '_combat_log', None) else "[color=888888]Aún no hay acciones registradas.[/color]"
        lbl_log = Label(text=log_text, markup=True, halign='left', valign='top', size_hint_y=None, font_size='13sp')
        lbl_log.bind(width=lambda inst, w: setattr(inst, 'text_size', (w - dp(8), None)))
        lbl_log.bind(texture_size=lambda inst, val: setattr(inst, 'height', val[1] + dp(8)))
        scroll.add_widget(lbl_log)
        cont.add_widget(scroll)

        fila_botones = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(8))
        btn_exportar = Button(text="EXPORTAR LOG (.txt)", size_hint_x=0.5, background_color=(0.22, 0.45, 0.68, 1))
        btn_exportar.bind(on_release=lambda *_: self.exportar_historial_combate())
        btn_cerrar = Button(text="CERRAR", size_hint_x=0.5, background_color=(0.75, 0.22, 0.22, 1))
        btn_cerrar.bind(on_release=modal.dismiss)
        fila_botones.add_widget(btn_exportar)
        fila_botones.add_widget(btn_cerrar)
        cont.add_widget(fila_botones)
        modal.add_widget(cont)
        modal.open()

    def exportar_historial_combate(self):
        import os
        import re
        from datetime import datetime

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        logs_dir = os.path.join(base_dir, "logs")
        os.makedirs(logs_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(logs_dir, f"combat_log_{ts}.txt")

        lineas_limpias = [re.sub(r"\[/?[^\]]+\]", "", str(line)) for line in (getattr(self, "_combat_log", None) or [])]
        turno = getattr(self.game_state, "turn", getattr(self.game_state, "turn_number", 1)) if self.game_state else 0
        p1_hp = self.game_state.players[0].health if self.game_state else "?"
        p2_hp = self.game_state.players[1].health if self.game_state else "?"

        header = [
            "=== ChacalitosTCG - Exportación de Log de Combate ===",
            "Versión cliente: 0.2.0-beta",
            f"Fecha: {datetime.now().isoformat(timespec='seconds')}",
            f"Turno: {turno} | Vida J1: {p1_hp} | Vida J2: {p2_hp}",
            "",
        ]
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write("\n".join(header + (lineas_limpias or ["(Sin acciones registradas)"])))
            print(f">> [LOG] Exportado en: {out_path}")
            self.mostrar_banner_flotante(
                f"[color=69f0ae]✓ Log guardado en logs/combat_log_{ts}.txt[/color]",
                color_fondo=(0.06, 0.24, 0.14, 0.95),
                duracion=3.0,
            )
        except Exception as e:
            print(f">> [!] Error al exportar log: {e}")
            self.mostrar_banner_flotante(
                f"[color=ff8a80]⚠️ No se pudo guardar el log: {e}[/color]",
                color_fondo=(0.30, 0.08, 0.08, 0.95),
                duracion=3.0,
            )

    def _completar_ciclo_visual(self):
        self.actualizar_interfaz_completa()
        pendiente = getattr(self, "_ultimo_snap_anim", None)
        if pendiente:
            snap_antes, accion, carta_jugada = pendiente
            self._ultimo_snap_anim = None
            self._reproducir_animaciones_diff(snap_antes, accion, carta_jugada)

    def recibir_accion_oponente(self, msg):
        if not self.game_state:
            return

        if msg.get("type") == "END_TURN":
            snap_antes = self._capturar_estado_visual()
            accion = Action(player_id=self.game_state.current_player_id, type=ActionType.END_TURN, payload={})
            self.game_state.apply_action(accion)
            remote_hash = msg.get("state_hash")
            if remote_hash:
                local_hash = self.game_state.compute_sync_hash()
                if local_hash != remote_hash:
                    warn = f"Desincronización detectada (local={local_hash}, rival={remote_hash})"
                    print(f">> [SYNC WARNING] {warn}")
                    if hasattr(self, "_combat_log"):
                        self._combat_log.append(f"[!] {warn}")
                        if len(self._combat_log) > 40:
                            self._combat_log = self._combat_log[-40:]
            self._registrar_evento_log(accion)
            AudioManager().play_sfx("draw")
            self.actualizar_interfaz_completa()
            self._reproducir_animaciones_diff(snap_antes, accion)
            return

        action_type_str = msg.get("action")
        payload = msg.get("data", {})

        for key in ['from', 'to', 'target']:
            if key in payload and isinstance(payload[key], list):
                payload[key] = tuple(payload[key])

        try:
            action_type = ActionType[action_type_str]
        except KeyError:
            print(f">> [!] Acción desconocida del oponente: {action_type_str}")
            return

        carta_rival = None
        if action_type in (ActionType.PLAY_CARD, ActionType.PLAY_SPELL):
            idx_c = payload.get("card_index")
            mano_rival = self.game_state.get_current_player().hand
            if idx_c is not None and 0 <= idx_c < len(mano_rival):
                carta_rival = mano_rival[idx_c]

        snap_antes = self._capturar_estado_visual()
        accion = Action(player_id=self.game_state.current_player_id, type=action_type, payload=payload)
        if self.game_state.apply_action(accion):
            print(f">> Acción del oponente ejecutada: {action_type_str}")
            self._registrar_evento_log(accion, carta_rival)
            if action_type == ActionType.PLAY_SPELL:
                AudioManager().play_sfx("heal")
            elif action_type == ActionType.PLAY_CARD:
                AudioManager().play_sfx("deploy")
            elif action_type == ActionType.ATTACK:
                AudioManager().play_sfx("damage")
            elif action_type == ActionType.MOVE:
                AudioManager().play_sfx("move")
            self.actualizar_interfaz_completa()
            self._reproducir_animaciones_diff(snap_antes, accion, carta_rival)
        else:
            print(f">> [!] Fallo al aplicar acción del oponente: {action_type_str}")
            self.actualizar_interfaz_completa()

    def rival_desconectado(self, msg=None):
        self._detener_timer_online()
        if self.game_state and getattr(self.game_state, 'game_over', False):
            return

        # Si msg es None, fue nuestra propia conexión local la que cayó (no un mensaje del servidor)
        if not isinstance(msg, dict):
            print(">> [!] Se perdió la conexión local con el servidor.")
            self.lbl_turno.text = "[color=ff9800][b]¡CONEXIÓN PERDIDA![/b][/color]"
            self.mostrar_banner_flotante(
                "[color=ffb74d]⚠️ CONEXIÓN PERDIDA CON EL SERVIDOR[/color]",
                color_fondo=(0.28, 0.18, 0.05, 0.95),
                duracion=3.0,
            )
            if self.game_state:
                self.game_state.game_over = True
            self.manager.is_online_game = False
            Clock.schedule_once(lambda dt: self.volver_al_menu(), 2.0)
            return

        se_rindio = msg.get("reason") == "surrender"
        print(">> [!] El rival se ha rendido." if se_rindio else ">> [!] El rival se ha desconectado.")

        if se_rindio:
            self.lbl_turno.text = "[color=69f0ae][b]¡EL RIVAL SE RINDIÓ![/b][/color]"
            self.mostrar_banner_flotante(
                "[color=69f0ae]🏳️ EL RIVAL SE HA RENDIDO[/color]",
                color_fondo=(0.06, 0.24, 0.14, 0.95),
                duracion=2.5,
            )
        else:
            self.lbl_turno.text = "[color=ff3333][b]¡RIVAL DESCONECTADO![/b][/color]"
            self.mostrar_banner_flotante(
                "[color=ff5252]⚠️ EL RIVAL SE HA DESCONECTADO[/color]",
                color_fondo=(0.30, 0.08, 0.08, 0.95),
                duracion=2.5,
            )

        if self.game_state and getattr(self.manager, 'is_online_game', False):
            self.game_state.game_over = True
            local_role = getattr(self.manager, 'online_role', 0)
            ganador = self.game_state.players[local_role]
            perdedor = self.game_state.players[1 - local_role]
            Clock.schedule_once(lambda dt: self.finalizar_partida_ui(ganador, perdedor), 1.5)

    def rival_reconectando(self, msg=None):
        secs = int((msg or {}).get("seconds", 20))
        texto = f"Rival perdió conexión. Esperando reconexión ({secs}s)..."
        print(f">> [ONLINE] {texto}")
        self._combat_log.append(f"[!] {texto}")
        self.mostrar_banner_flotante(
            f"[color=ffd54f]⏳ {texto}[/color]",
            color_fondo=(0.28, 0.22, 0.06, 0.95),
            duracion=3.5,
        )

    def rival_reconectado(self, msg=None):
        texto = "¡El rival se reconectó a la partida!"
        print(f">> [ONLINE] {texto}")
        self._combat_log.append(f"[ONLINE] {texto}")
        self.mostrar_banner_flotante(
            f"[color=69f0ae]✓ {texto}[/color]",
            color_fondo=(0.06, 0.24, 0.14, 0.95),
            duracion=2.5,
        )

    def on_sync_error(self, msg=None):
        detalle = (msg or {}).get("message", "Desincronización de estado detectada.")
        print(f">> [SYNC ERROR] {detalle}")
        self._combat_log.append(f"[!] {detalle}")
        self.mostrar_banner_flotante(
            f"[color=ff8a80]⚠️ {detalle}[/color]",
            color_fondo=(0.30, 0.10, 0.08, 0.95),
            duracion=3.5,
        )

    def on_online_error(self, msg=None):
        detalle = (msg or {}).get("message", "Error del servidor.")
        code = (msg or {}).get("code", "ERROR")
        print(f">> [ONLINE ERROR] ({code}) {detalle}")
        self._combat_log.append(f"[!] {detalle}")
        self.mostrar_banner_flotante(
            f"[color=ff8a80]⚠️ {detalle}[/color]",
            color_fondo=(0.30, 0.08, 0.08, 0.95),
            duracion=3.0,
        )

    def _detener_timer_online(self):
        ev = getattr(self, '_turn_timer_ev', None)
        if ev is not None:
            ev.cancel()
            self._turn_timer_ev = None

    def _iniciar_o_reiniciar_timer_online(self, turn_key):
        self._detener_timer_online()
        self._turn_timer_key = turn_key
        self._turn_timer_left = 90
        self._turn_timer_ev = Clock.schedule_interval(self._tick_timer_online, 1.0)

    def _tick_timer_online(self, dt):
        if not self.game_state or getattr(self.game_state, 'game_over', False):
            self._detener_timer_online()
            return False
        if not getattr(self.manager, 'is_online_game', False):
            self._detener_timer_online()
            return False

        self._turn_timer_left = max(0, int(getattr(self, '_turn_timer_left', 90)) - 1)
        turno_actual = getattr(self.game_state, 'turn', getattr(self.game_state, 'turn_number', 1))
        ganador_sorteo_id = getattr(
            self.game_state, 'first_player_id', getattr(self.game_state, 'coin_flip_winner', 0)
        )
        ganador_nombre = self.game_state.players[ganador_sorteo_id].name
        jugador_actual = self.game_state.get_current_player()
        secs = self._turn_timer_left
        col_t = "ff5252" if secs <= 10 else ("ffd54f" if secs <= 20 else "80d8ff")
        self.lbl_turno.text = (
            f"[color=aaffaa][b]TURNO {turno_actual}[/b][/color]  [color={col_t}][b]⏱ {secs}s[/b][/color]\n"
            f"Activo: {jugador_actual.name}\n"
            f"[size=10sp][color=ffff88](1º: {ganador_nombre})[/color][/size]"
        )

        if secs == 0:
            self._detener_timer_online()
            if self.is_my_turn():
                self.mostrar_banner_flotante(
                    "[color=ffd54f]⏱ Tiempo agotado: turno pasado automáticamente.[/color]",
                    color_fondo=(0.28, 0.22, 0.06, 0.95),
                    duracion=2.5,
                )
                self.pasar_turno()
            return False
        return True

    def on_leave(self, *args):
        self._detener_timer_online()

    def celda_clickeada(self, instance):
        if not self.is_my_turn():
            print(">> [!] Es el turno del oponente...")
            AudioManager().play_sfx("error1")
            return

        x, y = instance.coordenadas
        jugador = self.game_state.get_current_player()
        unidad_en_celda = self.game_state.board.get_unit_at(x, y)

        print(
            f">> CLICK CELDA ({x}, {y}) | carta_idx={self.carta_seleccionada_index} "
            f"| hand_len={len(jugador.hand)} | pending={getattr(self.game_state, 'pending_ability', None)}"
        )

        if getattr(self.game_state, 'pending_ability', None):
            accion = Action(player_id=jugador.id, type=ActionType.RESOLVE_ABILITY, payload={'target': (x, y)})
            if self.aplicar_accion_y_notificar(accion):
                print(f">> Habilidad resuelta en ({x}, {y})")
            else:
                print(f">> [!] Resolución inválida en ({x}, {y})")
                AudioManager().play_sfx("error1")
            self._completar_ciclo_visual()
            return

        if self.carta_seleccionada_index is not None:
            if not (0 <= self.carta_seleccionada_index < len(jugador.hand)):
                self.carta_seleccionada_index = None
                return

            carta = jugador.hand[self.carta_seleccionada_index]
            is_spell = getattr(carta, 'card_type', 'unit').lower() == 'spell'
            tipo_accion = ActionType.PLAY_SPELL if is_spell else ActionType.PLAY_CARD
            payload = {'card_index': self.carta_seleccionada_index, 'target' if is_spell else 'to': (x, y)}

            accion = Action(player_id=jugador.id, type=tipo_accion, payload=payload)
            if self.aplicar_accion_y_notificar(accion, carta_jugada=carta):
                if is_spell:
                    AudioManager().play_sfx("heal")
                else:
                    AudioManager().play_sfx("deploy")
                self.carta_seleccionada_index = None
                self._completar_ciclo_visual()
            else:
                print(f">> [!] Invocación/Hechizo denegado en ({x}, {y})")
                AudioManager().play_sfx("error2")
                self._animar_sacudida_widget(instance, intensidad=5)
                self.mostrar_banner_flotante(
                    "[color=ff8a80]Casilla no válida para esa carta[/color]",
                    color_fondo=(0.28, 0.08, 0.08, 0.92),
                    duracion=1.0,
                )
            return

        if self.unidad_seleccionada_coords:
            origen = self.unidad_seleccionada_coords

            if origen == (x, y):
                self.unidad_seleccionada_coords = None
                self.actualizar_interfaz_completa()
                return

            if unidad_en_celda and unidad_en_celda.owner_id != jugador.id:
                accion = Action(player_id=jugador.id, type=ActionType.ATTACK, payload={'from': origen, 'target': (x, y)})
                if self.aplicar_accion_y_notificar(accion):
                    AudioManager().play_sfx("damage")
                else:
                    print(f">> [!] ATTACK denegado {origen} -> {(x, y)}")
                    AudioManager().play_sfx("error1")
                    self._animar_sacudida_widget(instance, intensidad=5)
            else:
                accion = Action(player_id=jugador.id, type=ActionType.MOVE, payload={'from': origen, 'to': (x, y)})
                if self.aplicar_accion_y_notificar(accion):
                    AudioManager().play_sfx("move")
                else:
                    print(f">> [!] MOVE denegado {origen} -> {(x, y)}")
                    AudioManager().play_sfx("error1")
                    self._animar_sacudida_widget(instance, intensidad=5)

            self.unidad_seleccionada_coords = None
            self._completar_ciclo_visual()
            return

        if unidad_en_celda and unidad_en_celda.owner_id == jugador.id:
            self.unidad_seleccionada_coords = (x, y)
            self.actualizar_interfaz_completa()

    def atacar_base(self, instance):
        if not self.is_my_turn():
            print(">> [!] Es el turno del oponente...")
            AudioManager().play_sfx("error1")
            return

        if not self.unidad_seleccionada_coords:
            print(">> [!] Selecciona una unidad tuya primero para atacar la base.")
            return

        jugador = self.game_state.get_current_player()
        origen = self.unidad_seleccionada_coords
        accion = Action(player_id=jugador.id, type=ActionType.ATTACK, payload={'from': origen, 'target': 'B'})

        if self.aplicar_accion_y_notificar(accion):
            print(f">> ¡Ataque a la base ejecutado desde {origen}!")
            AudioManager().play_sfx("damage")
        else:
            print(">> [!] Ataque a la base denegado.")
            AudioManager().play_sfx("error1")

        self.unidad_seleccionada_coords = None
        self._completar_ciclo_visual()

    def dibujar_mano(self, mano_jugador):
        self.layout_mano.clear_widgets()
        self.carta_seleccionada_index = None

        if not mano_jugador:
            self.layout_mano.add_widget(Label(text="[Mano Vacía]"))
            return

        jugador = self.game_state.get_current_player() if self.game_state else None
        es_online = getattr(self.manager, 'is_online_game', False)
        mi_rol = getattr(self.manager, 'online_role', None)
        ocultar_mano = es_online and jugador and jugador.id != mi_rol

        for i, carta in enumerate(mano_jugador):
            rareza = carta.get('rareza', 'Común')
            tipo = carta.get('tipo', 'unit')
            card_id = carta.get('id', None)

            btn_carta = BotonCartaMano()

            if card_id is not None and tipo != 'hidden' and not ocultar_mano:
                carta_obj = jugador.hand[i] if jugador and i < len(jugador.hand) else None
                card_widget = CardWidget(
                    card_id=card_id,
                    name=carta.get('nombre', ''),
                    cost=int(carta.get('coste', 0)) if str(carta.get('coste', '')).isdigit() else 0,
                    rarity=rareza,
                    card_type=tipo,
                    hp=getattr(carta_obj, 'max_health', getattr(carta_obj, 'health', 0)) if carta_obj else 0,
                    atk=getattr(carta_obj, 'attack', 0) if carta_obj else 0,
                    spd=getattr(carta_obj, 'speed', 0) if carta_obj else 0,
                    rng=getattr(carta_obj, 'range_atk', 1) if carta_obj else 1,
                    groups=getattr(carta_obj, 'groups', '') if carta_obj else '',
                    ability=getattr(carta_obj, 'description', '') if carta_obj else '',
                    discounted=bool(carta.get('descuento', False)),
                    original_cost=int(carta['coste_original']) if str(carta.get('coste_original', '')).isdigit() else -1,
                    mode="compact",
                )
                btn_carta.card_widget = card_widget
                btn_carta.add_widget(card_widget)
            else:
                card_back = CardBackWidget()
                btn_carta.card_widget = card_back
                btn_carta.add_widget(card_back)

            btn_carta.indice_mano = i
            btn_carta.bind(on_release=self.seleccionar_carta)
            btn_carta.callback_largo = self.inspeccionar_carta_mano
            btn_carta.callback_zoom_cerrar = self._cerrar_zoom_carta
            self.layout_mano.add_widget(btn_carta)

    def seleccionar_carta(self, instance):
        if not self.is_my_turn():
            print(">> [!] Es el turno del oponente...")
            AudioManager().play_sfx("error1")
            return

        jugador = self.game_state.get_current_player()
        ya_seleccionada = self.carta_seleccionada_index == instance.indice_mano

        for btn in self.layout_mano.children:
            if hasattr(btn, 'indice_mano'):
                if getattr(btn, 'card_widget', None) is not None:
                    btn.card_widget.is_selected = False
                elif btn.indice_mano < len(jugador.hand):
                    carta = jugador.hand[btn.indice_mano]
                    rareza = getattr(carta, 'rarity', getattr(carta, 'rareza', 'Común'))
                    tipo = getattr(carta, 'card_type', 'unit')
                    apply_card_theme(widget=btn, rarity=rareza, card_type=tipo)

        if ya_seleccionada:
            self.carta_seleccionada_index = None
        else:
            if getattr(instance, 'card_widget', None) is not None:
                instance.card_widget.is_selected = True
            else:
                apply_card_theme(
                    widget=instance,
                    bg_color=(0.35, 0.28, 0.08, 0.95),
                    border_color=(0.96, 0.78, 0.22, 1.0),
                    border_width=2.5,
                )
            self.carta_seleccionada_index = instance.indice_mano

        self._pintar_preview_carta_seleccionada(jugador)

    def _pintar_preview_carta_seleccionada(self, jugador_actual):
        """Resalta zona de despliegue, Evoluciones (dorado) y Fusiones (magenta) al elegir carta."""
        if not self.game_state:
            return
        # Restaurar tintes base de celdas según ocupación
        for (cx, cy), btn in self.celdas_graficas.items():
            unit = self.game_state.board.get_unit_at(cx, cy)
            if unit:
                if unit.immobile_turns > 0:
                    btn.background_color = (0.1, 0.3, 0.5, 1) if unit.owner_id == 0 else (0.5, 0.2, 0.3, 1)
                else:
                    btn.background_color = (0.2, 0.5, 0.8, 1) if unit.owner_id == 0 else (0.8, 0.3, 0.3, 1)
            else:
                btn.background_color = (0.15, 0.15, 0.15, 1)

        if self.carta_seleccionada_index is None or not (0 <= self.carta_seleccionada_index < len(jugador_actual.hand)):
            return

        carta = jugador_actual.hand[self.carta_seleccionada_index]
        if getattr(carta, 'card_type', 'unit').lower() != 'unit':
            return

        try:
            cid = int(getattr(carta, 'id', -1))
        except (TypeError, ValueError):
            cid = -1

        pid = int(jugador_actual.id)

        # 1. Zona de despliegue vacía
        for (cx, cy), btn in self.celdas_graficas.items():
            if not self.game_state.board.is_occupied(cx, cy):
                if (pid == 0 and cx < 2) or (pid == 1 and cx > 3):
                    btn.background_color = (0.16, 0.42, 0.22, 0.92)

        # 2. Previsualización de Evolución (dorado)
        if cid in getattr(GameState, 'EVOLUTIONS', {}):
            base_id, _ = GameState.EVOLUTIONS[cid]
            for (cx, cy), unit in self.game_state.board.grid.items():
                if int(unit.owner_id) == pid and int(getattr(unit, 'id', -1)) == int(base_id):
                    self.celdas_graficas[(cx, cy)].background_color = (0.95, 0.72, 0.12, 0.95)

        # 3. Previsualización de Fusión Dual (magenta)
        if cid in getattr(GameState, 'DUAL_PAIRS', {}):
            id_a, id_b, _, _ = GameState.DUAL_PAIRS[cid]
            pos_a = [pos for pos, u in self.game_state.board.grid.items() if int(u.owner_id) == pid and int(getattr(u, 'id', -1)) == int(id_a)]
            pos_b = [pos for pos, u in self.game_state.board.grid.items() if int(u.owner_id) == pid and int(getattr(u, 'id', -1)) == int(id_b)]
            if pos_a and pos_b:
                for pos in pos_a + pos_b:
                    self.celdas_graficas[pos].background_color = (0.82, 0.22, 0.92, 0.95)

    def actualizar_interfaz_completa(self):
        if not self.game_state:
            return

        jugador_actual = self.game_state.get_current_player()
        p1 = self.game_state.players[0]
        p2 = self.game_state.players[1]

        turno_actual = getattr(self.game_state, 'turn', getattr(self.game_state, 'turn_number', 1))
        ganador_sorteo_id = getattr(
            self.game_state, 'first_player_id', getattr(self.game_state, 'coin_flip_winner', 0)
        )
        ganador_nombre = self.game_state.players[ganador_sorteo_id].name
        timer_suffix = ""
        if getattr(self.manager, 'is_online_game', False) and not getattr(self.game_state, 'game_over', False):
            turn_key = (turno_actual, self.game_state.current_player_id)
            if getattr(self, '_turn_timer_key', None) != turn_key:
                self._iniciar_o_reiniciar_timer_online(turn_key)
            secs = int(getattr(self, '_turn_timer_left', 90))
            col_t = "ff5252" if secs <= 10 else ("ffd54f" if secs <= 20 else "80d8ff")
            timer_suffix = f"  [color={col_t}][b]⏱ {secs}s[/b][/color]"
        self.lbl_turno.text = (
            f"[color=aaffaa][b]TURNO {turno_actual}[/b][/color]{timer_suffix}\n"
            f"Activo: {jugador_actual.name}\n"
            f"[size=10sp][color=ffff88](1º: {ganador_nombre})[/color][/size]"
        )

        pending = getattr(self.game_state, 'pending_ability', None)
        if pending and pending.get('ability') == 'zona_foco_select':
            lbl_estado = "\n[color=ffd54f][b]¡ELIGE CASILLA ZONA FOCO (≤2)![/b][/color]"
        elif pending and pending.get('ability') == 'dante_isabella_mode':
            lbl_estado = "\n[color=80d8ff][b]¡ELIGE MODALIDAD![/b][/color]"
        else:
            lbl_estado = "\n[color=ff3333][b]¡SELECCIONA OBJETIVO![/b][/color]" if pending else ""

        self.lbl_j1.text = (
            f"J1: {p1.health} HP\nEnergía: {getattr(p1, 'current_energy', 1)}/{getattr(p1, 'max_energy', 1)}"
            + (lbl_estado if self.game_state.current_player_id == 0 else "")
        )
        self.lbl_j2.text = (
            f"J2: {p2.health} HP\nEnergía: {getattr(p2, 'current_energy', 1)}/{getattr(p2, 'max_energy', 1)}"
            + (lbl_estado if self.game_state.current_player_id == 1 else "")
        )

        env = getattr(self.game_state, 'active_environment', None)
        if env and getattr(env, 'card', None):
            creador_nombre = self.game_state.players[env.owner_id].name
            desc = env.card.description.replace('\n', ' ') if env.card.description else ""
            self.lbl_entorno.text = (
                f"[color=ffbb33][b]Entorno Activo:[/b][/color] {env.card.name} "
                f"[color=88ccff]({creador_nombre})[/color] - [color=cccccc][i]{desc}[/i][/color]"
            )
        else:
            self.lbl_entorno.text = "[color=888888][b]Entorno Activo:[/b] Ninguno[/color]"

        focus_map = {}
        for z in getattr(self.game_state, 'focus_zones', []) or []:
            pos = z.get('pos')
            if isinstance(pos, tuple):
                focus_map[pos] = max(focus_map.get(pos, 0), int(z.get('turns_remaining', 1)))

        for (cx, cy), btn in self.celdas_graficas.items():
            btn.set_unidad_visual(None)
            if (cx, cy) in focus_map:
                btn.text = f"[color=ffd54f]★ FOCO ({focus_map[(cx, cy)]}t)[/color]"
                btn.background_color = (0.38, 0.30, 0.08, 1)
            else:
                btn.text = "."
                btn.background_color = (0.15, 0.15, 0.15, 1)

        # --- Redibujar Tropas con retrato horizontal y estadísticas efectivas ---
        for (cx, cy), unit in self.game_state.board.grid.items():
            boton = self.celdas_graficas[(cx, cy)]
            boton.markup = True

            stats_efectivas = self.game_state.get_effective_stats(unit)
            atk_eff = stats_efectivas["attack"]
            spd_eff = stats_efectivas["speed"]
            rng_eff = stats_efectivas["range_atk"]

            txt_atk = (
                f"[color=00ff88][b]{atk_eff}[/b][/color]" if atk_eff > unit.attack
                else (f"[color=ff4444][b]{atk_eff}[/b][/color]" if atk_eff < unit.attack else f"{atk_eff}")
            )
            txt_spd = (
                f"[color=00ff88][b]{spd_eff}[/b][/color]" if spd_eff > unit.speed
                else (f"[color=ff4444][b]{spd_eff}[/b][/color]" if spd_eff < unit.speed else f"{spd_eff}")
            )
            txt_rng = (
                f"[color=00ff88][b]{rng_eff}[/b][/color]" if rng_eff > unit.range_atk
                else (f"[color=ff4444][b]{rng_eff}[/b][/color]" if rng_eff < unit.range_atk else f"{rng_eff}")
            )

            if unit.immobile_turns > 0:
                lbl_inmovil = f" [color=00e5ff][b]Inm({unit.immobile_turns})[/b][/color]"
                boton.background_color = (0.1, 0.3, 0.5, 1) if unit.owner_id == 0 else (0.5, 0.2, 0.3, 1)
            else:
                lbl_inmovil = ""
                boton.background_color = (0.2, 0.5, 0.8, 1) if unit.owner_id == 0 else (0.8, 0.3, 0.3, 1)

            mode_badge = ""
            uid_int = int(getattr(unit, 'id', -1))
            if uid_int == 180:
                d_mode = getattr(unit, 'dual_mode', 'base')
                mode_badge = " [color=80d8ff][VEL][/color]" if d_mode == 'velocidad' else (" [color=ffe082][RNG][/color]" if d_mode == 'rango' else " [BASE]")
            elif uid_int == 171:
                s_mode = getattr(unit, 'sabch_mode', 'soporte')
                mode_badge = " [color=ffab91][ATQ][/color]" if s_mode == 'ataque' else " [color=a5d6a7][SOP][/color]"

            # Indicadores compactos de estado en mesa
            status_badges = []
            if getattr(unit, 'has_shield', False):
                status_badges.append("[color=80d8ff]🛡[/color]")
            temp_buffs = getattr(unit, 'temporary_buffs', None) or []
            if getattr(unit, 'wet_turns', 0) > 0 or any(b.get('type') == 'wet' for b in temp_buffs):
                status_badges.append("[color=4fc3f7]💧[/color]")
            if any(b.get('amount', 0) > 0 for b in temp_buffs):
                status_badges.append("[color=a5d6a7]↑[/color]")
            if getattr(unit, 'ability_used_this_turn', False):
                status_badges.append("[color=b0bec5]·✓[/color]")
            status_str = (" " + "".join(status_badges)) if status_badges else ""

            focus_badge = f"\n[color=ffd54f]★ FOCO({focus_map[(cx, cy)]}t)[/color]" if (cx, cy) in focus_map else ""

            texto_celda = (
                f"[b]{unit.name}[/b]{mode_badge}{status_str}\n"
                f"⚔️{txt_atk} ❤️{unit.health}/{unit.max_health}\n"
                f"⚡{txt_spd} 🎯{txt_rng}{lbl_inmovil}{focus_badge}"
            )
            border_rgba = (0.35, 0.78, 1.0, 1.0) if unit.owner_id == 0 else (1.0, 0.42, 0.42, 1.0)
            boton.set_unidad_visual(
                unidad_obj=unit,
                texto_stats=texto_celda,
                card_id=_extraer_card_id(unit),
                border_rgba=border_rgba,
            )

        if pending and pending.get('ability') == 'zona_foco_select':
            sx, sy = pending.get('source_coords', (-99, -99))
            for (cx, cy), btn in self.celdas_graficas.items():
                if abs(cx - sx) + abs(cy - sy) <= 2:
                    btn.background_color = (0.85, 0.68, 0.15, 0.95)

        if self.carta_seleccionada_index is not None and not pending:
            self._pintar_preview_carta_seleccionada(jugador_actual)

        if self.unidad_seleccionada_coords:
            ux, uy = self.unidad_seleccionada_coords
            unidad_sel = self.game_state.board.get_unit_at(ux, uy)

            if unidad_sel:
                self.celdas_graficas[(ux, uy)].background_color = (0.2, 0.8, 0.2, 1)

                for (cx, cy), btn in self.celdas_graficas.items():
                    if (cx, cy) == (ux, uy):
                        continue

                    distancia = abs(cx - ux) + abs(cy - uy)
                    target_unit = self.game_state.board.get_unit_at(cx, cy)

                    if distancia <= unidad_sel.range_atk and target_unit and target_unit.owner_id != jugador_actual.id:
                        btn.background_color = (0.9, 0.2, 0.2, 1)
                    elif distancia <= unidad_sel.speed and not target_unit:
                        btn.background_color = (0.2, 0.5, 0.9, 1)
                    elif distancia <= unidad_sel.range_atk and not target_unit:
                        btn.background_color = (0.5, 0.2, 0.5, 0.6)

        is_online = getattr(self.manager, 'is_online_game', False)
        my_role = getattr(self.manager, 'online_role', None)

        if is_online and jugador_actual.id != my_role:
            mano_formateada = [
                {
                    "id": None,
                    "nombre": "Dorso",
                    "coste": "?",
                    "coste_original": "?",
                    "descuento": False,
                    "tipo": "hidden",
                    "rareza": "Común",
                }
                for _ in jugador_actual.hand
            ]
        else:
            mano_formateada = []
            for c in jugador_actual.hand:
                costo_efectivo, tiene_desc = jugador_actual.calcular_costo_efectivo(c)
                mano_formateada.append(
                    {
                        "id": getattr(c, 'id', None),
                        "nombre": c.name,
                        "coste": costo_efectivo,
                        "coste_original": c.cost,
                        "descuento": tiene_desc,
                        "tipo": getattr(c, 'card_type', 'unit'),
                        "rareza": getattr(c, 'rarity', getattr(c, 'rareza', 'Común')),
                    }
                )

        self.dibujar_mano(mano_formateada)
        self.btn_pasar_turno.disabled = not self.is_my_turn()

        if p1.health <= 0 or p2.health <= 0:
            ganador = p1 if p2.health <= 0 else p2
            perdedor = p2 if ganador == p1 else p1
            self.finalizar_partida_ui(ganador, perdedor)

    def on_pre_enter(self, *args):
        from src.domain.player import Player
        from src.interfaces.controllers.ai_controller import AIController

        app = self.manager.app
        settings = getattr(app, 'game_settings', None)

        if not settings:
            settings = {
                'p1': {'tipo': 'Humano', 'mazo': 'src/data/premade_decks/challenges/imagine_a_cool_name.json'},
                'p2': {'tipo': 'Humano', 'mazo': 'src/data/premade_decks/tag_theme/fev_basic_deck.json'},
            }

        is_online = getattr(self.manager, 'is_online_game', False)

        if is_online:
            role = self.manager.online_role
            p1_name = self.manager.online_controller.player_name if role == 0 else self.manager.online_opponent
            p2_name = self.manager.online_opponent if role == 0 else self.manager.online_controller.player_name

            p1 = Player(player_id=0, name=p1_name)
            p2 = Player(player_id=1, name=p2_name)
            p1.is_ai = False
            p2.is_ai = False

            deck1 = self.manager.local_deck if role == 0 else self.manager.opponent_deck
            deck2 = self.manager.opponent_deck if role == 0 else self.manager.local_deck
        else:
            p1 = Player(player_id=0, name="Jugador 1")
            p2 = Player(
                player_id=1,
                name="Jugador 2" if 'Humano' in settings['p2']['tipo'] else f"IA ({settings['p2']['tipo']})",
            )
            p1.is_ai = 'Humano' not in settings['p1']['tipo']
            p2.is_ai = 'Humano' not in settings['p2']['tipo']
            deck1 = settings['p1']['mazo']
            deck2 = settings['p2']['mazo']

        p1.crisby_cost_reduction_active = False
        p1.d_economia_cost_reduction_active = False
        p2.crisby_cost_reduction_active = False
        p2.d_economia_cost_reduction_active = False

        self.ai_controller = None
        if not is_online:
            def _crear_controller(tipo_string, p_id):
                if 'LLM' in tipo_string:
                    from interfaces.controllers.llm_ai_controller import LLMAIController
                    print(f">> [IA SETUP] Inicializando LLMAIController (gemma2:2b) para Jugador {p_id + 1}")
                    return LLMAIController(player_id=p_id, model_name="gemma2:2b")
                else:
                    from interfaces.controllers.ai_controller import AIController

                    def _dificultad(tipo):
                        if 'Tutorial' in tipo or 'Fácil' in tipo:
                            return 'EASY'
                        if 'Normal' in tipo:
                            return 'MEDIUM'
                        return 'HARD'

                    return AIController(player_id=p_id, difficulty=_dificultad(tipo_string), delay=0)

            if p2.is_ai:
                self.ai_controller = _crear_controller(settings['p2']['tipo'], p_id=1)
            elif p1.is_ai:
                self.ai_controller = _crear_controller(settings['p1']['tipo'], p_id=0)

        es_tutorial = not is_online and settings.get('mode') == 'tutorial'
        base_hp = settings.get('base_hp', 80) if es_tutorial else 80
        opening_hand_p1 = settings.get('opening_hand') if es_tutorial else None
        first_player_id = settings.get('first_player_id', 0) if es_tutorial else None

        self.game_state = GameState(
            [p1, p2],
            deck1,
            deck2,
            seed=getattr(self.manager, 'online_seed', None),
            base_hp=base_hp,
            opening_hand_p1=opening_hand_p1,
            first_player_id=first_player_id,
        )

        if es_tutorial:
            start_energy = settings.get('starting_energy')
            if start_energy is not None:
                p1.max_energy = int(start_energy)
                p1.current_energy = int(start_energy)
                print(f">> [TUTORIAL] Energía inicial del jugador fijada en {start_energy}.")

            for slot in settings.get('initial_board') or []:
                cid = slot.get('card_id')
                owner = int(slot.get('owner_id', 0))
                sx, sy = int(slot.get('x', 0)), int(slot.get('y', 0))
                if cid is not None and self.game_state.board.is_within_bounds(sx, sy) and not self.game_state.board.is_occupied(sx, sy):
                    unit_obj = CardLoader.get_card_stats_by_id(int(cid))
                    if unit_obj:
                        unit_obj.owner_id = owner
                        if slot.get('hp') is not None:
                            unit_obj.health = max(1, min(unit_obj.max_health, int(slot['hp'])))
                        self.game_state.board.set_unit_at(sx, sy, unit_obj)
                        print(f">> [TUTORIAL] Unidad precolocada: {unit_obj.name} (J{owner+1}) en ({sx}, {sy}).")

        if not is_online and settings.get('mode') == 'arcade':
            stage_data = settings.get('stage_data', {})
            modifier = stage_data.get('modifier', 'none')
            if modifier == 'p2_extra_hp':
                p2.health += 10
                print(">> [ARCADE MOD] Jefe inicia con +10 de vida.")
            elif modifier == 'p2_extra_energy':
                p2.max_energy += 1
                p2.current_energy += 1
                print(">> [ARCADE MOD] Rival inicia con +1 de Energía de ventaja.")

        if is_online:
            self.online_controller = self.manager.online_controller
            self.online_controller.on_opponent_action = self.recibir_accion_oponente
            self.online_controller.on_start_turn = lambda msg: None
            self.online_controller.on_disconnect = self.rival_desconectado
            self.online_controller.on_opponent_reconnecting = self.rival_reconectando
            self.online_controller.on_opponent_reconnected = self.rival_reconectado
            self.online_controller.on_desync = self.on_sync_error
            self.online_controller.on_error = self.on_online_error

        self.carta_seleccionada_index = None
        self.unidad_seleccionada_coords = None
        self._ultimo_snap_anim = None
        self._combat_log = []
        self._online_result_reported = False
        self._ia_corriendo = False
        self._ia_fallos_consecutivos = 0
        self._finalizando_partida = False
        self._detener_timer_online()
        self._turn_timer_key = None
        self._turn_timer_left = 90
        self._pendiente_fin_tutorial = None
        self._zoom_modal = None
        self.tutorial_director = None
        self.tutorial_overlay.clear_all()

        if es_tutorial:
            from src.domain.tutorial_manager import TutorialBattleDirector, TutorialManager
            lesson_data = TutorialManager.get_lesson_by_id(settings.get('lesson_id', ''))
            if lesson_data:
                self.tutorial_director = TutorialBattleDirector(lesson_data)

        self.actualizar_interfaz_completa()
        Clock.schedule_once(lambda dt: self._animar_cambio_turno(), 0.2)

        if self.tutorial_director:
            Clock.schedule_once(self._iniciar_dialogos_tutorial, 0.25)

        if not is_online:
            self._ejecutar_turno_ia_si_toca()

    def pasar_turno(self, instance=None, *args):
        if not self.is_my_turn():
            print(">> [!] Es el turno del oponente...")
            AudioManager().play_sfx("error1")
            return

        snap_antes = self._capturar_estado_visual()
        jugador_actual = self.game_state.get_current_player()
        accion = Action(player_id=jugador_actual.id, type=ActionType.END_TURN, payload={})
        self.game_state.apply_action(accion)

        if getattr(self.manager, 'is_online_game', False):
            sync_hash = self.game_state.compute_sync_hash()
            self.manager.online_controller.send_action("END_TURN", {}, state_hash=sync_hash)

        AudioManager().play_sfx("draw")
        self.carta_seleccionada_index = None
        self.unidad_seleccionada_coords = None
        self.actualizar_interfaz_completa()
        self._reproducir_animaciones_diff(snap_antes, accion)
        self._ejecutar_turno_ia_si_toca()

    def cancelar_accion(self, instance=None):
        if not self.is_my_turn() or not self.game_state:
            return

        jugador = self.game_state.get_current_player()

        if getattr(self.game_state, 'pending_ability', None):
            accion = Action(player_id=jugador.id, type=ActionType.CANCEL_ABILITY, payload={})
            self.aplicar_accion_y_notificar(accion)
            print(">> [UI] Habilidad cancelada por el usuario.")
            AudioManager().play_sfx("error1")

        self.unidad_seleccionada_coords = None
        self.carta_seleccionada_index = None
        self.actualizar_interfaz_completa()

    def _ejecutar_turno_ia_si_toca(self):
        if not self.ai_controller or not self.game_state or getattr(self, '_ia_corriendo', False):
            return

        jugador_actual = self.game_state.get_current_player()
        if jugador_actual.id == self.ai_controller.player_id and getattr(jugador_actual, 'is_ai', False):
            self._ia_corriendo = True
            self._ia_fallos_consecutivos = 0
            Clock.schedule_once(self._tick_ia, 0.75)

    def _tick_ia(self, dt):
        if not self.ai_controller or not self.game_state:
            self._ia_corriendo = False
            return

        jugador_actual = self.game_state.get_current_player()
        if not (jugador_actual.id == self.ai_controller.player_id and getattr(jugador_actual, 'is_ai', False)):
            self._ia_corriendo = False
            return

        if self._ia_fallos_consecutivos >= 3:
            print(">> [IA] Demasiados fallos. Forzando fin de turno.")
            snap_antes = self._capturar_estado_visual()
            accion = Action(player_id=self.ai_controller.player_id, type=ActionType.END_TURN, payload={})
            self.game_state.apply_action(accion)
            self._registrar_evento_log(accion)
            self.actualizar_interfaz_completa()
            self._reproducir_animaciones_diff(snap_antes, accion)
            self._ia_corriendo = False
            return

        accion = self.ai_controller.get_action(self.game_state)

        carta_ia = None
        if accion.type in (ActionType.PLAY_CARD, ActionType.PLAY_SPELL):
            idx_c = accion.payload.get("card_index")
            if idx_c is not None and 0 <= idx_c < len(jugador_actual.hand):
                carta_ia = jugador_actual.hand[idx_c]

        snap_antes = self._capturar_estado_visual()
        exito = self.game_state.apply_action(accion)
        self.actualizar_interfaz_completa()

        if exito:
            self._registrar_evento_log(accion, carta_ia)
            self._reproducir_animaciones_diff(snap_antes, accion, carta_ia)

        if accion.type == ActionType.END_TURN:
            self._ia_corriendo = False
            return

        if not exito:
            self._ia_fallos_consecutivos += 1
            if accion.type == ActionType.PLAY_SPELL:
                jugador_actual.failed_spells_this_turn.add(accion.payload['card_index'])
        else:
            self._ia_fallos_consecutivos = 0

        jugador_tras_accion = self.game_state.get_current_player()
        if jugador_tras_accion.id == self.ai_controller.player_id and getattr(jugador_tras_accion, 'is_ai', False):
            Clock.schedule_once(self._tick_ia, 0.55)
        else:
            self._ia_corriendo = False

    def finalizar_partida_ui(self, ganador_obj, perdedor_obj):
        if getattr(self, '_finalizando_partida', False):
            return
        self._finalizando_partida = True
        self._ia_corriendo = False
        if self.game_state:
            self.game_state.game_over = True

        is_online = getattr(self.manager, 'is_online_game', False)
        local_role = getattr(self.manager, 'online_role', 0) if is_online else 0

        if is_online and getattr(self.manager, 'online_controller', None):
            if not getattr(self, '_online_result_reported', False):
                self._online_result_reported = True
                self.manager.online_controller.report_match_result(ganador_obj.id)

        def _cambiar(dt=0):
            pantalla_resultados = self.manager.get_screen('result_screen')
            turnos_jugados = (
                getattr(self.game_state, 'turn_number', getattr(self.game_state, 'turn', 1))
                if self.game_state
                else 1
            )
            pantalla_resultados.configurar(
                ganador_nombre=ganador_obj.name,
                perdedor_nombre=perdedor_obj.name,
                jugador_local_id=local_role,
                ganador_id=ganador_obj.id,
                turn_count=turnos_jugados,
            )
            self.manager.current = 'result_screen'

        if getattr(self, 'tutorial_director', None):
            res_str = "win" if ganador_obj.id == 0 else "loss"
            nodos_fin = self.tutorial_director.handle_event("on_match_end", game_state=self.game_state, result=res_str)
            if nodos_fin:
                self._pendiente_fin_tutorial = _cambiar
                self.tutorial_overlay.enqueue_steps(nodos_fin, on_step_closed=self._al_cerrar_dialogo_tutorial)
                return
            elif self.tutorial_overlay.is_active:
                self._pendiente_fin_tutorial = _cambiar
                return

        Clock.schedule_once(_cambiar, 0.35)

    def _iniciar_dialogos_tutorial(self, _dt):
        if not self.tutorial_director:
            return
        nodos = self.tutorial_director.handle_event("on_match_start", game_state=self.game_state)
        nodos_t1 = self.tutorial_director.handle_event(
            "on_turn_start",
            game_state=self.game_state,
            turn=getattr(self.game_state, "turn_number", 1),
            side="player" if self.game_state.current_player_id == 0 else "ai",
        )
        todos = nodos + nodos_t1
        if todos:
            self.tutorial_overlay.enqueue_steps(todos, on_step_closed=self._al_cerrar_dialogo_tutorial)

    def _al_cerrar_dialogo_tutorial(self, step_id, _node):
        if not self.tutorial_director:
            return
        encadenados = self.tutorial_director.handle_event(
            "on_dialog_closed", game_state=self.game_state, step_id=step_id
        )
        if encadenados:
            self.tutorial_overlay.enqueue_steps(encadenados, on_step_closed=self._al_cerrar_dialogo_tutorial)
            return
        if self._pendiente_fin_tutorial and not self.tutorial_overlay._node_queue:
            cb = self._pendiente_fin_tutorial
            self._pendiente_fin_tutorial = None
            Clock.schedule_once(cb, 0.15)

    def _resolver_highlight_tutorial(self, key: str):
        if key == "hand":
            return self.layout_mano
        if key == "energy":
            return self.lbl_j1
        if key == "active_skill_btn":
            return self.btn_habilidad
        if key == "deploy_zone":
            celdas = [
                self.celdas_graficas.get((x, y))
                for x in (0, 1)
                for y in range(5)
                if self.celdas_graficas.get((x, y)) is not None
            ]
            if not celdas:
                return None
            xs, ys, rs, ts = [], [], [], []
            for c in celdas:
                wx, wy = c.to_window(c.x, c.y)
                lx, ly = self.tutorial_overlay.to_widget(wx, wy)
                xs.append(lx)
                ys.append(ly)
                rs.append(lx + c.width)
                ts.append(ly + c.height)
            min_x, min_y = min(xs), min(ys)
            return (min_x, min_y, max(rs) - min_x, max(ts) - min_y)
        return None

    def _emitir_eventos_tutorial_diff(self, snap_antes: dict, accion: Action, carta_jugada=None):
        director = getattr(self, "tutorial_director", None)
        if (
            not director
            or not self.game_state
            or getattr(self, "_finalizando_partida", False)
            or getattr(self.game_state, "game_over", False)
        ):
            return

        eventos_a_encolar = []

        unidades_prev = snap_antes.get("unidades", {})
        for (cx, cy), u in self.game_state.board.grid.items():
            if getattr(u, "owner_id", None) == 0 and id(u) in unidades_prev:
                hp_prev = unidades_prev[id(u)]["health"]
                if getattr(u, "health", hp_prev) < hp_prev:
                    eventos_a_encolar.extend(
                        director.handle_event(
                            "on_ally_damaged",
                            game_state=self.game_state,
                            card_id=int(getattr(u, "id", -1)),
                        )
                    )

        side_accion = "player" if int(accion.player_id) == 0 else "ai"
        if accion.type == ActionType.PLAY_CARD and carta_jugada is not None:
            cid = int(getattr(carta_jugada, "id", -1))
            c_type = str(getattr(carta_jugada, "card_type", "unit")).lower()
            if c_type in ("building", "environment"):
                eventos_a_encolar.extend(
                    director.handle_event("on_building_played", game_state=self.game_state, card_id=cid, side=side_accion)
                )
            else:
                fusion_ids = {69, 86, 87, 89, 110, 111, 117, 159, 172, 176, 180, 185}
                to_pos = accion.payload.get("to")
                colocada = self.game_state.board.get_unit_at(*to_pos) if isinstance(to_pos, tuple) else None
                if cid in fusion_ids:
                    eventos_a_encolar.extend(
                        director.handle_event("on_fusion", game_state=self.game_state, card_id=cid, side=side_accion)
                    )
                elif colocada and getattr(colocada, "evolution", False):
                    eventos_a_encolar.extend(
                        director.handle_event("on_evolution", game_state=self.game_state, card_id=cid, side=side_accion)
                    )
                eventos_a_encolar.extend(
                    director.handle_event("on_unit_summoned", game_state=self.game_state, card_id=cid, side=side_accion)
                )

        elif accion.type == ActionType.MOVE:
            to_pos = accion.payload.get("to")
            movida = self.game_state.board.get_unit_at(*to_pos) if isinstance(to_pos, tuple) else None
            cid = int(getattr(movida, "id", -1)) if movida else None
            eventos_a_encolar.extend(
                director.handle_event("on_unit_moved", game_state=self.game_state, card_id=cid, side=side_accion)
            )

        elif accion.type == ActionType.ATTACK:
            t_type = "base" if accion.payload.get("target") == "B" else "unit"
            eventos_a_encolar.extend(
                director.handle_event("on_attack_declared", game_state=self.game_state, target_type=t_type, side=side_accion)
            )

        elif accion.type == ActionType.PLAY_SPELL and carta_jugada is not None:
            cid = int(getattr(carta_jugada, "id", -1))
            eventos_a_encolar.extend(
                director.handle_event("on_spell_played", game_state=self.game_state, card_id=cid, side=side_accion)
            )

        elif accion.type == ActionType.ACTIVATE_ABILITY:
            fx, fy = accion.payload.get("from", (-1, -1))
            u = self.game_state.board.get_unit_at(fx, fy)
            cid = int(getattr(u, "id", -1)) if u else None
            eventos_a_encolar.extend(
                director.handle_event("on_active_ability_used", game_state=self.game_state, card_id=cid, side=side_accion)
            )

        if self.game_state.current_player_id != snap_antes.get("current_player_id") and not getattr(self.game_state, "game_over", False):
            side_nuevo = "player" if self.game_state.current_player_id == 0 else "ai"
            turn_num = getattr(self.game_state, "turn_number", getattr(self.game_state, "turn", 1))
            eventos_a_encolar.extend(
                director.handle_event("on_turn_start", game_state=self.game_state, turn=turn_num, side=side_nuevo)
            )

        if eventos_a_encolar:
            self.tutorial_overlay.enqueue_steps(eventos_a_encolar, on_step_closed=self._al_cerrar_dialogo_tutorial)

    def activar_habilidad_unidad(self, instance=None):
        if not self.is_my_turn():
            print(">> [!] Es el turno del oponente...")
            AudioManager().play_sfx("error1")
            return

        if not self.unidad_seleccionada_coords:
            print(">> [!] Primero selecciona una unidad tuya en el tablero.")
            return

        jugador = self.game_state.get_current_player()
        origen = self.unidad_seleccionada_coords

        accion = Action(player_id=jugador.id, type=ActionType.ACTIVATE_ABILITY, payload={'from': origen})
        if self.aplicar_accion_y_notificar(accion):
            print(f">> Habilidad activada desde {origen}. Selecciona objetivo si es necesario.")
            AudioManager().play_sfx("heal")
        else:
            print(f">> [!] La unidad en {origen} no puede activar habilidad.")
            AudioManager().play_sfx("error1")

        self._completar_ciclo_visual()

        pending = getattr(self.game_state, 'pending_ability', None)
        if pending and pending.get('ability') == 'dante_isabella_mode':
            self._abrir_selector_modo_dante_isabella()

    def _abrir_selector_modo_dante_isabella(self):
        modal = ModalView(size_hint=(0.62, 0.36), auto_dismiss=False)
        box = BoxLayout(orientation='vertical', padding=16, spacing=10)
        box.add_widget(
            Label(
                text="[b]Dante & Isabella (Duales)[/b]\nElige tu modalidad inicial:",
                markup=True,
                halign='center',
                size_hint_y=0.35,
            )
        )
        btn_vel = Button(
            text="Modo Velocidad\n(-2 ATK → 7 | +1 VEL → 3 | RNG 1)",
            background_color=(0.15, 0.55, 0.85, 1),
        )
        btn_rng = Button(
            text="Modo Rango\n(ATK 9 | -1 VEL → 1 | +1 RNG → 2)",
            background_color=(0.75, 0.50, 0.12, 1),
        )
        btn_cancel = Button(
            text="Cancelar",
            size_hint_y=0.25,
            background_color=(0.5, 0.25, 0.25, 1),
        )

        def _elegir(modo):
            modal.dismiss()
            jugador = self.game_state.get_current_player()
            accion = Action(player_id=jugador.id, type=ActionType.RESOLVE_ABILITY, payload={'mode': modo})
            if self.aplicar_accion_y_notificar(accion):
                AudioManager().play_sfx("heal")
            self._completar_ciclo_visual()

        def _cancelar(_inst):
            modal.dismiss()
            self.cancelar_accion()

        btn_vel.bind(on_release=lambda _x: _elegir('velocidad'))
        btn_rng.bind(on_release=lambda _x: _elegir('rango'))
        btn_cancel.bind(on_release=_cancelar)

        fila = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=0.4)
        fila.add_widget(btn_vel)
        fila.add_widget(btn_rng)
        box.add_widget(fila)
        box.add_widget(btn_cancel)
        modal.add_widget(box)
        modal.open()

    def inspeccionar_celda_tablero(self, instance):
        if not self.game_state:
            return
        x, y = instance.coordenadas
        unidad = self.game_state.board.get_unit_at(x, y)
        if unidad:
            ModalDetalleCartaJuego(
                objeto_carta_o_unidad=unidad,
                game_state=self.game_state,
                es_unidad_tablero=True,
            ).open()

    def _cerrar_zoom_carta(self):
        modal = getattr(self, '_zoom_modal', None)
        self._zoom_modal = None
        if modal is not None:
            modal.dismiss()

    def inspeccionar_carta_mano(self, instance):
        if not self.game_state:
            return
        jugador = self.game_state.get_current_player()
        idx = getattr(instance, 'indice_mano', None)
        if idx is None or idx >= len(jugador.hand):
            return

        self._cerrar_zoom_carta()
        carta_obj = jugador.hand[idx]
        costo_eff, tiene_desc = jugador.calcular_costo_efectivo(carta_obj)

        modal = ModalView(
            size_hint=(0.68, 0.86),
            auto_dismiss=True,
            background_color=(0, 0, 0, 0.65),
        )
        zoom_card = CardWidget(
            card_id=getattr(carta_obj, 'id', ''),
            name=getattr(carta_obj, 'name', ''),
            cost=costo_eff,
            rarity=getattr(carta_obj, 'rarity', 'Común'),
            card_type=getattr(carta_obj, 'card_type', 'unit'),
            hp=getattr(carta_obj, 'max_health', getattr(carta_obj, 'health', 0)),
            atk=getattr(carta_obj, 'attack', 0),
            spd=getattr(carta_obj, 'speed', 0),
            rng=getattr(carta_obj, 'range_atk', 1),
            groups=getattr(carta_obj, 'groups', ''),
            ability=getattr(carta_obj, 'description', ''),
            discounted=tiene_desc,
            original_cost=getattr(carta_obj, 'cost', -1),
            mode="full",
        )
        modal.add_widget(zoom_card)
        self._zoom_modal = modal
        modal.bind(on_dismiss=lambda *_: setattr(self, '_zoom_modal', None))
        modal.open()

    def reiniciar_partida(self, instance):
        self._ia_corriendo = False
        self.manager.current = 'selection_screen'

    def volver_al_menu(self):
        self._ia_corriendo = False
        self._detener_timer_online()

        # Si es partida online en curso, notificar rendición al servidor y liberar la sala
        if getattr(self.manager, 'is_online_game', False):
            oc = getattr(self.manager, 'online_controller', None)
            ya_termino = bool(self.game_state and getattr(self.game_state, 'game_over', False))
            if self.game_state:
                self.game_state.game_over = True
            self.manager.is_online_game = False
            if oc:
                oc.on_disconnect = None
                if not ya_termino:
                    try:
                        oc.send_surrender()
                    except Exception:
                        pass
                Clock.schedule_once(lambda dt, c=oc: c.disconnect(), 0.2)

        if hasattr(self, 'tutorial_overlay'):
            self.tutorial_overlay.clear_all()
        settings = getattr(self.manager.app, 'game_settings', None) or {}
        if settings.get('mode') == 'tutorial' and self.manager.has_screen('tutorial_screen'):
            self.manager.current = 'tutorial_screen'
        else:
            self.manager.current = 'menu_screen'