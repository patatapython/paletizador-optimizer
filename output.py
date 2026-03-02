"""
output.py - Generación de reportes por consola
"""

from typing import Optional
from models import EstadoPaletizacion, Palet, InfoModoOperacion
import config


def generar_reporte_palet(palet: Palet, altura_objetivo: float, info_modo: Optional[InfoModoOperacion] = None):
    """Genera el reporte detallado de un palet"""
    print(f"\n{'='*70}")
    print(f"PALET {palet.id} ({palet.tipo.nombre}) - [{palet.clasificacion()}]")
    print(f"{'='*70}")

    altura_equiv = palet.altura_equivalente()
    altura_real = palet.altura_real_mm()

    # Estado de altura
    if info_modo:
        altura_objetivo_real = info_modo.altura_objetivo_mixtos
        if palet.es_homogeneo() and abs(altura_equiv - 40) < 0.1:
            estado = "[BLOQUEADO] SAGRADO PERFECTO"
        elif palet.es_homogeneo() and 38 <= altura_equiv <= 40:
            estado = "[BLOQUEADO] SAGRADO PRAGMATICO"
        elif abs(altura_equiv - altura_objetivo_real) <= config.TOLERANCIA_DESVIACION:
            estado = "OK OPTIMO (según modo)"
        elif altura_equiv > palet.tipo.altura_maxima:
            estado = "ERROR: EXCEDE MAXIMA"
        elif altura_equiv > palet.tipo.altura_normal:
            estado = "ADVERTENCIA:  ALTURA MAXIMA"
        else:
            estado = "OK Normal"
    else:
        if altura_equiv > palet.tipo.altura_maxima:
            estado = "ERROR: EXCEDE MAXIMA"
        elif altura_equiv > palet.tipo.altura_normal:
            estado = "ADVERTENCIA:  ALTURA MAXIMA"
        elif abs(altura_equiv - altura_objetivo) <= config.TOLERANCIA_DESVIACION:
            estado = "OK OPTIMO"
        else:
            estado = "OK Normal"

    print(f"  Estado:              {estado}")
    print(f"  Altura equivalente:  {altura_equiv:.2f} cajas (6424)")
    if info_modo:
        print(f"  Altura objetivo modo: {info_modo.altura_objetivo_mixtos:.2f} cajas (6424)")
    print(f"  Altura objetivo prom: {altura_objetivo:.2f} cajas (6424)")
    print(f"  Desviación:          {altura_equiv - altura_objetivo:+.2f} cajas")
    print(f"  Altura real aprox.:  {altura_real:,} mm")
    print(f"  Total cajas físicas: {palet.total_cajas()}")

    # Límites
    print(f"\n  Límites:")
    print(f"    - Normal: {palet.tipo.altura_normal} cajas eq.")
    print(f"    - Maxima: {palet.tipo.altura_maxima} cajas eq.")

    # Contenido
    print(f"\n  Contenido:")

    if not palet.asignaciones:
        print(f"    (vacío)")
        return

    # Ordenar asignaciones por tipo de caja y cantidad
    asignaciones_ordenadas = sorted(
        palet.asignaciones,
        key=lambda a: (a.producto.tipo_caja.nombre_corto, -a.cantidad)
    )

    for asig in asignaciones_ordenadas:
        equiv = asig.cajas_equivalentes()
        print(f"    - {asig.producto.nombre}:")
        print(f"        {asig.cantidad} cajas ({asig.producto.tipo_caja.nombre_corto})")
        print(f"        {equiv:.2f} cajas equiv. | {asig.altura_mm():,} mm")


