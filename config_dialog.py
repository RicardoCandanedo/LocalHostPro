import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import logging
from ..utils.advanced_config import AdvancedConfigManager

class ConfigDialog:
    """Diálogo de configuración avanzada"""
    
    def __init__(self, parent, config_manager: AdvancedConfigManager):
        self.parent = parent
        self.config_manager = config_manager
        self.dialog = None
        
    def show(self):
        """Muestra el diálogo de configuración"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("⚙️ Configuración Avanzada")
        self.dialog.geometry("800x600")
        self.dialog.minsize(700, 500)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Centrar diálogo
        self.dialog.geometry("+%d+%d" % (
            self.parent.winfo_rootx() + 50,
            self.parent.winfo_rooty() + 50
        ))
        
        self.create_widgets()
        self.load_current_config()
    
    def create_widgets(self):
        """Crea los widgets del diálogo"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Notebook (pestañas)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Pestañas
        self.server_tab = ttk.Frame(self.notebook)
        self.tunnel_tab = ttk.Frame(self.notebook)
        self.security_tab = ttk.Frame(self.notebook)
        self.domains_tab = ttk.Frame(self.notebook)
        self.performance_tab = ttk.Frame(self.notebook)
        
        self.notebook.add(self.server_tab, text="🌐 Servidor")
        self.notebook.add(self.tunnel_tab, text="🔌 Túneles")
        self.notebook.add(self.security_tab, text="🔒 Seguridad")
        self.notebook.add(self.domains_tab, text="📡 Dominios")
        self.notebook.add(self.performance_tab, text="⚡ Rendimiento")
        
        # Configurar cada pestaña
        self.setup_server_tab()
        self.setup_tunnel_tab()
        self.setup_security_tab()
        self.setup_domains_tab()
        self.setup_performance_tab()
        
        # Barra de botones
        self.create_button_bar(main_frame)
    
    def setup_server_tab(self):
        """Configura la pestaña del servidor"""
        # Frame con scroll
        canvas = tk.Canvas(self.server_tab)
        scrollbar = ttk.Scrollbar(self.server_tab, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Configuración del servidor web
        server_frame = ttk.LabelFrame(scrollable_frame, text="Configuración del Servidor Web")
        server_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Puerto del servidor
        ttk.Label(server_frame, text="Puerto del Servidor:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.web_port_var = tk.StringVar()
        ttk.Entry(server_frame, textvariable=self.web_port_var, width=10).grid(row=0, column=1, sticky="w", padx=5, pady=2)
        
        # Directorio web
        ttk.Label(server_frame, text="Directorio Web:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.web_root_var = tk.StringVar()
        web_root_frame = ttk.Frame(server_frame)
        web_root_frame.grid(row=1, column=1, columnspan=2, sticky="we", padx=5, pady=2)
        ttk.Entry(web_root_frame, textvariable=self.web_root_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(web_root_frame, text="Examinar", command=self.browse_web_root).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Conexiones máximas
        ttk.Label(server_frame, text="Conexiones Máximas:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.max_conn_var = tk.StringVar()
        ttk.Entry(server_frame, textvariable=self.max_conn_var, width=10).grid(row=2, column=1, sticky="w", padx=5, pady=2)
        
        # Timeout
        ttk.Label(server_frame, text="Timeout (segundos):").grid(row=3, column=0, sticky="w", padx=5, pady=2)
        self.timeout_var = tk.StringVar()
        ttk.Entry(server_frame, textvariable=self.timeout_var, width=10).grid(row=3, column=1, sticky="w", padx=5, pady=2)
        
        # CORS
        self.cors_var = tk.BooleanVar()
        ttk.Checkbutton(server_frame, text="Habilitar CORS", variable=self.cors_var).grid(row=4, column=0, columnspan=2, sticky="w", padx=5, pady=2)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def setup_tunnel_tab(self):
        """Configura la pestaña de túneles"""
        tunnel_frame = ttk.LabelFrame(self.tunnel_tab, text="Configuración del Sistema de Túneles")
        tunnel_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Host del relay
        ttk.Label(tunnel_frame, text="Host del Relay:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.relay_host_var = tk.StringVar()
        ttk.Entry(tunnel_frame, textvariable=self.relay_host_var, width=20).grid(row=0, column=1, sticky="w", padx=5, pady=2)
        
        # Puerto del relay
        ttk.Label(tunnel_frame, text="Puerto del Relay:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.relay_port_var = tk.StringVar()
        ttk.Entry(tunnel_frame, textvariable=self.relay_port_var, width=10).grid(row=1, column=1, sticky="w", padx=5, pady=2)
        
        # Dominio público
        ttk.Label(tunnel_frame, text="Dominio Público:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.public_domain_var = tk.StringVar()
        ttk.Entry(tunnel_frame, textvariable=self.public_domain_var, width=20).grid(row=2, column=1, sticky="w", padx=5, pady=2)
        
        # SSL
        self.ssl_var = tk.BooleanVar()
        ttk.Checkbutton(tunnel_frame, text="Habilitar SSL", variable=self.ssl_var).grid(row=3, column=0, columnspan=2, sticky="w", padx=5, pady=2)
        
        # Intervalo keep-alive
        ttk.Label(tunnel_frame, text="Intervalo Keep-alive (seg):").grid(row=4, column=0, sticky="w", padx=5, pady=2)
        self.keep_alive_var = tk.StringVar()
        ttk.Entry(tunnel_frame, textvariable=self.keep_alive_var, width=10).grid(row=4, column=1, sticky="w", padx=5, pady=2)
        
        # Túneles máximos por usuario
        ttk.Label(tunnel_frame, text="Túneles Máximos por Usuario:").grid(row=5, column=0, sticky="w", padx=5, pady=2)
        self.max_tunnels_var = tk.StringVar()
        ttk.Entry(tunnel_frame, textvariable=self.max_tunnels_var, width=10).grid(row=5, column=1, sticky="w", padx=5, pady=2)
    
    def setup_security_tab(self):
        """Configura la pestaña de seguridad"""
        security_frame = ttk.LabelFrame(self.security_tab, text="Configuración de Seguridad")
        security_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Autenticación
        self.auth_var = tk.BooleanVar()
        auth_check = ttk.Checkbutton(security_frame, text="Habilitar Autenticación", 
                                   variable=self.auth_var, command=self.toggle_auth_fields)
        auth_check.grid(row=0, column=0, columnspan=2, sticky="w", padx=5, pady=2)
        
        # Usuario admin
        ttk.Label(security_frame, text="Usuario Admin:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.admin_user_var = tk.StringVar()
        ttk.Entry(security_frame, textvariable=self.admin_user_var, width=15).grid(row=1, column=1, sticky="w", padx=5, pady=2)
        
        # Password admin
        ttk.Label(security_frame, text="Password Admin:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.admin_pass_var = tk.StringVar()
        ttk.Entry(security_frame, textvariable=self.admin_pass_var, show="*", width=15).grid(row=2, column=1, sticky="w", padx=5, pady=2)
        
        # Clave secreta
        ttk.Label(security_frame, text="Clave Secreta:").grid(row=3, column=0, sticky="w", padx=5, pady=2)
        self.secret_key_var = tk.StringVar()
        ttk.Entry(security_frame, textvariable=self.secret_key_var, width=20).grid(row=3, column=1, sticky="w", padx=5, pady=2)
        
        # Rate limiting
        self.rate_limit_var = tk.BooleanVar()
        ttk.Checkbutton(security_frame, text="Habilitar Rate Limiting", 
                       variable=self.rate_limit_var).grid(row=4, column=0, columnspan=2, sticky="w", padx=5, pady=2)
        
        ttk.Label(security_frame, text="Requests por Minuto:").grid(row=5, column=0, sticky="w", padx=5, pady=2)
        self.requests_per_min_var = tk.StringVar()
        ttk.Entry(security_frame, textvariable=self.requests_per_min_var, width=10).grid(row=5, column=1, sticky="w", padx=5, pady=2)
    
    def setup_domains_tab(self):
        """Configura la pestaña de dominios"""
        domains_frame = ttk.LabelFrame(self.domains_tab, text="Dominios Personalizados")
        domains_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Habilitar dominios personalizados
        self.custom_domains_var = tk.BooleanVar()
        ttk.Checkbutton(domains_frame, text="Habilitar Dominios Personalizados", 
                       variable=self.custom_domains_var).pack(anchor="w", padx=5, pady=5)
        
        # Área para lista de dominios
        ttk.Label(domains_frame, text="Dominios Configurados:").pack(anchor="w", padx=5, pady=(10, 5))
        
        # Treeview para dominios
        columns = ("dominio", "subdominio", "proyecto")
        self.domains_tree = ttk.Treeview(domains_frame, columns=columns, show="headings", height=8)
        
        self.domains_tree.heading("dominio", text="Dominio")
        self.domains_tree.heading("subdominio", text="Subdominio")
        self.domains_tree.heading("proyecto", text="Proyecto Asociado")
        
        self.domains_tree.column("dominio", width=150)
        self.domains_tree.column("subdominio", width=120)
        self.domains_tree.column("proyecto", width=150)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(domains_frame, orient="vertical", command=self.domains_tree.yview)
        self.domains_tree.configure(yscrollcommand=scrollbar.set)
        
        self.domains_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 5))
        
        # Controles de dominios
        domain_controls = ttk.Frame(domains_frame)
        domain_controls.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(domain_controls, text="➕ Agregar Dominio", 
                  command=self.add_domain).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(domain_controls, text="✏️ Editar", 
                  command=self.edit_domain).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(domain_controls, text="🗑️ Eliminar", 
                  command=self.delete_domain).pack(side=tk.LEFT)
    
    def setup_performance_tab(self):
        """Configura la pestaña de rendimiento"""
        perf_frame = ttk.LabelFrame(self.performance_tab, text="Configuración de Rendimiento")
        perf_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Cache
        self.cache_var = tk.BooleanVar()
        ttk.Checkbutton(perf_frame, text="Habilitar Cache", variable=self.cache_var).grid(row=0, column=0, sticky="w", padx=5, pady=2)
        
        # Compresión
        self.compression_var = tk.BooleanVar()
        ttk.Checkbutton(perf_frame, text="Habilitar Compresión", variable=self.compression_var).grid(row=1, column=0, sticky="w", padx=5, pady=2)
        
        # Nivel de compresión
        ttk.Label(perf_frame, text="Nivel Compresión GZIP:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.gzip_level_var = tk.StringVar()
        gzip_combo = ttk.Combobox(perf_frame, textvariable=self.gzip_level_var, 
                                 values=["1", "2", "3", "4", "5", "6", "7", "8", "9"], 
                                 state="readonly", width=5)
        gzip_combo.grid(row=2, column=1, sticky="w", padx=5, pady=2)
    
    def create_button_bar(self, parent):
        """Crea la barra de botones"""
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Botones izquierda
        left_frame = ttk.Frame(button_frame)
        left_frame.pack(side=tk.LEFT)
        
        ttk.Button(left_frame, text="🔄 Restablecer", 
                  command=self.reset_config).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(left_frame, text="📤 Exportar", 
                  command=self.export_config).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(left_frame, text="📥 Importar", 
                  command=self.import_config).pack(side=tk.LEFT)
        
        # Botones derecha
        right_frame = ttk.Frame(button_frame)
        right_frame.pack(side=tk.RIGHT)
        
        ttk.Button(right_frame, text="Cancelar", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(right_frame, text="Guardar", 
                  command=self.save_config).pack(side=tk.RIGHT)
    
    def toggle_auth_fields(self):
        """Habilita/deshabilita campos de autenticación"""
        state = "normal" if self.auth_var.get() else "disabled"
        # Implementar lógica para cambiar estado de campos
    
    def browse_web_root(self):
        """Abre diálogo para seleccionar directorio web"""
        directory = filedialog.askdirectory(title="Seleccionar Directorio Web")
        if directory:
            self.web_root_var.set(directory)
    
    def load_current_config(self):
        """Carga la configuración actual en los campos"""
        # Servidor web
        self.web_port_var.set(str(self.config_manager.get('web_server.port')))
        self.web_root_var.set(self.config_manager.get('web_server.web_root'))
        self.max_conn_var.set(str(self.config_manager.get('web_server.max_connections')))
        self.timeout_var.set(str(self.config_manager.get('web_server.timeout')))
        self.cors_var.set(self.config_manager.get('web_server.enable_cors'))
        
        # Túneles
        self.relay_host_var.set(self.config_manager.get('tunnel_system.relay_host'))
        self.relay_port_var.set(str(self.config_manager.get('tunnel_system.relay_port')))
        self.public_domain_var.set(self.config_manager.get('tunnel_system.public_domain'))
        self.ssl_var.set(self.config_manager.get('tunnel_system.enable_ssl'))
        self.keep_alive_var.set(str(self.config_manager.get('tunnel_system.keep_alive_interval')))
        self.max_tunnels_var.set(str(self.config_manager.get('tunnel_system.max_tunnels_per_user')))
        
        # Seguridad
        self.auth_var.set(self.config_manager.get('security.enable_authentication'))
        self.admin_user_var.set(self.config_manager.get('security.admin_username'))
        self.admin_pass_var.set(self.config_manager.get('security.admin_password'))
        self.secret_key_var.set(self.config_manager.get('security.secret_key'))
        self.rate_limit_var.set(self.config_manager.get('security.rate_limiting.enabled'))
        self.requests_per_min_var.set(str(self.config_manager.get('security.rate_limiting.requests_per_minute')))
        
        # Dominios
        self.custom_domains_var.set(self.config_manager.get('custom_domains.enabled'))
        
        # Rendimiento
        self.cache_var.set(self.config_manager.get('performance.cache_enabled'))
        self.compression_var.set(self.config_manager.get('performance.compression_enabled'))
        self.gzip_level_var.set(str(self.config_manager.get('performance.gzip_level')))
        
        # Cargar dominios en treeview
        self.load_domains_list()
    
    def load_domains_list(self):
        """Carga la lista de dominios en el treeview"""
        for item in self.domains_tree.get_children():
            self.domains_tree.delete(item)
        
        domains = self.config_manager.get('custom_domains.domains', {})
        for domain, config in domains.items():
            self.domains_tree.insert("", tk.END, values=(
                domain,
                config.get('subdomain', ''),
                config.get('project', '')
            ))
    
    def save_config(self):
        """Guarda la configuración"""
        try:
            # Validar antes de guardar
            errors = self._validate_form()
            if errors:
                error_msg = "Errores en la configuración:\n\n" + "\n".join(errors.values())
                messagebox.showerror("Errores de Validación", error_msg)
                return
            
            # Guardar servidor web
            self.config_manager.set('web_server.port', int(self.web_port_var.get()))
            self.config_manager.set('web_server.web_root', self.web_root_var.get())
            self.config_manager.set('web_server.max_connections', int(self.max_conn_var.get()))
            self.config_manager.set('web_server.timeout', int(self.timeout_var.get()))
            self.config_manager.set('web_server.enable_cors', self.cors_var.get())
            
            # Guardar túneles
            self.config_manager.set('tunnel_system.relay_host', self.relay_host_var.get())
            self.config_manager.set('tunnel_system.relay_port', int(self.relay_port_var.get()))
            self.config_manager.set('tunnel_system.public_domain', self.public_domain_var.get())
            self.config_manager.set('tunnel_system.enable_ssl', self.ssl_var.get())
            self.config_manager.set('tunnel_system.keep_alive_interval', int(self.keep_alive_var.get()))
            self.config_manager.set('tunnel_system.max_tunnels_per_user', int(self.max_tunnels_var.get()))
            
            # Guardar seguridad
            self.config_manager.set('security.enable_authentication', self.auth_var.get())
            self.config_manager.set('security.admin_username', self.admin_user_var.get())
            self.config_manager.set('security.admin_password', self.admin_pass_var.get())
            self.config_manager.set('security.secret_key', self.secret_key_var.get())
            self.config_manager.set('security.rate_limiting.enabled', self.rate_limit_var.get())
            self.config_manager.set('security.rate_limiting.requests_per_minute', int(self.requests_per_min_var.get()))
            
            # Guardar dominios
            self.config_manager.set('custom_domains.enabled', self.custom_domains_var.get())
            
            # Guardar rendimiento
            self.config_manager.set('performance.cache_enabled', self.cache_var.get())
            self.config_manager.set('performance.compression_enabled', self.compression_var.get())
            self.config_manager.set('performance.gzip_level', int(self.gzip_level_var.get()))
            
            messagebox.showinfo("Éxito", "Configuración guardada correctamente")
            self.dialog.destroy()
            
        except Exception as e:
            logging.error(f"Error guardando configuración: {e}")
            messagebox.showerror("Error", f"No se pudo guardar la configuración: {str(e)}")
    
    def _validate_form(self) -> dict:
        """Valida el formulario y retorna errores"""
        errors = {}
        
        try:
            # Validar puertos
            port = int(self.web_port_var.get())
            if port < 1 or port > 65535:
                errors['web_port'] = "Puerto web debe ser entre 1 y 65535"
        except ValueError:
            errors['web_port'] = "Puerto web debe ser un número"
        
        try:
            relay_port = int(self.relay_port_var.get())
            if relay_port < 1 or relay_port > 65535:
                errors['relay_port'] = "Puerto relay debe ser entre 1 y 65535"
        except ValueError:
            errors['relay_port'] = "Puerto relay debe ser un número"
        
        # Validar directorio web
        if not self.web_root_var.get().strip():
            errors['web_root'] = "Directorio web no puede estar vacío"
        
        return errors
    
    def reset_config(self):
        """Restablece la configuración a valores por defecto"""
        if messagebox.askyesno("Confirmar", "¿Restablecer toda la configuración a valores por defecto?"):
            self.config_manager.reset_to_defaults()
            self.load_current_config()
            messagebox.showinfo("Éxito", "Configuración restablecida")
    
    def export_config(self):
        """Exporta la configuración a un archivo"""
        filename = filedialog.asksaveasfilename(
            title="Exportar Configuración",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            if self.config_manager.export_config(filename):
                messagebox.showinfo("Éxito", f"Configuración exportada a:\n{filename}")
    
    def import_config(self):
        """Importa configuración desde un archivo"""
        filename = filedialog.askopenfilename(
            title="Importar Configuración",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            if self.config_manager.import_config(filename):
                self.load_current_config()
                messagebox.showinfo("Éxito", f"Configuración importada desde:\n{filename}")
    
    def add_domain(self):
        """Agrega un nuevo dominio personalizado"""
        messagebox.showinfo("Agregar Dominio", "Funcionalidad en desarrollo")
    
    def edit_domain(self):
        """Edita un dominio existente"""
        selection = self.domains_tree.selection()
        if not selection:
            messagebox.showwarning("Editar Dominio", "Selecciona un dominio para editar")
            return
        messagebox.showinfo("Editar Dominio", "Funcionalidad en desarrollo")
    
    def delete_domain(self):
        """Elimina un dominio existente"""
        selection = self.domains_tree.selection()
        if not selection:
            messagebox.showwarning("Eliminar Dominio", "Selecciona un dominio para eliminar")
            return
        
        domain = self.domains_tree.item(selection[0], 'values')[0]
        if messagebox.askyesno("Confirmar", f"¿Eliminar el dominio '{domain}'?"):
            # Implementar eliminación
            self.load_domains_list()