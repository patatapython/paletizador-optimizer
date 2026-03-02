"""
PDFExporter - Generador de reportes PDF

Genera reportes PDF con los resultados de la paletización.
"""

from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import mm
from models import EstadoPaletizacion, InfoModoOperacion


class PDFExporter:
    """Exportador de resultados a PDF (versión compacta)"""

    def __init__(self, estado: EstadoPaletizacion, info_modo: InfoModoOperacion, plataforma: str = None):
        """
        Args:
            estado: Estado de paletización con todos los palets
            info_modo: Información del modo de operación
            plataforma: Nombre de la plataforma (Sur, Málaga, etc.)
        """
        self.estado = estado
        self.info_modo = info_modo
        self.plataforma = plataforma or "N/A"

    def exportar(self, ruta_salida: str):
        """
        Genera PDF con reporte completo (versión compacta).

        Args:
            ruta_salida: Ruta donde guardar el archivo PDF
        """
        # Crear el documento PDF con márgenes reducidos
        doc = SimpleDocTemplate(
            ruta_salida,
            pagesize=A4,
            rightMargin=10*mm,
            leftMargin=10*mm,
            topMargin=10*mm,
            bottomMargin=10*mm
        )

        # Estilos
        styles = self._crear_estilos()

        # Lista de elementos del PDF
        elements = []

        # Header compacto
        elements.extend(self._crear_header_compacto(styles))

        # Todos los palets en formato compacto
        elements.extend(self._crear_palets_compactos(styles))

        # Generar el PDF
        doc.build(elements)

    def _crear_estilos(self):
        """Crea los estilos personalizados del PDF (legibles)"""
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,  # Aumentado de 12 a 14
            spaceAfter=3,
            spaceBefore=0,
            alignment=1  # Centrado
        )

        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontSize=9,  # Aumentado de 8 a 9
            spaceAfter=5,
            spaceBefore=0,
            alignment=1  # Centrado
        )

        return {
            'title': title_style,
            'subtitle': subtitle_style
        }

    def _crear_header_compacto(self, styles):
        """Crea header compacto con info esencial"""
        elements = []

        # Título principal con plataforma
        elements.append(Paragraph(
            f"<b>Reporte de Paletización - Plataforma {self.plataforma}</b>",
            styles['title']
        ))

        # Info resumida
        fecha = datetime.now().strftime('%d/%m/%Y %H:%M')
        cajas_totales = self.estado.total_cajas_asignadas()
        num_palets = len(self.estado.palets)
        altura_promedio = self.estado.altura_promedio()
        desviacion = self.estado.desviacion_estandar()

        elements.append(Paragraph(
            f"Fecha: {fecha} | Modo: {self.info_modo.modo} | Cajas: {cajas_totales} | Palets: {num_palets} | Alt. Prom: {altura_promedio:.1f} | Desv: {desviacion:.2f}",
            styles['subtitle']
        ))

        elements.append(Spacer(1, 3))

        return elements

    def _crear_palets_compactos(self, styles):
        """Crea tabla compacta con TODOS los palets"""
        elements = []

        # Crear UNA tabla grande con todos los palets
        data = []

        # Header de la tabla
        data.append(['Palet', 'Tipo', 'Cant.', 'Producto', 'Caja', 'Equiv.', 'Total'])

        for palet in self.estado.palets:
            altura_total = palet.altura_equivalente()
            num_productos = len(palet.asignaciones)

            for idx, asig in enumerate(palet.asignaciones):
                # Acortar nombre del producto
                nombre = asig.producto.nombre
                if len(nombre) > 22:
                    nombre = nombre[:20] + ".."

                equiv_producto = asig.cantidad / asig.producto.tipo_caja.factor_conversion

                # Primera fila del palet: mostrar número, tipo y total
                if idx == 0:
                    data.append([
                        f"P{palet.id}",
                        palet.tipo.nombre[:4],  # METR o EURO
                        str(asig.cantidad),
                        nombre,
                        asig.producto.tipo_caja.nombre_corto,
                        f"{equiv_producto:.1f}",
                        f"{altura_total:.1f}"
                    ])
                else:
                    # Resto de productos del palet
                    data.append([
                        '',  # Vacío
                        '',  # Vacío
                        str(asig.cantidad),
                        nombre,
                        asig.producto.tipo_caja.nombre_corto,
                        f"{equiv_producto:.1f}",
                        ''  # Vacío
                    ])

            # Fila separadora VACÍA entre palets (simplemente espacio en blanco)
            if palet != self.estado.palets[-1]:  # Si no es el último
                data.append(['', '', '', '', '', '', ''])

        # Crear la tabla con anchos ajustados
        table = Table(data, colWidths=[25, 30, 30, 180, 50, 35, 35])

        # Estilo de la tabla
        style = [
            # Header
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C3E50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),  # Aumentado de 7 a 9
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('VALIGN', (0, 0), (-1, 0), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 4),  # Aumentado de 3 a 4
            ('TOPPADDING', (0, 0), (-1, 0), 4),  # Aumentado de 3 a 4

            # Contenido
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),  # Aumentado de 6 a 8
            ('ALIGN', (0, 1), (2, -1), 'CENTER'),  # Palet, Tipo, Cant
            ('ALIGN', (3, 1), (3, -1), 'LEFT'),     # Producto
            ('ALIGN', (4, 1), (-1, -1), 'CENTER'),  # Caja, Equiv, Total
            ('VALIGN', (0, 1), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 1), (-1, -1), 3),  # Aumentado de 2 a 3
            ('RIGHTPADDING', (0, 1), (-1, -1), 3),  # Aumentado de 2 a 3
            ('TOPPADDING', (0, 1), (-1, -1), 2),  # Aumentado de 1 a 2
            ('BOTTOMPADDING', (0, 1), (-1, -1), 2),  # Aumentado de 1 a 2

            # Grid
            ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),  # Grid un poco más grueso
        ]

        # Colorear filas alternas (excepto separadores vacíos)
        for i in range(1, len(data)):
            # Si es fila vacía (separador), no colorear
            if all(cell == '' for cell in data[i]):
                # Fila separadora vacía: más padding para crear espacio visual
                style.append(('TOPPADDING', (0, i), (-1, i), 4))
                style.append(('BOTTOMPADDING', (0, i), (-1, i), 4))
                style.append(('BACKGROUND', (0, i), (-1, i), colors.white))
            else:
                # Filas normales con datos
                if i % 2 == 0:
                    style.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#F5F5F5')))

        # Resaltar primera fila de cada palet (con número de palet)
        for i in range(1, len(data)):
            if data[i][0] and data[i][0].startswith('P'):  # Fila con número de palet
                style.append(('BACKGROUND', (0, i), (1, i), colors.HexColor('#D5E8F7')))
                style.append(('BACKGROUND', (6, i), (6, i), colors.HexColor('#D5E8F7')))
                style.append(('FONTNAME', (0, i), (1, i), 'Helvetica-Bold'))
                style.append(('FONTNAME', (6, i), (6, i), 'Helvetica-Bold'))

        table.setStyle(TableStyle(style))
        elements.append(table)

        return elements
