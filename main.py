#!/usr/bin/env python3
"""
main.py - Programa principal del Sistema de Paletización

Ejecuta el flujo completo de paletización:
1. Carga de datos desde CSV
2. Cálculo de modo de operación
3. Asignación de productos a palets (3 fases)
4. Balanceo y ajuste de alturas
5. Generación de reportes

Garantiza asignar 100% de las cajas del pedido.
"""

import sys
import os
import argparse
import logging
from typing import Tuple
from loader import cargar_pedido, validar_datos
from calculador import calcular_modo_operacion, mostrar_info_modo
from asignador_v2 import asignar_paletizacion_v2
from output import generar_reporte_completo
from models import EstadoPaletizacion, InfoModoOperacion
from exporters.pdf_exporter import PDFExporter


def extraer_plataforma_de_nombre_archivo(archivo: str) -> str:
    """
    Extrae el nombre de la plataforma del nombre del archivo CSV.

    Args:
        archivo: Ruta al archivo CSV

    Returns:
        Nombre de la plataforma (Sur, Málaga, etc.) o "General" si no se puede determinar
    """
    nombre_archivo = os.path.basename(archivo)
    nombre_sin_ext = os.path.splitext(nombre_archivo)[0]

    # Intentar extraer plataforma (asume formato: plataforma_dia-mes)
    if '_' in nombre_sin_ext:
        plataforma_candidata = nombre_sin_ext.split('_')[0].capitalize()
        # Validar que sea una plataforma conocida
        plataformas_validas = ["Sur", "Málaga", "Malaga", "Getafe", "Madrid", "Santander"]
        if plataforma_candidata in plataformas_validas or plataforma_candidata.lower() in [p.lower() for p in plataformas_validas]:
            return plataforma_candidata

    return "General"


