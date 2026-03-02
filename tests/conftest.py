"""
Configuración y fixtures compartidos para pytest
"""
import pytest
from models import Producto, Palet, TipoPalet, TipoCaja, InfoModoOperacion


@pytest.fixture
def productos_basicos():
    """Fixture: productos básicos para testing"""
    return [
        Producto(nombre="LAVADA 65/80 6 KGS", cantidad_total=120, tipo_caja=TipoCaja.LL_4314),
        Producto(nombre="LAVADA 3 KG", cantidad_total=40, tipo_caja=TipoCaja.LL_6424),
        Producto(nombre="MICROONDAS 6 BOLSAS", cantidad_total=82, tipo_caja=TipoCaja.LL_4310),
    ]


@pytest.fixture
def productos_pequenos():
    """Fixture: productos con cantidades pequeñas (<5 cajas)"""
    return [
        Producto(nombre="ROJAS", cantidad_total=3, tipo_caja=TipoCaja.LL_6424),
        Producto(nombre="AGRIA FREIR", cantidad_total=4, tipo_caja=TipoCaja.LL_6424),
        Producto(nombre="ECOLOGICA", cantidad_total=2, tipo_caja=TipoCaja.LL_6416),
    ]


@pytest.fixture
def palets_metro_vacios():
    """Fixture: 5 palets METRO vacíos"""
    return [Palet(id=i+1, tipo=TipoPalet.METRO) for i in range(5)]


@pytest.fixture
def palets_euro_vacios():
    """Fixture: 3 palets EURO vacíos"""
    return [Palet(id=i+1, tipo=TipoPalet.EURO) for i in range(3)]


@pytest.fixture
def palets_mixtos():
    """Fixture: mix de palets METRO y EURO"""
    palets = [Palet(id=i+1, tipo=TipoPalet.METRO) for i in range(3)]
    palets.append(Palet(id=4, tipo=TipoPalet.EURO))
    return palets


@pytest.fixture
def info_modo_holgado():
    """Fixture: InfoModoOperacion en modo HOLGADO"""
    return InfoModoOperacion(
        modo="HOLGADO",
        total_equiv=150.0,
        total_equiv_calculado=150.0,
        total_equiv_declarado=150.0,
        capacidad_normal=200.0,
        capacidad_maxima=225.0,
        num_palets=5,
        holgura=50.0,
        exceso=0.0,
        altura_objetivo_mixtos=30.0,
        holgura_por_palet=10.0,
        exceso_por_palet=0.0
    )


@pytest.fixture
def info_modo_remontado():
    """Fixture: InfoModoOperacion en modo REMONTADO"""
    return InfoModoOperacion(
        modo="REMONTADO",
        total_equiv=210.0,
        total_equiv_calculado=210.0,
        total_equiv_declarado=210.0,
        capacidad_normal=200.0,
        capacidad_maxima=225.0,
        num_palets=5,
        holgura=0.0,
        exceso=10.0,
        altura_objetivo_mixtos=42.0,
        holgura_por_palet=0.0,
        exceso_por_palet=2.0
    )


@pytest.fixture
def productos_restantes_basicos(productos_basicos):
    """Fixture: dict de productos restantes"""
    return {p.nombre: p.cantidad_total for p in productos_basicos}
