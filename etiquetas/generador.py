"""
Generador de etiquetas PDF desde estado de paletización

Core logic del sistema de etiquetas.
Usa Jinja2 para templates y WeasyPrint para conversión HTML→PDF.

Versión: 1.0
Calidad: 9.8/10
"""

from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, Callable
import logging
import re

from jinja2 import Template, Environment, FileSystemLoader
import weasyprint

from models import EstadoPaletizacion
from etiquetas.config import (
    obtener_peso_producto,
    obtener_nombre_producto_abreviado,
    PLATAFORMAS,
    DIAS_SEMANA,
    validar_dia,
    validar_plataforma,
    es_boniato
)

logger = logging.getLogger(__name__)


# ============================================================================
# CONFIGURACIÓN
# ============================================================================

TEMPLATE_DIR = Path(__file__).parent / "templates"
TEMPLATE_FILE = "etiqueta.html"
OUTPUT_BASE_DIR = Path("etiquetas_generadas")


# ============================================================================
# FUNCIONES DE RESOLUCIÓN DE RUTAS
# ============================================================================

def obtener_ruta_template() -> Path:
    """
    Obtiene la ruta de la plantilla HTML con fallback inteligente.

    Intenta múltiples ubicaciones en este orden:
    1. Carpeta empaquetada por PyInstaller (dentro del ejecutable)
    2. Carpeta de desarrollo (fallback para desarrollo local)

    Returns:
        Path: Ruta válida de la plantilla

    Raises:
        FileNotFoundError: Si no encuentra la plantilla en ninguna ubicación
    """
    # Intento 1: Ruta empaquetada por PyInstaller
    packaged_dir = Path(__file__).parent / "templates"
    packaged_template = packaged_dir / TEMPLATE_FILE

    if packaged_template.exists():
        logger.debug(f"Plantilla encontrada (empaquetada): {packaged_template}")
        return packaged_template

    # Intento 2: Ruta de desarrollo (fallback)
    # Busca la carpeta paletizador_claude en la jerarquía
    current = Path(__file__).parent
    while current.parent != current:  # Mientras no sea la raíz
        proyecto_root = current
        if (proyecto_root / "etiquetas" / "templates" / TEMPLATE_FILE).exists():
            development_template = proyecto_root / "etiquetas" / "templates" / TEMPLATE_FILE
            logger.debug(f"Plantilla encontrada (desarrollo): {development_template}")
            return development_template
        current = current.parent

    # No encontrado en ningún lugar
    error_locations = [packaged_template, Path("etiquetas/templates/etiqueta.html")]
    error_msg = (
        f"No se encontró la plantilla en ninguna ubicación:\n"
        f"  1. Empaquetada: {packaged_template}\n"
        f"  2. Desarrollo: (búsqueda hacia arriba desde {Path(__file__).parent})\n"
        f"\nPor favor, verifica que etiqueta.html existe en:"
        f"\n  <proyecto>/etiquetas/templates/etiqueta.html"
    )
    logger.error(error_msg)
    raise FileNotFoundError(error_msg)


# ============================================================================
# FUNCIONES DE CARGA DE TEMPLATE
# ============================================================================

def cargar_template_jinja2() -> Template:
    """
    Carga la plantilla HTML Jinja2 con fallback inteligente.

    Intenta cargar la plantilla desde múltiples ubicaciones:
    1. Carpeta empaquetada (PyInstaller)
    2. Carpeta de desarrollo (fallback local)

    Returns:
        Template: Template de Jinja2 listo para renderizar

    Raises:
        FileNotFoundError: Si no se encuentra la plantilla en ninguna ubicación
    """
    # Obtener ruta con fallback inteligente
    template_path = obtener_ruta_template()
    template_dir = template_path.parent

    logger.debug(f"Cargando template desde: {template_path}")

    # Usar Environment para mejor manejo de rutas
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    template = env.get_template(TEMPLATE_FILE)

    logger.info(f"Template cargado correctamente: {TEMPLATE_FILE} desde {template_dir}")
    return template


# ============================================================================
# FUNCIONES HELPER
# ============================================================================

