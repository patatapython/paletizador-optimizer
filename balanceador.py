"""
balanceador.py - Fase de balanceo y refinamiento (RESPETA REGLAS HUMANAS)
"""

import logging
from typing import List, Tuple, Optional, Dict
from models import Palet, TipoCaja, EstadoPaletizacion, AsignacionProducto, InfoModoOperacion
from calculador import calcular_mejora_balanceo, calcular_altura_objetivo_palet
import config
from limits import (
    AlturasPalet,
    LimitesSagrados,
    LimitesBalanceo,
    es_altura_pragmatica_metro,
    es_altura_pragmatica_euro
)

logger = logging.getLogger(__name__)


def es_sagrado_pragmatico(palet: Palet, productos_restantes: Dict[str, int]) -> bool:
    """
    Determina si un palet es sagrado pragmático.
    Un palet es sagrado pragmático si:
    - Es homogéneo
    - Tiene entre 38-40 equiv (Metro) o 30-32 equiv (Euro)
    - NO quedan más cajas de ese producto
    """
    if not palet.es_homogeneo():
        return False

    altura = palet.altura_equivalente()
    producto_nombre = palet.asignaciones[0].producto.nombre

    # Verificar que no queden más cajas
    if productos_restantes.get(producto_nombre, 0) > 0:
        return False

    # Verificar rango de altura según tipo de palet
    if palet.tipo.nombre == "METRO":
        return es_altura_pragmatica_metro(altura)
    elif palet.tipo.nombre == "EURO":
        return es_altura_pragmatica_euro(altura)

    return False


