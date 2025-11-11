import os
import json
import shutil
import logging
from typing import Dict, List, Optional

class ProjectManager:
    """Gestiona proyectos web y sus configuraciones"""
    
    def __init__(self, projects_root: str = "./web_projects"):
        self.projects_root = projects_root
        self.projects_file = os.path.join(projects_root, "projects.json")
        self.projects: Dict = {}
        
        self._ensure_directory_exists()
        self._load_projects()
    
    def _ensure_directory_exists(self):
        """Asegura que exista el directorio de proyectos"""
        os.makedirs(self.projects_root, exist_ok=True)
    
    def _load_projects(self):
        """Carga proyectos desde archivo JSON"""
        try:
            if os.path.exists(self.projects_file):
                with open(self.projects_file, 'r', encoding='utf-8') as f:
                    self.projects = json.load(f)
            else:
                self.projects = {}
                self._save_projects()
                
            logging.info(f"Proyectos cargados: {len(self.projects)}")
            
        except Exception as e:
            logging.error(f"Error cargando proyectos: {e}")
            self.projects = {}
    
    def _save_projects(self):
        """Guarda proyectos en archivo JSON"""
        try:
            with open(self.projects_file, 'w', encoding='utf-8') as f:
                json.dump(self.projects, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logging.error(f"Error guardando proyectos: {e}")
    
    def create_project(self, name: str, project_type: str = "static", 
                      template: str = "basic", description: str = "") -> bool:
        """Crea un nuevo proyecto web"""
        
        # Validar nombre
        if not name or not name.strip():
            logging.error("Nombre de proyecto vacío")
            return False
        
        name = name.strip()
        
        # Verificar si ya existe
        if name in self.projects:
            logging.error(f"El proyecto {name} ya existe")
            return False
        
        project_path = os.path.join(self.projects_root, name)
        
        try:
            # Crear directorio del proyecto
            os.makedirs(project_path, exist_ok=True)
            
            # Crear estructura según tipo y template
            self._create_project_structure(project_path, project_type, template, name)
            
            # Guardar metadata del proyecto
            self.projects[name] = {
                "name": name,
                "type": project_type,
                "template": template,
                "path": project_path,
                "description": description,
                "created_at": self._get_timestamp(),
                "updated_at": self._get_timestamp(),
                "status": "active"
            }
            
            self._save_projects()
            logging.info(f"Proyecto creado: {name} ({project_type})")
            return True
            
        except Exception as e:
            logging.error(f"Error creando proyecto {name}: {e}")
            # Limpiar en caso de error
            if os.path.exists(project_path):
                shutil.rmtree(project_path)
            return False
    
    def _create_project_structure(self, project_path: str, project_type: str, 
                                template: str, project_name: str):
        """Crea la estructura de archivos del proyecto"""
        
        if project_type == "static":
            self._create_static_structure(project_path, template, project_name)
        elif project_type == "html":
            self._create_html_structure(project_path, template, project_name)
        elif project_type == "php":
            self._create_php_structure(project_path, template, project_name)
        else:
            # Tipo por defecto: static
            self._create_static_structure(project_path, template, project_name)
    
    def _create_static_structure(self, project_path: str, template: str, project_name: str):
        """Crea estructura para proyecto estático"""
        
        if template == "dashboard":
            self._create_dashboard_template(project_path, project_name)
        elif template == "basic":
            self._create_basic_template(project_path, project_name)
        elif template == "empty":
            self._create_empty_template(project_path, project_name)
        else:
            self._create_basic_template(project_path, project_name)

    def _create_basic_template(self, project_path: str, project_name: str):
        """Crea template básico HTML/CSS/JS"""
        index_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name}</title>
    <link rel="stylesheet" href="css/style.css">
</head>
<body>
    <header>
        <nav>
            <div class="logo">
                <h1>{project_name}</h1>
            </div>
            <ul class="nav-links">
                <li><a href="#home">Inicio</a></li>
                <li><a href="#about">Acerca de</a></li>
                <li><a href="#contact">Contacto</a></li>
            </ul>
        </nav>
    </header>
    
    <main>
        <section id="home" class="hero">
            <div class="hero-content">
                <h2>Bienvenido a {project_name}</h2>
                <p>Tu proyecto está funcionando en LocalHost Pro</p>
                <button class="cta-button">Comenzar</button>
            </div>
        </section>
        
        <section id="about" class="about">
            <h2>Acerca de este proyecto</h2>
            <p>Este es un proyecto web estático alojado en tu servidor LocalHost Pro.</p>
        </section>
    </main>
    
    <footer>
        <p>&copy; 2024 {project_name}. Desarrollado con LocalHost Pro.</p>
    </footer>
    
    <script src="js/script.js"></script>
