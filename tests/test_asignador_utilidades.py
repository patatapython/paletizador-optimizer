"""
Tests unitarios para utilidades del asignador_v2
"""
import pytest
from models import Producto, Palet, TipoPalet, TipoCaja
from asignador_v2 import (
    crear_palets,
    detectar_plataforma_santander,
    buscar_palet_vacio,
    calcular_score_unificado
)


class TestCrearPalets:
    """Tests para la función crear_palets()"""
    
    def test_crear_solo_metro(self):
        """Debe crear solo palets METRO"""
        palets = crear_palets(num_metro=5, num_euro=0)
        
        assert len(palets) == 5
        assert all(p.tipo.nombre == "METRO" for p in palets)
        assert [p.id for p in palets] == [1, 2, 3, 4, 5]
    
    def test_crear_solo_euro(self):
        """Debe crear solo palets EURO"""
        palets = crear_palets(num_metro=0, num_euro=3)
        
        assert len(palets) == 3
        assert all(p.tipo.nombre == "EURO" for p in palets)
        assert [p.id for p in palets] == [1, 2, 3]
    
    def test_crear_mixto(self):
        """Debe crear mix de METRO y EURO con IDs consecutivos"""
        palets = crear_palets(num_metro=3, num_euro=2)
        
        assert len(palets) == 5
        assert palets[0].tipo.nombre == "METRO"
        assert palets[1].tipo.nombre == "METRO"
        assert palets[2].tipo.nombre == "METRO"
        assert palets[3].tipo.nombre == "EURO"
        assert palets[4].tipo.nombre == "EURO"
        assert [p.id for p in palets] == [1, 2, 3, 4, 5]
    
    def test_todos_vacios(self):
        """Todos los palets deben estar vacíos inicialmente"""
        palets = crear_palets(num_metro=2, num_euro=1)
        
        for palet in palets:
            assert len(palet.asignaciones) == 0
            assert palet.altura_equivalente() == 0.0


class TestDetectarPlataformaSantander:
    """Tests para la función detectar_plataforma_santander()"""
    
    def test_santander_detectado(self):
        """Debe detectar Santander (0 METRO, >0 EURO)"""
        assert detectar_plataforma_santander(0, 6) == True
        assert detectar_plataforma_santander(0, 1) == True
    
    def test_no_santander_con_metro(self):
        """No debe detectar Santander si hay METRO"""
        assert detectar_plataforma_santander(5, 1) == False
        assert detectar_plataforma_santander(7, 1) == False
        assert detectar_plataforma_santander(1, 0) == False
    
    def test_no_santander_sin_palets(self):
        """No debe detectar Santander si no hay palets EURO"""
        assert detectar_plataforma_santander(0, 0) == False
        assert detectar_plataforma_santander(5, 0) == False


class TestBuscarPaletVacio:
    """Tests para la función buscar_palet_vacio()"""
    
    def test_encontrar_metro_vacio(self, palets_mixtos, productos_basicos):
        """Debe encontrar primer palet METRO vacío"""
        palet = buscar_palet_vacio(palets_mixtos, "METRO")
        
        assert palet is not None
        assert palet.tipo.nombre == "METRO"
        assert len(palet.asignaciones) == 0
        assert palet.id == 1  # Primer METRO
    
    def test_encontrar_euro_vacio(self, palets_mixtos):
        """Debe encontrar primer palet EURO vacío"""
        palet = buscar_palet_vacio(palets_mixtos, "EURO")
        
        assert palet is not None
        assert palet.tipo.nombre == "EURO"
        assert len(palet.asignaciones) == 0
        assert palet.id == 4  # El único EURO
    
    def test_no_encontrar_si_ocupados(self, palets_mixtos, productos_basicos):
        """Debe retornar None si todos están ocupados"""
        # Ocupar todos los METRO
        for palet in palets_mixtos:
            if palet.tipo.nombre == "METRO":
                palet.agregar(productos_basicos[0], 10)
        
        palet = buscar_palet_vacio(palets_mixtos, "METRO")
        assert palet is None
    
    def test_no_encontrar_tipo_inexistente(self, palets_metro_vacios):
        """Debe retornar None si no existe el tipo buscado"""
        palet = buscar_palet_vacio(palets_metro_vacios, "EURO")
        assert palet is None


