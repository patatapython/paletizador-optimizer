"""
asignador_v2.py - Motor de Reglas por Prioridades (OPCION C)

ARQUITECTURA DE 6 PASADAS EXPLICITAS:
=====================================
Cada pasada tiene UN proposito claro y NO se solapa con las demas.

REGLA CRITICA: EURO ES AUXILIAR
- EURO NUNCA se usa para sagrados (Pasadas 1 y 2)
- EURO solo para microondas y cajas pequeñas (Pasada 4)
- Puede pasarse ligeramente de 40 (hasta 41) si evita romper producto

PASADA 1: Crear sagrados perfectos (~40 exacto)
    - Crea pallets homogeneos con ~40 equiv (SOLO METRO)
    - Permite hasta 41 equiv si evita romper producto
    - Marca como SAGRADO PERFECTO (NUNCA se tocan)
    - EURO NO se usa aqui (es auxiliar)

PASADA 2: Crear sagrados pragmaticos (38-40 sin mas cajas)
    - Crea pallets homogeneos con 38-40 equiv (SOLO METRO)
    - Solo si NO quedan mas cajas de ese producto
    - Marca como SAGRADO PRAGMATICO (NUNCA se tocan excepto REMONTADO extremo)
    - EURO NO se usa aqui (es auxiliar)

PASADA 3: Evitar particiones ridiculas (<5 cajas)
    - Productos con <5 cajas restantes se intentan fusionar en pallets mixtos
    - Evita crear particiones pequenas que los humanos no harian

PASADA 4: Asignacion por preferencias (microondas/pequenas en EURO)
    - MICROONDAS prefiere EURO
    - Cajas pequenas (4314, 4310) prefieren EURO
    - Usa scoring unificado

PASADA 5: Asignacion estandar forzada (100% obligatorio)
    - Asigna TODAS las cajas restantes
    - GARANTIZA 100% asignacion (Prioridad 1)
    - Puede exceder altura normal si es necesario (modo REMONTADO)

PASADA 6: Balanceo (solo si desviacion > 3.0)
    - Solo se ejecuta si desviacion estandar > 3.0
    - Respeta TODOS los sagrados (perfectos y pragmaticos)
    - NUNCA excede altura normal (40) al transferir
    - Solo mueve productos movibles

PRIORIDADES DE NEGOCIO:
=======================
1. Asignar todos los items (100%) - OBLIGATORIO
2. Maximizar sagrados perfectos (exactamente 40/32)
3. Maximizar sagrados pragmaticos (38-40 sin mas cajas)
4. Evitar particiones ridiculas (<5 cajas)
5. Microondas en EURO + pequenas en EURO
6. Cajas pequenas mas faciles de mover/apilar
"""

import logging
from typing import List, Dict, Optional, Tuple
from models import (
    Producto, Palet, TipoPalet, EstadoPaletizacion,
    InfoModoOperacion, TipoCaja
)
from calculador import calcular_modo_operacion, mostrar_info_modo, calcular_altura_objetivo_palet
import config
from limits import (
    AlturasPalet, LimitesSagrados, LimitesBalanceo,
    es_altura_pragmatica_metro, es_altura_pragmatica_euro
)

logger = logging.getLogger(__name__)


# ============================================================================
# UTILIDADES GENERALES
# ============================================================================

def crear_palets(num_metro: int, num_euro: int) -> List[Palet]:
    """Crea la lista de palets vacios"""
    palets = []

    # Crear palets Metro
    for i in range(num_metro):
        palets.append(Palet(id=i+1, tipo=TipoPalet.METRO))

    # Crear palets Euro
    for i in range(num_euro):
        palets.append(Palet(id=num_metro+i+1, tipo=TipoPalet.EURO))

    return palets


def detectar_plataforma_santander(num_metro: int, num_euro: int) -> bool:
    """
    Detecta si es plataforma Santander (solo EURO).
    Santander es la unica plataforma que usa SOLO pallets EURO.
    """
    return num_metro == 0 and num_euro > 0


def buscar_palet_vacio(palets: List[Palet], tipo_palet: str) -> Optional[Palet]:
    """
    Busca un pallet vacio del tipo especificado.

    Args:
        palets: Lista de todos los pallets
        tipo_palet: "METRO" o "EURO"

    Returns:
        Pallet vacio encontrado, o None si no hay
    """
    return next((p for p in palets
                if p.tipo.nombre == tipo_palet and not p.asignaciones), None)


