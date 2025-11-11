import http.server
import socketserver
import threading
import time
import os
import json
import logging
from urllib.parse import urlparse, parse_qs
from typing import Dict, List, Callable

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Manejador personalizado de requests HTTP"""
    
    def __init__(self, *args, **kwargs):
        self.server_manager = kwargs.pop('server_manager', None)
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Maneja requests GET"""
        logging.info(f"GET request para: {self.path}")
        
        # Estadísticas
        if self.server_manager:
            self.server_manager.add_request()
        
        # Servir archivos estáticos o aplicar lógica personalizada
        if self.path == '/server-info':
            self._serve_server_info()
        elif self.path == '/status':
            self._serve_status()
        else:
            # Comportamiento por defecto: servir archivos
            super().do_GET()
    
    def do_POST(self):
        """Maneja requests POST"""
        logging.info(f"POST request para: {self.path}")
        
        if self.server_manager:
            self.server_manager.add_request()
        
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
            logging.info(f"Datos POST: {data}")
        except:
            data = {}
        
        if self.path == '/api/upload':
            self._handle_upload(data)
        elif self.path == '/api/project':
            self._handle_project_api(data)
        else:
            self._send_error(404, "Endpoint no encontrado")
    
    def do_OPTIONS(self):
        """Maneja preflight requests CORS"""
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()
    
    def _set_cors_headers(self):
        """Configura headers CORS"""
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
    
    def _serve_server_info(self):
        """Sirve información del servidor"""
        info = {
            "name": "LocalHost Pro Server",
            "version": "1.0.0",
            "status": "running",
            "uptime": self.server_manager.get_uptime() if self.server_manager else 0,
            "requests_served": self.server_manager.get_request_count() if self.server_manager else 0
        }
        
        self._send_json_response(200, info)
    
    def _serve_status(self):
        """Sirve estado del servidor"""
        status = {
            "active": True,
            "timestamp": time.time(),
            "projects_loaded": len(self.server_manager.get_projects()) if self.server_manager else 0
        }
        
        self._send_json_response(200, status)
    
    def _handle_upload(self, data):
        """Maneja upload de archivos"""
        # Por implementar en siguientes versiones
        response = {
            "status": "success",
            "message": "Upload functionality coming soon"
        }
        self._send_json_response(200, response)
    
    def _handle_project_api(self, data):
        """Maneja API de proyectos"""
        action = data.get('action', '')
        
        if action == 'list':
            projects = self.server_manager.get_projects() if self.server_manager else []
            self._send_json_response(200, {"projects": projects})
        else:
            self._send_json_response(400, {"error": "Acción no válida"})
    
    def _send_json_response(self, status_code: int, data: dict):
        """Envía respuesta JSON"""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self._set_cors_headers()
        self.end_headers()
        
        response_json = json.dumps(data, indent=2)
        self.wfile.write(response_json.encode('utf-8'))
    
    def _send_error(self, status_code: int, message: str):
        """Envía error personalizado"""
        error_data = {
            "error": True,
            "code": status_code,
            "message": message
        }
        self._send_json_response(status_code, error_data)
    
    def log_message(self, format, *args):
        """Personaliza los logs del servidor"""
        client_ip = self.client_address[0]
        log_message = f"{client_ip} - {format % args}"
        logging.info(log_message)

