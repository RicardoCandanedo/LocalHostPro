#!/usr/bin/env python3
"""
LocalHost Pro - Servidor Web Personal
Convierte tu Windows 11 en un servidor web accesible desde internet
"""

import sys
import os
import logging

# Añadir el directorio src al path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def main():
    """Función principal de la aplicación"""
    try:
        from gui.main_window import MainWindow
        
        # Crear directorios necesarios
        os.makedirs('logs', exist_ok=True)
        os.makedirs('config', exist_ok=True)
        
        # Iniciar aplicación
        app = MainWindow()
        app.start()
        
    except Exception as e:
        print(f"Error iniciando la aplicación: {e}")
        logging.error(f"Error crítico: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()