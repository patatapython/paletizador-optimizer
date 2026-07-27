# Tests de integracion con CSVs reales
#
# Los pedidos reales (sur, getafe, madrid, malaga, santander) son datos de negocio de un
# cliente y estan excluidos del repositorio por .gitignore. Cuando no estan disponibles,
# estos tests se omiten con un motivo explicito en lugar de fallar.
from pathlib import Path

import pytest
from loader import cargar_pedido
from asignador_v2 import asignar_paletizacion_v2

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
DIR_EJEMPLOS = RAIZ_PROYECTO / "ejemplos_csv"


def ruta_csv(nombre: str) -> str:
    """Devuelve la ruta absoluta de un CSV de ejemplo, u omite el test si no existe."""
    ruta = DIR_EJEMPLOS / nombre
    if not ruta.is_file():
        pytest.skip(
            f"Falta ejemplos_csv/{nombre}: datos de pedidos reales de cliente, "
            "excluidos del repositorio por confidencialidad"
        )
    return str(ruta)


class TestIntegracionCSVs:
    def test_sur_csv(self):
        productos, num_metro, num_euro, sumatorio = cargar_pedido(ruta_csv("sur.csv"))
        estado = asignar_paletizacion_v2(productos, num_metro, num_euro, sumatorio)
        
        assert estado.es_valido()
        assert estado.total_cajas_asignadas() == 488
        assert len(estado.palets) == 8
        assert estado.desviacion_estandar() < 5.0
        
        sagrados = sum(1 for p in estado.palets if p.productos_bloqueados)
        assert sagrados >= 3
    
    def test_santander_csv(self):
        productos, num_metro, num_euro, sumatorio = cargar_pedido(ruta_csv("santander.csv"))
        
        assert num_metro == 0
        assert num_euro == 6
        
        estado = asignar_paletizacion_v2(productos, num_metro, num_euro, sumatorio)
        
        assert estado.es_valido()
        assert estado.total_cajas_asignadas() == 265
        assert all(p.tipo.nombre == "EURO" for p in estado.palets)
        
        sagrados_euro = sum(1 for p in estado.palets 
                           if p.productos_bloqueados and p.tipo.nombre == "EURO")
        assert sagrados_euro >= 1
    
    def test_madrid_csv(self):
        productos, num_metro, num_euro, sumatorio = cargar_pedido(ruta_csv("madrid.csv"))
        estado = asignar_paletizacion_v2(productos, num_metro, num_euro, sumatorio)
        
        assert estado.es_valido()
        assert estado.total_cajas_asignadas() == 394


class TestParticionesRidiculas:
    """Tests para verificar que NO se crean particiones <5 cajas"""
    
    def test_madrid_no_particiones_ridiculas(self):
        """madrid.csv NO debe crear particiones <5 cajas"""
        from loader import cargar_pedido
        from asignador_v2 import asignar_paletizacion_v2
        
        productos, num_metro, num_euro, sumatorio = cargar_pedido(ruta_csv("madrid.csv"))
        estado = asignar_paletizacion_v2(productos, num_metro, num_euro, sumatorio)
        
        # Verificar que NO hay asignaciones <5 cajas (excepto si son todas las restantes)
        for palet in estado.palets:
            for asignacion in palet.asignaciones:
                if asignacion.cantidad < 5:
                    # Solo permitir si es la unica asignacion del producto
                    cajas_totales = sum(
                        a.cantidad for p in estado.palets 
                        for a in p.asignaciones 
                        if a.producto.nombre == asignacion.producto.nombre
                    )
                    assert cajas_totales == asignacion.producto.cantidad_total, \
                        f"Particion ridicula: {asignacion.producto.nombre} tiene {asignacion.cantidad} cajas"
    
    def test_todos_csvs_no_particiones_ridiculas(self):
        """NINGUN CSV debe crear particiones <5 cajas"""
        from loader import cargar_pedido
        from asignador_v2 import asignar_paletizacion_v2
        
        csvs = ["sur.csv", "getafe.csv", "madrid.csv", "malaga.csv", "santander.csv"]
        
        for csv_name in csvs:
            productos, num_metro, num_euro, sumatorio = cargar_pedido(ruta_csv(csv_name))
            estado = asignar_paletizacion_v2(productos, num_metro, num_euro, sumatorio)
            
            for palet in estado.palets:
                for asignacion in palet.asignaciones:
                    if asignacion.cantidad < 5:
                        cajas_totales = sum(
                            a.cantidad for p in estado.palets 
                            for a in p.asignaciones 
                            if a.producto.nombre == asignacion.producto.nombre
                        )
                        assert cajas_totales == asignacion.producto.cantidad_total, \
                            f"{csv_name}: Particion ridicula en {asignacion.producto.nombre}"
