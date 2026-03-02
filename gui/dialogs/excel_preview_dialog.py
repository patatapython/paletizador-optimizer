"""
Diálogo de preview para confirmar plataformas detectadas del Excel.

Muestra un resumen de las plataformas encontradas antes de procesar.
"""

import customtkinter as ctk
from typing import Dict, Optional
from excel_parser import PedidoPlataforma


class ExcelPreviewDialog(ctk.CTkToplevel):
    """
    Diálogo modal para confirmar plataformas detectadas.

    Muestra un resumen de cada plataforma (productos, palets) y permite
    al usuario confirmar antes de iniciar el procesamiento batch.
    """

    def __init__(self, parent, pedidos: Dict[str, PedidoPlataforma], archivo_excel: str):
        """
        Args:
            parent: Ventana padre
            pedidos: Dict con pedidos por plataforma
            archivo_excel: Nombre del archivo Excel
        """
        super().__init__(parent)

        self.pedidos = pedidos
        self.archivo_excel = archivo_excel
        self.confirmado = False
        self.generar_etiquetas = ctk.BooleanVar(value=False)  # Por defecto: NO generar (dar control)

        # Estado de expansión de cards
        self.cards_expandidas = {plataforma: False for plataforma in pedidos.keys()}

        # Configuración ventana
        self.title("Preview - Plataformas Detectadas")
        self.geometry("700x600")
        self.resizable(False, False)

        # Centrar en pantalla
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (700 // 2)
        y = (self.winfo_screenheight() // 2) - (600 // 2)
        self.geometry(f"+{x}+{y}")

        # Modal
        self.transient(parent)
        self.grab_set()

        self._crear_widgets()

    def _crear_widgets(self):
        """Crea los widgets del diálogo"""

        # Frame principal con padding
        main_frame = ctk.CTkFrame(self, fg_color="white")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Título
        title_label = ctk.CTkLabel(
            main_frame,
            text=f"📊 Excel Pedido",
            font=("Arial", 22, "bold"),
            text_color="#1a1a1a"
        )
        title_label.pack(pady=(10, 5))

        # Nombre archivo
        archivo_label = ctk.CTkLabel(
            main_frame,
            text=self.archivo_excel,
            font=("Arial", 12),
            text_color="#666666"
        )
        archivo_label.pack(pady=(0, 5))

        # Mensaje
        mensaje = ctk.CTkLabel(
            main_frame,
            text=f"Se detectaron {len(self.pedidos)} plataformas válidas. Click para ver detalles:",
            font=("Arial", 13),
            text_color="#333333"
        )
        mensaje.pack(pady=(5, 15))

        # Frame scrollable para la lista de plataformas
        self.scroll_frame = ctk.CTkScrollableFrame(
            main_frame,
            height=300,
            fg_color="#f5f5f5"
        )
        self.scroll_frame.pack(fill="both", expand=True, pady=(0, 15))

        # Mostrar cada plataforma
        self.card_frames = {}
        for plataforma, pedido in sorted(self.pedidos.items()):
            card_frame = self._crear_card_plataforma(self.scroll_frame, plataforma, pedido)
            self.card_frames[plataforma] = card_frame

        # Separador
        separator = ctk.CTkFrame(main_frame, height=2, fg_color="#e0e0e0")
        separator.pack(fill="x", pady=(10, 10))

        # Checkbox: Generar etiquetas automáticamente (opcional)
        info_label = ctk.CTkLabel(
            main_frame,
            text="Nota: Podrás generar etiquetas individualmente después",
            font=("Arial", 11, "italic"),
            text_color="#666666"
        )
        info_label.pack(pady=(0, 10))

        # Frame de botones
        buttons_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        buttons_frame.pack(fill="x", pady=(10, 0))

        # Botón cancelar
        btn_cancelar = ctk.CTkButton(
            buttons_frame,
            text="❌ Cancelar",
            command=self._cancelar,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            width=140,
            height=45,
            font=("Arial", 13, "bold"),
            corner_radius=8
        )
        btn_cancelar.pack(side="left", padx=(0, 10))

        # Botón procesar (MÁS GRANDE Y VISIBLE)
        btn_procesar = ctk.CTkButton(
            buttons_frame,
            text="🚀 PROCESAR TODO",
            command=self._confirmar,
            fg_color="#16a34a",
            hover_color="#15803d",
            width=240,
            height=45,
            font=("Arial", 15, "bold"),
            corner_radius=8
        )
        btn_procesar.pack(side="right")

    def _crear_card_plataforma(self, parent, plataforma: str, pedido: PedidoPlataforma):
        """
        Crea una tarjeta expandible con el resumen de una plataforma.

        Args:
            parent: Widget padre
            plataforma: Nombre de la plataforma
            pedido: Datos del pedido
        """
        # Card principal (clickable)
        card_container = ctk.CTkFrame(parent, corner_radius=8, fg_color="white")
        card_container.pack(fill="x", pady=5, padx=5)

        # Header clickable
        header = ctk.CTkFrame(card_container, corner_radius=8, fg_color="#e8f5e9", cursor="hand2")
        header.pack(fill="x", padx=2, pady=2)

        # Bind click para expandir/contraer
        header.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Frame interno del header
        inner_header = ctk.CTkFrame(header, fg_color="transparent")
        inner_header.pack(fill="x", padx=15, pady=12)

        # Icono expandir/contraer (izquierda)
        self.icono_expand = ctk.CTkLabel(
            inner_header,
            text="▶",
            font=("Arial", 14, "bold"),
            text_color="#2d5016",
            width=20
        )
        self.icono_expand.pack(side="left", padx=(0, 10))
        self.icono_expand.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Nombre plataforma
        nombre_label = ctk.CTkLabel(
            inner_header,
            text=plataforma,
            font=("Arial", 16, "bold"),
            text_color="#1a1a1a",
            anchor="w"
        )
        nombre_label.pack(side="left")
        nombre_label.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Info derecha (productos, sumatorio y palets)
        info_frame = ctk.CTkFrame(inner_header, fg_color="transparent")
        info_frame.pack(side="right")

        # Productos
        productos_text = f"{len(pedido.productos)} productos"
        productos_label = ctk.CTkLabel(
            info_frame,
            text=productos_text,
            font=("Arial", 12),
            text_color="#1976d2"
        )
        productos_label.pack(side="left", padx=10)
        productos_label.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Sumatorio (NUEVO)
        sumatorio_text = f"Σ={pedido.sumatorio_equiv:.1f}"
        sumatorio_label = ctk.CTkLabel(
            info_frame,
            text=sumatorio_text,
            font=("Arial", 11, "bold"),
            text_color="#9c27b0"
        )
        sumatorio_label.pack(side="left", padx=10)
        sumatorio_label.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Palets
        palets_text = f"{pedido.num_palets_metro}M + {pedido.num_palets_euro}E"
        palets_label = ctk.CTkLabel(
            info_frame,
            text=palets_text,
            font=("Arial", 12, "bold"),
            text_color="#f57c00"
        )
        palets_label.pack(side="left")
        palets_label.bind("<Button-1>", lambda e: self._toggle_card(plataforma))

        # Frame de detalles (inicialmente oculto)
        detalles_frame = ctk.CTkFrame(card_container, fg_color="#fafafa")
        # NO lo mostramos aún (se muestra al expandir)

        # Guardar referencia
        card_container.detalles_frame = detalles_frame
        card_container.icono_label = self.icono_expand
        card_container.pedido = pedido

        return card_container

    def _toggle_card(self, plataforma: str):
        """
        Expande o contrae una card de plataforma.

        Args:
            plataforma: Nombre de la plataforma
        """
        card = self.card_frames[plataforma]
        esta_expandida = self.cards_expandidas[plataforma]

        if esta_expandida:
            # Contraer
            card.detalles_frame.pack_forget()
            card.icono_label.configure(text="▶")
            self.cards_expandidas[plataforma] = False
        else:
            # Expandir - crear contenido si no existe
            if not card.detalles_frame.winfo_children():
                self._crear_contenido_expandido(card.detalles_frame, card.pedido)

            card.detalles_frame.pack(fill="x", padx=2, pady=(0, 2))
            card.icono_label.configure(text="▼")
            self.cards_expandidas[plataforma] = True

    def _crear_contenido_expandido(self, parent, pedido: PedidoPlataforma):
        """
        Crea el contenido expandido con la lista de productos.

        Args:
            parent: Frame padre
            pedido: Datos del pedido
        """
        # Padding interno
        content = ctk.CTkFrame(parent, fg_color="transparent")
        content.pack(fill="x", padx=15, pady=10)

        # Título
        titulo = ctk.CTkLabel(
            content,
            text="Productos detectados:",
            font=("Arial", 12, "bold"),
            text_color="#333333",
            anchor="w"
        )
        titulo.pack(anchor="w", pady=(0, 8))

        # Scrollable frame para productos
        productos_scroll = ctk.CTkScrollableFrame(
            content,
            height=150,
            fg_color="white",
            corner_radius=6
        )
        productos_scroll.pack(fill="both", expand=True)

        # Listar productos
        for i, prod in enumerate(pedido.productos):
            # Frame por producto
            prod_frame = ctk.CTkFrame(
                productos_scroll,
                fg_color="#f9f9f9" if i % 2 == 0 else "white",
                corner_radius=4
            )
            prod_frame.pack(fill="x", pady=2, padx=2)

            # Contenido
            prod_inner = ctk.CTkFrame(prod_frame, fg_color="transparent")
            prod_inner.pack(fill="x", padx=8, pady=6)

            # Nombre producto
            nombre = ctk.CTkLabel(
                prod_inner,
                text=prod.nombre,
                font=("Arial", 11),
                text_color="#1a1a1a",
                anchor="w"
            )
            nombre.pack(side="left")

            # Cantidad + tipo
            cantidad_tipo = ctk.CTkLabel(
                prod_inner,
                text=f"{prod.cantidad} cajas  |  {prod.tipo_caja}",
                font=("Arial", 10, "bold"),
                text_color="#666666"
            )
            cantidad_tipo.pack(side="right")

    def _confirmar(self):
        """Usuario confirma el procesamiento"""
        self.confirmado = True
        self.grab_release()
        self.destroy()

    def _cancelar(self):
        """Usuario cancela"""
        self.confirmado = False
        self.grab_release()
        self.destroy()

    def obtener_confirmacion(self) -> tuple[bool, bool]:
        """
        Espera a que el usuario confirme o cancele.

        Returns:
            tuple: (confirmado, generar_etiquetas)
        """
        self.wait_window()
        return self.confirmado, self.generar_etiquetas.get()
