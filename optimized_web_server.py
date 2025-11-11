import http.server
import socketserver
import threading
import time
import os
import json
import logging
from urllib.parse import urlparse, parse_qs
from typing import Dict, List, Callable
from ..performance.cache_manager import CacheManager
from ..domains.domain_manager import DomainManager

class OptimizedHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Manejador HTTP optimizado con cache y dominios"""
    
    def __init__(self, *args, **kwargs):
        self.server_manager = kwargs.pop('server_manager', None)
        self.cache_manager = kwargs.pop('cache_manager', None)
        self.domain_manager = kwargs.pop('domain_manager', None)
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Maneja requests GET optimizados"""
        start_time = time.time()
        
        # Estadísticas
        if self.server_manager:
            self.server_manager.add_request()
        
        # Resolver dominio personalizado si está habilitado
        resolved_domain = None
        if self.domain_manager and self.domain_manager.is_enabled():
            host = self.headers.get('Host', '').split(':')[0]
            resolved_domain = self.domain_manager.resolve_domain(host)
        
        # Verificar cache primero
        cache_key = self._generate_cache_key()
        cached_response = self.cache_manager.get_cached_response(cache_key) if self.cache_manager else None
        
        if cached_response:
            # Servir desde cache
            self._serve_cached_response(cached_response)
            processing_time = (time.time() - start_time) * 1000
            logging.debug(f"Request servido desde cache: {self.path} ({processing_time:.1f}ms)")
            return
        
        # Comportamiento normal
        if self.path == '/server-info':
            self._serve_server_info()
        elif self.path == '/status':
            self._serve_status()
        elif self.path.startswith('/api/'):
            self._serve_api_request()
        else:
            # Servir archivos con cache
            self._serve_file_with_cache()
        
        processing_time = (time.time() - start_time) * 1000
        logging.info(f"GET {self.path} - {processing_time:.1f}ms")
    
    def _generate_cache_key(self) -> str:
        """Genera una clave única para el cache"""
        host = self.headers.get('Host', '')
        user_agent = self.headers.get('User-Agent', '')
        accept_encoding = self.headers.get('Accept-Encoding', '')
        
        return f"{host}:{self.path}:{user_agent}:{accept_encoding}"
    
    def _serve_cached_response(self, cached_data: dict):
        """Sirve una respuesta desde el cache"""
        try:
            self.send_response(200)
            
            # Headers desde cache
            for header, value in cached_data.get('headers', {}).items():
                self.send_header(header, value)
            
            # Content-Encoding si está comprimido
            if cached_data.get('compressed'):
                self.send_header('Content-Encoding', 'gzip')
            
            self.end_headers()
            
            # Enviar contenido
            self.wfile.write(cached_data['content'])
            
        except Exception as e:
            logging.error(f"Error sirviendo respuesta cacheada: {e}")
            # Fallback a comportamiento normal
            super().do_GET()
    
    def _serve_file_with_cache(self):
        """Sirve archivos con sistema de cache"""
        try:
            # Obtener path del archivo
            file_path = self.translate_path(self.path)
            
            # Verificar si es un directorio
            if os.path.isdir(file_path):
                # Buscar index.html
                index_path = os.path.join(file_path, 'index.html')
                if os.path.exists(index_path):
                    file_path = index_path
                else:
                    # Listar directorio
                    self._list_directory(file_path)
                    return
            
            # Verificar si el archivo existe
            if not os.path.exists(file_path):
                self.send_error(404, "File not found")
                return
            
            # Verificar cache de archivos
            cached_file = None
            if self.cache_manager:
                cached_file = self.cache_manager.get_cached_file(file_path)
            
            if cached_file:
                # Servir desde cache
                self.send_response(200)
                self.send_header('Content-type', cached_file['content_type'])
                
                if cached_file['encoding'] != 'identity':
                    self.send_header('Content-Encoding', cached_file['encoding'])
                
                self.send_header('Content-Length', str(len(cached_file['content'])))
                self.send_header('X-Cache', 'HIT')
                self.end_headers()
                
                self.wfile.write(cached_file['content'])
                
            else:
                # Leer y cachear archivo
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Determinar content type
                content_type = self.guess_type(file_path)
                
                # Cachear archivo
                if self.cache_manager:
                    self.cache_manager.cache_file(file_path, content, content_type)
                
                # Comprimir contenido si es apropiado
                compressed_content, encoding, was_compressed = self.cache_manager.compress_content(
                    content, content_type
                ) if self.cache_manager else (content, 'identity', False)
                
                # Enviar respuesta
                self.send_response(200)
                self.send_header('Content-type', content_type)
                self.send_header('Content-Length', str(len(compressed_content)))
                
                if encoding != 'identity':
                    self.send_header('Content-Encoding', encoding)
                
                self.send_header('X-Cache', 'MISS')
                self.end_headers()
                
                self.wfile.write(compressed_content)
                
        except Exception as e:
            logging.error(f"Error sirviendo archivo {self.path}: {e}")
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def _serve_api_request(self):
        """Maneja requests a la API"""
        if self.path == '/api/stats':
            self._serve_api_stats()
        elif self.path == '/api/cache/info':
            self._serve_cache_info()
        elif self.path == '/api/domains':
            self._serve_domains_api()
        else:
            self._send_error(404, "API endpoint not found")
    
    def _serve_api_stats(self):
        """Sirve estadísticas de la API"""
        stats = {
            "server": {
                "uptime": self.server_manager.get_uptime() if self.server_manager else 0,
                "requests_served": self.server_manager.get_request_count() if self.server_manager else 0,
                "active_connections": threading.active_count() - 1  # Excluir main thread
            },
            "cache": self.cache_manager.get_cache_stats() if self.cache_manager else {},
            "domains": self.domain_manager.get_domain_stats() if self.domain_manager else {}
        }
        
        self._send_json_response(200, stats)
        
        # Cachear respuesta
        if self.cache_manager:
            cache_key = self._generate_cache_key()
            cache_data = {
                'content': json.dumps(stats, indent=2).encode('utf-8'),
                'headers': {'Content-type': 'application/json'},
                'compressed': False
            }
            self.cache_manager.cache_response(cache_key, cache_data)
    
    def _serve_cache_info(self):
        """Sirve información del cache"""
        if not self.cache_manager:
            self._send_json_response(200, {"enabled": False})
            return
        
        cache_stats = self.cache_manager.get_cache_stats()
        self._send_json_response(200, cache_stats)
    
    def _serve_domains_api(self):
        """Sirve API de dominios"""
        if not self.domain_manager or not self.domain_manager.is_enabled():
            self._send_json_response(200, {"enabled": False, "domains": []})
            return
        
        domains = self.domain_manager.get_all_domains()
        self._send_json_response(200, {
            "enabled": True,
            "domains": domains
        })
    
    def _send_json_response(self, status_code: int, data: dict):
        """Envía respuesta JSON optimizada"""
        json_data = json.dumps(data, indent=2)
        
        # Comprimir respuesta si es posible
        compressed_data, encoding, was_compressed = self.cache_manager.compress_content(
            json_data.encode('utf-8'), 'application/json'
        ) if self.cache_manager else (json_data.encode('utf-8'), 'identity', False)
        
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(compressed_data)))
        
        if encoding != 'identity':
            self.send_header('Content-Encoding', encoding)
        
        self.end_headers()
        self.wfile.write(compressed_data)
    
    def log_message(self, format, *args):
        """Personaliza los logs del servidor optimizado"""
        client_ip = self.client_address[0]
        processing_time = getattr(self, '_processing_time', 0)
        
        if processing_time > 0:
            log_message = f"{client_ip} - {format % args} - {processing_time:.1f}ms"
        else:
            log_message = f"{client_ip} - {format % args}"
        
        logging.info(log_message)

