import threading
import logging
from typing import Dict, List, Optional
from .client.tunnel_client import TunnelClient

class TunnelManager:
    def __init__(self):
        self.tunnels: Dict[str, TunnelClient] = {}  # subdomain -> TunnelClient
        self.active_tunnels: Dict[str, dict] = {}  # subdomain -> tunnel info
        self.relay_config = {
            "host": "localhost",  # Cambiar por tu VPS en producción
            "port": 8080,
            "domain": "localtunnel.me"
        }
        
        logging.info("TunnelManager inicializado")
    
    def create_tunnel(self, local_port: int, subdomain: str = None, 
                     secret: str = "") -> Optional[dict]:
        """Crea un nuevo túnel"""
        try:
            # Crear cliente de túnel
            tunnel_client = TunnelClient(
                relay_host=self.relay_config["host"],
                relay_port=self.relay_config["port"],
                local_port=local_port,
                subdomain=subdomain,
                secret=secret
            )
            
            # Conectar
            if tunnel_client.connect():
                subdomain = tunnel_client.subdomain
                
                # Guardar túnel
                self.tunnels[subdomain] = tunnel_client
                self.active_tunnels[subdomain] = {
                    "subdomain": subdomain,
                    "local_port": local_port,
                    "public_url": tunnel_client.get_public_url(),
                    "tunnel_id": tunnel_client.tunnel_id,
                    "connected": True
                }
                
                logging.info(f"Túnel creado: {subdomain} -> localhost:{local_port}")
                
                return self.active_tunnels[subdomain]
            else:
                logging.error(f"No se pudo conectar el túnel para puerto {local_port}")
                return None
                
        except Exception as e:
            logging.error(f"Error creando túnel: {e}")
            return None
    
    def stop_tunnel(self, subdomain: str) -> bool:
        """Detiene un túnel específico"""
        if subdomain not in self.tunnels:
            logging.warning(f"Túnel no encontrado: {subdomain}")
            return False
        
        try:
            tunnel_client = self.tunnels[subdomain]
            tunnel_client.disconnect()
            
            # Remover de las listas
            del self.tunnels[subdomain]
            del self.active_tunnels[subdomain]
            
            logging.info(f"Túnel detenido: {subdomain}")
            return True
            
        except Exception as e:
            logging.error(f"Error deteniendo túnel {subdomain}: {e}")
            return False
    
    def stop_all_tunnels(self):
        """Detiene todos los túneles activos"""
        for subdomain in list(self.tunnels.keys()):
            self.stop_tunnel(subdomain)
        
        logging.info("Todos los túneles han sido detenidos")
    
    def get_tunnel_info(self, subdomain: str) -> Optional[dict]:
        """Obtiene información de un túnel específico"""
        return self.active_tunnels.get(subdomain)
    
    def get_all_tunnels(self) -> List[dict]:
        """Obtiene información de todos los túneles activos"""
        return list(self.active_tunnels.values())
    
    def is_tunnel_active(self, subdomain: str) -> bool:
        """Verifica si un túnel está activo"""
        return subdomain in self.tunnels and self.tunnels[subdomain].is_connected()
    
    def update_relay_config(self, host: str, port: int, domain: str):
        """Actualiza la configuración del relay"""
        self.relay_config = {
            "host": host,
            "port": port,
            "domain": domain
        }
        logging.info(f"Configuración del relay actualizada: {host}:{port} ({domain})")
    
    def get_tunnel_count(self) -> int:
        """Obtiene el número de túneles activos"""
        return len(self.tunnels)