"""
Tests para calculador.py - Cálculos, capacidades y modos de operación
"""

import unittest
from models import Producto, TipoCaja, TipoPalet, Palet, InfoModoOperacion
from calculador import (
    calcular_capacidad_total,
    calcular_altura_objetivo,
    calcular_modo_operacion,
    calcular_score_palet,
    ordenar_productos_por_prioridad,
    calcular_mejora_balanceo
)


class TestCalcularCapacidad(unittest.TestCase):
    """Tests para cálculo de capacidades"""

    def test_capacidad_normal_solo_metro(self):
        """Verifica capacidad normal con solo palets Metro"""
        capacidad = calcular_capacidad_total(
            num_palets_metro=10,
            num_palets_euro=0,
            usar_altura_maxima=False
        )
        self.assertEqual(capacidad, 400.0)  # 10 * 40

    def test_capacidad_normal_solo_euro(self):
        """Verifica capacidad normal con solo palets Euro"""
        capacidad = calcular_capacidad_total(
            num_palets_metro=0,
            num_palets_euro=10,
            usar_altura_maxima=False
        )
        self.assertEqual(capacidad, 320.0)  # 10 * 32

    def test_capacidad_normal_mixto(self):
        """Verifica capacidad normal con palets mixtos"""
        capacidad = calcular_capacidad_total(
            num_palets_metro=5,
            num_palets_euro=5,
            usar_altura_maxima=False
        )
        self.assertEqual(capacidad, 360.0)  # (5 * 40) + (5 * 32)

    def test_capacidad_maxima_mixto(self):
        """Verifica capacidad máxima con palets mixtos"""
        capacidad = calcular_capacidad_total(
            num_palets_metro=5,
            num_palets_euro=5,
            usar_altura_maxima=True
        )
        self.assertEqual(capacidad, 405.0)  # (5 * 45) + (5 * 36)


class TestCalcularAlturaObjetivo(unittest.TestCase):
    """Tests para cálculo de altura objetivo"""

    def test_altura_objetivo_basico(self):
        """Verifica cálculo de altura objetivo básico"""
        productos = [
            Producto("P1", 100, TipoCaja.LL_6424),  # 100 equiv
            Producto("P2", 100, TipoCaja.LL_6424),  # 100 equiv
        ]

        altura = calcular_altura_objetivo(
            productos=productos,
            num_palets_metro=5,
            num_palets_euro=0
        )

        self.assertEqual(altura, 40.0)  # 200 equiv / 5 palets

    def test_altura_objetivo_con_factores_conversion(self):
        """Verifica altura objetivo con diferentes factores de conversión"""
        productos = [
            Producto("P1", 100, TipoCaja.LL_6424),  # 100 / 1.0 = 100 equiv
            Producto("P2", 100, TipoCaja.LL_4310),  # 100 / 4.0 = 25 equiv
        ]

        altura = calcular_altura_objetivo(
            productos=productos,
            num_palets_metro=5,
            num_palets_euro=0
        )

        self.assertEqual(altura, 25.0)  # 125 equiv / 5 palets


class TestCalcularModoOperacion(unittest.TestCase):
    """Tests para determinación del modo de operación"""

    def test_modo_holgado(self):
        """Verifica detección de modo HOLGADO"""
        productos = [
            Producto("P1", 100, TipoCaja.LL_6424),  # 100 equiv
            Producto("P2", 100, TipoCaja.LL_6424),  # 100 equiv
        ]

        info = calcular_modo_operacion(
            productos=productos,
            num_palets_metro=10,  # Capacidad: 400
            num_palets_euro=0,
            sumatorio_declarado=200.0
        )

        self.assertEqual(info.modo, "HOLGADO")
        self.assertTrue(info.es_holgado())
        self.assertEqual(info.holgura, 200.0)  # 400 - 200
        self.assertEqual(info.exceso, 0.0)

    def test_modo_remontado(self):
        """Verifica detección de modo REMONTADO"""
        productos = [
            Producto("P1", 250, TipoCaja.LL_6424),  # 250 equiv
            Producto("P2", 200, TipoCaja.LL_6424),  # 200 equiv
        ]

        info = calcular_modo_operacion(
            productos=productos,
            num_palets_metro=10,  # Capacidad normal: 400, máxima: 450
            num_palets_euro=0,
            sumatorio_declarado=450.0
        )

        self.assertEqual(info.modo, "REMONTADO")
        self.assertTrue(info.es_remontado())
        self.assertEqual(info.holgura, 0.0)
        self.assertEqual(info.exceso, 50.0)  # 450 - 400

    def test_modo_imposible(self):
        """Verifica detección de modo IMPOSIBLE"""
        productos = [
            Producto("P1", 300, TipoCaja.LL_6424),  # 300 equiv
            Producto("P2", 300, TipoCaja.LL_6424),  # 300 equiv
        ]

        info = calcular_modo_operacion(
            productos=productos,
            num_palets_metro=10,  # Capacidad máxima: 450
            num_palets_euro=0,
            sumatorio_declarado=600.0  # Excede capacidad máxima
        )

        self.assertEqual(info.modo, "IMPOSIBLE")
        self.assertTrue(info.es_imposible())
        self.assertFalse(info.es_viable())
        self.assertEqual(info.exceso, 150.0)  # 600 - 450

    def test_modo_con_euros_y_metros(self):
        """Verifica cálculo con palets mixtos"""
        productos = [
            Producto("P1", 150, TipoCaja.LL_6424),
        ]

        info = calcular_modo_operacion(
            productos=productos,
            num_palets_metro=2,  # Cap normal: 80
            num_palets_euro=2,   # Cap normal: 64
            sumatorio_declarado=150.0
        )

        self.assertEqual(info.capacidad_normal, 144.0)  # (2*40) + (2*32)
        self.assertEqual(info.capacidad_maxima, 162.0)  # (2*45) + (2*36)
        self.assertEqual(info.modo, "REMONTADO")
        self.assertAlmostEqual(info.exceso, 6.0, places=1)


