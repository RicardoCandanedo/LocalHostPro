import logging
import re
import threading
import time
from typing import Dict, List, Optional, Tuple
from ..utils.advanced_config import AdvancedConfigManager

class DomainManager:
    """Gestor de dominios personalizados y DNS"""
    
    def __init__(self, config_manager: AdvancedConfigManager):
        self.config_manager = config_manager
        self.domains: Dict[str, dict] = {}
        self.domain_cache: Dict[str, dict] = {}
        self.cache_lock = threading.Lock()
        
        self._load_domains()
        logging.info("DomainManager inicializado")
    
    def _load_domains(self):
        """Carga los dominios desde la configuración"""
        domains_config = self.config_manager.get('custom_domains.domains', {})
        self.domains = domains_config.copy()
        logging.info(f"Dominios cargados: {len(self.domains)}")
    
    def is_enabled(self) -> bool:
        """Verifica si los dominios personalizados están habilitados"""
        return self.config_manager.get('custom_domains.enabled', False)
    
    def validate_domain(self, domain: str) -> Tuple[bool, str]:
        """Valida un dominio"""
        if not domain:
            return False, "El dominio no puede estar vacío"
        
        # Patrón para validar dominios
        domain_pattern = r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
        
        if not re.match(domain_pattern, domain):
            return False, "Formato de dominio inválido"
        
        # Verificar longitud máxima
        if len(domain) > 253:
            return False, "El dominio es demasiado largo"
        
        # Verificar partes del dominio
        parts = domain.split('.')
        for part in parts:
            if len(part) > 63:
                return False, "Parte del dominio demasiado larga"
            if part.startswith('-') or part.endswith('-'):
                return False, "Las partes del dominio no pueden empezar o terminar con guión"
        
        return True, "Dominio válido"
    
    def add_domain(self, domain: str, subdomain: str, project_name: str, 
                  ssl_enabled: bool = True) -> Tuple[bool, str]:
        """Agrega un dominio personalizado"""
        if not self.is_enabled():
            return False, "Los dominios personalizados no están habilitados"
        
        # Validar dominio
        is_valid, message = self.validate_domain(domain)
        if not is_valid:
            return False, message
        
        # Verificar si el dominio ya existe
        if domain in self.domains:
            return False, "El dominio ya está registrado"
        
        # Verificar si el subdominio ya está en uso
        for existing_domain, config in self.domains.items():
            if config.get('subdomain') == subdomain:
                return False, f"El subdominio '{subdomain}' ya está en uso por {existing_domain}"
        
        # Agregar dominio
        self.domains[domain] = {
            'subdomain': subdomain,
            'project': project_name,
            'ssl_enabled': ssl_enabled,
            'created_at': time.time(),
            'active': True
        }
        
        # Actualizar configuración
        self._save_domains()
        
        # Limpiar cache
        with self.cache_lock:
            if domain in self.domain_cache:
                del self.domain_cache[domain]
        
        logging.info(f"Dominio agregado: {domain} -> {subdomain} (proyecto: {project_name})")
        return True, f"Dominio {domain} agregado exitosamente"
    
    def update_domain(self, domain: str, **updates) -> Tuple[bool, str]:
        """Actualiza un dominio existente"""
        if domain not in self.domains:
            return False, "Dominio no encontrado"
        
        # Actualizar configuración
        self.domains[domain].update(updates)
        self.domains[domain]['updated_at'] = time.time()
        
        # Guardar cambios
        self._save_domains()
        
        # Limpiar cache
        with self.cache_lock:
            if domain in self.domain_cache:
                del self.domain_cache[domain]
        
        logging.info(f"Dominio actualizado: {domain}")
        return True, "Dominio actualizado exitosamente"
    
    def remove_domain(self, domain: str) -> Tuple[bool, str]:
        """Elimina un dominio personalizado"""
        if domain not in self.domains:
            return False, "Dominio no encontrado"
        
        # Eliminar dominio
        del self.domains[domain]
        
        # Actualizar configuración
        self._save_domains()
        
        # Limpiar cache
        with self.cache_lock:
            if domain in self.domain_cache:
                del self.domain_cache[domain]
        
        logging.info(f"Dominio eliminado: {domain}")
        return True, f"Dominio {domain} eliminado exitosamente"
    
    def get_domain(self, domain: str) -> Optional[dict]:
        """Obtiene la configuración de un dominio"""
        return self.domains.get(domain)
    
    def get_all_domains(self) -> List[dict]:
        """Obtiene todos los dominios configurados"""
        domains_list = []
        for domain, config in self.domains.items():
            domain_info = config.copy()
            domain_info['domain'] = domain
            domains_list.append(domain_info)
        
        return domains_list
    
    def resolve_domain(self, hostname: str) -> Optional[dict]:
        """Resuelve un nombre de host a su configuración"""
        with self.cache_lock:
            # Verificar cache primero
            if hostname in self.domain_cache:
                cached = self.domain_cache[hostname]
                if time.time() - cached.get('cached_at', 0) < 300:  # 5 minutos de cache
                    return cached.get('config')
        
        # Buscar en dominios configurados
        for domain, config in self.domains.items():
            if hostname == domain or hostname.endswith('.' + domain):
                result = {
                    'domain': domain,
                    'subdomain': config.get('subdomain'),
                    'project': config.get('project'),
                    'ssl_enabled': config.get('ssl_enabled', True)
                }
                
                # Actualizar cache
                with self.cache_lock:
                    self.domain_cache[hostname] = {
                        'config': result,
                        'cached_at': time.time()
                    }
                
                return result
        
        return None
    
    def get_domain_stats(self) -> dict:
        """Obtiene estadísticas de dominios"""
        total_domains = len(self.domains)
        active_domains = sum(1 for config in self.domains.values() if config.get('active', True))
        domains_with_ssl = sum(1 for config in self.domains.values() if config.get('ssl_enabled', True))
        
        return {
            'total_domains': total_domains,
            'active_domains': active_domains,
            'domains_with_ssl': domains_with_ssl,
            'cache_size': len(self.domain_cache)
        }
    
    def _save_domains(self):
        """Guarda los dominios en la configuración"""
        self.config_manager.set('custom_domains.domains', self.domains)
    
    def cleanup_cache(self):
        """Limpia la cache expirada"""
        current_time = time.time()
        expired_keys = []
        
        with self.cache_lock:
            for hostname, cache_data in self.domain_cache.items():
                if current_time - cache_data.get('cached_at', 0) > 300:  # 5 minutos
                    expired_keys.append(hostname)
            
            for key in expired_keys:
                del self.domain_cache[key]
        
        if expired_keys:
            logging.debug(f"Cache limpiada: {len(expired_keys)} entradas expiradas removidas")