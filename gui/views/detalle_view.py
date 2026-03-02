"""
DetalleView - Vista de reporte detallado

Muestra información detallada palet por palet en formato tabla.
"""

import customtkinter as ctk
from models import EstadoPaletizacion, InfoModoOperacion
from gui.views.base_view import BaseView
from gui.components.info_modo_card import InfoModoCard
from gui.components.palet_card import PaletCard


class DetalleView(BaseView):
    """Vista detallada palet por palet"""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)

    def actualizar_datos(self, estado: EstadoPaletizacion, info_modo: InfoModoOperacion):
        """Actualiza la vista con nuevos datos"""
        self.estado = estado
        self.info_modo = info_modo

        # Limpiar vista actual
        self.limpiar()

        # Crear container
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=40, pady=30)
        container.grid_columnconfigure(0, weight=1)

        # Info modo
        if self.info_modo:
            info_card = InfoModoCard(container, self.info_modo)
            info_card.grid(row=0, column=0, sticky="ew", pady=(0, 25))

        # Resumen general
        self._crear_resumen_general(container, row=1)

        # Análisis detallado de palets
        self._crear_analisis_palets_detallado(container, row=2)

    def limpiar(self):
        """Limpia la vista"""
        self._limpiar_widgets()

    def _crear_resumen_general(self, parent, row=0):
        """Crea el resumen general del reporte"""
        resumen_frame = ctk.CTkFrame(
            parent,
            fg_color=self.colors['bg_card'],
            corner_radius=10
        )
        resumen_frame.grid(row=row, column=0, sticky="ew", pady=(0, 25))

        content = ctk.CTkFrame(resumen_frame, fg_color="transparent")
        content.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            content,
            text="RESUMEN GENERAL",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary']
        ).pack(anchor="w", pady=(0, 15))

        # Métricas
        metricas = [
            ("Total de Palets:", f"{len(self.estado.palets)}"),
            ("Altura Promedio:", f"{self.estado.altura_promedio():.2f} cajas equiv."),
            ("Desviación Estándar:", f"{self.estado.desviacion_estandar():.2f}"),
            ("Palets en Altura Máxima:", f"{self.estado.num_palets_altura_maxima()}")
        ]

        for label_text, value_text in metricas:
            metric_row = ctk.CTkFrame(content, fg_color="transparent")
            metric_row.pack(fill="x", pady=3)

            ctk.CTkLabel(
                metric_row,
                text=label_text,
                font=("Segoe UI", 12),
                text_color=self.colors['text_secondary'],
                anchor="w"
            ).pack(side="left")

            ctk.CTkLabel(
                metric_row,
                text=value_text,
                font=("Segoe UI", 12, "bold"),
                text_color=self.colors['text_primary'],
                anchor="e"
            ).pack(side="right")

    def _crear_analisis_palets_detallado(self, parent, row=0):
        """Crea el análisis detallado de todos los palets"""
        analisis_frame = ctk.CTkFrame(parent, fg_color="transparent")
        analisis_frame.grid(row=row, column=0, sticky="ew")
        analisis_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            analisis_frame,
            text="ANÁLISIS DETALLADO POR PALET",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary']
        ).grid(row=0, column=0, sticky="w", pady=(0, 15))

        altura_objetivo = self.estado.altura_promedio()

        for idx, palet in enumerate(self.estado.palets):
            palet_card = PaletCard(analisis_frame, palet, altura_objetivo, style='detailed')
            palet_card.grid(row=idx+1, column=0, sticky="ew", pady=8)
