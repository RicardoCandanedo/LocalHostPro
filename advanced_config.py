import json
import os
import logging
from typing import Dict, Any, Optional

class AdvancedConfigManager:
    """Gestor de configuración avanzado con validación"""
    
    def __init__(self, config_path: str = "config/settings.json"):
        self.config_path = config_path
        self.default_config = self._get_default_config()
        self.config = {}
        self._load_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Configuración por defecto completa"""
        return {
            "version": "1.0.0",
            
            # Servidor Web
            "web_server": {
                "port": 8080,
                "web_root": "./web_projects",
                "max_connections": 100,
                "timeout": 30,
                "enable_cors": True
            },
            
            # Sistema de Túneles
            "tunnel_system": {
                "relay_host": "localhost",
                "relay_port": 8080,
                "public_domain": "localtunnel.me",
                "enable_ssl": True,
                "keep_alive_interval": 30,
                "max_tunnels_per_user": 10
            },
            
            # Seguridad
            "security": {
                "enable_authentication": False,
                "admin_username": "admin",
                "admin_password": "admin123",
                "secret_key": "cambiar-en-produccion",
                "rate_limiting": {
                    "enabled": True,
                    "requests_per_minute": 60
                }
            },
            
            # Dominios Personalizados
            "custom_domains": {
                "enabled": False,
                "domains": {}
            },
            
            # Logging
            "logging": {
                "level": "INFO",
                "max_file_size": "10MB",
                "backup_count": 5
            },
            
            # Rendimiento
            "performance": {
                "cache_enabled": True,
                "compression_enabled": True,
                "gzip_level": 6
            },
            
            # Actualizaciones
            "updates": {
                "check_on_startup": True,
                "auto_update": False
            }
        }
    
    def _load_config(self):
        """Carga la configuración desde archivo"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    self.config = self._deep_merge(self.default_config, user_config)
            else:
                self.config = self.default_config.copy()
                self._save_config()
            
            logging.info("Configuración avanzada cargada")
            
        except Exception as e:
            logging.error(f"Error cargando configuración: {e}")
            self.config = self.default_config.copy()
    
    def _deep_merge(self, base: Dict, update: Dict) -> Dict:
        """Combina diccionarios recursivamente"""
        result = base.copy()
        
        for key, value in update.items():
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _save_config(self):
        """Guarda la configuración en archivo"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            logging.info("Configuración guardada")
            
        except Exception as e:
            logging.error(f"Error guardando configuración: {e}")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Obtiene un valor usando path (ej: 'web_server.port')"""
        try:
            keys = key_path.split('.')
            value = self.config
            
            for key in keys:
                value = value[key]
            
            return value
            
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any):
        """Establece un valor usando path"""
        try:
            keys = key_path.split('.')
            config_ref = self.config
            
            # Navegar hasta el penúltimo nivel
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
            
            # Establecer valor
            config_ref[keys[-1]] = value
            self._save_config()
            
            logging.info(f"Configuración actualizada: {key_path} = {value}")
            
        except Exception as e:
            logging.error(f"Error estableciendo configuración: {e}")
    
    def validate_config(self) -> Dict[str, str]:
        """Valida la configuración y retorna errores"""
        errors = {}
        
        # Validar puertos
        web_port = self.get('web_server.port')
        if not isinstance(web_port, int) or web_port < 1 or web_port > 65535:
            errors['web_server.port'] = "Puerto web debe ser entre 1 y 65535"
        
        tunnel_port = self.get('tunnel_system.relay_port')
        if not isinstance(tunnel_port, int) or tunnel_port < 1 or tunnel_port > 65535:
            errors['tunnel_system.relay_port'] = "Puerto túnel debe ser entre 1 y 65535"
        
        # Validar rutas
        web_root = self.get('web_server.web_root')
        if not isinstance(web_root, str) or not web_root:
            errors['web_server.web_root'] = "Web root no puede estar vacío"
        
        # Validar seguridad
        if self.get('security.enable_authentication'):
            admin_pass = self.get('security.admin_password')
            if not admin_pass or len(admin_pass) < 8:
                errors['security.admin_password'] = "Password debe tener al menos 8 caracteres"
        
        return errors
    
    def reset_to_defaults(self):
        """Restablece la configuración a valores por defecto"""
        self.config = self.default_config.copy()
        self._save_config()
        logging.info("Configuración restablecida a valores por defecto")
    
    def export_config(self, export_path: str) -> bool:
        """Exporta la configuración a un archivo"""
        try:
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
            
            logging.info(f"Configuración exportada a: {export_path}")
            return True
            
        except Exception as e:
            logging.error(f"Error exportando configuración: {e}")
            return False
    
    def import_config(self, import_path: str) -> bool:
        """Importa configuración desde un archivo"""
        try:
            if os.path.exists(import_path):
                with open(import_path, 'r', encoding='utf-8') as f:
                    imported_config = json.load(f)
                
                self.config = self._deep_merge(self.default_config, imported_config)
                self._save_config()
                
                logging.info(f"Configuración importada desde: {import_path}")
                return True
            else:
                logging.error(f"Archivo de importación no encontrado: {import_path}")
                return False
                
        except Exception as e:
            logging.error(f"Error importando configuración: {e}")
            return False