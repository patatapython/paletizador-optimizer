"""
Parser de Excel de pedidos para extracción automática de pedidos por plataforma.

Este módulo lee directamente el Excel de pedidos y extrae todos los pedidos
de las 5 plataformas (SUR, MÁLAGA, MADRID, GETAFE, SANTANDER) automáticamente.

Versión: 1.0
"""

from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

import pandas as pd

logger = logging.getLogger(__name__)


# ============================================================================
# ESTRUCTURAS DE DATOS
# ============================================================================

@dataclass
class ProductoExcel:
    """Representa un producto extraído del Excel"""
    nombre: str
    cantidad: int
    tipo_caja: str


@dataclass
class PedidoPlataforma:
    """Representa un pedido completo de una plataforma"""
    plataforma: str
    productos: List[ProductoExcel]
    num_palets_metro: int
    num_palets_euro: int
    sumatorio_equiv: float = 0.0  # Suma de cajas equivalentes

    def es_valido(self) -> bool:
        """Verifica si el pedido tiene datos válidos"""
        return (
            len(self.productos) > 0 and
            (self.num_palets_metro > 0 or self.num_palets_euro > 0)
        )

    def calcular_sumatorio(self):
        """
        Calcula el sumatorio de cajas equivalentes.

        Convierte todos los productos a su equivalente LL_6424
        y suma el total. Excluye MB01.
        """
        from models import TipoCaja

        total = 0.0
        for prod in self.productos:
            # EXCLUIR MB01 (tiene su propio sistema de paletización)
            if prod.tipo_caja == "MB01":
                continue

            # Buscar el tipo de caja
            tipo_caja = TipoCaja.desde_nombre(prod.tipo_caja)
            if tipo_caja is None:
                tipo_caja = TipoCaja.LL_6424  # Por defecto

            # Calcular equivalentes (dividir por factor_conversion)
            equiv = prod.cantidad / tipo_caja.factor_conversion
            total += equiv

        self.sumatorio_equiv = total
        return total


# ============================================================================
# CONSTANTES DE CONFIGURACIÓN
# ============================================================================

# Pestañas que nos interesan
PESTAÑA_SUR = "SUR"
PESTAÑA_MADRID_SANT = "MADRID-SANT"

# Filas clave (índices base 0)
FILA_HEADER = 2
FILA_PRODUCTOS_INICIO = 3
FILA_PRODUCTOS_FIN = 35  # Aproximado, se detecta automáticamente
FILA_PALETS_METRO = 38
FILA_PALETS_EURO = 39

# Columnas pestaña SUR (base 0)
SUR_COL_NOMBRE = 0
SUR_COL_CAJAS_SUR = 1
SUR_COL_CAJAS_MALAGA = 4  # FIX: Era 3, debe ser 4
SUR_COL_TIPO_CAJA = 8
SUR_COL_PALETS_SUR = 2
SUR_COL_PALETS_MALAGA = 5

# Columnas pestaña MADRID-SANT (base 0)
MADRID_COL_NOMBRE = 0
MADRID_COL_CAJAS_MADRID = 1
MADRID_COL_CAJAS_GETAFE = 3
MADRID_COL_CAJAS_SANTANDER = 6
MADRID_COL_TIPO_CAJA = 10
MADRID_COL_PALETS_MADRID = 2
MADRID_COL_PALETS_GETAFE = 4
MADRID_COL_PALETS_SANTANDER = 7

# Mapeo de nombres de tipo de caja del Excel → nombres del sistema
MAPEO_TIPOS_CAJA = {
    "LL 64*24": "LL 64×24",
    "LL 64*16": "LL 64×16",
    "LL 43*14": "LL 43×14",
    "LL 43*10": "LL 43×10",
    "MB01": "MB01",
}


# ============================================================================
# FUNCIONES HELPER
# ============================================================================

def normalizar_tipo_caja(tipo_caja_excel: str) -> str:
    """
    Normaliza el tipo de caja del Excel al formato del sistema.

    Args:
        tipo_caja_excel: Tipo de caja como aparece en el Excel

    Returns:
        str: Tipo de caja normalizado

    Examples:
        >>> normalizar_tipo_caja("LL 64*24")
        'LL 64×24'
    """
    tipo_limpio = str(tipo_caja_excel).strip().upper()
    return MAPEO_TIPOS_CAJA.get(tipo_limpio, tipo_limpio)


