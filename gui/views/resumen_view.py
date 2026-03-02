"""
ResumenView - Vista de resumen ejecutivo

Muestra un resumen rápido con KPIs principales y lista de palets.
"""

import customtkinter as ctk
from typing import Optional
from models import EstadoPaletizacion, InfoModoOperacion
from gui.views.base_view import BaseView
from gui.components.info_modo_card import InfoModoCard
from gui.components.palet_card import PaletCard


class ResumenView(BaseView):
    """Vista de resumen ejecutivo con métricas clave"""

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

        # Info modo card
        if self.info_modo:
            info_card = InfoModoCard(container, self.info_modo)
            info_card.grid(row=0, column=0, sticky="ew", pady=(0, 25))

        # KPIs principales
        self._crear_kpis_principales(container, row=1)

        # Lista de palets
        self._crear_lista_palets(container, row=2)

    def limpiar(self):
        """Limpia la vista"""
        self._limpiar_widgets()

    def _crear_kpis_principales(self, parent, row=0):
        """Crea los KPIs principales"""
        kpis_frame = ctk.CTkFrame(parent, fg_color="transparent")
        kpis_frame.grid(row=row, column=0, sticky="ew", pady=(0, 30))
        kpis_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        altura_prom = self.estado.altura_promedio()
        desv_std = self.estado.desviacion_estandar()
        num_palets = len(self.estado.palets)
        num_maximos = self.estado.num_palets_altura_maxima()

        kpis = [
            ("Total Palets", f"{num_palets}", self.colors['primary']),
            ("Altura Promedio", f"{altura_prom:.1f} cajas", self.colors['accent']),
            ("Desviación Std", f"{desv_std:.2f}", self.colors['secondary']),
            ("Altura Máxima", f"{num_maximos}/{num_palets}",
             self.colors['warning'] if num_maximos > 0 else self.colors['success'])
        ]

        for idx, (titulo, valor, color) in enumerate(kpis):
            card = ctk.CTkFrame(
                kpis_frame,
                fg_color=self.colors['bg_light'],
                corner_radius=10
            )
            card.grid(row=0, column=idx, padx=8, sticky="ew")

            ctk.CTkLabel(
                card,
                text=titulo,
                font=("Segoe UI", 11),
                text_color=self.colors['text_secondary']
            ).pack(pady=(20, 5))

            ctk.CTkLabel(
                card,
                text=valor,
                font=("Segoe UI", 24, "bold"),
                text_color=color
            ).pack(pady=(0, 20))

    def _crear_lista_palets(self, parent, row=0):
        """Crea la lista visual de palets"""
        lista_frame = ctk.CTkFrame(parent, fg_color="transparent")
        lista_frame.grid(row=row, column=0, sticky="nsew")
        lista_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            lista_frame,
            text="DISTRIBUCIÓN DE PALETS",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary']
        ).grid(row=0, column=0, sticky="w", pady=(0, 15))

        altura_objetivo = self.estado.altura_promedio()

        for idx, palet in enumerate(self.estado.palets):
            palet_card = PaletCard(lista_frame, palet, altura_objetivo, style='simple')
            palet_card.grid(row=idx+1, column=0, sticky="ew", pady=6)
