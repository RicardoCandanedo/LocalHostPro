import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import logging
import threading
import webbrowser
import os
import subprocess
import http.server
import json
import time
from ..utils.advanced_config import AdvancedConfigManager
from ..server.optimized_web_server import OptimizedWebServer
from ..server.project_manager import ProjectManager
from ..tunnel.tunnel_manager import TunnelManager
from ..security.auth_manager import AuthManager
from ..web_admin.admin_panel import AdminRequestHandler
from ..domains.domain_manager import DomainManager
from ..performance.cache_manager import CacheManager
from .project_dialogs import NewProjectDialog, EditProjectDialog
from .config_dialog import ConfigDialog
from .domain_dialog import DomainDialog


class MainWindow:
    def __init__(self):
        # Configuración avanzada
        self.config = AdvancedConfigManager()
        
        # Managers de dominio y cache
        self.domain_manager = DomainManager(self.config)
        self.cache_manager = CacheManager(self.config)
        
        # Servidor web optimizado
        self.web_server = OptimizedWebServer(
            port=self.config.get('web_server.port', 8080),
            web_root=self.config.get('web_server.web_root', './web_projects'),
            config_manager=self.config,
            domain_manager=self.domain_manager,
            cache_manager=self.cache_manager
        )
        
        # Resto de inicializaciones
        self.project_manager = ProjectManager(
            projects_root=self.config.get('web_server.web_root', './web_projects')
        )
        self.tunnel_manager = TunnelManager()
        self.auth_manager = AuthManager(self.config)
        
        # Configurar relay del tunnel manager
        relay_config = {
            "host": self.config.get('tunnel_system.relay_host', 'localhost'),
            "port": self.config.get('tunnel_system.relay_port', 8080),
            "domain": self.config.get('tunnel_system.public_domain', 'localtunnel.me')
        }
        self.tunnel_manager.update_relay_config(**relay_config)
        
        # Servidor de administración
        self.admin_server = None
        
        # Inicializar interfaz
        self.root = tk.Tk()
        self.setup_window()
        self.create_widgets()
        self.setup_logging_display()
        
        # Cargar datos
        self.load_projects()
        self.load_tunnels()
        
        # Iniciar servicios
        self.start_admin_panel()
        
        logging.info("LocalHost Pro completamente inicializado con optimizaciones FASE 7")

    def setup_window(self):
        """Configura la ventana principal"""
        self.root.title("LocalHost Pro - Servidor Personal")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Icono de la aplicación
        try:
            self.root.iconbitmap("assets/icon.ico")
        except:
            pass
        
        # Estilo moderno
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
    def create_widgets(self):
        """Crea todos los widgets de la interfaz"""
        self.create_menu()
        self.create_main_frame()
        self.create_status_bar()
        
    def create_menu(self):
        """Crea la barra de menú (VERSIÓN MEJORADA FASE 7)"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menú Archivo
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Archivo", menu=file_menu)
        file_menu.add_command(label="Configuración", command=self.show_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Salir", command=self.root.quit)
        
        # Menú Túneles
        tunnel_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Túneles", menu=tunnel_menu)
        tunnel_menu.add_command(label="Nuevo Túnel", command=self.new_tunnel_connection)
        tunnel_menu.add_command(label="Gestionar Túneles", command=self.manage_tunnels)
        
        # Menú Dominios (NUEVO)
        domain_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Dominios", menu=domain_menu)
        domain_menu.add_command(label="Gestionar Dominios", command=self.show_domain_manager)
        domain_menu.add_command(label="Estadísticas de Dominios", command=lambda: self.show_performance_stats())
        
        # Menú Rendimiento (NUEVO)
        performance_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Rendimiento", menu=performance_menu)
        performance_menu.add_command(label="Estadísticas de Cache", command=self.show_performance_stats)
        performance_menu.add_command(label="Limpiar Cache", command=self.clear_cache)
        performance_menu.add_separator()
        performance_menu.add_command(label="Opciones de Rendimiento", command=lambda: self.notebook.select(3))
        
        # Menú Administración
        admin_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Administración", menu=admin_menu)
        admin_menu.add_command(label="Panel Web", command=self.open_admin_panel)
        admin_menu.add_command(label="Estadísticas del Sistema", command=self.show_system_stats)
        
        # Menú Distribución (NUEVO - FASE 8.4)
        distribution_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Distribución", menu=distribution_menu)
        distribution_menu.add_command(label="Generar Instalador", command=self.show_installer_dialog)
        distribution_menu.add_command(label="Crear Paquete Portable", command=self.create_portable_package)
        distribution_menu.add_separator()
        distribution_menu.add_command(label="Configuración de Build", command=self.show_build_settings)
        
        # Menú Ayuda
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ayuda", menu=help_menu)
        help_menu.add_command(label="Documentación", command=self.show_help)
        help_menu.add_command(label="Acerca de", command=self.show_about)
        
    def create_main_frame(self):
        """Crea el frame principal con pestañas"""
        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Notebook (pestañas)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Pestaña Dashboard
        self.dashboard_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_tab, text="📊 Dashboard")
        
        # Pestaña Túneles
        self.tunnels_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.tunnels_tab, text="🔌 Túneles")
        
        # Pestaña Logs
        self.logs_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.logs_tab, text="📋 Logs")
        
        # Pestaña Configuración
        self.settings_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_tab, text="⚙️ Configuración")
        
        # Configurar cada pestaña
        self.setup_dashboard_tab()
        self.setup_tunnels_tab()
        self.setup_logs_tab()
        self.setup_settings_tab()
        
    def setup_dashboard_tab(self):
        """Configura la pestaña del dashboard (VERSIÓN MEJORADA)"""
        # Frame de estado
        status_frame = ttk.LabelFrame(self.dashboard_tab, text="Estado del Sistema")
        status_frame.pack(fill=tk.X, padx=5, pady=5)
    
        # Información del sistema
        sys_info_frame = ttk.Frame(status_frame)
        sys_info_frame.pack(fill=tk.X, padx=10, pady=10)
    
        ttk.Label(sys_info_frame, text="Servidor Local:").grid(row=0, column=0, sticky="w")
        self.local_status = ttk.Label(sys_info_frame, text="Detenido", foreground="red")
        self.local_status.grid(row=0, column=1, sticky="w", padx=(10, 0))
    
        ttk.Label(sys_info_frame, text="Proyectos Activos:").grid(row=0, column=2, sticky="w", padx=(20, 0))
        self.tunnels_count = ttk.Label(sys_info_frame, text="0")
        self.tunnels_count.grid(row=0, column=3, sticky="w", padx=(10, 0))
    
        ttk.Label(sys_info_frame, text="Solicitudes:").grid(row=1, column=0, sticky="w", pady=(5, 0))
        self.connections_count = ttk.Label(sys_info_frame, text="0")
        self.connections_count.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(5, 0))
    
        ttk.Label(sys_info_frame, text="Uptime:").grid(row=1, column=2, sticky="w", padx=(20, 0), pady=(5, 0))
        self.uptime_label = ttk.Label(sys_info_frame, text="00:00:00")
        self.uptime_label.grid(row=1, column=3, sticky="w", padx=(10, 0), pady=(5, 0))
    
        # Botones de control
        control_frame = ttk.Frame(status_frame)
        control_frame.pack(fill=tk.X, padx=10, pady=10)
    
        self.start_btn = ttk.Button(control_frame, text="▶ Iniciar Servidor", 
                                  command=self.start_server, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))
    
        self.stop_btn = ttk.Button(control_frame, text="⏹ Detener Servidor", 
                                 command=self.stop_server, state=tk.DISABLED, width=15)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 10))
     
        self.restart_btn = ttk.Button(control_frame, text="🔄 Reiniciar", 
                                    command=self.restart_server, state=tk.DISABLED, width=15)
        self.restart_btn.pack(side=tk.LEFT)
    
        # Acciones rápidas
        quick_actions_frame = ttk.Frame(control_frame)
        quick_actions_frame.pack(side=tk.RIGHT)
    
        ttk.Button(quick_actions_frame, text="📁 Abrir Directorio Proyectos", 
                  command=self.open_projects_dir).pack(side=tk.LEFT, padx=(10, 0))
    
        # Estadísticas rápidas
        stats_frame = ttk.LabelFrame(self.dashboard_tab, text="Estadísticas en Tiempo Real")
        stats_frame.pack(fill=tk.X, padx=5, pady=5)
    
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X, padx=10, pady=10)
    
        # Crear labels para estadísticas
        self.stats_labels = {}
    
        stats_config = [
            ("Tráfico Enviado:", "traffic_sent", "0 MB"),
            ("Tráfico Recibido:", "traffic_received", "0 MB"),
            ("Solicitudes HTTP:", "http_requests", "0"),
            ("Proyectos Cargados:", "projects_loaded", "0"),
            ("Puerto Activo:", "active_port", "N/A"),
            ("Versión:", "version", "1.0.0")
        ]
    
        for i, (label, key, default) in enumerate(stats_config):
            ttk.Label(stats_grid, text=label).grid(
                row=i//2, column=(i%2)*2, sticky="w", padx=(0, 5), pady=2)
        
            value_label = ttk.Label(stats_grid, text=default, font=("Arial", 9, "bold"))
            value_label.grid(row=i//2, column=(i%2)*2+1, sticky="w", pady=2)
            self.stats_labels[key] = value_label
    
        # Iniciar actualización de estadísticas en tiempo real
        self.update_stats()

    def update_stats(self):
        """Actualiza las estadísticas en tiempo real"""
        try:
            # Actualizar uptime
            if self.web_server.is_running:
                uptime_seconds = self.web_server.get_uptime()
                hours = int(uptime_seconds // 3600)
                minutes = int((uptime_seconds % 3600) // 60)
                seconds = int(uptime_seconds % 60)
                self.uptime_label.config(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        
            # Actualizar contador de solicitudes
            if self.web_server.is_running:
                request_count = self.web_server.get_request_count()
                self.connections_count.config(text=str(request_count))
                self.stats_labels['http_requests'].config(text=str(request_count))
        
            # Actualizar proyectos
            projects_count = self.project_manager.get_projects_count()
            self.stats_labels['projects_loaded'].config(text=str(projects_count))
        
            # Actualizar puerto
            if self.web_server.is_running:
                self.stats_labels['active_port'].config(text=str(self.web_server.port))
        
            # Actualizar versión
            self.stats_labels['version'].config(text=self.config.get('version', '1.0.0'))
        
            # Programar próxima actualización
            self.root.after(1000, self.update_stats)  # Actualizar cada segundo
        
        except Exception as e:
            logging.error(f"Error actualizando estadísticas: {e}")
            # Reintentar después de 5 segundos en caso de error
            self.root.after(5000, self.update_stats)

    def open_projects_dir(self):
        """Abre el directorio de proyectos en el explorador de archivos"""
        try:
            projects_dir = self.project_manager.projects_root
        
            if os.path.exists(projects_dir):
                if os.name == 'nt':  # Windows
                    os.startfile(projects_dir)
                elif os.name == 'posix':  # Linux, macOS
                    subprocess.run(['xdg-open', projects_dir])
                else:
                    subprocess.run(['open', projects_dir])
            
                logging.info(f"Directorio abierto: {projects_dir}")
            else:
                messagebox.showwarning("Directorio no encontrado", 
                                     f"El directorio no existe:\n{projects_dir}")
               
        except Exception as e:
            logging.error(f"Error abriendo directorio: {e}")
            messagebox.showerror("Error", f"No se pudo abrir el directorio: {str(e)}")
            
    def setup_tunnels_tab(self):
        """Configura la pestaña de túneles/proyectos (VERSIÓN MEJORADA FASE 7)"""
        # Frame de controles
        controls_frame = ttk.Frame(self.tunnels_tab)
        controls_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(controls_frame, text="➕ Nuevo Proyecto", 
                  command=self.new_tunnel).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🔗 Nuevo Túnel", 
                  command=self.new_tunnel_connection).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="📡 Dominios", 
                  command=self.show_domain_manager).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="✏️ Editar", 
                  command=self.edit_tunnel).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🗑️ Eliminar", 
                  command=self.delete_tunnel).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🌐 Abrir en Navegador", 
                  command=self.open_project_browser).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🔄 Actualizar", 
                  command=self.refresh_tunnels).pack(side=tk.LEFT)

        # Notebook para proyectos y túneles
        tunnels_notebook = ttk.Notebook(self.tunnels_tab)
        tunnels_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Pestaña de proyectos
        projects_frame = ttk.Frame(tunnels_notebook)
        tunnels_notebook.add(projects_frame, text="📁 Proyectos Web")

        # Pestaña de túneles
        tunnel_connections_frame = ttk.Frame(tunnels_notebook)
        tunnels_notebook.add(tunnel_connections_frame, text="🔗 Túneles Activos")

        # Pestaña de rendimiento (NUEVA)
        performance_frame = ttk.Frame(tunnels_notebook)
        tunnels_notebook.add(performance_frame, text="⚡ Rendimiento")

        # Configurar todas las pestañas
        self.setup_projects_tab(projects_frame)
        self.setup_tunnel_connections_tab(tunnel_connections_frame)
        self.setup_performance_tab(performance_frame)

    def setup_projects_tab(self, parent_frame):
        """Configura la pestaña de proyectos"""
        # Lista de proyectos
        projects_frame = ttk.LabelFrame(parent_frame, text="Proyectos Web")
        projects_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Treeview para mostrar proyectos
        columns = ("nombre", "puerto_local", "subdominio", "estado", "url_publica")
        self.tunnels_tree = ttk.Treeview(projects_frame, columns=columns, show="headings")

        # Configurar columnas
        self.tunnels_tree.heading("nombre", text="Nombre del Proyecto")
        self.tunnels_tree.heading("puerto_local", text="Puerto Local")
        self.tunnels_tree.heading("subdominio", text="Directorio")
        self.tunnels_tree.heading("estado", text="Estado")
        self.tunnels_tree.heading("url_publica", text="URL Local")

        self.tunnels_tree.column("nombre", width=150)
        self.tunnels_tree.column("puerto_local", width=80)
        self.tunnels_tree.column("subdominio", width=120)
        self.tunnels_tree.column("estado", width=80)
        self.tunnels_tree.column("url_publica", width=250)

        # Scrollbar
        scrollbar = ttk.Scrollbar(projects_frame, orient=tk.VERTICAL, command=self.tunnels_tree.yview)
        self.tunnels_tree.configure(yscrollcommand=scrollbar.set)

        self.tunnels_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind double click para abrir en navegador
        self.tunnels_tree.bind("<Double-1>", lambda e: self.open_project_browser())

    def setup_tunnel_connections_tab(self, parent_frame):
        """Configura la pestaña de túneles activos"""
        # Lista de túneles
        tunnels_frame = ttk.LabelFrame(parent_frame, text="Túneles Activos")
        tunnels_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Treeview para túneles
        columns = ("subdominio", "puerto_local", "url_publica", "estado")
        self.tunnel_connections_tree = ttk.Treeview(tunnels_frame, columns=columns, show="headings")

        # Configurar columnas
        self.tunnel_connections_tree.heading("subdominio", text="Subdominio")
        self.tunnel_connections_tree.heading("puerto_local", text="Puerto Local")
        self.tunnel_connections_tree.heading("url_publica", text="URL Pública")
        self.tunnel_connections_tree.heading("estado", text="Estado")

        self.tunnel_connections_tree.column("subdominio", width=150)
        self.tunnel_connections_tree.column("puerto_local", width=100)
        self.tunnel_connections_tree.column("url_publica", width=250)
        self.tunnel_connections_tree.column("estado", width=100)

        # Scrollbar
        scrollbar = ttk.Scrollbar(tunnels_frame, orient=tk.VERTICAL, command=self.tunnel_connections_tree.yview)
        self.tunnel_connections_tree.configure(yscrollcommand=scrollbar.set)

        self.tunnel_connections_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Controles de túneles
        tunnel_controls = ttk.Frame(parent_frame)
        tunnel_controls.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(tunnel_controls, text="🛑 Detener Túnel", 
                  command=self.stop_tunnel).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(tunnel_controls, text="📊 Estadísticas", 
                  command=self.show_tunnel_stats).pack(side=tk.LEFT)

    def setup_performance_tab(self, parent_frame):
        """Configura la pestaña de rendimiento"""
        # Frame principal con scroll
        canvas = tk.Canvas(parent_frame)
        scrollbar = ttk.Scrollbar(parent_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Estadísticas de cache
        cache_frame = ttk.LabelFrame(scrollable_frame, text="📊 Estadísticas de Cache")
        cache_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Botones de control de cache
        cache_controls = ttk.Frame(cache_frame)
        cache_controls.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(cache_controls, text="🔄 Actualizar Estadísticas", 
                  command=self.update_performance_display).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(cache_controls, text="🗑️ Limpiar Cache", 
                  command=self.clear_cache).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(cache_controls, text="📈 Ver Estadísticas Detalladas", 
                  command=self.show_performance_stats).pack(side=tk.LEFT)
        
        # Display de estadísticas
        self.cache_stats_frame = ttk.Frame(cache_frame)
        self.cache_stats_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Dominios personalizados
        domains_frame = ttk.LabelFrame(scrollable_frame, text="📡 Dominios Personalizados")
        domains_frame.pack(fill=tk.X, padx=10, pady=10)
        
        domains_controls = ttk.Frame(domains_frame)
        domains_controls.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(domains_controls, text="🌐 Gestionar Dominios", 
                  command=self.show_domain_manager).pack(side=tk.LEFT, padx=(0, 10))
        
        # Estado de dominios
        self.domains_status_frame = ttk.Frame(domains_frame)
        self.domains_status_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Configuración de rendimiento
        config_frame = ttk.LabelFrame(scrollable_frame, text="⚙️ Configuración de Rendimiento")
        config_frame.pack(fill=tk.X, padx=10, pady=10)
        
        config_content = ttk.Frame(config_frame)
        config_content.pack(fill=tk.X, padx=10, pady=10)
        
        # Cache
        self.cache_var = tk.BooleanVar(value=self.config.get('performance.cache_enabled', True))
        cache_check = ttk.Checkbutton(config_content, text="Habilitar cache", 
                                 variable=self.cache_var,
                                 command=self.toggle_cache)
        cache_check.grid(row=0, column=0, sticky="w", pady=5)
        
        # Compresión
        self.compression_var = tk.BooleanVar(value=self.config.get('performance.compression_enabled', True))
        compression_check = ttk.Checkbutton(config_content, text="Habilitar compresión GZIP", 
                                       variable=self.compression_var,
                                       command=self.toggle_compression)
        compression_check.grid(row=1, column=0, sticky="w", pady=5)
        
        # Dominios personalizados
        self.domains_var = tk.BooleanVar(value=self.config.get('custom_domains.enabled', False))
        domains_check = ttk.Checkbutton(config_content, text="Habilitar dominios personalizados", 
                                   variable=self.domains_var,
                                   command=self.toggle_domains)
        domains_check.grid(row=2, column=0, sticky="w", pady=5)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Cargar datos iniciales
        self.update_performance_display()
            
    def setup_logs_tab(self):
        """Configura la pestaña de logs"""
        logs_frame = ttk.Frame(self.logs_tab)
        logs_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Controles de logs
        log_controls = ttk.Frame(logs_frame)
        log_controls.pack(fill=tk.X)
        
        ttk.Button(log_controls, text="Limpiar Logs", 
                  command=self.clear_logs).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(log_controls, text="Exportar Logs", 
                  command=self.export_logs).pack(side=tk.LEFT, padx=(0, 10))
        
        # Nivel de log
        ttk.Label(log_controls, text="Nivel:").pack(side=tk.LEFT, padx=(20, 5))
        self.log_level = tk.StringVar(value="INFO")
        log_combo = ttk.Combobox(log_controls, textvariable=self.log_level, 
                                values=["DEBUG", "INFO", "WARNING", "ERROR"], 
                                state="readonly", width=10)
        log_combo.pack(side=tk.LEFT, padx=(0, 10))
        log_combo.bind('<<ComboboxSelected>>', self.change_log_level)
        
        # Área de texto para logs
        self.logs_text = scrolledtext.ScrolledText(logs_frame, height=20, width=80)
        self.logs_text.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Configurar handler personalizado para mostrar logs en la GUI
        self.setup_log_handler()
        
    def setup_log_handler(self):
        """Configura un handler personalizado para mostrar logs en la GUI"""
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
                
            def emit(self, record):
                msg = self.format(record)
                self.text_widget.configure(state='normal')
                self.text_widget.insert(tk.END, msg + '\n')
                self.text_widget.configure(state='disabled')
                self.text_widget.see(tk.END)
        
        text_handler = TextHandler(self.logs_text)
        text_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logging.getLogger().addHandler(text_handler)
        
    def setup_settings_tab(self):
        """Configura la pestaña de configuración (VERSIÓN MEJORADA)"""
        settings_frame = ttk.Frame(self.settings_tab)
        settings_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Información del sistema
        info_frame = ttk.LabelFrame(settings_frame, text="Información del Sistema")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        info_text = f"""
    LocalHost Pro v{self.config.get('version')}
    
    Características activas:
    • Servidor web en puerto {self.config.get('web_server.port')}
    • Sistema de túneles: {'✅ Activado' if self.tunnel_manager else '❌ Desactivado'}
    • Autenticación: {'✅ Activada' if self.config.get('security.enable_authentication') else '❌ Desactivada'}
    • Panel admin: {'✅ Disponible' if self.admin_server else '❌ No disponible'}
    • Cache: {'✅ Activado' if self.cache_manager and self.cache_manager.cache_enabled else '❌ Desactivado'}
    • Dominios: {'✅ Activados' if self.domain_manager and self.domain_manager.is_enabled() else '❌ Desactivados'}
    
    Directorio de proyectos: {self.config.get('web_server.web_root')}
    """
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT)
        info_label.pack(padx=10, pady=10, anchor="w")
        
        # Configuración rápida
        quick_config_frame = ttk.LabelFrame(settings_frame, text="Configuración Rápida")
        quick_config_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Puerto del servidor
        port_frame = ttk.Frame(quick_config_frame)
        port_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(port_frame, text="Puerto del servidor:").pack(side=tk.LEFT)
        port_var = tk.StringVar(value=str(self.config.get('web_server.port')))
        port_entry = ttk.Entry(port_frame, textvariable=port_var, width=10)
        port_entry.pack(side=tk.LEFT, padx=(10, 0))
        
        def update_port():
            try:
                new_port = int(port_var.get())
                if 1 <= new_port <= 65535:
                    self.config.set('web_server.port', new_port)
                    messagebox.showinfo("Éxito", f"Puerto actualizado a {new_port}. Reinicia el servidor para aplicar cambios.")
                else:
                    messagebox.showerror("Error", "El puerto debe estar entre 1 y 65535")
            except ValueError:
                messagebox.showerror("Error", "El puerto debe ser un número válido")
        
        ttk.Button(port_frame, text="Actualizar", command=update_port).pack(side=tk.LEFT, padx=(10, 0))
        
        # Autenticación
        auth_frame = ttk.Frame(quick_config_frame)
        auth_frame.pack(fill=tk.X, padx=10, pady=5)
        
        auth_var = tk.BooleanVar(value=self.config.get('security.enable_authentication'))
        auth_check = ttk.Checkbutton(auth_frame, text="Habilitar autenticación", 
                                    variable=auth_var, command=lambda: self.config.set('security.enable_authentication', auth_var.get()))
        auth_check.pack(side=tk.LEFT)
        
        # Acciones
        actions_frame = ttk.LabelFrame(settings_frame, text="Acciones")
        actions_frame.pack(fill=tk.X)
        
        ttk.Button(actions_frame, text="⚙️ Configuración Avanzada", 
                  command=self.show_settings).pack(padx=10, pady=10, fill=tk.X)
        
        ttk.Button(actions_frame, text="📊 Abrir Panel de Administración", 
                  command=self.open_admin_panel).pack(padx=10, pady=(0, 10), fill=tk.X)
        
        ttk.Button(actions_frame, text="🔄 Reiniciar Servidor", 
                  command=self.restart_server).pack(padx=10, pady=(0, 10), fill=tk.X)
        
    def create_status_bar(self):
        """Crea la barra de estado"""
        self.status_bar = ttk.Frame(self.root, relief=tk.SUNKEN)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_label = ttk.Label(self.status_bar, text="Listo")
        self.status_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.status_bar, text=f"v{self.config.get('version', '1.0.0')}").pack(side=tk.RIGHT, padx=5)
        
    # ========== MÉTODOS DEL SERVIDOR ==========
        
    def start_server(self):
        """Inicia el servidor web local"""
        def start_in_thread():
            try:
                success = self.web_server.start()
                if success:
                    # Actualizar GUI en el hilo principal
                    self.root.after(0, self._on_server_started)
                else:
                    self.root.after(0, lambda: messagebox.showerror("Error", "No se pudo iniciar el servidor"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Error: {str(e)}"))
        
        logging.info("Iniciando servidor web...")
        server_thread = threading.Thread(target=start_in_thread)
        server_thread.daemon = True
        server_thread.start()

    def _on_server_started(self):
        """Callback cuando el servidor inicia correctamente"""
        self.local_status.config(text="Ejecutándose", foreground="green")
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.restart_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Servidor ejecutándose")
        logging.info("Servidor web iniciado correctamente")
        
    def stop_server(self):
        """Detiene el servidor web local"""
        def stop_in_thread():
            success = self.web_server.stop()
            if success:
                self.root.after(0, self._on_server_stopped)
        
        logging.info("Deteniendo servidor web...")
        stop_thread = threading.Thread(target=stop_in_thread)
        stop_thread.daemon = True
        stop_thread.start()

    def _on_server_stopped(self):
        """Callback cuando el servidor se detiene"""
        self.local_status.config(text="Detenido", foreground="red")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.restart_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Servidor detenido")
        logging.info("Servidor web detenido")

    def restart_server(self):
        """Reinicia el servidor local"""
        logging.info("Reiniciando servidor local...")
        self.stop_server()
        self.root.after(1000, self.start_server)
        
    # ========== MÉTODOS DE PROYECTOS ==========
        
    def load_projects(self):
        """Carga los proyectos en la interfaz"""
        try:
            # Limpiar treeview existente
            for item in self.tunnels_tree.get_children():
                self.tunnels_tree.delete(item)
        
            # Obtener proyectos del manager
            projects = self.project_manager.get_all_projects()
        
            # Agregar proyectos al treeview
            for project in projects:
                status = "Activo" if project.get('status') == 'active' else "Inactivo"
                local_url = f"http://localhost:{self.web_server.port}/{project['name']}"
            
                self.tunnels_tree.insert("", tk.END, values=(
                    project['name'],
                    self.web_server.port,
                    project['name'],
                    status,
                    local_url
                ))
        
            # Actualizar contador en dashboard
            self.tunnels_count.config(text=str(len(projects)))
            logging.info(f"Proyectos cargados: {len(projects)}")
        
        except Exception as e:
            logging.error(f"Error cargando proyectos: {e}")
        
    def new_tunnel(self):
        """Crea un nuevo proyecto/túnel"""
        logging.info("Abriendo diálogo para nuevo proyecto...")
    
        def on_project_created():
            """Callback cuando se crea un nuevo proyecto"""
            self.load_projects()
            # Si el servidor está corriendo, mostrar mensaje con URL
            if self.web_server.is_running:
                projects = self.project_manager.get_all_projects()
                if projects:
                    project_name = projects[-1]['name']
                    messagebox.showinfo(
                        "Proyecto Creado", 
                        f"Proyecto '{project_name}' creado exitosamente.\n\n"
                        f"URL: http://localhost:{self.web_server.port}/{project_name}"
                    )
    
        dialog = NewProjectDialog(self.root, self.project_manager, on_project_created)
        dialog.show()
        
    def edit_tunnel(self):
        """Edita un proyecto existente"""
        selection = self.tunnels_tree.selection()
        if not selection:
            messagebox.showwarning("Editar Proyecto", "Selecciona un proyecto para editar")
            return
    
        # Obtener nombre del proyecto seleccionado
        selected_item = selection[0]
        project_name = self.tunnels_tree.item(selected_item, 'values')[0]
    
        def on_project_updated():
            """Callback cuando se actualiza un proyecto"""
            self.load_projects()
    
        dialog = EditProjectDialog(self.root, self.project_manager, project_name, on_project_updated)
        dialog.show()
            
    def delete_tunnel(self):
        """Elimina un proyecto existente"""
        selection = self.tunnels_tree.selection()
        if not selection:
            messagebox.showwarning("Eliminar Proyecto", "Selecciona un proyecto para eliminar")
            return
    
        selected_item = selection[0]
        project_name = self.tunnels_tree.item(selected_item, 'values')[0]
    
        if messagebox.askyesno(
            "Eliminar Proyecto", 
            f"¿Estás seguro de eliminar el proyecto '{project_name}'?\n\n"
            "Esta acción no se puede deshacer y se eliminarán todos los archivos del proyecto."
        ):
            try:
                success = self.project_manager.delete_project(project_name)
                if success:
                    self.load_projects()
                    messagebox.showinfo("Éxito", f"Proyecto '{project_name}' eliminado")
                else:
                    messagebox.showerror("Error", f"No se pudo eliminar el proyecto '{project_name}'")
                
            except Exception as e:
                logging.error(f"Error eliminando proyecto: {e}")
                messagebox.showerror("Error", f"Error al eliminar proyecto: {str(e)}")
            
    def refresh_tunnels(self):
        """Actualiza la lista de proyectos"""
        logging.info("Actualizando lista de proyectos...")
        self.load_projects()
        messagebox.showinfo("Actualizado", "Lista de proyectos actualizada")
        
    def open_project_browser(self):
        """Abre el proyecto en el navegador web"""
        selection = self.tunnels_tree.selection()
        if not selection:
            messagebox.showwarning("Abrir Proyecto", "Selecciona un proyecto para abrir")
            return
    
        selected_item = selection[0]
        project_name = self.tunnels_tree.item(selected_item, 'values')[0]
        url = f"http://localhost:{self.web_server.port}/{project_name}"
    
        try:
            webbrowser.open(url)
            logging.info(f"Abriendo proyecto en navegador: {url}")
        except Exception as e:
            logging.error(f"Error abriendo navegador: {e}")
            messagebox.showerror("Error", f"No se pudo abrir el navegador: {str(e)}")
            
    # ========== MÉTODOS DE TÚNELES ==========
            
    def new_tunnel_connection(self):
        """Crea un nuevo túnel para un puerto local"""
        logging.info("Abriendo diálogo para nuevo túnel...")
        
        # Diálogo simple para crear túnel
        dialog = tk.Toplevel(self.root)
        dialog.title("🔗 Nuevo Túnel")
        dialog.geometry("400x200")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        # Centrar diálogo
        dialog.geometry("+%d+%d" % (
            self.root.winfo_rootx() + 100,
            self.root.winfo_rooty() + 100
        ))

        # Formulario
        form_frame = ttk.Frame(dialog, padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(form_frame, text="Puerto Local:*", font=("Arial", 10, "bold")).pack(anchor="w")
        port_var = tk.StringVar(value="8080")
        port_entry = ttk.Entry(form_frame, textvariable=port_var, width=20)
        port_entry.pack(fill=tk.X, pady=(5, 15))

        ttk.Label(form_frame, text="Subdominio (opcional):", font=("Arial", 10)).pack(anchor="w")
        subdomain_var = tk.StringVar()
        subdomain_entry = ttk.Entry(form_frame, textvariable=subdomain_var, width=20)
        subdomain_entry.pack(fill=tk.X, pady=(5, 15))

        # Botones
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))

        def create_tunnel():
            try:
                port = int(port_var.get())
                subdomain = subdomain_var.get().strip() or None

                tunnel_info = self.tunnel_manager.create_tunnel(port, subdomain)
                if tunnel_info:
                    self.load_tunnels()
                    messagebox.showinfo("Éxito", 
                        f"Túnel creado exitosamente!\n\n"
                        f"URL: {tunnel_info['public_url']}\n"
                        f"Subdominio: {tunnel_info['subdomain']}\n"
                        f"Puerto local: {tunnel_info['local_port']}")
                    dialog.destroy()
                else:
                    messagebox.showerror("Error", "No se pudo crear el túnel. Verifica el puerto.")

            except ValueError:
                messagebox.showerror("Error", "El puerto debe ser un número válido.")
            except Exception as e:
                messagebox.showerror("Error", f"Error creando túnel: {str(e)}")

        ttk.Button(button_frame, text="Crear Túnel", 
                  command=create_tunnel).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Cancelar", 
                  command=dialog.destroy).pack(side=tk.RIGHT)

        port_entry.focus()

    def load_tunnels(self):
        """Carga los túneles activos en la interfaz"""
        try:
            # Limpiar treeview existente
            for item in self.tunnel_connections_tree.get_children():
                self.tunnel_connections_tree.delete(item)

            # Obtener túneles activos
            tunnels = self.tunnel_manager.get_all_tunnels()

            # Agregar túneles al treeview
            for tunnel in tunnels:
                status = "🟢 Conectado" if tunnel.get('connected') else "🔴 Desconectado"
                self.tunnel_connections_tree.insert("", tk.END, values=(
                    tunnel['subdomain'],
                    tunnel['local_port'],
                    tunnel['public_url'],
                    status
                ))

            logging.info(f"Túneles cargados: {len(tunnels)}")

        except Exception as e:
            logging.error(f"Error cargando túneles: {e}")

    def stop_tunnel(self):
        """Detiene un túnel seleccionado"""
        selection = self.tunnel_connections_tree.selection()
        if not selection:
            messagebox.showwarning("Detener Túnel", "Selecciona un túnel para detener")
            return

        selected_item = selection[0]
        subdomain = self.tunnel_connections_tree.item(selected_item, 'values')[0]

        if messagebox.askyesno("Detener Túnel", f"¿Estás seguro de detener el túnel '{subdomain}'?"):
            success = self.tunnel_manager.stop_tunnel(subdomain)
            if success:
                self.load_tunnels()
                messagebox.showinfo("Éxito", f"Túnel '{subdomain}' detenido")
            else:
                messagebox.showerror("Error", f"No se pudo detener el túnel '{subdomain}'")

    def show_tunnel_stats(self):
        """Muestra estadísticas de túneles"""
        tunnel_count = self.tunnel_manager.get_tunnel_count()
        messagebox.showinfo("Estadísticas de Túneles", 
                           f"Túneles activos: {tunnel_count}\n\n"
                           "Funcionalidad de estadísticas detalladas en desarrollo.")

    def manage_tunnels(self):
        """Gestiona túneles - ahora abre la pestaña correspondiente"""
        # Cambiar a la pestaña de túneles
        self.notebook.select(1)  # Índice de la pestaña Túneles
        
    # ========== MÉTODOS DE DOMINIOS Y RENDIMIENTO ==========
        
    def show_domain_manager(self):
        """Muestra el gestor de dominios personalizados"""
        logging.info("Abriendo gestor de dominios...")
        dialog = DomainDialog(self.root, self.domain_manager, self.project_manager)
        dialog.show()

    def show_performance_stats(self):
        """Muestra estadísticas de rendimiento"""
        if not self.cache_manager:
            messagebox.showinfo("Estadísticas de Rendimiento", 
                              "El sistema de cache no está inicializado.")
            return
    
        cache_stats = self.cache_manager.get_cache_stats()
    
        stats_text = f"""
