"""
Sidebar - Panel lateral con controles de la aplicación

Contiene los botones para cargar archivos, procesar y ver reportes.
"""

import customtkinter as ctk
from typing import Callable, Optional
from gui.styles.colors import COLORS
from PIL import Image


class Sidebar(ctk.CTkFrame):
    """Panel lateral con controles de la aplicación"""

    def __init__(
        self,
        parent,
        on_cargar_csv: Callable,
        on_crear_pedido: Callable,
        on_cargar_excel: Callable,
        on_procesar: Callable,
        on_resumen: Callable,
        on_detalle: Callable,
        on_metricas: Callable,
        on_exportar_pdf: Callable,
        on_generar_etiquetas: Callable,
        **kwargs
    ):
        """
        Args:
            parent: Widget padre
            on_cargar_csv: Callback para cargar CSV
            on_crear_pedido: Callback para crear pedido
            on_cargar_excel: Callback para cargar Excel de pedidos
            on_procesar: Callback para procesar paletización
            on_resumen: Callback para mostrar resumen
            on_detalle: Callback para mostrar detalle
            on_metricas: Callback para mostrar métricas
            on_exportar_pdf: Callback para exportar PDF
            on_generar_etiquetas: Callback para generar etiquetas
        """
        super().__init__(
            parent,
            width=320,
            fg_color=COLORS['bg_light'],
            corner_radius=0,
            **kwargs
        )

        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)

        # Guardar callbacks
        self.on_cargar_csv = on_cargar_csv
        self.on_crear_pedido = on_crear_pedido
        self.on_cargar_excel = on_cargar_excel
        self.on_procesar = on_procesar
        self.on_resumen = on_resumen
        self.on_detalle = on_detalle
        self.on_metricas = on_metricas
        self.on_exportar_pdf = on_exportar_pdf
        self.on_generar_etiquetas = on_generar_etiquetas

        self.colors = COLORS

        self._crear_header()
        self._crear_controles()
        self._crear_estado()

    def _crear_header(self):
        """Crea el header del sidebar"""
        header_frame = ctk.CTkFrame(
            self,
            fg_color=self.colors['primary'],
            corner_radius=0,
            height=120
        )
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_propagate(False)

        titulo = ctk.CTkLabel(
            header_frame,
            text="PALETIZACIÓN",
            font=("Segoe UI", 20, "bold"),
            text_color="white"
        )
        titulo.pack(pady=(0, 2))

        subtitulo = ctk.CTkLabel(
            header_frame,
            text="Sistema de Optimización v2.0",
            font=("Segoe UI", 11),
            text_color="white"
        )
        subtitulo.pack()

    def _crear_controles(self):
        """Crea los controles del sidebar"""
        controles_container = ctk.CTkFrame(self, fg_color="transparent")
        controles_container.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        controles_container.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Sección: Archivo
        self._crear_seccion_archivo(controles_container)

        # Sección: Procesamiento
        self._crear_seccion_procesamiento(controles_container)

        # Sección: Reportes
        self._crear_seccion_reportes(controles_container)

    def _crear_seccion_archivo(self, parent):
        """Crea la sección de carga de archivo"""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        frame.grid_columnconfigure(0, weight=1)

        label = ctk.CTkLabel(
            frame,
            text="ARCHIVO DE DATOS",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors['text_secondary']
        )
        label.grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.label_archivo = ctk.CTkLabel(
            frame,
            text="Ningún archivo seleccionado",
            font=("Segoe UI", 11),
            text_color=self.colors['text_secondary'],
            anchor="w"
        )
        self.label_archivo.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        btn_cargar = ctk.CTkButton(
            frame,
            text="Seleccionar CSV",
            command=self.on_cargar_csv,
            height=42,
            font=("Segoe UI", 13, "bold"),
            fg_color=self.colors['primary'],
            hover_color=self.colors['primary_dark'],
            corner_radius=8
        )
        btn_cargar.grid(row=2, column=0, sticky="ew")

        btn_crear = ctk.CTkButton(
            frame,
            text="Crear Pedido",
            command=self.on_crear_pedido,
            height=38,
            font=("Segoe UI", 12),
            fg_color="transparent",
            hover_color=self.colors['bg_card'],
            border_width=2,
            border_color=self.colors['border'],
            text_color=self.colors['text_primary'],
            corner_radius=8
        )
        btn_crear.grid(row=3, column=0, sticky="ew", pady=(8, 0))

        # Separador
        separator = ctk.CTkLabel(
            frame,
            text="─── o ───",
            font=("Segoe UI", 10),
            text_color=self.colors['text_secondary']
        )
        separator.grid(row=4, column=0, sticky="ew", pady=12)

        # Botón Excel Pedido (batch)
        btn_excel = ctk.CTkButton(
            frame,
            text="📊 Cargar Excel Pedido",
            command=self.on_cargar_excel,
            height=42,
            font=("Segoe UI", 13, "bold"),
            fg_color="#ff6b35",  # Color naranja distintivo
            hover_color="#d95529",
            corner_radius=8
        )
        btn_excel.grid(row=5, column=0, sticky="ew")

    def _crear_seccion_procesamiento(self, parent):
        """Crea la sección de procesamiento"""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        frame.grid_columnconfigure(0, weight=1)

        label = ctk.CTkLabel(
            frame,
            text="PROCESAMIENTO",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors['text_secondary']
        )
        label.grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.btn_procesar = ctk.CTkButton(
            frame,
            text="Iniciar Optimización",
            command=self.on_procesar,
            height=48,
            font=("Segoe UI", 14, "bold"),
            fg_color=self.colors['success'],
            hover_color="#1e5c2e",
            corner_radius=8,
            state="disabled"
        )
        self.btn_procesar.grid(row=1, column=0, sticky="ew")

    def _crear_seccion_reportes(self, parent):
        """Crea la sección de reportes"""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=2, column=0, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)

        label = ctk.CTkLabel(
            frame,
            text="REPORTES",
            font=("Segoe UI", 11, "bold"),
            text_color=self.colors['text_secondary']
        )
        label.grid(row=0, column=0, sticky="w", pady=(0, 10))

        self.btn_resumen = ctk.CTkButton(
            frame,
            text="Resumen Ejecutivo",
            command=self.on_resumen,
            height=38,
            font=("Segoe UI", 12),
            fg_color=self.colors['accent'],
            hover_color="#3a7bc8",
            corner_radius=8,
            state="disabled"
        )
        self.btn_resumen.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        self.btn_detalle = ctk.CTkButton(
            frame,
            text="Reporte Detallado",
            command=self.on_detalle,
            height=38,
            font=("Segoe UI", 12),
            fg_color=self.colors['accent'],
            hover_color="#3a7bc8",
            corner_radius=8,
            state="disabled"
        )
        self.btn_detalle.grid(row=2, column=0, sticky="ew", pady=(0, 8))

        self.btn_metricas = ctk.CTkButton(
            frame,
            text="Métricas y KPIs",
            command=self.on_metricas,
            height=38,
            font=("Segoe UI", 12),
            fg_color=self.colors['accent'],
            hover_color="#3a7bc8",
            corner_radius=8,
            state="disabled"
        )
        self.btn_metricas.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        self.btn_exportar_pdf = ctk.CTkButton(
            frame,
            text="Exportar PDF",
            command=self.on_exportar_pdf,
            height=38,
            font=("Segoe UI", 12, "bold"),
            fg_color=self.colors['danger'],
            hover_color="#991b1b",
            corner_radius=8,
            state="disabled"
        )
        self.btn_exportar_pdf.grid(row=4, column=0, sticky="ew", pady=(0, 8))

        self.btn_generar_etiquetas = ctk.CTkButton(
            frame,
            text="🏷️  Generar Etiquetas",
            command=self.on_generar_etiquetas,
            height=42,
            font=("Segoe UI", 13, "bold"),
            fg_color=self.colors['success'],
            hover_color="#1e5c2e",
            corner_radius=8,
            state="disabled"
        )
        self.btn_generar_etiquetas.grid(row=5, column=0, sticky="ew")

    def _crear_estado(self):
        """Crea el área de estado"""
        self.status_frame = ctk.CTkFrame(
            self,
            fg_color=self.colors['bg_card'],
            corner_radius=8
        )
        self.status_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=20)

        self.label_estado = ctk.CTkLabel(
            self.status_frame,
            text="Esperando archivo de datos...",
            font=("Segoe UI", 11),
            text_color=self.colors['text_secondary'],
            wraplength=260
        )
        self.label_estado.pack(pady=15, padx=15)

    def actualizar_archivo(self, nombre_archivo: Optional[str]):
        """Actualiza el label con el archivo cargado"""
        if nombre_archivo:
            import os
            self.label_archivo.configure(text=os.path.basename(nombre_archivo))
            self.btn_procesar.configure(state="normal")
        else:
            self.label_archivo.configure(text="Ningún archivo seleccionado")
            self.btn_procesar.configure(state="disabled")

    def habilitar_reportes(self):
        """Habilita los botones de reportes"""
        self.btn_resumen.configure(state="normal")
        self.btn_detalle.configure(state="normal")
        self.btn_metricas.configure(state="normal")
        self.btn_exportar_pdf.configure(state="normal")
        self.btn_generar_etiquetas.configure(state="normal")

    def actualizar_estado(self, texto: str):
        """Actualiza el texto de estado"""
        self.label_estado.configure(text=texto)