def configurar_logging(verbose: bool):
    """Configura el nivel de logging según el modo verbose"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def parse_args():
    """Parsea los argumentos de línea de comandos"""
    parser = argparse.ArgumentParser(
        description='Sistema de Paletización IFCO/CHEP - Optimización de distribución de cajas en palets',
        epilog='''
Ejemplos de uso:
  python main.py pedido.csv                    # Procesar un pedido
  python main.py pedido.csv --verbose          # Con información detallada
  python main.py pedido.csv -o reporte.txt     # Guardar reporte en archivo
  python main.py pedido.csv --pdf salida.pdf   # Generar PDF directamente
  python main.py *.csv --batch                 # Procesar múltiples archivos
  python main.py pedido.csv --no-balance       # Sin fase de balanceo
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Argumento posicional: archivo(s) CSV
    parser.add_argument(
        'archivos',
        nargs='+',
        metavar='archivo.csv',
        help='Uno o más archivos CSV con pedidos a procesar'
    )

    # Flags de salida
    output_group = parser.add_argument_group('Opciones de salida')
    output_group.add_argument(
        '-o', '--output',
        metavar='ARCHIVO',
        help='Guardar reporte de texto en archivo especificado'
    )
    output_group.add_argument(
        '--pdf',
        metavar='ARCHIVO',
        help='Generar reporte PDF en archivo especificado'
    )

    # Flags de procesamiento
    process_group = parser.add_argument_group('Opciones de procesamiento')
    process_group.add_argument(
        '--no-balance',
        action='store_true',
        help='Omitir fase de balanceo (solo asignación base)'
    )
    process_group.add_argument(
        '--batch',
        action='store_true',
        help='Procesar múltiples archivos en modo batch (sin confirmación)'
    )

    # Flags de logging
    log_group = parser.add_argument_group('Opciones de logging')
    log_group.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Modo verbose (muestra información detallada de debug)'
    )
    log_group.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Modo silencioso (solo muestra errores)'
    )

    return parser.parse_args()


def procesar_pedido(archivo: str, args, quiet: bool) -> Tuple[bool, EstadoPaletizacion, InfoModoOperacion]:
    """
    Procesa un único pedido desde un archivo CSV.

    Args:
        archivo: Ruta al archivo CSV
        args: Argumentos de línea de comandos
        quiet: Si es True, no muestra output

    Returns:
        Tupla (exito, estado, info_modo)
    """
    try:
        if not quiet:
            print(f"\n>> Procesando: {os.path.basename(archivo)}...")
            print("=" * 60)

        # 1. Cargar pedido
        productos, num_palets_metro, num_palets_euro, sumatorio_equiv = cargar_pedido(archivo)

        productos_activos = [p for p in productos if p.cantidad_total > 0]
        total_cajas = sum(p.cantidad_total for p in productos_activos)

        if not quiet:
            print(f"OK Pedido cargado:")
            print(f"   - {len(productos_activos)} productos activos")
            print(f"   - {total_cajas} cajas totales")
            print(f"   - {num_palets_metro} palets Metro + {num_palets_euro} palets Euro")
            if sumatorio_equiv:
                print(f"   - Sumatorio equiv: {sumatorio_equiv:.2f}")

        # 2. Validar datos
        if not quiet:
            print(f"\n>> Validando datos...")
        es_valido, mensaje = validar_datos(productos, num_palets_metro, num_palets_euro)
        if not es_valido:
            print(f"ERROR: Error de validacion: {mensaje}")
            return False, None, None
        if not quiet:
            print("OK Datos validos")

        # 3. Calcular modo de operación
        if not quiet:
            print(f"\n>> Calculando modo de operacion...")
        info_modo = calcular_modo_operacion(productos, num_palets_metro, num_palets_euro, sumatorio_equiv)
        if not quiet:
            mostrar_info_modo(info_modo)

        if info_modo.es_imposible():
            print("ERROR: Pedido no viable - Saltando")
            return False, None, info_modo

        if not quiet:
            print("OK Pedido viable")

        # 4. Asignación usando Motor de Reglas por Prioridades V2
        if not quiet:
            print(f"\n>> Ejecutando MOTOR DE REGLAS POR PRIORIDADES V2...")
            print(f"   Modo: {info_modo.modo}")
            print(f"   Incluye: 6 pasadas (sagrados, pragmaticos, particiones, preferencias, forzado, balanceo)")

        estado = asignar_paletizacion_v2(productos, num_palets_metro, num_palets_euro, sumatorio_equiv)

        # VERIFICACIÓN CRÍTICA
        if not estado.es_valido():
            print("\nERROR CRITICO: Asignacion incompleta")
            print(f"   Asignadas: {estado.total_cajas_asignadas()}")
            print(f"   Pedido: {estado.total_cajas_pedido()}")
            return False, None, info_modo

        if not quiet:
            print("\nOK Asignacion completada (100% cajas asignadas)")

        # 5. Mostrar resultados
        if not quiet:
            print("\n>> RESULTADOS:")
            for palet in estado.palets:
                print(f"  - Palet {palet.id}: Altura = {palet.altura_equivalente():.2f}")
            print(f"  - Desviacion estandar: {estado.desviacion_estandar():.2f}")

            print(f"\n>> PALETIZACION COMPLETADA EXITOSAMENTE!")
            print(f"OK {estado.total_cajas_asignadas()} cajas asignadas correctamente")
            print(f">> Altura promedio: {estado.altura_promedio():.2f} cajas equiv.")
            print(f">> Palets en altura maxima: {estado.num_palets_altura_maxima()}/{len(estado.palets)}")

        return True, estado, info_modo

    except FileNotFoundError:
        print(f"ERROR: No se encontro el archivo '{archivo}'")
        return False, None, None
    except Exception as e:
        print(f"ERROR inesperado procesando '{archivo}': {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return False, None, None


def main():
    # Parsear argumentos
    args = parse_args()

    # Configurar logging
    configurar_logging(args.verbose)

    # Determinar si mostrar output
    quiet = args.quiet

    # Banner inicial
    if not quiet:
        print(">> SISTEMA DE PALETIZACION IFCO/CHEP")
        print("=" * 60)

    # Procesar archivos
    archivos = args.archivos
    num_archivos = len(archivos)

    if num_archivos > 1 and not args.batch and not quiet:
        print(f"\nADVERTENCIA: Se van a procesar {num_archivos} archivos.")
        respuesta = input("Continuar? (s/n): ").strip().lower()
        if respuesta not in ['s', 'si', 'y', 'yes']:
            print("Operacion cancelada.")
            sys.exit(0)

    # Estadísticas globales
    exitosos = 0
    fallidos = 0
    resultados = []

    # Procesar cada archivo
    for idx, archivo in enumerate(archivos, 1):
        if num_archivos > 1 and not quiet:
            print(f"\n{'='*60}")
            print(f"ARCHIVO {idx}/{num_archivos}: {os.path.basename(archivo)}")
            print(f"{'='*60}")

        exito, estado, info_modo = procesar_pedido(archivo, args, quiet)

        if exito:
            exitosos += 1
            resultados.append((archivo, estado, info_modo))

            # Guardar outputs individuales si se procesaron múltiples archivos
            if num_archivos > 1:
                # Auto-generar nombres de archivo de salida
                base_name = os.path.splitext(os.path.basename(archivo))[0]

                # Guardar reporte de texto
                if args.output or args.batch:
                    output_file = args.output if num_archivos == 1 else f"{base_name}_reporte.txt"
                    with open(output_file, 'w', encoding='utf-8') as f:
                        f.write(generar_reporte_completo(estado, info_modo))
                    if not quiet:
                        print(f">> Reporte guardado: {output_file}")

                # Generar PDF
                if args.pdf or args.batch:
                    pdf_file = args.pdf if num_archivos == 1 else f"{base_name}_reporte.pdf"
                    try:
                        plataforma = extraer_plataforma_de_nombre_archivo(archivo)
                        exporter = PDFExporter(estado, info_modo, plataforma)
                        exporter.exportar(pdf_file)
                        if not quiet:
                            print(f">> PDF generado: {pdf_file}")
                    except Exception as e:
                        print(f"ADVERTENCIA: Error generando PDF: {str(e)}")
            else:
                # Un solo archivo - usar nombres especificados
                if args.output:
                    with open(args.output, 'w', encoding='utf-8') as f:
                        f.write(generar_reporte_completo(estado, info_modo))
                    if not quiet:
                        print(f"\n>> Reporte guardado en: {args.output}")

                if args.pdf:
                    try:
                        plataforma = extraer_plataforma_de_nombre_archivo(archivo)
                        exporter = PDFExporter(estado, info_modo, plataforma)
                        exporter.exportar(args.pdf)
                        if not quiet:
                            print(f">> PDF generado en: {args.pdf}")
                    except Exception as e:
                        print(f"ADVERTENCIA: Error generando PDF: {str(e)}")
        else:
            fallidos += 1

    # Resumen final si procesamos múltiples archivos
    if num_archivos > 1 and not quiet:
        print(f"\n{'='*60}")
        print(f"RESUMEN FINAL:")
        print(f"  - Total procesados: {num_archivos}")
        print(f"  - Exitosos: {exitosos}")
        print(f"  - Fallidos: {fallidos}")
        print(f"{'='*60}")

    # Código de salida
    if fallidos > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()