def es_movible_humano(palet: Palet, nombre_producto: str, productos_restantes: Dict[str, int] = None) -> bool:
    """
    Define qué se puede mover según las REGLAS HUMANAS REALES:
    - JAMÁS tocar palets homogéneos completos a ~40 (SAGRADOS PERFECTOS)
    - JAMÁS tocar palets sagrados pragmáticos (38-40 sin más cajas)
    - Las cajas pequeñas SÍ se pueden mover
    - Productos grandes solo si el palet es mixto
    """
    # REGLA SAGRADA PERFECTA: JAMÁS tocar palets homogéneos a altura normal (40 para Metro, 32 para Euro)
    if palet.es_homogeneo():
        altura = palet.altura_equivalente()
        if palet.tipo.nombre == "METRO" and abs(altura - AlturasPalet.METRO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO:
            return False
        if palet.tipo.nombre == "EURO" and abs(altura - AlturasPalet.EURO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO:
            return False

    # REGLA SAGRADA PRAGMÁTICA: JAMÁS tocar palets pragmáticos
    if productos_restantes and es_sagrado_pragmatico(palet, productos_restantes):
        return False

    # Buscar el producto en el palet
    asignacion = None
    for asig in palet.asignaciones:
        if asig.producto.nombre == nombre_producto:
            asignacion = asig
            break

    if not asignacion:
        return False

    # Las cajas pequeñas SÍ se pueden mover (fáciles de transportar)
    if asignacion.producto.tipo_caja.es_caja_pequena():
        return True

    # Si el palet es homogéneo y excede la altura normal, el producto es movible
    if palet.es_homogeneo():
        altura = palet.altura_equivalente()
        if palet.tipo.nombre == "METRO" and altura > (AlturasPalet.METRO_NORMAL + LimitesSagrados.TOLERANCIA_PERFECTO):
            return True
        if palet.tipo.nombre == "EURO" and altura > (AlturasPalet.EURO_NORMAL + LimitesSagrados.TOLERANCIA_PERFECTO):
            return True

    # Productos grandes solo si el palet es mixto
    return not palet.es_homogeneo()


def identificar_palets_desbalanceados(estado: EstadoPaletizacion, info_modo: InfoModoOperacion, productos_restantes: Dict[str, int]) -> Tuple[List[Palet], List[Palet]]:
    """
    Identifica palets que están por debajo o por encima del objetivo.
    SOLO considera palets que tienen productos movibles.
    CRITICO: Usa altura objetivo ESPECIFICA de cada palet (EURO: ~30, METRO: ~38-40)
    """
    tolerancia = config.TOLERANCIA_DESVIACION

    palets_bajos = []
    palets_altos = []

    for palet in estado.palets:
        altura = palet.altura_equivalente()

        # CRITICO: Usar altura objetivo ESPECIFICA del palet
        altura_objetivo_palet = calcular_altura_objetivo_palet(palet, info_modo)

        # Verificar si tiene productos movibles
        tiene_movibles = any(es_movible_humano(palet, asig.producto.nombre, productos_restantes)
                           for asig in palet.asignaciones)

        if altura < altura_objetivo_palet - tolerancia and altura < LimitesBalanceo.PALET_BAJO_MAX:
            palets_bajos.append(palet)
        elif altura > altura_objetivo_palet + tolerancia and tiene_movibles:
            palets_altos.append(palet)

    return palets_bajos, palets_altos


def encontrar_mejor_transferencia(palet_origen: Palet,
                                 palet_destino: Palet,
                                 info_modo: InfoModoOperacion,
                                 productos_restantes: Dict[str, int]) -> Optional[Tuple[AsignacionProducto, int]]:
    """
    Encuentra la mejor asignación para transferir del origen al destino.
    RESPETA las reglas humanas: solo mueve productos movibles.
    CRITICO: Usa alturas objetivo ESPECIFICAS de cada palet (EURO: ~30, METRO: ~38-40)
    """
    # Calcular alturas objetivo ESPECIFICAS para cada palet
    altura_obj_origen = calcular_altura_objetivo_palet(palet_origen, info_modo)
    altura_obj_destino = calcular_altura_objetivo_palet(palet_destino, info_modo)
    # Priorizar cajas pequeñas (más fáciles de mover)
    tipos_preferidos = [TipoCaja.LL_4310, TipoCaja.LL_4314, TipoCaja.LL_6416, TipoCaja.LL_6424]

    for tipo_caja in tipos_preferidos:
        asignaciones_tipo = [asig for asig in palet_origen.asignaciones
                            if asig.producto.tipo_caja == tipo_caja
                            and es_movible_humano(palet_origen, asig.producto.nombre, productos_restantes)]

        for asignacion in asignaciones_tipo:
            # Calcular cuántas cajas se pueden transferir SIN EXCEDER altura normal
            altura_destino = palet_destino.altura_equivalente()
            espacio_hasta_normal = max(0, palet_destino.tipo.altura_normal - altura_destino)

            # CRÍTICO: Solo transferir si NO excede altura normal (40)
            if espacio_hasta_normal <= 0:
                continue

            cantidad_max = int(espacio_hasta_normal * asignacion.producto.tipo_caja.factor_conversion)
            cantidad_max = min(cantidad_max, asignacion.cantidad)

            if cantidad_max == 0:
                continue

            # Calcular mejora potencial
            altura_origen_antes = palet_origen.altura_equivalente()
            altura_destino_antes = palet_destino.altura_equivalente()

            cajas_equiv = cantidad_max / asignacion.producto.tipo_caja.factor_conversion
            altura_origen_despues = altura_origen_antes - cajas_equiv
            altura_destino_despues = altura_destino_antes + cajas_equiv

            mejora = calcular_mejora_balanceo(
                altura_origen_antes,
                altura_destino_antes,
                altura_origen_despues,
                altura_destino_despues,
                altura_obj_origen,
                altura_obj_destino
            )

            # --- INICIO DE LA MODIFICACIÓN ---
            # Ajustar la 'mejora' según la preferencia de MICROONDAS en EUROS
            if config.PREFERIR_MICROONDAS_EN_EURO and asignacion.producto.nombre == config.PRODUCTO_MICROONDAS_NOMBRE:
                # Si movemos microondas HACIA un Euro, aumentamos la mejora (es una buena acción)
                if palet_destino.tipo.nombre == "EURO":
                    mejora += 5.0 # Un bonus fijo para incentivar el movimiento

                # Si movemos microondas DESDE un Euro, reducimos la mejora (es una mala acción)
                if palet_origen.tipo.nombre == "EURO":
                    mejora -= 5.0 # Una penalización fija para desincentivar el movimiento
            # --- FIN DE LA MODIFICACIÓN ---

            # Solo considerar si mejora significativamente
            if mejora >= config.UMBRAL_MEJORA_MINIMA:
                return asignacion, cantidad_max

    return None


def transferir_cajas(palet_origen: Palet,
                    palet_destino: Palet,
                    asignacion: AsignacionProducto,
                    cantidad: int) -> bool:
    """
    Transfiere cajas de un palet a otro.
    """
    if cantidad <= 0 or cantidad > asignacion.cantidad:
        return False

    # Reducir del origen
    asignacion.cantidad -= cantidad

    # Si la asignación queda en 0, eliminarla
    if asignacion.cantidad == 0:
        palet_origen.asignaciones.remove(asignacion)

    # Agregar al destino
    palet_destino.agregar(asignacion.producto, cantidad)

    return True


def balancear_palets(estado: EstadoPaletizacion, info_modo: InfoModoOperacion, productos_restantes: Dict[str, int]) -> EstadoPaletizacion:
    """
    Fase de balanceo: Redistribuye cajas para mejorar homogeneidad.
    RESPETA COMPLETAMENTE las reglas humanas:
    - JAMÁS toca palets homogéneos a 40 (SAGRADOS PERFECTOS)
    - JAMÁS toca palets sagrados pragmáticos (38-40 sin más cajas)
    - Solo mueve cajas pequeñas o productos en palets mixtos
    - NUNCA excede altura normal (40) al transferir
    """
    logger.info("Iniciando fase de balanceo")
    print("\n" + "="*70)
    print(">> FASE 3: BALANCEO Y REFINAMIENTO")
    print("="*70)

    desviacion_inicial = estado.desviacion_estandar()

    logger.debug(f"Altura objetivo METRO: {info_modo.altura_objetivo_mixtos:.2f}, Desviación inicial: {desviacion_inicial:.2f}")

    print(f">> Altura objetivo METRO: {info_modo.altura_objetivo_mixtos:.2f} cajas equiv.")
    print(f">> Altura objetivo EURO: {info_modo.altura_objetivo_mixtos * AlturasPalet.EURO_NORMAL / AlturasPalet.METRO_NORMAL:.2f} cajas equiv.")
    print(f">> Desviacion inicial: {desviacion_inicial:.2f}")

    # DECISIÓN CRÍTICA: Solo balancear si la desviación es MUY alta
    if desviacion_inicial < config.UMBRAL_DESVIACION_BALANCEO:  # Usar constante configurable
        logger.info(f"Desviación aceptable ({desviacion_inicial:.2f} < {config.UMBRAL_DESVIACION_BALANCEO}), no se requiere balanceo")
        print(f"OK Desviacion aceptable (<{config.UMBRAL_DESVIACION_BALANCEO}), NO se requiere balanceo")
        print(f">> Se respetan las decisiones de asignacion inicial")
        return estado

    logger.warning(f"Desviación alta ({desviacion_inicial:.2f} > {config.UMBRAL_DESVIACION_BALANCEO}), iniciando balanceo conservador")
    print(f"ADVERTENCIA: Desviacion alta (>{config.UMBRAL_DESVIACION_BALANCEO}), intentando balanceo conservador...")

    # Mostrar productos sagrados
    productos_sagrados = set()
    for palet in estado.palets:
        altura = palet.altura_equivalente()
        if palet.es_homogeneo() and abs(altura - AlturasPalet.METRO_NORMAL) < LimitesSagrados.MARGEN_DETECCION:
            for asig in palet.asignaciones:
                productos_sagrados.add(asig.producto.nombre)

    # Mostrar sagrados pragmáticos
    productos_pragmaticos = set()
    for palet in estado.palets:
        if es_sagrado_pragmatico(palet, productos_restantes):
            for asig in palet.asignaciones:
                productos_pragmaticos.add(asig.producto.nombre)

    if productos_sagrados:
        print(f"[BLOQUEADO] Productos SAGRADOS PERFECTOS (palets homogeneos a {AlturasPalet.METRO_NORMAL:.0f}, NO se tocan):")
        for nombre in sorted(productos_sagrados):
            print(f"   - {nombre}")

    if productos_pragmaticos:
        print(f"[BLOQUEADO] Productos SAGRADOS PRAGMATICOS ({LimitesSagrados.METRO_PRAGMATICO_MIN:.0f}-{LimitesSagrados.METRO_PRAGMATICO_MAX:.0f} equiv sin mas cajas, NO se tocan):")
        for nombre in sorted(productos_pragmaticos):
            print(f"   - {nombre}")

    # Identificar palets desbalanceados (solo los que tienen productos movibles)
    palets_bajos, palets_altos = identificar_palets_desbalanceados(estado, info_modo, productos_restantes)

    print(f"\n>> Analisis:")
    print(f"   - Palets por debajo objetivo: {len(palets_bajos)}")
    print(f"   - Palets por encima objetivo (con productos movibles): {len(palets_altos)}")

    if not palets_bajos or not palets_altos:
        print(f"OK No hay palets desbalanceados con productos movibles")
        return estado

    # Intentar transferencias
    print(f"\n>> Intentando transferencias conservadoras...")
    transferencias_realizadas = 0
    intentos = 0
    max_intentos = config.MAX_INTENTOS_TRANSFERENCIA

    while intentos < max_intentos and palets_bajos and palets_altos:
        intentos += 1

        # Tomar el palet más bajo y el más alto
        palet_bajo = min(palets_bajos, key=lambda p: p.altura_equivalente())
        palet_alto = max(palets_altos, key=lambda p: p.altura_equivalente())

        # Buscar mejor transferencia (respetando reglas humanas)
        resultado = encontrar_mejor_transferencia(palet_alto, palet_bajo, info_modo, productos_restantes)

        if resultado is None:
            # No hay transferencias viables entre estos dos
            if len(palets_altos) > 1:
                palets_altos.remove(palet_alto)
            elif len(palets_bajos) > 1:
                palets_bajos.remove(palet_bajo)
            else:
                break
            continue

        asignacion, cantidad = resultado

        # Realizar transferencia
        if transferir_cajas(palet_alto, palet_bajo, asignacion, cantidad):
            transferencias_realizadas += 1
            nueva_altura_destino = palet_bajo.altura_equivalente()
            logger.debug(f"Transferencia #{transferencias_realizadas}: {cantidad} cajas de '{asignacion.producto.nombre}' (Palet {palet_alto.id} -> {palet_bajo.id})")
            print(f"   OK Transferencia #{transferencias_realizadas}:")
            print(f"      {cantidad} cajas de '{asignacion.producto.nombre}'")
            print(f"      Palet {palet_alto.id} -> Palet {palet_bajo.id}")
            print(f"      Altura destino: {nueva_altura_destino:.2f} (limite: {AlturasPalet.METRO_NORMAL:.0f})")

        # Actualizar listas de palets desbalanceados
        palets_bajos, palets_altos = identificar_palets_desbalanceados(estado, info_modo, productos_restantes)

    desviacion_final = estado.desviacion_estandar()
    mejora = desviacion_inicial - desviacion_final

    logger.info(f"Balanceo completado: {transferencias_realizadas} transferencias, mejora: {mejora:.2f}")

    print(f"\n>> RESULTADO DEL BALANCEO:")
    print(f"   - Transferencias realizadas: {transferencias_realizadas}")
    print(f"   - Desviacion inicial: {desviacion_inicial:.2f}")
    print(f"   - Desviacion final: {desviacion_final:.2f}")

    if mejora > 0:
        print(f"   OK Mejora: {mejora:.2f}")
    else:
        print(f"   >> Sin mejora significativa")

    return estado


def ajustar_alturas_maximas(estado: EstadoPaletizacion, info_modo: InfoModoOperacion, productos_restantes: Dict[str, int]) -> EstadoPaletizacion:
    """
    Intenta reducir palets que están en altura máxima.
    RESPETA las reglas humanas: solo mueve productos movibles.
    """
    print("\n" + "-"*70)
    print(">> Ajuste de alturas maximas...")

    palets_maximos = [p for p in estado.palets if p.en_altura_maxima()]

    if not palets_maximos:
        print("   OK No hay palets en altura maxima")
        return estado

    print(f"   ADVERTENCIA: {len(palets_maximos)} palets en altura maxima")

    # Verificar cuáles tienen productos movibles
    for palet in palets_maximos:
        # Verificar si el palet en sí es considerado "sagrado" por la regla humana
        altura = palet.altura_equivalente()
        es_palet_sagrado = palet.es_homogeneo() and abs(altura - AlturasPalet.METRO_NORMAL) < LimitesSagrados.MARGEN_DETECCION
        es_palet_pragmatico = es_sagrado_pragmatico(palet, productos_restantes)

        if es_palet_sagrado:
            print(f"   [BLOQUEADO] Palet {palet.id}: Es un palet SAGRADO PERFECTO (homogeneo a ~{AlturasPalet.METRO_NORMAL:.0f}, no se ajusta)")
        elif es_palet_pragmatico:
            print(f"   [BLOQUEADO] Palet {palet.id}: Es un palet SAGRADO PRAGMATICO ({LimitesSagrados.METRO_PRAGMATICO_MIN:.0f}-{LimitesSagrados.METRO_PRAGMATICO_MAX:.0f} sin mas cajas, no se ajusta)")
        else:
            tiene_movibles = any(es_movible_humano(palet, asig.producto.nombre, productos_restantes)
                               for asig in palet.asignaciones)

            if not tiene_movibles:
                print(f"   [BLOQUEADO] Palet {palet.id}: No tiene productos movibles (todos son sagrados o no movibles)")
            else:
                print(f"   >> Palet {palet.id}: Tiene productos movibles")

    # Identificar palets con capacidad (que no excedan 40 al recibir)
    palets_con_capacidad = [p for p in estado.palets
                           if not p.en_altura_maxima()
                           and p.altura_equivalente() < p.tipo.altura_normal]

    if not palets_con_capacidad:
        print(f"   ADVERTENCIA: No hay palets con capacidad disponible (todos en {AlturasPalet.METRO_NORMAL:.0f} o mas)")
        return estado

    print(f"   >> Intentando redistribuir...")

    transferencias = 0

    for palet_max in palets_maximos:
        # Buscar cajas pequeñas movibles para mover
        asignaciones_movibles = [
            asig for asig in palet_max.asignaciones
            if es_movible_humano(palet_max, asig.producto.nombre, productos_restantes)
        ]

        if not asignaciones_movibles:
            print(f"   [BLOQUEADO] Palet {palet_max.id}: No hay productos movibles")
            continue

        for asignacion in asignaciones_movibles:
            for palet_dest in palets_con_capacidad:

                # --- INICIO DE LA MODIFICACIÓN ---
                # Si el destino es un palet sagrado perfecto, saltarlo
                if palet_dest.es_homogeneo() and abs(palet_dest.altura_equivalente() - palet_dest.tipo.altura_normal) < 0.1:
                    continue

                # Si el destino es un palet sagrado pragmático, saltarlo
                if es_sagrado_pragmatico(palet_dest, productos_restantes):
                    continue
                # --- FIN DE LA MODIFICACIÓN ---

                # El resto del código del bucle sigue igual...
                espacio = max(0, palet_dest.tipo.altura_normal - palet_dest.altura_equivalente())

                if espacio <= 0:
                    continue

                cantidad_max = int(espacio * asignacion.producto.tipo_caja.factor_conversion)
                cantidad_max = min(cantidad_max, asignacion.cantidad)

                if cantidad_max > 0:
                    if transferir_cajas(palet_max, palet_dest, asignacion, cantidad_max):
                        transferencias += 1
                        nueva_altura_dest = palet_dest.altura_equivalente()
                        nueva_altura_orig = palet_max.altura_equivalente()
                        print(f"   OK Movidas {cantidad_max} cajas de '{asignacion.producto.nombre}'")
                        print(f"      Palet {palet_max.id} ({nueva_altura_orig:.2f}) -> Palet {palet_dest.id} ({nueva_altura_dest:.2f})")

                        # Si el palet ya no está en máxima, pasar al siguiente
                        if not palet_max.en_altura_maxima():
                            break

            if not palet_max.en_altura_maxima():
                break

    palets_maximos_final = sum(1 for p in estado.palets if p.en_altura_maxima())

    if transferencias > 0:
        print(f"\n   OK {transferencias} transferencias realizadas")
        print(f"   >> Palets en altura maxima: {len(palets_maximos)} -> {palets_maximos_final}")
    else:
        print(f"   ADVERTENCIA: No se pudo reducir altura maxima (productos sagrados o sin espacio)")

    return estado