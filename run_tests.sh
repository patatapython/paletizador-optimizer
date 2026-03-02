#!/bin/bash

echo ""
echo "============================================"
echo " Ejecutando Tests - Sistema de Paletización"
echo "============================================"
echo ""

# Ejecutar todos los tests con unittest
python -m unittest discover -s tests -p "test_*.py" -v

echo ""
echo "============================================"
echo " Tests Completados"
echo "============================================"
echo ""