def generar_reporte_completo(estado: EstadoPaletizacion, info_modo: Optional[InfoModoOperacion] = None):
    """Genera el reporte completo de la paletización"""
    import io
    import sys

    # Capture stdout
    old_stdout = sys.stdout
    sys.stdout = buffer = io.StringIO()

    print("\n" + "="*70)
    print(">> REPORTE FINAL DE PALETIZACION")
    print("="*70)

    altura_objetivo = estado.altura_promedio()

    # Reporte individual de cada palet
    for palet in estado.palets:
        generar_reporte_palet(palet, altura_objetivo, info_modo)

    # Resumen general
    print("\n" + "="*70)
    print(">> RESUMEN GENERAL")
    print("="*70)

    # Información del modo
    if info_modo:
        print(f"\n>> MODO DE OPERACION: {info_modo.modo}")
        print(f"   Sumatorio declarado: {info_modo.total_equiv_declarado:.2f}" if info_modo.total_equiv_declarado else "   (no declarado)")
        print(f"   Sumatorio usado:     {info_modo.total_equiv:.2f}")
        print(f"   Capacidad normal:    {info_modo.capacidad_normal:.2f}")
        print(f"   Capacidad maxima:    {info_modo.capacidad_maxima:.2f}")
        print(f"   Altura objetivo mixtos: {info_modo.altura_objetivo_mixtos:.2f}")

        if info_modo.es_holgado():
            print(f"   OK HOLGADO: Sobra {info_modo.holgura:.2f} equiv")
        elif info_modo.es_remontado():
            print(f"   ADVERTENCIA: REMONTADO: Falta {info_modo.exceso:.2f} equiv")
        elif info_modo.es_imposible():
            print(f"   ERROR: IMPOSIBLE: Excede en {info_modo.exceso:.2f} equiv")

    # Validacion
    print(f"\nOK Validacion:")
    print(f"  Total cajas pedido:    {estado.total_cajas_pedido()}")
    print(f"  Total cajas asignadas: {estado.total_cajas_asignadas()}")
    if estado.es_valido():
        print(f"  OK Todas las cajas asignadas correctamente")
    else:
        print(f"  ERROR: ERROR: Hay cajas sin asignar")

    # Metricas de homogeneidad
    print(f"\n>> Metricas de Homogeneidad:")
    print(f"  Altura promedio:      {estado.altura_promedio():.2f} cajas equiv.")
    print(f"  Desviación estandar:  {estado.desviacion_estandar():.2f}")

    if estado.desviacion_estandar() <= config.MAX_DESVIACION_STD:
        print(f"  OK Distribucion homogenea")
    else:
        print(f"  ADVERTENCIA:  Distribucion con alta variacion")

    # Analisis de alturas
    palets_normales = sum(1 for p in estado.palets if not p.en_altura_maxima())
    palets_maximos = estado.num_palets_altura_maxima()

    print(f"\n>>  Analisis de Alturas:")
    print(f"  Palets altura normal:  {palets_normales}/{len(estado.palets)}")
    print(f"  Palets altura maxima:  {palets_maximos}/{len(estado.palets)}")

    if palets_maximos == 0:
        print(f"  OK Todos en altura normal (optimo)")
    elif palets_maximos <= len(estado.palets) * 0.2:
        print(f"  OK Pocos palets en altura maxima")
    else:
        print(f"  ADVERTENCIA:  Muchos palets requieren altura maxima")

    # Analisis de particiones
    particiones = estado.productos_partidos()

    print(f"\n>> Analisis de Productos:")
    print(f"  Productos totales:     {len(estado.productos)}")
    print(f"  Productos partidos:    {len(particiones)}")

    if particiones:
        print(f"\n  Detalle de productos partidos:")
        for nombre_prod, num_palets in sorted(particiones.items(), key=lambda x: -x[1]):
            print(f"    - {nombre_prod}: repartido en {num_palets} palets")

        # Evaluar calidad de particiones
        max_particiones = max(particiones.values())
        if max_particiones == 2:
            print(f"  OK Todas las particiones son binarias (optimo)")
        elif max_particiones == 3:
            print(f"  OK Particiones aceptables (máx. 3 palets)")
        else:
            print(f"  ADVERTENCIA:  Hay productos muy fragmentados (máx. {max_particiones} palets)")
    else:
        print(f"  OK No hay productos partidos (optimo)")

    # Analisis por tipo de palet
    print(f"\n>> Analisis por Tipo de Palet:")

    palets_metro = [p for p in estado.palets if p.tipo.nombre == "METRO"]
    palets_euro = [p for p in estado.palets if p.tipo.nombre == "EURO"]

    if palets_metro:
        print(f"\n  PALETS METRO ({len(palets_metro)}):")
        altura_prom_metro = sum(p.altura_equivalente() for p in palets_metro) / len(palets_metro)
        print(f"    Altura promedio: {altura_prom_metro:.2f} cajas equiv.")
        cajas_pequenas_metro = sum(
            sum(asig.cantidad for asig in p.asignaciones
                if asig.producto.tipo_caja.es_caja_pequena())
            for p in palets_metro
        )
        print(f"    Cajas pequeñas:  {cajas_pequenas_metro}")

    if palets_euro:
        print(f"\n  PALETS EURO ({len(palets_euro)}):")
        altura_prom_euro = sum(p.altura_equivalente() for p in palets_euro) / len(palets_euro)
        print(f"    Altura promedio: {altura_prom_euro:.2f} cajas equiv.")
        cajas_pequenas_euro = sum(
            sum(asig.cantidad for asig in p.asignaciones
                if asig.producto.tipo_caja.es_caja_pequena())
            for p in palets_euro
        )
        print(f"    Cajas pequeñas:  {cajas_pequenas_euro}")

        if config.PREFERIR_CAJAS_PEQUENAS_EN_EURO and cajas_pequenas_euro > 0:
            print(f"    OK Asignación preferente de cajas pequeñas aplicada")

    # Calificacion final
    print(f"\n" + "="*70)
    print(f">> CALIFICACIÓN FINAL")
    print(f"="*70)

    puntuacion = 100
    problemas = []

    # Penalizar si no es válido
    if not estado.es_valido():
        puntuacion -= 50
        problemas.append("Cajas sin asignar")

    # Penalizar desviación alta
    if estado.desviacion_estandar() > config.MAX_DESVIACION_STD * 1.5:
        puntuacion -= 20
        problemas.append("Alta desviación en alturas")
    elif estado.desviacion_estandar() > config.MAX_DESVIACION_STD:
        puntuacion -= 10
        problemas.append("Desviación moderada en alturas")

    # Penalizar muchos palets en altura maxima
    ratio_maximos = palets_maximos / len(estado.palets) if estado.palets else 0
    if ratio_maximos > 0.5:
        puntuacion -= 15
        problemas.append("Muchos palets en altura maxima")
    elif ratio_maximos > 0.3:
        puntuacion -= 5

    # Penalizar fragmentación excesiva
    if particiones:
        max_part = max(particiones.values())
        if max_part > 3:
            puntuacion -= 10
            problemas.append("Productos muy fragmentados")
        elif max_part > 2:
            puntuacion -= 5

    # Bonus por buena distribucion
    if estado.desviacion_estandar() < 1.0:
        puntuacion += 5

    if palets_maximos == 0:
        puntuacion += 10

    if not particiones:
        puntuacion += 5

    puntuacion = max(0, min(100, puntuacion))

    if puntuacion >= 90:
        emoji = "*"
        calificacion = "EXCELENTE"
    elif puntuacion >= 75:
        emoji = "OK"
        calificacion = "BUENA"
    elif puntuacion >= 60:
        emoji = "OK"
        calificacion = "ACEPTABLE"
    elif puntuacion >= 40:
        emoji = "ADVERTENCIA:"
        calificacion = "MEJORABLE"
    else:
        emoji = "ERROR:"
        calificacion = "DEFICIENTE"

    print(f"\n  {emoji} Puntuación: {puntuacion}/100 - {calificacion}")

    if problemas:
        print(f"\n  Problemas detectados:")
        for problema in problemas:
            print(f"    - {problema}")
    else:
        print(f"\n  * No se detectaron problemas significativos")

    print("\n" + "="*70 + "\n")

    # Restore stdout and return captured value
    sys.stdout = old_stdout
    return buffer.getvalue()


