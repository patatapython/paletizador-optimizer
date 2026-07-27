"""
Tests para models.py - Dataclasses y modelos del dominio
"""

import unittest
from models import (
    TipoCaja, TipoPalet, Producto, Palet,
    AsignacionProducto, EstadoPaletizacion, InfoModoOperacion
)


class TestTipoCaja(unittest.TestCase):
    """Tests para TipoCaja enum"""

    def test_tipos_caja_basicos(self):
        """Verifica que los tipos de caja existen"""
        self.assertIsNotNone(TipoCaja.LL_6424)
        self.assertIsNotNone(TipoCaja.LL_6416)
        self.assertIsNotNone(TipoCaja.LL_4314)
        self.assertIsNotNone(TipoCaja.LL_4310)

    def test_factores_conversion(self):
        """Verifica factores de conversión correctos"""
        self.assertEqual(TipoCaja.LL_6424.factor_conversion, 1.0)
        self.assertEqual(TipoCaja.LL_6416.factor_conversion, 1.33)
        self.assertEqual(TipoCaja.LL_4314.factor_conversion, 3.0)
        self.assertEqual(TipoCaja.LL_4310.factor_conversion, 4.0)

    def test_es_caja_pequena(self):
        """Verifica identificación de cajas pequeñas"""
        self.assertFalse(TipoCaja.LL_6424.es_caja_pequena())
        self.assertFalse(TipoCaja.LL_6416.es_caja_pequena())
        self.assertTrue(TipoCaja.LL_4314.es_caja_pequena())
        self.assertTrue(TipoCaja.LL_4310.es_caja_pequena())

    def test_desde_nombre(self):
        """Verifica parseo desde nombre"""
        self.assertEqual(TipoCaja.desde_nombre("LL 64×24"), TipoCaja.LL_6424)
        self.assertEqual(TipoCaja.desde_nombre("LL 64×16"), TipoCaja.LL_6416)
        self.assertEqual(TipoCaja.desde_nombre("LL 43×14"), TipoCaja.LL_4314)
        self.assertEqual(TipoCaja.desde_nombre("LL 43×10"), TipoCaja.LL_4310)
        self.assertIsNone(TipoCaja.desde_nombre("INVALIDO"))


class TestProducto(unittest.TestCase):
    """Tests para Producto dataclass"""

    def test_crear_producto_valido(self):
        """Verifica creación de producto válido"""
        prod = Producto(
            nombre="TEST",
            cantidad_total=100,
            tipo_caja=TipoCaja.LL_6424
        )
        self.assertEqual(prod.nombre, "TEST")
        self.assertEqual(prod.cantidad_total, 100)
        self.assertEqual(prod.tipo_caja, TipoCaja.LL_6424)

    def test_validacion_cantidad_negativa(self):
        """Verifica que rechaza cantidad negativa"""
        with self.assertRaises(ValueError):
            Producto(
                nombre="TEST",
                cantidad_total=-10,
                tipo_caja=TipoCaja.LL_6424
            )

    def test_validacion_nombre_vacio(self):
        """Verifica que rechaza nombre vacío"""
        with self.assertRaises(ValueError):
            Producto(
                nombre="",
                cantidad_total=100,
                tipo_caja=TipoCaja.LL_6424
            )

    def test_cajas_equivalentes(self):
        """Verifica cálculo de cajas equivalentes"""
        prod1 = Producto("TEST", 100, TipoCaja.LL_6424)
        self.assertEqual(prod1.cajas_equivalentes(), 100.0)

        prod2 = Producto("TEST", 100, TipoCaja.LL_4310)
        self.assertEqual(prod2.cajas_equivalentes(), 25.0)  # 100 / 4.0

    def test_str_repr(self):
        """Verifica representaciones string"""
        prod = Producto("TEST PRODUCTO", 50, TipoCaja.LL_6424)
        str_repr = str(prod)
        repr_repr = repr(prod)

        self.assertIn("TEST PRODUCTO", str_repr)
        self.assertIn("50", str_repr)
        self.assertIn("nombre='TEST PRODUCTO'", repr_repr)