class TestCalcularScoreUnificado:
    """Tests para la función calcular_score_unificado()"""
    
    def test_score_base_distancia(self, productos_basicos, palets_metro_vacios, info_modo_holgado):
        """Score base debe ser la distancia a altura objetivo"""
        palet = palets_metro_vacios[0]
        producto = productos_basicos[1]  # LAVADA 3 KG
        
        # Asignar 10 cajas = 10 equiv
        score = calcular_score_unificado(palet, producto, 10, 
                                        altura_objetivo=30.0, 
                                        info_modo=info_modo_holgado)
        
        # Score base = |10 - 30| = 20
        assert score >= 20.0
    
    def test_bonus_sagrado_perfecto_metro(self, productos_basicos, palets_metro_vacios, info_modo_holgado):
        """Debe aplicar bonus fuerte si llega a 40 equiv exacto (METRO)"""
        palet = palets_metro_vacios[0]
        producto = productos_basicos[1]  # LAVADA 3 KG (LL_6424)
        
        # Asignar 40 cajas = 40 equiv (SAGRADO PERFECTO)
        score_perfecto = calcular_score_unificado(palet, producto, 40,
                                                  altura_objetivo=40.0,
                                                  info_modo=info_modo_holgado)

        # Una cantidad que NO completa el sagrado, para comparar
        score_normal = calcular_score_unificado(palet, producto, 39,
                                                altura_objetivo=40.0,
                                                info_modo=info_modo_holgado)

        # El bonus multiplica el score por 0.1, asi que el sagrado perfecto debe quedar
        # muy por debajo de una asignacion equivalente que no lo completa.
        # OJO: la altura objetivo real la calcula calcular_altura_objetivo_palet() a partir
        # del palet y del info_modo; el parametro altura_objetivo de la firma NO se usa.
        assert score_perfecto < score_normal
        assert score_perfecto == pytest.approx(score_normal * 0.1, rel=0.5)
    
    def test_penalizacion_particion_ridicula(self, productos_pequenos, palets_metro_vacios, info_modo_holgado):
        """Debe penalizar fuertemente particiones <5 cajas"""
        palet = palets_metro_vacios[0]
        producto = productos_pequenos[0]  # ROJAS, 3 cajas
        
        score = calcular_score_unificado(palet, producto, 3,
                                        altura_objetivo=30.0,
                                        info_modo=info_modo_holgado)
        
        # Penalización +50.0 por partición < 5
        assert score >= 50.0
    
    def test_bonus_microondas_en_euro(self, productos_basicos, palets_euro_vacios, info_modo_holgado):
        """Debe aplicar bonus a MICROONDAS en EURO"""
        palet = palets_euro_vacios[0]
        producto = productos_basicos[2]  # MICROONDAS 6 BOLSAS
        
        score = calcular_score_unificado(palet, producto, 10,
                                        altura_objetivo=30.0,
                                        info_modo=info_modo_holgado)
        
        # Bonus 30%: score *= 0.7
        # Score debe ser menor que sin bonus
        assert score < 30.0  # Con bonus aplicado
    
    def test_penalizacion_exceder_altura_normal(self, productos_basicos, palets_metro_vacios, info_modo_holgado):
        """Debe penalizar fuerte si excede altura normal"""
        palet = palets_metro_vacios[0]
        producto = productos_basicos[1]  # LAVADA 3 KG
        
        # Ya hay 40 equiv en el palet
        palet.agregar(producto, 40, bloquear=False)
        
        # Intentar agregar 10 más = 50 equiv (excede 40)
        score = calcular_score_unificado(palet, producto, 10,
                                        altura_objetivo=40.0,
                                        info_modo=info_modo_holgado)
        
        # Penalización: exceso * 10.0 = 10 * 10 = +100
        assert score >= 100.0