def generar_resumen_rapido(estado: EstadoPaletizacion, info_modo: dict = None):
    """Genera un resumen rápido y visual de todos los palets"""
    print("\n" + "="*70)
    print(">> RESUMEN RÁPIDO DE PALETS")
    print("="*70)

    altura_objetivo = estado.altura_promedio()

    for palet in estado.palets:
        # Encabezado del palet
        altura_equiv = palet.altura_equivalente()
        desviacion = altura_equiv - altura_objetivo

        # Símbolo de estado
        if abs(desviacion) <= config.TOLERANCIA_DESVIACION:
            simbolo = "OK"
        elif palet.en_altura_maxima():
            simbolo = "ADVERTENCIA:"
        else:
            simbolo = " "

        print(f"\n{simbolo} PALET {palet.id} ({palet.tipo.nombre}) - {palet.clasificacion()}")
        print(f"  Altura: {altura_equiv:.2f} cajas eq. (desv: {desviacion:+.2f})")
        print(f"  Contenido:")

        # Listar productos de forma compacta
        for asig in palet.asignaciones:
            # Acortar nombre del producto si es muy largo
            nombre = asig.producto.nombre
            if len(nombre) > 40:
                nombre = nombre[:37] + "..."

            print(f"    - {asig.cantidad} cajas - {nombre} ({asig.producto.tipo_caja.nombre_corto})")

    # Resumen final
    print("\n" + "─" * 70)
    print(f">> TOTALES:")
    print(f"   Cajas totales:         {estado.total_cajas_asignadas()}")
    print(f"   Altura promedio:       {estado.altura_promedio():.2f} cajas eq.")
    print(f"   Desviación estandar:   {estado.desviacion_estandar():.2f}")
    print(f"   Productos partidos:    {len(estado.productos_partidos())}")
    print(f"   Palets altura maxima:  {estado.num_palets_altura_maxima()}/{len(estado.palets)}")
    print()