📊 ESTADÍSTICAS DE RENDIMIENTO

CACHE DE ARCHIVOS:
• Entradas: {cache_stats['file_cache']['entries']}
• Tamaño: {self._format_bytes(cache_stats['file_cache']['size_bytes'])}
• Tasa de aciertos: {cache_stats['file_cache']['hit_rate']:.1%}

CACHE DE RESPUESTAS:
• Entradas: {cache_stats['response_cache']['entries']}
• Tasa de aciertos: {cache_stats['response_cache']['hit_rate']:.1%}

COMPRESIÓN:
• Ahorro total: {self._format_bytes(cache_stats['compression']['savings_bytes'])}
• Estado: {'✅ Activada' if cache_stats['compression']['enabled'] else '❌ Desactivada'}

GENERAL:
• Tasa de aciertos general: {cache_stats['overall']['hit_rate']:.1%}
• Total de requests: {cache_stats['overall']['total_requests']}
"""
    
        messagebox.showinfo("Estadísticas de Rendimiento", stats_text)

    def _format_bytes(self, bytes_count: int) -> str:
        """Formatea bytes a formato legible"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_count < 1024.0:
                return f"{bytes_count:.1f} {unit}"
            bytes_count /= 1024.0
        return f"{bytes_count:.1f} TB"

    def clear_cache(self):
        """Limpia todo el cache"""
        if not self.cache_manager:
            messagebox.showinfo("Limpiar Cache", "El sistema de cache no está disponible.")
            return
    
        if messagebox.askyesno("Limpiar Cache", 
                              "¿Estás seguro de limpiar todo el cache?\n\n"
                              "Esto puede afectar temporalmente el rendimiento."):
            self.cache_manager.invalidate_file_cache()
            self.cache_manager.invalidate_response_cache()
            messagebox.showinfo("Cache Limpiado", "Todo el cache ha sido limpiado exitosamente.")
            logging.info("Cache limpiado manualmente")

    def update_performance_display(self):
        """Actualiza la visualización de estadísticas de rendimiento"""
        # Limpiar frames existentes
        for widget in self.cache_stats_frame.winfo_children():
            widget.destroy()
    
        for widget in self.domains_status_frame.winfo_children():
            widget.destroy()
    
        # Actualizar estadísticas de cache
        if self.cache_manager:
            cache_stats = self.cache_manager.get_cache_stats()
        
            stats_text = f"""
Cache de Archivos: {cache_stats['file_cache']['entries']} entradas, {self._format_bytes(cache_stats['file_cache']['size_bytes'])}
Tasa de aciertos: {cache_stats['file_cache']['hit_rate']:.1%}

Cache de Respuestas: {cache_stats['response_cache']['entries']} entradas
Tasa de aciertos: {cache_stats['response_cache']['hit_rate']:.1%}

Ahorro por compresión: {self._format_bytes(cache_stats['compression']['savings_bytes'])}
Tasa de aciertos general: {cache_stats['overall']['hit_rate']:.1%}
"""
        
            stats_label = ttk.Label(self.cache_stats_frame, text=stats_text, justify=tk.LEFT)
            stats_label.pack(anchor="w")
    
        # Actualizar estado de dominios
        if self.domain_manager:
            domain_stats = self.domain_manager.get_domain_stats()
        
            domains_text = f"""
Dominios totales: {domain_stats['total_domains']}
Dominios activos: {domain_stats['active_domains']}
Con SSL: {domain_stats['domains_with_ssl']}
Tamaño de cache: {domain_stats['cache_size']} entradas
"""
        
            domains_label = ttk.Label(self.domains_status_frame, text=domains_text, justify=tk.LEFT)
            domains_label.pack(anchor="w")

    def toggle_cache(self):
        """Habilita/deshabilita el cache"""
        self.config.set('performance.cache_enabled', self.cache_var.get())
        if self.cache_manager:
            self.cache_manager.cache_enabled = self.cache_var.get()
        logging.info(f"Cache {'activado' if self.cache_var.get() else 'desactivado'}")

    def toggle_compression(self):
        """Habilita/deshabilita la compresión"""
        self.config.set('performance.compression_enabled', self.compression_var.get())
        if self.cache_manager:
            self.cache_manager.compression_enabled = self.compression_var.get()
        logging.info(f"Compresión {'activada' if self.compression_var.get() else 'desactivada'}")

    def toggle_domains(self):
        """Habilita/deshabilita los dominios personalizados"""
        self.config.set('custom_domains.enabled', self.domains_var.get())
        logging.info(f"Dominios personalizados {'activados' if self.domains_var.get() else 'desactivados'}")
        
    # ========== MÉTODOS DE ADMINISTRACIÓN ==========
        
    def start_admin_panel(self):
        """Inicia el panel de administración web"""
        if not self.config.get('security.enable_authentication'):
            logging.info("Panel de administración deshabilitado (autenticación no activada)")
            return
        
        try:
            admin_port = self.config.get('web_server.port', 8080)  # Mismo puerto que el servidor web
            
            # Crear handler personalizado
            def handler(*args):
                AdminRequestHandler(
                    *args,
                    config_manager=self.config,
                    auth_manager=self.auth_manager,
                    web_server=self.web_server,
                    tunnel_manager=self.tunnel_manager
                )
            
            # Iniciar servidor en un hilo separado
            self.admin_server = http.server.HTTPServer(('localhost', admin_port), handler)
            
            admin_thread = threading.Thread(target=self.admin_server.serve_forever)
            admin_thread.daemon = True
            admin_thread.start()
            
            admin_url = f"http://localhost:{admin_port}/admin"
            logging.info(f"Panel de administración iniciado: {admin_url}")
            
        except Exception as e:
            logging.error(f"Error iniciando panel de administración: {e}")

    def open_admin_panel(self):
        """Abre el panel de administración en el navegador"""
        if not self.config.get('security.enable_authentication'):
            messagebox.showwarning("Autenticación Requerida", 
                                 "La autenticación debe estar habilitada para usar el panel de administración.")
            return
        
        admin_port = self.config.get('web_server.port', 8080)
        admin_url = f"http://localhost:{admin_port}/admin"
        
        try:
            webbrowser.open(admin_url)
            logging.info(f"Panel de administración abierto: {admin_url}")
        except Exception as e:
            logging.error(f"Error abriendo panel de administración: {e}")
            messagebox.showerror("Error", f"No se pudo abrir el panel de administración: {str(e)}")
            
    def show_system_stats(self):
        """Muestra estadísticas del sistema"""
        tunnel_count = self.tunnel_manager.get_tunnel_count()
        project_count = self.project_manager.get_projects_count()
        request_count = self.web_server.get_request_count() if self.web_server.is_running else 0
        uptime = self.web_server.get_uptime() if self.web_server.is_running else 0
        
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        uptime_str = f"{hours:02d}:{minutes:02d}"
        
        stats_text = f"""
Estadísticas del Sistema:

• Túneles activos: {tunnel_count}
• Proyectos: {project_count}
• Requests servidos: {request_count}
• Uptime: {uptime_str}
• Autenticación: {'Activada' if self.config.get('security.enable_authentication') else 'Desactivada'}
• Panel admin: {'Disponible' if self.admin_server else 'No disponible'}
• Cache: {'Activado' if self.cache_manager and self.cache_manager.cache_enabled else 'Desactivado'}
• Dominios: {'Activados' if self.domain_manager and self.domain_manager.is_enabled() else 'Desactivados'}
        """
        
        messagebox.showinfo("Estadísticas del Sistema", stats_text)
        
    # ========== MÉTODOS DE CONFIGURACIÓN ==========
        
    def show_settings(self):
        """Muestra el diálogo de configuración avanzada"""
        logging.info("Abriendo configuración avanzada...")
        dialog = ConfigDialog(self.root, self.config)
        dialog.show()
        
    # ========== MÉTODOS DE LOGS ==========
        
    def clear_logs(self):
        """Limpia los logs de la pantalla"""
        self.logs_text.configure(state='normal')
        self.logs_text.delete(1.0, tk.END)
        self.logs_text.configure(state='disabled')
        logging.info("Logs limpiados")
        
    def export_logs(self):
        """Exporta los logs a un archivo"""
        logging.info("Exportando logs...")
        messagebox.showinfo("Exportar Logs", "Funcionalidad en desarrollo")
        
    def change_log_level(self, event):
        """Cambia el nivel de log"""
        level = self.log_level.get()
        logging.getLogger().setLevel(getattr(logging, level))
        logging.info(f"Nivel de log cambiado a: {level}")
        
    # ========== MÉTODOS DE DISTRIBUCIÓN (NUEVOS - FASE 8.4) ==========
        
    def show_installer_dialog(self):
        """Muestra el diálogo de generación de instalador"""
        try:
            from .installer_dialog import InstallerDialog
            from ..installer.package_manager import PackageManager
            
            package_manager = PackageManager(self.config)
            dialog = InstallerDialog(self.root, package_manager)
            
        except Exception as e:
            logging.error(f"Error mostrando diálogo de instalador: {e}")
            messagebox.showerror("Error", f"No se pudo cargar el diálogo de instalador: {str(e)}")

    def create_portable_package(self):
        """Crea un paquete portable directamente"""
        try:
            from ..installer.package_manager import PackageManager
            
            package_manager = PackageManager(self.config)
            
            # Mostrar diálogo de confirmación
            if messagebox.askyesno(
                "Crear Paquete Portable",
                "¿Deseas crear un paquete portable de LocalHost Pro?\n\n"
                "Esto generará un archivo ZIP que puede ejecutarse en cualquier Windows sin instalación."
            ):
                # Ejecutar en hilo separado
                def create_package():
                    try:
                        success = package_manager.create_portable_version()
                        if success:
                            messagebox.showinfo(
                                "Paquete Creado",
                                "Paquete portable creado exitosamente.\n\n"
                                "El archivo se encuentra en: dist/LocalHostPro_Portable.zip"
                            )
                        else:
                            messagebox.showerror("Error", "No se pudo crear el paquete portable.")
                    except Exception as e:
                        messagebox.showerror("Error", f"Error creando paquete: {str(e)}")
                
                thread = threading.Thread(target=create_package, daemon=True)
                thread.start()
                
        except Exception as e:
            logging.error(f"Error creando paquete portable: {e}")
            messagebox.showerror("Error", f"No se pudo crear el paquete portable: {str(e)}")

    def show_build_settings(self):
        """Muestra la configuración de build"""
        messagebox.showinfo(
            "Configuración de Build",
            "Configuración de construcción y empaquetado:\n\n"
            "• Versión actual: 1.0.0\n"
            "• Plataforma objetivo: Windows 11\n"
            "• Python: 3.13.3\n"
            "• Dependencias: Tkinter, Requests, PyOpenSSL\n\n"
            "Usa 'Generar Instalador' para crear distribuciones."
        )
        
    # ========== MÉTODOS DE AYUDA ==========
        
    def show_help(self):
        """Muestra la ayuda"""
        messagebox.showinfo("Ayuda", 
                           "LocalHost Pro - Servidor Personal\n\n"
                           "Convierte tu PC en un servidor web accesible desde internet.\n\n"
                           "Pasos:\n"
                           "1. Configura el servidor relay\n"
                           "2. Crea túneles para tus aplicaciones\n"
                           "3. Comparte las URLs públicas\n\n"
                           "Características:\n"
                           "• Servidor web local\n"
                           "• Sistema de túneles propio\n"
                           "• Gestión de proyectos\n"
                           "• Panel de administración web\n"
                           "• Autenticación y seguridad\n"
                           "• Dominios personalizados\n"
                           "• Cache y optimización")
        
    def show_about(self):
        """Muestra información acerca de la aplicación"""
        messagebox.showinfo("Acerca de",
                           f"LocalHost Pro v{self.config.get('version', '1.0.0')}\n\n"
                           "Servidor web personal con sistema de túneles propio\n"
                           "Desarrollado con Python y Tkinter\n\n"
                           "Características:\n"
                           "• Interfaz gráfica moderna\n"
                           "• Servidor web integrado\n"
                           "• Túneles 100% propios\n"
                           "• Gestión de proyectos\n"
                           "• Panel de administración\n"
                           "• Sistema de seguridad\n"
                           "• Dominios personalizados\n"
                           "• Optimización con cache\n"
                           "• Sistema de empaquetado")
        
    def start(self):
        """Inicia la aplicación"""
        logging.info("Iniciando LocalHost Pro...")
        self.root.mainloop()