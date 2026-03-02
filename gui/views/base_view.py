"""
BaseView - Clase base abstracta para todas las vistas

Define la interfaz común que deben implementar todas las vistas de la aplicación.
"""

import customtkinter as ctk
from abc import ABC, abstractmethod
from typing import Optional
from models import EstadoPaletizacion, InfoModoOperacion
from gui.styles.colors import COLORS


class BaseView(ctk.CTkFrame, ABC):
    """
    Clase base abstracta para todas las vistas.

    Proporciona estructura común y métodos que todas las vistas deben implementar.
    """

    def __init__(self, parent, **kwargs):
        """
        Args:
            parent: Widget padre
            **kwargs: Argumentos adicionales para CTkFrame
        """
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.colors = COLORS
        self.estado: Optional[EstadoPaletizacion] = None
        self.info_modo: Optional[InfoModoOperacion] = None

        # Configurar grid
        self.configurar_grid()

    def configurar_grid(self):
        """Configura el grid layout de la vista"""
        self.grid_columnconfigure(0, weight=1)

    @abstractmethod
    def actualizar_datos(self, estado: EstadoPaletizacion, info_modo: InfoModoOperacion):
        """
        Actualiza la vista con nuevos datos.

        Este método debe ser implementado por cada vista concreta.

        Args:
            estado: Estado de paletización con todos los palets y asignaciones
            info_modo: Información del modo de operación
        """
        pass

    @abstractmethod
    def limpiar(self):
        """
        Limpia la vista, destruyendo todos los widgets hijos.

        Este método debe ser implementado por cada vista concreta.
        """
        pass

    def _limpiar_widgets(self):
        """Helper para limpiar todos los widgets hijos"""
        for widget in self.winfo_children():
            widget.destroy()