class TestOrdenarProductos(unittest.TestCase):
    """Tests para ordenación de productos por prioridad"""

    def test_ordenar_por_cantidad_equiv(self):
        """Verifica que ordena por cantidad equivalente descendente"""
        p1 = Producto("P1", 100, TipoCaja.LL_6424)  # 100 equiv
        p2 = Producto("P2", 200, TipoCaja.LL_6424)  # 200 equiv
        p3 = Producto("P3", 50, TipoCaja.LL_6424)   # 50 equiv

        ordenados = ordenar_productos_por_prioridad([p1, p2, p3])

        self.assertEqual(ordenados[0].nombre, "P2")  # Mayor cantidad
        self.assertEqual(ordenados[1].nombre, "P1")
        self.assertEqual(ordenados[2].nombre, "P3")  # Menor cantidad

    def test_ordenar_por_factor_conversion(self):
        """Verifica que cajas grandes tienen prioridad"""
        p1 = Producto("P1", 100, TipoCaja.LL_6424)  # factor 1.0
        p2 = Producto("P2", 100, TipoCaja.LL_4310)  # factor 4.0

        ordenados = ordenar_productos_por_prioridad([p1, p2])

        # P1 tiene mayor equiv (100 vs 25), va primero
        self.assertEqual(ordenados[0].nombre, "P1")


class TestCalcularScore(unittest.TestCase):
    """Tests para cálculo de score de asignación"""

    def test_score_basico(self):
        """Verifica cálculo de score básico"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        producto = Producto("TEST", 100, TipoCaja.LL_6424)

        score = calcular_score_palet(
            palet=palet,
            producto=producto,
            altura_objetivo=40.0
        )

        # Palet vacío + 100 equiv = muy lejos del objetivo 40
        # Score debe reflejar esta desviación
        self.assertGreater(score, 0)

    def test_score_con_penalizacion_altura_maxima(self):
        """Verifica que penaliza exceder altura normal"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        prod_existente = Producto("EXISTENTE", 350, TipoCaja.LL_6424)
        palet.agregar(prod_existente, 350)  # Altura: 350 equiv

        producto_nuevo = Producto("NUEVO", 100, TipoCaja.LL_6424)

        score = calcular_score_palet(
            palet=palet,
            producto=producto_nuevo,
            altura_objetivo=40.0
        )

        # Debe tener penalización alta por exceder 40
        self.assertGreater(score, 1000)  # Penalización fuerte


class TestCalcularMejoraBalanceo(unittest.TestCase):
    """Tests para cálculo de mejora en balanceo"""

    def test_mejora_positiva(self):
        """Verifica que detecta mejora positiva"""
        # Antes: un palet a 50, otro a 30 (promedio 40)
        # Después: ambos a 40
        mejora = calcular_mejora_balanceo(
            altura_origen_antes=50.0,
            altura_destino_antes=30.0,
            altura_origen_despues=40.0,
            altura_destino_despues=40.0,
            altura_objetivo_origen=40.0
        )

        self.assertGreater(mejora, 0)  # Hay mejora

    def test_sin_mejora(self):
        """Verifica cuando no hay mejora"""
        # Transferencia que empeora el balance
        mejora = calcular_mejora_balanceo(
            altura_origen_antes=40.0,
            altura_destino_antes=40.0,
            altura_origen_despues=50.0,
            altura_destino_despues=30.0,
            altura_objetivo_origen=40.0
        )

        self.assertLess(mejora, 0)  # Empeora


if __name__ == '__main__':
    unittest.main()
