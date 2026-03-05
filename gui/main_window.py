"""
MainWindow - Ventana principal de la aplicación

Coordina todos los componentes: sidebar, vistas y controlador.
"""

import customtkinter as ctk
import logging
import os
import subprocess
import platform
from typing import Optional
from gui.sidebar import Sidebar
from gui.views.resumen_view import ResumenView
from gui.views.detalle_view import DetalleView
from gui.views.metricas_view import MetricasView
from gui.controllers.paletizacion_controller import PaletizacionController
from gui.styles.colors import COLORS
from pedido_editor import PedidoEditor

logger = logging.getLogger(__name__)


def _abrir_archivo(path):
    """Abre un archivo/carpeta con el programa predeterminado del SO."""
    path = str(path)
    if platform.system() == "Windows":
        os.startfile(path)
    elif platform.system() == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class MainWindow(ctk.CTk):
    """Ventana principal de la aplicación"""

    def __init__(self):
        super().__init__()

        # Configurar ventana
        self.title("Sistema de Paletización Inteligente v2.0")
        self.geometry("1400x900")

        # Tema
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # Controlador
        self.controller = PaletizacionController()

        # Vista actual
        self.current_view: Optional[ctk.CTkFrame] = None

        # Resultados batch (para procesamiento de múltiples plataformas)
        self.resultados_batch = {}  # {plataforma: {estado, info_modo, productos}}

        # Colors
        self.colors = COLORS

        # Crear interfaz
        self._crear_interfaz()

        logger.info("Main Window iniciado")

    def _crear_interfaz(self):
        """Crea la interfaz principal"""
        # Configurar grid
        self.configure(fg_color=self.colors['bg_secondary'])
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = Sidebar(
            self,
            on_cargar_csv=self._on_cargar_csv,
            on_crear_pedido=self._on_crear_pedido,
            on_cargar_excel=self._on_cargar_excel,
            on_procesar=self._on_procesar,
            on_resumen=self._on_mostrar_resumen,
            on_detalle=self._on_mostrar_detalle,
            on_metricas=self._on_mostrar_metricas,
            on_exportar_pdf=self._on_exportar_pdf,
            on_generar_etiquetas=self._on_generar_etiquetas
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # Área principal
        self.main_area = ctk.CTkFrame(
            self,
            fg_color=self.colors['bg_secondary'],
            corner_radius=0
        )
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(
            self.main_area,
            fg_color=self.colors['bg_light'],
            height=80,
            corner_radius=0
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)

        self.titulo_vista = ctk.CTkLabel(
            header,
            text="Panel de Inicio",
            font=("Segoe UI", 26, "bold"),
            text_color=self.colors['text_primary']
        )
        self.titulo_vista.pack(side="left", padx=40, pady=20)

        # Área de contenido scrolleable
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color=self.colors['bg_secondary'],
            corner_radius=0
        )
        self.scroll_frame.grid(row=1, column=0, sticky="nsew")
        self.scroll_frame.grid_columnconfigure(0, weight=1)

        # Mostrar pantalla inicial
        self._mostrar_pantalla_inicial()

    def _mostrar_pantalla_inicial(self):
        """Muestra la pantalla inicial de bienvenida"""
        # Limpiar scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        self.titulo_vista.configure(text="Panel de Inicio")

        welcome_frame = ctk.CTkFrame(
            self.scroll_frame,
            fg_color=self.colors['bg_light'],
            corner_radius=10
        )
        welcome_frame.grid(row=0, column=0, sticky="ew", padx=40, pady=40)

        ctk.CTkLabel(
            welcome_frame,
            text="Bienvenido al Sistema de Paletización",
            font=("Segoe UI", 24, "bold"),
            text_color=self.colors['text_primary']
        ).pack(pady=(30, 10))

        ctk.CTkLabel(
            welcome_frame,
            text="Para comenzar, cargue un archivo CSV con el pedido",
            font=("Segoe UI", 14),
            text_color=self.colors['text_secondary']
        ).pack(pady=(0, 30))

    # ==================== Callbacks ====================

    def _on_cargar_csv(self):
        """Callback para cargar CSV"""
        if self.controller.cargar_pedido_desde_dialogo():
            self.sidebar.actualizar_archivo(self.controller.archivo_actual)
            self.sidebar.actualizar_estado("Archivo cargado. Listo para procesar.")

    def _on_crear_pedido(self):
        """Callback para abrir el editor de pedidos"""
        logger.info("Abriendo editor de pedidos")
        editor = PedidoEditor(self)
        editor.grab_set()  # Hacer modal

    def _on_cargar_excel(self):
        """Callback para cargar Excel de pedidos y procesar batch"""
        import threading
        from pathlib import Path
        from tkinter import filedialog, messagebox
        from excel_parser import extraer_pedidos_desde_excel, convertir_a_productos_sistema
        from gui.dialogs.excel_preview_dialog import ExcelPreviewDialog
        from calculador import calcular_modo_operacion
        from asignador_v2 import asignar_paletizacion_v2
        from etiquetas.generador import generar_etiquetas_desde_estado

        logger.info("Iniciando carga de Excel de pedidos")

        # Diálogo para seleccionar archivo
        archivo = filedialog.askopenfilename(
            title="Seleccionar Excel de Pedidos",
            initialdir="ejemplos_csv",
            filetypes=[("Excel files", "*.xls *.xlsx"), ("All files", "*.*")]
        )

        if not archivo:
            logger.info("Usuario canceló selección de archivo")
            return

        archivo_path = Path(archivo)
        logger.info(f"Archivo seleccionado: {archivo_path}")

        # Extraer pedidos del Excel
        try:
            self.sidebar.actualizar_estado("Leyendo Excel...")
            pedidos = extraer_pedidos_desde_excel(archivo_path)

            if not pedidos:
                messagebox.showerror(
                    "Error",
                    "No se encontraron pedidos válidos en el Excel.\n\n"
                    "Verifica que las pestañas SUR y MADRID-SANT contengan datos."
                )
                logger.error("No se encontraron pedidos válidos")
                return

            logger.info(f"Pedidos extraídos: {list(pedidos.keys())}")

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Error leyendo el Excel:\n\n{str(e)}"
            )
            logger.error(f"Error leyendo Excel: {e}", exc_info=True)
            return

        # Mostrar preview y pedir confirmación
        preview_dialog = ExcelPreviewDialog(self, pedidos, archivo_path.name)
        confirmado, generar_etiquetas = preview_dialog.obtener_confirmacion()

        if not confirmado:
            logger.info("Usuario canceló el procesamiento")
            return

        logger.info(f"Usuario confirmó procesamiento (etiquetas: {generar_etiquetas})")

        # Procesar todas las plataformas en batch
        self._procesar_batch(pedidos, generar_etiquetas)

    def _procesar_batch(self, pedidos: dict, generar_etiquetas: bool):
        """
        Procesa todas las plataformas en batch.

        Args:
            pedidos: Dict con pedidos por plataforma
            generar_etiquetas: Si se deben generar etiquetas automáticamente
        """
        import threading
        import os
        from pathlib import Path
        from tkinter import messagebox
        from excel_parser import convertir_a_productos_sistema
        from calculador import calcular_modo_operacion
        from asignador_v2 import asignar_paletizacion_v2
        from etiquetas.generador import generar_etiquetas_desde_estado

        logger.info(f"Iniciando procesamiento batch de {len(pedidos)} plataformas")

        # Crear ventana de progreso (MÁS GRANDE para que quepa el botón)
        progress_window = ctk.CTkToplevel(self)
        progress_window.title("Procesamiento Batch")
        progress_window.geometry("700x550")
        progress_window.resizable(False, False)
        progress_window.transient(self)
        progress_window.update_idletasks()
        progress_window.after(100, lambda: progress_window.grab_set())

        # Centrar ventana
        progress_window.update_idletasks()
        x = (progress_window.winfo_screenwidth() // 2) - (700 // 2)
        y = (progress_window.winfo_screenheight() // 2) - (550 // 2)
        progress_window.geometry(f"700x550+{x}+{y}")

        # Widgets de progreso
        frame = ctk.CTkFrame(progress_window, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=30, pady=30)

        titulo = ctk.CTkLabel(
            frame,
            text="🚀 Procesamiento Batch en Curso",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors['text_primary']
        )
        titulo.pack(pady=(10, 20))

        label_estado = ctk.CTkLabel(
            frame,
            text="Iniciando...",
            font=("Segoe UI", 14),
            text_color=self.colors['text_primary']
        )
        label_estado.pack(pady=10)

        progress_bar = ctk.CTkProgressBar(frame, width=500)
        progress_bar.pack(pady=10)
        progress_bar.set(0)

        label_contador = ctk.CTkLabel(
            frame,
            text="0 / 0",
            font=("Segoe UI", 12),
            text_color=self.colors['text_secondary']
        )
        label_contador.pack(pady=5)

        # Área de log scrollable (altura fija para que quepa el botón)
        log_frame = ctk.CTkTextbox(frame, height=200, width=600)
        log_frame.pack(pady=(10, 10), fill="x", expand=False)

        # Variables compartidas
        resultado = {"completado": False, "error": None, "carpetas_etiquetas": []}

        def log_mensaje(msg: str):
            """Añade mensaje al log"""
            progress_window.after(0, lambda: log_frame.insert("end", msg + "\n"))
            progress_window.after(0, lambda: log_frame.see("end"))

        # Botón "Ver Resultados" (visible pero DESHABILITADO hasta que termine)
        def cerrar_ventana():
            progress_window.grab_release()
            progress_window.destroy()

            if resultado["error"]:
                messagebox.showerror(
                    "Error",
                    f"Error durante el procesamiento:\n\n{resultado['error']}"
                )
            elif resultado["completado"] and self.resultados_batch:
                # Mostrar vista con pestañas
                self._mostrar_vista_pestanas_batch()

        btn_continuar = ctk.CTkButton(
            frame,
            text="✓ Ver Resultados",
            command=cerrar_ventana,
            height=48,
            font=("Segoe UI", 14, "bold"),
            fg_color=self.colors['success'],
            hover_color="#1e5c2e",
            state="disabled"  # DESHABILITADO inicialmente
        )
        btn_continuar.pack(pady=(15, 0))  # VISIBLE desde el principio

        def procesar_en_thread():
            """Procesa todo en thread separado"""
            try:
                total_plataformas = len(pedidos)
                contador = 0

                # Limpiar resultados anteriores
                self.resultados_batch = {}

                for plataforma, pedido in pedidos.items():
                    contador += 1

                    # Actualizar UI
                    progress_window.after(0, lambda p=plataforma: label_estado.configure(
                        text=f"Procesando {p}..."
                    ))
                    progress_window.after(0, lambda c=contador, t=total_plataformas: progress_bar.set(c / t))
                    progress_window.after(0, lambda c=contador, t=total_plataformas: label_contador.configure(
                        text=f"{c} / {t} plataformas"
                    ))

                    log_mensaje(f"\n>> {plataforma}")
                    log_mensaje(f"   Productos: {len(pedido.productos)}")
                    log_mensaje(f"   Palets: {pedido.num_palets_metro}M + {pedido.num_palets_euro}E")

                    # Convertir a productos del sistema
                    productos_sistema = convertir_a_productos_sistema(pedido)

                    # Calcular modo de operación con sumatorio del Excel
                    info_modo = calcular_modo_operacion(
                        productos_sistema,
                        pedido.num_palets_metro,
                        pedido.num_palets_euro,
                        sumatorio_declarado=pedido.sumatorio_equiv
                    )

                    # Paletizar
                    estado = asignar_paletizacion_v2(
                        productos_sistema,
                        pedido.num_palets_metro,
                        pedido.num_palets_euro,
                        pedido.sumatorio_equiv  # FIX: pasar sumatorio, no info_modo
                    )

                    log_mensaje(f"   ✓ Paletización completada")

                    # GUARDAR RESULTADO (CLAVE!)
                    self.resultados_batch[plataforma] = {
                        "estado": estado,
                        "info_modo": info_modo,
                        "productos": productos_sistema
                    }

                    # NO generar etiquetas ahora (se hace después individualmente)

                # Completado
                resultado["completado"] = True
                progress_window.after(0, lambda: label_estado.configure(
                    text="✓ Procesamiento completado"
                ))
                progress_window.after(0, lambda: progress_bar.set(1.0))
                log_mensaje("\n✓✓✓ PROCESAMIENTO BATCH COMPLETADO ✓✓✓")
                log_mensaje(f"\nPlataformas procesadas: {len(self.resultados_batch)}")

                # HABILITAR BOTÓN "Ver Resultados" al terminar
                progress_window.after(0, lambda: btn_continuar.configure(state="normal"))

            except Exception as e:
                resultado["error"] = str(e)
                logger.error(f"Error en procesamiento batch: {e}", exc_info=True)
                progress_window.after(0, lambda: label_estado.configure(
                    text="✗ Error en procesamiento"
                ))
                log_mensaje(f"\n✗ ERROR: {str(e)}")

                # HABILITAR BOTÓN también en caso de error (para cerrar)
                progress_window.after(0, lambda: btn_continuar.configure(
                    state="normal",
                    text="✗ Cerrar",
                    fg_color=self.colors['danger']
                ))

        # Iniciar thread
        thread = threading.Thread(target=procesar_en_thread, daemon=True)
        thread.start()

    def _mostrar_vista_pestanas_batch(self):
        """
        Muestra una vista con pestañas, una por cada plataforma procesada.

        Cada pestaña contiene:
        - Resumen ejecutivo
        - Detalle por palet
        - Métricas
        - Botón para generar etiquetas individuales
        """
        from tkinter import messagebox

        if not self.resultados_batch:
            messagebox.showwarning("Aviso", "No hay resultados para mostrar")
            return

        logger.info(f"Mostrando vista con pestañas: {len(self.resultados_batch)} plataformas")

        # Actualizar título
        self.titulo_vista.configure(text=f"📊 Resultados Batch - {len(self.resultados_batch)} Plataformas")

        # Limpiar scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Frame principal
        main_container = ctk.CTkFrame(self.scroll_frame, fg_color=self.colors['bg_secondary'])
        main_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main_container.grid_columnconfigure(0, weight=1)

        # Mensaje informativo
        info_label = ctk.CTkLabel(
            main_container,
            text="Selecciona una pestaña para ver el reporte de cada plataforma:",
            font=("Segoe UI", 13),
            text_color=self.colors['text_secondary']
        )
        info_label.grid(row=0, column=0, sticky="w", pady=(0, 15))

        # Crear TabView
        tabview = ctk.CTkTabview(main_container, width=1200, height=700)
        tabview.grid(row=1, column=0, sticky="nsew", pady=(0, 15))
        main_container.grid_rowconfigure(1, weight=1)

        # Crear una pestaña por plataforma
        for plataforma in sorted(self.resultados_batch.keys()):
            resultado = self.resultados_batch[plataforma]
            estado = resultado["estado"]
            info_modo = resultado["info_modo"]

            # Añadir pestaña
            tabview.add(plataforma)
            tab = tabview.tab(plataforma)

            # Crear contenido de la pestaña
            self._crear_contenido_pestana(tab, plataforma, estado, info_modo)

        # Botones globales: PDF y Etiquetas
        btn_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        # Mensaje de ayuda (izquierda)
        help_label = ctk.CTkLabel(
            btn_frame,
            text="💡 Usa los botones individuales en cada pestaña o los botones globales aquí",
            font=("Segoe UI", 11, "italic"),
            text_color=self.colors['text_secondary']
        )
        help_label.pack(side="left")

        # Botón global: Generar todos los PDFs
        btn_generar_todos_pdfs = ctk.CTkButton(
            btn_frame,
            text="📄 Generar TODOS los PDFs",
            command=self._generar_todos_pdfs_batch,
            height=50,
            font=("Segoe UI", 14, "bold"),
            fg_color=self.colors['danger'],
            hover_color="#991b1b"
        )
        btn_generar_todos_pdfs.pack(side="right", padx=(10, 0))

        # Botón global: Generar todas las etiquetas
        btn_generar_todas_etiquetas = ctk.CTkButton(
            btn_frame,
            text="🏷️ Generar TODAS las Etiquetas",
            command=self._generar_todas_etiquetas_batch,
            height=50,
            font=("Segoe UI", 14, "bold"),
            fg_color=self.colors['success'],
            hover_color="#1e5c2e"
        )
        btn_generar_todas_etiquetas.pack(side="right")

    def _crear_contenido_pestana(self, parent, plataforma: str, estado, info_modo):
        """
        Crea el contenido de una pestaña individual.

        Args:
            parent: Widget padre (el tab)
            plataforma: Nombre de la plataforma
            estado: EstadoPaletizacion
            info_modo: InfoModoOperacion
        """
        # Frame principal scrollable
        scroll = ctk.CTkScrollableFrame(parent, fg_color=self.colors['bg_secondary'])
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        scroll.grid_columnconfigure(0, weight=1)

        # Header con botón de etiquetas
        header = ctk.CTkFrame(scroll, fg_color=self.colors['bg_light'], corner_radius=8)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))

        header_inner = ctk.CTkFrame(header, fg_color="transparent")
        header_inner.pack(fill="x", padx=20, pady=15)

        # Título plataforma
        titulo = ctk.CTkLabel(
            header_inner,
            text=f"📦 {plataforma}",
            font=("Segoe UI", 18, "bold"),
            text_color=self.colors['text_primary']
        )
        titulo.pack(side="left")

        # Frame para botones (derecha)
        botones_frame = ctk.CTkFrame(header_inner, fg_color="transparent")
        botones_frame.pack(side="right")

        # Botón generar PDF
        btn_pdf = ctk.CTkButton(
            botones_frame,
            text=f"📄 PDF",
            command=lambda p=plataforma: self._generar_pdf_plataforma(p),
            height=42,
            width=100,
            font=("Segoe UI", 12, "bold"),
            fg_color=self.colors['danger'],
            hover_color="#991b1b"
        )
        btn_pdf.pack(side="left", padx=(0, 10))

        # Botón generar etiquetas
        btn_etiquetas = ctk.CTkButton(
            botones_frame,
            text=f"🏷️ Etiquetas",
            command=lambda p=plataforma: self._generar_etiquetas_plataforma(p),
            height=42,
            width=130,
            font=("Segoe UI", 12, "bold"),
            fg_color="#ff6b35",
            hover_color="#d95529"
        )
        btn_etiquetas.pack(side="left")

        # Sección: Resumen Ejecutivo
        label_resumen = ctk.CTkLabel(
            scroll,
            text="📊 RESUMEN EJECUTIVO",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary'],
            anchor="w"
        )
        label_resumen.grid(row=1, column=0, sticky="w", pady=(10, 5))

        vista_resumen = ResumenView(scroll)
        vista_resumen.actualizar_datos(estado, info_modo)
        vista_resumen.grid(row=2, column=0, sticky="nsew", pady=(0, 20))

        # Sección: Detalle por Palet
        label_detalle = ctk.CTkLabel(
            scroll,
            text="📋 DETALLE POR PALET",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary'],
            anchor="w"
        )
        label_detalle.grid(row=3, column=0, sticky="w", pady=(10, 5))

        vista_detalle = DetalleView(scroll)
        vista_detalle.actualizar_datos(estado, info_modo)
        vista_detalle.grid(row=4, column=0, sticky="nsew", pady=(0, 20))

        # Sección: Métricas y KPIs
        label_metricas = ctk.CTkLabel(
            scroll,
            text="📈 MÉTRICAS Y KPIs",
            font=("Segoe UI", 14, "bold"),
            text_color=self.colors['text_primary'],
            anchor="w"
        )
        label_metricas.grid(row=5, column=0, sticky="w", pady=(10, 5))

        vista_metricas = MetricasView(scroll)
        vista_metricas.actualizar_datos(estado, info_modo)
        vista_metricas.grid(row=6, column=0, sticky="nsew")

    def _generar_etiquetas_plataforma(self, plataforma: str):
        """
        Genera etiquetas para una plataforma específica.

        Args:
            plataforma: Nombre de la plataforma
        """
        import threading
        from tkinter import messagebox
        from gui.dialogs.etiquetas_dialog import EtiquetasDialog
        from etiquetas.generador import generar_etiquetas_desde_estado

        if plataforma not in self.resultados_batch:
            messagebox.showerror("Error", f"No se encontró la plataforma {plataforma}")
            return

        resultado = self.resultados_batch[plataforma]
        estado = resultado["estado"]

        logger.info(f"Generando etiquetas para plataforma: {plataforma}")

        def on_generar_confirmado(dia: str, plataforma_destino_ignorada: str):
            """Callback cuando el usuario confirma día (plataforma ya viene del batch)"""
            logger.info(f"Generación confirmada: {dia} - {plataforma} (del batch)")

            # Ventana de progreso
            progress_window = ctk.CTkToplevel(self)
            progress_window.title(f"Generando Etiquetas - {plataforma}")
            progress_window.geometry("550x220")
            progress_window.resizable(False, False)
            progress_window.transient(self)

            # Centrar
            progress_window.update_idletasks()
            progress_window.after(100, lambda: progress_window.grab_set())
            x = (progress_window.winfo_screenwidth() // 2) - (550 // 2)
            y = (progress_window.winfo_screenheight() // 2) - (220 // 2)
            progress_window.geometry(f"550x220+{x}+{y}")

            # Widgets
            frame = ctk.CTkFrame(progress_window, fg_color="transparent")
            frame.pack(fill="both", expand=True, padx=30, pady=20)

            ctk.CTkLabel(
                frame,
                text=f"📦 {plataforma}",
                font=("Segoe UI", 16, "bold"),
                text_color=self.colors['text_primary']
            ).pack(pady=(5, 10))

            label_estado = ctk.CTkLabel(
                frame,
                text="Generando etiquetas...",
                font=("Segoe UI", 13),
                text_color=self.colors['text_secondary']
            )
            label_estado.pack(pady=10)

            progress_bar = ctk.CTkProgressBar(frame, width=450)
            progress_bar.pack(pady=10)
            progress_bar.set(0)

            label_contador = ctk.CTkLabel(
                frame,
                text="0 / 0",
                font=("Segoe UI", 11),
                text_color=self.colors['text_secondary']
            )
            label_contador.pack(pady=5)

            # Variables compartidas
            result = {"num": 0, "carpeta": None, "error": None}

            def callback_progreso(mensaje: str, actual: int, total: int):
                progress_window.after(0, lambda: progress_bar.set(actual / total if total > 0 else 0))
                progress_window.after(0, lambda: label_estado.configure(text=mensaje[:50]))
                progress_window.after(0, lambda: label_contador.configure(text=f"{actual} / {total}"))

            def generar_en_thread():
                try:
                    num, carpeta = generar_etiquetas_desde_estado(
                        estado=estado,
                        dia=dia,
                        plataforma=plataforma,  # Usar plataforma del batch, NO plataforma_destino
                        callback_progreso=callback_progreso
                    )
                    result["num"] = num
                    result["carpeta"] = carpeta
                except Exception as e:
                    result["error"] = str(e)
                    logger.error(f"Error generando etiquetas: {e}", exc_info=True)
                finally:
                    progress_window.after(500, progress_window.destroy)

            thread = threading.Thread(target=generar_en_thread, daemon=True)
            thread.start()

            def check_thread():
                if thread.is_alive():
                    progress_window.after(100, check_thread)
                else:
                    if result["error"]:
                        messagebox.showerror("Error", f"Error generando etiquetas:\n\n{result['error']}")
                    elif result["num"] > 0:
                        import os
                        msg = f"✓ {result['num']} páginas generadas\n\nUbicación:\n{result['carpeta']}"
                        if messagebox.askokcancel("Éxito", msg + "\n\n¿Abrir carpeta?"):
                            _abrir_archivo(str(result["carpeta"]))

            progress_window.after(100, check_thread)

        # Abrir diálogo (modo batch: plataforma fija, solo preguntar día)
        EtiquetasDialog(self, on_generar=on_generar_confirmado, plataforma_fija=plataforma)

    def _generar_todas_etiquetas_batch(self):
        """Genera etiquetas para TODAS las plataformas a la vez"""
        from tkinter import messagebox, simpledialog

        # Pedir día común para todas
        dia = simpledialog.askstring(
            "Día de Entrega",
            "Introduce el día de entrega (LUNES, MARTES, etc.):",
            initialvalue="LUNES"
        )

        if not dia:
            return

        dia = dia.upper().strip()

        # Confirmar
        if not messagebox.askyesno(
            "Confirmar",
            f"¿Generar etiquetas para TODAS las {len(self.resultados_batch)} plataformas?\n\nDía: {dia}"
        ):
            return

        # TODO: Implementar generación masiva con progreso
        messagebox.showinfo(
            "En desarrollo",
            "Esta funcionalidad genera todas las etiquetas.\n\nPor ahora, usa los botones individuales en cada pestaña."
        )

    def _generar_pdf_plataforma(self, plataforma: str):
        """
        Genera PDF para una plataforma específica.

        Args:
            plataforma: Nombre de la plataforma
        """
        from tkinter import filedialog, messagebox
        from datetime import datetime
        from exporters.pdf_exporter import PDFExporter

        if plataforma not in self.resultados_batch:
            messagebox.showerror("Error", f"No se encontró la plataforma {plataforma}")
            return

        resultado = self.resultados_batch[plataforma]
        estado = resultado["estado"]
        info_modo = resultado["info_modo"]

        logger.info(f"Generando PDF para plataforma: {plataforma}")

        # Generar nombre automático
        fecha_actual = datetime.now()
        nombre_sugerido = f"{plataforma.lower()}_{fecha_actual.day:02d}-{fecha_actual.month:02d}.pdf"

        # Pedir ubicación
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title=f"Guardar PDF de {plataforma}",
            initialfile=nombre_sugerido
        )

        if not filename:
            return

        try:
            logger.info(f"Exportando PDF de {plataforma} a {filename}")
            exporter = PDFExporter(estado, info_modo, plataforma)
            exporter.exportar(filename)
            logger.info("PDF exportado exitosamente")

            if messagebox.askyesno("Éxito", f"PDF de {plataforma} exportado correctamente.\n\n¿Abrir archivo?"):
                import os
                _abrir_archivo(filename)

        except Exception as e:
            logger.error(f"Error al exportar PDF de {plataforma}: {e}", exc_info=True)
            messagebox.showerror("Error", f"Error al exportar PDF:\n\n{str(e)}")

    def _generar_todos_pdfs_batch(self):
        """Genera PDFs para TODAS las plataformas a la vez"""
        from tkinter import filedialog, messagebox
        from datetime import datetime
        from pathlib import Path
        from exporters.pdf_exporter import PDFExporter

        if not self.resultados_batch:
            messagebox.showerror("Error", "No hay resultados para exportar")
            return

        logger.info(f"Generando PDFs para {len(self.resultados_batch)} plataformas")

        # Pedir carpeta de destino
        carpeta = filedialog.askdirectory(
            title="Selecciona carpeta para guardar los PDFs",
            initialdir="."
        )

        if not carpeta:
            return

        carpeta_path = Path(carpeta)
        fecha_actual = datetime.now()

        # Confirmar
        if not messagebox.askyesno(
            "Confirmar",
            f"¿Generar {len(self.resultados_batch)} PDFs en la carpeta?\n\n{carpeta_path}"
        ):
            return

        errores = []
        generados = []

        for plataforma in sorted(self.resultados_batch.keys()):
            resultado = self.resultados_batch[plataforma]
            estado = resultado["estado"]
            info_modo = resultado["info_modo"]

            # Generar nombre de archivo
            nombre_archivo = f"{plataforma.lower()}_{fecha_actual.day:02d}-{fecha_actual.month:02d}.pdf"
            ruta_completa = carpeta_path / nombre_archivo

            try:
                logger.info(f"Exportando PDF de {plataforma} a {ruta_completa}")
                exporter = PDFExporter(estado, info_modo, plataforma)
                exporter.exportar(str(ruta_completa))
                generados.append(plataforma)
                logger.info(f"PDF de {plataforma} exportado exitosamente")

            except Exception as e:
                logger.error(f"Error al exportar PDF de {plataforma}: {e}", exc_info=True)
                errores.append(f"{plataforma}: {str(e)}")

        # Mostrar resultado
        if errores:
            msg_errores = "\n".join(errores)
            messagebox.showerror(
                "Errores",
                f"Se generaron {len(generados)} PDFs correctamente.\n\n"
                f"Errores en {len(errores)} plataformas:\n{msg_errores}"
            )
        else:
            if messagebox.askyesno(
                "Éxito",
                f"✓ {len(generados)} PDFs generados correctamente\n\n"
                f"Ubicación:\n{carpeta_path}\n\n¿Abrir carpeta?"
            ):
                import os
                _abrir_archivo(str(carpeta_path))

    def _on_procesar(self):
        """Callback para procesar paletización"""
        def callback_progreso(mensaje: str):
            self.sidebar.actualizar_estado(mensaje)

        self.controller.procesar_paletizacion(callback_progreso)

        # Esperar a que termine el procesamiento y habilitar reportes
        self.after(2000, self._verificar_procesamiento_completado)

    def _verificar_procesamiento_completado(self):
        """Verifica si el procesamiento se completó"""
        if self.controller.tiene_datos():
            self.sidebar.habilitar_reportes()
            self.sidebar.actualizar_estado("Procesamiento completado. Ver reportes.")
            # Mostrar automáticamente el resumen
            self._on_mostrar_resumen()

    def _on_mostrar_resumen(self):
        """Callback para mostrar resumen"""
        if not self.controller.tiene_datos():
            return

        self.titulo_vista.configure(text="Resumen Ejecutivo")

        # Limpiar scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Crear y mostrar vista de resumen
        vista = ResumenView(self.scroll_frame)
        vista.actualizar_datos(self.controller.estado, self.controller.info_modo)
        vista.grid(row=0, column=0, sticky="nsew")

    def _on_mostrar_detalle(self):
        """Callback para mostrar detalle"""
        if not self.controller.tiene_datos():
            return

        self.titulo_vista.configure(text="Reporte Detallado")

        # Limpiar scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Crear y mostrar vista de detalle
        vista = DetalleView(self.scroll_frame)
        vista.actualizar_datos(self.controller.estado, self.controller.info_modo)
        vista.grid(row=0, column=0, sticky="nsew")

    def _on_mostrar_metricas(self):
        """Callback para mostrar métricas"""
        if not self.controller.tiene_datos():
            return

        self.titulo_vista.configure(text="Métricas y KPIs")

        # Limpiar scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Crear y mostrar vista de métricas
        vista = MetricasView(self.scroll_frame)
        vista.actualizar_datos(self.controller.estado, self.controller.info_modo)
        vista.grid(row=0, column=0, sticky="nsew")

    def _on_generar_etiquetas(self):
        """Callback para generar etiquetas PDF"""
        import threading
        import os
        import subprocess
        from pathlib import Path
        from tkinter import messagebox
        from gui.dialogs.etiquetas_dialog import EtiquetasDialog
        from etiquetas.generador import generar_etiquetas_desde_estado

        # Validar que existe estado
        if not self.controller.estado:
            messagebox.showerror(
                "Error",
                "No hay paletización procesada.\n\nProcesa un pedido primero."
            )
            logger.warning("Intento de generar etiquetas sin estado")
            return

        logger.info("Iniciando generación de etiquetas")

        # Callback interno para generar con progreso
        def on_generar_confirmado(dia: str, plataforma: str):
            """Se ejecuta cuando el usuario confirma en el diálogo"""
            logger.info(f"Generación confirmada: {dia} - {plataforma}")

            # Crear ventana de progreso
            progress_window = ctk.CTkToplevel(self)
            progress_window.title("Generando Etiquetas")
            progress_window.geometry("500x200")
            progress_window.resizable(False, False)
            progress_window.transient(self)

            # Centrar ventana
            progress_window.update_idletasks()
            progress_window.after(100, lambda: progress_window.grab_set())
            x = (progress_window.winfo_screenwidth() // 2) - (500 // 2)
            y = (progress_window.winfo_screenheight() // 2) - (200 // 2)
            progress_window.geometry(f"500x200+{x}+{y}")

            # Widgets de progreso
            frame = ctk.CTkFrame(progress_window, fg_color="transparent")
            frame.pack(fill="both", expand=True, padx=30, pady=30)

            label_estado = ctk.CTkLabel(
                frame,
                text="Preparando generación...",
                font=("Segoe UI", 14),
                text_color=self.colors['text_primary']
            )
            label_estado.pack(pady=(10, 15))

            progress_bar = ctk.CTkProgressBar(frame, width=400)
            progress_bar.pack(pady=10)
            progress_bar.set(0)

            label_contador = ctk.CTkLabel(
                frame,
                text="0 / 0 etiquetas",
                font=("Segoe UI", 12),
                text_color=self.colors['text_secondary']
            )
            label_contador.pack(pady=5)

            # Variables compartidas entre threads
            resultado = {"num": 0, "carpeta": None, "error": None}

            def callback_progreso(mensaje: str, actual: int, total: int):
                """Callback de progreso desde el generador"""
                progress_window.after(0, lambda: progress_bar.set(actual / total if total > 0 else 0))
                progress_window.after(0, lambda: label_estado.configure(text=mensaje[:50]))
                progress_window.after(0, lambda: label_contador.configure(text=f"{actual} / {total} etiquetas"))

            def generar_en_thread():
                """Genera etiquetas en thread separado"""
                try:
                    logger.info(f"Iniciando generación en thread: {dia} - {plataforma}")
                    num, carpeta = generar_etiquetas_desde_estado(
                        estado=self.controller.estado,
                        dia=dia,
                        plataforma=plataforma,
                        callback_progreso=callback_progreso
                    )
                    resultado["num"] = num
                    resultado["carpeta"] = carpeta
                    logger.info(f"Generación completada: {num} etiquetas en {carpeta}")

                except Exception as e:
                    logger.error(f"Error generando etiquetas: {e}", exc_info=True)
                    resultado["error"] = str(e)

                finally:
                    # Cerrar ventana de progreso
                    progress_window.after(500, progress_window.destroy)

            # Iniciar thread de generación
            thread = threading.Thread(target=generar_en_thread, daemon=True)
            thread.start()

            # Esperar a que termine el thread
            def check_thread():
                if thread.is_alive():
                    progress_window.after(100, check_thread)
                else:
                    # Thread terminó, mostrar resultado
                    if resultado["error"]:
                        messagebox.showerror(
                            "Error",
                            f"Error generando etiquetas:\n\n{resultado['error']}"
                        )
                    elif resultado["num"] > 0:
                        # Éxito - crear diálogo de resultado
                        resultado_dialog = ctk.CTkToplevel(self)
                        resultado_dialog.title("Generación Completada")
                        resultado_dialog.geometry("550x300")
                        resultado_dialog.resizable(False, False)
                        resultado_dialog.transient(self)

                        # Centrar
                        resultado_dialog.update_idletasks()
                        resultado_dialog.after(100, lambda: resultado_dialog.grab_set())
                        x = (resultado_dialog.winfo_screenwidth() // 2) - (550 // 2)
                        y = (resultado_dialog.winfo_screenheight() // 2) - (300 // 2)
                        resultado_dialog.geometry(f"550x300+{x}+{y}")

                        # Contenido
                        frame = ctk.CTkFrame(resultado_dialog, fg_color="transparent")
                        frame.pack(fill="both", expand=True, padx=30, pady=20)

                        # Título
                        ctk.CTkLabel(
                            frame,
                            text="✅  Generación Completada",
                            font=("Segoe UI", 20, "bold"),
                            text_color=self.colors['success']
                        ).pack(pady=(10, 20))

                        # Info
                        info_text = (
                            f"{resultado['num']} etiquetas generadas correctamente\n\n"
                            f"Ubicación:\n{resultado['carpeta'].absolute()}"
                        )
                        ctk.CTkLabel(
                            frame,
                            text=info_text,
                            font=("Segoe UI", 12),
                            text_color=self.colors['text_primary'],
                            justify="center"
                        ).pack(pady=(0, 20))

                        # Botones
                        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
                        btn_frame.pack(pady=10)

                        def ver_vista_previa():
                            """Abre el primer PDF para vista previa"""
                            try:
                                pdfs = sorted(resultado["carpeta"].glob("*.pdf"))
                                if pdfs:
                                    _abrir_archivo(str(pdfs[0]))
                                    logger.info(f"Vista previa: {pdfs[0].name}")
                            except Exception as e:
                                logger.error(f"Error abriendo vista previa: {e}")
                                messagebox.showerror("Error", f"No se pudo abrir vista previa:\n{e}")

                        def abrir_carpeta():
                            """Abre la carpeta con todas las etiquetas"""
                            try:
                                _abrir_archivo(str(resultado["carpeta"].absolute()))
                                logger.info("Carpeta de etiquetas abierta")
                            except Exception as e:
                                logger.error(f"Error abriendo carpeta: {e}")
                                messagebox.showerror("Error", f"No se pudo abrir carpeta:\n{e}")

                        # Botón Vista Previa
                        ctk.CTkButton(
                            btn_frame,
                            text="👁️  Vista Previa",
                            command=ver_vista_previa,
                            font=("Segoe UI", 13, "bold"),
                            height=40,
                            width=160,
                            fg_color=self.colors['accent']
                        ).pack(side="left", padx=5)

                        # Botón Abrir Carpeta
                        ctk.CTkButton(
                            btn_frame,
                            text="📁  Abrir Carpeta",
                            command=abrir_carpeta,
                            font=("Segoe UI", 13, "bold"),
                            height=40,
                            width=160,
                            fg_color=self.colors['success'],
                            hover_color="#1e5c2e"
                        ).pack(side="left", padx=5)

                        # Botón Cerrar
                        ctk.CTkButton(
                            btn_frame,
                            text="Cerrar",
                            command=resultado_dialog.destroy,
                            font=("Segoe UI", 13),
                            height=40,
                            width=120,
                            fg_color=self.colors['bg_card'],
                            text_color=self.colors['text_primary'],
                            hover_color=self.colors['border']
                        ).pack(side="left", padx=5)

                    else:
                        messagebox.showwarning(
                            "Advertencia",
                            "No se generaron etiquetas."
                        )

            progress_window.after(100, check_thread)

        # Abrir diálogo de configuración
        EtiquetasDialog(self, on_generar=on_generar_confirmado)

    def _on_exportar_pdf(self):
        """Callback para exportar PDF"""
        self.controller.exportar_pdf_desde_dialogo()


def main():
    """Función principal para ejecutar la aplicación"""
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
