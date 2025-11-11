import logging
import threading
import time
import gzip
import zlib
from typing import Dict, Any, Optional
from pathlib import Path

class CacheManager:
    """Gestor de cache y compresión para optimización"""
    
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.cache_enabled = self.config_manager.get('performance.cache_enabled', True)
        self.compression_enabled = self.config_manager.get('performance.compression_enabled', True)
        self.gzip_level = self.config_manager.get('performance.gzip_level', 6)
        
        self.file_cache: Dict[str, dict] = {}
        self.response_cache: Dict[str, dict] = {}
        self.cache_lock = threading.Lock()
        
        # Estadísticas
        self.stats = {
            'file_hits': 0,
            'file_misses': 0,
            'response_hits': 0,
            'response_misses': 0,
            'compression_savings': 0
        }
        
        # Iniciar limpieza periódica
        self.cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self.cleanup_thread.start()
        
        logging.info("CacheManager inicializado")
    
    def compress_content(self, content: bytes, content_type: str) -> Tuple[bytes, str, bool]:
        """Comprime contenido si es apropiado"""
        if not self.compression_enabled:
            return content, 'identity', False
        
        # Tipos de contenido que se benefician de la compresión
        compressible_types = [
            'text/html', 'text/css', 'text/javascript', 'application/javascript',
            'application/json', 'application/xml', 'text/plain', 'text/xml'
        ]
        
        if not any(ct in content_type for ct in compressible_types):
            return content, 'identity', False
        
        # Verificar si el contenido es suficientemente grande para comprimir
        if len(content) < 1024:  # 1KB mínimo
            return content, 'identity', False
        
        try:
            # Comprimir con gzip
            compressed = gzip.compress(content, compresslevel=self.gzip_level)
            
            # Verificar si la compresión es efectiva
            if len(compressed) < len(content) * 0.9:  # Al menos 10% de reducción
                savings = len(content) - len(compressed)
                self.stats['compression_savings'] += savings
                return compressed, 'gzip', True
            else:
                return content, 'identity', False
                
        except Exception as e:
            logging.warning(f"Error comprimiendo contenido: {e}")
            return content, 'identity', False
    
    def cache_file(self, file_path: str, content: bytes, content_type: str) -> bool:
        """Cachea un archivo en memoria"""
        if not self.cache_enabled:
            return False
        
        try:
            file_key = f"file:{file_path}"
            compressed_content, encoding, was_compressed = self.compress_content(content, content_type)
            
            with self.cache_lock:
                self.file_cache[file_key] = {
                    'content': compressed_content,
                    'content_type': content_type,
                    'encoding': encoding,
                    'was_compressed': was_compressed,
                    'size': len(content),
                    'compressed_size': len(compressed_content),
                    'cached_at': time.time(),
                    'last_accessed': time.time()
                }
            
            logging.debug(f"Archivo cacheado: {file_path} ({len(content)} -> {len(compressed_content)} bytes)")
            return True
            
        except Exception as e:
            logging.error(f"Error cacheando archivo {file_path}: {e}")
            return False
    
    def get_cached_file(self, file_path: str) -> Optional[dict]:
        """Obtiene un archivo del cache"""
        if not self.cache_enabled:
            return None
        
        file_key = f"file:{file_path}"
        
        with self.cache_lock:
            if file_key in self.file_cache:
                cache_entry = self.file_cache[file_key]
                cache_entry['last_accessed'] = time.time()
                self.stats['file_hits'] += 1
                return cache_entry
            else:
                self.stats['file_misses'] += 1
                return None
    
    def cache_response(self, request_key: str, response_data: dict) -> bool:
        """Cachea una respuesta HTTP"""
        if not self.cache_enabled:
            return False
        
        try:
            with self.cache_lock:
                self.response_cache[request_key] = {
                    'data': response_data,
                    'cached_at': time.time(),
                    'last_accessed': time.time()
                }
            
            logging.debug(f"Respuesta cacheada: {request_key}")
            return True
            
        except Exception as e:
            logging.error(f"Error cacheando respuesta {request_key}: {e}")
            return False
    
    def get_cached_response(self, request_key: str) -> Optional[dict]:
        """Obtiene una respuesta del cache"""
        if not self.cache_enabled:
            return None
        
        with self.cache_lock:
            if request_key in self.response_cache:
                cache_entry = self.response_cache[request_key]
                cache_entry['last_accessed'] = time.time()
                self.stats['response_hits'] += 1
                return cache_entry['data']
            else:
                self.stats['response_misses'] += 1
                return None
    
    def invalidate_file_cache(self, file_path: str = None):
        """Invalida el cache de archivos"""
        with self.cache_lock:
            if file_path:
                file_key = f"file:{file_path}"
                if file_key in self.file_cache:
                    del self.file_cache[file_key]
                    logging.debug(f"Cache invalidado para: {file_path}")
            else:
                invalidated_count = len(self.file_cache)
                self.file_cache.clear()
                logging.info(f"Cache de archivos completamente invalidado: {invalidated_count} entradas")
    
    def invalidate_response_cache(self, pattern: str = None):
        """Invalida el cache de respuestas"""
        with self.cache_lock:
            if pattern:
                keys_to_remove = [key for key in self.response_cache.keys() if pattern in key]
                for key in keys_to_remove:
                    del self.response_cache[key]
                logging.debug(f"Cache de respuestas invalidado para patrón: {pattern} ({len(keys_to_remove)} entradas)")
            else:
                invalidated_count = len(self.response_cache)
                self.response_cache.clear()
                logging.info(f"Cache de respuestas completamente invalidado: {invalidated_count} entradas")
    
    def get_cache_stats(self) -> dict:
        """Obtiene estadísticas del cache"""
        with self.cache_lock:
            file_cache_size = sum(entry.get('compressed_size', 0) for entry in self.file_cache.values())
            response_cache_count = len(self.response_cache)
            
            total_hits = self.stats['file_hits'] + self.stats['response_hits']
            total_misses = self.stats['file_misses'] + self.stats['response_misses']
            total_requests = total_hits + total_misses
            
            hit_rate = total_hits / total_requests if total_requests > 0 else 0
            
            return {
                'file_cache': {
                    'entries': len(self.file_cache),
                    'size_bytes': file_cache_size,
                    'hits': self.stats['file_hits'],
                    'misses': self.stats['file_misses'],
                    'hit_rate': self.stats['file_hits'] / (self.stats['file_hits'] + self.stats['file_misses']) 
                                if (self.stats['file_hits'] + self.stats['file_misses']) > 0 else 0
                },
                'response_cache': {
                    'entries': response_cache_count,
                    'hits': self.stats['response_hits'],
                    'misses': self.stats['response_misses'],
                    'hit_rate': self.stats['response_hits'] / (self.stats['response_hits'] + self.stats['response_misses']) 
                                if (self.stats['response_hits'] + self.stats['response_misses']) > 0 else 0
                },
                'compression': {
                    'savings_bytes': self.stats['compression_savings'],
                    'enabled': self.compression_enabled
                },
                'overall': {
                    'hit_rate': hit_rate,
                    'total_requests': total_requests
                }
            }
    
    def _cleanup_loop(self):
        """Limpia el cache periódicamente"""
        while True:
            try:
                time.sleep(300)  # 5 minutos
                self._cleanup_expired()
            except Exception as e:
                logging.error(f"Error en cleanup loop: {e}")
    
    def _cleanup_expired(self):
        """Limpia entradas expiradas del cache"""
        current_time = time.time()
        max_age = 3600  # 1 hora
        
        with self.cache_lock:
            # Limpiar cache de archivos
            files_removed = 0
            keys_to_remove = []
            
            for key, entry in self.file_cache.items():
                if current_time - entry['last_accessed'] > max_age:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.file_cache[key]
                files_removed += 1
            
            # Limpiar cache de respuestas
            responses_removed = 0
            keys_to_remove = []
            
            for key, entry in self.response_cache.items():
                if current_time - entry['last_accessed'] > max_age:
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self.response_cache[key]
                responses_removed += 1
            
            if files_removed > 0 or responses_removed > 0:
                logging.debug(f"Cache limpiado: {files_removed} archivos, {responses_removed} respuestas")