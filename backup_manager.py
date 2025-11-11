import logging
import zipfile
import json
import os
import shutil
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path

class BackupManager:
    """Gestor de backup y recuperación del sistema"""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
        
        self.auto_backup_enabled = self.config_manager.get('backup.auto_backup', True)
        self.backup_interval = self.config_manager.get('backup.interval_hours', 24)
        self.max_backups = self.config_manager.get('backup.max_backups', 10)
        
        self.backup_thread = None
        self.is_running = False
        
        logging.info("BackupManager inicializado")
    
    def start_auto_backup(self):
        """Inicia el backup automático"""
        if not self.auto_backup_enabled:
            return
        
        self.is_running = True
        self.backup_thread = threading.Thread(target=self._auto_backup_loop, daemon=True)
        self.backup_thread.start()
        logging.info("Backup automático iniciado")
    
    def stop_auto_backup(self):
        """Detiene el backup automático"""
        self.is_running = False
        if self.backup_thread:
            self.backup_thread.join(timeout=5)
        logging.info("Backup automático detenido")
    
    def _auto_backup_loop(self):
        """Loop de backup automático"""
        while self.is_running:
            try:
                # Esperar hasta la próxima ejecución
                time.sleep(self.backup_interval * 3600)
                
                if self.is_running:
                    self.create_backup("auto")
                    self._cleanup_old_backups()
                    
            except Exception as e:
                logging.error(f"Error en backup automático: {e}")
    
    def create_backup(self, backup_type: str = "manual") -> Optional[str]:
        """Crea un backup del sistema"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"backup_{backup_type}_{timestamp}.zip"
            backup_path = self.backup_dir / backup_name
            
            # Elementos a incluir en el backup
            backup_items = [
                "config/settings.json",
                "web_projects/projects.json",
                "logs/app.log"
            ]
            
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as backup_zip:
                # Agregar archivos de configuración
                for item in backup_items:
                    if os.path.exists(item):
                        if os.path.isdir(item):
                            for root, dirs, files in os.walk(item):
                                for file in files:
                                    file_path = os.path.join(root, file)
                                    arcname = os.path.relpath(file_path, start=".")
                                    backup_zip.write(file_path, arcname)
                        else:
                            backup_zip.write(item, os.path.basename(item))
                
                # Agregar proyectos web (sin node_modules y otros archivos grandes)
                projects_dir = Path("web_projects")
                if projects_dir.exists():
                    for project in projects_dir.iterdir():
                        if project.is_dir() and project.name != "node_modules":
                            self._add_project_to_backup(backup_zip, project)
                
                # Agregar metadata del backup
                metadata = {
                    "backup_name": backup_name,
                    "timestamp": timestamp,
                    "type": backup_type,
                    "version": self.config_manager.get('version', '1.0.0'),
                    "size": backup_path.stat().st_size if backup_path.exists() else 0
                }
                
                backup_zip.writestr("backup_metadata.json", json.dumps(metadata, indent=2))
            
            backup_size = backup_path.stat().st_size
            logging.info(f"Backup creado: {backup_name} ({self._format_bytes(backup_size)})")
            
            return str(backup_path)
            
        except Exception as e:
            logging.error(f"Error creando backup: {e}")
            return None
    
    def _add_project_to_backup(self, backup_zip: zipfile.ZipFile, project_dir: Path):
        """Agrega un proyecto al backup, excluyendo archivos innecesarios"""
        exclude_dirs = {'node_modules', '.git', '__pycache__', '.vscode'}
        exclude_extensions = {'.log', '.tmp', '.cache'}
        
        for item in project_dir.rglob('*'):
            if any(excluded in item.parts for excluded in exclude_dirs):
                continue
            
            if item.suffix in exclude_extensions:
                continue
            
            if item.is_file():
                try:
                    arcname = os.path.relpath(item, start=".")
                    backup_zip.write(item, arcname)
                except Exception as e:
                    logging.warning(f"No se pudo agregar {item} al backup: {e}")
    
    def list_backups(self) -> List[Dict]:
        """Lista todos los backups disponibles"""
        backups = []
        
        for backup_file in self.backup_dir.glob("backup_*.zip"):
            try:
                metadata = self._get_backup_metadata(backup_file)
                backups.append(metadata)
            except Exception as e:
                logging.warning(f"Error leyendo metadata de {backup_file}: {e}")
        
        # Ordenar por timestamp (más reciente primero)
        backups.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        return backups
    
    def _get_backup_metadata(self, backup_path: Path) -> Dict:
        """Obtiene metadata de un archivo de backup"""
        try:
            with zipfile.ZipFile(backup_path, 'r') as backup_zip:
                if 'backup_metadata.json' in backup_zip.namelist():
                    with backup_zip.open('backup_metadata.json') as metadata_file:
                        metadata = json.load(metadata_file)
                else:
                    # Metadata básica para backups antiguos
                    stat = backup_path.stat()
                    metadata = {
                        'backup_name': backup_path.name,
                        'timestamp': backup_path.stem.split('_')[-1],
                        'type': 'unknown',
                        'size': stat.st_size,
                        'created_date': datetime.fromtimestamp(stat.st_ctime).isoformat()
                    }
            
            metadata['file_path'] = str(backup_path)
            metadata['file_size'] = backup_path.stat().st_size
            metadata['formatted_size'] = self._format_bytes(metadata['file_size'])
            metadata['created'] = datetime.fromtimestamp(backup_path.stat().st_ctime).strftime("%Y-%m-%d %H:%M:%S")
            
            return metadata
            
        except Exception as e:
            logging.error(f"Error obteniendo metadata de {backup_path}: {e}")
            return {
                'backup_name': backup_path.name,
                'timestamp': 'unknown',
                'type': 'corrupted',
                'file_path': str(backup_path),
                'file_size': 0,
                'formatted_size': '0 B',
                'created': 'unknown'
            }
    
    def restore_backup(self, backup_path: str, restore_config: bool = True, 
                      restore_projects: bool = True, restore_logs: bool = False) -> bool:
        """Restaura el sistema desde un backup"""
        try:
            if not os.path.exists(backup_path):
                logging.error(f"Archivo de backup no encontrado: {backup_path}")
                return False
            
            # Crear backup antes de restaurar
            pre_restore_backup = self.create_backup("pre_restore")
            if pre_restore_backup:
                logging.info(f"Backup pre-restauración creado: {pre_restore_backup}")
            
            with zipfile.ZipFile(backup_path, 'r') as backup_zip:
                # Extraer archivos
                for file_info in backup_zip.infolist():
                    if self._should_extract_file(file_info, restore_config, restore_projects, restore_logs):
                        try:
                            backup_zip.extract(file_info, ".")
                            logging.debug(f"Archivo restaurado: {file_info.filename}")
                        except Exception as e:
                            logging.warning(f"Error extrayendo {file_info.filename}: {e}")
            
            logging.info("Backup restaurado exitosamente")
            return True
            
        except Exception as e:
            logging.error(f"Error restaurando backup: {e}")
            return False
    
    def _should_extract_file(self, file_info, restore_config: bool, 
                           restore_projects: bool, restore_logs: bool) -> bool:
        """Determina si un archivo debe ser extraído durante la restauración"""
        filename = file_info.filename
        
        if filename == "backup_metadata.json":
            return False
        
        if filename.startswith("config/") and not restore_config:
            return False
        
        if filename.startswith("web_projects/") and not restore_projects:
            return False
        
        if filename.startswith("logs/") and not restore_logs:
            return False
        
        return True
    
    def delete_backup(self, backup_path: str) -> bool:
        """Elimina un archivo de backup"""
        try:
            if os.path.exists(backup_path):
                os.remove(backup_path)
                logging.info(f"Backup eliminado: {backup_path}")
                return True
            else:
                logging.error(f"Backup no encontrado: {backup_path}")
                return False
        except Exception as e:
            logging.error(f"Error eliminando backup {backup_path}: {e}")
            return False
    
    def _cleanup_old_backups(self):
        """Elimina backups antiguos excediendo el límite máximo"""
        try:
            backups = self.list_backups()
            
            if len(backups) > self.max_backups:
                # Mantener los backups más recientes
                backups_to_keep = backups[:self.max_backups]
                backups_to_delete = backups[self.max_backups:]
                
                for backup in backups_to_delete:
                    self.delete_backup(backup['file_path'])
                
                logging.info(f"Limpieza de backups: {len(backups_to_delete)} backups antiguos eliminados")
                
        except Exception as e:
            logging.error(f"Error en limpieza de backups: {e}")
    
    def get_backup_stats(self) -> Dict:
        """Obtiene estadísticas de backups"""
        backups = self.list_backups()
        total_size = sum(backup.get('file_size', 0) for backup in backups)
        
        return {
            'total_backups': len(backups),
            'total_size': total_size,
            'formatted_total_size': self._format_bytes(total_size),
            'auto_backup_enabled': self.auto_backup_enabled,
            'next_auto_backup': self._get_next_backup_time(),
            'backup_interval_hours': self.backup_interval,
            'max_backups': self.max_backups
        }
    
    def _get_next_backup_time(self) -> str:
        """Calcula el tiempo hasta el próximo backup automático"""
        if not self.auto_backup_enabled:
            return "Desactivado"
        
        next_time = datetime.now() + timedelta(hours=self.backup_interval)
        return next_time.strftime("%Y-%m-%d %H:%M:%S")
    
    def _format_bytes(self, bytes_count: int) -> str:
        """Formatea bytes a formato legible"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_count < 1024.0:
                return f"{bytes_count:.1f} {unit}"
            bytes_count /= 1024.0
        return f"{bytes_count:.1f} TB"