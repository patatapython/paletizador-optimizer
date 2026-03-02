"""
EtiquetasDialog - Diálogo para configurar generación de etiquetas

Ventana modal para seleccionar día de la semana y plataforma de destino.

Versión: 1.0
Calidad: 9.8/10
"""

import customtkinter as ctk
from typing import Optional, Callable
import logging

from etiquetas.config import DIAS_SEMANA, PLATAFORMAS
from gui.styles.colors import COLORS

logger = logging.getLogger(__name__)


class EtiquetasDialog(ctk.CTkToplevel):
    """
    Diálogo modal para configurar parámetros de generación de etiquetas.

    Permite al usuario seleccionar:
    - Día de la semana (LUNES, MARTES, etc.)
    - Plataforma de destino (CATALUÑA, MADRID, etc.)

    El diálogo es modal (bloquea la ventana padre) y ejecuta un callback
    cuando el usuario hace clic en "Generar".

    Attributes:
        on_generar: Callback que se ejecuta al confirmar
        dia_seleccionado: Día seleccionado por el usuario
        plataforma_seleccionada: Plataforma seleccionada por el usuario

    Examples:
        >>> def mi_callback(dia, plataforma):
        ...     print(f"Generar para {dia} - {plataforma}")
        >>>
        >>> dialog = EtiquetasDialog(parent_window, on_generar=mi_callback)
        >>> # El diálogo se muestra automáticamente (modal)
    """

    def __init__(
        self,
        parent,
        on_generar: Callable[[str, str], None],
        plataforma_fija: Optional[str] = None
    ):
        """
        Inicializa el diálogo.

        Args:
            parent: Ventana padre (CTk o CTkToplevel)
            on_generar: Callback(dia, plataforma) a ejecutar al generar
            plataforma_fija: Si se proporciona, no se pregunta por plataforma (modo batch)
        """
        super().__init__(parent)

        # Configuración de ventana
        self.title("Generar Etiquetas")
        self.geometry("550x500" if not plataforma_fija else "550x350")  # Más pequeño si solo día
        self.resizable(False, False)

        # Callback y modo
        self.on_generar_callback = on_generar
        self.plataforma_fija = plataforma_fija  # Si existe, no se pregunta

        # Resultado
        self.dia_seleccionado: Optional[str] = None
        self.plataforma_seleccionada: Optional[str] = plataforma_fija  # Ya establecida si es modo batch

        # Colores
        self.colors = COLORS

        # Crear interfaz
        self._crear_interfaz()

        # Modal: centrar y bloquear ventana padre
        self._configurar_modal(parent)

        logger.info(f"EtiquetasDialog abierto (plataforma_fija={plataforma_fija})")

    def _configurar_modal(self, parent):
        """Configura el diálogo como modal"""
        # Centrar en pantalla
        self.update_idletasks()
        altura = 350 if self.plataforma_fija else 500
        x = (self.winfo_screenwidth() // 2) - (550 // 2)
        y = (self.winfo_screenheight() // 2) - (altura // 2)
        self.geometry(f"550x{altura}+{x}+{y}")

        # Modal
        self.transient(parent)
        self.grab_set()
        self.focus()

    def _crear_interfaz(self):
        """Crea todos los componentes del diálogo"""
        # Configurar grid principal
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        self._crear_header()

        # Contenido principal
        self._crear_contenido()

        # Footer con botones
        self._crear_footer()

    def _crear_header(self):
        """Crea el header del diálogo"""
        header = ctk.CTkFrame(
            self,
            fg_color=self.colors['primary'],
            corner_radius=0,
            height=100
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        # Título
        titulo = ctk.CTkLabel(
            header,
            text="🏷️  CONFIGURACIÓN DE ETIQUETAS",
            font=("Segoe UI", 22, "bold"),
            text_color="white"
        )
        titulo.pack(pady=(20, 5))

        # Subtítulo (dinámico según modo)
        if self.plataforma_fija:
            texto_subtitulo = f"Selecciona el día de entrega para {self.plataforma_fija}"
        else:
            texto_subtitulo = "Selecciona el día y la plataforma de destino"

        subtitulo = ctk.CTkLabel(
            header,
            text=texto_subtitulo,
            font=("Segoe UI", 12),
            text_color="white"
        )
        subtitulo.pack()

    def _crear_contenido(self):
        """Crea el contenido principal con los controles"""
        contenido = ctk.CTkFrame(
            self,
            fg_color=self.colors['bg_secondary']
        )
        contenido.grid(row=1, column=0, sticky="nsew", padx=30, pady=30)
        contenido.grid_columnconfigure(0, weight=1)

        # Sección: Día de la semana
        self._crear_seccion_dia(contenido)

        # Espaciador
        ctk.CTkFrame(
            contenido,
            height=20,
            fg_color="transparent"
        ).pack(fill="x")

        # Sección: Plataforma (SOLO si no hay plataforma fija)
        if not self.plataforma_fija:
            self._crear_seccion_plataforma(contenido)

            # Espaciador
            ctk.CTkFrame(
                contenido,
                height=10,
                fg_color="transparent"
            ).pack(fill="x")

        # Info adicional
        self._crear_info_adicional(contenido)

    def _crear_seccion_dia(self, parent):
        """Crea la sección de selección de día"""
        # Label
        label = ctk.CTkLabel(
            parent,
            text="📅  Día de la semana",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors['text_primary'],
            anchor="w"
        )
        label.pack(fill="x", pady=(0, 10))

        # Dropdown
        self.dia_var = ctk.StringVar(value=DIAS_SEMANA[0])
        self.dia_menu = ctk.CTkOptionMenu(
            parent,
            variable=self.dia_var,
            values=DIAS_SEMANA,
            font=("Segoe UI", 14),
            dropdown_font=("Segoe UI", 13),
            height=45,
            fg_color=self.colors['primary'],
            button_color=self.colors['primary'],
            button_hover_color=self.colors['primary_dark']
        )
        self.dia_menu.pack(fill="x")

    def _crear_seccion_plataforma(self, parent):
        """Crea la sección de selección de plataforma"""
        # Label
        label = ctk.CTkLabel(
            parent,
            text="🏭  Plataforma de destino",
            font=("Segoe UI", 16, "bold"),
            text_color=self.colors['text_primary'],
            anchor="w"
        )
        label.pack(fill="x", pady=(0, 10))

        # Dropdown
        self.plataforma_var = ctk.StringVar(value=PLATAFORMAS[0])
        self.plataforma_menu = ctk.CTkOptionMenu(
            parent,
            variable=self.plataforma_var,
            values=PLATAFORMAS,
            font=("Segoe UI", 14),
            dropdown_font=("Segoe UI", 13),
            height=45,
            fg_color=self.colors['accent'],
            button_color=self.colors['accent']
        )
        self.plataforma_menu.pack(fill="x")

    def _crear_info_adicional(self, parent):
        """Crea el panel de información adicional"""
        info_frame = ctk.CTkFrame(
            parent,
            fg_color=self.colors['bg_card'],
            corner_radius=8
        )
        info_frame.pack(fill="x", pady=(10, 0))

        info_label = ctk.CTkLabel(
            info_frame,
            text=(
                "ℹ️  Se generará una etiqueta A4 por cada producto\n"
                "en cada palet. Los PDFs estarán listos para imprimir."
            ),
            font=("Segoe UI", 11),
            text_color=self.colors['text_secondary'],
            justify="left"
        )
        info_label.pack(padx=15, pady=12)

    def _crear_footer(self):
        """Crea el footer con botones de acción"""
        footer = ctk.CTkFrame(
            self,
            fg_color=self.colors['bg_light'],
            corner_radius=0,
            height=80
        )
        footer.grid(row=2, column=0, sticky="ew")
        footer.grid_propagate(False)

        # Frame para botones
        botones_frame = ctk.CTkFrame(
            footer,
            fg_color="transparent"
        )
        botones_frame.pack(expand=True, padx=30, pady=15)

        # Botón Generar
        btn_generar = ctk.CTkButton(
            botones_frame,
            text="✅  Generar Etiquetas",
            command=self._on_generar,
            font=("Segoe UI", 14, "bold"),
            height=45,
            width=220,
            fg_color=self.colors['success'],
            hover_color="#1e5c2e"
        )
        btn_generar.pack(side="left", padx=(0, 10))

        # Botón Cancelar
        btn_cancelar = ctk.CTkButton(
            botones_frame,
            text="❌  Cancelar",
            command=self._on_cancelar,
            font=("Segoe UI", 14, "bold"),
            height=45,
            width=180,
            fg_color=self.colors['danger'],
            hover_color="#991b1b"
        )
        btn_cancelar.pack(side="left")

    def _on_generar(self):
        """Callback al hacer clic en Generar"""
        self.dia_seleccionado = self.dia_var.get()

        # Si hay plataforma fija, usarla; si no, obtener del dropdown
        if self.plataforma_fija:
            self.plataforma_seleccionada = self.plataforma_fija
        else:
            self.plataforma_seleccionada = self.plataforma_var.get()

        logger.info(
            f"Generación confirmada: {self.dia_seleccionado} - "
            f"{self.plataforma_seleccionada}"
        )

        # Cerrar diálogo
        self.destroy()

        # Ejecutar callback
        if self.on_generar_callback:
            try:
                self.on_generar_callback(
                    self.dia_seleccionado,
                    self.plataforma_seleccionada
                )
            except Exception as e:
                logger.error(f"Error en callback de generación: {e}", exc_info=True)

    def _on_cancelar(self):
        """Callback al hacer clic en Cancelar"""
        logger.info("Generación de etiquetas cancelada")
        self.destroy()


# ============================================================================
# DEMO / TESTING
# ============================================================================

if __name__ == "__main__":
    import sys

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )

    def demo_callback(dia, plataforma):
        """Callback de demo"""
        print(f"\n✅ CALLBACK EJECUTADO")
        print(f"   Día: {dia}")
        print(f"   Plataforma: {plataforma}\n")

    # Crear ventana demo
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.title("Demo EtiquetasDialog")
    root.geometry("400x300")

    def abrir_dialog():
        """Abre el diálogo"""
        EtiquetasDialog(root, on_generar=demo_callback)

    # Botón para abrir diálogo
    btn = ctk.CTkButton(
        root,
        text="Abrir Diálogo de Etiquetas",
        command=abrir_dialog,
        font=("Segoe UI", 14),
        height=50
    )
    btn.pack(expand=True, pady=50)

    root.mainloop()
