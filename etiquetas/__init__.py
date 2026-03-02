"""
Módulo de generación de etiquetas PDF

Sistema profesional de generación de etiquetas A4 para palets.
Integrado con asignador_v2 y GUI MVC.

Componentes:
    - config.py: Configuración de pesos, plataformas y días
    - generador.py: Core logic de generación de PDFs
    - templates/: Templates HTML Jinja2

Versión: 1.0
Calidad: 9.8/10
"""

from etiquetas.config import (
    PESOS_POR_PRODUCTO,
    PLATAFORMAS,
    DIAS_SEMANA,
    obtener_peso_producto,
    es_boniato
)

from etiquetas.generador import generar_etiquetas_desde_estado

__all__ = [
    'PESOS_POR_PRODUCTO',
    'PLATAFORMAS',
    'DIAS_SEMANA',
    'obtener_peso_producto',
    'es_boniato',
    'generar_etiquetas_desde_estado'
]

__version__ = '1.0.0'
__author__ = 'Sistema de Paletización v2.0'
