"""
calculador.py - Cálculos de capacidad, conversiones y viabilidad
"""

import logging
from typing import List, Tuple
from models import Producto, TipoPalet, Palet, InfoModoOperacion
from exceptions import PedidoImposibleError
from limits import AlturasPalet
import config

logger = logging.getLogger(__name__)


def calcular_altura_objetivo_palet(palet: Palet, info_modo: InfoModoOperacion) -> float:
    """
    Calcula la altura objetivo ESPECIFICA del palet segun su tipo.

    CRITICO: EURO auxiliar debe trabajar en su rango normal (28-32),
    NO en el promedio general que es para METROs.

    Args:
        palet: Palet para el que se calcula la altura objetivo
        info_modo: Informacion del modo de operacion

    Returns:
        Altura objetivo ajustada para el tipo de palet
    """
    if palet.tipo.nombre == "EURO":
        # EURO auxiliar: ajustar proporcionalmente segun modo
        # Ejemplo: si METROs van a 37.63, EUROs van a 32*(37.63/40) = 30.1
        ratio = info_modo.altura_objetivo_mixtos / AlturasPalet.METRO_NORMAL
        return AlturasPalet.EURO_NORMAL * ratio
    else:
        # METRO: usar altura objetivo general
        return info_modo.altura_objetivo_mixtos


def calcular_capacidad_total(num_palets_metro: int, num_palets_euro: int, 
                             usar_altura_maxima: bool = False) -> float:
    """
    Calcula la capacidad total en cajas equivalentes 6424.
    
    Args:
        num_palets_metro: Número de palets Metro
        num_palets_euro: Número de palets Euro
        usar_altura_maxima: Si True, usa altura máxima, sino altura normal
    
    Returns:
        float: Capacidad total en cajas equivalentes 6424
    """
    if usar_altura_maxima:
        cap_metro = num_palets_metro * TipoPalet.METRO.altura_maxima
        cap_euro = num_palets_euro * TipoPalet.EURO.altura_maxima
    else:
        cap_metro = num_palets_metro * TipoPalet.METRO.altura_normal
        cap_euro = num_palets_euro * TipoPalet.EURO.altura_normal
    
    return cap_metro + cap_euro


def calcular_altura_objetivo(productos: List[Producto], 
                            num_palets_metro: int, 
                            num_palets_euro: int) -> float:
    """
    Calcula la altura objetivo promedio por palet.
    
    Returns:
        float: Altura objetivo en cajas equivalentes 6424
    """
    total_equiv = sum(p.cajas_equivalentes() for p in productos)
    total_palets = num_palets_metro + num_palets_euro
    
    if total_palets == 0:
        return 0
    
    return total_equiv / total_palets


def calcular_cajas_transferibles(palet_origen: Palet, 
                                palet_destino: Palet,
                                cantidad_producto: int,
                                factor_conversion: float) -> int:
    """
    Calcula cuántas cajas se pueden transferir sin exceder límites.
    
    Returns:
        int: Cantidad de cajas que se pueden transferir
    """
    # Capacidad restante del destino (preferir no exceder normal)
    cap_restante_normal = palet_destino.capacidad_restante_normal()
    cap_restante_maxima = palet_destino.capacidad_restante_maxima()
    
    # Calcular cuántas cajas caben en capacidad normal
    cajas_en_normal = int(cap_restante_normal * factor_conversion)
    
    # Si caben todas en normal, transferir todas
    if cajas_en_normal >= cantidad_producto:
        return cantidad_producto
    
    # Si no caben en normal, calcular con máxima
    cajas_en_maxima = int(cap_restante_maxima * factor_conversion)
    
    return min(cantidad_producto, cajas_en_maxima)


def calcular_mejora_balanceo(altura_origen_antes: float,
                            altura_destino_antes: float,
                            altura_origen_despues: float,
                            altura_destino_despues: float,
                            altura_objetivo_origen: float,
                            altura_objetivo_destino: float = None) -> float:
    """
    Calcula la mejora en el balanceo después de una transferencia.
    Retorna un valor positivo si mejora, negativo si empeora.

    CRITICO: Acepta alturas objetivo ESPECIFICAS para origen y destino
    (EURO usa ~30, METRO usa ~38-40)

    Args:
        altura_objetivo_destino: Si None, usa altura_objetivo_origen (compatibilidad)

    Returns:
        float: Mejora en desviación (positivo = mejor)
    """
    # Compatibilidad: si no se especifica destino, usar mismo que origen
    if altura_objetivo_destino is None:
        altura_objetivo_destino = altura_objetivo_origen

    # Desviación antes
    desv_antes = (abs(altura_origen_antes - altura_objetivo_origen) +
                  abs(altura_destino_antes - altura_objetivo_destino))

    # Desviación después
    desv_despues = (abs(altura_origen_despues - altura_objetivo_origen) +
                    abs(altura_destino_despues - altura_objetivo_destino))

    return desv_antes - desv_despues


