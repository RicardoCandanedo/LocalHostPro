import json
import os
import logging

class ConfigManager:
    def __init__(self, config_path="config/settings.json"):
        self.config_path = config_path
        self.config = self._load_config()
        self._setup_logging()
    
    def _load_config(self):
        """Carga la configuración desde archivo JSON"""
        default_config = {
            "version": "1.0.0",
            "local_server_port": 8080,
            "relay_server_host": "localhost",
            "relay_server_port": 8080,
            "default_subdomain": "mi-tunel",
            "auto_start": False,
            "enable_ssl": True,
            "max_connections": 10,
            "log_level": "INFO"
        }
        
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    user_config = json.load(f)
                    # Combinar con valores por defecto
                    default_config.update(user_config)
                    return default_config
            else:
                # Crear archivo de configuración si no existe
                os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
                with open(self.config_path, 'w') as f:
                    json.dump(default_config, f, indent=4)
                return default_config
                
        except Exception as e:
            logging.error(f"Error cargando configuración: {e}")
            return default_config
    
    def _setup_logging(self):
        """Configura el sistema de logging"""
        log_level = getattr(logging, self.config.get('log_level', 'INFO'))
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/app.log'),
                logging.StreamHandler()
            ]
        )
    
    def get(self, key, default=None):
        """Obtiene un valor de configuración"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """Establece un valor de configuración"""
        self.config[key] = value
        self._save_config()
    
    def _save_config(self):
        """Guarda la configuración en archivo"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            logging.error(f"Error guardando configuración: {e}")