"""
config.py - Configuración del sistema de paletización
"""

# ============================================================================
# PARÁMETROS DE PALETIZACIÓN
# ============================================================================

# Alturas objetivo (en cajas equivalentes 6424)
# (Definidas en models.py)

# ============================================================================
# TOLERANCIAS Y UMBRALES
# ============================================================================

# Tolerancia de desviación aceptable (±N cajas equivalentes)
TOLERANCIA_DESVIACION = 3.0

# Desviación estándar máxima aceptable
MAX_DESVIACION_STD = 2.5

# Umbral mínimo de cajas equivalentes para intentar formar un palet homogéneo
UMBRAL_HOMOGENEO_EQUIV = 35.0

# Umbral mínimo de cajas equivalentes para aceptar un palet homogéneo
UMBRAL_MINIMO_HOMOGENEO = 30.0

# Umbral de desviación para no balancear
UMBRAL_DESVIACION_BALANCEO = 3.0

# Margen para considerar un palet como sagrado pragmático (38-40)
MARGEN_SAGRADO_PRAGMATICO = 2.0

# Umbral para particiones ridiculas (particiones con menos de N cajas son malas)
UMBRAL_PARTICION_RIDICULA = 5

# ============================================================================
# PREFERENCIAS Y PENALIZACIONES
# ============================================================================

# Preferir asignar cajas pequeñas a europalets
PREFERIR_CAJAS_PEQUENAS_EN_EURO = True

# --- INICIO DE LA MODIFICACIÓN ---
# Preferir asignar el producto "MICROONDAS 6 BOLSAS" a europalets
PREFERIR_MICROONDAS_EN_EURO = True

# Nombre exacto del producto a priorizar (debe coincidir con el CSV)
PRODUCTO_MICROONDAS_NOMBRE = "MICROONDAS 6 BOLSAS"

# Factor de bonus a aplicar en el score (menor es mejor)
BONUS_MICROONDAS_EURO = 0.8  # Un 20% de mejora en el score
# --- FIN DE LA MODIFICACIÓN ---

# Penalización en función objetivo por usar altura máxima
PENALIZACION_ALTURA_MAXIMA = 10.0

# Penalización por partir un ítem
PENALIZACION_PARTICION = 5.0

# ============================================================================
# PARÁMETROS DE OPTIMIZACIÓN
# ============================================================================

# Máximo número de iteraciones en búsqueda local
MAX_ITERACIONES_BUSQUEDA_LOCAL = 100

# Timeout en segundos para el algoritmo
TIMEOUT_SEGUNDOS = 30

# ============================================================================
# PARÁMETROS DE BALANCEO
# ============================================================================

# Número máximo de intentos de transferencia en fase de balanceo
MAX_INTENTOS_TRANSFERENCIA = 50

# Umbral mínimo de mejora para aceptar una transferencia (en cajas eq.)
UMBRAL_MEJORA_MINIMA = 0.5

# ============================================================================
# CONFIGURACIÓN DE SALIDA
# ============================================================================

# Nivel de detalle en output (1: básico, 2: detallado, 3: debug)
NIVEL_DETALLE_OUTPUT = 2

# Mostrar advertencias de altura máxima
MOSTRAR_ADVERTENCIAS = True

# ============================================================================
# NOMBRES DE PALETS EN CSV
# ============================================================================

NOMBRE_PALET_METRO_CSV = "PALETS CHEP METRO"
NOMBRE_PALET_EURO_CSV = "PALETS CHEP EURO"

# ============================================================================
# TIPOS DE CAJA A IGNORAR
# ============================================================================

TIPOS_CAJA_IGNORAR = ["MB01"]  # Minibox con sistema propio