class OptimizedWebServer:
    """Servidor web optimizado con cache y dominios"""
    
    def __init__(self, port=8080, web_root='./web_projects', 
                 config_manager=None, domain_manager=None, cache_manager=None):
        self.port = port
        self.web_root = web_root
        self.config_manager = config_manager
        self.domain_manager = domain_manager
        self.cache_manager = cache_manager
        
        self.handler = None
        self.server = None
        self.thread = None
        self.is_running = False
        self.start_time = None
        self.request_count = 0
        self.projects = {}
        
        # Crear directorio raíz web si no existe
        os.makedirs(self.web_root, exist_ok=True)
        
        logging.info(f"Servidor web optimizado inicializado en puerto {port}")
    
    def start(self):
        """Inicia el servidor web optimizado"""
        if self.is_running:
            logging.warning("El servidor ya está ejecutándose")
            return False
        
        try:
            # Configurar el handler optimizado
            self.handler = lambda *args: OptimizedHTTPRequestHandler(
                *args, 
                directory=self.web_root,
                server_manager=self,
                cache_manager=self.cache_manager,
                domain_manager=self.domain_manager
            )
            
            # Crear y configurar el servidor
            self.server = socketserver.TCPServer(("", self.port), self.handler)
            self.server.allow_reuse_address = True
            
            # Configurar timeout
            self.server.timeout = self.config_manager.get('web_server.timeout', 30) if self.config_manager else 30
            
            # Iniciar en un hilo separado
            self.thread = threading.Thread(target=self._run_server)
            self.thread.daemon = True
            self.thread.start()
            
            self.is_running = True
            self.start_time = time.time()
            self.request_count = 0
            
            logging.info(f"Servidor web optimizado iniciado en http://localhost:{self.port}")
            logging.info(f"Cache: {'Activado' if self.cache_manager and self.cache_manager.cache_enabled else 'Desactivado'}")
            logging.info(f"Compresión: {'Activada' if self.cache_manager and self.cache_manager.compression_enabled else 'Desactivada'}")
            logging.info(f"Dominios personalizados: {'Activados' if self.domain_manager and self.domain_manager.is_enabled() else 'Desactivados'}")
            
            return True
            
        except Exception as e:
            logging.error(f"Error iniciando servidor web optimizado: {e}")
            return False
    
    def _run_server(self):
        """Ejecuta el servidor en el hilo"""
        try:
            self.server.serve_forever()
        except Exception as e:
            logging.error(f"Error en servidor web optimizado: {e}")
        finally:
            self.is_running = False
    
    def stop(self):
        """Detiene el servidor web optimizado"""
        if not self.is_running:
            return True
        
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            
            self.is_running = False
            logging.info("Servidor web optimizado detenido")
            return True
            
        except Exception as e:
            logging.error(f"Error deteniendo servidor web optimizado: {e}")
            return False
    
    def add_request(self):
        """Aumenta el contador de requests"""
        self.request_count += 1
    
    def get_request_count(self):
        """Obtiene el número total de requests"""
        return self.request_count
    
    def get_uptime(self):
        """Obtiene el tiempo de actividad del servidor"""
        if self.start_time:
            return time.time() - self.start_time
        return 0
    
    def get_performance_stats(self):
        """Obtiene estadísticas de rendimiento"""
        cache_stats = self.cache_manager.get_cache_stats() if self.cache_manager else {}
        domain_stats = self.domain_manager.get_domain_stats() if self.domain_manager else {}
        
        return {
            "uptime": self.get_uptime(),
            "requests_served": self.request_count,
            "cache": cache_stats,
            "domains": domain_stats,
            "active_threads": threading.active_count()
        }