def es_fila_producto_valida(nombre: any, cantidad: any) -> bool:
    """
    Verifica si una fila contiene un producto válido.

    Args:
        nombre: Valor de la columna nombre
        cantidad: Valor de la columna cantidad

    Returns:
        bool: True si es un producto válido
    """
    # Verificar que nombre existe y no es NaN
    if pd.isna(nombre):
        return False

    nombre_str = str(nombre).strip().upper()

    # Ignorar filas vacías
    if not nombre_str:
        return False

    # Ignorar filas que son totales o separadores
    if any(palabra in nombre_str for palabra in ["TOTAL", "FDO.", "RESPONSABLE", "VALIDACION"]):
        return False

    # Ignorar filas que son texto de encabezado
    if nombre_str in ["NAN", "KILOS", "CAJAS", "BOLSAS"]:
        return False

    # Verificar que la cantidad sea válida
    if pd.isna(cantidad):
        return False

    try:
        cant_int = int(float(cantidad))
        # Solo incluir productos con cantidad > 0
        return cant_int > 0
    except (ValueError, TypeError):
        return False


def leer_valor_entero(valor: any, default: int = 0) -> int:
    """
    Lee un valor y lo convierte a entero, retornando default si falla.

    Args:
        valor: Valor a convertir
        default: Valor por defecto si falla la conversión

    Returns:
        int: Valor convertido o default
    """
    if pd.isna(valor):
        return default

    try:
        return int(float(valor))
    except (ValueError, TypeError):
        return default


# ============================================================================
# FUNCIONES DE EXTRACCIÓN
# ============================================================================

def extraer_productos_columna(
    df: pd.DataFrame,
    col_nombre: int,
    col_cantidad: int,
    col_tipo_caja: int,
    plataforma: str
) -> List[ProductoExcel]:
    """
    Extrae productos de una columna específica del Excel.

    Args:
        df: DataFrame con los datos del Excel
        col_nombre: Índice de columna con el nombre del producto
        col_cantidad: Índice de columna con la cantidad
        col_tipo_caja: Índice de columna con el tipo de caja
        plataforma: Nombre de la plataforma (para logging)

    Returns:
        List[ProductoExcel]: Lista de productos extraídos
    """
    productos = []

    for idx in range(FILA_PRODUCTOS_INICIO, min(FILA_PRODUCTOS_FIN, len(df))):
        row = df.iloc[idx]

        nombre = row[col_nombre]
        cantidad = row[col_cantidad]
        tipo_caja = row[col_tipo_caja]

        if not es_fila_producto_valida(nombre, cantidad):
            continue

        # Convertir cantidad a entero
        cant_int = leer_valor_entero(cantidad, 0)
        if cant_int <= 0:
            continue

        # Normalizar tipo de caja
        tipo_caja_norm = normalizar_tipo_caja(tipo_caja) if pd.notna(tipo_caja) else "LL 64×24"

        # EXCLUIR MB01 (tiene su propio sistema de paletización)
        if tipo_caja_norm == "MB01":
            logger.debug(f"  {plataforma}: Excluyendo MB01: {str(nombre).strip()} x{cant_int}")
            continue

        # Crear producto
        producto = ProductoExcel(
            nombre=str(nombre).strip(),
            cantidad=cant_int,
            tipo_caja=tipo_caja_norm
        )
        productos.append(producto)

        logger.debug(f"  {plataforma}: {producto.nombre} x{producto.cantidad} ({producto.tipo_caja})")

    return productos


def extraer_pedido_sur(df: pd.DataFrame) -> PedidoPlataforma:
    """
    Extrae el pedido de la plataforma SUR de la pestaña SUR.

    Args:
        df: DataFrame con la pestaña SUR

    Returns:
        PedidoPlataforma: Pedido de SUR
    """
    logger.info("  >> Extrayendo pedido SUR...")

    productos = extraer_productos_columna(
        df,
        col_nombre=SUR_COL_NOMBRE,
        col_cantidad=SUR_COL_CAJAS_SUR,
        col_tipo_caja=SUR_COL_TIPO_CAJA,
        plataforma="SUR"
    )

    # Extraer número de palets
    num_metro = leer_valor_entero(df.iloc[FILA_PALETS_METRO, SUR_COL_PALETS_SUR], 0)
    num_euro = leer_valor_entero(df.iloc[FILA_PALETS_EURO, SUR_COL_PALETS_SUR], 0)

    pedido = PedidoPlataforma(
        plataforma="SUR",
        productos=productos,
        num_palets_metro=num_metro,
        num_palets_euro=num_euro
    )
    pedido.calcular_sumatorio()

    logger.info(f"     SUR: {len(productos)} productos, {num_metro} METRO, {num_euro} EURO, sumatorio={pedido.sumatorio_equiv:.2f}")

    return pedido


