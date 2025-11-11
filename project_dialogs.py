import tkinter as tk
from tkinter import ttk, messagebox
import logging
import re

class NewProjectDialog:
    """Diálogo para crear nuevos proyectos web"""
    
    def __init__(self, parent, project_manager, on_project_created=None):
        self.parent = parent
        self.project_manager = project_manager
        self.on_project_created = on_project_created
        self.dialog = None
        self.result = None
        
    def show(self):
        """Muestra el diálogo de nuevo proyecto"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("➕ Nuevo Proyecto Web")
        self.dialog.geometry("500x400")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Centrar diálogo
        self.dialog.geometry("+%d+%d" % (
            self.parent.winfo_rootx() + 50,
            self.parent.winfo_rooty() + 50
        ))
        
        self.create_widgets()
        return self.result
    
    def create_widgets(self):
        """Crea los widgets del diálogo"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = ttk.Label(main_frame, text="Crear Nuevo Proyecto Web", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Formulario
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        # Nombre del proyecto
        ttk.Label(form_frame, text="Nombre del Proyecto:*").grid(
            row=0, column=0, sticky="w", pady=(0, 5))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(form_frame, textvariable=self.name_var, width=40)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 10), padx=(10, 0))
        self.name_entry.bind('<KeyRelease>', self._validate_name)
        
        # Indicador de validación de nombre
        self.name_status = ttk.Label(form_frame, text="", foreground="red")
        self.name_status.grid(row=1, column=1, sticky="w", pady=(0, 15))
        
        # Tipo de proyecto
        ttk.Label(form_frame, text="Tipo de Proyecto:*").grid(
            row=2, column=0, sticky="w", pady=(0, 5))
        self.type_var = tk.StringVar(value="static")
        type_combo = ttk.Combobox(form_frame, textvariable=self.type_var,
                                 values=["static", "html", "php"], 
                                 state="readonly", width=37)
        type_combo.grid(row=2, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))
        
        # Template
        ttk.Label(form_frame, text="Plantilla:*").grid(
            row=3, column=0, sticky="w", pady=(0, 5))
        self.template_var = tk.StringVar(value="basic")
        template_combo = ttk.Combobox(form_frame, textvariable=self.template_var,
                                     values=["basic", "empty", "dashboard"], 
                                     state="readonly", width=37)
        template_combo.grid(row=3, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))
        
        # Descripción
        ttk.Label(form_frame, text="Descripción:").grid(
            row=4, column=0, sticky="nw", pady=(0, 5))
        self.desc_text = tk.Text(form_frame, width=40, height=4)
        self.desc_text.grid(row=4, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))
        
        # Scrollbar para descripción
        desc_scroll = ttk.Scrollbar(form_frame, orient="vertical", command=self.desc_text.yview)
        desc_scroll.grid(row=4, column=2, sticky="ns", pady=(0, 15))
        self.desc_text.configure(yscrollcommand=desc_scroll.set)
        
        # Información del proyecto
        info_frame = ttk.LabelFrame(main_frame, text="Información del Proyecto")
        info_frame.pack(fill=tk.X, pady=(10, 20))
        
        info_text = tk.Text(info_frame, height=4, wrap=tk.WORD, font=("Arial", 9))
        info_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        info_content = """• Static: HTML, CSS, JavaScript estático
• HTML: Proyecto HTML básico  
• PHP: Proyecto con soporte PHP (requiere servidor PHP)

Plantillas disponibles:
• Basic: Estructura completa con navegación y estilos
• Empty: Proyecto vacío con estructura básica
• Dashboard: Template con panel de administración"""
        
        info_text.insert(tk.END, info_content)
        info_text.configure(state="disabled")
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancelar", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT, padx=(10, 0))
        
        self.create_btn = ttk.Button(button_frame, text="Crear Proyecto", 
                                   command=self.create_project, state="disabled")
        self.create_btn.pack(side=tk.RIGHT)
        
        # Configurar grid weights
        form_frame.columnconfigure(1, weight=1)
        
        # Enfocar el campo de nombre
        self.name_entry.focus()
    
    def _validate_name(self, event=None):
        """Valida el nombre del proyecto"""
        name = self.name_var.get().strip()
        
        if not name:
            self.name_status.config(text="El nombre es requerido")
            self.create_btn.config(state="disabled")
            return
        
        # Validar caracteres permitidos
        if not re.match(r'^[a-zA-Z0-9_-]+$', name):
            self.name_status.config(text="Solo letras, números, guiones y guiones bajos")
            self.create_btn.config(state="disabled")
            return
        
        # Validar longitud
        if len(name) < 3:
            self.name_status.config(text="Mínimo 3 caracteres")
            self.create_btn.config(state="disabled")
            return
        
        # Verificar si el proyecto ya existe
        if self.project_manager.project_exists(name):
            self.name_status.config(text="Ya existe un proyecto con este nombre")
            self.create_btn.config(state="disabled")
            return
        
        # Nombre válido
        self.name_status.config(text="✓ Nombre disponible", foreground="green")
        self.create_btn.config(state="normal")
    
    def create_project(self):
        """Crea el nuevo proyecto"""
        name = self.name_var.get().strip()
        project_type = self.type_var.get()
        template = self.template_var.get()
        description = self.desc_text.get("1.0", tk.END).strip()
        
        try:
            # Crear proyecto
            success = self.project_manager.create_project(
                name=name,
                project_type=project_type,
                template=template,
                description=description
            )
            
            if success:
                logging.info(f"Proyecto creado exitosamente: {name}")
                messagebox.showinfo("Éxito", f"Proyecto '{name}' creado correctamente")
                
                # Llamar callback si existe
                if self.on_project_created:
                    self.on_project_created()
                
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", f"No se pudo crear el proyecto '{name}'")
                
        except Exception as e:
            logging.error(f"Error creando proyecto: {e}")
            messagebox.showerror("Error", f"Error al crear proyecto: {str(e)}")

