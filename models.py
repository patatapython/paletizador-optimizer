"""
models.py - Clases base del sistema de paletización
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict


class TipoCaja(Enum):
    """Tipos de cajas IFCO con sus características"""
    # (nombre, largo, ancho, alto, factor, altura_normal_metro, altura_max_metro, altura_normal_euro, altura_max_euro)
    LL_6424 = ("LL 64×24", 600, 400, 240, 1.0, 40, 45, 32, 36)
    LL_6416 = ("LL 64×16", 600, 400, 160, 1.33, 50, 55, 40, 44)
    LL_4314 = ("LL 43×14", 400, 300, 140, 3.0, 120, 130, 96, 104)
    LL_4310 = ("LL 43×10", 400, 300, 100, 4.0, 170, 170, 136, 136)
    
    def __init__(self, nombre, largo, ancho, alto, factor, 
                 altura_normal_metro, altura_max_metro, 
                 altura_normal_euro, altura_max_euro):
        self.nombre_corto = nombre
        self.largo = largo  # mm
        self.ancho = ancho  # mm
        self.alto = alto    # mm
        self.factor_conversion = factor  # Factor para convertir a 6424
        self.altura_normal_metro = altura_normal_metro  # Cajas físicas normales en Metro
        self.altura_max_metro = altura_max_metro  # Cajas físicas máximas en Metro
        self.altura_normal_euro = altura_normal_euro  # Cajas físicas normales en Euro
        self.altura_max_euro = altura_max_euro  # Cajas físicas máximas en Euro
    
    def altura_normal_para_palet(self, tipo_palet) -> int:
        """Retorna la altura normal en cajas físicas para un tipo de palet"""
        from models import TipoPalet
        if tipo_palet == TipoPalet.METRO:
            return self.altura_normal_metro
        else:
            return self.altura_normal_euro
    
    def altura_maxima_para_palet(self, tipo_palet) -> int:
        """Retorna la altura máxima en cajas físicas para un tipo de palet"""
        from models import TipoPalet
        if tipo_palet == TipoPalet.METRO:
            return self.altura_max_metro
        else:
            return self.altura_max_euro
    
    @classmethod
    def desde_nombre(cls, nombre: str):
        """Obtiene TipoCaja desde nombre en CSV"""
        mapeo = {
            "LL 64×24": cls.LL_6424,
            "LL 64×16": cls.LL_6416,
            "LL 43×14": cls.LL_4314,
            "LL 43×10": cls.LL_4310,
        }
        return mapeo.get(nombre)
    
    def es_caja_pequena(self) -> bool:
        """Retorna True si es caja pequeña (43×14 o 43×10)"""
        return self in [TipoCaja.LL_4314, TipoCaja.LL_4310]


class TipoPalet(Enum):
    """Tipos de palets con sus características"""
    METRO = ("METRO", 1200, 1000, 40, 45, 5, 10)
    EURO = ("EURO", 1200, 800, 32, 36, 4, 8)
    
    def __init__(self, nombre, largo, ancho, altura_normal, altura_maxima, 
                 base_grande, base_pequena):
        self.nombre = nombre
        self.largo = largo  # mm
        self.ancho = ancho  # mm
        self.altura_normal = altura_normal  # cajas eq. 6424
        self.altura_maxima = altura_maxima  # cajas eq. 6424
        self.cajas_base_grande = base_grande  # Para 64×24 y 64×16
        self.cajas_base_pequena = base_pequena  # Para 43×14 y 43×10


@dataclass
class Producto:
    """Representa un producto del pedido"""
    nombre: str
    cantidad_total: int
    tipo_caja: TipoCaja

    def __post_init__(self):
        """Valida los datos del producto al crearse"""
        if self.cantidad_total < 0:
            raise ValueError(f"cantidad_total debe ser >= 0, got {self.cantidad_total}")
        if not self.nombre or not self.nombre.strip():
            raise ValueError("nombre no puede estar vacío")

    def __str__(self) -> str:
        """Representación legible del producto"""
        return f"{self.nombre}: {self.cantidad_total} cajas {self.tipo_caja.nombre_corto}"

    def __repr__(self) -> str:
        """Representación técnica del producto para debugging"""
        return f"Producto(nombre='{self.nombre}', cantidad_total={self.cantidad_total}, tipo_caja={self.tipo_caja.nombre_corto})"

    def cajas_equivalentes(self) -> float:
        """Retorna cantidad en cajas equivalentes 6424"""
        return self.cantidad_total / self.tipo_caja.factor_conversion
    
    def altura_mm(self, cantidad: int = None) -> int:
        """Altura en mm para una cantidad de cajas (por defecto, todas)"""
        cant = cantidad if cantidad is not None else self.cantidad_total
        return cant * self.tipo_caja.alto


@dataclass
class AsignacionProducto:
    """Representa la asignación de un producto en un palet"""
    producto: Producto
    cantidad: int  # Cantidad de cajas asignadas
    
    def cajas_equivalentes(self) -> float:
        """Cajas equivalentes 6424 de esta asignación"""
        return self.cantidad / self.producto.tipo_caja.factor_conversion
    
    def altura_mm(self) -> int:
        """Altura en mm de esta asignación"""
        return self.cantidad * self.producto.tipo_caja.alto


@dataclass
class Palet:
    """Representa un palet con sus asignaciones"""
    id: int
    tipo: TipoPalet
    asignaciones: List[AsignacionProducto] = field(default_factory=list)
    productos_bloqueados: List[str] = field(default_factory=list)  # Productos que NO se deben partir

    def __post_init__(self):
        """Valida los datos del palet al crearse"""
        if self.id <= 0:
            raise ValueError(f"id debe ser > 0, got {self.id}")

    def __str__(self) -> str:
        """Representación legible del palet"""
        altura = self.altura_equivalente()
        num_productos = len(set(asig.producto.nombre for asig in self.asignaciones))
        return f"Palet #{self.id} ({self.tipo.nombre}): {altura:.1f} equiv, {num_productos} productos"

    def __repr__(self) -> str:
        """Representación técnica del palet para debugging"""
        return f"Palet(id={self.id}, tipo={self.tipo.nombre}, altura={self.altura_equivalente():.2f}, " \
               f"productos={len(self.asignaciones)}, homogeneo={self.es_homogeneo()})"

    def agregar(self, producto: Producto, cantidad: int, bloquear: bool = False):
        """
        Agrega una asignación de producto al palet.
        
        Args:
            producto: Producto a agregar
            cantidad: Cantidad de cajas
            bloquear: Si True, marca este producto como NO TOCAR para el balanceador
        """
        # Buscar si ya existe asignación de este producto
        for asig in self.asignaciones:
            if asig.producto.nombre == producto.nombre:
                asig.cantidad += cantidad
                if bloquear and producto.nombre not in self.productos_bloqueados:
                    self.productos_bloqueados.append(producto.nombre)
                return
        
        # Si no existe, crear nueva asignación
        self.asignaciones.append(AsignacionProducto(producto, cantidad))
        
        # Marcar como bloqueado si se solicita
        if bloquear and producto.nombre not in self.productos_bloqueados:
            self.productos_bloqueados.append(producto.nombre)
    
    def esta_bloqueado(self, nombre_producto: str) -> bool:
        """Verifica si un producto está bloqueado (NO se debe mover)"""
        return nombre_producto in self.productos_bloqueados
    
    def altura_equivalente(self) -> float:
        """Altura total en cajas equivalentes 6424"""
        return sum(asig.cajas_equivalentes() for asig in self.asignaciones)
    
    def altura_real_mm(self) -> int:
        """Altura real total en mm"""
        return sum(asig.altura_mm() for asig in self.asignaciones)
    
    def total_cajas(self) -> int:
        """Total de cajas físicas (sin equivalencia)"""
        return sum(asig.cantidad for asig in self.asignaciones)
    
    def en_altura_maxima(self) -> bool:
        """Verifica si está en altura máxima"""
        return self.altura_equivalente() > self.tipo.altura_normal
    
    def capacidad_restante_normal(self) -> float:
        """Capacidad restante hasta altura normal (en cajas eq.)"""
        return max(0, self.tipo.altura_normal - self.altura_equivalente())
    
    def capacidad_restante_maxima(self) -> float:
        """Capacidad restante hasta altura máxima (en cajas eq.)"""
        return max(0, self.tipo.altura_maxima - self.altura_equivalente())
    
    def es_homogeneo(self) -> bool:
        """Retorna True si solo tiene un tipo de caja"""
        tipos_unicos = set(asig.producto.tipo_caja for asig in self.asignaciones)
        return len(tipos_unicos) == 1
    
    def clasificacion(self) -> str:
        """Retorna 'HOMOGÉNEO' o 'MIXTO'"""
        return "HOMOGÉNEO" if self.es_homogeneo() else "MIXTO"
    
    def get_productos_por_tipo(self, tipos_caja: List[TipoCaja]) -> List[AsignacionProducto]:
        """Obtiene asignaciones de tipos de caja específicos"""
        return [asig for asig in self.asignaciones 
                if asig.producto.tipo_caja in tipos_caja]
    
    def tiene_producto(self, nombre_producto: str) -> bool:
        """Verifica si el palet tiene un producto específico"""
        return any(asig.producto.nombre == nombre_producto for asig in self.asignaciones)
    
    def cantidad_producto(self, nombre_producto: str) -> int:
        """Retorna cantidad de cajas de un producto específico"""
        for asig in self.asignaciones:
            if asig.producto.nombre == nombre_producto:
                return asig.cantidad
        return 0


@dataclass
class EstadoPaletizacion:
    """Estado completo de la paletización"""
    palets: List[Palet]
    productos: List[Producto]
    productos_restantes: Dict[str, int] = field(default_factory=dict)
    
    def total_cajas_asignadas(self) -> int:
        """Total de cajas asignadas en todos los palets"""
        return sum(p.total_cajas() for p in self.palets)
    
    def total_cajas_pedido(self) -> int:
        """Total de cajas del pedido"""
        return sum(prod.cantidad_total for prod in self.productos)
    
    def altura_promedio(self) -> float:
        """Altura promedio de los palets (en cajas eq.)"""
        if not self.palets:
            return 0
        return sum(p.altura_equivalente() for p in self.palets) / len(self.palets)
    
    def desviacion_estandar(self) -> float:
        """Desviación estándar de alturas (en cajas eq.)"""
        if not self.palets:
            return 0
        
        alturas = [p.altura_equivalente() for p in self.palets]
        promedio = sum(alturas) / len(alturas)
        varianza = sum((h - promedio) ** 2 for h in alturas) / len(alturas)
        return varianza ** 0.5
    
    def productos_partidos(self) -> Dict[str, int]:
        """Retorna dict con productos partidos y en cuántos palets están"""
        particiones = {}
        for producto in self.productos:
            palets_con_producto = sum(1 for p in self.palets 
                                     if p.tiene_producto(producto.nombre))
            if palets_con_producto > 1:
                particiones[producto.nombre] = palets_con_producto
        return particiones
    
    def num_palets_altura_maxima(self) -> int:
        """Número de palets que exceden altura normal"""
        return sum(1 for p in self.palets if p.en_altura_maxima())
    
    def es_valido(self) -> bool:
        """Verifica si el estado es válido (todas las cajas asignadas)"""
        return self.total_cajas_asignadas() == self.total_cajas_pedido()


@dataclass
class InfoModoOperacion:
    """
    Información sobre el modo de operación del sistema de paletización.

    Reemplaza el dict `info_modo` que se usaba anteriormente, proporcionando
    type safety y mejor documentación.

    Attributes:
        modo: Tipo de modo ("HOLGADO", "REMONTADO" o "IMPOSIBLE")
        total_equiv: Total de cajas equivalentes a usar (del sumatorio declarado)
        total_equiv_calculado: Total calculado de los productos
        total_equiv_declarado: Total declarado en el CSV
        capacidad_normal: Capacidad a altura normal
        capacidad_maxima: Capacidad a altura máxima
        num_palets: Número total de palets disponibles
        holgura: Cajas equiv de holgura (si modo HOLGADO)
        exceso: Cajas equiv de exceso (si modo REMONTADO o IMPOSIBLE)
        altura_objetivo_mixtos: Altura objetivo para palets mixtos
        holgura_por_palet: Holgura promedio por palet
        exceso_por_palet: Exceso promedio por palet

    Examples:
        >>> info = InfoModoOperacion(
        ...     modo="HOLGADO",
        ...     total_equiv=350.0,
        ...     total_equiv_calculado=350.0,
        ...     total_equiv_declarado=350.0,
        ...     capacidad_normal=400.0,
        ...     capacidad_maxima=450.0,
        ...     num_palets=10,
        ...     holgura=50.0,
        ...     exceso=0.0,
        ...     altura_objetivo_mixtos=35.0,
        ...     holgura_por_palet=5.0,
        ...     exceso_por_palet=0.0
        ... )
        >>> info.es_holgado()
        True
        >>> info.es_viable()
        True
    """
    modo: str
    total_equiv: float
    total_equiv_calculado: float
    total_equiv_declarado: float
    capacidad_normal: float
    capacidad_maxima: float
    num_palets: int
    holgura: float
    exceso: float
    altura_objetivo_mixtos: float
    holgura_por_palet: float
    exceso_por_palet: float

    def __post_init__(self):
        """Valida los datos del modo de operación al crearse"""
        if self.num_palets <= 0:
            raise ValueError(f"num_palets debe ser > 0, got {self.num_palets}")
        if self.modo not in ["HOLGADO", "REMONTADO", "IMPOSIBLE"]:
            raise ValueError(f"modo inválido: '{self.modo}'. Valores válidos: HOLGADO, REMONTADO, IMPOSIBLE")

    def __str__(self) -> str:
        """Representación legible del modo de operación"""
        if self.es_holgado():
            return f"Modo {self.modo}: {self.holgura:.1f} equiv de holgura ({self.num_palets} palets)"
        elif self.es_remontado():
            return f"Modo {self.modo}: {self.exceso:.1f} equiv de exceso ({self.num_palets} palets)"
        else:
            return f"Modo {self.modo}: EXCEDE capacidad máxima en {self.exceso:.1f} equiv"

    def __repr__(self) -> str:
        """Representación técnica del modo para debugging"""
        return f"InfoModoOperacion(modo='{self.modo}', total_equiv={self.total_equiv:.2f}, " \
               f"num_palets={self.num_palets}, altura_objetivo={self.altura_objetivo_mixtos:.2f})"

    def es_holgado(self) -> bool:
        """Verifica si el modo es HOLGADO"""
        return self.modo == "HOLGADO"

    def es_remontado(self) -> bool:
        """Verifica si el modo es REMONTADO"""
        return self.modo == "REMONTADO"

    def es_imposible(self) -> bool:
        """Verifica si el modo es IMPOSIBLE"""
        return self.modo == "IMPOSIBLE"

    def es_viable(self) -> bool:
        """Verifica si el pedido es viable (no imposible)"""
        return not self.es_imposible()

    def ocupacion_normal_porcentaje(self) -> float:
        """Calcula el porcentaje de ocupación a altura normal"""
        if self.capacidad_normal == 0:
            return 0.0
        return (self.total_equiv / self.capacidad_normal) * 100

    def ocupacion_maxima_porcentaje(self) -> float:
        """Calcula el porcentaje de ocupación a altura máxima"""
        if self.capacidad_maxima == 0:
            return 0.0
        return (self.total_equiv / self.capacidad_maxima) * 100