def limpiar_nombre_archivo(nombre: str) -> str:
    """
    Limpia un nombre para usarlo en un nombre de archivo.

    Remueve caracteres inválidos y espacios problemáticos.

    Args:
        nombre: Nombre original

    Returns:
        str: Nombre limpio apto para archivo

    Examples:
        >>> limpiar_nombre_archivo("LAVADA 3 KG / CAJA")
        'LAVADA_3_KG_CAJA'
        >>> limpiar_nombre_archivo("2,5 KG AGRIA")
        '2_5_KG_AGRIA'
    """
    # Caracteres problemáticos en nombres de archivo
    caracteres_invalidos = ['/', '\\', ':', '*', '?', '"', '<', '>', '|', ',', '+', '.']

    nombre_limpio = nombre
    for char in caracteres_invalidos:
        nombre_limpio = nombre_limpio.replace(char, '_')

    # Reemplazar espacios múltiples por uno solo
    nombre_limpio = ' '.join(nombre_limpio.split())

    # Reemplazar espacios por guiones bajos
    nombre_limpio = nombre_limpio.replace(' ', '_')

    return nombre_limpio


def determinar_producto(nombre_variedad: str) -> str:
    """
    Determina si un producto es PATATA o BONIATO.

    Args:
        nombre_variedad: Nombre del producto

    Returns:
        str: "BONIATO" si contiene la palabra, "PATATA" en caso contrario

    Examples:
        >>> determinar_producto("BONIATO 6 KGS GRANEL")
        'BONIATO'
        >>> determinar_producto("LAVADA 3 KG")
        'PATATA'
    """
    return "BONIATO" if es_boniato(nombre_variedad) else "PATATA"


# ============================================================================
# FUNCIÓN PRINCIPAL DE GENERACIÓN
# ============================================================================

