"""
limits.py - Constantes y límites del sistema de paletización

Centraliza todos los números mágicos usados en el sistema, mejorando
legibilidad y mantenibilidad del código.
"""


class AlturasPalet:
    """Límites de altura para palets (en cajas equivalentes LL 64×24)"""

    # Metro (1200×1000mm)
    METRO_NORMAL = 40.0
    METRO_MAXIMA = 45.0

    # Euro (1200×800mm)
    EURO_NORMAL = 32.0
    EURO_MAXIMA = 36.0


class LimitesSagrados:
    """
    Límites para identificar palets "sagrados" (NO se tocan en balanceo)

    Un palet sagrado puede ser:
    - Perfecto: Exactamente a altura normal (40 Metro, 32 Euro)
    - Pragmático: Entre min-max sin stock restante del producto
    """

    # Sagrados Perfectos (tolerancia para comparación float)
    TOLERANCIA_PERFECTO = 0.1

    # Sagrados Pragmáticos - Metro
    METRO_PRAGMATICO_MIN = 38.0
    METRO_PRAGMATICO_MAX = 40.0

    # Sagrados Pragmáticos - Euro
    EURO_PRAGMATICO_MIN = 30.0
    EURO_PRAGMATICO_MAX = 32.0

    # Margen para detectar sagrados (usado en balanceador)
    MARGEN_DETECCION = 2.0


class LimitesBalanceo:
    """Límites usados durante el proceso de balanceo"""

    # Altura mínima para considerar palet "casi lleno"
    CASI_LLENO_MIN = 37.0
    CASI_LLENO_MAX = 39.9

    # Umbral de altura para considerar palet bajo (no sagrado)
    PALET_BAJO_MAX = 38.0


class LimitesPuntuacion:
    """Umbrales para calificación de soluciones"""

    # Puntuación de calidad
    EXCELENTE = 20
    ACEPTABLE = 30
    MEJORABLE = 40

    # Puntuaciones máximas
    MAX_PUNTUACION = 100


class LimitesUI:
    """Límites para elementos de interfaz de usuario"""

    # Truncado de nombres de productos
    MAX_LONGITUD_NOMBRE = 40
    LONGITUD_TRUNCADO = 37
    SUFIJO_TRUNCADO = "..."

    # Dimensiones de botones (GUI)
    ALTURA_BOTON_ESTANDAR = 38

    # Padding (GUI)
    PADDING_HORIZONTAL_STANDARD = 40
    PADDING_VERTICAL_STANDARD = 30


class LimitesCapacidad:
    """Límites de capacidad relacionados con alturas"""

    # Capacidad de referencia para cálculos
    # (número de cajas equiv que caben en palet Metro a altura normal)
    CAPACIDAD_REFERENCIA_METRO = 40.0

    # Capacidad de referencia para Euro
    CAPACIDAD_REFERENCIA_EURO = 32.0


# Funciones helper para uso común
def es_altura_perfecta_metro(altura: float) -> bool:
    """Verifica si la altura es perfecta para palet Metro"""
    return abs(altura - AlturasPalet.METRO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO


def es_altura_perfecta_euro(altura: float) -> bool:
    """Verifica si la altura es perfecta para palet Euro"""
    return abs(altura - AlturasPalet.EURO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO


def es_altura_pragmatica_metro(altura: float) -> bool:
    """Verifica si la altura está en rango pragmático para Metro"""
    return LimitesSagrados.METRO_PRAGMATICO_MIN <= altura <= LimitesSagrados.METRO_PRAGMATICO_MAX


def es_altura_pragmatica_euro(altura: float) -> bool:
    """Verifica si la altura está en rango pragmático para Euro"""
    return LimitesSagrados.EURO_PRAGMATICO_MIN <= altura <= LimitesSagrados.EURO_PRAGMATICO_MAX


def obtener_calificacion_puntuacion(puntuacion: float) -> str:
    """
    Obtiene la calificación textual basada en puntuación numérica.

    Args:
        puntuacion: Puntuación numérica (menor es mejor)

    Returns:
        Calificación textual: "EXCELENTE", "ACEPTABLE" o "MEJORABLE"
    """
    if puntuacion < LimitesPuntuacion.EXCELENTE:
        return "EXCELENTE"
    elif puntuacion < LimitesPuntuacion.ACEPTABLE:
        return "ACEPTABLE"
    elif puntuacion < LimitesPuntuacion.MEJORABLE:
        return "MEJORABLE"
    else:
        return "DEFICIENTE"


def truncar_nombre_producto(nombre: str) -> str:
    """
    Trunca nombre de producto si excede longitud máxima.

    Args:
        nombre: Nombre completo del producto

    Returns:
        Nombre truncado con sufijo "..." si es necesario
    """
    if len(nombre) > LimitesUI.MAX_LONGITUD_NOMBRE:
        return nombre[:LimitesUI.LONGITUD_TRUNCADO] + LimitesUI.SUFIJO_TRUNCADO
    return nombre