class TestPalet(unittest.TestCase):
    """Tests para Palet dataclass"""

    def test_crear_palet_valido(self):
        """Verifica creación de palet válido"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        self.assertEqual(palet.id, 1)
        self.assertEqual(palet.tipo, TipoPalet.METRO)
        self.assertEqual(len(palet.asignaciones), 0)

    def test_validacion_id_invalido(self):
        """Verifica que rechaza ID <= 0"""
        with self.assertRaises(ValueError):
            Palet(id=0, tipo=TipoPalet.METRO)

        with self.assertRaises(ValueError):
            Palet(id=-1, tipo=TipoPalet.METRO)

    def test_agregar_producto(self):
        """Verifica agregar producto a palet"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        prod = Producto("TEST", 100, TipoCaja.LL_6424)

        palet.agregar(prod, 50)

        self.assertEqual(len(palet.asignaciones), 1)
        self.assertEqual(palet.asignaciones[0].cantidad, 50)
        self.assertEqual(palet.total_cajas(), 50)

    def test_agregar_mismo_producto_dos_veces(self):
        """Verifica que suma cantidades del mismo producto"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        prod = Producto("TEST", 100, TipoCaja.LL_6424)

        palet.agregar(prod, 30)
        palet.agregar(prod, 20)

        self.assertEqual(len(palet.asignaciones), 1)  # Solo 1 asignación
        self.assertEqual(palet.asignaciones[0].cantidad, 50)  # 30 + 20

    def test_altura_equivalente(self):
        """Verifica cálculo de altura equivalente"""
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        prod1 = Producto("P1", 100, TipoCaja.LL_6424)
        prod2 = Producto("P2", 100, TipoCaja.LL_6416)

        palet.agregar(prod1, 100)  # 100 / 1.0 = 100 equiv
        palet.agregar(prod2, 100)  # 100 / 1.33 = 75.19 equiv

        altura = palet.altura_equivalente()
        self.assertAlmostEqual(altura, 175.19, places=1)

    def test_es_homogeneo(self):
        """Verifica detección de palet homogéneo.

        Homogéneo se define por TIPO DE CAJA, no por producto: dos referencias
        distintas que comparten formato de caja siguen formando un palet homogéneo.
        Un palet vacío no tiene ningún tipo, así que no es homogéneo; los llamadores
        que necesitan tratarlo aparte lo hacen de forma explícita
        (ver calcular_score_unificado: `palet.es_homogeneo() or len(palet.asignaciones) == 0`).
        """
        palet = Palet(id=1, tipo=TipoPalet.METRO)
        prod1 = Producto("P1", 100, TipoCaja.LL_6424)
        prod2 = Producto("P2", 100, TipoCaja.LL_6424)
        prod_otra_caja = Producto("P3", 100, TipoCaja.LL_4314)

        # Vacío -> sin tipos de caja, no homogéneo
        self.assertFalse(palet.es_homogeneo())

        # 1 producto -> homogéneo
        palet.agregar(prod1, 50)
        self.assertTrue(palet.es_homogeneo())

        # 2 productos con el MISMO tipo de caja -> sigue siendo homogéneo
        palet.agregar(prod2, 30)
        self.assertTrue(palet.es_homogeneo())

        # Un producto con OTRO tipo de caja -> mixto
        palet.agregar(prod_otra_caja, 10)
        self.assertFalse(palet.es_homogeneo())


class TestInfoModoOperacion(unittest.TestCase):
    """Tests para InfoModoOperacion dataclass"""

    def test_crear_modo_holgado(self):
        """Verifica creación de modo HOLGADO"""
        info = InfoModoOperacion(
            modo="HOLGADO",
            total_equiv=350.0,
            total_equiv_calculado=350.0,
            total_equiv_declarado=350.0,
            capacidad_normal=400.0,
            capacidad_maxima=450.0,
            num_palets=10,
            holgura=50.0,
            exceso=0.0,
            altura_objetivo_mixtos=35.0,
            holgura_por_palet=5.0,
            exceso_por_palet=0.0
        )

        self.assertTrue(info.es_holgado())
        self.assertFalse(info.es_remontado())
        self.assertFalse(info.es_imposible())
        self.assertTrue(info.es_viable())

    def test_crear_modo_remontado(self):
        """Verifica creación de modo REMONTADO"""
        info = InfoModoOperacion(
            modo="REMONTADO",
            total_equiv=420.0,
            total_equiv_calculado=420.0,
            total_equiv_declarado=420.0,
            capacidad_normal=400.0,
            capacidad_maxima=450.0,
            num_palets=10,
            holgura=0.0,
            exceso=20.0,
            altura_objetivo_mixtos=42.0,
            holgura_por_palet=0.0,
            exceso_por_palet=2.0
        )

        self.assertFalse(info.es_holgado())
        self.assertTrue(info.es_remontado())
        self.assertFalse(info.es_imposible())
        self.assertTrue(info.es_viable())

    def test_validacion_modo_invalido(self):
        """Verifica que rechaza modo inválido"""
        with self.assertRaises(ValueError):
            InfoModoOperacion(
                modo="INVALIDO",
                total_equiv=350.0,
                total_equiv_calculado=350.0,
                total_equiv_declarado=350.0,
                capacidad_normal=400.0,
                capacidad_maxima=450.0,
                num_palets=10,
                holgura=50.0,
                exceso=0.0,
                altura_objetivo_mixtos=35.0,
                holgura_por_palet=5.0,
                exceso_por_palet=0.0
            )

    def test_validacion_num_palets_invalido(self):
        """Verifica que rechaza num_palets <= 0"""
        with self.assertRaises(ValueError):
            InfoModoOperacion(
                modo="HOLGADO",
                total_equiv=350.0,
                total_equiv_calculado=350.0,
                total_equiv_declarado=350.0,
                capacidad_normal=400.0,
                capacidad_maxima=450.0,
                num_palets=0,  # INVÁLIDO
                holgura=50.0,
                exceso=0.0,
                altura_objetivo_mixtos=35.0,
                holgura_por_palet=5.0,
                exceso_por_palet=0.0
            )


class TestEstadoPaletizacion(unittest.TestCase):
    """Tests para EstadoPaletizacion"""

    def test_estado_vacio(self):
        """Verifica estado vacío"""
        estado = EstadoPaletizacion(palets=[], productos=[])
        self.assertEqual(estado.total_cajas_asignadas(), 0)
        self.assertEqual(estado.total_cajas_pedido(), 0)
        self.assertTrue(estado.es_valido())

    def test_altura_promedio(self):
        """Verifica cálculo de altura promedio"""
        p1 = Palet(id=1, tipo=TipoPalet.METRO)
        p2 = Palet(id=2, tipo=TipoPalet.METRO)

        prod = Producto("TEST", 200, TipoCaja.LL_6424)
        p1.agregar(prod, 100)  # 100 equiv
        p2.agregar(prod, 50)   # 50 equiv

        estado = EstadoPaletizacion(palets=[p1, p2], productos=[prod])
        promedio = estado.altura_promedio()

        self.assertAlmostEqual(promedio, 75.0, places=1)  # (100 + 50) / 2


if __name__ == '__main__':
    unittest.main()