def extraer_pedido_malaga(df: pd.DataFrame) -> PedidoPlataforma:
    """
    Extrae el pedido de la plataforma MÁLAGA de la pestaña SUR.

    Args:
        df: DataFrame con la pestaña SUR

    Returns:
        PedidoPlataforma: Pedido de MÁLAGA
    """
    logger.info("  >> Extrayendo pedido MÁLAGA...")

    productos = extraer_productos_columna(
        df,
        col_nombre=SUR_COL_NOMBRE,
        col_cantidad=SUR_COL_CAJAS_MALAGA,
        col_tipo_caja=SUR_COL_TIPO_CAJA,
        plataforma="MÁLAGA"
    )

    # Extraer número de palets
    num_metro = leer_valor_entero(df.iloc[FILA_PALETS_METRO, SUR_COL_PALETS_MALAGA], 0)
    num_euro = leer_valor_entero(df.iloc[FILA_PALETS_EURO, SUR_COL_PALETS_MALAGA], 0)

    pedido = PedidoPlataforma(
        plataforma="MÁLAGA",
        productos=productos,
        num_palets_metro=num_metro,
        num_palets_euro=num_euro
    )
    pedido.calcular_sumatorio()

    logger.info(f"     MÁLAGA: {len(productos)} productos, {num_metro} METRO, {num_euro} EURO, sumatorio={pedido.sumatorio_equiv:.2f}")

    return pedido


def extraer_pedido_madrid(df: pd.DataFrame) -> PedidoPlataforma:
    """
    Extrae el pedido de la plataforma MADRID de la pestaña MADRID-SANT.

    Args:
        df: DataFrame con la pestaña MADRID-SANT

    Returns:
        PedidoPlataforma: Pedido de MADRID
    """
    logger.info("  >> Extrayendo pedido MADRID...")

    productos = extraer_productos_columna(
        df,
        col_nombre=MADRID_COL_NOMBRE,
        col_cantidad=MADRID_COL_CAJAS_MADRID,
        col_tipo_caja=MADRID_COL_TIPO_CAJA,
        plataforma="MADRID"
    )

    # Extraer número de palets
    num_metro = leer_valor_entero(df.iloc[FILA_PALETS_METRO, MADRID_COL_PALETS_MADRID], 0)
    num_euro = leer_valor_entero(df.iloc[FILA_PALETS_EURO, MADRID_COL_PALETS_MADRID], 0)

    pedido = PedidoPlataforma(
        plataforma="MADRID",
        productos=productos,
        num_palets_metro=num_metro,
        num_palets_euro=num_euro
    )
    pedido.calcular_sumatorio()

    logger.info(f"     MADRID: {len(productos)} productos, {num_metro} METRO, {num_euro} EURO, sumatorio={pedido.sumatorio_equiv:.2f}")

    return pedido


def extraer_pedido_getafe(df: pd.DataFrame) -> PedidoPlataforma:
    """
    Extrae el pedido de la plataforma GETAFE de la pestaña MADRID-SANT.

    Args:
        df: DataFrame con la pestaña MADRID-SANT

    Returns:
        PedidoPlataforma: Pedido de GETAFE
    """
    logger.info("  >> Extrayendo pedido GETAFE...")

    productos = extraer_productos_columna(
        df,
        col_nombre=MADRID_COL_NOMBRE,
        col_cantidad=MADRID_COL_CAJAS_GETAFE,
        col_tipo_caja=MADRID_COL_TIPO_CAJA,
        plataforma="GETAFE"
    )

    # Extraer número de palets
    num_metro = leer_valor_entero(df.iloc[FILA_PALETS_METRO, MADRID_COL_PALETS_GETAFE], 0)
    num_euro = leer_valor_entero(df.iloc[FILA_PALETS_EURO, MADRID_COL_PALETS_GETAFE], 0)

    pedido = PedidoPlataforma(
        plataforma="GETAFE",
        productos=productos,
        num_palets_metro=num_metro,
        num_palets_euro=num_euro
    )
    pedido.calcular_sumatorio()

    logger.info(f"     GETAFE: {len(productos)} productos, {num_metro} METRO, {num_euro} EURO, sumatorio={pedido.sumatorio_equiv:.2f}")

    return pedido


