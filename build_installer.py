#!/usr/bin/env python3
"""
Script de construcción para LocalHost Pro
Genera instaladores y paquetes para distribución
"""

import os
import sys
import argparse
import logging
from pathlib import Path

# Añadir src al path
sys.path.append(str(Path(__file__).parent / "src"))

from installer.package_manager import PackageManager
from utils.config_manager import ConfigManager

def setup_logging():
    """Configura el sistema de logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('build.log'),
            logging.StreamHandler()
        ]
    )

def main():
    """Función principal"""
    parser = argparse.ArgumentParser(description="Constructor de LocalHost Pro")
    parser.add_argument('--windows', action='store_true', help='Crear instalador Windows')
    parser.add_argument('--portable', action='store_true', help='Crear versión portable')
    parser.add_argument('--debian', action='store_true', help='Crear paquete Debian')
    parser.add_argument('--docker', action='store_true', help='Crear imagen Docker')
    parser.add_argument('--all', action='store_true', help='Crear todos los paquetes')
    
    args = parser.parse_args()
    
    setup_logging()
    
    # Cargar configuración
    config = ConfigManager()
    package_manager = PackageManager(config)
    
    # Determinar qué construir
    targets = []
    if args.all:
        available = package_manager.get_available_targets()
        targets = [target for target, available in available.items() if available]
    else:
        if args.windows:
            targets.append('windows')
        if args.portable:
            targets.append('portable')
        if args.debian:
            targets.append('debian')
        if args.docker:
            targets.append('docker')
    
    if not targets:
        logging.info("No se especificaron objetivos. Usando --portable por defecto.")
        targets = ['portable']
    
    # Construir paquetes
    results = {}
    for target in targets:
        logging.info(f"Construyendo objetivo: {target}")
        
        try:
            if target == 'windows':
                results[target] = package_manager.create_windows_installer()
            elif target == 'portable':
                results[target] = package_manager.create_portable_version()
            elif target == 'debian':
                results[target] = package_manager.create_debian_package()
            elif target == 'docker':
                results[target] = package_manager.create_docker_image()
        except Exception as e:
            logging.error(f"Error construyendo {target}: {e}")
            results[target] = False
    
    # Mostrar resumen
    logging.info("\n" + "="*50)
    logging.info("RESUMEN DE CONSTRUCCIÓN")
    logging.info("="*50)
    
    for target, success in results.items():
        status = "✅ ÉXITO" if success else "❌ FALLÓ"
        logging.info(f"{target:15} {status}")
    
    # Estadísticas finales
    total = len(results)
    successful = sum(1 for result in results.values() if result)
    
    logging.info(f"\nTotal: {successful}/{total} objetivos completados exitosamente")
    
    if successful == total:
        logging.info("🎉 ¡Todas las construcciones completadas exitosamente!")
        return 0
    else:
        logging.warning("⚠️ Algunas construcciones fallaron")
        return 1

if __name__ == "__main__":
    sys.exit(main())