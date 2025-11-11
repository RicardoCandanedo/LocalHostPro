import json
import time
import logging
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from ..security.auth_manager import AuthManager
from ..utils.advanced_config import AdvancedConfigManager

class AdminRequestHandler(BaseHTTPRequestHandler):
    """Handler para el panel de administración web"""
    
    def __init__(self, *args, config_manager: AdvancedConfigManager = None, 
                 auth_manager: AuthManager = None, web_server=None, tunnel_manager=None, **kwargs):
        self.config_manager = config_manager
        self.auth_manager = auth_manager
        self.web_server = web_server
        self.tunnel_manager = tunnel_manager
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Maneja requests GET"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # Verificar autenticación para rutas protegidas
        if not self._check_auth() and path not in ['/admin/login', '/admin/static/']:
            self._redirect_to_login()
            return
        
        # Routing
        if path == '/admin':
            self._serve_admin_dashboard()
        elif path == '/admin/login':
            self._serve_login_page()
        elif path == '/admin/stats':
            self._serve_stats_api()
        elif path == '/admin/tunnels':
            self._serve_tunnels_api()
        elif path == '/admin/projects':
            self._serve_projects_api()
        elif path == '/admin/settings':
            self._serve_settings_page()
        elif path == '/admin/logout':
            self._handle_logout()
        else:
            self._serve_404()
    
    def do_POST(self):
        """Maneja requests POST"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/admin/login':
            self._handle_login()
        elif path == '/admin/settings':
            self._handle_settings_update()
        else:
            self._serve_404()
    
    def _check_auth(self) -> bool:
        """Verifica autenticación mediante cookie de sesión"""
        if not self.auth_manager or not self.auth_manager.is_authentication_enabled():
            return True
        
        cookie_header = self.headers.get('Cookie', '')
        session_token = self._extract_session_token(cookie_header)
        
        if session_token and self.auth_manager.verify_session(session_token, self.client_address[0]):
            return True
        
        return False
    
    def _extract_session_token(self, cookie_header: str) -> Optional[str]:
        """Extrae el token de sesión de las cookies"""
        cookies = cookie_header.split(';')
        for cookie in cookies:
            if 'session_token=' in cookie:
                return cookie.split('session_token=')[1].strip()
        return None
    
    def _redirect_to_login(self):
        """Redirige a la página de login"""
        self.send_response(302)
        self.send_header('Location', '/admin/login')
        self.end_headers()
    
    def _serve_login_page(self):
        """Sirve la página de login"""
        html = """
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>LocalHost Pro - Admin Login</title>
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    margin: 0;
                    padding: 0;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                }
                .login-container {
                    background: white;
                    padding: 2rem;
                    border-radius: 10px;
                    box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                    width: 100%;
                    max-width: 400px;
                }
                .login-header {
                    text-align: center;
                    margin-bottom: 2rem;
                }
                .login-header h1 {
                    color: #333;
                    margin-bottom: 0.5rem;
                }
                .login-header p {
                    color: #666;
                    margin: 0;
                }
                .form-group {
                    margin-bottom: 1.5rem;
                }
                label {
                    display: block;
                    margin-bottom: 0.5rem;
                    color: #333;
                    font-weight: 500;
                }
                input[type="text"],
                input[type="password"] {
                    width: 100%;
                    padding: 0.75rem;
                    border: 2px solid #e1e8ed;
                    border-radius: 5px;
                    font-size: 1rem;
                    transition: border-color 0.3s;
                    box-sizing: border-box;
                }
                input[type="text"]:focus,
                input[type="password"]:focus {
                    outline: none;
                    border-color: #667eea;
                }
                .login-btn {
                    width: 100%;
                    padding: 0.75rem;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    border: none;
                    border-radius: 5px;
                    font-size: 1rem;
                    font-weight: 600;
                    cursor: pointer;
                    transition: transform 0.2s;
                }
                .login-btn:hover {
                    transform: translateY(-2px);
                }
                .error-message {
                    background: #fee;
                    color: #c33;
                    padding: 0.75rem;
                    border-radius: 5px;
                    margin-bottom: 1rem;
                    border: 1px solid #fcc;
                }
            </style>
        </head>
        <body>
            <div class="login-container">
                <div class="login-header">
                    <h1>🚀 LocalHost Pro</h1>
                    <p>Panel de Administración</p>
                </div>
                
                <form method="POST" action="/admin/login">
                    <div class="form-group">
                        <label for="username">Usuario:</label>
                        <input type="text" id="username" name="username" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="password">Contraseña:</label>
                        <input type="password" id="password" name="password" required>
                    </div>
                    
                    <button type="submit" class="login-btn">Iniciar Sesión</button>
                </form>
            </div>
        </body>
        </html>
        """
        
        self._send_html_response(html)
    
    def _serve_admin_dashboard(self):
        """Sirve el dashboard de administración"""
        # Estadísticas básicas
        stats = self._get_system_stats()
        
        html = f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>LocalHost Pro - Admin Dashboard</title>
            <style>
                :root {{
                    --primary: #667eea;
                    --secondary: #764ba2;
                    --success: #10b981;
                    --warning: #f59e0b;
                    --danger: #ef4444;
                    --dark: #1f2937;
                    --light: #f8fafc;
                }}
                
                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}
                
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: var(--light);
                    color: var(--dark);
                }}
                
                .navbar {{
                    background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
                    color: white;
                    padding: 1rem 2rem;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                
                .nav-brand {{
                    font-size: 1.5rem;
                    font-weight: bold;
                }}
                
                .nav-links {{
                    display: flex;
                    gap: 1rem;
                }}
                
                .nav-links a {{
                    color: white;
                    text-decoration: none;
                    padding: 0.5rem 1rem;
                    border-radius: 5px;
                    transition: background 0.3s;
                }}
                
                .nav-links a:hover {{
                    background: rgba(255,255,255,0.2);
                }}
                
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    padding: 2rem;
                }}
                
                .stats-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 1.5rem;
                    margin-bottom: 2rem;
                }}
                
                .stat-card {{
                    background: white;
                    padding: 1.5rem;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    border-left: 4px solid var(--primary);
                }}
                
                .stat-value {{
                    font-size: 2rem;
                    font-weight: bold;
                    color: var(--primary);
                    margin-bottom: 0.5rem;
                }}
                
                .stat-label {{
                    color: #6b7280;
                    font-size: 0.9rem;
                }}
                
                .section {{
                    background: white;
                    padding: 1.5rem;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    margin-bottom: 2rem;
                }}
                
                .section h2 {{
                    margin-bottom: 1rem;
                    color: var(--dark);
                    border-bottom: 2px solid var(--light);
                    padding-bottom: 0.5rem;
                }}
                
                .btn {{
                    display: inline-block;
                    padding: 0.5rem 1rem;
                    background: var(--primary);
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    border: none;
                    cursor: pointer;
                    transition: background 0.3s;
                }}
                
                .btn:hover {{
                    background: var(--secondary);
                }}
                
                table {{
                    width: 100%;
                    border-collapse: collapse;
                }}
                
                th, td {{
                    padding: 0.75rem;
                    text-align: left;
                    border-bottom: 1px solid #e5e7eb;
                }}
                
                th {{
                    background: var(--light);
                    font-weight: 600;
                }}
            </style>
        </head>
        <body>
            <nav class="navbar">
                <div class="nav-brand">🚀 LocalHost Pro - Admin</div>
                <div class="nav-links">
                    <a href="/admin">Dashboard</a>
                    <a href="/admin/tunnels">Túneles</a>
                    <a href="/admin/projects">Proyectos</a>
                    <a href="/admin/settings">Configuración</a>
                    <a href="/admin/logout">Cerrar Sesión</a>
                </div>
            </nav>
            
            <div class="container">
                <h1>Dashboard del Sistema</h1>
                
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value">{stats['tunnel_count']}</div>
                        <div class="stat-label">Túneles Activos</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{stats['project_count']}</div>
                        <div class="stat-label">Proyectos</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{stats['request_count']}</div>
                        <div class="stat-label">Requests Totales</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{stats['uptime']}</div>
                        <div class="stat-label">Uptime</div>
                    </div>
                </div>
                
                <div class="section">
                    <h2>Túneles Activos</h2>
                    <div id="tunnels-list">
                        <p>Cargando túneles...</p>
                    </div>
                </div>
                
                <div class="section">
                    <h2>Acciones Rápidas</h2>
                    <a href="/admin/tunnels" class="btn">Gestionar Túneles</a>
                    <a href="/admin/projects" class="btn">Gestionar Proyectos</a>
                    <a href="/admin/settings" class="btn">Configuración</a>
                </div>
            </div>
            
            <script>
                // Cargar túneles activos
                fetch('/admin/tunnels')
                    .then(response => response.json())
                    .then(data => {{
                        const tunnelsList = document.getElementById('tunnels-list');
                        if (data.tunnels && data.tunnels.length > 0) {{
                            let html = '<table><tr><th>Subdominio</th><th>Puerto Local</th><th>URL Pública</th><th>Estado</th></tr>';
                            data.tunnels.forEach(tunnel => {{
                                html += `<tr>
                                    <td>${{tunnel.subdomain}}</td>
                                    <td>${{tunnel.local_port}}</td>
                                    <td><a href="${{tunnel.public_url}}" target="_blank">${{tunnel.public_url}}</a></td>
                                    <td>${{tunnel.connected ? '🟢 Conectado' : '🔴 Desconectado'}}</td>
                                </tr>`;
                            }});
                            html += '</table>';
                            tunnelsList.innerHTML = html;
                        }} else {{
                            tunnelsList.innerHTML = '<p>No hay túneles activos</p>';
                        }}
                    }})
                    .catch(error => {{
                        console.error('Error cargando túneles:', error);
                        document.getElementById('tunnels-list').innerHTML = '<p>Error cargando túneles</p>';
                    }});
            </script>
        </body>
        </html>
        """
        
        self._send_html_response(html)
    
    def _handle_login(self):
        """Maneja el login del administrador"""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')
        params = parse_qs(post_data)
        
        username = params.get('username', [''])[0]
        password = params.get('password', [''])[0]
        
        success, result = self.auth_manager.authenticate(username, password, self.client_address[0])
        
        if success:
            # Establecer cookie de sesión
            self.send_response(302)
            self.send_header('Location', '/admin')
            self.send_header('Set-Cookie', f'session_token={result}; HttpOnly; Path=/admin; Max-Age=28800')  # 8 horas
            self.end_headers()
        else:
            # Mostrar error de login
            error_html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Login Failed</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 2rem; }
                    .error { background: #fee; color: #c33; padding: 1rem; border-radius: 5px; margin-bottom: 1rem; }
                </style>
            </head>
            <body>
                <div class="error">
                    <h3>Error de Autenticación</h3>
                    <p>Usuario o contraseña incorrectos.</p>
                </div>
                <p><a href="/admin/login">Volver a intentar</a></p>
            </body>
            </html>
            """
            self._send_html_response(error_html)
    
    def _handle_logout(self):
        """Maneja el logout"""
        cookie_header = self.headers.get('Cookie', '')
        session_token = self._extract_session_token(cookie_header)
        
        if session_token:
            self.auth_manager.logout(session_token)
        
        self.send_response(302)
        self.send_header('Location', '/admin/login')
        self.send_header('Set-Cookie', 'session_token=; HttpOnly; Path=/admin; Expires=Thu, 01 Jan 1970 00:00:00 GMT')
        self.end_headers()
    
    def _serve_stats_api(self):
        """Sirve estadísticas del sistema en JSON"""
        stats = self._get_system_stats()
        self._send_json_response(stats)
    
    def _serve_tunnels_api(self):
        """Sirve información de túneles en JSON"""
        if self.tunnel_manager:
            tunnels = self.tunnel_manager.get_all_tunnels()
            self._send_json_response({"tunnels": tunnels})
        else:
            self._send_json_response({"tunnels": []})
    
    def _serve_projects_api(self):
        """Sirve información de proyectos en JSON"""
        # Implementar según tu estructura de proyectos
        self._send_json_response({"projects": []})
    
    def _serve_settings_page(self):
        """Sirve la página de configuración"""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Configuración - LocalHost Pro Admin</title>
        </head>
        <body>
            <h1>Configuración del Sistema</h1>
            <p>Página de configuración en desarrollo...</p>
            <a href="/admin">Volver al Dashboard</a>
        </body>
        </html>
        """
        self._send_html_response(html)
    
    def _handle_settings_update(self):
        """Maneja actualizaciones de configuración"""
        # Implementar actualización de configuración
        self._send_json_response({"status": "success", "message": "Configuración actualizada"})
    
    def _serve_404(self):
        """Sirve error 404"""
        self.send_response(404)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>404 - Página no encontrada</title>
        </head>
        <body>
            <h1>404 - Página no encontrada</h1>
            <p><a href="/admin">Volver al Dashboard</a></p>
        </body>
        </html>
        """
        self.wfile.write(html.encode('utf-8'))
    
    def _send_html_response(self, html: str, status_code: int = 200):
        """Envía una respuesta HTML"""
        self.send_response(status_code)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def _send_json_response(self, data: dict, status_code: int = 200):
        """Envía una respuesta JSON"""
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def _get_system_stats(self) -> dict:
        """Obtiene estadísticas del sistema"""
        tunnel_count = len(self.tunnel_manager.get_all_tunnels()) if self.tunnel_manager else 0
        project_count = 0  # Implementar según tu sistema de proyectos
        request_count = self.web_server.get_request_count() if self.web_server else 0
        uptime = self.web_server.get_uptime() if self.web_server else 0
        
        # Formatear uptime
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        uptime_str = f"{hours:02d}:{minutes:02d}"
        
        return {
            "tunnel_count": tunnel_count,
            "project_count": project_count,
            "request_count": request_count,
            "uptime": uptime_str
        }