def extraer_pedido_santander(df: pd.DataFrame) -> PedidoPlataforma:
    """
    Extrae el pedido de la plataforma SANTANDER de la pestaña MADRID-SANT.

    Args:
        df: DataFrame con la pestaña MADRID-SANT

    Returns:
        PedidoPlataforma: Pedido de SANTANDER
    """
    logger.info("  >> Extrayendo pedido SANTANDER...")

    productos = extraer_productos_columna(
        df,
        col_nombre=MADRID_COL_NOMBRE,
        col_cantidad=MADRID_COL_CAJAS_SANTANDER,
        col_tipo_caja=MADRID_COL_TIPO_CAJA,
        plataforma="SANTANDER"
    )

    # Extraer número de palets
    num_metro = leer_valor_entero(df.iloc[FILA_PALETS_METRO, MADRID_COL_PALETS_SANTANDER], 0)
    num_euro = leer_valor_entero(df.iloc[FILA_PALETS_EURO, MADRID_COL_PALETS_SANTANDER], 0)

    pedido = PedidoPlataforma(
        plataforma="SANTANDER",
        productos=productos,
        num_palets_metro=num_metro,
        num_palets_euro=num_euro
    )
    pedido.calcular_sumatorio()

    logger.info(f"     SANTANDER: {len(productos)} productos, {num_metro} METRO, {num_euro} EURO, sumatorio={pedido.sumatorio_equiv:.2f}")

    return pedido


# ============================================================================
# FUNCIÓN PRINCIPAL
# ============================================================================

def extraer_pedidos_desde_excel(archivo_excel: Path) -> Dict[str, PedidoPlataforma]:
    """
    Extrae todos los pedidos desde el Excel de pedidos.

    Esta es la función principal del módulo. Lee el Excel y extrae automáticamente
    los pedidos de las 5 plataformas (SUR, MÁLAGA, MADRID, GETAFE, SANTANDER).

    Args:
        archivo_excel: Ruta al archivo Excel de pedidos

    Returns:
        Dict[str, PedidoPlataforma]: Diccionario con los pedidos por plataforma.
            Solo incluye plataformas con pedidos válidos (productos + palets > 0)

    Raises:
        FileNotFoundError: Si no se encuentra el archivo Excel
        ValueError: Si el Excel no tiene la estructura esperada

    Examples:
        >>> pedidos = extraer_pedidos_desde_excel(Path("pedido.xls"))
        >>> print(f"Plataformas detectadas: {list(pedidos.keys())}")
        Plataformas detectadas: ['SUR', 'MÁLAGA', 'MADRID', 'GETAFE', 'SANTANDER']
        >>>
        >>> pedido_sur = pedidos['SUR']
        >>> print(f"SUR: {len(pedido_sur.productos)} productos")
        SUR: 12 productos
    """

    # ========================================================================
    # VALIDACIONES
    # ========================================================================

    logger.info("=" * 70)
    logger.info(f"EXTRAYENDO PEDIDOS DESDE EXCEL")
    logger.info("=" * 70)
    logger.info(f"Archivo: {archivo_excel}")

    if not archivo_excel.exists():
        error_msg = f"No se encuentra el archivo Excel: {archivo_excel}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    # ========================================================================
    # LEER EXCEL
    # ========================================================================

    try:
        logger.info("\n>> Leyendo Excel...")
        xls = pd.ExcelFile(archivo_excel)

        # Verificar que existen las pestañas necesarias
        if PESTAÑA_SUR not in xls.sheet_names:
            raise ValueError(f"No se encuentra la pestaña '{PESTAÑA_SUR}' en el Excel")

        if PESTAÑA_MADRID_SANT not in xls.sheet_names:
            raise ValueError(f"No se encuentra la pestaña '{PESTAÑA_MADRID_SANT}' en el Excel")

        logger.info(f"   OK Pestañas encontradas: {PESTAÑA_SUR}, {PESTAÑA_MADRID_SANT}")

    except Exception as e:
        error_msg = f"Error leyendo Excel: {str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    # ========================================================================
    # EXTRAER PEDIDOS
    # ========================================================================

    pedidos = {}

    # Leer pestaña SUR
    logger.info(f"\n>> Procesando pestaña {PESTAÑA_SUR}...")
    df_sur = pd.read_excel(archivo_excel, sheet_name=PESTAÑA_SUR, header=None)

    pedido_sur = extraer_pedido_sur(df_sur)
    if pedido_sur.es_valido():
        pedidos["SUR"] = pedido_sur
    else:
        logger.warning("   ! Pedido SUR vacío o sin palets, se omite")

    pedido_malaga = extraer_pedido_malaga(df_sur)
    if pedido_malaga.es_valido():
        pedidos["MÁLAGA"] = pedido_malaga
    else:
        logger.warning("   ! Pedido MÁLAGA vacío o sin palets, se omite")

    # Leer pestaña MADRID-SANT
    logger.info(f"\n>> Procesando pestaña {PESTAÑA_MADRID_SANT}...")
    df_madrid = pd.read_excel(archivo_excel, sheet_name=PESTAÑA_MADRID_SANT, header=None)

    pedido_madrid = extraer_pedido_madrid(df_madrid)
    if pedido_madrid.es_valido():
        pedidos["MADRID"] = pedido_madrid
    else:
        logger.warning("   ! Pedido MADRID vacío o sin palets, se omite")

    pedido_getafe = extraer_pedido_getafe(df_madrid)
    if pedido_getafe.es_valido():
        pedidos["GETAFE"] = pedido_getafe
    else:
        logger.warning("   ! Pedido GETAFE vacío o sin palets, se omite")

    pedido_santander = extraer_pedido_santander(df_madrid)
    if pedido_santander.es_valido():
        pedidos["SANTANDER"] = pedido_santander
    else:
        logger.warning("   ! Pedido SANTANDER vacío o sin palets, se omite")

    # ========================================================================
    # RESUMEN
    # ========================================================================

    logger.info("\n" + "=" * 70)
    logger.info(f"EXTRACCIÓN COMPLETADA")
    logger.info("=" * 70)
    logger.info(f"Plataformas detectadas: {len(pedidos)}")
    for plataforma, pedido in pedidos.items():
        logger.info(
            f"  • {plataforma}: {len(pedido.productos)} productos, "
            f"{pedido.num_palets_metro} METRO, {pedido.num_palets_euro} EURO"
        )
    logger.info("=" * 70 + "\n")

    if not pedidos:
        logger.warning("ADVERTENCIA: No se detectó ningún pedido válido en el Excel")

    return pedidos


