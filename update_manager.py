import logging
import requests
import json
import threading
import time
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Optional, Tuple
import subprocess
import sys

class UpdateManager:
    """Gestor de actualizaciones automáticas"""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.update_url = self.config_manager.get('updates.update_url', 'https://api.localhost-pro.com/updates')
        self.current_version = self.config_manager.get('version', '1.0.0')
        
        self.check_on_startup = self.config_manager.get('updates.check_on_startup', True)
        self.auto_update = self.config_manager.get('updates.auto_update', False)
        self.update_channel = self.config_manager.get('updates.channel', 'stable')
        
        self.latest_version = None
        self.update_available = False
        self.update_info = None
        
        logging.info("UpdateManager inicializado")
    
    def check_for_updates(self) -> Tuple[bool, Optional[Dict]]:
        """Verifica si hay actualizaciones disponibles"""
        try:
            response = requests.get(
                f"{self.update_url}/check",
                params={
                    'current_version': self.current_version,
                    'channel': self.update_channel
                },
                timeout=10
            )
            
            if response.status_code == 200:
                update_data = response.json()
                self.latest_version = update_data.get('latest_version')
                self.update_info = update_data
                
                if self._is_newer_version(self.latest_version, self.current_version):
                    self.update_available = True
                    logging.info(f"Actualización disponible: {self.current_version} -> {self.latest_version}")
                    return True, update_data
                else:
                    logging.info("El sistema está actualizado")
                    return False, update_data
            else:
                logging.warning(f"Error verificando actualizaciones: {response.status_code}")
                return False, None
                
        except Exception as e:
            logging.error(f"Error verificando actualizaciones: {e}")
            return False, None
    
    def _is_newer_version(self, new_version: str, current_version: str) -> bool:
        """Compara versiones semánticas"""
        try:
            new_parts = list(map(int, new_version.split('.')))
            current_parts = list(map(int, current_version.split('.')))
            
            # Comparar partes de la versión
            for new, current in zip(new_parts, current_parts):
                if new > current:
                    return True
                elif new < current:
                    return False
            
            # Si son iguales en todas las partes
            return len(new_parts) > len(current_parts)
            
        except ValueError:
            # Fallback a comparación de strings
            return new_version > current_version
    
    def download_update(self) -> Optional[str]:
        """Descarga la actualización"""
        if not self.update_available or not self.update_info:
            logging.error("No hay actualización disponible para descargar")
            return None
        
        try:
            download_url = self.update_info.get('download_url')
            if not download_url:
                logging.error("URL de descarga no disponible")
                return None
            
            # Crear directorio temporal
            temp_dir = tempfile.mkdtemp(prefix="localhost_pro_update_")
            update_file = Path(temp_dir) / "update.zip"
            
            # Descargar archivo
            response = requests.get(download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(update_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Verificar integridad
            expected_size = self.update_info.get('file_size')
            if expected_size and update_file.stat().st_size != expected_size:
                logging.error("El archivo descargado no coincide con el tamaño esperado")
                shutil.rmtree(temp_dir)
                return None
            
            logging.info(f"Actualización descargada: {update_file}")
            return str(update_file)
            
        except Exception as e:
            logging.error(f"Error descargando actualización: {e}")
            return None
    
    def apply_update(self, update_file: str) -> bool:
        """Aplica la actualización"""
        try:
            # Crear backup antes de actualizar
            backup_success = self._create_pre_update_backup()
            if not backup_success:
                logging.warning("No se pudo crear backup pre-actualización")
            
            # Extraer actualización
            extract_dir = Path(update_file).parent / "extracted"
            extract_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(update_file, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            # Leer instrucciones de actualización
            update_instructions = extract_dir / "update_instructions.json"
            if update_instructions.exists():
                with open(update_instructions, 'r') as f:
                    instructions = json.load(f)
            else:
                instructions = {'copy_files': True, 'restart_required': True}
            
            # Copiar archivos
            if instructions.get('copy_files', True):
                self._copy_update_files(extract_dir)
            
            # Ejecutar scripts de post-actualización si existen
            post_update_script = extract_dir / "post_update.py"
            if post_update_script.exists():
                self._run_post_update_script(post_update_script)
            
            # Limpiar archivos temporales
            shutil.rmtree(Path(update_file).parent)
            
            # Actualizar configuración con nueva versión
            self.config_manager.set('version', self.latest_version)
            
            logging.info("Actualización aplicada exitosamente")
            
            # Reiniciar si es necesario
            if instructions.get('restart_required', True):
                self._schedule_restart()
            
            return True
            
        except Exception as e:
            logging.error(f"Error aplicando actualización: {e}")
            return False
    
    def _create_pre_update_backup(self) -> bool:
        """Crea un backup antes de la actualización"""
        try:
            # Usar el backup manager si está disponible
            backup_manager = getattr(self, 'backup_manager', None)
            if backup_manager:
                backup_path = backup_manager.create_backup("pre_update")
                return backup_path is not None
            else:
                # Backup simple de archivos críticos
                backup_dir = Path("backups") / "pre_update"
                backup_dir.mkdir(parents=True, exist_ok=True)
                
                critical_files = [
                    "config/settings.json",
                    "web_projects/projects.json"
                ]
                
                for file_path in critical_files:
                    if Path(file_path).exists():
                        shutil.copy2(file_path, backup_dir / Path(file_path).name)
                
                return True
                
        except Exception as e:
            logging.error(f"Error creando backup pre-actualización: {e}")
            return False
    
    def _copy_update_files(self, extract_dir: Path):
        """Copia archivos de la actualización"""
        try:
            for item in extract_dir.rglob('*'):
                if item.is_file() and item.name != "update_instructions.json":
                    relative_path = item.relative_to(extract_dir)
                    target_path = Path.cwd() / relative_path
                    
                    # Crear directorio destino si no existe
                    target_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    # Copiar archivo
                    shutil.copy2(item, target_path)
                    logging.debug(f"Archivo actualizado: {relative_path}")
                    
        except Exception as e:
            logging.error(f"Error copiando archivos de actualización: {e}")
            raise
    
    def _run_post_update_script(self, script_path: Path):
        """Ejecuta script de post-actualización"""
        try:
            result = subprocess.run([
                sys.executable, str(script_path)
            ], capture_output=True, text=True, cwd=Path.cwd())
            
            if result.returncode == 0:
                logging.info("Script de post-actualización ejecutado exitosamente")
                if result.stdout:
                    logging.info(f"Output del script: {result.stdout}")
            else:
                logging.error(f"Script de post-actualización falló: {result.stderr}")
                
        except Exception as e:
            logging.error(f"Error ejecutando script de post-actualización: {e}")
    
    def _schedule_restart(self):
        """Programa el reinicio de la aplicación"""
        logging.info("Programando reinicio de la aplicación...")
        
        # En un entorno real, esto podría usar un servicio externo o un script de reinicio
        def restart_delayed():
            time.sleep(5)
            logging.info("Reiniciando aplicación...")
            # Aquí iría la lógica de reinicio real
        
        restart_thread = threading.Thread(target=restart_delayed, daemon=True)
        restart_thread.start()
    
    def get_update_status(self) -> Dict:
        """Obtiene el estado de las actualizaciones"""
        return {
            'current_version': self.current_version,
            'latest_version': self.latest_version,
            'update_available': self.update_available,
            'check_on_startup': self.check_on_startup,
            'auto_update': self.auto_update,
            'update_channel': self.update_channel,
            'update_info': self.update_info
        }
    
    def set_backup_manager(self, backup_manager):
        """Establece el gestor de backup para usar en actualizaciones"""
        self.backup_manager = backup_manager