import json
import os
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from src.domain.shop_system import ShopSystem
from src.domain.pvp_reward_system import PvPRewardSystem
from src.domain.grid_background import FondoCuadriculado
from src.infrastructure.path_manager import PathManager


class TarjetaOferta(BoxLayout):
    """Componente visual para cada oferta (esencia diaria o canje PvP)."""

    def __init__(self, id_carta, nombre, coste, rareza, tipo, precio, funcion_compra, icono="✨", subtexto=None, item_id=None, precio_original=None, descuento_pct=0, **kwargs):
        super().__init__(orientation='vertical', padding=10, spacing=8, **kwargs)

        if tipo == 'spell':
            color_fondo = (0.5, 0.2, 0.6, 1)  # Morado
        elif tipo == 'building':
            color_fondo = (0.2, 0.5, 0.3, 1)  # Verde
        elif tipo in ('coins', 'tickets'):
            color_fondo = (0.18, 0.52, 0.42, 1)
        else:
            color_fondo = (0.8, 0.6, 0.2, 1) if rareza == "Excelencia" else (0.1, 0.4, 0.6, 1)

        if subtexto is None:
            if descuento_pct and precio_original is not None:
                subtexto = (
                    f"{nombre}\nCoste: {coste}E  |  [{rareza}]\n"
                    f"[color=#7CFC98]-{descuento_pct}% OFF[/color]  [s]{precio_original}[/s] → {precio} {icono}"
                )
            else:
                subtexto = f"{nombre}\nCoste: {coste}E\n[{rareza}]"

        self.add_widget(Label(text=subtexto, halign='center', markup=True, size_hint_y=0.5))

        self.btn_comprar = Button(
            text=f"🛒 Canjear\n({precio} {icono})",
            background_color=color_fondo,
            halign='center'
        )
        self.btn_comprar.card_id = id_carta
        self.btn_comprar.item_id = item_id
        self.btn_comprar.precio = precio
        self.btn_comprar.nombre_carta = nombre
        self.btn_comprar.bind(on_release=funcion_compra)

        self.add_widget(self.btn_comprar)


class PantallaTienda(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ruta_perfil = PathManager.get_user_profile_path()
        self.modo_tienda = "esencias"  # "esencias" | "pvp"

        fondo_grilla = FondoCuadriculado(size=self.size)
        self.add_widget(fondo_grilla, index=0)

        layout_principal = BoxLayout(orientation='vertical', padding=20, spacing=15)

        self.lbl_divisas = Label(text="TIENDA DE ESENCIAS  |  ✨ Esencia Actual: --", font_size='18sp', size_hint_y=0.12)
        layout_principal.add_widget(self.lbl_divisas)

        self.vitrina = GridLayout(rows=1, cols=3, spacing=15, size_hint_y=0.73)
        layout_principal.add_widget(self.vitrina)

        layout_botones = BoxLayout(orientation='horizontal', spacing=15, size_hint_y=0.15)

        btn_volver = Button(text="Volver al Menú", background_color=(0.7, 0.2, 0.2, 1), size_hint_x=0.33)
        btn_volver.bind(on_release=lambda x: self.cambiar_a_menu())

        self.btn_toggle_modo = Button(text="🏅 Tienda PvP (Décimas)", background_color=(0.18, 0.48, 0.72, 1), size_hint_x=0.34)
        self.btn_toggle_modo.bind(on_release=lambda x: self.alternar_modo_tienda())

        btn_banner = Button(text="Ir al Banner", background_color=(0.7, 0.2, 0.2, 1), size_hint_x=0.33)
        btn_banner.bind(on_release=lambda x: self.cambiar_a_banner())

        layout_botones.add_widget(btn_volver)
        layout_botones.add_widget(self.btn_toggle_modo)
        layout_botones.add_widget(btn_banner)
        layout_principal.add_widget(layout_botones)

        self.add_widget(layout_principal)

    def on_enter(self):
        self.actualizar_interfaz_tienda()

    def alternar_modo_tienda(self):
        self.modo_tienda = "pvp" if self.modo_tienda == "esencias" else "esencias"
        self.btn_toggle_modo.text = (
            "✨ Tienda Esencias" if self.modo_tienda == "pvp" else "🏅 Tienda PvP (Décimas)"
        )
        self.actualizar_interfaz_tienda()

    def actualizar_interfaz_tienda(self):
        self.vitrina.clear_widgets()

        perfil = {}
        if os.path.exists(self.ruta_perfil):
            with open(self.ruta_perfil, "r", encoding="utf-8") as f:
                perfil = json.load(f)

        if self.modo_tienda == "pvp":
            decimas = PvPRewardSystem.obtener_decimas(self.ruta_perfil)
            self.lbl_divisas.text = f"🏅 CANJEO PVP  |  Mis Décimas: {decimas}"
            for item in PvPRewardSystem.obtener_catalogo():
                tarjeta = TarjetaOferta(
                    id_carta=item.get("card_id"),
                    item_id=item["item_id"],
                    nombre=item["nombre"],
                    coste=0,
                    rareza=item["rareza"],
                    tipo=item["tipo"],
                    precio=item["costo_decimas"],
                    icono="🏅",
                    subtexto=f"{item['nombre']}\n[{item['rareza']}]\n{item['descripcion']}",
                    funcion_compra=self.procesar_canje_pvp,
                )
                self.vitrina.add_widget(tarjeta)
            return

        self.lbl_divisas.text = f"🏪 ROTACIÓN DIARIA (-20%)  |  ✨ Mis Esencias: {perfil.get('craft_essence', 0)}"
        ofertas_hoy = ShopSystem.obtener_rotacion_diaria()

        for o in ofertas_hoy:
            tarjeta = TarjetaOferta(
                id_carta=o["id"],
                nombre=o["nombre"],
                coste=o["coste_energia"],
                rareza=o["rareza"],
                tipo=o["tipo"],
                precio=o["precio_esencia"],
                precio_original=o.get("precio_original"),
                descuento_pct=o.get("descuento_pct", 0),
                funcion_compra=self.procesar_canje
            )
            self.vitrina.add_widget(tarjeta)

    def procesar_canje(self, instance):
        resultado = ShopSystem.comprar_carta_tienda(instance.card_id, instance.precio)
        if resultado["exito"]:
            self.lbl_divisas.text = f"🎉 ¡Canjeado con éxito: {instance.nombre_carta}!  |  ✨ Restante: {resultado['nueva_esencia']}"
            self.actualizar_interfaz_tienda()
        else:
            self.lbl_divisas.text = f"❌ {resultado['mensaje']}"

    def procesar_canje_pvp(self, instance):
        resultado = PvPRewardSystem.canjear_item_pvp(instance.item_id, self.ruta_perfil)
        if resultado["exito"]:
            self.actualizar_interfaz_tienda()
            self.lbl_divisas.text = (
                f"🎉 {resultado['mensaje']}  |  🏅 Restante: {resultado['decimas_restantes']}"
            )
        else:
            self.lbl_divisas.text = f"❌ {resultado['mensaje']}"

    def cambiar_a_menu(self):
        self.manager.current = 'menu_screen'

    def cambiar_a_banner(self):
        self.manager.current = 'banner_screen'