# ============================================================================
# USO STANDALONE DESDE TERMINAL
# ============================================================================

def convertir_a_productos_sistema(pedido: PedidoPlataforma):
    """
    Convierte ProductoExcel a objetos Producto del sistema.

    Args:
        pedido: Pedido de plataforma con ProductoExcel

    Returns:
        List[Producto]: Lista de productos para el asignador

    Nota:
        Requiere importar models.Producto y models.TipoCaja
    """
    from models import Producto, TipoCaja

    productos_sistema = []

    for prod_excel in pedido.productos:
        # Buscar el TipoCaja correspondiente
        tipo_caja = TipoCaja.desde_nombre(prod_excel.tipo_caja)

        if tipo_caja is None:
            logger.warning(
                f"Tipo de caja desconocido '{prod_excel.tipo_caja}' para {prod_excel.nombre}. "
                f"Usando LL 64×24 por defecto."
            )
            tipo_caja = TipoCaja.LL_6424

        # Crear producto del sistema
        producto = Producto(
            nombre=prod_excel.nombre,
            cantidad_total=prod_excel.cantidad,
            tipo_caja=tipo_caja
        )
        productos_sistema.append(producto)

    return productos_sistema


# ============================================================================
# USO STANDALONE DESDE TERMINAL
# ============================================================================

if __name__ == "__main__":
    import sys

    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )

    if len(sys.argv) < 2:
        print("=" * 70)
        print("USO: python excel_parser.py <archivo_excel>")
        print("=" * 70)
        print("\nEjemplo:")
        print("  python excel_parser.py ejemplos_csv/pedido.xls")
        print("=" * 70)
        sys.exit(1)

    archivo = Path(sys.argv[1])

    try:
        pedidos = extraer_pedidos_desde_excel(archivo)

        print("\n" + "=" * 70)
        print("RESULTADO:")
        print("=" * 70)
        for plataforma, pedido in pedidos.items():
            print(f"\n{plataforma}:")
            print(f"  Palets: {pedido.num_palets_metro} METRO + {pedido.num_palets_euro} EURO")
            print(f"  Productos ({len(pedido.productos)}):")
            for prod in pedido.productos[:5]:  # Mostrar solo 5 primeros
                print(f"    - {prod.nombre}: {prod.cantidad} cajas ({prod.tipo_caja})")
            if len(pedido.productos) > 5:
                print(f"    ... y {len(pedido.productos) - 5} más")
        print("=" * 70)

    except Exception as e:
        print(f"\nERROR: {e}")
        sys.exit(1)
