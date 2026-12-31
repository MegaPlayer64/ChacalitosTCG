import csv
import json
import os
from collections import Counter

from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from src.domain.card_styles import apply_card_background, apply_card_theme, get_rarity_markup
from src.infrastructure.loaders.card_loader import CardLoader
from src.infrastructure.path_manager import PathManager
from src.interfaces.widgets.card_art_widget import CardArtWidget
from src.interfaces.widgets.dialogue_overlay import DialogueOverlay


# =========================================================
# WIDGET DE CARTA EN GRILLA DE COLECCIÓN (REUTILIZABLE)
# =========================================================
class ItemColeccionWidget(ButtonBehavior, BoxLayout):
    def __init__(self, card_id, **kwargs):
        kwargs.setdefault("orientation", "horizontal")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(82))
        kwargs.setdefault("padding", [dp(4), dp(4), dp(4), dp(4)])
        kwargs.setdefault("spacing", dp(6))
        super().__init__(**kwargs)
        self.card_id = card_id

        self.thumb_art = CardArtWidget(card_id=card_id, size_hint=(None, 1), width=dp(54))
        self.add_widget(self.thumb_art)

        self.lbl_info = Label(
            text="",
            markup=True,
            font_size="12sp",
            halign="left",
            valign="middle",
            size_hint_x=1,
        )
        self.lbl_info.bind(size=self.lbl_info.setter("text_size"))
        self.add_widget(self.lbl_info)


# =========================================================
# FILA AGRUPADA DE CARTA EN EL MAZO (-1 / +1)
# =========================================================
class FilaCartaMazo(BoxLayout):
    def __init__(self, card_id, texto_markup, rareza, tipo, on_quitar, on_sumar, on_inspeccionar, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42),
            spacing=dp(4),
            **kwargs,
        )
        self.card_id = card_id

        btn_carta = Button(
            text=texto_markup,
            markup=True,
            size_hint_x=0.84,
            background_color=(0, 0, 0, 0),
            background_normal="",
            halign="left",
            valign="middle",
            padding=(dp(10), 0),
        )
        btn_carta.bind(size=btn_carta.setter("text_size"))
        apply_card_theme(widget=btn_carta, rarity=rareza, card_type=tipo)
        btn_carta.bind(on_release=lambda *_: on_quitar(card_id))
        self.add_widget(btn_carta)

        btn_mas = Button(
            text="+",
            bold=True,
            font_size="16sp",
            size_hint_x=0.16,
            background_color=(0.20, 0.55, 0.32, 1),
        )
        btn_mas.bind(on_release=lambda *_: on_sumar(card_id))
        self.add_widget(btn_mas)