</body>
</html>"""
        
        css_content = """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Arial', sans-serif;
    line-height: 1.6;
    color: #333;
}

header {
    background: #2c3e50;
    color: white;
    padding: 1rem 0;
    position: fixed;
    width: 100%;
    top: 0;
    z-index: 1000;
}

nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 2rem;
}

.logo h1 {
    font-size: 1.5rem;
}

.nav-links {
    display: flex;
    list-style: none;
    gap: 2rem;
}

.nav-links a {
    color: white;
    text-decoration: none;
    transition: color 0.3s;
}

.nav-links a:hover {
    color: #3498db;
}

.hero {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 150px 0 100px;
    text-align: center;
}

.hero-content h2 {
    font-size: 3rem;
    margin-bottom: 1rem;
}

.hero-content p {
    font-size: 1.2rem;
    margin-bottom: 2rem;
}

.cta-button {
    background: #e74c3c;
    color: white;
    border: none;
    padding: 12px 30px;
    font-size: 1.1rem;
    border-radius: 5px;
    cursor: pointer;
    transition: background 0.3s;
}

.cta-button:hover {
    background: #c0392b;
}

.about {
    padding: 80px 2rem;
    max-width: 1200px;
    margin: 0 auto;
    text-align: center;
}

.about h2 {
    font-size: 2.5rem;
    margin-bottom: 2rem;
    color: #2c3e50;
}

.about p {
    font-size: 1.1rem;
    color: #666;
    max-width: 600px;
    margin: 0 auto;
}

footer {
    background: #34495e;
    color: white;
    text-align: center;
    padding: 2rem 0;
    margin-top: 4rem;
}

@media (max-width: 768px) {
    .nav-links {
        gap: 1rem;
    }
    
    .hero-content h2 {
        font-size: 2rem;
    }
    
    nav {
        padding: 0 1rem;
    }
}"""
        
        js_content = f"""// Script principal de {project_name}
