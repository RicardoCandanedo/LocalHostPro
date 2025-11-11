import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import logging
from pathlib import Path

class WindowsInstaller:
    def __init__(self):
        self.root = tk.Tk()
        self.setup_window()
        self.create_widgets()
        self.installation_path = os.path.join(os.path.expanduser("~"), "LocalHostPro")
        
    def setup_window(self):
        """Configura la ventana del instalador"""
        self.root.title("LocalHost Pro - Instalador")
        self.root.geometry("600x400")
        self.root.resizable(False, False)
        
        # Centrar en pantalla
        self.root.eval('tk::PlaceWindow . center')
        
    def create_widgets(self):
        """Crea la interfaz del instalador"""
        # Header
        header_frame = ttk.Frame(self.root)
        header_frame.pack(fill=tk.X, padx=20, pady=20)
        
        ttk.Label(
            header_frame, 
            text="🚀 LocalHost Pro", 
            font=("Arial", 16, "bold")
        ).pack(anchor="w")
        
        ttk.Label(
            header_frame,
            text="Servidor web personal con sistema de túneles propio",
            font=("Arial", 10)
        ).pack(anchor="w", pady=(5, 0))
        
        # Contenido principal
        content_frame = ttk.Frame(self.root)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Ruta de instalación
        path_frame = ttk.LabelFrame(content_frame, text="Ruta de Instalación")
        path_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.path_var = tk.StringVar(value=self.installation_path)
        path_entry = ttk.Entry(path_frame, textvariable=self.path_var, width=50)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 5), pady=10)
        
        ttk.Button(
            path_frame, 
            text="Examinar", 
            command=self.browse_path
        ).pack(side=tk.RIGHT, padx=(5, 10), pady=10)
        
        # Opciones
        options_frame = ttk.LabelFrame(content_frame, text="Opciones")
        options_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.create_desktop_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Crear acceso directo en el escritorio",
            variable=self.create_desktop_var
        ).pack(anchor="w", padx=10, pady=5)
        
        self.create_start_menu_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Crear entrada en el menú inicio",
            variable=self.create_start_menu_var
        ).pack(anchor="w", padx=10, pady=5)
        
        self.auto_start_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            options_frame,
            text="Iniciar automáticamente con Windows",
            variable=self.auto_start_var
        ).pack(anchor="w", padx=10, pady=5)
        
        # Progreso
        progress_frame = ttk.LabelFrame(content_frame, text="Progreso de Instalación")
        progress_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(fill=tk.X, padx=10, pady=10)
        
        self.status_label = ttk.Label(progress_frame, text="Listo para instalar")
        self.status_label.pack(padx=10, pady=(0, 10))
        
        # Botones
        button_frame = ttk.Frame(content_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(
            button_frame,
            text="Instalar",
            command=self.start_installation,
            style="Accent.TButton"
        ).pack(side=tk.RIGHT, padx=(10, 0))
        
        ttk.Button(
            button_frame,
            text="Cancelar",
            command=self.root.quit
        ).pack(side=tk.RIGHT)
        
        # Configurar estilo para botón destacado
        style = ttk.Style()
        style.configure("Accent.TButton", foreground="white", background="#0078d4")
        
    def browse_path(self):
        """Abre diálogo para seleccionar ruta de instalación"""
        from tkinter import filedialog
        path = filedialog.askdirectory(
            title="Seleccionar directorio de instalación",
            initialdir=self.installation_path
        )
        if path:
            self.path_var.set(path)
            
    def start_installation(self):
        """Inicia el proceso de instalación"""
        self.progress['value'] = 0
        self.status_label.config(text="Iniciando instalación...")
        
        # Ejecutar en hilo separado
        thread = threading.Thread(target=self.install_thread)
        thread.daemon = True
        thread.start()
        
    def install_thread(self):
        """Hilo de instalación"""
        try:
            install_path = self.path_var.get()
            
            # Paso 1: Crear directorios
            self.update_progress(10, "Creando estructura de directorios...")
            self.create_directory_structure(install_path)
            
            # Paso 2: Copiar archivos
            self.update_progress(30, "Copiando archivos de la aplicación...")
            self.copy_application_files(install_path)
            
            # Paso 3: Crear accesos directos
            self.update_progress(70, "Creando accesos directos...")
            self.create_shortcuts(install_path)
            
            # Paso 4: Configurar inicio automático
            if self.auto_start_var.get():
                self.update_progress(90, "Configurando inicio automático...")
                self.setup_autostart(install_path)
                
            # Finalizar
            self.update_progress(100, "Instalación completada exitosamente!")
            
            messagebox.showinfo(
                "Instalación Completada",
                f"LocalHost Pro se ha instalado exitosamente en:\n{install_path}\n\n"
                "Puedes iniciar la aplicación desde el menú inicio o escritorio."
            )
            
            # Opción para iniciar la aplicación
            if messagebox.askyesno("Iniciar Aplicación", "¿Deseas iniciar LocalHost Pro ahora?"):
                self.launch_application(install_path)
                
            self.root.quit()
            
        except Exception as e:
            logging.error(f"Error en instalación: {e}")
            self.status_label.config(text=f"Error: {str(e)}")
            messagebox.showerror("Error de Instalación", f"No se pudo completar la instalación:\n{str(e)}")
            
    def update_progress(self, value, message):
        """Actualiza la barra de progreso y mensaje"""
        self.root.after(0, lambda: self.progress.config(value=value))
        self.root.after(0, lambda: self.status_label.config(text=message))
        
    def create_directory_structure(self, install_path):
        """Crea la estructura de directorios"""
        directories = [
            install_path,
            os.path.join(install_path, "config"),
            os.path.join(install_path, "web_projects"),
            os.path.join(install_path, "logs"),
            os.path.join(install_path, "templates"),
            os.path.join(install_path, "backups")
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            
    def copy_application_files(self, install_path):
        """Copia los archivos de la aplicación"""
        # Archivos principales
        files_to_copy = [
            "main.py",
            "requirements.txt",
            "README.md"
        ]
        
        # Directorios a copiar
        directories_to_copy = [
            "src",
            "assets"
        ]
        
        for file in files_to_copy:
            if os.path.exists(file):
                shutil.copy2(file, os.path.join(install_path, file))
                
        for directory in directories_to_copy:
            if os.path.exists(directory):
                shutil.copytree(
                    directory, 
                    os.path.join(install_path, directory),
                    dirs_exist_ok=True
                )
                
    def create_shortcuts(self, install_path):
        """Crea accesos directos en Windows"""
        try:
            import winshell
            from win32com.client import Dispatch
            
            desktop = winshell.desktop()
            start_menu = winshell.programs()
            
            # Ruta al ejecutable
            exe_path = os.path.join(install_path, "main.py")
            
            # Crear acceso directo en escritorio
            if self.create_desktop_var.get():
                shortcut_path = os.path.join(desktop, "LocalHost Pro.lnk")
                shell = Dispatch('WScript.Shell')
                shortcut = shell.CreateShortCut(shortcut_path)
                shortcut.Targetpath = sys.executable
                shortcut.Arguments = f'"{exe_path}"'
                shortcut.WorkingDirectory = install_path
                shortcut.IconLocation = os.path.join(install_path, "assets", "icon.ico")
                shortcut.save()
                
            # Crear acceso directo en menú inicio
            if self.create_start_menu_var.get():
                start_menu_dir = os.path.join(start_menu, "LocalHost Pro")
                os.makedirs(start_menu_dir, exist_ok=True)
                
                shortcut_path = os.path.join(start_menu_dir, "LocalHost Pro.lnk")
                shell = Dispatch('WScript.Shell')
                shortcut = shell.CreateShortCut(shortcut_path)
                shortcut.Targetpath = sys.executable
                shortcut.Arguments = f'"{exe_path}"'
                shortcut.WorkingDirectory = install_path
                shortcut.IconLocation = os.path.join(install_path, "assets", "icon.ico")
                shortcut.save()
                
        except Exception as e:
            logging.warning(f"No se pudieron crear accesos directos: {e}")
            
    def setup_autostart(self, install_path):
        """Configura el inicio automático con Windows"""
        try:
            import winshell
            from win32com.client import Dispatch
            
            startup_folder = winshell.startup()
            shortcut_path = os.path.join(startup_folder, "LocalHost Pro.lnk")
            
            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(shortcut_path)
            shortcut.Targetpath = sys.executable
            shortcut.Arguments = f'"{os.path.join(install_path, "main.py")}" --minimized'
            shortcut.WorkingDirectory = install_path
            shortcut.IconLocation = os.path.join(install_path, "assets", "icon.ico")
            shortcut.save()
            
        except Exception as e:
            logging.warning(f"No se pudo configurar inicio automático: {e}")
            
    def launch_application(self, install_path):
        """Inicia la aplicación después de la instalación"""
        try:
            exe_path = os.path.join(install_path, "main.py")
            subprocess.Popen([sys.executable, exe_path], cwd=install_path)
        except Exception as e:
            logging.error(f"Error iniciando aplicación: {e}")
            
    def run(self):
        """Ejecuta el instalador"""
        self.root.mainloop()

def main():
    """Función principal del instalador"""
    try:
        installer = WindowsInstaller()
        installer.run()
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo iniciar el instalador:\n{str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()