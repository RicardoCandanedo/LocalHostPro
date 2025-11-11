import tkinter as tk
from tkinter import ttk, messagebox
import logging
import re
from ..domains.domain_manager import DomainManager

class DomainDialog:
    """Diálogo para gestión de dominios personalizados"""
    
    def __init__(self, parent, domain_manager: DomainManager, project_manager):
        self.parent = parent
        self.domain_manager = domain_manager
        self.project_manager = project_manager
        self.dialog = None
        
    def show(self):
        """Muestra el diálogo de gestión de dominios"""
        if not self.domain_manager.is_enabled():
            messagebox.showwarning(
                "Dominios Deshabilitados",
                "Los dominios personalizados no están habilitados.\n\n"
                "Habilítalos en la configuración avanzada."
            )
            return
        
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("📡 Gestión de Dominios Personalizados")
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
        self.load_domains()
    
    def create_widgets(self):
        """Crea los widgets del diálogo"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(title_frame, text="Gestión de Dominios Personalizados", 
                 font=("Arial", 14, "bold")).pack(side=tk.LEFT)
        
        # Estadísticas
        stats = self.domain_manager.get_domain_stats()
        stats_text = f"Dominios: {stats['total_domains']} • Activos: {stats['active_domains']} • SSL: {stats['domains_with_ssl']}"
        ttk.Label(title_frame, text=stats_text, foreground="gray").pack(side=tk.RIGHT)
        
        # Frame de controles
        controls_frame = ttk.Frame(main_frame)
        controls_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(controls_frame, text="➕ Agregar Dominio", 
                  command=self.show_add_domain_dialog).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="✏️ Editar", 
                  command=self.edit_domain).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🗑️ Eliminar", 
                  command=self.delete_domain).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="🔄 Actualizar", 
                  command=self.load_domains).pack(side=tk.LEFT)
        
        # Lista de dominios
        list_frame = ttk.LabelFrame(main_frame, text="Dominios Configurados")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Treeview para dominios
        columns = ("dominio", "subdominio", "proyecto", "ssl", "estado")
        self.domains_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        # Configurar columnas
        self.domains_tree.heading("dominio", text="Dominio")
        self.domains_tree.heading("subdominio", text="Subdominio Asociado")
        self.domains_tree.heading("proyecto", text="Proyecto")
        self.domains_tree.heading("ssl", text="SSL")
        self.domains_tree.heading("estado", text="Estado")
        
        self.domains_tree.column("dominio", width=200)
        self.domains_tree.column("subdominio", width=150)
        self.domains_tree.column("proyecto", width=150)
        self.domains_tree.column("ssl", width=80)
        self.domains_tree.column("estado", width=100)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.domains_tree.yview)
        self.domains_tree.configure(yscrollcommand=scrollbar.set)
        
        self.domains_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Información
        info_frame = ttk.LabelFrame(main_frame, text="Información")
        info_frame.pack(fill=tk.X, pady=(10, 0))
        
        info_text = """