class EditProjectDialog:
    """Diálogo para editar proyectos existentes"""
    
    def __init__(self, parent, project_manager, project_name, on_project_updated=None):
        self.parent = parent
        self.project_manager = project_manager
        self.project_name = project_name
        self.on_project_updated = on_project_updated
        self.dialog = None
        self.project_data = None
        
    def show(self):
        """Muestra el diálogo de edición"""
        # Obtener datos del proyecto
        self.project_data = self.project_manager.get_project(self.project_name)
        if not self.project_data:
            messagebox.showerror("Error", f"Proyecto '{self.project_name}' no encontrado")
            return
        
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title(f"✏️ Editar Proyecto: {self.project_name}")
        self.dialog.geometry("500x300")
        self.dialog.resizable(False, False)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # Centrar diálogo
        self.dialog.geometry("+%d+%d" % (
            self.parent.winfo_rootx() + 50,
            self.parent.winfo_rooty() + 50
        ))
        
        self.create_widgets()
    
    def create_widgets(self):
        """Crea los widgets del diálogo"""
        # Frame principal
        main_frame = ttk.Frame(self.dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = ttk.Label(main_frame, text=f"Editar: {self.project_name}", 
                               font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Formulario
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        # Descripción
        ttk.Label(form_frame, text="Descripción:").grid(
            row=0, column=0, sticky="nw", pady=(0, 5))
        self.desc_text = tk.Text(form_frame, width=40, height=6)
        self.desc_text.grid(row=0, column=1, sticky="ew", pady=(0, 15), padx=(10, 0))
        
        # Cargar descripción actual
        current_desc = self.project_data.get('description', '')
        self.desc_text.insert("1.0", current_desc)
        
        # Scrollbar para descripción
        desc_scroll = ttk.Scrollbar(form_frame, orient="vertical", command=self.desc_text.yview)
        desc_scroll.grid(row=0, column=2, sticky="ns", pady=(0, 15))
        self.desc_text.configure(yscrollcommand=desc_scroll.set)
        
        # Información de solo lectura
        info_frame = ttk.LabelFrame(main_frame, text="Información del Proyecto")
        info_frame.pack(fill=tk.X, pady=(10, 20))
        
        info_text = f"""Nombre: {self.project_data['name']}
Tipo: {self.project_data['type']}
Plantilla: {self.project_data.get('template', 'basic')}
Creado: {self._format_timestamp(self.project_data.get('created_at', 0))}
Ruta: {self.project_data['path']}"""
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT)
        info_label.pack(padx=10, pady=10, anchor="w")
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Cancelar", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT, padx=(10, 0))
        
        ttk.Button(button_frame, text="Guardar Cambios", 
                  command=self.save_changes).pack(side=tk.RIGHT)
        
        # Configurar grid weights
        form_frame.columnconfigure(1, weight=1)
        
        # Enfocar el campo de descripción
        self.desc_text.focus()
    
    def _format_timestamp(self, timestamp):
        """Formatea un timestamp a fecha legible"""
        from datetime import datetime
        if timestamp:
            return datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
        return "N/A"
    
    def save_changes(self):
        """Guarda los cambios del proyecto"""
        description = self.desc_text.get("1.0", tk.END).strip()
        
        try:
            updates = {
                "description": description
            }
            
            success = self.project_manager.update_project(
                self.project_name, 
                updates
            )
            
            if success:
                logging.info(f"Proyecto actualizado: {self.project_name}")
                messagebox.showinfo("Éxito", f"Proyecto '{self.project_name}' actualizado")
                
                # Llamar callback si existe
                if self.on_project_updated:
                    self.on_project_updated()
                
                self.dialog.destroy()
            else:
                messagebox.showerror("Error", f"No se pudo actualizar el proyecto")
                
        except Exception as e:
            logging.error(f"Error actualizando proyecto: {e}")
            messagebox.showerror("Error", f"Error al actualizar proyecto: {str(e)}")