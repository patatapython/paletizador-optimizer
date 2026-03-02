"""
Componente InfoModoCard - Card que muestra información del modo de operación

Muestra el modo detectado (HOLGADO, REMONTADO, IMPOSIBLE) con colores
apropiados y detalles relevantes según el modo.
"""

import customtkinter as ctk
from typing import List, Tuple
from models import InfoModoOperacion
from gui.styles.colors import COLORS, get_color_modo


class InfoModoCard(ctk.CTkFrame):
    """Card que muestra información del modo de operación"""

    def __init__(
        self,
        parent,
        info_modo: InfoModoOperacion,
        **kwargs
    ):
        """
        Args:
            parent: Widget padre
            info_modo: Información del modo de operación
        """
        # No llamamos super().__init__ todavía porque necesitamos
        # determinar los colores primero
        self.info_modo = info_modo
        self.colors = COLORS

        # Obtener color, emoji y bg_color según el modo
        color, emoji, bg_color = get_color_modo(info_modo.modo)
        self.mode_color = color
        self.mode_emoji = emoji
        self.mode_bg_color = bg_color

        # Ahora inicializamos el frame con el bg_color apropiado
        super().__init__(
            parent,
            fg_color=bg_color,
            corner_radius=10,
            border_width=2,
            border_color=color,
            **kwargs
        )

        self._render()

    def _render(self):
        """Renderiza el card"""
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="x", padx=25, pady=20)

        # Título
        ctk.CTkLabel(
            content_frame,
            text=f"{self.mode_emoji} MODO DE OPERACIÓN: {self.info_modo.modo}",
            font=("Segoe UI", 18, "bold"),
            text_color=self.mode_color
        ).pack(anchor="w", pady=(0, 10))

        # Frame de detalles
        details_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        details_frame.pack(fill="x")

        # Construir lista de detalles según el modo
        details = self._build_details()

        # Renderizar cada detalle
        for label_text, value_text in details:
            detail_row = ctk.CTkFrame(details_frame, fg_color="transparent")
            detail_row.pack(fill="x", pady=3)

            ctk.CTkLabel(
                detail_row,
                text=label_text,
                font=("Segoe UI", 12),
                text_color=self.colors['text_primary'],
                anchor="w"
            ).pack(side="left")

            ctk.CTkLabel(
                detail_row,
                text=value_text,
                font=("Segoe UI", 12, "bold"),
                text_color=self.mode_color,
                anchor="e"
            ).pack(side="right")

    def _build_details(self) -> List[Tuple[str, str]]:
        """
        Construye la lista de detalles a mostrar según el modo.

        Returns:
            Lista de tuplas (etiqueta, valor)
        """
        details = []

        # Información específica según el modo
        if self.info_modo.modo == "HOLGADO":
            details.append(("Holgura Total:", f"{self.info_modo.holgura:.2f} cajas equiv."))
            details.append(("Holgura por Palet:", f"{self.info_modo.holgura_por_palet:.2f} cajas equiv."))
        elif self.info_modo.modo == "REMONTADO":
            details.append(("Exceso Total:", f"{self.info_modo.exceso:.2f} cajas equiv."))
            details.append(("Exceso por Palet:", f"{self.info_modo.exceso_por_palet:.2f} cajas equiv."))
        elif self.info_modo.modo == "IMPOSIBLE":
            details.append(("Exceso sobre Máxima:", f"{self.info_modo.exceso:.2f} cajas equiv."))

        return details
