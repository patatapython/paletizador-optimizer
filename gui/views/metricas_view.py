"""
MetricasView - Vista de métricas y KPIs

Muestra métricas estadísticas y análisis de eficiencia.
"""

import customtkinter as ctk
from models import EstadoPaletizacion, InfoModoOperacion
from gui.views.base_view import BaseView
from gui.components.info_modo_card import InfoModoCard
import config


class MetricasView(BaseView):
    """Vista de métricas y análisis estadístico"""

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

        # Métricas estadísticas
        self._crear_metricas_estadisticas(container, row=1)

        # Métricas de eficiencia
        self._crear_metricas_eficiencia(container, row=2)

    def limpiar(self):
        """Limpia la vista"""
        self._limpiar_widgets()

    def _crear_metricas_estadisticas(self, parent, row=0):
        """Crea las métricas estadísticas"""
        stats_frame = ctk.CTkFrame(
            parent,
            fg_color=self.colors['bg_card'],
            corner_radius=10
        )
        stats_frame.grid(row=row, column=0, sticky="ew", pady=(0, 25))

        content = ctk.CTkFrame(stats_frame, fg_color="transparent")
        content.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            content,
            text="MÉTRICAS ESTADÍSTICAS",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary']
        ).pack(anchor="w", pady=(0, 15))

        metricas = [
            ("Altura Promedio:", f"{self.estado.altura_promedio():.2f} cajas equiv."),
            ("Desviación Estándar:", f"{self.estado.desviacion_estandar():.2f}"),
            ("Tolerancia Configurada:", f"{config.TOLERANCIA_DESVIACION:.2f}"),
            ("Palets Óptimos:", self._calcular_palets_optimos()),
            ("Palets en Altura Máxima:", f"{self.estado.num_palets_altura_maxima()}"),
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

    def _crear_metricas_eficiencia(self, parent, row=0):
        """Crea las métricas de eficiencia"""
        eff_frame = ctk.CTkFrame(
            parent,
            fg_color=self.colors['bg_card'],
            corner_radius=10
        )
        eff_frame.grid(row=row, column=0, sticky="ew", pady=(0, 25))

        content = ctk.CTkFrame(eff_frame, fg_color="transparent")
        content.pack(fill="x", padx=25, pady=20)

        ctk.CTkLabel(
            content,
            text="MÉTRICAS DE EFICIENCIA",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary']
        ).pack(anchor="w", pady=(0, 15))

        # Calcular eficiencia
        capacidad_usada = sum(p.altura_equivalente() for p in self.estado.palets)
        capacidad_normal = self.info_modo.capacidad_normal
        eficiencia_normal = (capacidad_usada / capacidad_normal * 100) if capacidad_normal > 0 else 0

        metricas = [
            ("Capacidad Utilizada:", f"{capacidad_usada:.2f} cajas equiv."),
            ("Capacidad Normal:", f"{capacidad_normal:.2f} cajas equiv."),
            ("Eficiencia vs Normal:", f"{eficiencia_normal:.1f}%"),
            ("Total Cajas Asignadas:", f"{self.estado.total_cajas_asignadas()}"),
            ("Total Cajas Pedido:", f"{self.estado.total_cajas_pedido()}"),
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

    def _calcular_palets_optimos(self) -> str:
        """Calcula cuántos palets están dentro de la tolerancia"""
        altura_prom = self.estado.altura_promedio()
        optimos = sum(
            1 for p in self.estado.palets
            if abs(p.altura_equivalente() - altura_prom) <= config.TOLERANCIA_DESVIACION
        )
        return f"{optimos}/{len(self.estado.palets)}"
