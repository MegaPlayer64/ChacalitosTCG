import json
import os
import threading
import kivy.clock
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp

from src.interfaces.controllers.online_controller import OnlineController, DEFAULT_WS_URL
from src.domain.grid_background import FondoCuadriculado
from src.infrastructure.path_manager import PathManager
from server.cloud_sync import CloudSyncManager


class OnlineLobbyScreen(Screen):
    """
    Lobby Multijugador con soporte para:
    - Competitivo (Ranked por ELO + Temporadas + Leaderboard)
    - Amistoso (Desafío directo a amigos online + Salas privadas con código para cuenta o invitado)
    - Gestión de Amigos (Búsqueda, Solicitudes y Estado en tiempo real)
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        fondo_grilla = FondoCuadriculado(size=self.size)
        self.add_widget(fondo_grilla, index=0)

        self.decks = {}
        self._pending_deck = []
        self._pending_ws_action = None
        self._is_waiting = False
        self._current_tab = "ranked"
        self._active_challenge_popup = None

        self.friends_data = {"friends": [], "incoming_requests": [], "outgoing_requests": []}
        self.search_results = []
        self.leaderboard_data = []
        self.season_info = None
        self.season_stats = None

        # --- CONTROLADOR WEBSOCKET ---
        self.online_controller = OnlineController()
        self._bind_controller_callbacks()

        # --- LAYOUT PRINCIPAL ---
        self.layout_global = BoxLayout(orientation='vertical', padding=[dp(14), dp(10), dp(14), dp(10)], spacing=dp(8))

        # 1. Cabecera y Badge de Temporada
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(48), spacing=dp(10))
        title_box = BoxLayout(orientation='vertical', size_hint_x=0.60, spacing=dp(2))
        lbl_titulo = Label(
            text="[b]LOBBY MULTIJUGADOR[/b]",
            markup=True,
            font_size='18sp',
            color=(0.95, 0.97, 1, 1),
            halign='left',
            valign='middle',
        )
        lbl_titulo.bind(size=lbl_titulo.setter('text_size'))
        self.lbl_estado = Label(
            text="Estado: Desconectado",
            markup=True,
            font_size='12sp',
            color=(0.85, 0.90, 0.96, 1),
            halign='left',
            valign='middle',
        )
        self.lbl_estado.bind(size=self.lbl_estado.setter('text_size'))
        title_box.add_widget(lbl_titulo)
        title_box.add_widget(self.lbl_estado)
        header.add_widget(title_box)

        self.lbl_season_badge = Label(
            text="[b]Temporada:[/b] Modo Invitado\nInicia sesión para Ranked",
            markup=True,
            font_size='11sp',
            color=(0.68, 0.84, 1, 1),
            halign='right',
            valign='middle',
            size_hint_x=0.40,
        )
        self.lbl_season_badge.bind(size=self.lbl_season_badge.setter('text_size'))
        header.add_widget(self.lbl_season_badge)
        self.layout_global.add_widget(header)

        # 2. Barra de Configuración (Servidor / Nombre / Mazo / Conexión / Volver)
        bar_config = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(6))
        self.input_server = TextInput(
            text=OnlineController.build_ws_url(CloudSyncManager.SERVER_URL),
            hint_text="Servidor WS (auto)",
            font_size='11sp',
            multiline=False,
            size_hint_x=0.27,
            readonly=True,
        )
        self.input_name = TextInput(
            text=CloudSyncManager.get_current_user() if CloudSyncManager.is_logged_in() else "Invitado",
            hint_text="Nombre (auto)",
            font_size='11sp',
            multiline=False,
            size_hint_x=0.17,
            readonly=True,
        )
        self.spn_deck = Spinner(
            text="Sin mazos guardados",
            values=[],
            font_size='11sp',
            size_hint_x=0.28,
        )
        self.btn_conectar = Button(
            text="CONECTAR",
            font_size='11sp',
            background_color=(0.18, 0.48, 0.82, 1),
            color=(1, 1, 1, 1),
            size_hint_x=0.15,
        )
        self.btn_conectar.bind(on_release=self.toggle_conexion_manual)

        self.btn_cancelar = Button(
            text="VOLVER",
            font_size='11sp',
            background_color=(0.75, 0.15, 0.15, 1),
            color=(1, 1, 1, 1),
            size_hint_x=0.13,
        )
        self.btn_cancelar.bind(on_release=self.volver_menu)

        bar_config.add_widget(self.input_server)
        bar_config.add_widget(self.input_name)
        bar_config.add_widget(self.spn_deck)
        bar_config.add_widget(self.btn_conectar)
        bar_config.add_widget(self.btn_cancelar)
        self.layout_global.add_widget(bar_config)

        # 3. Pestañas de Navegación
        tab_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(36), spacing=dp(6))
        self.btn_tab_ranked = Button(text="COMPETITIVO (RANKED)", font_size='12sp', bold=True)
        self.btn_tab_friendly = Button(text="AMISTOSO / SALAS", font_size='12sp', bold=True)
        self.btn_tab_friends = Button(text="AMIGOS", font_size='12sp', bold=True)

        self.btn_tab_ranked.bind(on_release=lambda x: self.cambiar_pestana("ranked"))
        self.btn_tab_friendly.bind(on_release=lambda x: self.cambiar_pestana("friendly"))
        self.btn_tab_friends.bind(on_release=lambda x: self.cambiar_pestana("friends"))

        tab_bar.add_widget(self.btn_tab_ranked)
        tab_bar.add_widget(self.btn_tab_friendly)
        tab_bar.add_widget(self.btn_tab_friends)
        self.layout_global.add_widget(tab_bar)

        # 4. Contenedor de Contenido por Pestaña
        self.panel_contenido = BoxLayout(orientation='vertical')
        with self.panel_contenido.canvas.before:
            Color(0.10, 0.12, 0.16, 0.94)
            self._rect_contenido = RoundedRectangle(
                pos=self.panel_contenido.pos,
                size=self.panel_contenido.size,
                radius=[dp(10), dp(10), dp(10), dp(10)],
            )
        self.panel_contenido.bind(
            pos=lambda inst, v: setattr(self._rect_contenido, 'pos', inst.pos),
            size=lambda inst, v: setattr(self._rect_contenido, 'size', inst.size),
        )
        self.layout_global.add_widget(self.panel_contenido)
        self.add_widget(self.layout_global)

        # Preconstruir las 3 vistas de pestañas
        self.tab_ranked_view = self._construir_tab_ranked()
        self.tab_friendly_view = self._construir_tab_friendly()
        self.tab_friends_view = self._construir_tab_friends()

        self.cambiar_pestana("ranked")

    # =========================================================================
    # CALLBACKS DEL CONTROLADOR WEBSOCKET
    # =========================================================================
    def _bind_controller_callbacks(self):
        self.online_controller.on_connected = self._al_conectar
        self.online_controller.on_connect_error = self._al_fallar_conexion
        self.online_controller.on_auth_ok = self._al_autenticar
        self.online_controller.on_auth_error = self._al_fallar_auth
        self.online_controller.on_match_found = self.al_encontrar_partida
        self.online_controller.on_disconnect = self.al_desconectar
        self.online_controller.on_room_created = self._al_crear_sala
        self.online_controller.on_challenge_sent = self._al_enviar_desafio
        self.online_controller.on_challenge_received = self._al_recibir_desafio
        self.online_controller.on_challenge_declined = self._al_rechazar_desafio
        self.online_controller.on_ranked_status = self._al_actualizar_cola_ranked
        self.online_controller.on_wait_cancelled = self._al_cancelar_espera
        self.online_controller.on_error = self._al_recibir_error_ws

    # =========================================================================
    # CONSTRUCCIÓN DE PESTAÑAS
    # =========================================================================
    def _construir_tab_ranked(self):
        root = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))

        top_info = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(46), spacing=dp(8))
        self.lbl_ranked_info = Label(
            text="[b]Temporada Activa[/b]\nInicia sesión para competir por puntos ELO.",
            markup=True,
            font_size='12sp',
            color=(0.92, 0.95, 1, 1),
            halign='left',
            valign='middle',
            size_hint_x=0.52,
        )
        self.lbl_ranked_info.bind(size=self.lbl_ranked_info.setter('text_size'))
        top_info.add_widget(self.lbl_ranked_info)

        self.btn_buscar_ranked = Button(
            text="BUSCAR RANKED",
            font_size='13sp',
            bold=True,
            background_color=(0.15, 0.68, 0.25, 1),
            size_hint_x=0.25,
        )
        self.btn_buscar_ranked.bind(on_release=self.iniciar_busqueda_ranked)

        self.btn_buscar_casual = Button(
            text="CASUAL RÁPIDA",
            font_size='12sp',
            background_color=(0.25, 0.50, 0.78, 1),
            size_hint_x=0.23,
        )
        self.btn_buscar_casual.bind(on_release=self.iniciar_busqueda_casual)

        top_info.add_widget(self.btn_buscar_ranked)
        top_info.add_widget(self.btn_buscar_casual)
        root.add_widget(top_info)

        lb_header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(32), spacing=dp(8))
        lbl_lb = Label(
            text="[b]TOP CLASIFICATORIA DE TEMPORADA[/b]",
            markup=True,
            font_size='13sp',
            color=(1, 0.85, 0.3, 1),
            halign='left',
            valign='middle',
        )
        lbl_lb.bind(size=lbl_lb.setter('text_size'))
        btn_refresh_lb = Button(
            text="Actualizar Top",
            font_size='11sp',
            size_hint_x=None,
            width=dp(116),
            background_color=(0.25, 0.30, 0.40, 1),
        )
        btn_refresh_lb.bind(on_release=lambda x: self.refrescar_competitivo())
        lb_header.add_widget(lbl_lb)
        lb_header.add_widget(btn_refresh_lb)
        root.add_widget(lb_header)

        scroll = ScrollView()
        self.grid_leaderboard = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.grid_leaderboard.bind(minimum_height=self.grid_leaderboard.setter('height'))
        scroll.add_widget(self.grid_leaderboard)
        root.add_widget(scroll)
        return root

    def _construir_tab_friendly(self):
        root = BoxLayout(orientation='horizontal', padding=dp(12), spacing=dp(12))

        # Panel izquierdo: Salas Privadas con código
        panel_salas = BoxLayout(orientation='vertical', spacing=dp(8), size_hint_x=0.45)
        lbl_salas = Label(
            text="[b]SALAS PRIVADAS (Con o sin cuenta)[/b]\nSin impacto en ELO competitivo.",
            markup=True,
            font_size='12sp',
            color=(0.75, 0.90, 1, 1),
            size_hint_y=None,
            height=dp(38),
            halign='left',
            valign='middle',
        )
        lbl_salas.bind(size=lbl_salas.setter('text_size'))
        panel_salas.add_widget(lbl_salas)

        self.btn_crear_sala = Button(
            text="CREAR SALA PRIVADA",
            font_size='13sp',
            bold=True,
            size_hint_y=None,
            height=dp(40),
            background_color=(0.15, 0.65, 0.35, 1),
        )
        self.btn_crear_sala.bind(on_release=self.crear_sala_privada)
        panel_salas.add_widget(self.btn_crear_sala)

        self.lbl_codigo_sala = Label(
            text="Código activo: ---",
            markup=True,
            font_size='15sp',
            color=(1, 0.9, 0.35, 1),
            size_hint_y=None,
            height=dp(30),
        )
        panel_salas.add_widget(self.lbl_codigo_sala)

        join_box = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(6))
        self.input_room_code = TextInput(
            hint_text="Código (ej: A7B2C9)",
            multiline=False,
            font_size='13sp',
            size_hint_x=0.6,
        )
        self.btn_unirse_sala = Button(
            text="UNIRSE",
            font_size='13sp',
            bold=True,
            size_hint_x=0.4,
            background_color=(0.20, 0.50, 0.85, 1),
        )
        self.btn_unirse_sala.bind(on_release=self.unirse_sala_privada)
        join_box.add_widget(self.input_room_code)
        join_box.add_widget(self.btn_unirse_sala)
        panel_salas.add_widget(join_box)

        self.btn_cancelar_espera = Button(
            text="CANCELAR ESPERA",
            font_size='12sp',
            size_hint_y=None,
            height=dp(36),
            background_color=(0.65, 0.22, 0.22, 1),
            disabled=True,
        )
        self.btn_cancelar_espera.bind(on_release=self.cancelar_espera_actual)
        panel_salas.add_widget(self.btn_cancelar_espera)
        panel_salas.add_widget(Label(size_hint_y=1))

        # Panel derecho: Desafiar amigos conectados
        panel_desafios = BoxLayout(orientation='vertical', spacing=dp(6), size_hint_x=0.55)
        hdr = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(32), spacing=dp(8))
        lbl_desafiar = Label(
            text="[b]AMIGOS EN LÍNEA PARA DESAFIAR[/b]",
            markup=True,
            font_size='12sp',
            color=(0.65, 1, 0.75, 1),
            halign='left',
            valign='middle',
        )
        lbl_desafiar.bind(size=lbl_desafiar.setter('text_size'))
        btn_ref = Button(
            text="Actualizar",
            font_size='11sp',
            size_hint_x=None,
            width=dp(96),
            background_color=(0.25, 0.30, 0.40, 1),
        )
        btn_ref.bind(on_release=lambda x: self.refrescar_amigos())
        hdr.add_widget(lbl_desafiar)
        hdr.add_widget(btn_ref)
        panel_desafios.add_widget(hdr)

        scroll_online = ScrollView()
        self.grid_online_friends = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.grid_online_friends.bind(minimum_height=self.grid_online_friends.setter('height'))
        scroll_online.add_widget(self.grid_online_friends)
        panel_desafios.add_widget(scroll_online)

        root.add_widget(panel_salas)
        root.add_widget(panel_desafios)
        return root

    def _construir_tab_friends(self):
        root = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(8))

        # Barra de búsqueda de usuarios
        search_bar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(38), spacing=dp(6))
        self.input_search_user = TextInput(
            hint_text="Buscar jugador por nombre de usuario...",
            multiline=False,
            font_size='12sp',
            size_hint_x=0.66,
        )
        self.input_search_user.bind(on_text_validate=self.buscar_usuarios)
        btn_buscar_usr = Button(
            text="BUSCAR",
            font_size='12sp',
            size_hint_x=0.17,
            background_color=(0.20, 0.50, 0.85, 1),
        )
        btn_buscar_usr.bind(on_release=self.buscar_usuarios)
        btn_refresh_friends = Button(
            text="REFRESCAR",
            font_size='11sp',
            size_hint_x=0.17,
            background_color=(0.25, 0.32, 0.42, 1),
        )
        btn_refresh_friends.bind(on_release=lambda x: self.refrescar_amigos())
        search_bar.add_widget(self.input_search_user)
        search_bar.add_widget(btn_buscar_usr)
        search_bar.add_widget(btn_refresh_friends)
        root.add_widget(search_bar)

        # Dos columnas: Resultados/Solicitudes (izq) y Lista de Amigos (der)
        cols = BoxLayout(orientation='horizontal', spacing=dp(10))

        left_col = BoxLayout(orientation='vertical', spacing=dp(4), size_hint_x=0.48)
        left_col.add_widget(Label(text="[b]Resultados de Búsqueda[/b]", markup=True, font_size='12sp', size_hint_y=None, height=dp(24)))
        scroll_search = ScrollView(size_hint_y=0.48)
        self.grid_search_results = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.grid_search_results.bind(minimum_height=self.grid_search_results.setter('height'))
        scroll_search.add_widget(self.grid_search_results)
        left_col.add_widget(scroll_search)

        left_col.add_widget(Label(text="[b]Solicitudes Recibidas[/b]", markup=True, font_size='12sp', size_hint_y=None, height=dp(24)))
        scroll_req = ScrollView(size_hint_y=0.52)
        self.grid_friend_requests = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.grid_friend_requests.bind(minimum_height=self.grid_friend_requests.setter('height'))
        scroll_req.add_widget(self.grid_friend_requests)
        left_col.add_widget(scroll_req)

        right_col = BoxLayout(orientation='vertical', spacing=dp(4), size_hint_x=0.52)
        right_col.add_widget(Label(text="[b]Mis Amigos (Estado en Vivo)[/b]", markup=True, font_size='12sp', size_hint_y=None, height=dp(24)))
        scroll_friends = ScrollView()
        self.grid_friends_list = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        self.grid_friends_list.bind(minimum_height=self.grid_friends_list.setter('height'))
        scroll_friends.add_widget(self.grid_friends_list)
        right_col.add_widget(scroll_friends)

        cols.add_widget(left_col)
        cols.add_widget(right_col)
        root.add_widget(cols)
        return root

    def cambiar_pestana(self, tab_name: str):
        self._current_tab = tab_name
        self.panel_contenido.clear_widgets()

        active_color = (0.18, 0.55, 0.85, 1)
        inactive_color = (0.25, 0.25, 0.30, 1)
        self.btn_tab_ranked.background_color = active_color if tab_name == "ranked" else inactive_color
        self.btn_tab_friendly.background_color = active_color if tab_name == "friendly" else inactive_color
        self.btn_tab_friends.background_color = active_color if tab_name == "friends" else inactive_color

        if tab_name == "ranked":
            self.panel_contenido.add_widget(self.tab_ranked_view)
        elif tab_name == "friendly":
            self.panel_contenido.add_widget(self.tab_friendly_view)
        else:
            self.panel_contenido.add_widget(self.tab_friends_view)

    # =========================================================================
    # CICLO DE VIDA Y CARGA DE DATOS
    # =========================================================================
    def on_pre_enter(self, *args):
        if self.manager:
            self.manager.is_online_game = False

        self._bind_controller_callbacks()
        self._set_waiting_state(False)
        self.cargar_mazos()

        opciones_mazo = [f"{nombre} ({len(cartas)} cartas)" for nombre, cartas in self.decks.items()]
        self.spn_deck.values = opciones_mazo
        if opciones_mazo:
            if self.spn_deck.text not in opciones_mazo:
                self.spn_deck.text = opciones_mazo[0]
        else:
            self.spn_deck.text = "Sin mazos guardados"

        # Tomar automáticamente la URL del servidor cloud y el usuario registrado
        auto_ws = OnlineController.build_ws_url(CloudSyncManager.SERVER_URL)
        self.input_server.text = auto_ws
        self._sincronizar_url_cloud()

        if CloudSyncManager.is_logged_in():
            self.input_name.text = CloudSyncManager.get_current_user()
            self.input_name.readonly = True
            self.refrescar_competitivo()
            self.refrescar_amigos()
            if not self.online_controller.connected:
                self._conectar_ws()
            else:
                self._actualizar_boton_conexion()
        else:
            self.input_name.readonly = False
            if not self.input_name.text.strip() or self.input_name.text.strip() == "Jugador1":
                self.input_name.text = "Invitado"
            self.lbl_season_badge.text = "[b]Sesión:[/b] Invitado\nSalas privadas disponibles"
            self.lbl_ranked_info.text = "[b]Modo Invitado[/b]\nInicia sesión en el Menú para Ranked y Amigos."
            self.refrescar_leaderboard_solo()
            self._render_friends_ui()
            self._actualizar_boton_conexion()

    def _sincronizar_url_cloud(self):
        server_txt = (self.input_server.text or "").strip() or OnlineController.build_ws_url(CloudSyncManager.SERVER_URL)
        http_url = OnlineController.build_http_url(server_txt)
        CloudSyncManager.set_server_url(http_url)

    def cargar_mazos(self):
        ruta = PathManager.get_user_profile_path()
        if os.path.exists(ruta):
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    perfil = json.load(f)
                    self.decks = perfil.get("decks", {})
            except Exception:
                self.decks = {}
        else:
            self.decks = {}

    def _obtener_mazo_valido(self):
        seleccion = self.spn_deck.text
        if "Sin mazos guardados" in seleccion or "cartas" not in seleccion:
            self.lbl_estado.text = "[color=cc2222]Selecciona un mazo válido (mínimo 40 cartas).[/color]"
            return None
        nombre_mazo = seleccion.split(" (")[0]
        mazo_ids = self.decks.get(nombre_mazo, [])
        if len(mazo_ids) < 40:
            self.lbl_estado.text = "[color=cc2222]Tu mazo debe tener al menos 40 cartas.[/color]"
            return None
        return mazo_ids

    # =========================================================================
    # CONEXIÓN WEBSOCKET
    # =========================================================================
    def toggle_conexion_manual(self, instance):
        if self.online_controller.connected:
            self._set_waiting_state(False)
            self.online_controller.disconnect()
            self._actualizar_boton_conexion()
        else:
            self._pending_ws_action = None
            self._conectar_ws()

    def _conectar_ws(self):
        self._sincronizar_url_cloud()
        server_url = self.input_server.text.strip() or DEFAULT_WS_URL
        nombre = self.input_name.text.strip() or "JugadorAnonimo"
        token = CloudSyncManager.get_auth_token()

        self.lbl_estado.text = "Estado: Conectando al servidor..."
        self.online_controller.connect(server_url, nombre, auth_token=token)

    def _ejecutar_con_conexion(self, action_fn, requiere_auth: bool = False):
        mazo_ids = self._obtener_mazo_valido()
        if mazo_ids is None:
            return
        if requiere_auth and not CloudSyncManager.is_logged_in():
            self.lbl_estado.text = "[color=cc2222]Debes iniciar sesión con tu cuenta para esta acción.[/color]"
            return

        self._pending_deck = mazo_ids
        if self.manager:
            self.manager.local_deck = mazo_ids

        if self.online_controller.connected:
            if requiere_auth and not self.online_controller.authenticated:
                # Esperando AUTH_OK
                self._pending_ws_action = action_fn
                self.lbl_estado.text = "Estado: Validando sesión..."
                return
            action_fn(mazo_ids)
        else:
            self._pending_ws_action = action_fn
            self._conectar_ws()

    def _al_conectar(self):
        self._actualizar_boton_conexion()
        self.lbl_estado.text = "[color=117711]Estado: Conectado al servidor.[/color]"
        if self._pending_ws_action and not CloudSyncManager.get_auth_token():
            fn = self._pending_ws_action
            self._pending_ws_action = None
            fn(self._pending_deck)

    def _al_autenticar(self, msg):
        self.lbl_estado.text = f"[color=117711]Estado: Conectado como {msg.get('username')}[/color]"
        self._actualizar_boton_conexion()
        if self._pending_ws_action:
            fn = self._pending_ws_action
            self._pending_ws_action = None
            fn(self._pending_deck)

    def _al_fallar_auth(self, msg):
        self._pending_ws_action = None
        self.lbl_estado.text = f"[color=cc2222]Auth WS falló: {msg.get('message', 'Token inválido')}[/color]"

    def _al_fallar_conexion(self, error_msg: str):
        self._pending_ws_action = None
        self._set_waiting_state(False)
        self._actualizar_boton_conexion()
        detalle = (error_msg or "desconocido").strip().replace("[", "(").replace("]", ")")[:110]
        self.lbl_estado.text = f"[color=ff6666]Estado: Error WS — {detalle}[/color]"

    def _actualizar_boton_conexion(self):
        if self.online_controller.connected:
            self.btn_conectar.text = "DESCONECTAR"
            self.btn_conectar.background_color = (0.55, 0.35, 0.15, 1)
        else:
            self.btn_conectar.text = "CONECTAR"
            self.btn_conectar.background_color = (0.18, 0.48, 0.82, 1)

    def _set_waiting_state(self, waiting: bool, mode: str = ""):
        self._is_waiting = waiting
        self.btn_cancelar_espera.disabled = not waiting
        if waiting and mode == "ranked":
            self.btn_buscar_ranked.text = "CANCELAR RANKED"
            self.btn_buscar_ranked.background_color = (0.75, 0.2, 0.2, 1)
            self.btn_buscar_casual.disabled = True
        elif waiting and mode == "casual":
            self.btn_buscar_casual.text = "CANCELAR"
            self.btn_buscar_casual.background_color = (0.75, 0.2, 0.2, 1)
            self.btn_buscar_ranked.disabled = True
        else:
            self.btn_buscar_ranked.text = "BUSCAR RANKED"
            self.btn_buscar_ranked.background_color = (0.15, 0.68, 0.25, 1)
            self.btn_buscar_ranked.disabled = False
            self.btn_buscar_casual.text = "CASUAL RÁPIDA"
            self.btn_buscar_casual.background_color = (0.25, 0.50, 0.78, 1)
            self.btn_buscar_casual.disabled = False

    # =========================================================================
    # ACCIONES DE JUEGO: RANKED, CASUAL, SALAS PRIVADAS Y DESAFÍOS
    # =========================================================================
    def iniciar_busqueda_ranked(self, instance):
        if self._is_waiting:
            self.cancelar_espera_actual(instance)
            return

        def _do(deck):
            self._set_waiting_state(True, mode="ranked")
            self.lbl_estado.text = "[color=1155aa]Buscando partida Ranked...[/color]"
            self.online_controller.join_ranked(deck)

        self._ejecutar_con_conexion(_do, requiere_auth=True)

    def iniciar_busqueda_casual(self, instance):
        if self._is_waiting:
            self.cancelar_espera_actual(instance)
            return

        def _do(deck):
            self._set_waiting_state(True, mode="casual")
            self.lbl_estado.text = "[color=1155aa]Buscando oponente casual...[/color]"
            self.online_controller.join_matchmaking(deck)

        self._ejecutar_con_conexion(_do, requiere_auth=False)

    def crear_sala_privada(self, instance):
        def _do(deck):
            self._set_waiting_state(True, mode="room")
            self.lbl_estado.text = "Creando sala privada..."
            self.online_controller.create_room(deck)

        self._ejecutar_con_conexion(_do, requiere_auth=False)

    def unirse_sala_privada(self, instance):
        code = (self.input_room_code.text or "").strip().upper()
        if not code:
            self.lbl_estado.text = "[color=cc2222]Ingresa un código de sala válido.[/color]"
            return

        def _do(deck):
            self.lbl_estado.text = f"Uniéndose a la sala {code}..."
            self.online_controller.join_room(code, deck)

        self._ejecutar_con_conexion(_do, requiere_auth=False)

    def cancelar_espera_actual(self, instance=None):
        if self.online_controller.connected:
            self.online_controller.cancel_wait()
        self._set_waiting_state(False)
        self.lbl_codigo_sala.text = "Código activo: ---"
        self.lbl_estado.text = "Búsqueda o sala cancelada."

    def desafiar_amigo(self, friend_id: int, friend_name: str):
        def _do(deck):
            self.lbl_estado.text = f"Enviando desafío a {friend_name}..."
            self.online_controller.challenge_friend(friend_id, deck)

        self._ejecutar_con_conexion(_do, requiere_auth=True)

    def _al_crear_sala(self, msg):
        code = msg.get("room_code", "---")
        self.lbl_codigo_sala.text = f"Código activo: [b]{code}[/b]"
        self.lbl_estado.text = f"[color=1166aa]Sala privada {code} lista. Comparte el código con tu rival.[/color]"

    def _al_enviar_desafio(self, msg):
        self.lbl_estado.text = "[color=1166aa]Desafío enviado. Esperando respuesta de tu amigo...[/color]"

    def _al_recibir_desafio(self, msg):
        challenge_id = msg.get("challenge_id")
        from_user = msg.get("from_username", "Un amigo")

        if self._active_challenge_popup:
            try:
                self._active_challenge_popup.dismiss()
            except Exception:
                pass

        box = BoxLayout(orientation='vertical', padding=16, spacing=12)
        box.add_widget(Label(
            text=f"[b]{from_user}[/b] te ha desafiado a una partida amistosa.",
            markup=True,
            font_size='16sp',
            halign='center',
        ))
        btns = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=46)
        btn_ok = Button(text="ACEPTAR", background_color=(0.15, 0.7, 0.25, 1), bold=True)
        btn_no = Button(text="RECHAZAR", background_color=(0.75, 0.2, 0.2, 1), bold=True)

        popup = Popup(
            title="Desafío Amistoso Recibido",
            content=box,
            size_hint=(0.55, 0.35),
            auto_dismiss=False,
        )

        def _aceptar(inst):
            mazo_ids = self._obtener_mazo_valido()
            if mazo_ids is None:
                popup.dismiss()
                self.online_controller.decline_challenge(challenge_id)
                return
            self._pending_deck = mazo_ids
            if self.manager:
                self.manager.local_deck = mazo_ids
            self.online_controller.accept_challenge(challenge_id, mazo_ids)
            popup.dismiss()

        def _rechazar(inst):
            self.online_controller.decline_challenge(challenge_id)
            popup.dismiss()

        btn_ok.bind(on_release=_aceptar)
        btn_no.bind(on_release=_rechazar)
        btns.add_widget(btn_ok)
        btns.add_widget(btn_no)
        box.add_widget(btns)

        self._active_challenge_popup = popup
        popup.open()

    def _al_rechazar_desafio(self, msg):
        who = msg.get("by_username", "Tu amigo")
        self.lbl_estado.text = f"[color=aa6600]{who} rechazó el desafío.[/color]"

    def _al_actualizar_cola_ranked(self, msg):
        elapsed = msg.get("elapsed", 0)
        rng = msg.get("search_range", 100)
        elo = msg.get("elo", 1000)
        self.lbl_estado.text = (
            f"[color=1155aa]Cola Ranked: {elapsed}s | Tu ELO: {elo} | Margen: ±{rng}[/color]"
        )

    def _al_cancelar_espera(self, msg):
        self._set_waiting_state(False)
        self.lbl_codigo_sala.text = "Código activo: ---"

    def _al_recibir_error_ws(self, msg):
        self._set_waiting_state(False)
        self.lbl_estado.text = f"[color=cc2222]Aviso: {msg.get('message', 'Error del servidor')}[/color]"

    # =========================================================================
    # TRANSICIÓN A PARTIDA
    # =========================================================================
    def al_encontrar_partida(self, msg):
        self._set_waiting_state(False)
        self.lbl_codigo_sala.text = "Código activo: ---"
        mode = msg.get("match_mode", "casual")
        self.lbl_estado.text = f"¡Partida ({mode}) encontrada contra {msg.get('opponent_name')}!"

        self.manager.online_controller = self.online_controller
        self.manager.online_role = msg.get("player_role")
        self.manager.online_opponent = msg.get("opponent_name")
        self.manager.opponent_deck = msg.get("opponent_deck", [])
        self.manager.online_seed = msg.get("seed", 0)
        self.manager.online_match_mode = mode
        self.manager.is_online_game = True

        kivy.clock.Clock.schedule_once(lambda dt: self.ir_a_juego(), 0.75)

    def ir_a_juego(self):
        self.manager.current = 'game_screen'

    def al_desconectar(self, msg=None):
        self._set_waiting_state(False)
        self._actualizar_boton_conexion()
        self.lbl_estado.text = "Estado: Desconectado."

    def volver_menu(self, instance):
        self._set_waiting_state(False)
        if self.online_controller.connected:
            self.online_controller.disconnect()
        if self.manager:
            self.manager.is_online_game = False
            self.manager.current = 'menu_screen'
        self.lbl_estado.text = "Estado: Desconectado."
        self._actualizar_boton_conexion()

    # =========================================================================
    # ENDPOINTS REST (TEMPORADA / LEADERBOARD / AMIGOS) EN HILOS SECUNDARIOS
    # =========================================================================
    def refrescar_competitivo(self):
        self._sincronizar_url_cloud()

        def _worker():
            season_res = CloudSyncManager.get_current_season() if CloudSyncManager.is_logged_in() else None
            lb_res = CloudSyncManager.get_leaderboard(limit=50)

            def _apply(dt):
                if season_res and season_res.get("success"):
                    self.season_info = season_res.get("season")
                    self.season_stats = season_res.get("stats")
                    s_name = self.season_info.get("nombre", "Temporada")
                    elo = self.season_stats.get("elo", 1000)
                    rango = self.season_stats.get("rango", "Bronce")
                    wins = self.season_stats.get("wins", 0)
                    losses = self.season_stats.get("losses", 0)
                    pos = self.season_stats.get("rank_pos", "-")

                    self.lbl_season_badge.text = (
                        f"[b]{s_name}[/b]\n"
                        f"Rango: [b]{rango}[/b] ({elo} ELO | #{pos})"
                    )
                    self.lbl_ranked_info.text = (
                        f"[b]{s_name}[/b]\n"
                        f"Rango: [color=ffd700][b]{rango}[/b][/color]  |  ELO: [b]{elo}[/b]  |  "
                        f"Puesto: #{pos}  |  V/D: {wins}/{losses}"
                    )

                if lb_res and lb_res.get("success"):
                    self.leaderboard_data = lb_res.get("leaderboard", [])
                self._render_leaderboard()

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def refrescar_leaderboard_solo(self):
        self._sincronizar_url_cloud()

        def _worker():
            lb_res = CloudSyncManager.get_leaderboard(limit=50)

            def _apply(dt):
                if lb_res and lb_res.get("success"):
                    self.leaderboard_data = lb_res.get("leaderboard", [])
                self._render_leaderboard()

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def _render_leaderboard(self):
        self.grid_leaderboard.clear_widgets()
        if not self.leaderboard_data:
            self.grid_leaderboard.add_widget(Label(
                text="Sin registros en la temporada o servidor no disponible.",
                size_hint_y=None,
                height=34,
                color=(0.75, 0.75, 0.75, 1),
            ))
            return

        for row in self.leaderboard_data:
            item = Label(
                text=(
                    f"[b]#{row.get('rank_pos')}[/b]  {row.get('username')}  —  "
                    f"[color=ffd700]{row.get('rango')}[/color] ({row.get('elo')} ELO)  |  "
                    f"V: {row.get('wins')} / D: {row.get('losses')}"
                ),
                markup=True,
                font_size='14sp',
                size_hint_y=None,
                height=30,
                halign='left',
                valign='middle',
                color=(0.92, 0.95, 1, 1),
            )
            item.bind(size=item.setter('text_size'))
            self.grid_leaderboard.add_widget(item)

    def refrescar_amigos(self):
        if not CloudSyncManager.is_logged_in():
            return
        self._sincronizar_url_cloud()

        def _worker():
            res = CloudSyncManager.get_friends()

            def _apply(dt):
                if res.get("success"):
                    self.friends_data = {
                        "friends": res.get("friends", []),
                        "incoming_requests": res.get("incoming_requests", []),
                        "outgoing_requests": res.get("outgoing_requests", []),
                    }
                    self._render_friends_ui()
                else:
                    self.lbl_estado.text = f"[color=cc2222]{res.get('error', 'Error cargando amigos')}[/color]"

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def buscar_usuarios(self, instance=None):
        if not CloudSyncManager.is_logged_in():
            self.lbl_estado.text = "[color=cc2222]Inicia sesión para buscar amigos.[/color]"
            return
        q = (self.input_search_user.text or "").strip()
        if not q:
            return
        self._sincronizar_url_cloud()

        def _worker():
            res = CloudSyncManager.search_users(q)

            def _apply(dt):
                if res.get("success"):
                    self.search_results = res.get("users", [])
                    self._render_search_results()
                else:
                    self.lbl_estado.text = f"[color=cc2222]{res.get('error', 'Error buscando usuarios')}[/color]"

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def enviar_solicitud_amigo(self, target_uid: int):
        self._sincronizar_url_cloud()

        def _worker():
            res = CloudSyncManager.send_friend_request(friend_id=target_uid)

            def _apply(dt):
                if res.get("success"):
                    self.lbl_estado.text = f"[color=117711]{res.get('message', 'Solicitud enviada')}[/color]"
                    self.buscar_usuarios()
                    self.refrescar_amigos()
                else:
                    self.lbl_estado.text = f"[color=cc2222]{res.get('error', 'No se pudo enviar solicitud')}[/color]"

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def responder_solicitud(self, friendship_id: int, action: str):
        self._sincronizar_url_cloud()

        def _worker():
            res = CloudSyncManager.respond_friend_request(friendship_id, action)

            def _apply(dt):
                if res.get("success"):
                    self.lbl_estado.text = f"[color=117711]{res.get('message', 'Actualizado')}[/color]"
                    self.refrescar_amigos()
                else:
                    self.lbl_estado.text = f"[color=cc2222]{res.get('error', 'Error respondiendo solicitud')}[/color]"

            kivy.clock.Clock.schedule_once(_apply, 0)

        threading.Thread(target=_worker, daemon=True).start()

    def _render_search_results(self):
        self.grid_search_results.clear_widgets()
        if not self.search_results:
            self.grid_search_results.add_widget(Label(
                text="No se encontraron usuarios.",
                size_hint_y=None,
                height=30,
                color=(0.75, 0.75, 0.75, 1),
            ))
            return

        for u in self.search_results:
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=34, spacing=6)
            lbl = Label(text=u["username"], font_size='14sp', halign='left', valign='middle')
            lbl.bind(size=lbl.setter('text_size'))
            row.add_widget(lbl)

            status = u.get("friendship_status")
            if status == "accepted":
                btn = Button(text="Amigos", size_hint_x=None, width=95, disabled=True)
            elif status == "pending_sent":
                btn = Button(text="Pendiente", size_hint_x=None, width=95, disabled=True)
            elif status == "pending_received":
                fid = u.get("friendship_id")
                btn = Button(text="Aceptar", size_hint_x=None, width=95, background_color=(0.15, 0.7, 0.25, 1))
                btn.bind(on_release=lambda x, f=fid: self.responder_solicitud(f, "accept"))
            else:
                uid = u["id"]
                btn = Button(text="AGREGAR", size_hint_x=None, width=95, background_color=(0.2, 0.55, 0.85, 1))
                btn.bind(on_release=lambda x, target=uid: self.enviar_solicitud_amigo(target))

            row.add_widget(btn)
            self.grid_search_results.add_widget(row)

    def _render_friends_ui(self):
        self.grid_friend_requests.clear_widgets()
        self.grid_friends_list.clear_widgets()
        self.grid_online_friends.clear_widgets()

        incoming = self.friends_data.get("incoming_requests", [])
        if not incoming:
            self.grid_friend_requests.add_widget(Label(
                text="Sin solicitudes pendientes.",
                size_hint_y=None,
                height=28,
                color=(0.7, 0.7, 0.7, 1),
            ))
        else:
            for req in incoming:
                row = BoxLayout(orientation='horizontal', size_hint_y=None, height=34, spacing=4)
                lbl = Label(text=req["username"], font_size='14sp', halign='left', valign='middle')
                lbl.bind(size=lbl.setter('text_size'))
                fid = req["friendship_id"]
                b_ok = Button(text="OK", size_hint_x=None, width=54, background_color=(0.15, 0.7, 0.25, 1))
                b_no = Button(text="X", size_hint_x=None, width=44, background_color=(0.75, 0.2, 0.2, 1))
                b_ok.bind(on_release=lambda x, f=fid: self.responder_solicitud(f, "accept"))
                b_no.bind(on_release=lambda x, f=fid: self.responder_solicitud(f, "reject"))
                row.add_widget(lbl)
                row.add_widget(b_ok)
                row.add_widget(b_no)
                self.grid_friend_requests.add_widget(row)

        friends = self.friends_data.get("friends", [])
        if not friends:
            msg = "Inicia sesión para ver tus amigos." if not CloudSyncManager.is_logged_in() else "Aún no tienes amigos agregados."
            self.grid_friends_list.add_widget(Label(text=msg, size_hint_y=None, height=30, color=(0.7, 0.7, 0.7, 1)))
            self.grid_online_friends.add_widget(Label(text=msg, size_hint_y=None, height=30, color=(0.7, 0.7, 0.7, 1)))
            return

        online_count = 0
        for fr in friends:
            uid = fr["user_id"]
            uname = fr["username"]
            is_online = fr.get("online", False)
            in_game = fr.get("in_game", False)
            rango = fr.get("rango", "Bronce")
            elo = fr.get("elo", 1000)

            estado_txt = "[color=ffbb33]En partida[/color]" if in_game else ("[color=44ff66]En línea[/color]" if is_online else "[color=888888]Desconectado[/color]")

            # Fila en pestaña Amigos
            row_f = BoxLayout(orientation='horizontal', size_hint_y=None, height=36, spacing=6)
            lbl_f = Label(
                text=f"[b]{uname}[/b] ({rango} {elo}) — {estado_txt}",
                markup=True,
                font_size='13sp',
                halign='left',
                valign='middle',
            )
            lbl_f.bind(size=lbl_f.setter('text_size'))
            row_f.add_widget(lbl_f)

            btn_des = Button(
                text="DESAFIAR",
                size_hint_x=None,
                width=95,
                disabled=(not is_online or in_game),
                background_color=(0.15, 0.65, 0.35, 1) if (is_online and not in_game) else (0.3, 0.3, 0.3, 1),
            )
            btn_des.bind(on_release=lambda x, f=uid, n=uname: self.desafiar_amigo(f, n))
            row_f.add_widget(btn_des)
            self.grid_friends_list.add_widget(row_f)

            # Fila en pestaña Amistoso (solo online)
            if is_online:
                online_count += 1
                row_o = BoxLayout(orientation='horizontal', size_hint_y=None, height=38, spacing=6)
                lbl_o = Label(
                    text=f"[b]{uname}[/b] — {estado_txt}",
                    markup=True,
                    font_size='14sp',
                    halign='left',
                    valign='middle',
                )
                lbl_o.bind(size=lbl_o.setter('text_size'))
                btn_o = Button(
                    text="DESAFIAR",
                    size_hint_x=None,
                    width=105,
                    disabled=in_game,
                    background_color=(0.15, 0.65, 0.35, 1) if not in_game else (0.35, 0.35, 0.35, 1),
                )
                btn_o.bind(on_release=lambda x, f=uid, n=uname: self.desafiar_amigo(f, n))
                row_o.add_widget(lbl_o)
                row_o.add_widget(btn_o)
                self.grid_online_friends.add_widget(row_o)

        if online_count == 0:
            self.grid_online_friends.add_widget(Label(
                text="Ningún amigo conectado por ahora.",
                size_hint_y=None,
                height=30,
                color=(0.7, 0.7, 0.7, 1),
            ))