class WebServer:
    """Servidor web principal"""
    
    def __init__(self, port=8080, web_root='./web_projects'):
        self.port = port
        self.web_root = web_root
        self.handler = None
        self.server = None
        self.thread = None
        self.is_running = False
        self.start_time = None
        self.request_count = 0
        self.projects = {}
        
        # Crear directorio raíz web si no existe
        os.makedirs(self.web_root, exist_ok=True)
        
        logging.info(f"Servidor web inicializado en puerto {port}")
    
    def start(self):
        """Inicia el servidor web"""
        if self.is_running:
            logging.warning("El servidor ya está ejecutándose")
            return False
        
        try:
            # Configurar el handler personalizado
            self.handler = lambda *args: CustomHTTPRequestHandler(
                *args, 
                directory=self.web_root,
                server_manager=self
            )
            
            # Crear y configurar el servidor
            self.server = socketserver.TCPServer(("", self.port), self.handler)
            self.server.allow_reuse_address = True
            
            # Iniciar en un hilo separado
            self.thread = threading.Thread(target=self._run_server)
            self.thread.daemon = True
            self.thread.start()
            
            self.is_running = True
            self.start_time = time.time()
            self.request_count = 0
            
            logging.info(f"Servidor web iniciado en http://localhost:{self.port}")
            logging.info(f"Directorio web: {os.path.abspath(self.web_root)}")
            return True
            
        except Exception as e:
            logging.error(f"Error iniciando servidor web: {e}")
            return False
    
    def _run_server(self):
        """Ejecuta el servidor en el hilo"""
        try:
            self.server.serve_forever()
        except Exception as e:
            logging.error(f"Error en servidor web: {e}")
        finally:
            self.is_running = False
    
    def stop(self):
        """Detiene el servidor web"""
        if not self.is_running:
            return True
        
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            
            self.is_running = False
            logging.info("Servidor web detenido")
            return True
            
        except Exception as e:
            logging.error(f"Error deteniendo servidor web: {e}")
            return False
    
    def restart(self):
        """Reinicia el servidor web"""
        logging.info("Reiniciando servidor web...")
        self.stop()
        time.sleep(1)  # Pequeña pausa
        return self.start()
    
    def get_uptime(self):
        """Obtiene el tiempo de actividad del servidor"""
        if self.start_time:
            return time.time() - self.start_time
        return 0
    
    def add_request(self):
        """Aumenta el contador de requests"""
        self.request_count += 1
    
    def get_request_count(self):
        """Obtiene el número total de requests"""
        return self.request_count
    
    def create_project(self, project_name: str, project_type: str = "static"):
        """Crea un nuevo proyecto web"""
        project_path = os.path.join(self.web_root, project_name)
        
        try:
            os.makedirs(project_path, exist_ok=True)
            
            # Crear estructura básica según el tipo
            if project_type == "static":
                self._create_static_project(project_path, project_name)
            elif project_type == "html":
                self._create_html_project(project_path, project_name)
            
            self.projects[project_name] = {
                "name": project_name,
                "path": project_path,
                "type": project_type,
                "created_at": time.time(),
                "url": f"http://localhost:{self.port}/{project_name}"
            }
            
            logging.info(f"Proyecto creado: {project_name} ({project_type})")
            return True
            
        except Exception as e:
            logging.error(f"Error creando proyecto {project_name}: {e}")
            return False
    
    def _create_static_project(self, project_path: str, project_name: str):
        """Crea la estructura para un proyecto estático"""
        # Crear index.html básico
        index_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - LocalHost Pro</title>
    <style>
        body {{ 
            font-family: Arial, sans-serif; 
            margin: 40px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }}
        .container {{ 
            max-width: 800px; 
            margin: 0 auto; 
            background: rgba(255,255,255,0.1);
            padding: 30px;
            border-radius: 10px;
            backdrop-filter: blur(10px);
        }}
        h1 {{ color: #fff; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 {project_name}</h1>
        <p>¡Tu proyecto está funcionando correctamente en LocalHost Pro!</p>
        <p><strong>URL Local:</strong> http://localhost:{self.port}/{project_name}</p>
        <p><strong>Directorio:</strong> {project_path}</p>
        
        <h2>📊 Información del Servidor</h2>
        <ul>
            <li>Servidor: LocalHost Pro</li>
            <li>Versión: 1.0.0</li>
            <li>Estado: Activo</li>
        </ul>
    </div>
</body>
</html>"""
        
        with open(os.path.join(project_path, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_html)
        
        # Crear directorio para assets
        os.makedirs(os.path.join(project_path, "css"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "js"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "images"), exist_ok=True)
    
    def _create_html_project(self, project_path: str, project_name: str):
        """Crea la estructura para un proyecto HTML simple"""
        # Similar al estático pero con estructura más básica
        self._create_static_project(project_path, project_name)
    
    def delete_project(self, project_name: str):
        """Elimina un proyecto"""
        if project_name not in self.projects:
            return False
        
        try:
            import shutil
            project_path = self.projects[project_name]["path"]
            shutil.rmtree(project_path)
            del self.projects[project_name]
            
            logging.info(f"Proyecto eliminado: {project_name}")
            return True
            
        except Exception as e:
            logging.error(f"Error eliminando proyecto {project_name}: {e}")
            return False
    
    def get_projects(self):
        """Obtiene la lista de proyectos"""
        return list(self.projects.values())
    
    def get_project(self, project_name: str):
        """Obtiene un proyecto específico"""
        return self.projects.get(project_name)
    
    def get_status(self):
        """Obtiene el estado del servidor"""
        return {
            "running": self.is_running,
            "port": self.port,
            "web_root": self.web_root,
            "uptime": self.get_uptime(),
            "requests_served": self.request_count,
            "projects_count": len(self.projects)
        }