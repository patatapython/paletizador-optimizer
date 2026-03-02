"""
PaletizacionController - Controlador principal del flujo de paletización

Coordina la lógica de negocio entre el backend (loader, asignador, balanceador)
y el frontend (GUI).
"""

import logging
from typing import Optional, Callable
from tkinter import filedialog, messagebox
import threading

from models import EstadoPaletizacion, InfoModoOperacion
from loader import cargar_pedido
from calculador import calcular_modo_operacion
from asignador_v2 import asignar_paletizacion_v2
from exporters.pdf_exporter import PDFExporter

logger = logging.getLogger(__name__)


class PaletizacionController:
    """Controlador principal del flujo de paletización"""

    def __init__(self):
        self.estado: Optional[EstadoPaletizacion] = None
        self.info_modo: Optional[InfoModoOperacion] = None
        self.archivo_actual: Optional[str] = None
        self.sumatorio_equiv: Optional[float] = None
        self.num_palets_metro: int = 0
        self.num_palets_euro: int = 0
        self.plataforma: Optional[str] = None  # Nueva: para almacenar plataforma

    def cargar_pedido_desde_dialogo(self) -> bool:
        """
        Abre un diálogo para cargar un pedido desde archivo CSV.

        Returns:
            True si se cargó correctamente, False en caso contrario
        """
        filename = filedialog.askopenfilename(
            title="Seleccionar archivo CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )

        if not filename:
            return False

        return self.cargar_pedido(filename)

    def cargar_pedido(self, archivo: str) -> bool:
        """
        Carga un pedido desde un archivo CSV.

        Args:
            archivo: Ruta al archivo CSV

        Returns:
            True si se cargó correctamente, False en caso contrario
        """
        try:
            logger.info(f"Cargando pedido desde {archivo}")
            productos, num_palets_metro, num_palets_euro, sumatorio = cargar_pedido(archivo)

            if not productos:
                messagebox.showerror("Error", "No se encontraron productos en el archivo")
                return False

            self.archivo_actual = archivo
            self.sumatorio_equiv = sumatorio
            self.num_palets_metro = num_palets_metro
            self.num_palets_euro = num_palets_euro

            # Extraer plataforma del nombre del archivo
            # Ej: "sur_11-11.csv" -> "Sur"
            import os
            nombre_archivo = os.path.basename(archivo)
            nombre_sin_ext = os.path.splitext(nombre_archivo)[0]

            # Intentar extraer plataforma (asume formato: plataforma_dia-mes)
            if '_' in nombre_sin_ext:
                plataforma_candidata = nombre_sin_ext.split('_')[0].capitalize()
                # Validar que sea una plataforma conocida
                plataformas_validas = ["Sur", "Málaga", "Malaga", "Getafe", "Madrid", "Santander"]
                if plataforma_candidata in plataformas_validas or plataforma_candidata.lower() in [p.lower() for p in plataformas_validas]:
                    self.plataforma = plataforma_candidata
                else:
                    self.plataforma = "General"
            else:
                self.plataforma = "General"

            # Calcular modo de operación
            self.info_modo = calcular_modo_operacion(
                productos,
                num_palets_metro,
                num_palets_euro,
                sumatorio
            )

            logger.info(f"Pedido cargado: {len(productos)} productos, modo: {self.info_modo.modo}")
            messagebox.showinfo(
                "Éxito",
                f"Pedido cargado correctamente\n\n"
                f"Productos: {len(productos)}\n"
                f"Palets Metro: {num_palets_metro}\n"
                f"Palets Euro: {num_palets_euro}\n"
                f"Modo: {self.info_modo.modo}"
            )
            return True

        except Exception as e:
            logger.error(f"Error al cargar pedido: {e}")
            messagebox.showerror("Error", f"Error al cargar el pedido:\n{str(e)}")
            return False

    def procesar_paletizacion(self, callback_progreso: Optional[Callable[[str], None]] = None):
        """
        Ejecuta el algoritmo completo de paletización en un thread separado.

        Args:
            callback_progreso: Función callback para reportar progreso
        """
        if not self.info_modo:
            messagebox.showwarning("Advertencia", "Debe cargar un pedido primero")
            return

        def ejecutar():
            try:
                if callback_progreso:
                    callback_progreso("Iniciando paletización...")

                # Cargar pedido
                logger.info("Cargando pedido...")
                productos, num_metro, num_euro, sumatorio = cargar_pedido(self.archivo_actual)

                # Motor de Reglas por Prioridades V2 (6 pasadas)
                logger.info("Ejecutando Motor de Reglas por Prioridades V2...")
                if callback_progreso:
                    callback_progreso("Ejecutando 6 pasadas (sagrados, pragmáticos, particiones, preferencias, forzado, balanceo)...")

                self.estado = asignar_paletizacion_v2(
                    productos,
                    num_metro,
                    num_euro,
                    sumatorio
                )

                # Validación final
                if not self.estado.es_valido():
                    logger.error("Estado inválido después del procesamiento")
                    messagebox.showerror("Error", "El estado final no es válido")
                    return

                logger.info("Paletización completada exitosamente")
                if callback_progreso:
                    callback_progreso("Completado")

                messagebox.showinfo(
                    "Éxito",
                    f"Paletización completada V2\n\n"
                    f"Palets generados: {len(self.estado.palets)}\n"
                    f"Altura promedio: {self.estado.altura_promedio():.2f}\n"
                    f"Desviación estándar: {self.estado.desviacion_estandar():.2f}"
                )

            except Exception as e:
                logger.error(f"Error durante paletización: {e}")
                messagebox.showerror("Error", f"Error durante paletización:\n{str(e)}")

        # Ejecutar en thread separado
        thread = threading.Thread(target=ejecutar, daemon=True)
        thread.start()

    def exportar_pdf_desde_dialogo(self):
        """Abre un diálogo para exportar los resultados a PDF"""
        if not self.estado:
            messagebox.showwarning("Advertencia", "No hay datos para exportar")
            return

        # Generar nombre automático basado en plataforma y fecha
        from datetime import datetime
        fecha_actual = datetime.now()

        if self.plataforma:
            nombre_sugerido = f"{self.plataforma.lower()}_{fecha_actual.day:02d}-{fecha_actual.month:02d}.pdf"
        else:
            nombre_sugerido = "reporte_paletizacion.pdf"

        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
            title="Guardar reporte PDF",
            initialfile=nombre_sugerido
        )

        if not filename:
            return

        self.exportar_pdf(filename)

    def exportar_pdf(self, ruta_salida: str):
        """
        Exporta los resultados a PDF.

        Args:
            ruta_salida: Ruta donde guardar el PDF
        """
        if not self.estado or not self.info_modo:
            messagebox.showwarning("Advertencia", "No hay datos para exportar")
            return

        try:
            logger.info(f"Exportando PDF a {ruta_salida}")
            # Pasar plataforma al exportador
            exporter = PDFExporter(self.estado, self.info_modo, self.plataforma)
            exporter.exportar(ruta_salida)
            logger.info("PDF exportado exitosamente")
            messagebox.showinfo("Éxito", "PDF exportado correctamente")

        except Exception as e:
            logger.error(f"Error al exportar PDF: {e}")
            messagebox.showerror("Error", f"Error al exportar PDF:\n{str(e)}")

    def tiene_datos(self) -> bool:
        """Verifica si hay datos cargados y procesados"""
        return self.estado is not None and self.info_modo is not None
