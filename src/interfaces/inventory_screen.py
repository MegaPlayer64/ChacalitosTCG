import csv
import json
import os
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
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

from src.domain.card_styles import apply_card_theme, get_rarity_markup
from src.infrastructure.loaders.card_loader import CardLoader
from src.infrastructure.path_manager import PathManager
from src.interfaces.widgets.card_art_widget import CardArtWidget
from src.interfaces.widgets.dialogue_overlay import DialogueOverlay


# ==========================================
# 1. CAPA / MODAL DE INSPECCIÓN DE CARTA
# ==========================================
class ModalDetalleCarta(ModalView):
    def __init__(self, datos_carta, esencia_actual=0, on_inventory_changed=None, **kwargs):
        super().__init__(size_hint=(0.76, 0.88), auto_dismiss=True, **kwargs)
        from src.domain.craft_system import CraftSystem

        self.datos_carta = datos_carta
        self.esencia_actual = int(esencia_actual)
        self.on_inventory_changed = on_inventory_changed

        obj = datos_carta["objeto"]
        tipo = datos_carta["tipo"]
        rareza = datos_carta["rareza"]
        self.cantidad = int(datos_carta.get("cantidad", 0))
        tematica = datos_carta.get("tematica", "General")
        grupos_str = ", ".join(datos_carta["grupos"]) if datos_carta["grupos"] else "Ninguno"
        desc = getattr(obj, "description", getattr(obj, "descripcion", "Sin descripción disponible."))

        if tipo == "spell":
            self.color_header = "[color=bb88ff]"
            self.tipo_legible = "Truco"
        elif tipo == "building":
            self.color_header = "[color=88ffbb]"
            self.tipo_legible = "Entorno"
        else:
            self.color_header = "[color=88ccff]"
            self.tipo_legible = "Unidad"

        layout_contenido = BoxLayout(orientation="vertical", padding=18, spacing=8)
        with layout_contenido.canvas.before:
            Color(0.09, 0.11, 0.16, 0.98)
            self._bg_rect = RoundedRectangle(pos=layout_contenido.pos, size=layout_contenido.size, radius=[14])
        layout_contenido.bind(
            pos=lambda inst, val: setattr(self._bg_rect, "pos", val),
            size=lambda inst, val: setattr(self._bg_rect, "size", val),
        )

        # Encabezado: ID, Nombre, Coste, Rareza y Estado
        self.lbl_titulo = Label(
            text="",
            markup=True,
            font_size="19sp",
            size_hint_y=0.14,
            halign="center",
            valign="middle",
        )
        self.lbl_titulo.bind(size=self.lbl_titulo.setter("text_size"))
        self._refrescar_titulo()
        layout_contenido.add_widget(self.lbl_titulo)

        # Arte Grande de la Carta
        card_id = datos_carta.get("id")
        if card_id is not None:
            self.art_widget = CardArtWidget(
                card_id=card_id,
                is_detail=True,
                size_hint=(None, None),
                size=(170, 145),
                pos_hint={"center_x": 0.5},
            )
            if self.cantidad == 0:
                self.art_widget.opacity = 0.65
            layout_contenido.add_widget(self.art_widget)
        else:
            self.art_widget = None

        # Estadísticas de combate si es UNIDAD
        if tipo == "unit":
            atk = getattr(obj, "attack", 0)
            hp = getattr(obj, "health", getattr(obj, "max_health", 0))
            spd = getattr(obj, "speed", 0)
            rng = getattr(obj, "range_atk", getattr(obj, "attack_range", getattr(obj, "range", 1)))

            lbl_stats = Label(
                text=(
                    f"[color=ff6666][b]⚔️ Daño: {atk}[/b][/color]  |  "
                    f"[color=66ff66][b]❤️ Vida: {hp}[/b][/color]  |  "
                    f"[color=55ffff][b]⚡ Vel: {spd}[/b][/color]  |  "
                    f"[color=ffee55][b]🎯 Rango: {rng}[/b][/color]"
                ),
                markup=True,
                font_size="14sp",
                size_hint_y=0.08,
                halign="center",
            )
            layout_contenido.add_widget(lbl_stats)

        # Temática y Tags / Grupos
        lbl_tags = Label(
            text=(
                f"[color=ffd54f][b]Temática:[/b] {tematica}[/color]\n"
                f"[color=b0bec5][i]Grupos / Tags:[/i] {grupos_str}[/color]"
            ),
            markup=True,
            font_size="13sp",
            size_hint_y=0.10,
            halign="center",
            valign="middle",
        )
        lbl_tags.bind(size=lbl_tags.setter("text_size"))
        layout_contenido.add_widget(lbl_tags)

        # Descripción / Habilidad Especial
        scroll_desc = ScrollView(size_hint_y=0.28)
        lbl_desc = Label(
            text=f"[i]{desc}[/i]",
            markup=True,
            font_size="14sp",
            size_hint_y=None,
            halign="center",
            valign="top",
            padding=(12, 6),
        )
        lbl_desc.bind(width=lambda instance, value: setattr(instance, "text_size", (value - 24, None)))
        lbl_desc.bind(texture_size=lambda instance, value: setattr(instance, "height", max(value[1] + 10, 60)))
        scroll_desc.add_widget(lbl_desc)
        layout_contenido.add_widget(scroll_desc)

        # Barra de Fabricación con Esencia
        self.costo_craft = CraftSystem.obtener_costo_fabricacion(rareza) if tipo != "Ficha" else None
        craft_bar = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=0.11)

        self.lbl_craft_feedback = Label(
            text=f"✨ Tu Esencia: [b]{self.esencia_actual}[/b]",
            markup=True,
            font_size="13sp",
            halign="left",
            valign="middle",
            size_hint_x=0.50,
        )
        self.lbl_craft_feedback.bind(size=self.lbl_craft_feedback.setter("text_size"))

        self.btn_fabricar = Button(
            text=f"✨ Fabricar +1 ({self.costo_craft} ✨)" if self.costo_craft else "No fabricable",
            font_size="13sp",
            bold=True,
            size_hint_x=0.50,
            background_color=(0.18, 0.56, 0.78, 1) if self.costo_craft else (0.35, 0.35, 0.35, 1),
        )
        self.btn_fabricar.bind(on_release=self._on_fabricar_click)
        self._actualizar_boton_fabricar()

        craft_bar.add_widget(self.lbl_craft_feedback)
        craft_bar.add_widget(self.btn_fabricar)
        layout_contenido.add_widget(craft_bar)

        # Botón para cerrar
        btn_cerrar = Button(
            text="CERRAR",
            size_hint_y=0.09,
            size_hint_x=0.5,
            pos_hint={"center_x": 0.5},
            background_color=(0.8, 0.22, 0.22, 1),
            bold=True,
        )
        btn_cerrar.bind(on_release=self.dismiss)
        layout_contenido.add_widget(btn_cerrar)

        self.add_widget(layout_contenido)

    def _refrescar_titulo(self):
        obj = self.datos_carta["objeto"]
        rareza = self.datos_carta["rareza"]
        estado_coleccion = (
            f"[color=66ff99]Poseídas: {self.cantidad}/4[/color]"
            if self.cantidad > 0
            else "[color=ff8888]🔒 No obtenida (0/4)[/color]"
        )
        self.lbl_titulo.text = (
            f"{self.color_header}[b]#{self.datos_carta['id']} · {obj.name.upper()}[/b][/color]\n"
            f"[size=13sp]Coste: {obj.cost}E  |  {rareza} ({self.tipo_legible})  |  {estado_coleccion}[/size]"
        )

    def _actualizar_boton_fabricar(self):
        if not self.costo_craft:
            self.btn_fabricar.text = "No fabricable"
            self.btn_fabricar.disabled = True
            self.btn_fabricar.background_color = (0.35, 0.35, 0.35, 1)
        elif self.cantidad >= 4:
            self.btn_fabricar.text = "✓ Máximo (4/4)"
            self.btn_fabricar.disabled = True
            self.btn_fabricar.background_color = (0.25, 0.55, 0.35, 1)
        elif self.esencia_actual < self.costo_craft:
            self.btn_fabricar.text = f"✨ Fabricar +1 ({self.costo_craft} ✨)"
            self.btn_fabricar.disabled = True
            self.btn_fabricar.background_color = (0.45, 0.32, 0.32, 1)
        else:
            self.btn_fabricar.text = f"✨ Fabricar +1 ({self.costo_craft} ✨)"
            self.btn_fabricar.disabled = False
            self.btn_fabricar.background_color = (0.18, 0.56, 0.78, 1)

    def _on_fabricar_click(self, _instance):
        from src.domain.craft_system import CraftSystem

        res = CraftSystem.fabricar_carta(self.datos_carta["id"], cantidad=1)
        if res.get("exito"):
            self.cantidad = int(res["nueva_cantidad"])
            self.esencia_actual = int(res["nueva_esencia"])
            self.datos_carta["cantidad"] = self.cantidad
            if self.art_widget:
                self.art_widget.opacity = 1.0
            self._refrescar_titulo()
            self._actualizar_boton_fabricar()
            self.lbl_craft_feedback.text = (
                f"[color=69f0ae]{res['mensaje']}[/color]\n"
                f"✨ Esencia restante: [b]{self.esencia_actual}[/b]"
            )
            if self.on_inventory_changed:
                self.on_inventory_changed()
        else:
            self.lbl_craft_feedback.text = f"[color=ff6666]{res.get('mensaje', 'No se pudo fabricar.')}[/color]"
            self._actualizar_boton_fabricar()


