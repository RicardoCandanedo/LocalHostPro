import tkinter as tk
from tkinter import ttk, messagebox
import threading
import platform

class InstallerDialog(tk.Toplevel):
    def __init__(self, parent, package_manager):
        super().__init__(parent)
        self.package_manager = package_manager
        self.parent = parent
        
        self.title("Empaquetado e Instalador - LocalHostPro")
        self.geometry("600x500")
        self.resizable(False, False)
        
        self.center_window()
        self.create_widgets()
        
    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        # Frame principal
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        title_label = ttk.Label(
            main_frame, 
            text="Generar Distribución", 
            font=("Arial", 16, "bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Opciones de empaquetado
        options_frame = ttk.LabelFrame(main_frame, text="Opciones de Distribución", padding="15")
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Windows Installer
        self.win_var = tk.BooleanVar()
        win_check = ttk.Checkbutton(
            options_frame,
            text="Instalador Windows (.exe)",
            variable=self.win_var,
            command=self.toggle_options
        )
        win_check.pack(anchor=tk.W, pady=5)
        
        # Versión Portable
        self.portable_var = tk.BooleanVar()
        portable_check = ttk.Checkbutton(
            options_frame,
            text="Versión Portable (ZIP)",
            variable=self.portable_var,
            command=self.toggle_options
        )
        portable_check.pack(anchor=tk.W, pady=5)
        
        # Paquete Debian (solo Linux)
        if platform.system() == "Linux":
            self.deb_var = tk.BooleanVar()
            deb_check = ttk.Checkbutton(
                options_frame,
                text="Paquete Debian (.deb)",
                variable=self.deb_var,
                command=self.toggle_options
            )
            deb_check.pack(anchor=tk.W, pady=5)
        
        # Docker Image
        self.docker_var = tk.BooleanVar()
        docker_check = ttk.Checkbutton(
            options_frame,
            text="Imagen Docker",
            variable=self.docker_var,
            command=self.toggle_options
        )
        docker_check.pack(anchor=tk.W, pady=5)
        
        # Configuración avanzada
        advanced_frame = ttk.LabelFrame(main_frame, text="Configuración Avanzada", padding="15")
        advanced_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Versión
        ttk.Label(advanced_frame, text="Versión:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.version_entry = ttk.Entry(advanced_frame, width=20)
        self.version_entry.insert(0, "1.0.0")
        self.version_entry.grid(row=0, column=1, sticky=tk.W, pady=5)
        
        # Directorio de salida
        ttk.Label(advanced_frame, text="Directorio salida:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.output_entry = ttk.Entry(advanced_frame, width=30)
        self.output_entry.insert(0, "dist/")
        self.output_entry.grid(row=1, column=1, sticky=tk.W, pady=5)
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        self.generate_btn = ttk.Button(
            button_frame,
            text="Generar Distribución",
            command=self.generate_packages,
            state=tk.DISABLED
        )
        self.generate_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        ttk.Button(
            button_frame,
            text="Cancelar",
            command=self.destroy
        ).pack(side=tk.RIGHT)
        
        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame, 
            mode='indeterminate'
        )
        self.progress.pack(fill=tk.X, pady=(20, 0))
        
        # Log
        self.log_text = tk.Text(main_frame, height=8, width=70)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
    def toggle_options(self):
        # Habilitar botón si al menos una opción está seleccionada
        any_selected = (
            self.win_var.get() or 
            self.portable_var.get() or 
            (hasattr(self, 'deb_var') and self.deb_var.get()) or 
            self.docker_var.get()
        )
        self.generate_btn.config(state=tk.NORMAL if any_selected else tk.DISABLED)
    
    def log_message(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.update_idletasks()
    
    def generate_packages(self):
        self.generate_btn.config(state=tk.DISABLED)
        self.progress.start()
        
        # Ejecutar en hilo separado
        thread = threading.Thread(target=self._generate_thread)
        thread.daemon = True
        thread.start()
    
    def _generate_thread(self):
        try:
            success_count = 0
            
            self.log_message("Iniciando generación de paquetes...")
            
            # Windows Installer
            if self.win_var.get():
                self.log_message("Generando instalador Windows...")
                if self.package_manager.create_windows_installer():
                    self.log_message("✅ Instalador Windows creado exitosamente")
                    success_count += 1
                else:
                    self.log_message("❌ Error creando instalador Windows")
            
            # Versión Portable
            if self.portable_var.get():
                self.log_message("Generando versión portable...")
                if self.package_manager.create_portable_version():
                    self.log_message("✅ Versión portable creada exitosamente")
                    success_count += 1
                else:
                    self.log_message("❌ Error creando versión portable")
            
            # Paquete Debian
            if hasattr(self, 'deb_var') and self.deb_var.get():
                self.log_message("Generando paquete Debian...")
                if self.package_manager.create_debian_package():
                    self.log_message("✅ Paquete Debian creado exitosamente")
                    success_count += 1
                else:
                    self.log_message("❌ Error creando paquete Debian")
            
            # Docker Image
            if self.docker_var.get():
                self.log_message("Generando imagen Docker...")
                if self.package_manager.create_docker_image():
                    self.log_message("✅ Imagen Docker creada exitosamente")
                    success_count += 1
                else:
                    self.log_message("❌ Error creando imagen Docker")
            
            # Resultado final
            self.log_message(f"\n🎉 Proceso completado: {success_count} paquete(s) generado(s)")
            
        except Exception as e:
            self.log_message(f"❌ Error durante el empaquetado: {str(e)}")
        finally:
            self.progress.stop()
            self.generate_btn.config(state=tk.NORMAL)