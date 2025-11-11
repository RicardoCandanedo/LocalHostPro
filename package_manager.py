import os
import sys
import json
import shutil
import subprocess
import platform
from pathlib import Path
import logging
import zipfile
import tempfile

class PackageManager:
    def __init__(self, config_manager):
        self.config = config_manager
        self.system = platform.system()
        self.architecture = platform.architecture()[0]
        self.dist_dir = Path("dist")
        self.dist_dir.mkdir(exist_ok=True)
        
    def create_windows_installer(self):
        """Crea instalador para Windows usando PyInstaller + NSIS"""
        try:
            logging.info("Creando instalador Windows...")
            
            # Paso 1: Compilar con PyInstaller
            self._compile_with_pyinstaller()
            
            # Paso 2: Crear estructura de instalación
            install_dir = self._create_install_structure()
            
            # Paso 3: Crear script NSIS
            nsis_script = self._create_nsis_script(install_dir)
            
            # Paso 4: Compilar con NSIS (si está disponible)
            if self._check_nsis_available():
                self._compile_nsis_installer(nsis_script)
                logging.info("Instalador Windows creado exitosamente")
                return True
            else:
                logging.warning("NSIS no disponible, creando versión portable")
                return self.create_portable_version()
                
        except Exception as e:
            logging.error(f"Error creando instalador Windows: {e}")
            return False
    
    def create_portable_version(self):
        """Crea versión portable (ZIP)"""
        try:
            logging.info("Creando versión portable...")
            
            portable_dir = self.dist_dir / "LocalHostPro_Portable"
            if portable_dir.exists():
                shutil.rmtree(portable_dir)
            portable_dir.mkdir()
            
            # Copiar archivos del proyecto
            self._copy_project_files(portable_dir)
            
            # Crear launcher
            self._create_portable_launcher(portable_dir)
            
            # Crear configuración portable
            self._create_portable_config(portable_dir)
            
            # Comprimir
            zip_path = self.dist_dir / "LocalHostPro_Portable.zip"
            self._create_zip(portable_dir, zip_path)
            
            logging.info(f"Versión portable creada: {zip_path}")
            return True
            
        except Exception as e:
            logging.error(f"Error creando versión portable: {e}")
            return False
    
    def create_debian_package(self):
        """Crea paquete .deb para Linux"""
        try:
            if self.system != "Linux":
                logging.warning("Paquete Debian solo disponible en Linux")
                return False
                
            logging.info("Creando paquete Debian...")
            
            # Estructura del paquete DEB
            deb_dir = self._create_deb_structure()
            
            # Archivo de control
            self._create_deb_control_file(deb_dir)
            
            # Scripts de mantenimiento
            self._create_deb_scripts(deb_dir)
            
            # Copiar archivos
            self._copy_deb_files(deb_dir)
            
            # Construir paquete
            self._build_deb_package(deb_dir)
            
            logging.info("Paquete Debian creado exitosamente")
            return True
            
        except Exception as e:
            logging.error(f"Error creando paquete Debian: {e}")
            return False
    
    def create_docker_image(self):
        """Crea imagen Docker"""
        try:
            logging.info("Creando imagen Docker...")
            
            # Dockerfile
            dockerfile_content = self._generate_dockerfile()
            with open("Dockerfile", "w") as f:
                f.write(dockerfile_content)
            
            # docker-compose.yml
            self._create_docker_compose()
            
            # Script de construcción
            self._create_docker_build_script()
            
            logging.info("Archivos Docker creados exitosamente")
            return True
            
        except Exception as e:
            logging.error(f"Error creando imagen Docker: {e}")
            return False
    
    def _compile_with_pyinstaller(self):
        """Compila la aplicación con PyInstaller"""
        try:
            # Crear spec file si no existe
            if not Path("LocalHostPro.spec").exists():
                self._create_pyinstaller_spec()
            
            # Ejecutar PyInstaller
            result = subprocess.run([
                "pyinstaller", "LocalHostPro.spec", "--clean", "--noconfirm"
            ], capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"PyInstaller failed: {result.stderr}")
                
            logging.info("Compilación con PyInstaller completada")
            
        except Exception as e:
            logging.error(f"Error en PyInstaller: {e}")
            raise
    
    def _create_pyinstaller_spec(self):
        """Crea archivo de especificación para PyInstaller"""
        spec_content = f"""
# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex={[str(Path.cwd())]},
    binaries=[],
    datas=[
        ('config/*.json', 'config'),
        ('web_projects/*', 'web_projects'),
        ('templates/*', 'templates'),
        ('src/**/*.py', 'src'),
        ('assets/*', 'assets')
    ],
    hiddenimports=[
        'tkinter', 'http.server', 'socketserver', 'json',
        'threading', 'logging', 'pathlib', 'platform',
        'hashlib', 'secrets', 'time', 'datetime',
        'urllib.parse', 'urllib.request'
    ],
    hookspath=[],
    hooksconfig={{}},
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
    [],
    exclude_binaries=True,
    name='LocalHostPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='LocalHostPro'
)
"""
        with open("LocalHostPro.spec", "w") as f:
            f.write(spec_content)
    
    def _create_install_structure(self):
        """Crea estructura para instalador"""
        install_dir = self.dist_dir / "installer"
        if install_dir.exists():
            shutil.rmtree(install_dir)
        install_dir.mkdir()
        
        # Copiar build de PyInstaller
        build_dir = Path("dist/LocalHostPro")
        if build_dir.exists():
            shutil.copytree(build_dir, install_dir / "LocalHostPro")
        
        return install_dir
    
    def _create_nsis_script(self, install_dir):
        """Crea script NSIS para el instalador"""
        nsis_script = """
!include "MUI2.nsh"

Name "LocalHost Pro"
OutFile "dist/LocalHostPro_Setup.exe"
InstallDir "$PROGRAMFILES\\LocalHostPro"
InstallDirRegKey HKLM "Software\\LocalHostPro" "Install_Dir"
RequestExecutionLevel admin

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "Spanish"

Section "LocalHostPro"
    SectionIn RO
    
    SetOutPath $INSTDIR
    File /r "dist/installer/LocalHostPro/*"
    
    WriteRegStr HKLM "Software\\LocalHostPro" "Install_Dir" "$INSTDIR"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro" "DisplayName" "LocalHost Pro"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro" "UninstallString" "$INSTDIR\\uninstall.exe"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro" "DisplayIcon" "$INSTDIR\\LocalHostPro.exe"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro" "DisplayVersion" "1.0.0"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro" "Publisher" "LocalHost Pro Team"
    
    CreateShortcut "$SMPROGRAMS\\LocalHost Pro.lnk" "$INSTDIR\\LocalHostPro.exe"
    CreateShortcut "$DESKTOP\\LocalHost Pro.lnk" "$INSTDIR\\LocalHostPro.exe"
    
    WriteUninstaller "$INSTDIR\\uninstall.exe"
SectionEnd

Section "Uninstall"
    DeleteRegKey HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\LocalHostPro"
    DeleteRegKey HKLM "Software\\LocalHostPro"
    
    RMDir /r "$INSTDIR"
    Delete "$SMPROGRAMS\\LocalHost Pro.lnk"
    Delete "$DESKTOP\\LocalHost Pro.lnk"
SectionEnd
"""
        script_path = self.dist_dir / "installer.nsi"
        with open(script_path, "w") as f:
            f.write(nsis_script)
        return script_path
    
    def _check_nsis_available(self):
        """Verifica si NSIS está disponible"""
        try:
            subprocess.run(["makensis", "/version"], capture_output=True)
            return True
        except:
            return False
    
    def _compile_nsis_installer(self, nsis_script):
        """Compila el instalador NSIS"""
        result = subprocess.run([
            "makensis", str(nsis_script)
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"NSIS compilation failed: {result.stderr}")
    
    def _copy_project_files(self, target_dir):
        """Copia archivos del proyecto al directorio destino"""
        files_to_copy = [
            "main.py", "requirements.txt", "README.md", "LICENSE"
        ]
        
        dirs_to_copy = [
            "src", "config", "web_projects", "templates", "assets"
        ]
        
        for file in files_to_copy:
            if Path(file).exists():
                shutil.copy2(file, target_dir / file)
        
        for directory in dirs_to_copy:
            if Path(directory).exists():
                shutil.copytree(
                    directory, 
                    target_dir / directory,
                    dirs_exist_ok=True
                )
    
    def _create_portable_launcher(self, portable_dir):
        """Crea launcher para versión portable"""
        if self.system == "Windows":
            # Batch file para Windows
            launcher_content = """@echo off
chcp 65001 > nul
title LocalHost Pro Portable
echo Iniciando LocalHost Pro Portable...
python main.py
pause
"""
            with open(portable_dir / "LocalHostPro.bat", "w") as f:
                f.write(launcher_content)
        else:
            # Shell script para Linux/macOS
            launcher_content = """#!/bin/bash
cd "$(dirname "$0")"
python3 main.py
"""
            with open(portable_dir / "LocalHostPro.sh", "w") as f:
                f.write(launcher_content)
            os.chmod(portable_dir / "LocalHostPro.sh", 0o755)
    
    def _create_portable_config(self, portable_dir):
        """Crea configuración específica para versión portable"""
        config = {
            "portable": True,
            "installation_path": str(portable_dir),
            "auto_save_config": True
        }
        
        config_dir = portable_dir / "config"
        config_dir.mkdir(exist_ok=True)
        
        with open(config_dir / "portable_config.json", "w") as f:
            json.dump(config, f, indent=2)
    
    def _create_zip(self, source_dir, zip_path):
        """Crea archivo ZIP del directorio fuente"""
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(source_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, source_dir)
                    zipf.write(file_path, arcname)
    
    def _create_deb_structure(self):
        """Crea estructura para paquete Debian"""
        deb_dir = self.dist_dir / "debian_pkg"
        if deb_dir.exists():
            shutil.rmtree(deb_dir)
        
        # Estructura estándar DEB
        debian_dir = deb_dir / "DEBIAN"
        usr_dir = deb_dir / "usr" / "share" / "localhostpro"
        bin_dir = deb_dir / "usr" / "bin"
        
        debian_dir.mkdir(parents=True)
        usr_dir.mkdir(parents=True)
        bin_dir.mkdir(parents=True)
        
        return deb_dir
    
    def _create_deb_control_file(self, deb_dir):
        """Crea archivo de control para paquete DEB"""
        control_content = f"""Package: localhostpro
Version: 1.0.0
Section: net
Priority: optional
Architecture: all
Depends: python3, python3-tk, python3-pip
Maintainer: LocalHost Pro Team <support@localhostpro.com>
Description: Servidor web personal con sistema de túneles
 LocalHost Pro convierte tu sistema en un servidor web
 accesible desde internet con sistema de túneles propio.
"""
        control_file = deb_dir / "DEBIAN" / "control"
        with open(control_file, "w") as f:
            f.write(control_content)
    
    def _create_deb_scripts(self, deb_dir):
        """Crea scripts de mantenimiento para DEB"""
        # Script post-installation
        postinst_content = """#!/bin/bash
# Post-installation script
pip3 install -r /usr/share/localhostpro/requirements.txt
chmod +x /usr/share/localhostpro/main.py
update-desktop-database || true
"""
        postinst_file = deb_dir / "DEBIAN" / "postinst"
        with open(postinst_file, "w") as f:
            f.write(postinst_content)
        os.chmod(postinst_file, 0o755)
    
    def _copy_deb_files(self, deb_dir):
        """Copia archivos a la estructura DEB"""
        usr_share = deb_dir / "usr" / "share" / "localhostpro"
        self._copy_project_files(usr_share)
        
        # Crear enlace simbólico en /usr/bin
        bin_dir = deb_dir / "usr" / "bin"
        bin_target = bin_dir / "localhostpro"
        with open(bin_target, "w") as f:
            f.write("""#!/bin/bash
cd /usr/share/localhostpro
python3 main.py "$@"
""")
        os.chmod(bin_target, 0o755)
    
    def _build_deb_package(self, deb_dir):
        """Construye el paquete .deb"""
        result = subprocess.run([
            "dpkg-deb", "--build", str(deb_dir), 
            str(self.dist_dir / "localhostpro_1.0.0_all.deb")
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"DPKG build failed: {result.stderr}")
    
    def _generate_dockerfile(self):
        """Genera Dockerfile para la aplicación"""
        return """
FROM python:3.13-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    tkinter \
    && rm -rf /var/lib/apt/lists/*

# Copiar archivos de la aplicación
COPY . .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Exponer puertos
EXPOSE 8080 8081

# Crear usuario no-root
RUN useradd -m localhostpro
USER localhostpro

# Comando por defecto
CMD ["python", "main.py"]
"""
    
    def _create_docker_compose(self):
        """Crea archivo docker-compose.yml"""
        compose_content = """
version: '3.8'

services:
  localhostpro:
    build: .
    ports:
      - "8080:8080"
      - "8081:8081"
    volumes:
      - ./web_projects:/app/web_projects
      - ./config:/app/config
      - ./logs:/app/logs
    restart: unless-stopped
    environment:
      - PYTHONUNBUFFERED=1
"""
        with open("docker-compose.yml", "w") as f:
            f.write(compose_content)
    
    def _create_docker_build_script(self):
        """Crea script para construir imagen Docker"""
        if self.system == "Windows":
            script_content = """@echo off
echo Construyendo imagen Docker de LocalHost Pro...
docker build -t localhostpro:latest .
echo Imagen construida exitosamente.
echo Para ejecutar: docker-compose up -d
"""
            with open("build_docker.bat", "w") as f:
                f.write(script_content)
        else:
            script_content = """#!/bin/bash
echo "Construyendo imagen Docker de LocalHost Pro..."
docker build -t localhostpro:latest .
echo "Imagen construida exitosamente."
echo "Para ejecutar: docker-compose up -d"
"""
            with open("build_docker.sh", "w") as f:
                f.write(script_content)
            os.chmod("build_docker.sh", 0o755)

    def get_available_targets(self):
        """Obtiene los objetivos de empaquetado disponibles"""
        targets = {
            "windows": self.system == "Windows",
            "portable": True,
            "debian": self.system == "Linux",
            "docker": True
        }
        return targets