def calcular_capacidad_producto(palet: Palet, producto: Producto, 
                               permitir_maxima: bool = True) -> int:
    """
    Calcula cuántas cajas de un producto caben en un palet.
    
    Args:
        palet: Palet donde se quiere agregar
        producto: Producto a agregar
        permitir_maxima: Si True, permite hasta altura máxima
    
    Returns:
        int: Cantidad de cajas que caben
    """
    if permitir_maxima:
        capacidad_equiv = palet.capacidad_restante_maxima()
    else:
        capacidad_equiv = palet.capacidad_restante_normal()
    
    # Convertir a cajas del producto
    cajas_caben = int(capacidad_equiv * producto.tipo_caja.factor_conversion)
    
    return max(0, cajas_caben)


def ordenar_productos_por_prioridad(productos: List[Producto]) -> List[Producto]:
    """
    Ordena productos por prioridad de asignación.
    
    Criterios:
    1. Productos con más cajas equivalentes primero (grandes primero)
    2. Productos de cajas grandes primero (más difíciles de transportar)
    
    Returns:
        List[Producto]: Lista ordenada de productos
    """
    def criterio_ordenacion(prod: Producto) -> Tuple[float, float]:
        # Tuple: (cajas_equiv negadas para orden desc, factor negado para grandes primero)
        return (-prod.cajas_equivalentes(), -prod.tipo_caja.factor_conversion)
    
    return sorted(productos, key=criterio_ordenacion)


def calcular_score_palet(palet: Palet,
                        producto: Producto,
                        altura_objetivo: float) -> float:
    """
    Calcula un score para determinar qué tan bueno es asignar un producto a un palet.
    Un score más bajo indica una mejor opción.

    Factores considerados:
    - Cercanía a la altura objetivo.
    - Penalización por exceder la altura normal.
    - Bonus por asignar cajas pequeñas a Euros.
    - Bonus por asignar MICROONDAS a Euros.
    """
    logger.debug(f"Calculando score para '{producto.nombre}' en Palet {palet.id} ({palet.tipo.nombre})")

    # Simular la adición de todo el producto para calcular la altura futura
    altura_actual = palet.altura_equivalente()
    cajas_equiv_producto = producto.cajas_equivalentes()
    altura_futura = altura_actual + cajas_equiv_producto

    # --- INICIO DE LA LÓGICA DE SCORE ---

    # 1. Score base: Desviación respecto a la altura objetivo
    score = abs(altura_futura - altura_objetivo)

    # 2. Penalización si se excede la altura normal
    if altura_futura > palet.tipo.altura_normal:
        exceso = altura_futura - palet.tipo.altura_normal
        score += exceso * config.PENALIZACION_ALTURA_MAXIMA

    # 3. Bonus si es Euro y el producto tiene cajas pequeñas (lógica que ya existía)
    if (config.PREFERIR_CAJAS_PEQUENAS_EN_EURO and
        palet.tipo.nombre == "EURO" and
        producto.tipo_caja.es_caja_pequena()):
        score *= 0.8  # Bonus del 20%

    # 4. --- NUEVA LÓGICA ---
    #    Bonus si es Euro y el producto es MICROONDAS
    if (config.PREFERIR_MICROONDAS_EN_EURO and
        palet.tipo.nombre == "EURO" and
        producto.nombre == config.PRODUCTO_MICROONDAS_NOMBRE):
        score *= config.BONUS_MICROONDAS_EURO # Aplicamos el bonus desde config.py
        logger.debug(f"  Aplicado bonus MICROONDAS en EURO: score *= {config.BONUS_MICROONDAS_EURO}")

    logger.debug(f"  Score final: {score:.2f}")
    return score

