# Tests para las pasadas del algoritmo
import pytest
from models import Producto, TipoCaja, EstadoPaletizacion
from asignador_v2 import (
    pasada_1_sagrados_perfectos,
    pasada_4_asignacion_preferencias,
    pasada_5_asignacion_forzada,
    pasada_6_balanceo
)


class TestPasada1:
    def test_crear_sagrado_metro(self, palets_metro_vacios, info_modo_holgado):
        producto = Producto(nombre="TEST 40", cantidad_total=40, tipo_caja=TipoCaja.LL_6424)
        productos = [producto]
        productos_restantes = {"TEST 40": 40}
        
        pasada_1_sagrados_perfectos(productos, palets_metro_vacios, productos_restantes, 
                                     info_modo_holgado, es_santander=False)
        
        assert productos_restantes["TEST 40"] == 0
        assert palets_metro_vacios[0].altura_equivalente() == 40.0


class TestPasada4:
    def test_microondas_prefiere_euro(self, palets_mixtos, info_modo_holgado):
        microondas = Producto(nombre="MICROONDAS 6 BOLSAS", cantidad_total=50, tipo_caja=TipoCaja.LL_4310)
        productos = [microondas]
        productos_restantes = {"MICROONDAS 6 BOLSAS": 50}
        
        pasada_4_asignacion_preferencias(productos, palets_mixtos, productos_restantes,
                                          info_modo_holgado)
        
        palet_euro = palets_mixtos[3]
        assert palet_euro.tipo.nombre == "EURO"
        assert len(palet_euro.asignaciones) > 0


class TestPasada5:
    def test_asignar_100_porciento(self, palets_metro_vacios, info_modo_holgado):
        productos = [
            Producto(nombre="PROD1", cantidad_total=30, tipo_caja=TipoCaja.LL_6424),
            Producto(nombre="PROD2", cantidad_total=25, tipo_caja=TipoCaja.LL_6424),
        ]
        productos_restantes = {"PROD1": 30, "PROD2": 25}
        
        pasada_5_asignacion_forzada(productos, palets_metro_vacios, productos_restantes,
                                     info_modo_holgado)
        
        assert productos_restantes["PROD1"] == 0
        assert productos_restantes["PROD2"] == 0