• Los dominios personalizados permiten usar tu propio dominio en lugar de localtunnel.me
• Debes configurar los registros DNS de tu dominio para que apunten al servidor relay
• El SSL automático está disponible para dominios válidos
• Los cambios en DNS pueden tardar hasta 24 horas en propagarse
        """
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT)
        info_label.pack(padx=10, pady=10, anchor="w")
        
        # Botones de cierre
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Cerrar", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT)
    
    def load_domains(self):
        """Carga los dominios en la lista"""
        # Limpiar lista existente
        for item in self.domains_tree.get_children():
            self.domains_tree.delete(item)
        
        # Obtener dominios
        domains = self.domain_manager.get_all_domains()
        
        # Agregar a la lista
        for domain_info in domains:
            domain = domain_info['domain']
            subdomain = domain_info.get('subdomain', 'N/A')
            project = domain_info.get('project', 'N/A')
            ssl = "✅" if domain_info.get('ssl_enabled', True) else "❌"
            estado = "🟢 Activo" if domain_info.get('active', True) else "🔴 Inactivo"
            
            self.domains_tree.insert("", tk.END, values=(
                domain, subdomain, project, ssl, estado
            ))
        
        # Actualizar estadísticas en título
        stats = self.domain_manager.get_domain_stats()
        stats_text = f"Dominios: {stats['total_domains']} • Activos: {stats['active_domains']} • SSL: {stats['domains_with_ssl']}"
        
        # Buscar y actualizar label de estadísticas
        for widget in self.dialog.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Label) and "Dominios:" in child.cget('text'):
                        child.config(text=stats_text)
                        break
    
    def show_add_domain_dialog(self):
        """Muestra diálogo para agregar dominio"""
        dialog = tk.Toplevel(self.dialog)
        dialog.title("➕ Agregar Dominio Personalizado")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # Centrar diálogo
        dialog.geometry("+%d+%d" % (
            self.dialog.winfo_rootx() + 100,
            self.dialog.winfo_rooty() + 100
        ))
        
        # Formulario
        form_frame = ttk.Frame(dialog, padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(form_frame, text="Dominio Personalizado:*", 
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))
        
        domain_var = tk.StringVar()
        domain_entry = ttk.Entry(form_frame, textvariable=domain_var, width=40)
        domain_entry.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(form_frame, text="Ejemplo: mi-sitio.com, app.midominio.net", 
                 foreground="gray", font=("Arial", 8)).pack(anchor="w", pady=(0, 15))
        
        # Subdominio asociado
        ttk.Label(form_frame, text="Subdominio Asociado:*", 
                 font=("Arial", 10, "bold")).pack(anchor="w", pady=(0, 5))
        
        subdomain_var = tk.StringVar()
        subdomain_combo = ttk.Combobox(form_frame, textvariable=subdomain_var, state="readonly")
        subdomain_combo.pack(fill=tk.X, pady=(0, 15))
        
        # Cargar subdominios disponibles
        self.load_available_subdomains(subdomain_combo)
        
        # Proyecto asociado
        ttk.Label(form_frame, text="Proyecto Asociado:", 
                 font=("Arial", 10)).pack(anchor="w", pady=(0, 5))
        
        project_var = tk.StringVar()
        project_combo = ttk.Combobox(form_frame, textvariable=project_var, state="readonly")
        project_combo.pack(fill=tk.X, pady=(0, 15))
        
        # Cargar proyectos disponibles
        self.load_available_projects(project_combo)
        
        # SSL
        ssl_var = tk.BooleanVar(value=True)
        ssl_check = ttk.Checkbutton(form_frame, text="Habilitar SSL automático", 
                                   variable=ssl_var)
        ssl_check.pack(anchor="w", pady=(0, 20))
        
        # Mensaje de validación
        validation_label = ttk.Label(form_frame, text="", foreground="red")
        validation_label.pack(anchor="w", pady=(0, 10))
        
        def validate_and_add():
            domain = domain_var.get().strip()
            subdomain = subdomain_var.get()
            project = project_var.get() or "N/A"
            
            if not domain:
                validation_label.config(text="El dominio es requerido")
                return
            
            if not subdomain:
                validation_label.config(text="El subdominio asociado es requerido")
                return
            
            # Validar dominio
            is_valid, message = self.domain_manager.validate_domain(domain)
            if not is_valid:
                validation_label.config(text=message)
                return
            
            # Agregar dominio
            success, result_message = self.domain_manager.add_domain(
                domain, subdomain, project, ssl_var.get()
            )
            
            if success:
                messagebox.showinfo("Éxito", result_message)
                self.load_domains()
                dialog.destroy()
            else:
                validation_label.config(text=result_message)
        
        # Botones
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Agregar Dominio", 
                  command=validate_and_add).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Cancelar", 
                  command=dialog.destroy).pack(side=tk.RIGHT)
        
        domain_entry.focus()
    
    def load_available_subdomains(self, combo_widget):
        """Carga subdominios disponibles en el combobox"""
        # En un sistema real, esto obtendría los subdominios activos de los túneles
        # Por ahora, usamos ejemplos
        subdomains = ["mi-app", "mi-api", "testing", "dev", "staging"]
        combo_widget['values'] = subdomains
        if subdomains:
            combo_widget.set(subdomains[0])
    
    def load_available_projects(self, combo_widget):
        """Carga proyectos disponibles en el combobox"""
        projects = self.project_manager.get_all_projects()
        project_names = [project['name'] for project in projects]
        combo_widget['values'] = project_names
        if project_names:
            combo_widget.set(project_names[0])
    
    def edit_domain(self):
        """Edita un dominio existente"""
        selection = self.domains_tree.selection()
        if not selection:
            messagebox.showwarning("Editar Dominio", "Selecciona un dominio para editar")
            return
        
        selected_item = selection[0]
        domain = self.domains_tree.item(selected_item, 'values')[0]
        
        # Obtener configuración actual del dominio
        domain_config = self.domain_manager.get_domain(domain)
        if not domain_config:
            messagebox.showerror("Error", f"No se encontró la configuración para {domain}")
            return
        
        # Diálogo de edición (similar al de agregar)
        self.show_edit_domain_dialog(domain, domain_config)
    
    def show_edit_domain_dialog(self, domain: str, domain_config: dict):
        """Muestra diálogo para editar dominio"""
        dialog = tk.Toplevel(self.dialog)
        dialog.title(f"✏️ Editar Dominio: {domain}")
        dialog.geometry("500x350")
        dialog.resizable(False, False)
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # Formulario
        form_frame = ttk.Frame(dialog, padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(form_frame, text=f"Editando: {domain}", 
                 font=("Arial", 12, "bold")).pack(anchor="w", pady=(0, 20))
        
        # Proyecto asociado
        ttk.Label(form_frame, text="Proyecto Asociado:", 
                 font=("Arial", 10)).pack(anchor="w", pady=(0, 5))
        
        project_var = tk.StringVar(value=domain_config.get('project', ''))
        project_combo = ttk.Combobox(form_frame, textvariable=project_var, state="readonly")
        project_combo.pack(fill=tk.X, pady=(0, 15))
        self.load_available_projects(project_combo)
        
        # SSL
        ssl_var = tk.BooleanVar(value=domain_config.get('ssl_enabled', True))
        ssl_check = ttk.Checkbutton(form_frame, text="Habilitar SSL automático", 
                                   variable=ssl_var)
        ssl_check.pack(anchor="w", pady=(0, 15))
        
        # Estado
        active_var = tk.BooleanVar(value=domain_config.get('active', True))
        active_check = ttk.Checkbutton(form_frame, text="Dominio activo", 
                                      variable=active_var)
        active_check.pack(anchor="w", pady=(0, 20))
        
        def save_changes():
            updates = {
                'project': project_var.get(),
                'ssl_enabled': ssl_var.get(),
                'active': active_var.get()
            }
            
            success, message = self.domain_manager.update_domain(domain, **updates)
            
            if success:
                messagebox.showinfo("Éxito", message)
                self.load_domains()
                dialog.destroy()
            else:
                messagebox.showerror("Error", message)
        
        # Botones
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Guardar Cambios", 
                  command=save_changes).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Cancelar", 
                  command=dialog.destroy).pack(side=tk.RIGHT)
    
    def delete_domain(self):
        """Elimina un dominio existente"""
        selection = self.domains_tree.selection()
        if not selection:
            messagebox.showwarning("Eliminar Dominio", "Selecciona un dominio para eliminar")
            return
        
        selected_item = selection[0]
        domain = self.domains_tree.item(selected_item, 'values')[0]
        
        if messagebox.askyesno("Confirmar Eliminación", 
                             f"¿Estás seguro de eliminar el dominio '{domain}'?\n\n"
                             "Esta acción no se puede deshacer."):
            success, message = self.domain_manager.remove_domain(domain)
            
            if success:
                messagebox.showinfo("Éxito", message)
                self.load_domains()
            else:
                messagebox.showerror("Error", message)