def calcular_modo_operacion(productos: List[Producto],
                           num_palets_metro: int,
                           num_palets_euro: int,
                           sumatorio_declarado: float = None) -> InfoModoOperacion:
    """
    Determina el modo de operación: HOLGADO, REMONTADO o IMPOSIBLE.

    Args:
        productos: Lista de productos
        num_palets_metro: Número de palets Metro
        num_palets_euro: Número de palets Euro
        sumatorio_declarado: Sumatorio equiv del CSV (opcional)

    Returns:
        InfoModoOperacion con información completa del modo
    """
    logger.debug(f"Calculando modo de operación: {num_palets_metro} METRO, {num_palets_euro} EURO")

    # Usar declarado si existe, si no, calcularlo (aunque el plan V2 asume que siempre existe)
    total_equiv_calculado = sum(p.cajas_equivalentes() for p in productos)
    
    # Usar SOLO el sumatorio declarado. Si no existe, se asume 0.0, lo que probablemente
    # llevará a un modo HOLGADO o IMPOSIBLE, alertando del problema.
    total_equiv = sumatorio_declarado if sumatorio_declarado is not None else 0.0

    # Capacidades
    capacidad_normal = (num_palets_metro * TipoPalet.METRO.altura_normal) + (num_palets_euro * TipoPalet.EURO.altura_normal)
    capacidad_maxima = (num_palets_metro * TipoPalet.METRO.altura_maxima) + (num_palets_euro * TipoPalet.EURO.altura_maxima)
    
    total_palets = num_palets_metro + num_palets_euro
    
    # Calcular exceso/holgura
    diferencia_normal = total_equiv - capacidad_normal
    
    # Determinar modo
    if diferencia_normal <= 0:
        modo = "HOLGADO"
        holgura = abs(diferencia_normal)
        exceso = 0
    else:
        modo = "REMONTADO"
        holgura = 0
        exceso = diferencia_normal
    
    # Altura objetivo para palets mixtos
    altura_objetivo_mixtos = total_equiv / total_palets if total_palets > 0 else 40.0
    
    # Verificar viabilidad
    if total_equiv > capacidad_maxima:
        modo = "IMPOSIBLE"
        exceso = total_equiv - capacidad_maxima
        logger.warning(f"Modo IMPOSIBLE: total_equiv ({total_equiv:.2f}) > capacidad_maxima ({capacidad_maxima:.2f})")

    logger.info(f"Modo de operación calculado: {modo} (altura objetivo mixtos: {altura_objetivo_mixtos:.2f})")

    return InfoModoOperacion(
        modo=modo,
        total_equiv=total_equiv,
        total_equiv_calculado=total_equiv_calculado,
        total_equiv_declarado=sumatorio_declarado,
        capacidad_normal=capacidad_normal,
        capacidad_maxima=capacidad_maxima,
        num_palets=total_palets,
        holgura=holgura,
        exceso=exceso,
        altura_objetivo_mixtos=altura_objetivo_mixtos,
        holgura_por_palet=holgura / total_palets if total_palets > 0 else 0,
        exceso_por_palet=exceso / total_palets if total_palets > 0 else 0
    )

def mostrar_info_modo(info: InfoModoOperacion):
    """Muestra información del modo de operación por consola"""
    print("\n" + "="*70)
    print(">> ANALISIS DEL MODO DE OPERACION")
    print("="*70)

    print(f"\n>> Datos del pedido:")
    print(f"   Total equiv (declarado): {info.total_equiv_declarado:.2f}" if info.total_equiv_declarado else "   (no declarado)")
    print(f"   Total equiv (calculado): {info.total_equiv_calculado:.2f}")
    print(f"   Total equiv (usado):     {info.total_equiv:.2f}")
    print(f"   Numero de palets:        {info.num_palets}")

    print(f"\n>> Capacidades:")
    print(f"   Capacidad normal:  {info.capacidad_normal:.2f} equiv (todos a 40/32)")
    print(f"   Capacidad maxima:  {info.capacidad_maxima:.2f} equiv (todos a 45/36)")

    print(f"\n>> MODO: {info.modo}")

    if info.es_holgado():
        print(f"   OK Sobra espacio: {info.holgura:.2f} equiv")
        print(f"   -> Holgura por palet: {info.holgura_por_palet:.2f} equiv")
        print(f"   -> Altura objetivo mixtos: {info.altura_objetivo_mixtos:.2f} equiv")
        print(f"\n   Estrategia:")
        print(f"   - Sagrados: a 40 equiv (altura normal)")
        print(f"   - Mixtos: por debajo de 40 (aprox {info.altura_objetivo_mixtos:.1f})")

    elif info.es_remontado():
        print(f"   ADVERTENCIA: Falta espacio: {info.exceso:.2f} equiv")
        print(f"   -> Exceso por palet: {info.exceso_por_palet:.2f} equiv")
        print(f"   -> Altura objetivo mixtos: {info.altura_objetivo_mixtos:.2f} equiv")
        print(f"\n   Estrategia:")
        print(f"   - Sagrados: a 40 equiv (altura normal)")
        print(f"   - Mixtos: REMONTAR a {info.altura_objetivo_mixtos:.1f} equiv")

    elif info.es_imposible():
        print(f"   ERROR IMPOSIBLE: Excede capacidad maxima en {info.exceso:.2f} equiv")
        print(f"   -> Se necesitarian {info.exceso/40:.1f} palets Metro adicionales")

    print("="*70)