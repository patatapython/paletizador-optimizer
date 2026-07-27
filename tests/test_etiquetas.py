"""
Tests unitarios para el módulo de etiquetas

Cobertura:
- Config: pesos, validaciones
- Generador: funciones helper, validaciones
- Integración: generación completa (mock)

Versión: 1.0
"""

import pytest
from pathlib import Path
import tempfile
import shutil

# Imports del módulo a testear
from etiquetas.config import (
    PESOS_POR_PRODUCTO,
    PLATAFORMAS,
    DIAS_SEMANA,
    obtener_peso_producto,
    es_boniato,
    validar_dia,
    validar_plataforma
)

from etiquetas.generador import (
    limpiar_nombre_archivo,
    determinar_producto
)


# ============================================================================
# TESTS DE CONFIGURACIÓN
# ============================================================================

class TestConfig:
    """Tests para etiquetas/config.py"""

    def test_pesos_por_producto_no_vacio(self):
        """Verifica que el diccionario de pesos no está vacío"""
        assert len(PESOS_POR_PRODUCTO) > 0
        assert len(PESOS_POR_PRODUCTO) >= 20  # Al menos 20 productos

    def test_plataformas_validas(self):
        """Verifica que las plataformas están bien definidas"""
        assert len(PLATAFORMAS) == 7
        assert "CATALUÑA" in PLATAFORMAS
        assert "SUR" in PLATAFORMAS
        assert "MADRID" in PLATAFORMAS

    def test_dias_semana_validos(self):
        """Verifica que los días están bien definidos"""
        assert len(DIAS_SEMANA) == 7
        assert "LUNES" in DIAS_SEMANA
        assert "DOMINGO" in DIAS_SEMANA

    def test_obtener_peso_producto_existente(self):
        """Test obtener peso de producto que existe en diccionario"""
        peso = obtener_peso_producto("LAVADA 3 KG")
        assert peso == 21

        peso = obtener_peso_producto("MICROONDAS 6 BOLSAS")
        assert peso == 2.4

    def test_obtener_peso_producto_normalizado(self):
        """Test que normaliza espacios y mayúsculas"""
        peso1 = obtener_peso_producto("LAVADA 3 KG")
        peso2 = obtener_peso_producto("  lavada  3  kg  ")
        assert peso1 == peso2

    def test_obtener_peso_producto_inexistente(self):
        """Test producto que no existe (debería retornar 0)"""
        peso = obtener_peso_producto("PRODUCTO INEXISTENTE")
        assert peso == 0

    def test_obtener_peso_producto_extrae_del_nombre(self):
        """Test que extrae peso del nombre si no está en diccionario"""
        # Esto es una funcionalidad del sistema: si el producto no está
        # en el diccionario, intenta extraer el peso del nombre
        peso = obtener_peso_producto("PATATA NUEVA 5 KG")
        assert peso == 5.0

    def test_es_boniato_positivo(self):
        """Test detección de boniato (positivo)"""
        assert es_boniato("BONIATO 6 KGS GRANEL") == True
        assert es_boniato("BONIATOS MICROONDAS") == True
        assert es_boniato("boniato 3 kg") == True

    def test_es_boniato_negativo(self):
        """Test detección de boniato (negativo)"""
        assert es_boniato("LAVADA 3 KG") == False
        assert es_boniato("PATATA NUEVA") == False
        assert es_boniato("MICROONDAS 6 BOLSAS") == False

    def test_validar_dia_valido(self):
        """Test validación de día válido"""
        assert validar_dia("LUNES") == True
        assert validar_dia("SÁBADO") == True
        assert validar_dia("DOMINGO") == True

    def test_validar_dia_invalido(self):
        """Test validación de día inválido"""
        assert validar_dia("INVALID") == False
        assert validar_dia("") == False
        assert validar_dia("lunes") == False  # Debe ser mayúsculas

    def test_validar_plataforma_valida(self):
        """Test validación de plataforma válida"""
        assert validar_plataforma("CATALUÑA") == True
        assert validar_plataforma("SUR") == True
        assert validar_plataforma("MADRID") == True

    def test_validar_plataforma_invalida(self):
        """Test validación de plataforma inválida"""
        assert validar_plataforma("INVALID") == False
        assert validar_plataforma("") == False
        assert validar_plataforma("madrid") == False  # Debe ser mayúsculas


# ============================================================================
# TESTS DE GENERADOR (funciones helper)
# ============================================================================

class TestGeneradorHelpers:
    """Tests para funciones helper de generador.py"""

    def test_limpiar_nombre_archivo_basico(self):
        """Test limpieza básica de nombre"""
        limpio = limpiar_nombre_archivo("LAVADA 3 KG")
        assert limpio == "LAVADA_3_KG"

    def test_limpiar_nombre_archivo_caracteres_especiales(self):
        """Test limpieza de caracteres especiales"""
        limpio = limpiar_nombre_archivo("LAVADA / CAJA: 2,5 KG")
        assert "/" not in limpio
        assert ":" not in limpio
        assert "," not in limpio

    def test_limpiar_nombre_archivo_espacios_multiples(self):
        """Test limpieza de espacios múltiples"""
        limpio = limpiar_nombre_archivo("LAVADA    3    KG")
        assert "LAVADA_3_KG" == limpio

    def test_determinar_producto_patata(self):
        """Test determinar producto (patata)"""
        assert determinar_producto("LAVADA 3 KG") == "PATATA"
        assert determinar_producto("MICROONDAS 6 BOLSAS") == "PATATA"

    def test_determinar_producto_boniato(self):
        """Test determinar producto (boniato)"""
        assert determinar_producto("BONIATO 6 KGS GRANEL") == "BONIATO"
        assert determinar_producto("BONIATOS MICROONDAS") == "BONIATO"


