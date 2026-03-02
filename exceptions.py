"""
exceptions.py - Excepciones personalizadas del sistema de paletización

Define una jerarquía de excepciones específicas del dominio para
mejorar el manejo de errores y facilitar el debugging.
"""


class PaletizacionError(Exception):
    """Excepción base para todos los errores del sistema de paletización"""
    pass


class DatosInvalidosError(PaletizacionError):
    """Se levanta cuando los datos de entrada son inválidos"""
    def __init__(self, mensaje: str, detalles: str = None):
        self.mensaje = mensaje
        self.detalles = detalles
        super().__init__(f"{mensaje}" + (f": {detalles}" if detalles else ""))


class ArchivoCSVError(PaletizacionError):
    """Se levanta cuando hay problemas al cargar o parsear el archivo CSV"""
    def __init__(self, ruta: str, razon: str):
        self.ruta = ruta
        self.razon = razon
        super().__init__(f"Error al cargar CSV '{ruta}': {razon}")


class PedidoImposibleError(PaletizacionError):
    """Se levanta cuando el pedido no cabe en los palets disponibles"""
    def __init__(self, total_equiv: float, capacidad_maxima: float, exceso: float):
        self.total_equiv = total_equiv
        self.capacidad_maxima = capacidad_maxima
        self.exceso = exceso
        super().__init__(
            f"Pedido imposible: {total_equiv:.2f} cajas equiv. excede capacidad "
            f"máxima de {capacidad_maxima:.2f} por {exceso:.2f} cajas"
        )


class AsignacionIncompletaError(PaletizacionError):
    """Se levanta cuando el algoritmo no logra asignar todas las cajas"""
    def __init__(self, cajas_asignadas: int, cajas_pedido: int):
        self.cajas_asignadas = cajas_asignadas
        self.cajas_pedido = cajas_pedido
        faltantes = cajas_pedido - cajas_asignadas
        super().__init__(
            f"Asignación incompleta: {cajas_asignadas}/{cajas_pedido} cajas "
            f"asignadas (faltan {faltantes})"
        )


class ValidacionError(PaletizacionError):
    """Se levanta cuando falla la validación de datos"""
    def __init__(self, campo: str, valor, razon: str):
        self.campo = campo
        self.valor = valor
        self.razon = razon
        super().__init__(f"Validación fallida para '{campo}' = {valor}: {razon}")


class TipoCajaInvalidoError(PaletizacionError):
    """Se levanta cuando se encuentra un tipo de caja desconocido"""
    def __init__(self, tipo_str: str):
        self.tipo_str = tipo_str
        super().__init__(
            f"Tipo de caja inválido: '{tipo_str}'. "
            f"Tipos válidos: LL 64×24, LL 64×16, LL 43×14, LL 43×10"
        )


class BalanceoError(PaletizacionError):
    """Se levanta cuando el balanceo produce un estado inválido"""
    def __init__(self, razon: str):
        self.razon = razon
        super().__init__(f"Error durante el balanceo: {razon}")