# ==========================================
# 2. TARJETA DEL ÁLBUM
# ==========================================
class TarjetaAlbum(ButtonBehavior, BoxLayout):
    def __init__(self, datos_carta, get_esencia_cb=None, on_inventory_changed=None, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=210,
            padding=6,
            spacing=3,
            **kwargs,
        )
        self.datos_carta = datos_carta
        self.get_esencia_cb = get_esencia_cb
        self.on_inventory_changed = on_inventory_changed

        card_id = datos_carta.get("id")
        nombre = datos_carta.get("nombre", "Sin Nombre")
        coste = datos_carta.get("coste", 0)
        rareza = datos_carta.get("rareza", "Común")
        tipo = datos_carta.get("tipo", "unit")
        cantidad = datos_carta.get("cantidad", 0)
        poseida = cantidad > 0

        # Miniatura de Ilustración
        if card_id is not None:
            thumb_art = CardArtWidget(card_id=card_id, size_hint_y=0.52)
            if not poseida:
                thumb_art.opacity = 0.55
            self.add_widget(thumb_art)

        # Nombre, Rareza y Coste
        color_tag = get_rarity_markup(rareza) if poseida else "[color=90a4ae]"
        texto_carta = f"{color_tag}[b]#{card_id} {nombre}[/b][/color]\n[size=10sp][{rareza} | {coste}E][/size]"

        lbl_nombre = Label(
            text=texto_carta,
            markup=True,
            halign="center",
            valign="middle",
            size_hint_y=0.30,
        )
        lbl_nombre.bind(size=lbl_nombre.setter("text_size"))
        self.add_widget(lbl_nombre)

        # Indicador de cantidad o estado bloqueado
        if poseida:
            texto_cant = f"✨ x{cantidad} (Máx)" if cantidad >= 4 else f"x{cantidad} poseídas"
            color_cant = (0.92, 0.96, 1.0, 1)
        else:
            texto_cant = "🔒 No obtenida"
            color_cant = (0.65, 0.70, 0.78, 1)

        lbl_cant = Label(
            text=texto_cant,
            size_hint_y=0.18,
            font_size="11sp",
            color=color_cant,
        )
        self.add_widget(lbl_cant)

        # Aplicar marco temático y atenuar si aún no se obtiene
        apply_card_theme(widget=self, rarity=rareza, card_type=tipo)
        self.opacity = 1.0 if poseida else 0.48

        self.bind(on_release=self._abrir_detalle)

    def _abrir_detalle(self, _instance):
        esencia = self.get_esencia_cb() if self.get_esencia_cb else 0
        ModalDetalleCarta(
            self.datos_carta,
            esencia_actual=esencia,
            on_inventory_changed=self.on_inventory_changed,
        ).open()


