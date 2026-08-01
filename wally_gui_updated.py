#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Wally GUI - Interfaz gráfica mejorada
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import queue
import time
from datetime import datetime
from language_manager import LanguageManager
import logging  

# Inicializa el logger para este módulo
logger = logging.getLogger(__name__)

class WallyGUI:
    def __init__(self, language_callback=None, listen_callback=None):
        """Inicializar la interfaz gráfica"""
        self.language_manager = LanguageManager()
        self.language_callback = language_callback
        self.listen_callback = listen_callback 

        self.message_queue = queue.Queue()
        
        self.robot_connected = False
        self.is_listening = False
        
        self.root = tk.Tk()
        self.root.title("Wally - Intelligent Writing Robot")
        self.root.geometry("900x700")
        self.root.configure(bg='#1a1a1a')
        
        self.setup_styles()
        self.create_widgets()
        self.process_messages()
    
    def setup_styles(self):
        """Configurar estilos de la interfaz"""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.colors = {
            'bg_dark': '#1a1a1a',
            'bg_panel': '#252525',
            'bg_input': '#2d2d2d',
            'accent': '#00d4ff',
            'accent_dark': '#0099cc',
            'success': '#00ff41',
            'warning': '#ffaa00',
            'danger': '#ff3333',
            'text_light': '#ffffff',
            'text_gray': '#aaaaaa',
            'text_dark': '#000000'
        }
        
        self.style.configure('Title.TLabel', 
                           background=self.colors['bg_dark'], 
                           foreground=self.colors['accent'],
                           font=('Segoe UI', 24, 'bold'))
        
        self.style.configure('Subtitle.TLabel',
                           background=self.colors['bg_dark'],
                           foreground=self.colors['text_gray'],
                           font=('Segoe UI', 10))
        
        self.style.configure('Status.TLabel',
                           background=self.colors['bg_panel'],
                           foreground=self.colors['text_light'],
                           font=('Segoe UI', 10))
        
        self.style.configure('Connected.TLabel',
                           background=self.colors['bg_panel'],
                           foreground=self.colors['success'],
                           font=('Segoe UI', 11, 'bold'))
        
        self.style.configure('Disconnected.TLabel',
                           background=self.colors['bg_panel'],
                           foreground=self.colors['danger'],
                           font=('Segoe UI', 11, 'bold'))
        
        self.style.configure('Listening.TLabel',
                           background=self.colors['bg_panel'],
                           foreground=self.colors['accent'],
                           font=('Segoe UI', 11, 'bold'))
    
        self.style.configure('Listen.TButton',
                           background=self.colors['accent'],
                           foreground=self.colors['text_dark'],
                           font=('Segoe UI', 14, 'bold'),
                           padding=15)
        
        self.style.map('Listen.TButton',
                     background=[('active', self.colors['accent_dark']),
                                ('disabled', '#666666')])

    def create_widgets(self):
        """Crear widgets de la interfaz"""
        main_frame = tk.Frame(self.root, bg=self.colors['bg_dark'])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Header Section
        header_frame = tk.Frame(main_frame, bg=self.colors['bg_dark'])
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Wally", style='Title.TLabel')
        title_label.pack(side=tk.LEFT)
        
        subtitle_label = ttk.Label(header_frame, 
                                   text="Intelligent Writing Robot", 
                                   style='Subtitle.TLabel')
        subtitle_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # Control Panel
        control_panel = tk.Frame(main_frame, bg=self.colors['bg_panel'], relief=tk.FLAT, bd=0)
        control_panel.pack(fill=tk.X, pady=(0, 15))
        
        control_inner = tk.Frame(control_panel, bg=self.colors['bg_panel'])
        control_inner.pack(fill=tk.X, padx=15, pady=12)
        
        # Language selector
        lang_frame = tk.Frame(control_inner, bg=self.colors['bg_panel'])
        lang_frame.pack(side=tk.LEFT, padx=(0, 30))
        
        ttk.Label(lang_frame, 
                 text="Language:", 
                 style='Status.TLabel').pack(side=tk.LEFT, padx=(0, 8))
        
        self.language_var = tk.StringVar(value=self.language_manager.get_language())
        self.language_combo = ttk.Combobox(lang_frame, 
                                          textvariable=self.language_var,
                                          state='readonly',
                                          width=15)
        
        languages = []
        for code in self.language_manager.get_supported_languages():
            name = self.language_manager.get_language_name(code)
            languages.append(f"{name} ({code.upper()})")
        
        self.language_combo['values'] = languages
        self.language_combo.pack(side=tk.LEFT)
        self.language_combo.bind('<<ComboboxSelected>>', self.on_language_change)
        
        # Robot Status
        robot_frame = tk.Frame(control_inner, bg=self.colors['bg_panel'])
        robot_frame.pack(side=tk.LEFT, padx=(0, 30))
        
        ttk.Label(robot_frame, 
                 text="Robot:", 
                 style='Status.TLabel').pack(side=tk.LEFT, padx=(0, 8))
        
        self.robot_status_label = ttk.Label(robot_frame, 
                                           text="Disconnected", 
                                           style='Disconnected.TLabel')
        self.robot_status_label.pack(side=tk.LEFT)
        
        # Listen Status
        listen_frame = tk.Frame(control_inner, bg=self.colors['bg_panel'])
        listen_frame.pack(side=tk.RIGHT)
        
        ttk.Label(listen_frame, 
                 text="Status:", 
                 style='Status.TLabel').pack(side=tk.LEFT, padx=(0, 8))
        
        self.listen_status_label = ttk.Label(listen_frame, 
                                           text="Ready", 
                                           style='Status.TLabel')
        self.listen_status_label.pack(side=tk.LEFT)
        
        # Conversation Area
        conv_label = tk.Label(main_frame,
                             text="Conversation",
                             bg=self.colors['bg_dark'],
                             fg=self.colors['text_light'],
                             font=('Segoe UI', 11, 'bold'))
        conv_label.pack(anchor=tk.W, pady=(0, 8))
        
        conversation_frame = tk.Frame(main_frame, bg=self.colors['bg_panel'], relief=tk.FLAT, bd=0)
        conversation_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        self.conversation_text = scrolledtext.ScrolledText(
            conversation_frame,
            wrap=tk.WORD,
            width=100,
            height=20,
            bg='#1f1f1f',
            fg=self.colors['text_light'],
            font=('Consolas', 10),
            state=tk.DISABLED,
            insertbackground=self.colors['accent'],
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=12
        )
        self.conversation_text.pack(fill=tk.BOTH, expand=True)
        
        self.setup_text_tags()
        
        # Button Frame
        button_frame = tk.Frame(main_frame, bg=self.colors['bg_dark'])
        button_frame.pack(fill=tk.X)

        self.listen_button = ttk.Button(button_frame,
                                       text="Talk to Wally",
                                       style='Listen.TButton',
                                       command=self.on_listen_button_click)
        self.listen_button.pack(expand=True, fill=tk.X, ipady=10)
        
        self.add_system_message("System initialized - Ready to talk")
    
    def on_listen_button_click(self):
        """Manejar el clic en el botón de escuchar"""
        if self.listen_callback:
            self.listen_button.config(state=tk.DISABLED)
            self.listen_callback()
    
    def set_button_state(self, enabled):
        """Cambiar estado del botón"""
        self.message_queue.put(('button_state', enabled))

    def setup_text_tags(self):
        """Configurar tags para formatear mensajes"""
        self.conversation_text.tag_configure('system', 
                                            foreground='#888888', 
                                            font=('Consolas', 9, 'italic'))
        self.conversation_text.tag_configure('user', 
                                            foreground=self.colors['accent'], 
                                            font=('Consolas', 10, 'bold'))
        self.conversation_text.tag_configure('wally', 
                                            foreground=self.colors['success'], 
                                            font=('Consolas', 10, 'bold'))
        self.conversation_text.tag_configure('action', 
                                            foreground=self.colors['warning'], 
                                            font=('Consolas', 10))
        self.conversation_text.tag_configure('error', 
                                            foreground=self.colors['danger'], 
                                            font=('Consolas', 10, 'bold'))
        self.conversation_text.tag_configure('timestamp', 
                                            foreground='#555555', 
                                            font=('Consolas', 8))
    
    def on_language_change(self, event=None):
        """Manejar cambio de idioma"""
        selection = self.language_combo.get()
        if selection:
            language_code = selection.split('(')[-1].replace(')', '').lower()
            
            if self.language_manager.set_language(language_code):
                self.update_interface_texts()
                
                if self.language_callback:
                    self.language_callback(language_code)
                
                lang_name = self.language_manager.get_language_name(language_code)
                self.add_system_message(f"Language changed to {lang_name}")
    
    def update_interface_texts(self):
        """Actualizar textos de la interfaz"""
        self.robot_status_label.configure(
            text="Connected" if self.robot_connected else "Disconnected"
        )
        
        self.listen_status_label.configure(
            text="Listening..." if self.is_listening else "Ready"
        )
    
    def get_timestamp(self):
        """Obtener timestamp"""
        return datetime.now().strftime("%H:%M:%S")
    
    def add_message_with_timestamp(self, message, tag):
        """Agregar mensaje con timestamp"""
        timestamp = self.get_timestamp()
        
        self.conversation_text.config(state=tk.NORMAL)
        self.conversation_text.insert(tk.END, f"[{timestamp}] ", 'timestamp')
        self.conversation_text.insert(tk.END, f"{message}\n", tag)
        self.conversation_text.config(state=tk.DISABLED)
        self.conversation_text.see(tk.END)
    
    def add_system_message(self, message):
        """Agregar mensaje del sistema"""
        self.message_queue.put(('system', message))
    
    def add_user_message(self, message):
        """Agregar mensaje del usuario"""
        self.message_queue.put(('user', f"You: {message}"))
    
    def add_wally_message(self, message):
        """Agregar mensaje de Wally"""
        self.message_queue.put(('wally', f"Wally: {message}"))
    
    def add_action_message(self, message):
        """Agregar mensaje de acción"""
        self.message_queue.put(('action', f"[ACTION] {message}"))
    
    def set_robot_status(self, connected):
        """Establecer estado del robot"""
        self.robot_connected = connected
        status_text = "Connected" if connected else "Disconnected"
        style = 'Connected.TLabel' if connected else 'Disconnected.TLabel'
        
        self.message_queue.put(('robot_status', (status_text, style)))
    
    def set_listening_status(self, listening):
        """Establecer estado de escucha"""
        self.is_listening = listening
        status_text = "Listening..." if listening else "Ready"
        style = 'Listening.TLabel' if listening else 'Status.TLabel'
        
        self.message_queue.put(('listen_status', (status_text, style)))
    
    def show_startup_complete(self):
        """Mostrar mensaje de inicio completo"""
        self.message_queue.put(('system', "System ready - Click 'Talk to Wally' to begin"))
    

    def process_messages(self):
        """Procesar mensajes de la cola"""
        try:
            while True:
                try:
                    message_type, data = self.message_queue.get_nowait()
                except queue.Empty:
                    break
                
                if message_type == 'robot_status':
                    status_text, style = data
                    self.robot_status_label.configure(text=status_text, style=style)

                elif message_type == 'listen_status':
                    status_text, style = data
                    self.listen_status_label.configure(text=status_text, style=style)
                
                elif message_type == 'button_state':
                    enabled = data
                    state = tk.NORMAL if enabled else tk.DISABLED
                    if hasattr(self, 'listen_button'):
                        self.listen_button.config(state=state)
                
                else:
                    self.add_message_with_timestamp(data, message_type)
                    
        except Exception as e:
            logger.error(f"Error in GUI message queue: {e}", exc_info=True)
        
        self.root.after(100, self.process_messages)
    
    def run(self):
        """Ejecutar la interfaz gráfica"""
        self.root.mainloop()
    
    def close(self):
        """Cerrar la interfaz"""
        self.root.quit()

class WallyGUIIntegrator:
    def __init__(self):
        """Integrador para manejar la GUI"""
        self.gui = None
        self.gui_thread = None
        self.language_callback = None
        self.listen_callback = None 
    
    def set_language_callback(self, callback):
        """Establecer callback para cambios de idioma"""
        self.language_callback = callback
    
    def set_listen_callback(self, callback):
        """Establecer callback para el botón de escuchar"""
        self.listen_callback = callback
    
    def start_gui(self):
        """Iniciar GUI en thread separado"""
        def run_gui():
            self.gui = WallyGUI(
                language_callback=self.language_callback,
                listen_callback=self.listen_callback
            )
            self.gui.run()
        
        self.gui_thread = threading.Thread(target=run_gui, daemon=True)
        self.gui_thread.start()
        
        max_wait = 50
        wait_count = 0
        while self.gui is None and wait_count < max_wait:
            time.sleep(0.1)
            wait_count += 1
        
        return self.gui
    
    def stop_gui(self):
        """Detener la GUI"""
        if self.gui:
            self.gui.close()