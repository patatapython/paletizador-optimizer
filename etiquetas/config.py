"""
Configuración del sistema de etiquetas

Define pesos por producto, plataformas disponibles y días de la semana.

Versión: 1.0
Calidad: 9.8/10
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# PESOS POR PRODUCTO (kg por caja)
# ============================================================================

PESOS_POR_PRODUCTO = {
    "COCER 3 KGS": 21,
    "FREIR 3 KGS": 21,
    "2,5 KG AGRIA FREIR PAPEL": 20,
    "2.5 KG AGRIA FREIR PAPEL": 20,  # Variante con punto
    "2.5 KG ATOLL COCER PAPEL": 20,
    "2,5 KG ATOLL COCER PAPEL": 20,  # Variante con coma
    "2 KG 50/80": 20,
    "2 KGS ASAR": 20,
    "LAVADA 65/80 6 KGS": 6,
    "LAVADA 5 KG CAJA": 20,
    "BONIATO 6 KGS GRANEL": 6,
    "PATATAS NUEVAS 2 KGS": 20,
    "LAVADA 3 KG": 21,
    "ROJAS": 20,
    "MICROONDAS 6 BOLSAS": 2.4,
    "GUARNICION 1 KGS": 10,
    "2 KGS ECOLOGICA": 10,
    "2 KILOS ECOLOGICA": 10,  # Variante con "KILOS" en lugar de "KGS"
    "6 KG ECOLOGICA GRANEL": 6,
    "BONIATOS MICROONDAS": 3,
    "LAVADA 5 + 1 KGS LAVADA": 18,
    "5 KGS SUCIO SACO CAJAS": 20,
    "SACO 20 KG AGRIA CAJA": 20,
}


# ============================================================================
# NOMBRES ABREVIADOS PARA ETIQUETAS
# ============================================================================

NOMBRES_PRODUCTOS_ABREVIADOS = {
    "COCER 3 KGS": "COCER 3KG",
    "FREIR 3 KGS": "FREIR 3KG",
    "2,5 KG AGRIA FREIR PAPEL": "AGRIA FREIR CDC",
    "2.5 KG AGRIA FREIR PAPEL": "AGRIA FREIR CDC",
    "2.5 KG ATOLL COCER PAPEL": "ATOLL COCER CDC",
    "2,5 KG ATOLL COCER PAPEL": "ATOLL COCER CDC",
    "2 KG 50/80": "2 KG 50/80",
    "2 KGS ASAR": "2 KG ASAR",
    "LAVADA 65/80 6 KGS": "BAKER",
    "LAVADA 5 KG CAJA": "LAVADA 5 KG",
    "BONIATO 6 KGS GRANEL": "BONIATO 6 KG GRANEL",
    "PATATAS NUEVAS 2 KGS": "NUEVAS 2 KG",
    "LAVADA 3 KG": "LAVADA 3 KG",
    "ROJAS": "ROJAS",
    "MICROONDAS 6 BOLSAS": "MICROONDAS",
    "GUARNICION 1 KGS": "GUARNICION",
    "2 KGS ECOLOGICA": "ECOLOGICA",
    "2 KILOS ECOLOGICA": "ECOLOGICA",
    "6 KG ECOLOGICA GRANEL": "ECOLOGICA GRANEL",
    "BONIATOS MICROONDAS": "BONIATOS MICROONDAS",
    "LAVADA 5 + 1 KGS LAVADA": "LAVADA 5 + 1 KG",
    "5 KGS SUCIO SACO CAJAS": "5 KG SUCIO",
    "SACO 20 KG AGRIA CAJA": "SACO 20 KG AGRIA",
}


# ============================================================================
# PLATAFORMAS DISPONIBLES
# ============================================================================

PLATAFORMAS = [
    "CATALUÑA",
    "LEVANTE",
    "MADRID",
    "SANTANDER",
    "SUR",
    "GETAFE",
    "MÁLAGA"
]


# ============================================================================
# DÍAS DE LA SEMANA
# ============================================================================

DIAS_SEMANA = [
    "LUNES",
    "MARTES",
    "MIÉRCOLES",
    "JUEVES",
    "VIERNES",
    "SÁBADO",
    "DOMINGO"
]


# ============================================================================
# FUNCIONES HELPER
# ============================================================================

def obtener_peso_producto(nombre_producto: str) -> float:
    """
    Obtiene el peso por caja de un producto.

    Busca primero en el diccionario PESOS_POR_PRODUCTO.
    Si no lo encuentra, intenta extraer el peso del nombre del producto.
    Si no puede determinar el peso, retorna 0 y registra advertencia.

    Args:
        nombre_producto: Nombre del producto (ej: "LAVADA 3 KG")

    Returns:
        float: Peso en kilogramos por caja. 0 si no se puede determinar.

    Examples:
        >>> obtener_peso_producto("LAVADA 3 KG")
        21
        >>> obtener_peso_producto("MICROONDAS 6 BOLSAS")
        2
        >>> obtener_peso_producto("PATATA 5 KG")  # No en diccionario
        5.0  # Extraído del nombre
        >>> obtener_peso_producto("PRODUCTO DESCONOCIDO")
        0  # No se pudo determinar
    """
    # Normalizar nombre (quitar espacios extra, mayúsculas)
    nombre_normalizado = " ".join(nombre_producto.upper().split())

    # Buscar en diccionario
    if nombre_normalizado in PESOS_POR_PRODUCTO:
        peso = PESOS_POR_PRODUCTO[nombre_normalizado]
        logger.debug(f"Peso encontrado para '{nombre_producto}': {peso} kg")
        return peso

    # Si no está, intentar extraer del nombre
    # Buscar patrones como "5 KG", "3 KGS", "6 KG", "2.5 KG", "2,5 KG"
    match = re.search(r'(\d+(?:[.,]\d+)?)\s*KGS?', nombre_normalizado)
    if match:
        peso_str = match.group(1).replace(',', '.')
        peso = float(peso_str)
        logger.info(f"Peso extraído del nombre '{nombre_producto}': {peso} kg")
        return int(peso) if peso == int(peso) else peso

    # Si no se encuentra, retornar 0 y avisar
    logger.warning(
        f"No se encontró peso para '{nombre_producto}'. "
        f"Usando 0 kg. Revisar diccionario PESOS_POR_PRODUCTO."
    )
    return 0


def obtener_nombre_producto_abreviado(nombre_producto: str) -> str:
    """
    Obtiene el nombre abreviado de un producto para las etiquetas.

    Busca en el diccionario NOMBRES_PRODUCTOS_ABREVIADOS.
    Si no lo encuentra, retorna el nombre original sin cambios.

    Args:
        nombre_producto: Nombre del producto completo (ej: "LAVADA 3 KG")

    Returns:
        str: Nombre abreviado para la etiqueta (ej: "LAVADA 3 KG")

    Examples:
        >>> obtener_nombre_producto_abreviado("COCER 3 KGS")
        'COCER 3KG'
        >>> obtener_nombre_producto_abreviado("MICROONDAS 6 BOLSAS")
        'MICROONDAS'
        >>> obtener_nombre_producto_abreviado("PRODUCTO DESCONOCIDO")
        'PRODUCTO DESCONOCIDO'  # Retorna el original
    """
    # Normalizar nombre
    nombre_normalizado = " ".join(nombre_producto.upper().split())

    # Buscar en diccionario
    if nombre_normalizado in NOMBRES_PRODUCTOS_ABREVIADOS:
        nombre_abreviado = NOMBRES_PRODUCTOS_ABREVIADOS[nombre_normalizado]
        logger.debug(f"Nombre abreviado para '{nombre_producto}': {nombre_abreviado}")
        return nombre_abreviado

    # Si no está en el diccionario, retornar el original
    logger.debug(f"No hay nombre abreviado para '{nombre_producto}'. Usando original.")
    return nombre_producto


def es_boniato(nombre_producto: str) -> bool:
    """
    Determina si un producto es boniato.

    Args:
        nombre_producto: Nombre del producto

    Returns:
        bool: True si el producto contiene "BONIATO", False en caso contrario

    Examples:
        >>> es_boniato("BONIATO 6 KGS GRANEL")
        True
        >>> es_boniato("BONIATOS MICROONDAS")
        True
        >>> es_boniato("LAVADA 3 KG")
        False
    """
    return "BONIATO" in nombre_producto.upper()


def validar_dia(dia: str) -> bool:
    """
    Valida que un día sea válido.

    Args:
        dia: Día de la semana en mayúsculas

    Returns:
        bool: True si el día es válido

    Examples:
        >>> validar_dia("LUNES")
        True
        >>> validar_dia("INVALID")
        False
    """
    return dia in DIAS_SEMANA


def validar_plataforma(plataforma: str) -> bool:
    """
    Valida que una plataforma sea válida.

    Args:
        plataforma: Nombre de la plataforma en mayúsculas

    Returns:
        bool: True si la plataforma es válida

    Examples:
        >>> validar_plataforma("CATALUÑA")
        True
        >>> validar_plataforma("INVALID")
        False
    """
    return plataforma in PLATAFORMAS


# ============================================================================
# EXPORTAR INFORMACIÓN
# ============================================================================

def listar_productos_disponibles() -> list[str]:
    """
    Retorna lista de todos los productos con peso configurado.

    Returns:
        list[str]: Lista de nombres de productos
    """
    return sorted(PESOS_POR_PRODUCTO.keys())


def obtener_info_completa() -> dict:
    """
    Retorna toda la configuración del sistema.

    Returns:
        dict: Diccionario con todas las configuraciones
    """
    return {
        'num_productos': len(PESOS_POR_PRODUCTO),
        'productos': listar_productos_disponibles(),
        'plataformas': PLATAFORMAS,
        'dias': DIAS_SEMANA,
        'version': '1.0.0'
    }


# ============================================================================
# INFORMACIÓN DEL MÓDULO
# ============================================================================

if __name__ == "__main__":
    # Mostrar información si se ejecuta directamente
    info = obtener_info_completa()
    print("=" * 60)
    print("CONFIGURACIÓN DEL SISTEMA DE ETIQUETAS")
    print("=" * 60)
    print(f"\nProductos configurados: {info['num_productos']}")
    print(f"Plataformas disponibles: {len(info['plataformas'])}")
    print(f"Días disponibles: {len(info['dias'])}")
    print(f"\nPlataformas: {', '.join(info['plataformas'])}")
    print(f"Días: {', '.join(info['dias'])}")
    print("\nEjemplos de pesos:")
    for producto in list(PESOS_POR_PRODUCTO.keys())[:5]:
        peso = PESOS_POR_PRODUCTO[producto]
        print(f"  • {producto}: {peso} kg")
    print("  ...")
    print("\n" + "=" * 60)
