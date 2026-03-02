"""
Componente PaletCard - Card reutilizable para mostrar información de un palet

Este componente puede renderizarse en dos estilos:
- 'simple': Vista compacta con bordes de colores
- 'detailed': Vista tipo tabla con más detalles
"""

import customtkinter as ctk
from typing import Optional, Literal
from models import Palet
import config
from gui.styles.colors import COLORS, get_hover_color


class PaletCard(ctk.CTkFrame):
    """Card que muestra información de un palet"""

    def __init__(
        self,
        parent,
        palet: Palet,
        altura_objetivo: float,
        style: Literal['simple', 'detailed'] = 'simple',
        **kwargs
    ):
        """
        Args:
            parent: Widget padre
            palet: Palet a mostrar
            altura_objetivo: Altura objetivo para calcular desviación
            style: Estilo del card ('simple' o 'detailed')
        """
        super().__init__(parent, **kwargs)

        self.palet = palet
        self.altura_objetivo = altura_objetivo
        self.style = style
        self.colors = COLORS

        self._render()

    def _render(self):
        """Renderiza el card según el estilo seleccionado"""
        if self.style == 'simple':
            self._render_simple()
        else:
            self._render_detailed()

    def _render_simple(self):
        """Renderiza el card en estilo simple con bordes de colores"""
        altura_equiv = self.palet.altura_equivalente()
        desviacion = altura_equiv - self.altura_objetivo

        # Determinar color y estado
        if abs(desviacion) <= config.TOLERANCIA_DESVIACION:
            border_color = self.colors['success']
            status = "ÓPTIMO"
        elif self.palet.en_altura_maxima():
            border_color = self.colors['warning']
            status = "ALTURA MÁXIMA"
        else:
            border_color = self.colors['accent']
            status = "NORMAL"

        # Configurar frame principal
        self.configure(
            fg_color=self.colors['bg_light'],
            corner_radius=8,
            border_width=2,
            border_color=border_color
        )

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(12, 8))

        left_frame = ctk.CTkFrame(header, fg_color="transparent")
        left_frame.pack(side="left", fill="x", expand=True)

        title_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        title_frame.pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text=f"PALET {self.palet.id}",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors['text_primary']
        ).pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text=f"  {self.palet.tipo.nombre}",
            font=("Segoe UI", 12),
            text_color=self.colors['text_secondary']
        ).pack(side="left")

        right_frame = ctk.CTkFrame(header, fg_color="transparent")
        right_frame.pack(side="right")

        metrics_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        metrics_frame.pack(side="right")

        ctk.CTkLabel(
            metrics_frame,
            text=status,
            font=("Segoe UI", 9, "bold"),
            text_color=border_color
        ).pack(side="right", padx=8)

        ctk.CTkLabel(
            metrics_frame,
            text=f"{altura_equiv:.1f} cajas",
            font=("Segoe UI", 13, "bold"),
            text_color=self.colors['text_primary']
        ).pack(side="right", padx=8)

        ctk.CTkLabel(
            metrics_frame,
            text=f"Desv: {desviacion:+.1f}",
            font=("Segoe UI", 11),
            text_color=self.colors['text_secondary']
        ).pack(side="right", padx=8)

        # Separator
        separator = ctk.CTkFrame(self, fg_color=self.colors['border'], height=1)
        separator.pack(fill="x", padx=20, pady=(0, 8))

        # Content (products list)
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="x", padx=20, pady=(10, 12))

        for asig in self.palet.asignaciones:
            prod_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
            prod_frame.pack(fill="x", pady=2)

            ctk.CTkLabel(
                prod_frame,
                text=f"{asig.cantidad}x",
                font=("Segoe UI", 15, "bold"),
                text_color=self.colors['primary'],
                width=55
            ).pack(side="left", padx=(0, 12))

            nombre = asig.producto.nombre
            if len(nombre) > 60:
                nombre = nombre[:57] + "..."

            ctk.CTkLabel(
                prod_frame,
                text=nombre,
                font=("Segoe UI", 14),
                text_color=self.colors['text_primary'],
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                prod_frame,
                text=asig.producto.tipo_caja.nombre_corto,
                font=("Segoe UI", 13, "bold"),
                text_color=self.colors['secondary']
            ).pack(side="right", padx=10)

    def _render_detailed(self):
        """Renderiza el card en estilo detallado tipo tabla"""
        altura_equiv = self.palet.altura_equivalente()
        desviacion = altura_equiv - self.altura_objetivo

        # Configurar frame principal
        self.configure(
            fg_color=self.colors['bg_light'],
            corner_radius=8
        )

        # Header
        header = ctk.CTkFrame(self, fg_color=self.colors['bg_card'])
        header.pack(fill="x", padx=0, pady=0)

        header_content = ctk.CTkFrame(header, fg_color="transparent")
        header_content.pack(fill="x", padx=25, pady=18)

        title_container = ctk.CTkFrame(header_content, fg_color="transparent")
        title_container.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_container,
            text=f"PALET {self.palet.id}",
            font=("Segoe UI", 15, "bold"),
            text_color=self.colors['text_primary']
        ).pack(side="left")

        ctk.CTkLabel(
            title_container,
            text=f"  •  {self.palet.tipo.nombre}  •  {self.palet.clasificacion()}",
            font=("Segoe UI", 12),
            text_color=self.colors['text_secondary']
        ).pack(side="left", padx=10)

        metrics_container = ctk.CTkFrame(header_content, fg_color="transparent")
        metrics_container.pack(side="right")

        ctk.CTkLabel(
            metrics_container,
            text=f"Altura: {altura_equiv:.2f} cajas equiv.",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors['text_primary']
        ).pack(side="left", padx=15)

        desv_color = self.colors['success'] if abs(desviacion) <= config.TOLERANCIA_DESVIACION else self.colors['warning']
        ctk.CTkLabel(
            metrics_container,
            text=f"Desviación: {desviacion:+.2f}",
            font=("Segoe UI", 11),
            text_color=desv_color
        ).pack(side="left", padx=15)

        # Table
        table_frame = ctk.CTkFrame(self, fg_color="transparent")
        table_frame.pack(fill="x", padx=25, pady=20)

        # Table header
        table_header = ctk.CTkFrame(table_frame, fg_color=self.colors['bg_secondary'], corner_radius=4)
        table_header.pack(fill="x", pady=(0, 10))

        header_row = ctk.CTkFrame(table_header, fg_color="transparent")
        header_row.pack(fill="x", padx=15, pady=10)

        ctk.CTkLabel(
            header_row,
            text="CANTIDAD",
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors['text_secondary'],
            width=80
        ).pack(side="left", padx=5)

        ctk.CTkLabel(
            header_row,
            text="PRODUCTO",
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors['text_secondary'],
            anchor="w"
        ).pack(side="left", fill="x", expand=True, padx=5)

        ctk.CTkLabel(
            header_row,
            text="TIPO CAJA",
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors['text_secondary'],
            width=100
        ).pack(side="left", padx=5)

        ctk.CTkLabel(
            header_row,
            text="EQUIV.",
            font=("Segoe UI", 10, "bold"),
            text_color=self.colors['text_secondary'],
            width=80
        ).pack(side="left", padx=5)

        # Table rows
        for asig in self.palet.asignaciones:
            row_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
            row_frame.pack(fill="x", pady=3)

            ctk.CTkLabel(
                row_frame,
                text=str(asig.cantidad),
                font=("Segoe UI", 11, "bold"),
                text_color=self.colors['primary'],
                width=80
            ).pack(side="left", padx=5)

            nombre = asig.producto.nombre
            if len(nombre) > 70:
                nombre = nombre[:67] + "..."

            ctk.CTkLabel(
                row_frame,
                text=nombre,
                font=("Segoe UI", 11),
                text_color=self.colors['text_primary'],
                anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=5)

            ctk.CTkLabel(
                row_frame,
                text=asig.producto.tipo_caja.nombre_corto,
                font=("Segoe UI", 10),
                text_color=self.colors['text_secondary'],
                width=100
            ).pack(side="left", padx=5)

            equiv = asig.cantidad * asig.producto.tipo_caja.factor_conversion
            ctk.CTkLabel(
                row_frame,
                text=f"{equiv:.2f}",
                font=("Segoe UI", 11),
                text_color=self.colors['text_secondary'],
                width=80
            ).pack(side="left", padx=5)