# =========================================================
# PANTALLA PRINCIPAL DE CREACIÓN DE MAZOS
# =========================================================
class PantallaDeckBuilder(Screen):
    PESO_RAREZA = {
        "Común": 1,
        "Especial": 2,
        "Épica": 3,
        "Excelencia": 4,
        "Evento": 5,
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ruta_perfil = PathManager.get_user_profile_path()

        self.mazo_actual_ids = []
        self.inventario_total = {}
        self.decks_guardados = {}
        self.carta_marcada_id = None

        # Cachés en memoria para evitar lecturas repetitivas en cada clic
        self._catalogo_cache = {}
        self._mapa_tematicas_csv = {}
        self._widgets_coleccion = {}
        self._confirmar_limpiar = False

        layout_global = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))

        # --- 1. ENCABEZADO: Selector de Mazo, Nombre y Contador ---
        layout_header = BoxLayout(orientation="horizontal", size_hint_y=0.075, spacing=dp(8))

        self.spn_mazos = Spinner(
            text="Mazos guardados",
            values=["mazo_principal"],
            size_hint_x=0.24,
            font_size="13sp",
        )
        self.spn_mazos.bind(text=self._al_seleccionar_mazo_spinner)
        layout_header.add_widget(self.spn_mazos)

        self.txt_nombre_mazo = TextInput(
            text="mazo_principal",
            hint_text="Nombre del mazo...",
            multiline=False,
            size_hint_x=0.32,
            font_size="15sp",
        )
        self.txt_nombre_mazo.bind(on_text_validate=self.cambiar_y_cargar_mazo_dinamico)
        layout_header.add_widget(self.txt_nombre_mazo)

        self.lbl_contador_mazo = Label(
            text="Tamaño: 0 / 40 cartas",
            markup=True,
            size_hint_x=0.44,
            font_size="15sp",
            bold=True,
        )
        layout_header.add_widget(self.lbl_contador_mazo)
        layout_global.add_widget(layout_header)

        # --- 2. ÁREA CENTRAL (3 COLUMNAS) ---
        layout_columnas = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=0.83)

        # Columna Izquierda: Colección Disponible con Búsqueda y Filtros
        col_izquierda = BoxLayout(orientation="vertical", size_hint_x=0.41, spacing=dp(4))
        col_izquierda.add_widget(
            Label(text="Mi Colección (1 clic = añadir copia)", size_hint_y=0.045, font_size="12sp", bold=True)
        )

        # Fila 1 de filtros: Buscador + Orden
        filtros_fila_1 = BoxLayout(orientation="horizontal", spacing=dp(4), size_hint_y=0.065)
        self.txt_buscar = TextInput(
            hint_text="🔍 Buscar nombre o #ID...",
            multiline=False,
            font_size="12sp",
            size_hint_x=0.65,
        )
        self.txt_buscar.bind(text=self.reconstruir_grilla_coleccion)

        self.spn_orden = Spinner(
            text="Orden: ID",
            values=["Orden: ID", "Orden: Rareza", "Orden: Coste", "Orden: Nombre"],
            size_hint_x=0.35,
            font_size="11sp",
        )
        self.spn_orden.bind(text=self.reconstruir_grilla_coleccion)

        filtros_fila_1.add_widget(self.txt_buscar)
        filtros_fila_1.add_widget(self.spn_orden)
        col_izquierda.add_widget(filtros_fila_1)

        # Fila 2 de filtros: Tipo + Temática + Tag
        filtros_fila_2 = BoxLayout(orientation="horizontal", spacing=dp(4), size_hint_y=0.065)

        self.spn_tipo = Spinner(
            text="Tipo: Todos",
            values=["Tipo: Todos", "Unidades", "Trucos", "Entornos"],
            size_hint_x=0.31,
            font_size="11sp",
        )
        self.spn_tipo.bind(text=self.reconstruir_grilla_coleccion)

        self.spn_tematica = Spinner(
            text="Temática: Todas",
            values=["Temática: Todas"],
            size_hint_x=0.35,
            font_size="11sp",
        )
        self.spn_tematica.bind(text=self.reconstruir_grilla_coleccion)

        self.spn_tag = Spinner(
            text="Tag: Todas",
            values=["Tag: Todas"],
            size_hint_x=0.34,
            font_size="11sp",
        )
        self.spn_tag.bind(text=self.reconstruir_grilla_coleccion)

        filtros_fila_2.add_widget(self.spn_tipo)
        filtros_fila_2.add_widget(self.spn_tematica)
        filtros_fila_2.add_widget(self.spn_tag)
        col_izquierda.add_widget(filtros_fila_2)

        scroll_coleccion = ScrollView(size_hint_y=0.825, scroll_distance=dp(8), scroll_timeout=180)
        self.grilla_coleccion = GridLayout(cols=2, spacing=dp(5), size_hint_y=None)
        self.grilla_coleccion.bind(minimum_height=self.grilla_coleccion.setter("height"))
        scroll_coleccion.add_widget(self.grilla_coleccion)
        col_izquierda.add_widget(scroll_coleccion)

        # Columna Central: Cartas en el Mazo (Agrupadas)
        col_central = BoxLayout(orientation="vertical", size_hint_x=0.30, spacing=dp(4))
        col_central.add_widget(
            Label(text="Cartas en el Mazo (Clic: -1 | +: añadir)", size_hint_y=0.045, font_size="12sp", bold=True)
        )
        scroll_mazo = ScrollView(size_hint_y=0.955, scroll_distance=dp(8), scroll_timeout=180)
        self.lista_mazo_visual = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        self.lista_mazo_visual.bind(minimum_height=self.lista_mazo_visual.setter("height"))
        scroll_mazo.add_widget(self.lista_mazo_visual)
        col_central.add_widget(scroll_mazo)

        # Columna Derecha: Panel Informativo + Sinergias
        col_derecha = BoxLayout(orientation="vertical", size_hint_x=0.29, spacing=dp(5))
        col_derecha.add_widget(Label(text="🔍 Detalles de la Carta", size_hint_y=0.05, font_size="12sp", bold=True))

        self.preview_art_detalle = CardArtWidget(size_hint_y=0.32, is_detail=True)
        col_derecha.add_widget(self.preview_art_detalle)

        scroll_detalles = ScrollView(size_hint_y=0.34)
        self.lbl_detalles_carta = Label(
            text="Toca cualquier carta para ver sus estadísticas y añadirla al mazo.",
            size_hint_y=None,
            halign="left",
            valign="top",
            markup=True,
            font_size="13sp",
        )
        self.lbl_detalles_carta.bind(
            width=lambda instance, value: setattr(instance, "text_size", (value, None)),
            texture_size=lambda instance, value: setattr(instance, "height", value[1]),
        )
        scroll_detalles.add_widget(self.lbl_detalles_carta)
        col_derecha.add_widget(scroll_detalles)

        col_derecha.add_widget(Label(text="📊 Sinergias y Curva", size_hint_y=0.05, bold=True))

        scroll_sinergias = ScrollView(size_hint_y=0.24)
        self.lbl_sinergias = Label(
            text="Mazo vacío.",
            size_hint_y=None,
            halign="left",
            valign="top",
            markup=True,
            font_size="12sp",
        )
        self.lbl_sinergias.bind(
            width=lambda instance, value: setattr(instance, "text_size", (value, None)),
            texture_size=lambda instance, value: setattr(instance, "height", value[1]),
        )
        scroll_sinergias.add_widget(self.lbl_sinergias)
        col_derecha.add_widget(scroll_sinergias)

        layout_columnas.add_widget(col_izquierda)
        layout_columnas.add_widget(col_central)
        layout_columnas.add_widget(col_derecha)
        layout_global.add_widget(layout_columnas)

        # --- 3. BOTONERA INFERIOR ---
        layout_botones = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=0.095)

        btn_guardar = Button(
            text="💾 GUARDAR MAZO",
            bold=True,
            background_color=(0.20, 0.62, 0.32, 1),
            size_hint_x=0.45,
        )
        btn_guardar.bind(on_release=self.ejecutar_guardado)

        self.btn_limpiar = Button(
            text="🗑️ Vaciar Mazo",
            background_color=(0.55, 0.35, 0.15, 1),
            size_hint_x=0.25,
        )
        self.btn_limpiar.bind(on_release=self.vaciar_mazo_ui)

        btn_volver = Button(
            text="Volver al Menú",
            background_color=(0.72, 0.22, 0.22, 1),
            size_hint_x=0.30,
        )
        btn_volver.bind(on_release=lambda x: self.cambiar_a_menu())

        layout_botones.add_widget(btn_guardar)
        layout_botones.add_widget(self.btn_limpiar)
        layout_botones.add_widget(btn_volver)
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
        if key == "deckbuilder_btn":
            return self.lbl_contador_mazo
        return None

    # =========================================================================
    # CARGA Y CACHÉ DE CATÁLOGO E INVENTARIO
    # =========================================================================
    def on_enter(self):
        self._confirmar_limpiar = False
        self.btn_limpiar.text = "🗑️ Vaciar Mazo"
        self._cargar_tematicas_desde_csv()
        self.cargar_datos_del_perfil()
        self.tutorial_overlay.clear_all()
        Clock.schedule_once(self._verificar_tutorial_deckbuilder, 0.2)

    def _verificar_tutorial_deckbuilder(self, _dt):
        from src.domain.tutorial_manager import TutorialManager
        stage = TutorialManager.get_interlude_stage()
        completed = set(TutorialManager.get_completed_steps())
        if "lesson_3" in completed and "interlude_deckbuilder" not in completed and stage in ("collection", "deckbuilder"):
            interlude = TutorialManager.get_interlude_config()
            node = interlude.get("deckbuilder_intro")
            if node:
                TutorialManager.mark_step_completed("interlude_collection")
                self.tutorial_overlay.enqueue_step(
                    node,
                    on_step_closed=lambda _sid, _n: TutorialManager.mark_step_completed("interlude_deckbuilder"),
                )

    def _cargar_tematicas_desde_csv(self):
        self._mapa_tematicas_csv.clear()
        try:
            ruta_csv = PathManager.get_data_file_path("cards.csv")
            if not os.path.exists(ruta_csv):
                return
            with open(ruta_csv, "r", encoding="utf-8-sig") as f:
                for fila in csv.DictReader(f):
                    raw_id = fila.get("ID") or fila.get("id")
                    if raw_id and str(raw_id).strip().isdigit():
                        tem = (fila.get("Temática") or fila.get("Tematica") or "").strip()
                        if tem and tem != "-":
                            self._mapa_tematicas_csv[int(raw_id)] = tem
        except Exception as e:
            print(f"[!] Advertencia cargando temáticas en DeckBuilder: {e}")

    def _al_seleccionar_mazo_spinner(self, spinner, texto):
        if texto == "+ Nuevo mazo":
            self.txt_nombre_mazo.text = ""
            self.txt_nombre_mazo.focus = True
            self.mazo_actual_ids = []
            self._actualizar_estados_coleccion()
            self._actualizar_panel_mazo_y_sinergias()
            return

        self.txt_nombre_mazo.text = texto
        self.mazo_actual_ids = list(self.decks_guardados.get(texto, []))
        self._actualizar_estados_coleccion()
        self._actualizar_panel_mazo_y_sinergias()

    def cambiar_y_cargar_mazo_dinamico(self, instance):
        nombre = self.txt_nombre_mazo.text.strip().lower().replace(" ", "_")
        if not nombre:
            return
        self.txt_nombre_mazo.text = nombre
        self.mazo_actual_ids = list(self.decks_guardados.get(nombre, []))
        self._actualizar_estados_coleccion()
        self._actualizar_panel_mazo_y_sinergias()

    def extraer_tags_validas(self, grupos_data):
        if not grupos_data or grupos_data == "-":
            return []
        if isinstance(grupos_data, (list, tuple, set)):
            raw_list = [str(t).strip() for t in grupos_data]
        elif isinstance(grupos_data, str):
            raw_list = [t.strip() for t in grupos_data.replace("\n", ",").split(",")]
        else:
            return []
        return [t for t in raw_list if t and t != "-"]

    def cargar_datos_del_perfil(self):
        if not os.path.exists(self.ruta_perfil):
            return

        with open(self.ruta_perfil, "r", encoding="utf-8") as f:
            perfil = json.load(f)

        self.decks_guardados = {
            k: list(v) for k, v in perfil.get("decks", {}).items() if isinstance(v, list)
        }
        nombres_decks = sorted(self.decks_guardados.keys())
        self.spn_mazos.values = (nombres_decks if nombres_decks else ["mazo_principal"]) + ["+ Nuevo mazo"]

        nombre_mazo_buscado = self.txt_nombre_mazo.text.strip().lower().replace(" ", "_") or "mazo_principal"
        if nombre_mazo_buscado in self.decks_guardados:
            self.mazo_actual_ids = list(self.decks_guardados[nombre_mazo_buscado])
            self.spn_mazos.text = nombre_mazo_buscado
        elif nombres_decks:
            primer_mazo = nombres_decks[0]
            self.txt_nombre_mazo.text = primer_mazo
            self.spn_mazos.text = primer_mazo
            self.mazo_actual_ids = list(self.decks_guardados[primer_mazo])
        else:
            self.mazo_actual_ids = []

        inventario_raw = perfil.get("inventory", {})
        self.inventario_total = {int(k): int(v) for k, v in inventario_raw.items() if int(v) > 0}

        # Construir caché completo de las cartas del jugador UNA sola vez
        self._catalogo_cache.clear()
        tags_detectadas = set()
        tematicas_detectadas = set()

        for cid, total_poseido in self.inventario_total.items():
            carta_obj = CardLoader.get_card_stats_by_id(cid)
            if not carta_obj:
                continue

            rareza = getattr(carta_obj, "rarity", getattr(carta_obj, "rareza", "Común"))
            tipo = getattr(carta_obj, "card_type", None) or (
                "unit" if hasattr(carta_obj, "attack") else "spell"
            )
            grupos_data = getattr(carta_obj, "groups", getattr(carta_obj, "grupos", ""))
            tags = self.extraer_tags_validas(grupos_data)
            for tag in tags:
                tags_detectadas.add(tag)

            tematica = (
                getattr(carta_obj, "theme", None)
                or getattr(carta_obj, "tematica", None)
                or getattr(carta_obj, "Temática", None)
                or self._mapa_tematicas_csv.get(cid, "Sin temática")
            )
            tematica = str(tematica).strip() or "Sin temática"
            tematicas_detectadas.add(tematica)

            self._catalogo_cache[cid] = {
                "id": cid,
                "objeto": carta_obj,
                "nombre": carta_obj.name,
                "coste": int(getattr(carta_obj, "cost", 0)),
                "rareza": rareza,
                "tipo": tipo,
                "tags": tags,
                "tematica": tematica,
                "total_poseido": total_poseido,
            }

        self.spn_tag.values = ["Tag: Todas"] + sorted(tags_detectadas)
        self.spn_tematica.values = ["Temática: Todas"] + sorted(tematicas_detectadas)

        self.reconstruir_grilla_coleccion()
        self._actualizar_panel_mazo_y_sinergias()

    # =========================================================================
    # RENDERIZADO DE COLECCIÓN (SOLO SE RECREA AL CAMBIAR FILTROS)
    # =========================================================================
    def reconstruir_grilla_coleccion(self, *args):
        self.grilla_coleccion.clear_widgets()
        self._widgets_coleccion.clear()

        coleccion_filtrada = list(self._catalogo_cache.values())

        # 1. Filtro de Tipo
        tipo_sel = self.spn_tipo.text
        if tipo_sel == "Unidades":
            coleccion_filtrada = [c for c in coleccion_filtrada if c["tipo"] == "unit"]
        elif tipo_sel == "Trucos":
            coleccion_filtrada = [c for c in coleccion_filtrada if c["tipo"] == "spell"]
        elif tipo_sel == "Entornos":
            coleccion_filtrada = [c for c in coleccion_filtrada if c["tipo"] == "building"]

        # 2. Filtro de Temática
        tem_sel = self.spn_tematica.text
        if tem_sel != "Temática: Todas":
            tem_limpia = tem_sel.replace("Temática: ", "", 1)
            coleccion_filtrada = [c for c in coleccion_filtrada if c["tematica"] == tem_limpia]

        # 3. Filtro de Tag
        tag_sel = self.spn_tag.text
        if tag_sel != "Tag: Todas":
            tag_limpia = tag_sel.replace("Tag: ", "", 1)
            coleccion_filtrada = [c for c in coleccion_filtrada if tag_limpia in c["tags"]]

        # 4. Filtro de Búsqueda
        query = self.txt_buscar.text.strip().lower()
        if query:
            query_id = query.lstrip("#")
            coleccion_filtrada = [
                c
                for c in coleccion_filtrada
                if query in c["nombre"].lower() or str(c["id"]) == query_id
            ]

        # 5. Ordenamiento
        orden_sel = self.spn_orden.text
        if orden_sel == "Orden: Rareza":
            coleccion_filtrada.sort(key=lambda c: (-self.PESO_RAREZA.get(c["rareza"], 0), c["id"]))
        elif orden_sel == "Orden: Coste":
            coleccion_filtrada.sort(key=lambda c: (c["coste"], c["id"]))
        elif orden_sel == "Orden: Nombre":
            coleccion_filtrada.sort(key=lambda c: (c["nombre"].lower(), c["id"]))
        else:
            coleccion_filtrada.sort(key=lambda c: c["id"])

        conteo_mazo = Counter(self.mazo_actual_ids)

        for c in coleccion_filtrada:
            cid = c["id"]
            btn_item = ItemColeccionWidget(card_id=cid)
            btn_item.bind(on_release=self._on_clic_coleccion)
            self.grilla_coleccion.add_widget(btn_item)
            self._widgets_coleccion[cid] = btn_item
            self._pintar_item_coleccion(cid, conteo_mazo.get(cid, 0))

    def _pintar_item_coleccion(self, cid: int, copias_en_mazo: int):
        """Actualiza texto y estilo de una tarjeta existente en O(1) sin recrear widgets."""
        btn_item = self._widgets_coleccion.get(cid)
        c = self._catalogo_cache.get(cid)
        if not btn_item or not c:
            return

        total_poseido = c["total_poseido"]
        max_permitido = min(4, total_poseido)
        cantidad_libre = max(0, max_permitido - copias_en_mazo)
        marcada = cid == self.carta_marcada_id

        color_tag = get_rarity_markup(c["rareza"])
        nombre_fmt = f"{color_tag}[b]{c['nombre']}[/b][/color]"

        if cantidad_libre <= 0:
            estado_txt = f"[color=888888]({copias_en_mazo}/{max_permitido} máx)[/color]"
        else:
            estado_txt = f"{c['coste']}E · {cantidad_libre} disp."

        btn_item.lbl_info.text = f"{nombre_fmt}\n[size=11sp]{estado_txt}[/size]"

        if marcada:
            apply_card_background(
                widget=btn_item,
                bg_color=(0.35, 0.28, 0.08, 0.95),
                border_color=(0.96, 0.78, 0.22, 1.0),
                border_width=2.5,
            )
        elif cantidad_libre <= 0:
            apply_card_background(
                widget=btn_item,
                bg_color=(0.10, 0.10, 0.10, 0.65),
                border_color=(0.30, 0.30, 0.30, 0.50),
                border_width=1.0,
            )
        else:
            apply_card_theme(widget=btn_item, rarity=c["rareza"], card_type=c["tipo"])

    def _actualizar_estados_coleccion(self, ids_afectados=None):
        """Actualiza solo las cartas modificadas (o todas las visibles si ids_afectados es None)."""
        conteo_mazo = Counter(self.mazo_actual_ids)
        objetivos = ids_afectados if ids_afectados is not None else self._widgets_coleccion.keys()
        for cid in objetivos:
            if cid in self._widgets_coleccion:
                self._pintar_item_coleccion(cid, conteo_mazo.get(cid, 0))

    # =========================================================================
    # RENDERIZADO DE MAZO AGRUPADO Y SINERGIAS (MUY LIVIANO)
    # =========================================================================
    def _actualizar_panel_mazo_y_sinergias(self):
        self.lista_mazo_visual.clear_widgets()
        conteo_mazo = Counter(self.mazo_actual_ids)

        ids_ordenados = sorted(
            conteo_mazo.keys(),
            key=lambda cid: (
                self._catalogo_cache[cid]["coste"] if cid in self._catalogo_cache else 99,
                cid,
            ),
        )

        conteo_tags = Counter()
        suma_costes = 0

        for cid in ids_ordenados:
            cant = conteo_mazo[cid]
            info = self._catalogo_cache.get(cid)
            if not info:
                carta_obj = CardLoader.get_card_stats_by_id(cid)
                if not carta_obj:
                    continue
                nombre = carta_obj.name
                coste = int(getattr(carta_obj, "cost", 0))
                rareza = getattr(carta_obj, "rarity", "Común")
                tipo = getattr(carta_obj, "card_type", "unit")
                tags = self.extraer_tags_validas(getattr(carta_obj, "groups", ""))
            else:
                nombre = info["nombre"]
                coste = info["coste"]
                rareza = info["rareza"]
                tipo = info["tipo"]
                tags = info["tags"]

            suma_costes += coste * cant
            for tag in tags:
                conteo_tags[tag] += cant

            color_tag = get_rarity_markup(rareza)
            texto_mazo = f"[b]x{cant}[/b]  {color_tag}[b]{nombre}[/b][/color]  [size=11sp]({coste}E)[/size]"

            fila = FilaCartaMazo(
                card_id=cid,
                texto_markup=texto_mazo,
                rareza=rareza,
                tipo=tipo,
                on_quitar=self.quitar_carta_del_mazo,
                on_sumar=self.añadir_carta_al_mazo,
                on_inspeccionar=self.actualizar_panel_detalles,
            )
            self.lista_mazo_visual.add_widget(fila)

        from collections import Counter as _Counter
        total_cartas = len(self.mazo_actual_ids)
        coste_promedio = (suma_costes / total_cartas) if total_cartas > 0 else 0.0
        excede_copias = any(cnt > 4 for cnt in _Counter(self.mazo_actual_ids).values())
        color_tam = "69f0ae" if (total_cartas == 40 and not excede_copias) else ("ff5252" if excede_copias else ("ffd54f" if total_cartas >= 25 else "ffffff"))
        if excede_copias:
            estado_ranked = "[color=ff5252]⚠ Máx 4 copias[/color]"
        elif total_cartas == 40:
            estado_ranked = "[color=69f0ae]✓ Ranked[/color]"
        elif total_cartas < 40:
            estado_ranked = f"[color=ffab40]Faltan {40 - total_cartas} (Ranked)[/color]"
        else:
            estado_ranked = f"[color=ff5252]Sobran {total_cartas - 40} (Ranked)[/color]"
        self.lbl_contador_mazo.text = (
            f"Mazo: [color={color_tam}]{total_cartas} / 40[/color]  |  ⚡ {coste_promedio:.1f}E  |  {estado_ranked}"
        )

        if not conteo_tags:
            self.lbl_sinergias.text = "Mazo vacío o sin tags."
        else:
            sinergias_ordenadas = sorted(conteo_tags.items(), key=lambda x: (-x[1], x[0]))
            lineas = ["[b]👥 Facciones en el Mazo:[/b]"]
            for tag, cant in sinergias_ordenadas:
                alerta = " [color=ffab40]🔥 (Activa)[/color]" if cant >= 3 else ""
                lineas.append(f" • {tag}: {cant} uds{alerta}")
            self.lbl_sinergias.text = "\n".join(lineas)

    # =========================================================================
    # INTERACCIONES RÁPIDAS (AÑADIR, QUITAR, INSPECCIONAR, GUARDAR)
    # =========================================================================
    def _on_clic_coleccion(self, instance):
        cid = instance.card_id
        prev_marcada = self.carta_marcada_id
        self.carta_marcada_id = cid
        self.actualizar_panel_detalles(cid)
        self.añadir_carta_al_mazo(cid, prev_marcada=prev_marcada)

    def añadir_carta_al_mazo(self, cid: int, prev_marcada=None):
        self._confirmar_limpiar = False
        self.btn_limpiar.text = "🗑️ Vaciar Mazo"

        if len(self.mazo_actual_ids) >= 40:
            self.lbl_contador_mazo.text = "[color=ff5252]❌ ¡Límite alcanzado! Máximo 40 cartas.[/color]"
            self._actualizar_estados_coleccion({cid, prev_marcada} - {None})
            return

        copias_en_mazo = self.mazo_actual_ids.count(cid)
        if copias_en_mazo >= 4:
            self.lbl_contador_mazo.text = "[color=ffab40]❌ Máximo 4 copias de la misma carta.[/color]"
            self._actualizar_estados_coleccion({cid, prev_marcada} - {None})
            return

        total_poseido = self.inventario_total.get(cid, 0)
        if total_poseido - copias_en_mazo <= 0:
            self.lbl_contador_mazo.text = "[color=ffab40]❌ No tienes más copias disponibles.[/color]"
            self._actualizar_estados_coleccion({cid, prev_marcada} - {None})
            return

        self.mazo_actual_ids.append(cid)
        self._actualizar_estados_coleccion({cid, prev_marcada} - {None})
        self._actualizar_panel_mazo_y_sinergias()

    def quitar_carta_del_mazo(self, cid: int):
        if cid in self.mazo_actual_ids:
            self.mazo_actual_ids.remove(cid)
            prev_marcada = self.carta_marcada_id
            self.carta_marcada_id = cid
            self.actualizar_panel_detalles(cid)
            self._actualizar_estados_coleccion({cid, prev_marcada} - {None})
            self._actualizar_panel_mazo_y_sinergias()

    def actualizar_panel_detalles(self, card_id: int):
        info = self._catalogo_cache.get(card_id)
        carta = info["objeto"] if info else CardLoader.get_card_stats_by_id(card_id)
        if not carta:
            return

        self.preview_art_detalle.set_card_id(card_id)
        rareza = getattr(carta, "rarity", getattr(carta, "rareza", "Común"))
        habilidad = getattr(carta, "description", getattr(carta, "descripcion", "Ninguna habilidad especial."))
        tematica = info["tematica"] if info else self._mapa_tematicas_csv.get(card_id, "General")
        tags_validas = info["tags"] if info else self.extraer_tags_validas(getattr(carta, "groups", ""))
        tags_str = ", ".join(tags_validas) if tags_validas else "Ninguno"

        color_tag = get_rarity_markup(rareza)

        if hasattr(carta, "attack") and hasattr(carta, "health"):
            rng = getattr(carta, "range_atk", 1)
            stats_combate = (
                f"❤️ Vida: {carta.health}  |  ⚔️ Ataque: {carta.attack}\n"
                f"⚡ Vel: {carta.speed}  |  🎯 Rango: {rng}"
            )
        else:
            stats_combate = "🔮 Carta de Efecto / Truco / Entorno"

        self.lbl_detalles_carta.text = (
            f"🏷️ {color_tag}[b]#{card_id} [{rareza.upper()}] {carta.name.upper()}[/b][/color]\n"
            f"⚡ Coste: {carta.cost}E  |  🎭 {tematica}\n"
            f"{stats_combate}\n"
            f"👥 Tags: {tags_str}\n\n"
            f"📜 EFECTO:\n{habilidad}"
        )

    def vaciar_mazo_ui(self, instance):
        if not self.mazo_actual_ids:
            return
        if not self._confirmar_limpiar:
            self._confirmar_limpiar = True
            self.btn_limpiar.text = "⚠️ ¿Confirmar?"
            return

        self._confirmar_limpiar = False
        self.btn_limpiar.text = "🗑️ Vaciar Mazo"
        self.mazo_actual_ids.clear()
        self._actualizar_estados_coleccion()
        self._actualizar_panel_mazo_y_sinergias()

    def ejecutar_guardado(self, instance):
        from src.domain.deck_system import DeckSystem

        nombre_mazo = self.txt_nombre_mazo.text.strip().lower().replace(" ", "_") or "mazo_principal"
        self.txt_nombre_mazo.text = nombre_mazo

        exito = DeckSystem.guardar_mazo(nombre_mazo, self.mazo_actual_ids)
        if exito:
            self.decks_guardados[nombre_mazo] = list(self.mazo_actual_ids)
            nombres_decks = sorted(self.decks_guardados.keys())
            self.spn_mazos.values = nombres_decks + ["+ Nuevo mazo"]
            self.spn_mazos.text = nombre_mazo
            self.lbl_contador_mazo.text = (
                f"[color=69f0ae]✅ '{nombre_mazo}' guardado ({len(self.mazo_actual_ids)}/40)[/color]"
            )

    def cambiar_a_menu(self):
        self.manager.current = "menu_screen"