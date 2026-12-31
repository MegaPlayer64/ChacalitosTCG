from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp
# pyrefly: ignore [missing-import]
from kivy.properties import StringProperty
from src.domain.audio_manager import AudioManager
from src.infrastructure.path_manager import PathManager
import os
try:
    import psutil
except ImportError:
    psutil = None

class PantallaOpciones(Screen):
    # Propiedades dinámicas
    username_text = StringProperty("Cargando jugador...")
    user_level = StringProperty("Nivel: --")
    ram_text = StringProperty("RAM del Juego: Calculando...")
    
    def __init__(self, **kwargs):
        super(PantallaOpciones, self).__init__(**kwargs)
        
        # ----------------------------------------
        # CONTENEDOR PRINCIPAL
        # ----------------------------------------
        main_layout = BoxLayout(orientation='vertical', padding=[dp(20), dp(12), dp(20), dp(12)], spacing=dp(8))

        # Título principal
        title_label = Label(text="OPCIONES GENERALES", font_size='22sp', bold=True, size_hint_y=None, height=dp(36))
        main_layout.add_widget(title_label)

        scroll = ScrollView(size_hint_y=1)
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=[0, dp(4), 0, dp(4)], size_hint_y=None)
        content.bind(minimum_height=content.setter('height'))

        # ----------------------------------------
        # SECCIÓN DE AUDIO
        # ----------------------------------------
        audio_layout = BoxLayout(orientation='vertical', spacing=dp(6), size_hint_y=None)
        audio_layout.bind(minimum_height=audio_layout.setter('height'))
        
        # Slider Música
        self.music_label = Label(text="Música de Fondo: 50%", font_size='14sp', halign='left', valign='middle', size_hint_y=None, height=dp(26))
        self.music_label.bind(size=self.music_label.setter('text_size'))
        
        self.music_slider = Slider(min=0.0, max=1.0, step=0.05, value=0.5, size_hint_y=None, height=dp(38))
        self.music_slider.bind(value=self.on_slider_value_change)
        
        # Slider SFX
        self.sfx_label = Label(text="Efectos de Sonido (SFX): 80%", font_size='14sp', halign='left', valign='middle', size_hint_y=None, height=dp(26))
        self.sfx_label.bind(size=self.sfx_label.setter('text_size'))
        
        self.sfx_slider = Slider(min=0.0, max=1.0, step=0.05, value=0.8, size_hint_y=None, height=dp(38))
        self.sfx_slider.bind(value=self.on_slider_value_change)

        audio_layout.add_widget(self.music_label)
        audio_layout.add_widget(self.music_slider)
        audio_layout.add_widget(self.sfx_label)
        audio_layout.add_widget(self.sfx_slider)
        
        content.add_widget(audio_layout)

        # ----------------------------------------
        # SECCIÓN DE SISTEMA Y DESARROLLADOR
        # ----------------------------------------
        account_layout = BoxLayout(orientation='vertical', padding=[0, dp(8), 0, dp(4)], spacing=dp(8), size_hint_y=None)
        account_layout.bind(minimum_height=account_layout.setter('height'))
        
        # Etiqueta de la RAM
        self.ram_label = Label(text=self.ram_text, font_size='13sp', halign='left', valign='middle', size_hint_y=None, height=dp(26))
        self.ram_label.bind(size=self.ram_label.setter('text_size'))
        account_layout.add_widget(self.ram_label)

        lbl_dev = Label(
            text="[color=ffd700][b]HERRAMIENTAS DE DESARROLLADOR[/b][/color]",
            markup=True,
            font_size='14sp',
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(26),
        )
        lbl_dev.bind(size=lbl_dev.setter('text_size'))
        account_layout.add_widget(lbl_dev)

        # Botón para la herramienta de desarrollo de arte y encuadre
        btn_art_dev = Button(
            text="🎨 Ajustar Arte de Cartas (Dev)", 
            font_size='13sp',
            size_hint_y=None, 
            height=dp(42),
            background_color=(0.25, 0.60, 0.85, 1),
            bold=True
        )
        btn_art_dev.bind(on_release=self.abrir_ajustador_arte)
        account_layout.add_widget(btn_art_dev)

        # Botones de cuenta Dev (Desbloquear todo / Reiniciar desde cero)
        dev_row = BoxLayout(orientation='horizontal', spacing=dp(10), size_hint_y=None, height=dp(42))
        btn_unlock_all = Button(
            text="🔓 Desbloquear Todo (Dev)",
            background_color=(0.82, 0.56, 0.12, 1),
            bold=True,
            font_size='12sp',
        )
        btn_unlock_all.bind(on_release=self.confirmar_desbloquear_todo)

        btn_reset_acc = Button(
            text="♻️ Reiniciar Cuenta (Dev)",
            background_color=(0.76, 0.20, 0.22, 1),
            bold=True,
            font_size='12sp',
        )
        btn_reset_acc.bind(on_release=self.confirmar_reiniciar_cuenta)

        dev_row.add_widget(btn_unlock_all)
        dev_row.add_widget(btn_reset_acc)
        account_layout.add_widget(dev_row)

        self.dev_status_label = Label(
            text="",
            markup=True,
            font_size='12sp',
            halign='left',
            valign='middle',
            size_hint_y=None,
            height=dp(26),
        )
        self.dev_status_label.bind(size=self.dev_status_label.setter('text_size'))
        account_layout.add_widget(self.dev_status_label)

        content.add_widget(account_layout)
        scroll.add_widget(content)
        main_layout.add_widget(scroll)

        # ----------------------------------------
        # BOTÓN DE RETORNO
        # ----------------------------------------
        back_btn = Button(text="Volver al Menú Principal", font_size='14sp', size_hint_y=None, height=dp(44))
        back_btn.bind(on_release=self.volver_menu)
        main_layout.add_widget(back_btn)

        self.add_widget(main_layout)
        self.bind(ram_text=self.ram_label.setter('text'))

    # ==========================================
    # LÓGICA DE LA PANTALLA
    # ==========================================
    def on_enter(self, *args):
        audio = AudioManager()
        self.music_slider.value = audio.music_volume
        self.sfx_slider.value = audio.sfx_volume
        
        self.username_text = "Not Done Yet Sorry :P"
        self.user_level = "Nivel: -1"
        self.dev_status_label.text = ""
        self.actualizar_ram_consumida()
        self.on_slider_value_change(None, None)

    def on_slider_value_change(self, instance, value):
        v_musica = self.music_slider.value
        v_sfx = self.sfx_slider.value
        self.music_label.text = f"Música de Fondo: {int(v_musica * 100)}%"
        self.sfx_label.text = f"Efectos de Sonido (SFX): {int(v_sfx * 100)}%"
        AudioManager().set_volumes(v_musica, v_sfx)
    
    def actualizar_ram_consumida(self):
        try:
            proceso = psutil.Process(os.getpid())
            ram_bytes = proceso.memory_info().rss
            ram_megabytes = ram_bytes / (1024 * 1024)
            self.ram_text = f"RAM del Juego: {ram_megabytes:.2f} MB"
        except Exception:
            self.ram_text = "RAM del Juego: No disponible"

    def cerrar_sesion(self, instance):
        print("Cerrando sesión...")

    def volver_menu(self, instance):
        if self.manager:
            self.manager.current = 'menu_screen'

    def abrir_ajustador_arte(self, instance):
        from src.interfaces.dev_art_tool import DevArtAdjusterModal
        DevArtAdjusterModal().open()

    # ==========================================
    # HERRAMIENTAS DE DESARROLLADOR (CUENTA)
    # ==========================================
    def _abrir_popup_confirmacion(self, titulo: str, mensaje: str, texto_confirmar: str, color_confirmar, on_confirm):
        box = BoxLayout(orientation='vertical', spacing=12, padding=[16, 14, 16, 14])
        lbl = Label(text=mensaje, markup=True, halign='center', valign='middle')
        lbl.bind(size=lbl.setter('text_size'))
        box.add_widget(lbl)

        row = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=42)
        btn_cancel = Button(text="Cancelar", background_color=(0.35, 0.38, 0.44, 1))
        btn_ok = Button(text=texto_confirmar, bold=True, background_color=color_confirmar)
        row.add_widget(btn_cancel)
        row.add_widget(btn_ok)
        box.add_widget(row)

        popup = Popup(title=titulo, content=box, size_hint=(0.64, None), height=240, auto_dismiss=True)
        btn_cancel.bind(on_release=popup.dismiss)

        def _exec(_inst):
            popup.dismiss()
            on_confirm()

        btn_ok.bind(on_release=_exec)
        popup.open()

    def confirmar_desbloquear_todo(self, _instance=None):
        self._abrir_popup_confirmacion(
            titulo="🔓 Desbloquear Todo (Dev)",
            mensaje=(
                "Esto otorgará en tu perfil local:\n"
                "• [b]4 copias[/b] de todas las cartas coleccionables (sin Fichas)\n"
                "• [b]99,999[/b] monedas, esencia y Décimas + [b]999[/b] tickets\n"
                "• Pase de Batalla al [b]nivel máximo[/b] y misiones semanales listas"
            ),
            texto_confirmar="DESBLOQUEAR TODO",
            color_confirmar=(0.82, 0.56, 0.12, 1),
            on_confirm=self.desbloquear_todo_dev,
        )

    def desbloquear_todo_dev(self):
        try:
            from src.infrastructure.loaders.card_loader import CardLoader
            from src.domain.battle_pass_manager import BattlePassManager
            from src.domain.season_mission_manager import SeasonMissionManager

            profile_path = PathManager.get_user_profile_path()
            profile = PathManager.load_json(profile_path) or {}

            # 1. Divisas máximas de prueba (raíz + currencies)
            profile["coins"] = 99999
            profile["craft_essence"] = 99999
            profile["tickets"] = 999
            profile["decimas"] = 99999
            currencies = profile.setdefault("currencies", {})
            currencies["coins"] = 99999
            currencies["essence"] = 99999
            currencies["tickets"] = 999
            currencies["decimas"] = 99999

            # 2. 4 copias de cada carta coleccionable (excluyendo Fichas)
            all_cards = CardLoader.load_units()
            inventory = profile.setdefault("inventory", {})
            unlocked_count = 0
            for card in all_cards:
                cid = getattr(card, "id", None)
                if cid is None:
                    continue
                rar = str(getattr(card, "rarity", "")).strip().lower()
                ctype = str(getattr(card, "card_type", "")).strip().lower()
                if rar == "ficha" or ctype == "ficha":
                    continue
                inventory[str(cid)] = 4
                unlocked_count += 1

            PathManager.save_profile_atomic(profile_path, profile)

            # 3. Pase de Batalla al nivel máximo
            bp_mgr = BattlePassManager(profile_path=profile_path)
            max_lvl = int(bp_mgr.season_config.get("max_level", 30))
            bp_data = bp_mgr.profile_data.setdefault("battle_pass", {})
            bp_data["level"] = max_lvl
            bp_data["exp"] = 0
            PathManager.save_profile_atomic(profile_path, bp_mgr.profile_data)

            # 4. Marcar misiones semanales de temporada como completadas (listas para reclamar)
            SeasonMissionManager.get_or_create_season_missions(profile_path=profile_path)
            profile = PathManager.load_json(profile_path) or {}
            sm = profile.get("season_missions", {})
            for m in sm.get("missions", []):
                m["progress"] = int(m.get("required_amount", 1))
                m["completed"] = True
            profile["season_missions"] = sm
            PathManager.save_profile_atomic(profile_path, profile)

            self.dev_status_label.text = f"[color=00ff88][b]✓ Desbloqueado: {unlocked_count} cartas (x4), divisas y Pase Nv.{max_lvl}.[/b][/color]"
            try:
                AudioManager().play_sfx("heal")
            except Exception:
                pass
        except Exception as e:
            self.dev_status_label.text = f"[color=ff6666]Error al desbloquear: {e}[/color]"

    def confirmar_reiniciar_cuenta(self, _instance=None):
        self._abrir_popup_confirmacion(
            titulo="♻️ Reiniciar Cuenta desde Cero",
            mensaje=(
                "[color=ff8888][b]¡Atención![/b][/color] Esto borrará tu progreso local:\n"
                "cartas, mazos, monedas, esencia, tickets, Décimas,\n"
                "Pase de Batalla, calendario, tutorial y sesión actual.\n"
                "Al volver al menú se creará el mazo 'starter' y pedirá crear cuenta."
            ),
            texto_confirmar="REINICIAR TODO",
            color_confirmar=(0.76, 0.20, 0.22, 1),
            on_confirm=self.reiniciar_cuenta_dev,
        )

    def reiniciar_cuenta_dev(self):
        try:
            starter_deck = [
                23, 23, 23, 23,
                22, 22, 22, 22,
                9, 9, 9, 9,
                8, 8, 8, 8,
                7, 7, 7, 7,
                13, 13, 13, 13,
                34, 34, 34, 34,
                42, 42, 42, 42,
                44, 44, 44, 44,
                46, 46, 46, 46,
            ]
            starter_inventory = {}
            for cid in starter_deck:
                key = str(cid)
                starter_inventory[key] = starter_inventory.get(key, 0) + 1

            profile_path = PathManager.get_user_profile_path()
            fresh_profile = {
                "auth_token": None,
                "user_id": None,
                "username": "Jugador",
                "onboarding_completed": False,
                "last_synced": 0,
                "coins": 0,
                "craft_essence": 0,
                "tickets": 0,
                "decimas": 0,
                "currencies": {"coins": 0, "essence": 0, "tickets": 0, "decimas": 0},
                "inventory": starter_inventory,
                "decks": {"starter": starter_deck},
                "active_missions": [],
                "last_daily_reset": "",
                "weekly_calendar": {
                    "current_cycle": 1,
                    "claimed_days": [],
                    "last_claim_date": "",
                },
            }
            PathManager.save_profile_atomic(profile_path, fresh_profile)
            try:
                AudioManager().play_sfx("card_place")
            except Exception:
                pass

            if self.manager and 'menu_screen' in self.manager.screen_names:
                menu = self.manager.get_screen('menu_screen')
                if hasattr(menu, '_first_run_prompted'):
                    menu._first_run_prompted = False
                if hasattr(menu, '_season_rewards_checked_for_user'):
                    menu._season_rewards_checked_for_user = None
                if hasattr(menu, '_calendar_checked_this_run'):
                    menu._calendar_checked_this_run = False
                self.manager.current = 'menu_screen'
            else:
                self.dev_status_label.text = "[color=00ff88][b]✓ Cuenta reiniciada desde cero.[/b][/color]"
        except Exception as e:
            self.dev_status_label.text = f"[color=ff6666]Error al reiniciar: {e}[/color]"
