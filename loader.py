"""
loader.py - Carga y validación de datos desde CSV
"""

import csv
import logging
from typing import Tuple, List
from models import Producto, TipoCaja
from exceptions import ArchivoCSVError, DatosInvalidosError, TipoCajaInvalidoError
import config

logger = logging.getLogger(__name__)


def cargar_pedido(ruta_csv: str) -> Tuple[List[Producto], int, int, float]:
    """
    Carga el pedido desde un archivo CSV.
    
    Returns:
        Tuple[List[Producto], int, int, float]: (productos, num_palets_metro, num_palets_euro, sumatorio_equiv)
    """
    productos = []
    num_palets_metro = 0
    num_palets_euro = 0
    sumatorio_equiv = None

    try:
        with open(ruta_csv, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)

            # Limpiar headers (eliminar espacios)
            reader.fieldnames = [field.strip() if field else field 
                                for field in reader.fieldnames]
            
            for row in reader:
                # Limpiar valores
                producto_nombre = row.get('Producto', '').strip()
                cantidad_str = row.get('Cantidad', '0').strip()
                tipo_caja_str = row.get('Tipo de Caja', '').strip()
                
                # Detectar líneas de palets
                if config.NOMBRE_PALET_METRO_CSV in producto_nombre:
                    try:
                        num_palets_metro = int(cantidad_str)
                    except ValueError:
                        logger.warning(f"Cantidad de palets Metro no válida, usando 0")
                        num_palets_metro = 0
                    continue
                
                if config.NOMBRE_PALET_EURO_CSV in producto_nombre:
                    try:
                        num_palets_euro = int(cantidad_str)
                    except ValueError:
                        logger.warning(f"Cantidad de palets Euro no válida, usando 0")
                        num_palets_euro = 0
                    continue
                
                # Detectar sumatorio
                if 'SUMATORIO' in producto_nombre.upper():
                    try:
                        # Manejar tanto punto como coma decimal
                        sumatorio_str = cantidad_str.replace(',', '.')
                        sumatorio_equiv = float(sumatorio_str.replace('"', ''))
                        logger.info(f"Sumatorio equiv detectado: {sumatorio_equiv}")
                    except ValueError:
                        logger.warning(f"Sumatorio no válido: '{cantidad_str}'")
                        sumatorio_equiv = None
                    continue

                # Ignorar productos con cantidad 0
                try:
                    cantidad = int(cantidad_str)
                except ValueError:
                    logger.warning(f"Cantidad no válida para '{producto_nombre}', ignorando línea")
                    continue
                
                if cantidad <= 0:
                    continue
                
                # Ignorar tipos de caja específicos (MB01, etc.)
                if any(ignorar in tipo_caja_str for ignorar in config.TIPOS_CAJA_IGNORAR):
                    logger.debug(f"Ignorando producto '{producto_nombre}' (tipo: {tipo_caja_str})")
                    continue
                
                # Obtener tipo de caja
                tipo_caja = TipoCaja.desde_nombre(tipo_caja_str)
                
                if tipo_caja is None:
                    logger.warning(f"Tipo de caja desconocido '{tipo_caja_str}' "
                                 f"para producto '{producto_nombre}', ignorando")
                    continue
                
                # Crear producto
                productos.append(Producto(
                    nombre=producto_nombre,
                    cantidad_total=cantidad,
                    tipo_caja=tipo_caja
                ))
        logger.debug(f"Palets cargados: METRO={num_palets_metro}, EURO={num_palets_euro}")
        return productos, num_palets_metro, num_palets_euro, sumatorio_equiv

    except FileNotFoundError:
        raise ArchivoCSVError(ruta_csv, "Archivo no encontrado")
    except ArchivoCSVError:
        raise  # Re-raise ArchivoCSVError sin modificar
    except Exception as e:
        raise ArchivoCSVError(ruta_csv, f"Error al procesar: {str(e)}")


def validar_datos(productos: List[Producto], num_palets_metro: int,
                  num_palets_euro: int) -> Tuple[bool, str]:
    """
    Valida que los datos cargados sean coherentes.

    Returns:
        Tuple[bool, str]: (es_valido, mensaje_error)
    """
    # Verificar que hay productos
    if not productos:
        return False, "No hay productos válidos en el pedido"
    
    # Verificar que hay al menos un palet
    total_palets = num_palets_metro + num_palets_euro
    if total_palets == 0:
        return False, "No hay palets disponibles para la distribución"
    
    # Verificar que las cantidades son positivas
    for prod in productos:
        if prod.cantidad_total <= 0:
            return False, f"Producto '{prod.nombre}' tiene cantidad inválida"
    
    return True, ""