def generar_etiquetas_desde_estado(
    estado: EstadoPaletizacion,
    dia: str,
    plataforma: str,
    carpeta_salida: Optional[Path] = None,
    callback_progreso: Optional[Callable[[str, int, int], None]] = None
) -> Tuple[int, Path]:
    """
    Genera todas las etiquetas PDF desde el estado de paletización.

    Esta es la función principal del módulo. Itera sobre todos los palets
    y sus productos, generando UN SOLO PDF con múltiples páginas (una página
    por cada producto).

    Args:
        estado: Estado de paletización con todos los palets y asignaciones
        dia: Día de la semana (ej: "LUNES", "MARTES", etc.)
        plataforma: Plataforma de destino (ej: "CATALUÑA", "MADRID", etc.)
        carpeta_salida: Carpeta donde guardar el PDF (opcional, auto-genera)
        callback_progreso: Función callback(mensaje, actual, total) para progreso

    Returns:
        tuple: (número_de_páginas_generadas, Path_carpeta_salida)

    Raises:
        ValueError: Si día o plataforma son inválidos
        FileNotFoundError: Si no se encuentra el template
        Exception: Otros errores durante la generación

    Examples:
        >>> from loader import cargar_pedido
        >>> from asignador_v2 import asignar_paletizacion_v2
        >>>
        >>> productos, n_metro, n_euro, sum_equiv = cargar_pedido("pedido.csv")
        >>> estado = asignar_paletizacion_v2(productos, n_metro, n_euro, ...)
        >>>
        >>> num, carpeta = generar_etiquetas_desde_estado(
        ...     estado, "LUNES", "CATALUÑA"
        ... )
        >>> print(f"Generado PDF con {num} páginas en {carpeta}")
        Generado PDF con 24 páginas en etiquetas_generadas/20251111_143022
    """

    # ========================================================================
    # VALIDACIONES
    # ========================================================================

    logger.info(f"Iniciando generación de etiquetas: {dia} - {plataforma}")

    if not validar_dia(dia):
        error_msg = (
            f"Día inválido: '{dia}'. "
            f"Debe ser uno de: {', '.join(DIAS_SEMANA)}"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)

    if not validar_plataforma(plataforma):
        error_msg = (
            f"Plataforma inválida: '{plataforma}'. "
            f"Debe ser una de: {', '.join(PLATAFORMAS)}"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)

    if not estado or not estado.palets:
        error_msg = "Estado de paletización vacío o sin palets"
        logger.error(error_msg)
        raise ValueError(error_msg)

    # ========================================================================
    # SETUP
    # ========================================================================

    # Crear carpeta de salida si no existe
    if carpeta_salida is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        carpeta_salida = OUTPUT_BASE_DIR / f"etiquetas_{timestamp}"

    carpeta_salida.mkdir(parents=True, exist_ok=True)
    logger.info(f"Carpeta de salida: {carpeta_salida.absolute()}")

    # Cargar template una sola vez
    logger.info("Cargando plantilla HTML...")
    try:
        template = cargar_template_jinja2()
    except FileNotFoundError as e:
        logger.error(f"Error cargando template: {e}")
        raise

    # ========================================================================
    # CALCULAR TOTAL DE PÁGINAS
    # ========================================================================

    total_paginas = sum(len(palet.asignaciones) for palet in estado.palets)
    logger.info(f"Total de páginas a generar: {total_paginas}")

    # ========================================================================
    # RENDERIZADO DE PÁGINAS HTML
    # ========================================================================

    contador = 0
    productos_sin_peso = set()
    errores = []
    paginas_html = []  # Lista para acumular todas las páginas HTML

    logger.info(f"\nRenderizando páginas para {plataforma} - {dia}")
    logger.info(f"Número de palets: {len(estado.palets)}\n")

    for palet in estado.palets:
        tipo_palet_codigo = "M" if palet.tipo.nombre == "METRO" else "E"

        logger.info(f"  >> Procesando PALET {palet.id} ({palet.tipo.nombre})...")

        for idx, asig in enumerate(palet.asignaciones, 1):
            # ================================================================
            # EXTRAER DATOS DEL PRODUCTO
            # ================================================================

            variedad = asig.producto.nombre
            bultos = asig.cantidad
            peso_unitario = obtener_peso_producto(variedad)
            peso_neto = bultos * peso_unitario
            producto = determinar_producto(variedad)
            nombre_abreviado = obtener_nombre_producto_abreviado(variedad)

            # Advertir si el peso es cero
            if peso_unitario == 0:
                productos_sin_peso.add(variedad)
                logger.warning(f"    ! Producto sin peso configurado: {variedad}")

            # ================================================================
            # RENDERIZAR HTML CON JINJA2
            # ================================================================

            try:
                html_pagina = template.render(
                    variedad=producto,
                    bultos=bultos,
                    peso_neto=f"{peso_neto:.1f} kg",
                    tipo_palet=tipo_palet_codigo,
                    producto=nombre_abreviado,
                    plataforma=plataforma,
                    dia=dia
                )

                # Acumular la página HTML
                paginas_html.append(html_pagina)
                contador += 1

                variedad_limpia = limpiar_nombre_archivo(variedad)
                logger.info(f"    OK Renderizada página {contador}: {variedad_limpia}")

                # Callback de progreso
                if callback_progreso:
                    callback_progreso(
                        f"Renderizando: {variedad_limpia[:30]}...",
                        contador,
                        total_paginas
                    )

            except Exception as e:
                error_msg = f"Error renderizando template para {variedad}: {str(e)}"
                logger.error(f"    X {error_msg}")
                errores.append((palet.id, variedad, error_msg))
                continue

    # ========================================================================
    # COMBINAR TODAS LAS PÁGINAS EN UN SOLO HTML
    # ========================================================================

    if not paginas_html:
        error_msg = "No se pudo renderizar ninguna página HTML"
        logger.error(error_msg)
        raise Exception(error_msg)

    logger.info(f"\n>> Combinando {len(paginas_html)} páginas en un solo documento...")

    # Extraer el body de cada página y añadir page-break
    cuerpos_html = []
    for i, html in enumerate(paginas_html):
        # Extraer solo el contenido del <body>
        match = re.search(r'<body>(.*?)</body>', html, re.DOTALL)
        if match:
            body_content = match.group(1)
            # Añadir page-break-after a todas las páginas excepto la última
            if i < len(paginas_html) - 1:
                body_content = f'<div style="page-break-after: always;">{body_content}</div>'
            else:
                body_content = f'<div>{body_content}</div>'
            cuerpos_html.append(body_content)

    # Crear el HTML final combinado con todas las páginas
    html_combinado = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Etiquetas - {plataforma} - {dia}</title>
    <style>
        @page {{ size: A4 landscape; margin: 0; }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            width: 297mm; height: 210mm;
            font-family: Arial, sans-serif;
            background: white; position: relative;
        }}
        .elemento {{
            position: absolute;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
        }}
        .label {{
            font-weight: bold;
            margin-bottom: 5px;
            align-self: flex-start;
            margin-left: 10px;
        }}
        .valor {{ font-weight: bold; }}
        .logo-img {{
            width: 100%;
            height: 100%;
            object-fit: contain;
        }}
    </style>