def calcular_score_unificado(palet: Palet,
                             producto: Producto,
                             cantidad: int,
                             altura_objetivo: float,
                             info_modo: InfoModoOperacion) -> float:
    """
    Sistema de scoring UNIFICADO para todas las pasadas.
    Menor score = mejor asignacion.

    Factores:
    1. Base: distancia de altura objetivo (ESPECIFICA del palet)
    2. BONUS: Completar sagrado perfecto (40/32 exacto)
    3. BONUS: Crear sagrado pragmatico (38-40 sin mas cajas)
    4. PENALIZACION: Particiones ridiculas (<5 cajas)
    5. BONUS: Microondas en EURO
    6. BONUS: Cajas pequenas en EURO
    7. PENALIZACION: Exceder altura normal
    """
    score = 0.0

    # Calcular altura futura
    altura_actual = palet.altura_equivalente()
    equiv_a_agregar = cantidad / producto.tipo_caja.factor_conversion
    altura_futura = altura_actual + equiv_a_agregar

    # 1. Base: distancia de altura objetivo ESPECIFICA del palet
    # CRITICO: EURO usa 30-32, METRO usa 37-40 (segun modo)
    altura_obj_palet = calcular_altura_objetivo_palet(palet, info_modo)
    score += abs(altura_futura - altura_obj_palet)

    # 2. BONUS: Completar sagrado perfecto (Prioridad 2)
    if palet.es_homogeneo() or len(palet.asignaciones) == 0:
        # Si es METRO y llega exactamente a 40
        if palet.tipo.nombre == "METRO" and abs(altura_futura - AlturasPalet.METRO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO:
            score *= 0.1  # BONUS MUY FUERTE
        # Si es EURO y llega exactamente a 32
        elif palet.tipo.nombre == "EURO" and abs(altura_futura - AlturasPalet.EURO_NORMAL) < LimitesSagrados.TOLERANCIA_PERFECTO:
            score *= 0.1  # BONUS MUY FUERTE

    # 3. BONUS: Crear sagrado pragmatico (Prioridad 3)
    # Esto se maneja en la Pasada 2 especificamente

    # 4. PENALIZACION: Particiones ridiculas (Prioridad 4)
    if cantidad < config.UMBRAL_PARTICION_RIDICULA:  # <5 cajas
        score += 50.0  # PENALIZACION FUERTE

    # 5. BONUS: Microondas en EURO (Prioridad 5)
    if (config.PREFERIR_MICROONDAS_EN_EURO and
        producto.nombre == config.PRODUCTO_MICROONDAS_NOMBRE and
        palet.tipo.nombre == "EURO"):
        score *= 0.5  # BONUS MUY FUERTE (50% mejor)

    # 6. BONUS/PENALIZACION GRADUAL: Cajas en EURO segun tamaño (Prioridad 5)
    # EURO viene PRE-FABRICADO con cajas pequeñas - priorizar desmontaje facil
    # Orden: LL 43×10 > LL 43×14 > LL 64×16 > LL 64×24
    if palet.tipo.nombre == "EURO":
        if producto.tipo_caja.nombre_corto == "LL 43×10":
            score *= 0.5  # BONUS MUY FUERTE - más fácil desmontar
        elif producto.tipo_caja.nombre_corto == "LL 43×14":
            score *= 0.7  # BONUS FUERTE - también prefabricado
        elif producto.tipo_caja.nombre_corto == "LL 64×16":
            score *= 3.0  # PENALIZACIÓN MUY FUERTE - no prefabricado
        elif producto.tipo_caja.nombre_corto == "LL 64×24":
            score *= 4.0  # PENALIZACIÓN EXTREMA - muy poco ideal para EURO

    # 7. PENALIZACION: Exceder altura normal
    if altura_futura > palet.tipo.altura_normal:
        exceso = altura_futura - palet.tipo.altura_normal
        score += exceso * config.PENALIZACION_ALTURA_MAXIMA  # * 10.0

    return score


# ============================================================================
# PASADA 1: CREAR SAGRADOS PERFECTOS (40/32 exacto)
# ============================================================================

def pasada_1_sagrados_perfectos(productos: List[Producto],
                                palets: List[Palet],
                                productos_restantes: Dict[str, int],
                                info_modo: InfoModoOperacion,
                                es_santander: bool = False) -> None:
    """
    PASADA 1: Crear pallets homogeneos SAGRADOS PERFECTOS

    - Altura: ~40 equiv (METRO) o ~32 equiv (EURO en Santander)
    - Si es Santander (solo EURO): EURO se usa para sagrados
    - Si NO es Santander: EURO NUNCA se usa (es auxiliar)
    - Permite pasarse ligeramente de altura normal si evita romper producto
    - Un solo producto por pallet
    - Se marcan como BLOQUEADOS (NUNCA se tocan)

    Prioridad: 2 (despues de asignar 100%, antes de pragmaticos)
    """
    print("\n" + "="*70)
    print(">> PASADA 1: CREACION DE SAGRADOS PERFECTOS")
    print("="*70)

    if es_santander:
        print("   Objetivo: Crear pallets homogeneos ~32 equiv (EURO - Santander)")
        print("   EURO es PRINCIPAL en Santander")
        tipo_palet_buscar = "EURO"
        altura_normal = AlturasPalet.EURO_NORMAL  # 32
        limite_flex = 33.0  # Hasta 33 equiv si evita romper
    else:
        print("   Objetivo: Crear pallets homogeneos ~40 equiv (SOLO METRO)")
        print("   EURO es auxiliar, NO se usa para sagrados")
        tipo_palet_buscar = "METRO"
        altura_normal = AlturasPalet.METRO_NORMAL  # 40
        limite_flex = 41.0  # Hasta 41 equiv si evita romper

    print(f"   Puede pasarse ligeramente de {altura_normal} (hasta {limite_flex}) si evita romper producto")

    sagrados_creados = 0

    # Ordenar productos: CAJAS GRANDES PRIMERO (factor bajo), luego cantidad descendente
    # Factor: LL 64×24 (1.0) > LL 64×16 (1.33) > LL 43×14 (3.0) > LL 43×10 (4.0)
    # Esto asegura que LAVADA 3KG (1.0) va antes que LAVADA 65/80 (3.0)
    productos_ordenados = sorted(productos,
                                 key=lambda p: (p.tipo_caja.factor_conversion,
                                               -productos_restantes.get(p.nombre, 0)))

    for producto in productos_ordenados:
        if productos_restantes[producto.nombre] == 0:
            continue

        while True:
            cajas_restantes = productos_restantes[producto.nombre]
            if cajas_restantes == 0:
                break

            equiv_restantes = cajas_restantes / producto.tipo_caja.factor_conversion

            # Necesitamos al menos capacidad para un sagrado
            if equiv_restantes < config.UMBRAL_MINIMO_HOMOGENEO:  # 30.0
                break

            # Buscar palet del tipo correcto (METRO o EURO según plataforma)
            palet_disponible = buscar_palet_vacio(palets, tipo_palet_buscar)
            if not palet_disponible:
                break  # No hay mas pallets vacios del tipo

            # Calcular cajas para altura normal exacta
            cajas_para_normal = int(altura_normal * producto.tipo_caja.factor_conversion)

            if cajas_restantes >= cajas_para_normal:
                # Calcular equiv si ponemos TODAS las cajas restantes
                equiv_si_ponemos_todas = cajas_restantes / producto.tipo_caja.factor_conversion

                # Si poniendo todas nos pasamos poco de altura normal, ponerlas todas
                # Mejor pasarse un poco que romper el producto
                if equiv_si_ponemos_todas <= limite_flex:
                    cajas_asignar = cajas_restantes
                    equiv_real = equiv_si_ponemos_todas
                    nota = " (COMPLETO - evita romper producto)" if cajas_asignar > cajas_para_normal else " (EXACTO)"
                else:
                    cajas_asignar = cajas_para_normal
                    equiv_real = cajas_para_normal / producto.tipo_caja.factor_conversion
                    nota = " (EXACTO)"

                palet_disponible.agregar(producto, cajas_asignar, bloquear=True)
                productos_restantes[producto.nombre] -= cajas_asignar
                sagrados_creados += 1

                print(f"   [BLOQUEADO] Palet {palet_disponible.id} ({tipo_palet_buscar}): {producto.nombre}")
                print(f"        {cajas_asignar} cajas -> {equiv_real:.2f} equiv{nota}")
            else:
                break  # No hay suficientes cajas para un sagrado perfecto

    print(f"\n   OK Sagrados perfectos creados: {sagrados_creados}")
    print("="*70)


# ============================================================================
# PASADA 2: CREAR SAGRADOS PRAGMATICOS (38-40 sin mas cajas)
# ============================================================================

def pasada_2_sagrados_pragmaticos(productos: List[Producto],
                                  palets: List[Palet],
                                  productos_restantes: Dict[str, int],
                                  info_modo: InfoModoOperacion,
                                  es_santander: bool = False) -> None:
    """
    PASADA 2: Crear pallets homogeneos SAGRADOS PRAGMATICOS

    - Altura: 38-40 equiv (METRO) o 30-32 equiv (EURO en Santander)
    - Si es Santander (solo EURO): EURO se usa para sagrados
    - Si NO es Santander: EURO NUNCA se usa (es auxiliar)
    - Un solo producto por pallet
    - Solo si NO quedan mas cajas de ese producto
    - Se marcan como BLOQUEADOS (NUNCA se tocan excepto REMONTADO extremo)

    Prioridad: 3
    """
    print("\n" + "="*70)
    print(">> PASADA 2: CREACION DE SAGRADOS PRAGMATICOS")
    print("="*70)

    if es_santander:
        print("   Objetivo: Crear pallets homogeneos 30-32 equiv (EURO - Santander)")
        print("   EURO es PRINCIPAL en Santander")
        tipo_palet_buscar = "EURO"
        pragmatico_min = LimitesSagrados.EURO_PRAGMATICO_MIN  # 30
        pragmatico_max = LimitesSagrados.EURO_PRAGMATICO_MAX  # 32
    else:
        print("   Objetivo: Crear pallets homogeneos 38-40 equiv (SOLO METRO)")
        print("   EURO es auxiliar, NO se usa para sagrados")
        tipo_palet_buscar = "METRO"
        pragmatico_min = LimitesSagrados.METRO_PRAGMATICO_MIN  # 38
        pragmatico_max = LimitesSagrados.METRO_PRAGMATICO_MAX  # 40

    print("   Solo si NO quedan mas cajas del producto")

    pragmaticos_creados = 0

    # Ordenar productos: CAJAS GRANDES PRIMERO (factor bajo), luego cantidad descendente
    productos_ordenados = sorted(productos,
                                 key=lambda p: (p.tipo_caja.factor_conversion,
                                               -productos_restantes.get(p.nombre, 0)))

    for producto in productos_ordenados:
        cajas_restantes = productos_restantes[producto.nombre]
        if cajas_restantes == 0:
            continue

        equiv_restantes = cajas_restantes / producto.tipo_caja.factor_conversion

        # Verificar rango pragmatico según plataforma
        if pragmatico_min <= equiv_restantes <= pragmatico_max:
            palet_disponible = buscar_palet_vacio(palets, tipo_palet_buscar)
            if palet_disponible:
                # Crear sagrado pragmatico
                palet_disponible.agregar(producto, cajas_restantes, bloquear=True)
                productos_restantes[producto.nombre] = 0
                pragmaticos_creados += 1

                print(f"   [BLOQUEADO] Palet {palet_disponible.id} ({tipo_palet_buscar}): {producto.nombre}")
                print(f"        {cajas_restantes} cajas -> {equiv_restantes:.2f} equiv (SAGRADO PRAGMATICO)")

    print(f"\n   OK Sagrados pragmaticos creados: {pragmaticos_creados}")
    print("="*70)


# ============================================================================
# PASADA 3: EVITAR PARTICIONES RIDICULAS (<5 cajas)
# ============================================================================

def pasada_3_evitar_particiones_ridiculas(productos: List[Producto],
                                          palets: List[Palet],
                                          productos_restantes: Dict[str, int],
                                          info_modo: InfoModoOperacion) -> None:
    """
    PASADA 3: Evitar particiones ridiculas

    - Productos con <5 cajas restantes se intentan fusionar en pallets mixtos
    - Evita crear particiones pequenas que los humanos no harian
    - Ejemplo: Evitar "40 LAVADA + 3 GUARNICION", mejor dejar 3 LAVADA sueltas

    Prioridad: 4
    """
    print("\n" + "="*70)
    print(">> PASADA 3: EVITAR PARTICIONES RIDICULAS")
    print("="*70)
    print(f"   Objetivo: Fusionar productos con <{config.UMBRAL_PARTICION_RIDICULA} cajas en pallets mixtos")

    particiones_evitadas = 0

    # Buscar productos con pocas cajas
    productos_pequenos = [(p, productos_restantes[p.nombre])
                         for p in productos
                         if 0 < productos_restantes[p.nombre] < config.UMBRAL_PARTICION_RIDICULA]

    if not productos_pequenos:
        print("   >> No hay productos con particiones ridiculas")
        print("="*70)
        return

    for producto, cajas in productos_pequenos:
        equiv = cajas / producto.tipo_caja.factor_conversion
        print(f"\n   Analizando: {producto.nombre} ({cajas} cajas, {equiv:.2f} equiv)")

        # Buscar pallets mixtos o con espacio suficiente (que no excedan 40)
        mejor_palet = None
        mejor_score = float('inf')

        for palet in palets:
            # No tocar sagrados
            if palet.productos_bloqueados:
                continue

            # Verificar que no exceda altura normal
            altura_actual = palet.altura_equivalente()
            altura_futura = altura_actual + equiv

            if altura_futura > palet.tipo.altura_normal:
                continue

            # Preferir pallets mixtos o con poco contenido
            if len(palet.asignaciones) > 1:  # Mixto
                score = altura_actual  # Menor altura = mejor
            elif len(palet.asignaciones) == 1:  # Homogeneo
                score = altura_actual + 10.0  # Penalizar un poco
            else:  # Vacio
                score = 100.0  # Evitar usar vacios para particiones ridiculas

            if score < mejor_score:
                mejor_score = score
                mejor_palet = palet

        if mejor_palet:
            mejor_palet.agregar(producto, cajas, bloquear=False)
            productos_restantes[producto.nombre] = 0
            particiones_evitadas += 1

            nueva_altura = mejor_palet.altura_equivalente()
            print(f"      OK Fusionado en Palet {mejor_palet.id} ({mejor_palet.tipo.nombre})")
            print(f"         Altura: {nueva_altura:.2f} equiv")

    print(f"\n   OK Particiones evitadas: {particiones_evitadas}")
    print("="*70)


# ============================================================================
# PASADA 4: ASIGNACION POR PREFERENCIAS
# ============================================================================

def pasada_4_asignacion_preferencias(productos: List[Producto],
                                     palets: List[Palet],
                                     productos_restantes: Dict[str, int],
                                     info_modo: InfoModoOperacion) -> None:
    """
    PASADA 4: Asignacion por preferencias

    - EURO viene PRE-FABRICADO con cajas pequeñas (más fácil desmontar)
    - PRIORIDAD: Cajas pequeñas primero (LL 43×10, LL 43×14)
    - PERO: No vetar cajas grandes (pueden ir si es necesario)
    - Usa scoring gradual para decidir

    Prioridad: 5
    """
    print("\n" + "="*70)
    print(">> PASADA 4: ASIGNACION POR PREFERENCIAS")
    print("="*70)
    print("   Objetivo: Asignar SOLO cajas muy peque\u00f1as (LL 43x10) a EURO")

    asignaciones_preferentes = 0
    altura_objetivo = info_modo.altura_objetivo_mixtos

    # SOLO asignar productos de ALTA PRIORIDAD en Pasada 4
    # Filtrar: Cajas pequeñas (LL 43×10 y LL 43×14)
    # Las cajas grandes (LL 64×16, LL 64×24) irán en Pasada 5
    productos_ordenados = [
        p for p in productos
        if productos_restantes[p.nombre] > 0 and p.tipo_caja.es_caja_pequena()
    ]

    # Ordenar por cantidad descendente
    productos_ordenados = sorted(productos_ordenados,
                                key=lambda p: -productos_restantes[p.nombre])

    if not productos_ordenados:
        print("   >> No hay productos pendientes")
        print("="*70)
        return

    for producto in productos_ordenados:
        cajas_restantes = productos_restantes[producto.nombre]
        if cajas_restantes == 0:
            continue

        equiv_restantes = cajas_restantes / producto.tipo_caja.factor_conversion
        print(f"\n   Asignando: {producto.nombre} ({cajas_restantes} cajas, {equiv_restantes:.2f} equiv)")

        # Buscar pallets EURO disponibles primero
        palets_euro_disponibles = [p for p in palets
                                   if p.tipo.nombre == "EURO"
                                   and not p.productos_bloqueados
                                   and p.altura_equivalente() < p.tipo.altura_maxima]

        if palets_euro_disponibles:
            # Asignar a EURO usando scoring
            while productos_restantes[producto.nombre] > 0:
                mejor_palet = None
                mejor_score = float('inf')

                for palet in palets_euro_disponibles:
                    espacio = palet.tipo.altura_maxima - palet.altura_equivalente()
                    cajas_caben = int(espacio * producto.tipo_caja.factor_conversion)

                    if cajas_caben <= 0:
                        continue

                    cantidad_asignar = min(productos_restantes[producto.nombre], cajas_caben)
                    score = calcular_score_unificado(palet, producto, cantidad_asignar,
                                                     altura_objetivo, info_modo)

                    if score < mejor_score:
                        mejor_score = score
                        mejor_palet = palet

                if not mejor_palet:
                    break  # No hay mas espacio en EURO

                espacio = mejor_palet.tipo.altura_maxima - mejor_palet.altura_equivalente()
                cajas_caben = int(espacio * producto.tipo_caja.factor_conversion)
                cantidad_asignar = min(productos_restantes[producto.nombre], cajas_caben)

                mejor_palet.agregar(producto, cantidad_asignar, bloquear=False)
                productos_restantes[producto.nombre] -= cantidad_asignar
                asignaciones_preferentes += 1

                nueva_altura = mejor_palet.altura_equivalente()
                print(f"      OK Palet {mejor_palet.id} (EURO): +{cantidad_asignar} cajas -> {nueva_altura:.2f} equiv")
        else:
            print(f"      ADVERTENCIA: No hay pallets EURO disponibles para {producto.nombre}")

    print(f"\n   OK Asignaciones preferentes: {asignaciones_preferentes}")
    print("="*70)


# ============================================================================
# PASADA 5: ASIGNACION ESTANDAR FORZADA (100% OBLIGATORIO)
# ============================================================================

def pasada_5_asignacion_forzada(productos: List[Producto],
                                palets: List[Palet],
                                productos_restantes: Dict[str, int],
                                info_modo: InfoModoOperacion) -> None:
    """
    PASADA 5: Asignacion estandar FORZADA

    - Asigna TODAS las cajas restantes
    - GARANTIZA 100% asignacion (Prioridad 1 - la mas importante)
    - Puede exceder altura normal si es necesario (modo REMONTADO)
    - Usa scoring unificado para decidir mejores pallets

    Prioridad: 1 (la mas critica)
    """
    print("\n" + "="*70)
    print(">> PASADA 5: ASIGNACION ESTANDAR FORZADA (100% OBLIGATORIO)")
    print("="*70)
    print("   Objetivo: Asignar TODAS las cajas restantes sin excepcion")

    altura_objetivo = info_modo.altura_objetivo_mixtos
    asignaciones_totales = 0

    # Ordenar productos: PRIMERO los pequeños (<20 cajas), LUEGO por cantidad descendente
    # Esto evita que productos pequeños se asignen al final cuando no hay espacio
    # y se fragmenten en particiones ridiculas
    UMBRAL_PRODUCTO_PEQUENO = 20

    productos_pequenos = [p for p in productos
                          if 0 < productos_restantes.get(p.nombre, 0) < UMBRAL_PRODUCTO_PEQUENO]
    productos_grandes = [p for p in productos
                         if productos_restantes.get(p.nombre, 0) >= UMBRAL_PRODUCTO_PEQUENO]

    # Ordenar cada grupo por cantidad descendente
    productos_pequenos.sort(key=lambda p: productos_restantes.get(p.nombre, 0), reverse=True)
    productos_grandes.sort(key=lambda p: productos_restantes.get(p.nombre, 0), reverse=True)

    # Combinar: primero pequeños, luego grandes
    productos_ordenados = productos_pequenos + productos_grandes

    for producto in productos_ordenados:
        if productos_restantes[producto.nombre] == 0:
            continue

        cajas_restantes = productos_restantes[producto.nombre]
        equiv_restantes = cajas_restantes / producto.tipo_caja.factor_conversion

        print(f"\n   Asignando: {producto.nombre} ({cajas_restantes} cajas, {equiv_restantes:.2f} equiv)")

        # NUEVA LOGICA: Evitar particiones ridiculas (<5 cajas)
        # Si quedar pocas cajas o si fragmentar crearia particion <5, asignar todo de una vez
        UMBRAL_ASIGNACION_COMPLETA = 20  # Umbral más agresivo

        while productos_restantes[producto.nombre] > 0:
            cajas_actuales = productos_restantes[producto.nombre]
            equiv_actuales = cajas_actuales / producto.tipo_caja.factor_conversion

            # Verificar si asignar con lógica normal crearía una partición ridícula
            # Simulamos: si las cajas actuales son <umbral O si fragmentar dejaría <5 cajas
            debe_asignar_completo = False

            if cajas_actuales < UMBRAL_ASIGNACION_COMPLETA:
                debe_asignar_completo = True
            else:
                # Simular fragmentación: ver si quedaría una partición <5
                max_espacio = max((p.tipo.altura_maxima - p.altura_equivalente()
                                  for p in palets if not p.productos_bloqueados), default=0)
                cajas_max_caben = int(max_espacio * producto.tipo_caja.factor_conversion)

                if cajas_max_caben > 0:
                    cajas_que_quedarian = cajas_actuales - cajas_max_caben
                    if 0 < cajas_que_quedarian < config.UMBRAL_PARTICION_RIDICULA:  # <5
                        debe_asignar_completo = True

            # Intentar asignar TODAS las cajas de una vez si es necesario
            if debe_asignar_completo:
                pallet_para_todas = None
                mejor_score_completo = float('inf')

                for palet in palets:
                    if palet.productos_bloqueados:
                        continue

                    altura_actual = palet.altura_equivalente()
                    altura_futura = altura_actual + equiv_actuales

                    # Permitir exceder altura normal si es necesario para evitar partir
                    if altura_futura <= palet.tipo.altura_maxima:
                        score = calcular_score_unificado(palet, producto, cajas_actuales,
                                                        altura_objetivo, info_modo)
                        if score < mejor_score_completo:
                            mejor_score_completo = score
                            pallet_para_todas = palet

                if pallet_para_todas:
                    # Asignar TODAS las cajas restantes de una vez
                    pallet_para_todas.agregar(producto, cajas_actuales, bloquear=False)
                    productos_restantes[producto.nombre] = 0
                    asignaciones_totales += 1

                    nueva_altura = pallet_para_todas.altura_equivalente()
                    estado_altura = "OK" if nueva_altura <= pallet_para_todas.tipo.altura_normal else "ADVERTENCIA:"
                    print(f"      {estado_altura} Palet {pallet_para_todas.id} ({pallet_para_todas.tipo.nombre}): +{cajas_actuales} cajas -> {nueva_altura:.2f} equiv (COMPLETO - evita partir)")
                    break  # Todas asignadas, siguiente producto

            # Logica normal: buscar mejor pallet disponible
            mejor_palet = None
            mejor_score = float('inf')

            for palet in palets:
                # No tocar sagrados
                if palet.productos_bloqueados:
                    continue

                # Verificar que no este en altura maxima
                if palet.altura_equivalente() >= palet.tipo.altura_maxima:
                    continue

                # Calcular cuantas cajas caben
                espacio = palet.tipo.altura_maxima - palet.altura_equivalente()
                cajas_caben = int(espacio * producto.tipo_caja.factor_conversion)

                if cajas_caben <= 0:
                    continue

                cantidad_asignar = min(productos_restantes[producto.nombre], cajas_caben)
                score = calcular_score_unificado(palet, producto, cantidad_asignar,
                                                altura_objetivo, info_modo)

                if score < mejor_score:
                    mejor_score = score
                    mejor_palet = palet

            if not mejor_palet:
                # ERROR CRITICO: No hay espacio
                logger.error(f"No se encontro destino para {productos_restantes[producto.nombre]} cajas de '{producto.nombre}'")
                print(f"ERROR: ERROR CRITICO: No hay espacio para {productos_restantes[producto.nombre]} cajas de '{producto.nombre}'")
                break

            # Asignar
            espacio = mejor_palet.tipo.altura_maxima - mejor_palet.altura_equivalente()
            cajas_caben = int(espacio * producto.tipo_caja.factor_conversion)
            cantidad_asignar = min(productos_restantes[producto.nombre], cajas_caben)

            mejor_palet.agregar(producto, cantidad_asignar, bloquear=False)
            productos_restantes[producto.nombre] -= cantidad_asignar
            asignaciones_totales += 1

            nueva_altura = mejor_palet.altura_equivalente()
            estado_altura = "OK" if nueva_altura <= mejor_palet.tipo.altura_normal else "ADVERTENCIA:"
            print(f"      {estado_altura} Palet {mejor_palet.id} ({mejor_palet.tipo.nombre}): +{cantidad_asignar} cajas -> {nueva_altura:.2f} equiv")

    # Verificar que todo este asignado
    total_restante = sum(productos_restantes.values())
    if total_restante == 0:
        print(f"\n   OK EXITO: Todas las cajas asignadas ({asignaciones_totales} asignaciones)")
    else:
        print(f"\n   ERROR: ERROR CRITICO: Faltan {total_restante} cajas por asignar")

    print("="*70)


# ============================================================================
# PASADA 6: BALANCEO (solo si desviacion > 3.0)
# ============================================================================

def pasada_6_balanceo(estado: EstadoPaletizacion,
                      productos_restantes: Dict[str, int],
                      info_modo: InfoModoOperacion) -> None:
    """
    PASADA 6: Balanceo de alturas

    - Solo se ejecuta si desviacion estandar > 3.0
    - Respeta TODOS los sagrados (perfectos y pragmaticos)
    - NUNCA excede altura normal (40) al transferir
    - Solo mueve productos movibles (pequenas o en mixtos)

    Prioridad: 6 (ultima, solo refinamiento)
    """
    print("\n" + "="*70)
    print(">> PASADA 6: BALANCEO DE ALTURAS")
    print("="*70)

    desviacion_inicial = estado.desviacion_estandar()
    print(f"   Desviacion inicial: {desviacion_inicial:.2f}")

    if desviacion_inicial < config.UMBRAL_DESVIACION_BALANCEO:
        print(f"   OK Desviacion aceptable (<{config.UMBRAL_DESVIACION_BALANCEO}), NO se requiere balanceo")
        print("="*70)
        return

    print(f"   ADVERTENCIA: Desviacion alta (>{config.UMBRAL_DESVIACION_BALANCEO}), iniciando balanceo...")

    # Importar funciones de balanceo del balanceador.py original
    from balanceador import (
        es_sagrado_pragmatico,
        es_movible_humano,
        identificar_palets_desbalanceados,
        encontrar_mejor_transferencia,
        transferir_cajas
    )

    # Mostrar productos sagrados
    print("\n   Productos protegidos:")
    for palet in estado.palets:
        if palet.productos_bloqueados:
            for asig in palet.asignaciones:
                tipo = "PERFECTO" if abs(palet.altura_equivalente() - palet.tipo.altura_normal) < 0.1 else "PRAGMATICO"
                print(f"      [BLOQUEADO] {asig.producto.nombre} en Palet {palet.id} (SAGRADO {tipo})")

    # Identificar palets desbalanceados
    palets_bajos, palets_altos = identificar_palets_desbalanceados(estado, info_modo, productos_restantes)

    print(f"\n   Analisis:")
    print(f"      Palets por debajo objetivo: {len(palets_bajos)}")
    print(f"      Palets por encima objetivo: {len(palets_altos)}")

    if not palets_bajos or not palets_altos:
        print("   >> No hay palets desbalanceados con productos movibles")
        print("="*70)
        return

    # Intentar transferencias
    transferencias = 0
    max_intentos = config.MAX_INTENTOS_TRANSFERENCIA
    intentos = 0

    while intentos < max_intentos and palets_bajos and palets_altos:
        intentos += 1

        palet_bajo = min(palets_bajos, key=lambda p: p.altura_equivalente())
        palet_alto = max(palets_altos, key=lambda p: p.altura_equivalente())

        resultado = encontrar_mejor_transferencia(palet_alto, palet_bajo, info_modo, productos_restantes)

        if resultado is None:
            if len(palets_altos) > 1:
                palets_altos.remove(palet_alto)
            elif len(palets_bajos) > 1:
                palets_bajos.remove(palet_bajo)
            else:
                break
            continue

        asignacion, cantidad = resultado

        if transferir_cajas(palet_alto, palet_bajo, asignacion, cantidad):
            transferencias += 1
            print(f"      OK Transferencia #{transferencias}: {cantidad} cajas de '{asignacion.producto.nombre}'")
            print(f"         Palet {palet_alto.id} -> Palet {palet_bajo.id}")

        palets_bajos, palets_altos = identificar_palets_desbalanceados(estado, info_modo, productos_restantes)

    desviacion_final = estado.desviacion_estandar()
    mejora = desviacion_inicial - desviacion_final

    print(f"\n   Resultado:")
    print(f"      Transferencias: {transferencias}")
    print(f"      Desviacion final: {desviacion_final:.2f}")
    print(f"      Mejora: {mejora:.2f}")
    print("="*70)


# ============================================================================
# FUNCION PRINCIPAL: MOTOR DE REGLAS POR PRIORIDADES
# ============================================================================

def asignar_paletizacion_v2(productos: List[Producto],
                            num_palets_metro: int,
                            num_palets_euro: int,
                            sumatorio_declarado: float = None) -> EstadoPaletizacion:
    """
    MOTOR DE REGLAS POR PRIORIDADES - VERSION 2

    Ejecuta las 6 pasadas en orden de prioridad:
    1. Sagrados perfectos (40/32 exacto)
    2. Sagrados pragmaticos (38-40 sin mas cajas)
    3. Evitar particiones ridiculas (<5 cajas)
    4. Asignacion por preferencias (microondas/pequenas en EURO)
    5. Asignacion estandar forzada (100% obligatorio)
    6. Balanceo (solo si desviacion > 3.0)

    Returns:
        EstadoPaletizacion con todas las asignaciones completadas
    """
    print("\n" + "="*70)
    print(">> MOTOR DE REGLAS POR PRIORIDADES - VERSION 2")
    print("="*70)
    print(f"   Productos: {len(productos)}")
    print(f"   Palets METRO: {num_palets_metro}")
    print(f"   Palets EURO: {num_palets_euro}")

    # Detectar plataforma Santander
    es_santander = detectar_plataforma_santander(num_palets_metro, num_palets_euro)
    if es_santander:
        print("   >> PLATAFORMA SANTANDER detectada (solo EURO)")

    # Crear palets vacios
    palets = crear_palets(num_palets_metro, num_palets_euro)

    # Inicializar productos restantes
    productos_restantes = {p.nombre: p.cantidad_total for p in productos}

    # Calcular modo de operacion
    info_modo = calcular_modo_operacion(productos, num_palets_metro, num_palets_euro, sumatorio_declarado)
    mostrar_info_modo(info_modo)

    # PASADA 1: Sagrados perfectos
    pasada_1_sagrados_perfectos(productos, palets, productos_restantes, info_modo, es_santander)

    # PASADA 2: Sagrados pragmaticos
    pasada_2_sagrados_pragmaticos(productos, palets, productos_restantes, info_modo, es_santander)

    # PASADA 3: Evitar particiones ridiculas
    pasada_3_evitar_particiones_ridiculas(productos, palets, productos_restantes, info_modo)

    # PASADA 4: Asignacion por preferencias
    pasada_4_asignacion_preferencias(productos, palets, productos_restantes, info_modo)

    # PASADA 5: Asignacion forzada (GARANTIZA 100%)
    pasada_5_asignacion_forzada(productos, palets, productos_restantes, info_modo)

    # Crear estado
    estado = EstadoPaletizacion(palets=palets, productos=productos)
    estado.productos_restantes = productos_restantes

    # Verificacion final
    print("\n" + "="*70)
    print(">> VERIFICACION FINAL")
    print("="*70)
    print(f"   Cajas asignadas: {estado.total_cajas_asignadas()}")
    print(f"   Cajas pedido: {estado.total_cajas_pedido()}")
    print(f"   Altura promedio: {estado.altura_promedio():.2f}")
    print(f"   Desviacion estandar: {estado.desviacion_estandar():.2f}")

    if estado.es_valido():
        print("   OK EXITO: Todas las cajas asignadas correctamente")
    else:
        diferencia = estado.total_cajas_pedido() - estado.total_cajas_asignadas()
        print(f"   ERROR: ERROR CRITICO: Faltan {diferencia} cajas por asignar")

    # PASADA 6: Balanceo (solo si es necesario)
    pasada_6_balanceo(estado, productos_restantes, info_modo)

    # Verificacion post-balanceo
    print("\n" + "="*70)
    print(">> RESULTADO FINAL")
    print("="*70)
    print(f"   Cajas asignadas: {estado.total_cajas_asignadas()}")
    print(f"   Cajas pedido: {estado.total_cajas_pedido()}")
    print(f"   Altura promedio: {estado.altura_promedio():.2f}")
    print(f"   Desviacion estandar: {estado.desviacion_estandar():.2f}")
    print(f"   Palets en altura maxima: {estado.num_palets_altura_maxima()}/{len(palets)}")
    print("="*70)

    return estado