document.addEventListener('DOMContentLoaded', function() {{
    console.log('{project_name} cargado correctamente');
    
    // Smooth scroll para enlaces de navegación
    const navLinks = document.querySelectorAll('.nav-links a');
    
    navLinks.forEach(link => {{
        link.addEventListener('click', function(e) {{
            e.preventDefault();
            
            const targetId = this.getAttribute('href');
            const targetSection = document.querySelector(targetId);
            
            if (targetSection) {{
                targetSection.scrollIntoView({{
                    behavior: 'smooth'
                }});
            }}
        }});
    }});
    
    // Efecto para el botón CTA
    const ctaButton = document.querySelector('.cta-button');
    if (ctaButton) {{
        ctaButton.addEventListener('click', function() {{
            alert('¡Bienvenido a {project_name}!');
        }});
    }}
    
    // Animación de aparición para secciones
    const observerOptions = {{
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    }};
    
    const observer = new IntersectionObserver(function(entries) {{
        entries.forEach(entry => {{
            if (entry.isIntersecting) {{
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }}
        }});
    }}, observerOptions);
    
    // Observar secciones
    const sections = document.querySelectorAll('section');
    sections.forEach(section => {{
        section.style.opacity = '0';
        section.style.transform = 'translateY(20px)';
        section.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        observer.observe(section);
    }});
}});"""
        
        # Crear archivos
        with open(os.path.join(project_path, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_content)
            
        os.makedirs(os.path.join(project_path, "css"), exist_ok=True)
        with open(os.path.join(project_path, "css", "style.css"), "w", encoding="utf-8") as f:
            f.write(css_content)
            
        os.makedirs(os.path.join(project_path, "js"), exist_ok=True)
        with open(os.path.join(project_path, "js", "script.js"), "w", encoding="utf-8") as f:
            f.write(js_content)
            
        # Crear directorios adicionales
        os.makedirs(os.path.join(project_path, "images"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "assets"), exist_ok=True)

    def _create_dashboard_template(self, project_path: str, project_name: str):
        """Crea template de dashboard administrativo"""
        index_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - Dashboard</title>
    <link rel="stylesheet" href="css/style.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <div class="dashboard-container">
        <header class="dashboard-header">
            <h1>🚀 {project_name} - Dashboard</h1>
            <div class="user-info">
                <span>Administrador</span>
            </div>
        </header>
        
        <div class="dashboard-content">
            <aside class="sidebar">
                <nav class="sidebar-nav">
                    <ul>
                        <li class="active"><a href="#overview">📊 Resumen</a></li>
                        <li><a href="#analytics">📈 Analytics</a></li>
                        <li><a href="#users">👥 Usuarios</a></li>
                        <li><a href="#settings">⚙️ Configuración</a></li>
                    </ul>
                </nav>
            </aside>
            
            <main class="main-content">
                <section id="overview" class="content-section active">
                    <h2>Resumen del Sistema</h2>
                    <div class="stats-grid">
                        <div class="stat-card">
                            <div class="stat-value">1,234</div>
                            <div class="stat-label">Visitas Hoy</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">567</div>
                            <div class="stat-label">Usuarios Activos</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">89%</div>
                            <div class="stat-label">Rendimiento</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">24</div>
                            <div class="stat-label">Nuevos Registros</div>
                        </div>
                    </div>
                    
                    <div class="chart-container">
                        <canvas id="trafficChart"></canvas>
                    </div>
                </section>
                
                <section id="analytics" class="content-section">
                    <h2>Analíticas</h2>
                    <p>Gráficos y estadísticas avanzadas...</p>
                </section>
                
                <section id="users" class="content-section">
                    <h2>Gestión de Usuarios</h2>
                    <p>Panel de administración de usuarios...</p>
                </section>
                
                <section id="settings" class="content-section">
                    <h2>Configuración</h2>
                    <p>Ajustes del sistema...</p>
                </section>
            </main>
        </div>
    </div>
    
    <script src="js/dashboard.js"></script>
</body>
</html>"""
        
        css_content = """* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background: #f5f6fa;
    color: #2c3e50;
}

.dashboard-container {
    display: flex;
    flex-direction: column;
    height: 100vh;
}

.dashboard-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 1rem 2rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.dashboard-header h1 {
    font-size: 1.5rem;
    font-weight: 600;
}

.user-info {
    background: rgba(255,255,255,0.2);
    padding: 0.5rem 1rem;
    border-radius: 20px;
    font-size: 0.9rem;
}

.dashboard-content {
    display: flex;
    flex: 1;
    overflow: hidden;
}

.sidebar {
    width: 250px;
    background: white;
    border-right: 1px solid #e1e8ed;
    padding: 2rem 0;
}

.sidebar-nav ul {
    list-style: none;
}

.sidebar-nav li {
    margin-bottom: 0.5rem;
}

.sidebar-nav a {
    display: block;
    padding: 0.75rem 2rem;
    color: #5c6bc0;
    text-decoration: none;
    transition: all 0.3s ease;
    border-left: 3px solid transparent;
}

.sidebar-nav a:hover {
    background: #f8f9fa;
    color: #3f51b5;
}

.sidebar-nav li.active a {
    background: #e8eaf6;
    color: #3f51b5;
    border-left-color: #3f51b5;
}

.main-content {
    flex: 1;
    padding: 2rem;
    overflow-y: auto;
}

.content-section {
    display: none;
}

.content-section.active {
    display: block;
}

.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1.5rem;
    margin: 2rem 0;
}

.stat-card {
    background: white;
    padding: 1.5rem;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    text-align: center;
    border-left: 4px solid #667eea;
}

.stat-value {
    font-size: 2rem;
    font-weight: bold;
    color: #2c3e50;
    margin-bottom: 0.5rem;
}

.stat-label {
    color: #7f8c8d;
    font-size: 0.9rem;
}

.chart-container {
    background: white;
    padding: 2rem;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    margin-top: 2rem;
}

/* Responsive */
@media (max-width: 768px) {
    .dashboard-content {
        flex-direction: column;
    }
    
    .sidebar {
        width: 100%;
        padding: 1rem 0;
    }
    
    .stats-grid {
        grid-template-columns: 1fr;
    }
}"""
        
        js_content = """// Dashboard JavaScript
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard inicializado');
    
    // Navegación del sidebar
    const navLinks = document.querySelectorAll('.sidebar-nav a');
    const contentSections = document.querySelectorAll('.content-section');
    
    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Remover active de todos
            navLinks.forEach(l => l.parentElement.classList.remove('active'));
            contentSections.forEach(s => s.classList.remove('active'));
            
            // Agregar active al clickeado
            this.parentElement.classList.add('active');
            
            // Mostrar sección correspondiente
            const targetId = this.getAttribute('href').substring(1);
            document.getElementById(targetId).classList.add('active');
        });
    });
    
    // Inicializar gráfico
    initializeChart();
});

function initializeChart() {
    const ctx = document.getElementById('trafficChart').getContext('2d');
    
    const trafficChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'],
            datasets: [{
                label: 'Visitas',
                data: [65, 59, 80, 81, 56, 55, 40],
                borderColor: '#667eea',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Tráfico Semanal'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}"""
        
        # Crear archivos del template dashboard
        with open(os.path.join(project_path, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_content)
        
        os.makedirs(os.path.join(project_path, "css"), exist_ok=True)
        with open(os.path.join(project_path, "css", "style.css"), "w", encoding="utf-8") as f:
            f.write(css_content)
        
        os.makedirs(os.path.join(project_path, "js"), exist_ok=True)
        with open(os.path.join(project_path, "js", "dashboard.js"), "w", encoding="utf-8") as f:
            f.write(js_content)

    def _create_empty_template(self, project_path: str, project_name: str):
        """Crea template vacío"""
        index_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name}</title>
