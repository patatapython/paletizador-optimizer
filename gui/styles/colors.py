"""
Paleta de colores de la aplicación

Este módulo centraliza todos los colores utilizados en la interfaz gráfica
para garantizar consistencia visual y facilitar el mantenimiento.
"""

from typing import Tuple

# ==================== Colores Principales ====================

PRIMARY = '#2E5090'
PRIMARY_DARK = '#1e3a70'
SECONDARY = '#8B7355'
ACCENT = '#4A90E2'

# ==================== Colores de Estado ====================

SUCCESS = '#2D7D3E'
WARNING = '#D97706'
DANGER = '#B91C1C'

# ==================== Colores de Fondo ====================

BG_LIGHT = '#FFFFFF'
BG_CARD = '#F8FAFC'
BG_SECONDARY = '#F1F5F9'

# ==================== Colores de Texto ====================

TEXT_PRIMARY = '#1E293B'
TEXT_SECONDARY = '#64748B'

# ==================== Colores de Bordes ====================

BORDER = '#E2E8F0'

# ==================== Colores de Hover ====================

HOVER_SUCCESS = '#1e5c2e'
HOVER_ACCENT = '#3a7bc8'
HOVER_DANGER = '#991b1b'

# ==================== Colores de Modos ====================

MODO_HOLGADO_BG = '#d1fae5'      # Verde claro
MODO_REMONTADO_BG = '#fef3c7'    # Amarillo claro
MODO_IMPOSIBLE_BG = '#fee2e2'    # Rojo claro

# ==================== Diccionario de Colores (Compatibilidad) ====================

COLORS = {
    'primary': PRIMARY,
    'primary_dark': PRIMARY_DARK,
    'secondary': SECONDARY,
    'accent': ACCENT,
    'success': SUCCESS,
    'warning': WARNING,
    'danger': DANGER,
    'bg_light': BG_LIGHT,
    'bg_card': BG_CARD,
    'bg_secondary': BG_SECONDARY,
    'text_primary': TEXT_PRIMARY,
    'text_secondary': TEXT_SECONDARY,
    'border': BORDER
}

# ==================== Funciones Helper ====================

def get_color_modo(modo: str) -> Tuple[str, str, str]:
    """
    Retorna los colores apropiados para un modo de operación.

    Args:
        modo: El modo de operación ("HOLGADO", "REMONTADO", "IMPOSIBLE")

    Returns:
        Tupla con (color, emoji, bg_color)
    """
    if modo == "HOLGADO":
        return SUCCESS, "✅", MODO_HOLGADO_BG
    elif modo == "REMONTADO":
        return WARNING, "⚠️", MODO_REMONTADO_BG
    else:  # IMPOSIBLE
        return DANGER, "❌", MODO_IMPOSIBLE_BG


def get_hover_color(base_color: str) -> str:
    """
    Retorna el color de hover apropiado para un color base.

    Args:
        base_color: Color base (debe ser uno de los colores definidos)

    Returns:
        Color de hover correspondiente
    """
    hover_map = {
        SUCCESS: HOVER_SUCCESS,
        ACCENT: HOVER_ACCENT,
        DANGER: HOVER_DANGER,
        PRIMARY: PRIMARY_DARK
    }
    return hover_map.get(base_color, base_color)