def generar_analisis_modo(info_modo: InfoModoOperacion, estado: EstadoPaletizacion) -> str:
    """Genera un reporte específico del analisis del modo de operación"""
    import io
    import sys

    # Capture stdout
    old_stdout = sys.stdout
    sys.stdout = buffer = io.StringIO()

    print("\n" + "="*70)
    print(">> ANÁLISIS DETALLADO DEL MODO DE OPERACION")
    print("="*70)

    print(f"\n>> Datos del pedido:")
    print(f"   Sumatorio declarado: {info_modo.total_equiv_declarado:.2f}" if info_modo.total_equiv_declarado else "   (no declarado)")
    print(f"   Sumatorio calculado: {info_modo.total_equiv_calculado:.2f}")
    print(f"   Sumatorio usado:     {info_modo.total_equiv:.2f}")

    print(f"\n>> Capacidades disponibles:")
    print(f"   Capacidad normal:  {info_modo.capacidad_normal:.2f} equiv ({info_modo.num_palets} palets)")
    print(f"   Capacidad maxima:  {info_modo.capacidad_maxima:.2f} equiv")

    print(f"\n>> MODO DETERMINADO: {info_modo.modo}")

    if info_modo.es_holgado():
        print(f"   OK HOLGADO - Sobra espacio")
        print(f"   Holgura total: {info_modo.holgura:.2f} equiv")
        print(f"   Holgura por palet: {info_modo.holgura_por_palet:.2f} equiv")
        print(f"   Altura objetivo mixtos: {info_modo.altura_objetivo_mixtos:.2f} equiv")

        print(f"\n   Estrategia aplicada:")
        print(f"   - Sagrados: Siempre a 40 equiv (altura normal)")
        print(f"   - Mixtos: Por debajo de 40, cerca de {info_modo.altura_objetivo_mixtos:.1f}")

    elif info_modo.es_remontado():
        print(f"   ADVERTENCIA: REMONTADO - Falta espacio")
        print(f"   Exceso total: {info_modo.exceso:.2f} equiv")
        print(f"   Exceso por palet: {info_modo.exceso_por_palet:.2f} equiv")
        print(f"   Altura objetivo mixtos: {info_modo.altura_objetivo_mixtos:.2f} equiv")

        print(f"\n   Estrategia aplicada:")
        print(f"   - Sagrados: Siempre a 40 equiv (altura normal)")
        print(f"   - Mixtos: REMONTAR hasta {info_modo.altura_objetivo_mixtos:.1f} equiv")

    elif info_modo.es_imposible():
        print(f"   ERROR: IMPOSIBLE - No cabe")
        print(f"   Exceso total: {info_modo.exceso:.2f} equiv")
        print(f"   Se necesitarían {info_modo.exceso/40:.1f} palets Metro adicionales")

    # Comparar con resultado real
    print(f"\n>> COMPARACIÓN CON RESULTADO REAL:")
    altura_promedio_real = estado.altura_promedio()
    desviacion_real = estado.desviacion_estandar()

    print(f"   Altura promedio real: {altura_promedio_real:.2f} equiv")
    print(f"   Desviación real:      {desviacion_real:.2f}")

    if info_modo.es_viable():
        diferencia_objetivo = abs(altura_promedio_real - info_modo.altura_objetivo_mixtos)
        if diferencia_objetivo <= 1.0:
            print(f"   OK Objetivo cumplido (diferencia: {diferencia_objetivo:.2f})")
        else:
            print(f"   ADVERTENCIA: Objetivo no cumplido (diferencia: {diferencia_objetivo:.2f})")

    print("\n" + "="*70 + "\n")

    # Restore stdout and get the captured value
    sys.stdout = old_stdout
    return buffer.getvalue()