# ==========================================
# 3. PANTALLA PRINCIPAL DE ÁLBUM / INVENTARIO
# ==========================================
class PantallaInventario(Screen):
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
        self.coleccion_datos = []
        self._mapa_tematicas_csv = {}
        self.esencia_actual = 0

        layout_principal = BoxLayout(orientation="vertical", padding=10, spacing=8)

        # 1. Header con recursos y progreso del álbum
        self.lbl_titulo = Label(
            text="ÁLBUM DE COLECCIÓN",
            markup=True,
            size_hint_y=0.07,
            font_size="16sp",
            bold=True,
        )
        layout_principal.add_widget(self.lbl_titulo)

        # 2. Barra de Filtros — Fila 1 (Búsqueda, Orden y Modo de Cartas Faltantes)
        fila_filtros_1 = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=0.065)

        self.txt_buscar = TextInput(
            hint_text="🔍 Buscar carta por nombre o #ID...",
            multiline=False,
            font_size="13sp",
            size_hint_x=0.38,
        )
        self.txt_buscar.bind(text=self.actualizar_vista)

        self.spn_orden = Spinner(
            text="Ordenar: ID",
            values=["Ordenar: ID", "Ordenar: Rareza", "Ordenar: Coste", "Ordenar: Cantidad", "Ordenar: Nombre"],
            font_size="13sp",
            size_hint_x=0.30,
        )
        self.spn_orden.bind(text=self.actualizar_vista)

        self.spn_faltantes = Spinner(
            text="Faltantes: Ocultar",
            values=["Faltantes: Ocultar", "Faltantes: Al final", "Faltantes: Entremedio"],
            font_size="13sp",
            background_color=(0.24, 0.42, 0.62, 1),
            size_hint_x=0.32,
        )
        self.spn_faltantes.bind(text=self.actualizar_vista)

        fila_filtros_1.add_widget(self.txt_buscar)
        fila_filtros_1.add_widget(self.spn_orden)
        fila_filtros_1.add_widget(self.spn_faltantes)
        layout_principal.add_widget(fila_filtros_1)

        # 3. Barra de Filtros — Fila 2 (Tipo, Temática y Tag/Grupo)
        fila_filtros_2 = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=0.065)

        self.spn_tipo = Spinner(
            text="Tipo: Todos",
            values=["Tipo: Todos", "Unidades", "Trucos (Spells)", "Entornos (Buildings)"],
            font_size="13sp",
            size_hint_x=0.30,
        )
        self.spn_tipo.bind(text=self.actualizar_vista)

        self.spn_tematica = Spinner(
            text="Temática: Todas",
            values=["Temática: Todas"],
            font_size="13sp",
            size_hint_x=0.35,
        )
        self.spn_tematica.bind(text=self.actualizar_vista)

        self.spn_tag = Spinner(
            text="Tag: Todas",
            values=["Tag: Todas"],
            font_size="13sp",
            size_hint_x=0.35,
        )
        self.spn_tag.bind(text=self.actualizar_vista)

        fila_filtros_2.add_widget(self.spn_tipo)
        fila_filtros_2.add_widget(self.spn_tematica)
        fila_filtros_2.add_widget(self.spn_tag)
        layout_principal.add_widget(fila_filtros_2)

        # 4. Grilla de Cartas con Scroll
        scroll = ScrollView(size_hint_y=0.71)
        self.grilla_cartas = GridLayout(cols=4, spacing=10, size_hint_y=None, padding=(2, 4))
        self.grilla_cartas.bind(minimum_height=self.grilla_cartas.setter("height"))

        scroll.add_widget(self.grilla_cartas)
        layout_principal.add_widget(scroll)

        # 5. Botonera Inferior
        layout_botones = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=0.09)

        btn_volver = Button(text="Volver al Menú", size_hint_x=0.25)
        btn_volver.bind(on_release=lambda x: self.cambiar_a_menu())

        btn_reciclar = Button(
            text="♻️ RECICLAR DUPLICADOS",
            font_size="14sp",
            background_color=(0.7, 0.4, 0.1, 1),
            size_hint_x=0.35,
        )
        btn_reciclar.bind(on_release=self.ejecutar_reciclaje_ui)

        btn_crear_mazo = Button(
            text="CREAR O EDITAR MAZO",
            font_size="14sp",
            background_color=(0.2, 0.6, 0.4, 1),
            size_hint_x=0.40,
        )
        btn_crear_mazo.bind(on_release=self.abrir_deck_builder)
        self.btn_crear_mazo = btn_crear_mazo

        layout_botones.add_widget(btn_volver)
        layout_botones.add_widget(btn_reciclar)
        layout_botones.add_widget(btn_crear_mazo)

        layout_principal.add_widget(layout_botones)

        root_float = FloatLayout()
        root_float.add_widget(layout_principal)
        self.tutorial_overlay = DialogueOverlay(
            position="top",
            top_hint=0.96,
            highlight_resolver=self._resolver_highlight_tutorial,
        )
        root_float.add_widget(self.tutorial_overlay)
        self.add_widget(root_float)

    def _resolver_highlight_tutorial(self, key: str):
        if key == "collection_btn":
            return self.txt_buscar
        if key == "deckbuilder_btn":
            return self.btn_crear_mazo
        return None

    def on_enter(self):
        from src.domain.tutorial_manager import TutorialManager

        self._cargar_tematicas_desde_csv()
        stage = TutorialManager.get_interlude_stage()
        if stage == "collection":
            TutorialManager.grant_interlude_essence(400)
            if self.spn_faltantes.text == "Faltantes: Ocultar":
                self.spn_faltantes.text = "Faltantes: Al final"

        self.cargar_inventario_desde_json()
        self.tutorial_overlay.clear_all()
        if stage == "collection":
            Clock.schedule_once(self._mostrar_guia_coleccion_tutorial, 0.2)

    def _mostrar_guia_coleccion_tutorial(self, _dt):
        node = {
            "step_id": "interlude_collection_tip",
            "speaker": "Dante",
            "speaker_card_id": 7,
            "anchor": "top",
            "highlight": ["collection_btn", "deckbuilder_btn"],
            "lines": [
                "Usa el buscador arriba para encontrar a [b]Margarita (Vintage)[/b] (#56), tócala y presiona 'Fabricar +1' (100 ✨) hasta tener 4 copias.",
                "Cuando estés listo (o si prefieres guardar tu Esencia), pulsa [b]CREAR O EDITAR MAZO[/b] abajo a la derecha."
            ],
        }
        self.tutorial_overlay.enqueue_step(node)

    def _cargar_tematicas_desde_csv(self):
        """Lee la columna Temática de cards.csv como respaldo seguro por ID."""
        self._mapa_tematicas_csv.clear()
        try:
            ruta_csv = PathManager.get_data_file_path("cards.csv")
            if not os.path.exists(ruta_csv):
                return
            with open(ruta_csv, "r", encoding="utf-8-sig") as f:
                lector = csv.DictReader(f)
                for fila in lector:
                    raw_id = fila.get("ID") or fila.get("id")
                    if raw_id and str(raw_id).strip().isdigit():
                        tem = (fila.get("Temática") or fila.get("Tematica") or "").strip()
                        if tem and tem != "-":
                            self._mapa_tematicas_csv[int(raw_id)] = tem
        except Exception as e:
            print(f"[!] Advertencia leyendo temáticas desde cards.csv: {e}")

    def _obtener_catalogo_completo(self) -> list:
        """Obtiene todas las cartas definidas en CardLoader (con fallback por ID)."""
        if hasattr(CardLoader, "get_all_cards"):
            return list(CardLoader.get_all_cards())

        try:
            ruta_csv = PathManager.get_data_file_path("cards.csv")
            if os.path.exists(ruta_csv) and hasattr(CardLoader, "load_units"):
                return list(CardLoader.load_units(ruta_csv))
        except Exception:
            pass

        # Fallback por IDs detectados en el CSV
        cartas = []
        for cid in sorted(self._mapa_tematicas_csv.keys()):
            obj = CardLoader.get_card_stats_by_id(cid)
            if obj:
                cartas.append(obj)
        return cartas

    def cargar_inventario_desde_json(self):
        if not os.path.exists(self.ruta_perfil):
            self.lbl_titulo.text = "ÁLBUM DE COLECCIÓN (Perfil no encontrado)"
            return

        try:
            with open(self.ruta_perfil, "r", encoding="utf-8") as f:
                perfil_data = json.load(f)
        except Exception as e:
            print(f"[!] Error al parsear el JSON del perfil: {e}")
            return

        usuario = perfil_data.get("username", "Jugador")
        monedas = perfil_data.get("coins", 0)
        esencia = perfil_data.get("craft_essence", 0)
        self.esencia_actual = int(esencia)
        inventario_usuario = perfil_data.get("inventory", {})

        self.coleccion_datos.clear()
        tags_detectadas = set()
        tematicas_detectadas = set()
        catalogo = self._obtener_catalogo_completo()

        for carta_objeto in catalogo:
            card_id = int(getattr(carta_objeto, "id", 0))
            if card_id <= 0:
                continue

            rareza = getattr(carta_objeto, "rarity", "Común")
            tipo = getattr(carta_objeto, "card_type", None) or (
                "unit" if hasattr(carta_objeto, "attack") else "spell"
            )
            cantidad = int(inventario_usuario.get(str(card_id), 0))

            # Ocultar Fichas de partida del álbum coleccionable (salvo que existan en inventario)
            if (rareza == "Ficha" or tipo == "Ficha") and cantidad <= 0:
                continue

            grupos_raw = getattr(carta_objeto, "groups", getattr(carta_objeto, "grupos", ""))
            if isinstance(grupos_raw, str):
                lista_preliminar = grupos_raw.replace("\n", ",").split(",")
            elif isinstance(grupos_raw, (list, tuple, set)):
                lista_preliminar = grupos_raw
            else:
                lista_preliminar = []

            grupos = [str(g).strip() for g in lista_preliminar if str(g).strip() not in ("", "-")]
            for tag in grupos:
                tags_detectadas.add(tag)

            tematica = (
                getattr(carta_objeto, "theme", None)
                or getattr(carta_objeto, "tematica", None)
                or getattr(carta_objeto, "Temática", None)
                or self._mapa_tematicas_csv.get(card_id, "Sin temática")
            )
            tematica = str(tematica).strip() or "Sin temática"
            tematicas_detectadas.add(tematica)

            self.coleccion_datos.append(
                {
                    "id": card_id,
                    "objeto": carta_objeto,
                    "cantidad": cantidad,
                    "nombre": getattr(carta_objeto, "name", f"Carta #{card_id}"),
                    "coste": int(getattr(carta_objeto, "cost", 0)),
                    "rareza": rareza,
                    "tipo": tipo,
                    "grupos": grupos,
                    "tematica": tematica,
                }
            )

        total_coleccionables = len(self.coleccion_datos)
        unicas_poseidas = sum(1 for c in self.coleccion_datos if c["cantidad"] > 0)
        self.lbl_titulo.text = (
            f"ÁLBUM DE {usuario.upper()}  ({unicas_poseidas}/{total_coleccionables})  |  "
            f"🪙 {monedas}  |  ✨ {esencia}"
        )

        # Preservar selección previa de spinners si siguen siendo válidos
        tag_previa = self.spn_tag.text
        nuevos_tags = ["Tag: Todas"] + sorted(tags_detectadas)
        self.spn_tag.values = nuevos_tags
        if tag_previa not in nuevos_tags:
            self.spn_tag.text = "Tag: Todas"

        tem_previa = self.spn_tematica.text
        nuevas_tematicas = ["Temática: Todas"] + sorted(tematicas_detectadas)
        self.spn_tematica.values = nuevas_tematicas
        if tem_previa not in nuevas_tematicas:
            self.spn_tematica.text = "Temática: Todas"

        self.actualizar_vista()

    def _clave_ordenamiento(self, carta: dict):
        orden_sel = self.spn_orden.text
        if orden_sel == "Ordenar: Rareza":
            return (-self.PESO_RAREZA.get(carta["rareza"], 0), carta["id"])
        if orden_sel == "Ordenar: Coste":
            return (carta["coste"], carta["id"])
        if orden_sel == "Ordenar: Cantidad":
            return (-carta["cantidad"], carta["id"])
        if orden_sel == "Ordenar: Nombre":
            return (carta["nombre"].lower(), carta["id"])
        return (carta["id"],)

    def actualizar_vista(self, *args):
        self.grilla_cartas.clear_widgets()
        cartas_filtradas = list(self.coleccion_datos)

        # 1. Filtro de disponibilidad (Faltantes: Ocultar / Al final / Entremedio)
        modo_faltantes = self.spn_faltantes.text
        query = self.txt_buscar.text.strip().lower()
        if modo_faltantes == "Faltantes: Ocultar":
            poseidas = [c for c in cartas_filtradas if c["cantidad"] > 0]
            # Si busca por texto y no tiene copias propias, permitir ver faltantes fabricables
            if query:
                poseidas_match = [
                    c for c in poseidas if query in c["nombre"].lower() or str(c["id"]) == query.lstrip("#")
                ]
                if not poseidas_match:
                    pass
                else:
                    cartas_filtradas = poseidas
            else:
                cartas_filtradas = poseidas

        # 2. Filtro por Tipo de carta
        tipo_sel = self.spn_tipo.text
        if tipo_sel == "Unidades":
            cartas_filtradas = [c for c in cartas_filtradas if c["tipo"] == "unit"]
        elif tipo_sel == "Trucos (Spells)":
            cartas_filtradas = [c for c in cartas_filtradas if c["tipo"] == "spell"]
        elif tipo_sel == "Entornos (Buildings)":
            cartas_filtradas = [c for c in cartas_filtradas if c["tipo"] == "building"]

        # 3. Filtro por Temática
        tem_sel = self.spn_tematica.text
        if tem_sel != "Temática: Todas":
            tem_limpia = tem_sel.replace("Temática: ", "", 1)
            cartas_filtradas = [c for c in cartas_filtradas if c["tematica"] == tem_limpia]

        # 4. Filtro por Tag / Grupo
        tag_sel = self.spn_tag.text
        if tag_sel != "Tag: Todas":
            tag_limpia = tag_sel.replace("Tag: ", "", 1)
            cartas_filtradas = [c for c in cartas_filtradas if tag_limpia in c["grupos"]]

        # 5. Filtro por texto de búsqueda (Nombre o ID)
        query = self.txt_buscar.text.strip().lower()
        if query:
            query_id = query.lstrip("#")
            cartas_filtradas = [
                c
                for c in cartas_filtradas
                if query in c["nombre"].lower() or str(c["id"]) == query_id
            ]

        # 6. Ordenamiento final (respetando si las faltantes van al final o entremedio)
        if modo_faltantes == "Faltantes: Al final":
            cartas_filtradas.sort(
                key=lambda c: (0 if c["cantidad"] > 0 else 1, self._clave_ordenamiento(c))
            )
        else:
            cartas_filtradas.sort(key=self._clave_ordenamiento)

        # 7. Renderizar tarjetas o aviso de vacío
        if not cartas_filtradas:
            self.grilla_cartas.add_widget(
                Label(
                    text="No se encontraron cartas con los filtros seleccionados.",
                    size_hint_y=None,
                    height=80,
                    color=(0.75, 0.80, 0.85, 1),
                )
            )
            return

        for c in cartas_filtradas:
            tarjeta = TarjetaAlbum(
                datos_carta=c,
                get_esencia_cb=lambda: self.esencia_actual,
                on_inventory_changed=self.cargar_inventario_desde_json,
            )
            self.grilla_cartas.add_widget(tarjeta)

    def ejecutar_reciclaje_ui(self, instance):
        from src.domain.craft_system import CraftSystem

        resultado = CraftSystem.reciclar_excesos()
        if resultado["exito"]:
            self.cargar_inventario_desde_json()
            self.lbl_titulo.text = (
                f"♻️ ¡Moliste {resultado['cartas_rotas']} cartas por +{resultado['esencia_obtenida']} ✨!"
            )
        else:
            self.lbl_titulo.text = f"❌ {resultado['mensaje']}"

    def cambiar_a_menu(self):
        from src.domain.tutorial_manager import TutorialManager
        if TutorialManager.get_interlude_stage() == "collection":
            TutorialManager.mark_step_completed("interlude_collection")
        self.tutorial_overlay.clear_all()
        self.manager.current = "menu_screen"

    def abrir_deck_builder(self, instance):
        from src.domain.tutorial_manager import TutorialManager
        if TutorialManager.get_interlude_stage() == "collection":
            TutorialManager.mark_step_completed("interlude_collection")
        self.tutorial_overlay.clear_all()
        self.manager.current = "deck_builder_screen"