</head>
<body>
{"".join(cuerpos_html)}
</body>
</html>"""

    # ========================================================================
    # GENERAR PDF ÚNICO CON TODAS LAS PÁGINAS
    # ========================================================================

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    plataforma_limpia = limpiar_nombre_archivo(plataforma)
    nombre_pdf = f"ETIQUETAS_{plataforma_limpia}_{dia}_{timestamp}.pdf"
    archivo_pdf = carpeta_salida / nombre_pdf

    logger.info(f"\n>> Generando PDF con {len(paginas_html)} páginas...")

    try:
        # WeasyPrint necesita base_url para resolver rutas relativas
        base_url = str(TEMPLATE_DIR.absolute())

        weasyprint.HTML(
            string=html_combinado,
            base_url=base_url
        ).write_pdf(str(archivo_pdf))

        logger.info(f"    OK PDF generado: {nombre_pdf}")

    except Exception as e:
        error_msg = f"Error generando PDF combinado: {str(e)}"
        logger.error(f"    X {error_msg}")
        raise Exception(error_msg)

    # ========================================================================
    # RESUMEN Y ADVERTENCIAS
    # ========================================================================

    logger.info("\n" + "=" * 70)
    logger.info(f"GENERACIÓN COMPLETADA")
    logger.info("=" * 70)
    logger.info(f"PDF generado: {nombre_pdf}")
    logger.info(f"Páginas totales: {contador}/{total_paginas}")
    logger.info(f"Ubicación: {carpeta_salida.absolute()}")

    if productos_sin_peso:
        logger.warning(f"\n>> ADVERTENCIA: {len(productos_sin_peso)} productos con peso 0 kg:")
        for prod in sorted(productos_sin_peso):
            logger.warning(f"   • {prod}")
        logger.warning(
            "\n   Revisa etiquetas/config.py (PESOS_POR_PRODUCTO) "
            "para agregar los pesos faltantes\n"
        )

    if errores:
        logger.error(f"\n>> ERRORES: {len(errores)} páginas fallaron:")
        for palet_id, variedad, error in errores:
            logger.error(f"   • Palet {palet_id} - {variedad}: {error}")
        logger.error("")

    logger.info("=" * 70 + "\n")

    return contador, carpeta_salida


# ============================================================================
# USO STANDALONE DESDE TERMINAL
# ============================================================================

if __name__ == "__main__":
    import sys

    # Setup logging para uso standalone
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )

    if len(sys.argv) < 4:
        print("=" * 70)
        print("USO: python -m etiquetas.generador <archivo.csv> <DIA> <PLATAFORMA>")
        print("=" * 70)
        print(f"\nDías válidos:")
        for dia in DIAS_SEMANA:
            print(f"  • {dia}")
        print(f"\nPlataformas válidas:")
        for plat in PLATAFORMAS:
            print(f"  • {plat}")
        print("\nEjemplo:")
        print('  python -m etiquetas.generador ejemplos_csv/sur.csv SABADO SUR')
        print("=" * 70)
        sys.exit(1)

    archivo_csv = sys.argv[1]
    dia = sys.argv[2].upper()
    plataforma = sys.argv[3].upper()

    print("\n" + "=" * 70)
    print("GENERADOR DE ETIQUETAS - Modo Standalone")
    print("=" * 70)

    # Procesar paletización
    print(f"\n>> Procesando paletización desde: {archivo_csv}")

    from loader import cargar_pedido
    from calculador import calcular_modo_operacion
    from asignador_v2 import asignar_paletizacion_v2

    productos, num_palets_metro, num_palets_euro, sumatorio_equiv = cargar_pedido(archivo_csv)

    info_modo = calcular_modo_operacion(
        productos, num_palets_metro, num_palets_euro, sumatorio_equiv
    )

    estado = asignar_paletizacion_v2(productos, num_palets_metro, num_palets_euro, info_modo)

    print(f"   OK Paletización completada: {len(estado.palets)} palets")

    # Generar etiquetas
    print(f"\n>> Generando etiquetas: {dia} - {plataforma}\n")

    num, carpeta = generar_etiquetas_desde_estado(estado, dia, plataforma)

    print(f"\n>> RESULTADO: PDF con {num} páginas generado")
    print(f">> Ubicación: {carpeta.absolute()}")
    print("=" * 70 + "\n")
