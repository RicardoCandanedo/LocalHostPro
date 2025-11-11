import os
import sys
import json
import shutil
import subprocess
import platform
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

class PackageManager:
    def __init__(self, config_manager):
        self.config = config_manager
        self.system = platform.system()
        self.architecture = platform.architecture()[0]
        
    def create_windows_installer(self):
        """Crea instalador para Windows"""
        try:
            # Crear estructura de instalación
            install_dir = self._create_install_structure()
            
            # Crear script de instalación
            self._create_install_script(install_dir)
            
            # Crear configuración de PyInstaller
            self._create_pyinstaller_spec()
            
            # Compilar ejecutable
            self._compile_executable()
            
            # Crear instalador NSIS (si está disponible)
            self._create_nsis_installer()
            
            return True
        except Exception as e:
            self._log_error(f"Error creando instalador Windows: {e}")
            return False
    
    def create_portable_version(self):
        """Crea versión portable"""
        try:
            portable_dir = Path("dist/LocalHostPro_Portable")
            portable_dir.mkdir(parents=True, exist_ok=True)
            
            # Copiar archivos necesarios
            self._copy_project_files(portable_dir)
            
            # Crear launcher portable
            self._create_portable_launcher(portable_dir)
            
            # Crear configuración portable
            self._create_portable_config(portable_dir)
            
            # Comprimir en ZIP
            self._create_portable_zip(portable_dir)
            
            return True
        except Exception as e:
            self._log_error(f"Error creando versión portable: {e}")
            return False
    
    def create_debian_package(self):
        """Crea paquete .deb para Linux"""
        try:
            if self.system != "Linux":
                self._log_warning("Debian package solo disponible en Linux")
                return False
                
            # Crear estructura DEB
            deb_dir = self._create_deb_structure()
            
            # Crear scripts de post-instalación
            self._create_deb_scripts(deb_dir)
            
            # Crear control file
            self._create_control_file(deb_dir)
            
            # Construir paquete
            self._build_deb_package(deb_dir)
            
            return True
        except Exception as e:
            self._log_error(f"Error creando paquete Debian: {e}")
            return False
    
    def create_docker_image(self):
        """Crea imagen Docker para despliegue fácil"""
        try:
            dockerfile_content = self._generate_dockerfile()
            
            with open("Dockerfile", "w") as f:
                f.write(dockerfile_content)
            
            # Crear docker-compose.yml
            self._create_docker_compose()
            
            # Crear script de construcción
            self._create_docker_build_script()
            
            return True
        except Exception as e:
            self._log_error(f"Error creando imagen Docker: {e}")
            return False
    
    def _create_install_structure(self):
        """Crea estructura de directorios para instalación"""
        install_dir = Path("dist/installer")
        install_dir.mkdir(parents=True, exist_ok=True)
        
        # Directorios necesarios
        dirs = [
            "bin", "config", "web_projects", "logs", 
            "templates", "docs", "scripts"
        ]
        
        for dir_name in dirs:
            (install_dir / dir_name).mkdir(exist_ok=True)
            
        return install_dir
    
    def _create_pyinstaller_spec(self):
        """Crea archivo de especificación para PyInstaller"""
        spec_content = """
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config/*.json', 'config'),
        ('web_projects/*', 'web_projects'),
        ('templates/*', 'templates'),
        ('src/**/*.py', 'src')
    ],
    hiddenimports=[
        'tkinter', 'http.server', 'socketserver', 'json',
        'threading', 'logging', 'pathlib', 'platform',
        'hashlib', 'secrets', 'time', 'datetime'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='LocalHostPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico'
)
"""
        with open("LocalHostPro.spec", "w") as f:
            f.write(spec_content)
    
    def _create_portable_launcher(self, portable_dir):
        """Crea launcher para versión portable"""
        if self.system == "Windows":
            launcher_content = """
@echo off
chcp 65001 > nul
echo Iniciando LocalHostPro Portable...
python main.py
pause
"""
            with open(portable_dir / "LocalHostPro.bat", "w") as f:
                f.write(launcher_content)
        else:
            launcher_content = """#!/bin/bash
cd "$(dirname "$0")"
python3 main.py
"""
            with open(portable_dir / "LocalHostPro.sh", "w") as f:
                f.write(launcher_content)
            os.chmod(portable_dir / "LocalHostPro.sh", 0o755)