# ============================================================================
# TESTS DE INTEGRACIÓN (requieren módulos completos)
# ============================================================================

class TestGeneradorIntegracion:
    """Tests de integración del generador"""

    @pytest.fixture
    def estado_mock(self):
        """Crea un estado de paletización mock para testing"""
        from models import EstadoPaletizacion, Palet, TipoPalet, Producto, TipoCaja, AsignacionProducto

        # Crear tipos
        tipo_metro = TipoPalet.METRO
        tipo_caja = TipoCaja.LL_6424

        # Crear productos
        producto1 = Producto(
            nombre="LAVADA 3 KG",
            cantidad_total=40,
            tipo_caja=tipo_caja
        )
        producto2 = Producto(
            nombre="MICROONDAS 6 BOLSAS",
            cantidad_total=20,
            tipo_caja=TipoCaja.LL_4310
        )

        # Crear palet con asignaciones
        palet = Palet(id=1, tipo=tipo_metro)
        palet.asignaciones = [
            AsignacionProducto(producto=producto1, cantidad=40),
            AsignacionProducto(producto=producto2, cantidad=20)
        ]

        # Crear estado
        estado = EstadoPaletizacion(
            productos=[producto1, producto2],
            palets=[palet]
        )

        return estado

    def test_validacion_dia_invalido(self, estado_mock):
        """Test que valida día inválido"""
        from etiquetas.generador import generar_etiquetas_desde_estado

        with pytest.raises(ValueError, match="Día inválido"):
            generar_etiquetas_desde_estado(
                estado_mock,
                "INVALID_DAY",
                "CATALUÑA"
            )

    def test_validacion_plataforma_invalida(self, estado_mock):
        """Test que valida plataforma inválida"""
        from etiquetas.generador import generar_etiquetas_desde_estado

        with pytest.raises(ValueError, match="Plataforma inválida"):
            generar_etiquetas_desde_estado(
                estado_mock,
                "LUNES",
                "INVALID_PLATFORM"
            )

    def test_validacion_estado_vacio(self):
        """Test que valida estado vacío"""
        from etiquetas.generador import generar_etiquetas_desde_estado
        from models import EstadoPaletizacion

        estado_vacio = EstadoPaletizacion(productos=[], palets=[])

        with pytest.raises(ValueError, match="Estado de paletización vacío"):
            generar_etiquetas_desde_estado(
                estado_vacio,
                "LUNES",
                "CATALUÑA"
            )

    def test_generacion_completa_mock(self, estado_mock):
        """Test generación completa con estado mock"""
        from etiquetas.generador import generar_etiquetas_desde_estado

        # Crear carpeta temporal
        with tempfile.TemporaryDirectory() as tmpdir:
            carpeta_salida = Path(tmpdir) / "etiquetas_test"

            # Generar etiquetas
            num, carpeta = generar_etiquetas_desde_estado(
                estado_mock,
                "LUNES",
                "CATALUÑA",
                carpeta_salida=carpeta_salida
            )

            # Verificaciones
            assert num == 2  # 2 productos en el palet
            assert carpeta.exists()

            # Las etiquetas se agrupan en un unico PDF por pedido, no un fichero por etiqueta
            pdfs = list(carpeta.glob("*.pdf"))
            assert len(pdfs) == 1


# ============================================================================
# TESTS DE TEMPLATE
# ============================================================================

class TestTemplate:
    """Tests relacionados con el template HTML"""

    def test_template_existe(self):
        """Verifica que el template existe"""
        from etiquetas.generador import TEMPLATE_DIR, TEMPLATE_FILE

        template_path = TEMPLATE_DIR / TEMPLATE_FILE
        assert template_path.exists(), f"Template no encontrado: {template_path}"

    def test_template_carga_correctamente(self):
        """Test que el template carga sin errores"""
        from etiquetas.generador import cargar_template_jinja2

        template = cargar_template_jinja2()
        assert template is not None

    def test_template_renderiza_con_datos(self):
        """Test que el template renderiza correctamente"""
        from etiquetas.generador import cargar_template_jinja2

        template = cargar_template_jinja2()

        html = template.render(
            variedad="LAVADA 3 KG",
            bultos=40,
            peso_neto="840.0 kg",
            tipo_palet="M",
            producto="PATATA",
            plataforma="CATALUÑA",
            dia="LUNES"
        )

        # Verificar que contiene los datos
        assert "LAVADA 3 KG" in html
        assert "40" in html
        assert "840.0 kg" in html
        assert "CATALUÑA" in html
        assert "LUNES" in html


# ============================================================================
# EJECUCIÓN DE TESTS
# ============================================================================

if __name__ == "__main__":
    # Ejecutar tests con pytest
    pytest.main([__file__, "-v", "--tb=short"])