</head>
<body>
    <h1>{project_name}</h1>
    <p>Proyecto vacío creado con LocalHost Pro.</p>
    <p>¡Comienza a desarrollar!</p>
</body>
</html>"""
        
        with open(os.path.join(project_path, "index.html"), "w", encoding="utf-8") as f:
            f.write(index_content)
    
    def _create_html_structure(self, project_path: str, template: str, project_name: str):
        """Crea estructura para proyecto HTML simple"""
        # Usar la misma estructura que static para basic
        self._create_static_structure(project_path, template, project_name)
    
    def _create_php_structure(self, project_path: str, template: str, project_name: str):
        """Crea estructura para proyecto PHP"""
        php_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} - PHP</title>
    <style>
        body {{ 
            font-family: Arial, sans-serif; 
            margin: 40px;
            background: #f4f4f4;
        }}
        .container {{ 
            max-width: 800px; 
            margin: 0 auto; 
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .server-info {{ 
            background: #e8f4fd; 
            padding: 15px; 
            border-radius: 5px; 
            margin: 20px 0; 
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 {project_name} - PHP</h1>
        <p>¡Tu proyecto PHP está funcionando en LocalHost Pro!</p>
        
        <div class="server-info">
            <h3>📊 Información del Servidor PHP</h3>
            <p><strong>PHP Version:</strong> <?php echo phpversion(); ?></p>
            <p><strong>Server Software:</strong> <?php echo $_SERVER['SERVER_SOFTWARE']; ?></p>
            <p><strong>Timestamp:</strong> <?php echo date('Y-m-d H:i:s'); ?></p>
        </div>
        
        <h3>🛠 Características PHP Disponibles</h3>
        <ul>
            <li>Soporte para MySQL: <?php echo function_exists('mysqli_connect') ? '✅' : '❌'; ?></li>
            <li>Soporte para GD Library: <?php echo function_exists('gd_info') ? '✅' : '❌'; ?></li>
            <li>Soporte para cURL: <?php echo function_exists('curl_init') ? '✅' : '❌'; ?></li>
        </ul>
        
        <p><strong>URL Local:</strong> http://localhost:{self._get_server_port()}/{project_name}</p>
    </div>
</body>
</html>"""
        
        with open(os.path.join(project_path, "index.php"), "w", encoding="utf-8") as f:
            f.write(php_content)
    
    def _get_server_port(self):
        """Obtiene el puerto del servidor (para usar en URLs)"""
        # Por ahora retornamos 8080, luego se integrará con la configuración
        return 8080
    
    def _get_timestamp(self):
        """Obtiene timestamp actual"""
        import time
        return time.time()
    
    def delete_project(self, name: str) -> bool:
        """Elimina un proyecto"""
        if name not in self.projects:
            logging.error(f"Proyecto {name} no encontrado")
            return False
        
        try:
            project_path = self.projects[name]["path"]
            
            # Eliminar directorio del proyecto
            if os.path.exists(project_path):
                shutil.rmtree(project_path)
            
            # Eliminar de la lista
            del self.projects[name]
            self._save_projects()
            
            logging.info(f"Proyecto eliminado: {name}")
            return True
            
        except Exception as e:
            logging.error(f"Error eliminando proyecto {name}: {e}")
            return False
    
    def get_project(self, name: str) -> Optional[Dict]:
        """Obtiene un proyecto específico"""
        return self.projects.get(name)
    
    def get_all_projects(self) -> List[Dict]:
        """Obtiene todos los proyectos"""
        return list(self.projects.values())
    
    def update_project(self, name: str, updates: Dict) -> bool:
        """Actualiza la información de un proyecto"""
        if name not in self.projects:
            return False
        
        try:
            self.projects[name].update(updates)
            self.projects[name]["updated_at"] = self._get_timestamp()
            self._save_projects()
            
            logging.info(f"Proyecto actualizado: {name}")
            return True
            
        except Exception as e:
            logging.error(f"Error actualizando proyecto {name}: {e}")
            return False
    
    def project_exists(self, name: str) -> bool:
        """Verifica si un proyecto existe"""
        return name in self.projects
    
    def get_projects_count(self) -> int:
        """Obtiene el número total de proyectos"""
        return len(self.projects)