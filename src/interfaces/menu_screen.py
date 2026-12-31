import os
import re
import secrets
import threading
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput

from server.cloud_sync import CloudSyncManager
from src.domain.audio_manager import AudioManager
from src.domain.grid_background import FondoCuadriculado
from src.infrastructure.path_manager import PathManager
from src.interfaces.widgets.dialogue_overlay import DialogueOverlay

_USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,24}$")


def resolver_logo_seguro() -> str | None:
    """Busca el archivo BetaLogo.png en las rutas conocidas de assets."""
    candidatos = [
        PathManager.get_asset_path('images/BetaLogo.png'),
        PathManager.get_asset_path('src/images/BetaLogo.png'),
        PathManager.get_asset_path('art/BetaLogo.png'),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta
    return None


class MenuPrincipal(Screen):
    def __init__(self, **kwargs):
        print("   [MenuPrincipal] -> Inicio __init__")
        super().__init__(**kwargs)
        self.menu_jugar_abierto = False
        self._season_rewards_checked_for_user = None
        self._first_run_prompted = False
        self._calendar_checked_this_run = False
        self._popup_onboarding = None
        self._popup_recompensa_temp = None
        self._popup_calendario_auto = None

        # Layout principal de toda la pantalla (Vertical)
        layout_global = BoxLayout(orientation='vertical', padding=[dp(16), dp(10), dp(16), dp(10)], spacing=dp(8))

        # Fondo cuadriculado interactivo
        fondo_grilla = FondoCuadriculado()
        self.add_widget(fondo_grilla, index=0)

        # =====================================================================
        # 1. BARRA SUPERIOR: ICONOS DE PROGRESO (IZQ) + CUENTA CLOUD (DER)
        # =====================================================================
        barra_superior = BoxLayout(
            orientation='horizontal',
            size_hint_y=None,
            height=dp(48),
            spacing=dp(8),
        )

        # -- Grupo Izquierdo: Accesos rápidos compactos por icono --
        layout_iconos_rapidos = BoxLayout(
            orientation='horizontal',
            size_hint_x=None,
            width=dp(260),
            spacing=dp(6),
        )

        btn_misiones = Button(
            text="📋\n[size=10sp]Misiones[/size]",
            markup=True,
            font_size='14sp',
            halign='center',
            valign='middle',
            background_color=(0.18, 0.52, 0.74, 1),
        )
        btn_pase = Button(
            text="🏆\n[size=10sp]Pase[/size]",
            markup=True,
            font_size='14sp',
            halign='center',
            valign='middle',
            background_color=(0.82, 0.52, 0.12, 1),
        )
        self.btn_calendario = Button(
            text="📅\n[size=10sp]Calendario[/size]",
            markup=True,
            font_size='14sp',
            halign='center',
            valign='middle',
            background_color=(0.22, 0.55, 0.35, 1),
        )

        btn_misiones.bind(on_release=lambda x: self.cambiar_pantalla('missions_screen'))
        btn_pase.bind(on_release=lambda x: self.cambiar_pantalla('battle_pass'))
        self.btn_calendario.bind(on_release=lambda x: self.cambiar_pantalla('calendar_screen'))

        layout_iconos_rapidos.add_widget(btn_misiones)
        layout_iconos_rapidos.add_widget(btn_pase)
        layout_iconos_rapidos.add_widget(self.btn_calendario)
        barra_superior.add_widget(layout_iconos_rapidos)

        # -- Grupo Derecho: Estado Cloud / Sesión --
        self.layout_auth = BoxLayout(
            orientation='horizontal',
            spacing=dp(8),
            padding=[0, dp(4), 0, dp(4)],
        )

        self.lbl_auth_status = Label(
            text="⚪ Modo Local",
            markup=True,
            font_size='12sp',
            halign='right',
            valign='middle',
        )
        self.lbl_auth_status.bind(size=self.lbl_auth_status.setter('text_size'))

        self.btn_auth_action = Button(
            text="🔑 Iniciar Sesión",
            font_size='12sp',
            size_hint=(None, None),
            size=(dp(140), dp(40)),
            background_color=(0.2, 0.5, 0.8, 1),
        )
        self.btn_auth_action.bind(on_release=self.accion_auth_boton)

        self.btn_account_manage = Button(
            text="⚙️",
            font_size='14sp',
            size_hint=(None, None),
            size=(dp(40), dp(40)),
            background_color=(0.3, 0.35, 0.4, 1),
        )
        self.btn_account_manage.bind(on_release=lambda x: self.cambiar_pantalla('login_screen'))

        self.layout_auth.add_widget(self.lbl_auth_status)
        self.layout_auth.add_widget(self.btn_auth_action)
        self.layout_auth.add_widget(self.btn_account_manage)
        barra_superior.add_widget(self.layout_auth)

        layout_global.add_widget(barra_superior)

        # =====================================================================
        # 2. LOGO CON CARGA DEFENSIVA
        # =====================================================================
        ruta_logo = resolver_logo_seguro()
        if ruta_logo:
            imagen_logo = Image(
                source=ruta_logo,
                size_hint_y=0.28,
                allow_stretch=True,
                keep_ratio=True,
            )
            layout_global.add_widget(imagen_logo)
        else:
            print("   [MenuPrincipal] Advertencia: 'images/BetaLogo.png' no encontrado. Usando título de texto.")
            lbl_titulo_fallback = Label(
                text="[b]CHACALITOS TCG[/b]",
                markup=True,
                font_size='32sp',
                size_hint_y=0.23,
                color=(0.9, 0.8, 0.2, 1),
            )
            layout_global.add_widget(lbl_titulo_fallback)

        # =====================================================================
        # 3. ZONA CENTRAL: MENÚ PRINCIPAL + SUBMENÚ LATERAL DE MODOS DE JUEGO
        # =====================================================================
        zona_central = BoxLayout(
            orientation='horizontal',
            spacing=18,
            size_hint_y=0.64,
        )

        # Espaciador izquierdo dinámico (centra el menú cuando el submenú está cerrado)
        self.espaciador_izq = BoxLayout(size_hint_x=0.26)
        zona_central.add_widget(self.espaciador_izq)

        # -- Columna Principal de Navegación (6 botones limpios) --
        self.panel_principal = BoxLayout(
            orientation='vertical',
            spacing=dp(7),
            size_hint_x=0.48,
        )

        self.btn_jugar_principal = Button(
            text="⚔️  JUGAR   ▸",
            font_size='16sp',
            bold=True,
            size_hint_y=None,
            height=dp(44),
            background_color=(0.20, 0.58, 0.88, 1),
        )
        self.btn_tutorial_principal = Button(
            text="🎓  TUTORIAL (Lección 0/4)",
            font_size='13sp',
            bold=True,
            size_hint_y=None,
            height=dp(40),
            background_color=(0.16, 0.62, 0.46, 1),
        )
        self.btn_mazos = Button(
            text="🃏  COLECCIÓN Y MAZOS",
            font_size='13sp',
            size_hint_y=None,
            height=dp(40),
        )
        self.btn_gacha = Button(
            text="🛒  TIENDA / BANNERS",
            font_size='13sp',
            size_hint_y=None,
            height=dp(40),
        )
        btn_opciones = Button(
            text="⚙️  OPCIONES",
            font_size='13sp',
            size_hint_y=None,
            height=dp(38),
        )
        btn_salir = Button(
            text="🚪  SALIR",
            font_size='13sp',
            size_hint_y=None,
            height=dp(36),
            background_color=(0.55, 0.22, 0.22, 1),
        )

        self.btn_jugar_principal.bind(on_release=self.toggle_panel_jugar)
        self.btn_tutorial_principal.bind(on_release=lambda x: self.cambiar_pantalla('tutorial_screen'))
        self.btn_mazos.bind(on_release=lambda x: self.cambiar_pantalla('inventory_screen'))
        self.btn_gacha.bind(on_release=lambda x: self.cambiar_pantalla('banner_screen'))
        btn_opciones.bind(on_release=lambda x: self.cambiar_pantalla('options_screen'))
        btn_salir.bind(on_release=self.cerrar_aplicacion)

        self.panel_principal.add_widget(self.btn_jugar_principal)
        self.panel_principal.add_widget(self.btn_tutorial_principal)
        self.panel_principal.add_widget(self.btn_mazos)
        self.panel_principal.add_widget(self.btn_gacha)
        self.panel_principal.add_widget(btn_opciones)
        self.panel_principal.add_widget(btn_salir)
        self.panel_principal.add_widget(BoxLayout())  # Empuja los botones hacia arriba ordenadamente
        zona_central.add_widget(self.panel_principal)

        # -- Panel Lateral Desplegable: Selección de Modo de Juego --
        self.panel_modos = BoxLayout(
            orientation='vertical',
            spacing=10,
            padding=[14, 12, 14, 12],
            size_hint_x=0.001,
            opacity=0.0,
            disabled=True,
        )
        with self.panel_modos.canvas.before:
            Color(0.10, 0.13, 0.20, 0.92)
            self._bg_modos = RoundedRectangle(pos=self.panel_modos.pos, size=self.panel_modos.size, radius=[12])
        self.panel_modos.bind(
            pos=lambda inst, val: setattr(self._bg_modos, 'pos', val),
            size=lambda inst, val: setattr(self._bg_modos, 'size', val),
        )

        # Cabecera del submenú lateral
        cabecera_modos = BoxLayout(orientation='horizontal', size_hint_y=None, height=32)
        lbl_modos = Label(
            text="[b]ELIGE MODO DE JUEGO[/b]",
            markup=True,
            font_size='14sp',
            color=(0.55, 0.82, 1.0, 1),
            halign='left',
            valign='middle',
        )
        lbl_modos.bind(size=lbl_modos.setter('text_size'))

        btn_cerrar_modos = Button(
            text="✕",
            font_size='14sp',
            size_hint=(None, None),
            size=(32, 30),
            background_color=(0.45, 0.25, 0.25, 1),
        )
        btn_cerrar_modos.bind(on_release=lambda x: self.cerrar_panel_jugar())

        cabecera_modos.add_widget(lbl_modos)
        cabecera_modos.add_widget(btn_cerrar_modos)
        self.panel_modos.add_widget(cabecera_modos)

        # Tarjetas de los modos de juego (incluye Tutorial junto a Torre Arcade)
        modos = [
            (
                "🎮  PARTIDA LOCAL\n[size=11sp][color=CFD8DC]Duelo rápido vs IA o 2 jugadores locales[/color][/size]",
                (0.18, 0.48, 0.72, 1),
                'selection_screen',
                None,
            ),
            (
                "🌐  MULTIJUGADOR ONLINE\n[size=11sp][color=CFD8DC]Salas en red contra otros jugadores[/color][/size]",
                (0.18, 0.58, 0.46, 1),
                'online_lobby_screen',
                None,
            ),
            (
                "🗼  TORRE ARCADE\n[size=11sp][color=CFD8DC]Desafío escalonado piso por piso[/color][/size]",
                (0.54, 0.30, 0.68, 1),
                'arcade_screen',
                'arcade',
            ),
            (
                "🎓  TUTORIAL (Lección 0/4)\n[size=11sp][color=CFD8DC]Aprende combate y economía con Dante[/color][/size]",
                (0.16, 0.62, 0.46, 1),
                'tutorial_screen',
                'tutorial',
            ),
        ]

        self.btn_tutorial_modo = None
        self.btn_arcade_modo = None
        for texto_modo, color_btn, pantalla_destino, ref_key in modos:
            btn_modo = Button(
                text=texto_modo,
                markup=True,
                font_size='13sp',
                bold=True,
                size_hint_y=None,
                height=48,
                halign='left',
                valign='middle',
                padding=[12, 0],
                background_color=color_btn,
            )
            btn_modo.bind(size=btn_modo.setter('text_size'))
            btn_modo.bind(on_release=lambda inst, p=pantalla_destino: self.cambiar_pantalla(p))
            if ref_key == 'tutorial':
                self.btn_tutorial_modo = btn_modo
            elif ref_key == 'arcade':
                self.btn_arcade_modo = btn_modo
            self.panel_modos.add_widget(btn_modo)

        self.panel_modos.add_widget(BoxLayout())  # Espaciador inferior interno
        zona_central.add_widget(self.panel_modos)

        # Espaciador derecho dinámico
        self.espaciador_der = BoxLayout(size_hint_x=0.26)
        zona_central.add_widget(self.espaciador_der)

        layout_global.add_widget(zona_central)

        # =====================================================================
        # 4. FOOTER CON VERSIÓN + OVERLAY DE TUTORIAL
        # =====================================================================
        lbl_footer = Label(text="xXmegaplayer64Xx - 2026", font_size='12sp', size_hint_y=None, height=22)
        layout_global.add_widget(lbl_footer)

        root_float = FloatLayout()
        root_float.add_widget(layout_global)
        self.tutorial_overlay = DialogueOverlay(
            default_anchor="bottom",
            highlight_resolver=self._resolver_highlight_tutorial,
        )
        root_float.add_widget(self.tutorial_overlay)
        self.add_widget(root_float)
        print("   [MenuPrincipal] -> Fin __init__ OK")

    def _resolver_highlight_tutorial(self, key: str):
        if key == "shop_btn":
            return self.btn_gacha
        if key == "collection_btn":
            return self.btn_mazos
        if key == "deckbuilder_btn":
            return self.btn_mazos
        if key == "tutorial_btn":
            return self.btn_tutorial_principal
        return None

    # -------------------------------------------------------------------------
    # CONTROL DEL SUBMENÚ LATERAL DE MODOS DE JUEGO
    # -------------------------------------------------------------------------
    def toggle_panel_jugar(self, _instance=None):
        if self.menu_jugar_abierto:
            self.cerrar_panel_jugar()
        else:
            self.abrir_panel_jugar()

    def abrir_panel_jugar(self):
        self.menu_jugar_abierto = True
        self.btn_jugar_principal.text = "⚔️  JUGAR   ◂"
        self.btn_jugar_principal.background_color = (0.26, 0.68, 0.96, 1)
        self.panel_modos.disabled = False

        Animation.cancel_all(self.espaciador_izq, 'size_hint_x')
        Animation.cancel_all(self.espaciador_der, 'size_hint_x')
        Animation.cancel_all(self.panel_principal, 'size_hint_x')
        Animation.cancel_all(self.panel_modos, 'size_hint_x', 'opacity')

        Animation(size_hint_x=0.05, duration=0.20, t='out_quad').start(self.espaciador_izq)
        Animation(size_hint_x=0.42, duration=0.20, t='out_quad').start(self.panel_principal)
        Animation(size_hint_x=0.48, opacity=1.0, duration=0.22, t='out_quad').start(self.panel_modos)
        Animation(size_hint_x=0.05, duration=0.20, t='out_quad').start(self.espaciador_der)

    def cerrar_panel_jugar(self, instantaneo=False):
        self.menu_jugar_abierto = False
        self.btn_jugar_principal.text = "⚔️  JUGAR   ▸"
        self.btn_jugar_principal.background_color = (0.20, 0.58, 0.88, 1)
        self.panel_modos.disabled = True

        Animation.cancel_all(self.espaciador_izq, 'size_hint_x')
        Animation.cancel_all(self.espaciador_der, 'size_hint_x')
        Animation.cancel_all(self.panel_principal, 'size_hint_x')
        Animation.cancel_all(self.panel_modos, 'size_hint_x', 'opacity')

        if instantaneo:
            self.espaciador_izq.size_hint_x = 0.26
            self.panel_principal.size_hint_x = 0.48
            self.panel_modos.size_hint_x = 0.001
            self.panel_modos.opacity = 0.0
            self.espaciador_der.size_hint_x = 0.26
        else:
            Animation(size_hint_x=0.26, duration=0.18, t='out_quad').start(self.espaciador_izq)
            Animation(size_hint_x=0.48, duration=0.18, t='out_quad').start(self.panel_principal)
            Animation(size_hint_x=0.001, opacity=0.0, duration=0.16, t='out_quad').start(self.panel_modos)
            Animation(size_hint_x=0.26, duration=0.18, t='out_quad').start(self.espaciador_der)

    # -------------------------------------------------------------------------
    # NAVEGACIÓN Y CICLO DE VIDA
    # -------------------------------------------------------------------------
    def cerrar_aplicacion(self, _instance):
        from kivy.app import App
        App.get_running_app().stop()

    def cambiar_pantalla(self, nombre_pantalla):
        if hasattr(self, 'tutorial_overlay'):
            self.tutorial_overlay.clear_all()
        self.manager.current = nombre_pantalla

    def on_enter(self):
        print("   [MenuPrincipal] -> Entrando a pantalla (on_enter)")
        self.cerrar_panel_jugar(instantaneo=True)
        Clock.schedule_once(lambda dt: self._iniciar_bgm_seguro(), 0.1)
        self.actualizar_estado_auth()
        self.actualizar_boton_calendario()
        self.actualizar_boton_tutorial()
        Clock.schedule_once(self._verificar_interludio_tutorial, 0.25)
        Clock.schedule_once(self._verificar_calendario_auto, 0.35)
        Clock.schedule_once(self._verificar_primera_vez_y_temporada, 0.45)

    def actualizar_boton_tutorial(self):
        try:
            from src.domain.tutorial_manager import TutorialManager
            done = TutorialManager.get_completed_lessons_count()
            stage = TutorialManager.get_interlude_stage()
            if done >= 4:
                self.btn_tutorial_principal.text = "🎓  TUTORIAL (4/4 ✓)"
                self.btn_tutorial_principal.background_color = (0.18, 0.55, 0.34, 1)
            elif stage != "none":
                self.btn_tutorial_principal.text = f"🎓  TUTORIAL (Lección {done}/4 · Interludio)"
                self.btn_tutorial_principal.background_color = (0.82, 0.54, 0.14, 1)
            else:
                self.btn_tutorial_principal.text = f"🎓  TUTORIAL (Lección {done}/4)"
                self.btn_tutorial_principal.background_color = (0.16, 0.62, 0.46, 1)

            if getattr(self, 'btn_tutorial_modo', None):
                self.btn_tutorial_modo.text = (
                    f"🎓  TUTORIAL (Lección {done}/4)\n"
                    "[size=11sp][color=CFD8DC]Aprende combate y economía con Dante[/color][/size]"
                )
        except Exception as e:
            print(f">> [MenuPrincipal] Advertencia al actualizar botón de tutorial: {e}")

    def _verificar_interludio_tutorial(self, _dt):
        try:
            from src.domain.tutorial_manager import TutorialManager
            self.tutorial_overlay.clear_all()
            stage = TutorialManager.get_interlude_stage()
            if stage == "none":
                return

            interlude = TutorialManager.get_interlude_config()
            if stage == "shop":
                node = interlude.get("shop_intro")
                if node:
                    self.tutorial_overlay.enqueue_step(
                        node,
                        on_step_closed=lambda _sid, _n: TutorialManager.mark_step_completed("interlude_intro_seen"),
                    )
            elif stage == "collection":
                self.tutorial_overlay.enqueue_step({
                    "step_id": "interlude_goto_collection",
                    "speaker": "Dante",
                    "speaker_card_id": 7,
                    "highlight": ["collection_btn"],
                    "lines": [
                        "Ya tienes tu Esencia de regalo. Entra a [b]COLECCIÓN Y MAZOS[/b] y busca a [b]Margarita (Vintage)[/b] (#56) para fabricar sus 4 copias."
                    ],
                })
            elif stage == "deckbuilder":
                node = interlude.get("deckbuilder_intro")
                if node:
                    cloned = dict(node)
                    cloned["highlight"] = ["deckbuilder_btn", "tutorial_btn"]
                    self.tutorial_overlay.enqueue_step(
                        cloned,
                        on_step_closed=lambda _sid, _n: TutorialManager.mark_step_completed("interlude_deckbuilder"),
                    )
        except Exception as e:
            print(f">> [MenuPrincipal] Advertencia en interludio de tutorial: {e}")

    def actualizar_boton_calendario(self):
        """Actualiza el icono y color del botón del calendario si hay recompensa diaria pendiente."""
        try:
            from src.domain.weekly_calendar_manager import WeeklyCalendarManager
            wcm = WeeklyCalendarManager()
            if wcm.can_claim_today():
                st = wcm.get_status()
                day = st.get("current_day", 1)
                self.btn_calendario.text = f"🎁\n[size=10sp][b]¡Día {day}![/b][/size]"
                self.btn_calendario.background_color = (0.15, 0.80, 0.35, 1)
            else:
                self.btn_calendario.text = "📅\n[size=10sp]Calendario[/size]"
                self.btn_calendario.background_color = (0.22, 0.55, 0.35, 1)
        except Exception as e:
            print(f">> [MenuPrincipal] Advertencia al actualizar botón de calendario: {e}")

    def _iniciar_bgm_seguro(self):
        try:
            AudioManager().play_bgm('titanicmonarch.ogg')
        except Exception as e:
            print(f"   [Audio Warning] No se pudo reproducir BGM: {e}")

    def actualizar_estado_auth(self):
        """Actualiza el indicador visual superior según si hay sesión en la nube o no."""
        if CloudSyncManager.is_logged_in():
            usuario = CloudSyncManager.get_current_user()
            self.lbl_auth_status.text = f"[color=00ff88]🟢 Conectado:[/color] [b]{usuario}[/b]"
            self.btn_auth_action.text = "☁️ Sincronizar"
            self.btn_auth_action.background_color = (0.2, 0.65, 0.4, 1)
            self.btn_account_manage.opacity = 1.0
            self.btn_account_manage.disabled = False
        else:
            self.lbl_auth_status.text = "[color=aaaaaa]⚪ Modo Local[/color]"
            self.btn_auth_action.text = "🔑 Iniciar Sesión"
            self.btn_auth_action.background_color = (0.2, 0.5, 0.8, 1)
            self.btn_account_manage.opacity = 0.0
            self.btn_account_manage.disabled = True

    def accion_auth_boton(self, _instance):
        if not CloudSyncManager.is_logged_in():
            self.cambiar_pantalla('login_screen')
        else:
            self.sincronizar_perfil_nube()

    def sincronizar_perfil_nube(self):
        """Dispara la sincronización en un hilo secundario para no congelar la UI."""
        self.btn_auth_action.disabled = True
        self.btn_auth_action.text = "☁️ Sincronizando..."
        self.lbl_auth_status.text = "[color=ffdd44]Sincronizando con la nube...[/color]"

        def _tarea_sync():
            res = CloudSyncManager.sync_profile()
            Clock.schedule_once(lambda dt: self._finalizar_sincronizacion(res), 0)

        threading.Thread(target=_tarea_sync, daemon=True).start()

    def _finalizar_sincronizacion(self, res: dict):
        self.btn_auth_action.disabled = False
        usuario = CloudSyncManager.get_current_user()

        if res.get("success"):
            self.lbl_auth_status.text = f"[color=00ff88]🟢 Conectado:[/color] [b]{usuario}[/b]"
            self.btn_auth_action.text = "✓ Sincronizado"
            AudioManager().play_sfx("draw")
            Clock.schedule_once(lambda dt: setattr(self.btn_auth_action, 'text', "☁️ Sincronizar"), 2.0)
        else:
            msg = res.get("message", "Error de sincronización")
            self.lbl_auth_status.text = f"[color=ffbb33]⚠️ {msg}[/color]"
            self.btn_auth_action.text = "☁️ Sincronizar"
            AudioManager().play_sfx("error1")
            Clock.schedule_once(lambda dt: self.actualizar_estado_auth(), 3.0)

    # -------------------------------------------------------------------------
    # ONBOARDING (PRIMERA VEZ: CREAR CUENTA) Y RECLAMO AUTOMÁTICO DE TEMPORADA
    # -------------------------------------------------------------------------
    def _verificar_primera_vez_y_temporada(self, _dt):
        """
        1) Si el usuario no tiene sesión ni ha completado el aviso inicial, pide su
           nombre para crear la cuenta directamente en la base de datos.
        2) Si ya tiene sesión activa, revisa y reclama automáticamente recompensas
           pendientes de temporadas PvP cerradas.
        """
        if CloudSyncManager.is_logged_in():
            self._verificar_recompensas_temporada_auto()
            return

        if self._first_run_prompted:
            return

        try:
            profile_path = PathManager.get_user_profile_path()
            profile = PathManager.load_json(profile_path) or {}
        except Exception:
            profile = {}

        if profile.get("onboarding_completed"):
            return

        self._first_run_prompted = True
        self._mostrar_popup_crear_cuenta()

    def _marcar_onboarding_completado(self):
        try:
            profile_path = PathManager.get_user_profile_path()
            profile = PathManager.load_json(profile_path) or {}
            profile["onboarding_completed"] = True
            PathManager.save_profile_atomic(profile_path, profile)
        except Exception as e:
            print(f">> [MenuPrincipal] No se pudo guardar onboarding_completed: {e}")

    def _mostrar_popup_crear_cuenta(self):
        if self._popup_onboarding is not None:
            return

        root = BoxLayout(orientation='vertical', spacing=dp(10), padding=[dp(16), dp(12), dp(16), dp(12)])

        lbl_intro = Label(
            text=(
                "[b]¡Bienvenido a Chacalitos TCG![/b]\n"
                "[size=12sp][color=CCCCCC]Elige tu nombre de jugador para crear tu cuenta "
                "online y guardar tu progreso en la base de datos.[/color][/size]"
            ),
            markup=True,
            halign='center',
            valign='middle',
            size_hint_y=None,
            height=dp(58),
        )
        lbl_intro.bind(size=lbl_intro.setter('text_size'))
        root.add_widget(lbl_intro)

        txt_user = TextInput(
            multiline=False,
            font_size='14sp',
            size_hint_y=None,
            height=dp(42),
            hint_text="Usuario (3-24: letras, números, . _ -)",
            background_color=(0.16, 0.20, 0.26, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0.3, 0.7, 1, 1),
        )
        root.add_widget(txt_user)

        txt_pass = TextInput(
            password=True,
            multiline=False,
            font_size='14sp',
            size_hint_y=None,
            height=dp(42),
            hint_text="Contraseña opcional (mín. 6 caracteres)",
            background_color=(0.16, 0.20, 0.26, 1),
            foreground_color=(1, 1, 1, 1),
            cursor_color=(0.3, 0.7, 1, 1),
        )
        root.add_widget(txt_pass)

        lbl_msg = Label(
            text="[size=11sp][color=99ccff]Si dejas la contraseña vacía, se genera una clave segura en este dispositivo.[/color][/size]",
            markup=True,
            halign='center',
            valign='middle',
            size_hint_y=None,
            height=dp(36),
        )
        lbl_msg.bind(size=lbl_msg.setter('text_size'))
        root.add_widget(lbl_msg)

        botones = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(44))
        btn_crear = Button(
            text="CREAR CUENTA",
            bold=True,
            font_size='14sp',
            background_color=(0.20, 0.70, 0.42, 1),
        )
        btn_offline = Button(
            text="Más tarde (Offline)",
            font_size='13sp',
            background_color=(0.38, 0.42, 0.48, 1),
        )
        botones.add_widget(btn_crear)
        botones.add_widget(btn_offline)
        root.add_widget(botones)

        popup = Popup(
            title="Crear Cuenta de Jugador",
            content=root,
            size_hint=(0.82, None),
            height=dp(320),
            auto_dismiss=False,
        )
        self._popup_onboarding = popup

        def _cerrar_popup():
            self._popup_onboarding = None
            popup.dismiss()

        def _on_offline(_inst):
            self._marcar_onboarding_completado()
            _cerrar_popup()

        def _on_crear(_inst=None):
            nombre = txt_user.text.strip().lower()
            pwd = txt_pass.text
            if not _USERNAME_RE.match(nombre):
                lbl_msg.text = "[size=12sp][color=ff6666]Usa 3-24 caracteres: letras, números, punto, guion o guion bajo.[/color][/size]"
                return
            if pwd and (len(pwd) < 6 or len(pwd) > 128):
                lbl_msg.text = "[size=12sp][color=ff6666]La contraseña debe tener entre 6 y 128 caracteres.[/color][/size]"
                return

            password_final = pwd if pwd else secrets.token_urlsafe(16)
            btn_crear.disabled = True
            btn_offline.disabled = True
            txt_user.disabled = True
            txt_pass.disabled = True
            lbl_msg.text = "[size=12sp][color=ffdd44]Creando cuenta en la base de datos...[/color][/size]"

            def _tarea_registro():
                res = CloudSyncManager.register(nombre, password_final)
                Clock.schedule_once(lambda dt: _post_registro(res), 0)

            threading.Thread(target=_tarea_registro, daemon=True).start()

        def _post_registro(res: dict):
            btn_crear.disabled = False
            btn_offline.disabled = False
            txt_user.disabled = False
            txt_pass.disabled = False

            if res.get("success"):
                self._marcar_onboarding_completado()
                AudioManager().play_sfx("draw")
                self.actualizar_estado_auth()
                _cerrar_popup()
                self._verificar_recompensas_temporada_auto()
            else:
                err = res.get("error", "No se pudo crear la cuenta.")
                lbl_msg.text = f"[size=12sp][color=ff6666]{err}[/color][/size]"
                AudioManager().play_sfx("error1")

        btn_crear.bind(on_release=_on_crear)
        txt_user.bind(on_text_validate=_on_crear)
        txt_pass.bind(on_text_validate=_on_crear)
        btn_offline.bind(on_release=_on_offline)
        popup.open()

    def _verificar_recompensas_temporada_auto(self):
        """Consulta y reclama automáticamente las recompensas pendientes de temporadas cerradas."""
        user_id = CloudSyncManager.get_current_user_id()
        if not user_id or self._season_rewards_checked_for_user == user_id:
            return
        self._season_rewards_checked_for_user = user_id

        def _tarea_reclamo():
            res = CloudSyncManager.get_pending_season_rewards()
            if not res.get("success"):
                return
            pendientes = res.get("pending_rewards") or []
            if not pendientes:
                return

            reclamadas = []
            for item in pendientes:
                sid = item.get("season_id")
                if sid is None:
                    continue
                claim_res = CloudSyncManager.claim_season_reward(int(sid))
                if claim_res.get("success") and isinstance(claim_res.get("reward"), dict):
                    reclamadas.append(claim_res["reward"])

            if reclamadas:
                Clock.schedule_once(lambda dt: self._mostrar_popup_recompensas_temporada(reclamadas), 0)

        threading.Thread(target=_tarea_reclamo, daemon=True).start()

    def _mostrar_popup_recompensas_temporada(self, reclamadas: list[dict]):
        if self._popup_recompensa_temp is not None:
            return

        total_coins = 0
        total_tickets = 0
        lineas = []
        for rew in reclamadas:
            nombre_temp = rew.get("season_name") or f"Temporada #{rew.get('season_id')}"
            rango = rew.get("rango_alcanzado") or rew.get("highest_rango") or "Bronce"
            pos = rew.get("rank_pos")
            top_tier = rew.get("top_tier")
            coins = int(rew.get("coins", 0) or 0)
            tickets = int(rew.get("tickets", 0) or 0)
            total_coins += coins
            total_tickets += tickets

            extra_top = f" · [color=ffd700]{top_tier} (#{pos})[/color]" if top_tier else (f" · #{pos} Mundial" if pos else "")
            lineas.append(
                f"• [b]{nombre_temp}[/b]\n"
                f"  Rango máx: {rango}{extra_top}\n"
                f"  +{coins} monedas  |  +{tickets} tickets"
            )

        resumen = "\n\n".join(lineas)
        resumen += f"\n\n[b][color=00ff88]Total acreditado: +{total_coins} monedas y +{total_tickets} tickets[/color][/b]"

        root = BoxLayout(orientation='vertical', spacing=12, padding=[16, 14, 16, 14])
        lbl = Label(
            text=resumen,
            markup=True,
            halign='center',
            valign='middle',
        )
        lbl.bind(size=lbl.setter('text_size'))
        root.add_widget(lbl)

        btn_ok = Button(
            text="¡GENIAL!",
            bold=True,
            size_hint_y=None,
            height=42,
            background_color=(0.20, 0.65, 0.42, 1),
        )
        root.add_widget(btn_ok)

        popup = Popup(
            title="🏆 Recompensas de Temporada PvP Reclamadas",
            content=root,
            size_hint=(0.64, None),
            height=min(420, 190 + 70 * len(reclamadas)),
            auto_dismiss=False,
        )
        self._popup_recompensa_temp = popup

        def _cerrar(_inst):
            self._popup_recompensa_temp = None
            popup.dismiss()

        btn_ok.bind(on_release=_cerrar)
        AudioManager().play_sfx("draw")
        popup.open()

    # -------------------------------------------------------------------------
    # RECLAMO AUTOMÁTICO DEL CALENDARIO SEMANAL AL ENTRAR AL JUEGO
    # -------------------------------------------------------------------------
    def _verificar_calendario_auto(self, _dt):
        """Reclama automáticamente la recompensa diaria del calendario semanal si está disponible."""
        if self._calendar_checked_this_run:
            return
        self._calendar_checked_this_run = True

        try:
            from src.domain.weekly_calendar_manager import WeeklyCalendarManager
            wcm = WeeklyCalendarManager()
            if not wcm.can_claim_today():
                return
            res = wcm.claim_today()
            if res.get("success"):
                st = wcm.get_status()
                self.actualizar_boton_calendario()
                self._mostrar_popup_calendario_auto(res, st)
        except Exception as e:
            print(f">> [MenuPrincipal] Error en reclamo automático de calendario: {e}")

    def _mostrar_popup_calendario_auto(self, res: dict, status: dict):
        if self._popup_calendario_auto is not None:
            return

        day = res.get("day", status.get("current_day", 1))
        reward = res.get("reward", {}) or {}
        icon = reward.get("icon", "🎁")
        label = reward.get("label", "Recompensa diaria")
        desc = reward.get("description", "")
        bonus_coins = int(reward.get("bonus_coins", 0) or 0)
        cycle = status.get("current_cycle", 1)
        claimed_count = len(status.get("claimed_days", []))

        extra = f"\n[color=ffd700][b]+{bonus_coins} Monedas extra[/b][/color]" if bonus_coins > 0 else ""

        root = BoxLayout(orientation='vertical', spacing=10, padding=[18, 14, 18, 14])
        with root.canvas.before:
            Color(0.10, 0.16, 0.24, 0.98)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[12, 12, 12, 12])
        root.bind(
            pos=lambda inst, v, r=rect: setattr(r, 'pos', inst.pos),
            size=lambda inst, v, r=rect: setattr(r, 'size', inst.size),
        )

        lbl_icon = Label(text=f"{icon}", font_size='46sp', size_hint_y=None, height=58)
        root.add_widget(lbl_icon)

        lbl_body = Label(
            text=(
                f"[color=ffd700][b]CICLO #{cycle} · DÍA {day} / 7[/b][/color]\n\n"
                f"[size=18sp][b]{label}[/b][/size]{extra}\n\n"
                f"[size=12sp][color=CFD8DC]{desc}[/color][/size]\n"
                f"[size=11sp][color=00ff88]✓ Recogido automáticamente ({claimed_count}/7 días esta semana)[/color][/size]"
            ),
            markup=True,
            halign='center',
            valign='middle',
        )
        lbl_body.bind(size=lbl_body.setter('text_size'))
        root.add_widget(lbl_body)

        row_btns = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=42)
        btn_ver = Button(
            text="📅 Ver Calendario",
            bold=True,
            background_color=(0.18, 0.56, 0.86, 1),
        )
        btn_ok = Button(
            text="¡GENIAL!",
            bold=True,
            background_color=(0.18, 0.74, 0.38, 1),
        )
        row_btns.add_widget(btn_ver)
        row_btns.add_widget(btn_ok)
        root.add_widget(row_btns)

        popup = Popup(
            title="🎁 Recompensa Diaria Recogida",
            content=root,
            size_hint=(0.62, None),
            height=300,
            auto_dismiss=True,
        )
        self._popup_calendario_auto = popup

        def _cerrar(_inst=None):
            self._popup_calendario_auto = None
            popup.dismiss()

        def _ir_calendario(_inst=None):
            _cerrar()
            self.cambiar_pantalla('calendar_screen')

        btn_ok.bind(on_release=_cerrar)
        btn_ver.bind(on_release=_ir_calendario)
        popup.bind(on_dismiss=lambda _p: setattr(self, '_popup_calendario_auto', None))
        try:
            AudioManager().play_sfx("heal")
        except Exception:
            pass
        popup.open()