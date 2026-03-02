import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
import webbrowser
import os
import re
from pathlib import Path
from PIL import Image, ImageTk
from html.parser import HTMLParser

class ElementoArrastrable:
    """Representa un elemento que se puede arrastrar y editar"""
    def __init__(self, canvas, tipo, x, y, width, height, label="Campo", valor="Texto",
                 font_size=20, label_font_size=12, bg_color="white", text_color="black",
                 border_color="black", editor=None, ruta_logo=None, es_variable=False,
                 nombre_variable="", ruta_logo_absoluta=None):
        self.canvas = canvas
        self.editor = editor
        self.tipo = tipo
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.label = label
        self.valor = valor
        self.font_size = font_size
        self.label_font_size = label_font_size  # NUEVO: Tamaño de fuente del label
        self.bg_color = bg_color
        self.text_color = text_color
        self.border_color = border_color
        self.ruta_logo = ruta_logo  # Ruta que se usa en el HTML exportado
        self.ruta_logo_absoluta = ruta_logo_absoluta  # Ruta absoluta para visualizar en el editor
        self.es_variable = es_variable
        self.nombre_variable = nombre_variable
        self.photo_image = None

        self.drag_data = {"x": 0, "y": 0, "dragging": False}
        self.selected = False
        self.items = []
        self.resize_handles = []
        self.resizing = False
        self.resize_handle = None

        self.element_id = f"element_{id(self)}"

        self.draw()

    def draw(self):
        """Dibuja el elemento en el canvas"""
        for item in self.items:
            self.canvas.delete(item)
        self.items = []

        # Limpiar handles antiguos
        for handle in self.resize_handles:
            self.canvas.delete(handle)
        self.resize_handles = []

        # Determinar qué mostrar
        display_valor = self.valor
        if self.es_variable and self.nombre_variable:
            display_valor = f"{{{{{self.nombre_variable}}}}}"  # Muestra {{variable}}

        if self.tipo == 'campo':
            # CAMBIO: Ya NO cambia color si es variable (todos blancos)
            rect = self.canvas.create_rectangle(
                self.x, self.y, self.x + self.width, self.y + self.height,
                fill=self.bg_color, outline=self.border_color, width=2,
                tags=(self.element_id, "draggable")
            )
            self.items.append(rect)

            # Label con tamaño de fuente independiente
            label_text = self.canvas.create_text(
                self.x + 10, self.y + 10,
                text=self.label, anchor='nw',
                fill=self.text_color, font=('Arial', self.label_font_size, 'bold'),
                tags=(self.element_id, "draggable")
            )
            self.items.append(label_text)

            valor_text = self.canvas.create_text(
                self.x + self.width/2, self.y + self.height/2 + 10,
                text=display_valor, anchor='center',
                fill=self.text_color, font=('Arial', self.font_size, 'bold'),
                tags=(self.element_id, "draggable")
            )
            self.items.append(valor_text)

        elif self.tipo == 'titulo':
            texto = self.canvas.create_text(
                self.x, self.y,
                text=display_valor, anchor='nw',
                fill=self.text_color, font=('Arial', self.font_size, 'bold'),
                tags=(self.element_id, "draggable")
            )
            self.items.append(texto)

        elif self.tipo == 'logo':
            # Usar ruta absoluta para visualizar, o ruta relativa si no existe
            ruta_para_cargar = self.ruta_logo_absoluta if self.ruta_logo_absoluta else self.ruta_logo

            if ruta_para_cargar and os.path.exists(ruta_para_cargar):
                try:
                    # Cargar imagen desde disco
                    image = Image.open(ruta_para_cargar)
                    image = image.resize((int(self.width), int(self.height)), Image.Resampling.LANCZOS)
                    self.photo_image = ImageTk.PhotoImage(image)

                    img_item = self.canvas.create_image(
                        self.x, self.y,
                        image=self.photo_image, anchor='nw',
                        tags=(self.element_id, "draggable")
                    )
                    self.items.append(img_item)
                except Exception as e:
                    print(f"Error al cargar imagen desde {ruta_para_cargar}: {e}")
                    self._draw_logo_placeholder()
            else:
                self._draw_logo_placeholder()

        elif self.tipo == 'cuadro':
            rect = self.canvas.create_rectangle(
                self.x, self.y, self.x + self.width, self.y + self.height,
                fill='', outline=self.border_color, width=3,
                tags=(self.element_id, "draggable")
            )
            self.items.append(rect)

        if self.selected:
            self.highlight()

    def _draw_logo_placeholder(self):
        """Dibuja un placeholder cuando no hay imagen"""
        rect = self.canvas.create_rectangle(
            self.x, self.y, self.x + self.width, self.y + self.height,
            fill=self.bg_color, outline=self.border_color, width=2,
            tags=(self.element_id, "draggable")
        )
        self.items.append(rect)

        texto = self.canvas.create_text(
            self.x + self.width/2, self.y + self.height/2,
            text=self.label, anchor='center',
            fill=self.text_color, font=('Arial', int(self.height * 0.3), 'bold'),
            tags=(self.element_id, "draggable")
        )
        self.items.append(texto)

    def highlight(self):
        """Resalta el elemento cuando está seleccionado"""
        if self.items:
            # Borde de selección
            handle = self.canvas.create_rectangle(
                self.x - 5, self.y - 5,
                self.x + self.width + 5, self.y + self.height + 5,
                outline='#FF0000', width=3, dash=(5, 5),
                tags=("selection", self.element_id)
            )
            self.items.append(handle)

            # NUEVO: Handles de redimensionamiento
            self.draw_resize_handles()

    def draw_resize_handles(self):
        """Dibuja los handles de redimensionamiento"""
        handle_size = 8
        positions = [
            ('nw', self.x, self.y),
            ('n', self.x + self.width/2, self.y),
            ('ne', self.x + self.width, self.y),
            ('e', self.x + self.width, self.y + self.height/2),
            ('se', self.x + self.width, self.y + self.height),
            ('s', self.x + self.width/2, self.y + self.height),
            ('sw', self.x, self.y + self.height),
            ('w', self.x, self.y + self.height/2),
        ]

        for direction, hx, hy in positions:
            handle = self.canvas.create_rectangle(
                hx - handle_size/2, hy - handle_size/2,
                hx + handle_size/2, hy + handle_size/2,
                fill='#FF0000', outline='white', width=1,
                tags=("resize_handle", f"resize_{direction}", self.element_id)
            )
            self.resize_handles.append(handle)

    def is_clicked(self, x, y):
        """Verifica si el click está dentro del elemento"""
        return (self.x <= x <= self.x + self.width and
                self.y <= y <= self.y + self.height)

    def get_resize_handle_at(self, x, y):
        """Verifica si el click está sobre un handle de redimensionamiento"""
        if not self.selected:
            return None

        handle_size = 8
        positions = {
            'nw': (self.x, self.y),
            'n': (self.x + self.width/2, self.y),
            'ne': (self.x + self.width, self.y),
            'e': (self.x + self.width, self.y + self.height/2),
            'se': (self.x + self.width, self.y + self.height),
            's': (self.x + self.width/2, self.y + self.height),
            'sw': (self.x, self.y + self.height),
            'w': (self.x, self.y + self.height/2),
        }

        for direction, (hx, hy) in positions.items():
            if (hx - handle_size/2 <= x <= hx + handle_size/2 and
                hy - handle_size/2 <= y <= hy + handle_size/2):
                return direction
        return None

    def move(self, dx, dy):
        """Mueve el elemento"""
        self.x += dx
        self.y += dy

        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        self.x = max(0, min(self.x, canvas_width - self.width))
        self.y = max(0, min(self.y, canvas_height - self.height))

        self.draw()

    def resize(self, direction, dx, dy):
        """Redimensiona el elemento según la dirección del handle"""
        min_size = 30

        if 'n' in direction:
            new_y = self.y + dy
            new_height = self.height - dy
            if new_height >= min_size:
                self.y = new_y
                self.height = new_height

        if 's' in direction:
            new_height = self.height + dy
            if new_height >= min_size:
                self.height = new_height

        if 'w' in direction:
            new_x = self.x + dx
            new_width = self.width - dx
            if new_width >= min_size:
                self.x = new_x
                self.width = new_width

        if 'e' in direction:
            new_width = self.width + dx
            if new_width >= min_size:
                self.width = new_width

        self.draw()

    def update_properties(self, **kwargs):
        """Actualiza propiedades del elemento"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.draw()

    def to_dict(self):
        """Convierte el elemento a diccionario para exportar"""
        return {
            'tipo': self.tipo,
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height,
            'label': self.label,
            'valor': self.valor,
            'font_size': self.font_size,
            'label_font_size': self.label_font_size,
            'bg_color': self.bg_color,
            'text_color': self.text_color,
            'border_color': self.border_color,
            'ruta_logo': self.ruta_logo,
            'es_variable': self.es_variable,
            'nombre_variable': self.nombre_variable
        }

    def clone(self):
        """Crea una copia del elemento"""
        return ElementoArrastrable(
            self.canvas, self.tipo, self.x + 20, self.y + 20,
            self.width, self.height, self.label, self.valor,
            self.font_size, self.label_font_size, self.bg_color,
            self.text_color, self.border_color, self.editor,
            self.ruta_logo, self.es_variable, self.nombre_variable,
            self.ruta_logo_absoluta
        )


class HTMLTemplateParser(HTMLParser):
    """Parser para extraer elementos de un HTML con Jinja2"""
    def __init__(self):
        super().__init__()
        self.elementos = []
        self.current_elemento = None
        self.in_body = False
        self.in_label = False
        self.in_valor = False
        self.current_label_text = ""
        self.current_valor_text = ""

    def handle_starttag(self, tag, attrs):
        if tag == 'body':
            self.in_body = True
            return

        if not self.in_body:
            return

        attrs_dict = dict(attrs)

        if tag == 'img':
            # Logo detectado
            src = attrs_dict.get('src', '')
            alt = attrs_dict.get('alt', 'Logo')
            style = self.parse_style(attrs_dict.get('style', ''))

            self.elementos.append({
                'tipo': 'logo',
                'label': alt,
                'ruta_logo': src,
                'style': style
            })

        elif tag == 'div':
            class_name = attrs_dict.get('class', '')

            if 'elemento' in class_name:
                # Nuevo elemento encontrado
                style = self.parse_style(attrs_dict.get('style', ''))
                self.current_elemento = {
                    'tipo': 'campo',
                    'style': style,
                    'label': '',
                    'valor': '',
                    'es_variable': False,
                    'nombre_variable': ''
                }
            elif 'label' in class_name and self.current_elemento:
                self.in_label = True
                self.current_label_text = ""
            elif 'valor' in class_name and self.current_elemento:
                self.in_valor = True
                self.current_valor_text = ""

    def handle_data(self, data):
        if not self.in_body:
            return

        texto = data.strip()
        if not texto:
            return

        if self.in_label:
            self.current_label_text += texto
        elif self.in_valor:
            self.current_valor_text += texto

    def handle_endtag(self, tag):
        if tag == 'body':
            self.in_body = False

        if tag == 'div':
            if self.in_label:
                # Fin del label
                if self.current_elemento:
                    self.current_elemento['label'] = self.current_label_text
                self.in_label = False
                self.current_label_text = ""

            elif self.in_valor:
                # Fin del valor
                if self.current_elemento:
                    valor_texto = self.current_valor_text

                    # Detectar si es variable Jinja2
                    match = re.search(r'\{\{\s*(\w+)\s*\}\}', valor_texto)
                    if match:
                        self.current_elemento['es_variable'] = True
                        self.current_elemento['nombre_variable'] = match.group(1)
                        self.current_elemento['valor'] = ""
                    else:
                        self.current_elemento['valor'] = valor_texto

                self.in_valor = False
                self.current_valor_text = ""

            elif self.current_elemento and not self.in_label and not self.in_valor:
                # Fin del elemento completo
                self.elementos.append(self.current_elemento)
                self.current_elemento = None

    def parse_style(self, style_str):
        """Parsea el atributo style CSS"""
        style = {}
        for item in style_str.split(';'):
            if ':' in item:
                key, value = item.split(':', 1)
                style[key.strip()] = value.strip()
        return style


class EditorWYSIWYG:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🎨 EDITOR VISUAL DE ETIQUETAS")
        self.root.geometry("1800x1000")

        self.colors = {
            'primary': '#003087',
            'secondary': '#E2001A',
            'accent': '#4A90E2',
            'success': '#2D7D3E',
            'bg': '#f8f9fa',
        }

        self.elementos = []
        self.elemento_seleccionado = None
        self.dragging_element = None
        self.resizing_element = None
        self.resize_direction = None
        self.drag_data = {"x": 0, "y": 0}
        self.history = []  # Para deshacer
        self.history_index = -1

        self.canvas_width = 1122
        self.canvas_height = 794

        self.prop_vars = {}

        self.setup_ui()
        self.setup_keyboard_shortcuts()
        self.crear_plantilla_inicial()

    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg=self.colors['bg'])
        main_frame.pack(fill='both', expand=True)

        # Barra superior
        toolbar = tk.Frame(main_frame, bg=self.colors['primary'], height=90)
        toolbar.pack(fill='x', padx=10, pady=10)

        tk.Label(toolbar, text="🎨 EDITOR VISUAL - Sistema de Etiquetas con Jinja2",
                font=('Segoe UI', 16, 'bold'), fg='white',
                bg=self.colors['primary']).pack(side='top', padx=20, pady=(10,5))

        tk.Label(toolbar, text="💡 Los campos marcados como VARIABLES se rellenarán con datos dinámicos",
                font=('Arial', 10, 'italic'), fg='#FFD700',
                bg=self.colors['primary']).pack(side='top', padx=20)

        btn_frame = tk.Frame(toolbar, bg=self.colors['primary'])
        btn_frame.pack(side='bottom', padx=20, pady=10)

        tk.Button(btn_frame, text="📂 Importar HTML", command=self.import_html,
                 bg='#8B5CF6', fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        tk.Button(btn_frame, text="➕ Añadir Campo", command=self.add_campo,
                 bg=self.colors['accent'], fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        tk.Button(btn_frame, text="🖼️ Añadir Logo", command=self.add_logo,
                 bg=self.colors['success'], fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        tk.Button(btn_frame, text="📋 Duplicar", command=self.duplicate_elemento,
                 bg='#F59E0B', fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        tk.Button(btn_frame, text="🗑️ Eliminar", command=self.delete_elemento,
                 bg=self.colors['secondary'], fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        tk.Button(btn_frame, text="📄 Exportar HTML", command=self.export_html,
                 bg='#059669', fg='white', font=('Arial', 9, 'bold'),
                 padx=10, pady=5, cursor='hand2').pack(side='left', padx=5)

        content = tk.Frame(main_frame, bg=self.colors['bg'])
        content.pack(fill='both', expand=True, padx=10, pady=10)

        # Panel izquierdo - Propiedades
        left_panel = tk.Frame(content, bg='white', width=320, relief='raised', bd=2)
        left_panel.pack(side='left', fill='y', padx=(0, 10))
        left_panel.pack_propagate(False)

        tk.Label(left_panel, text="⚙️ PROPIEDADES",
                font=('Segoe UI', 12, 'bold'), bg=self.colors['primary'],
                fg='white', pady=10).pack(fill='x')

        props_canvas = tk.Canvas(left_panel, bg='white', highlightthickness=0)
        props_scrollbar = ttk.Scrollbar(left_panel, orient="vertical", command=props_canvas.yview)
        self.props_frame = tk.Frame(props_canvas, bg='white')

        self.props_frame.bind(
            "<Configure>",
            lambda e: props_canvas.configure(scrollregion=props_canvas.bbox("all"))
        )

        props_canvas.create_window((0, 0), window=self.props_frame, anchor="nw")
        props_canvas.configure(yscrollcommand=props_scrollbar.set)

        props_canvas.pack(side="left", fill="both", expand=True)
        props_scrollbar.pack(side="right", fill="y")

        self.create_properties_panel()

        # Panel central - Canvas
        canvas_frame = tk.Frame(content, bg='#e0e0e0', relief='sunken', bd=2)
        canvas_frame.pack(side='left', fill='both', expand=True)

        tip_text = "💡 Arrastra elementos • Redimensiona desde las esquinas • Delete para eliminar • Ctrl+D para duplicar"
        tk.Label(canvas_frame, text=tip_text,
                font=('Arial', 9, 'italic'), bg='#fffacd', fg='#856404',
                pady=5).grid(row=0, column=0, columnspan=2, sticky='ew')

        h_scroll = ttk.Scrollbar(canvas_frame, orient='horizontal')
        v_scroll = ttk.Scrollbar(canvas_frame, orient='vertical')

        self.canvas = tk.Canvas(canvas_frame, bg='white',
                               width=self.canvas_width, height=self.canvas_height,
                               scrollregion=(0, 0, self.canvas_width, self.canvas_height),
                               xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        h_scroll.config(command=self.canvas.xview)
        v_scroll.config(command=self.canvas.yview)

        self.canvas.grid(row=1, column=0, sticky='nsew')
        v_scroll.grid(row=1, column=1, sticky='ns')
        h_scroll.grid(row=2, column=0, sticky='ew')

        canvas_frame.grid_rowconfigure(1, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)

        self.canvas.bind("<ButtonPress-1>", self.on_canvas_press)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)

        # Panel derecho - Lista de elementos
        right_panel = tk.Frame(content, bg='white', width=250, relief='raised', bd=2)
        right_panel.pack(side='left', fill='y', padx=(10, 0))
        right_panel.pack_propagate(False)

        tk.Label(right_panel, text="📋 ELEMENTOS",
                font=('Segoe UI', 12, 'bold'), bg=self.colors['primary'],
                fg='white', pady=10).pack(fill='x')

        self.elementos_list = tk.Listbox(right_panel, font=('Arial', 10))
        self.elementos_list.pack(fill='both', expand=True, padx=10, pady=10)
        self.elementos_list.bind('<<ListboxSelect>>', self.on_elemento_select)

    def setup_keyboard_shortcuts(self):
        """Configura atajos de teclado"""
        self.root.bind('<Delete>', lambda e: self.delete_elemento())
        self.root.bind('<Control-d>', lambda e: self.duplicate_elemento())
        self.root.bind('<Control-z>', lambda e: self.undo())

        # Mover con flechas (fino)
        self.root.bind('<Left>', lambda e: self.move_selected(-1, 0))
        self.root.bind('<Right>', lambda e: self.move_selected(1, 0))
        self.root.bind('<Up>', lambda e: self.move_selected(0, -1))
        self.root.bind('<Down>', lambda e: self.move_selected(0, 1))

    def move_selected(self, dx, dy):
        """Mueve el elemento seleccionado con las flechas"""
        if self.elemento_seleccionado:
            self.elemento_seleccionado.move(dx, dy)
            self.update_properties_values()

    def on_canvas_press(self, event):
        """Maneja el click inicial en el canvas"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)

        clicked_element = None
        for elemento in reversed(self.elementos):
            # Verificar si clickó un handle de resize
            if elemento.selected:
                handle = elemento.get_resize_handle_at(x, y)
                if handle:
                    self.resizing_element = elemento
                    self.resize_direction = handle
                    self.drag_data = {"x": x, "y": y}
                    return

            # Verificar si clickó el elemento
            if elemento.is_clicked(x, y):
                clicked_element = elemento
                break

        if clicked_element:
            self.select_elemento(clicked_element)
            self.dragging_element = clicked_element
            self.drag_data = {"x": x, "y": y}
        else:
            if self.elemento_seleccionado:
                self.elemento_seleccionado.selected = False
                self.elemento_seleccionado.draw()
                self.elemento_seleccionado = None
                self.create_properties_panel()

    def on_canvas_drag(self, event):
        """Maneja el arrastre"""
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)

        dx = x - self.drag_data["x"]
        dy = y - self.drag_data["y"]

        if self.resizing_element:
            # Redimensionar
            self.resizing_element.resize(self.resize_direction, dx, dy)
            self.drag_data = {"x": x, "y": y}
            self.update_properties_values()
        elif self.dragging_element:
            # Mover
            self.dragging_element.move(dx, dy)
            self.drag_data = {"x": x, "y": y}
            self.update_properties_values()

    def on_canvas_release(self, event):
        """Maneja el final del arrastre"""
        self.dragging_element = None
        self.resizing_element = None
        self.resize_direction = None

    def create_properties_panel(self):
        """Crea el panel de propiedades"""
        for widget in self.props_frame.winfo_children():
            widget.destroy()

        self.prop_vars = {}

        if not self.elemento_seleccionado:
            tk.Label(self.props_frame, text="👆 Haz clic en un elemento\npara editar sus propiedades",
                    font=('Arial', 11), fg='gray', bg='white',
                    justify='center').pack(expand=True, pady=50)
            return

        el = self.elemento_seleccionado

        # Checkbox para marcar como variable
        var_frame = tk.Frame(self.props_frame, bg='#E3F2FD', relief='ridge', bd=2)
        var_frame.pack(fill='x', pady=10, padx=10)

        self.prop_vars['es_variable'] = tk.BooleanVar(value=el.es_variable)
        tk.Checkbutton(var_frame, text="🔧 Campo VARIABLE (Jinja2)",
                      variable=self.prop_vars['es_variable'],
                      bg='#E3F2FD', font=('Arial', 10, 'bold'),
                      command=self.toggle_variable_mode).pack(anchor='w', padx=5, pady=5)

        tk.Label(var_frame, text="(Se rellenará automáticamente con datos)",
                font=('Arial', 8, 'italic'), bg='#E3F2FD', fg='gray').pack(anchor='w', padx=20)

        # Nombre de variable (solo si es variable)
        if el.es_variable:
            tk.Label(self.props_frame, text="🏷️ Nombre de Variable:", font=('Arial', 9, 'bold'),
                    bg='white', anchor='w').pack(fill='x', pady=(10,0), padx=10)
            self.prop_vars['nombre_variable'] = tk.StringVar(value=el.nombre_variable)
            entry = tk.Entry(self.props_frame, textvariable=self.prop_vars['nombre_variable'],
                    font=('Arial', 9))
            entry.pack(fill='x', pady=(0,5), padx=10)
            self.prop_vars['nombre_variable'].trace_add('write', lambda *a: self.update_from_properties())

            # Sugerencias de variables comunes
            sugerencias = "💡 Variables comunes: variedad, bultos, peso_neto, tipo_palet, plataforma, dia, producto"
            tk.Label(self.props_frame, text=sugerencias,
                    font=('Arial', 8, 'italic'), bg='white', fg='gray',
                    wraplength=280, justify='left').pack(anchor='w', padx=10, pady=(0,10))

        # Label (nombre del campo)
        tk.Label(self.props_frame, text="📝 Etiqueta (nombre del campo):", font=('Arial', 9, 'bold'),
                bg='white', anchor='w').pack(fill='x', pady=(5,0), padx=10)
        self.prop_vars['label'] = tk.StringVar(value=el.label)
        tk.Entry(self.props_frame, textvariable=self.prop_vars['label'],
                font=('Arial', 9)).pack(fill='x', pady=(0,10), padx=10)
        self.prop_vars['label'].trace_add('write', lambda *a: self.update_from_properties())

        # Valor (solo editable si NO es variable)
        if not el.es_variable:
            tk.Label(self.props_frame, text="💬 Valor (texto fijo):", font=('Arial', 9, 'bold'),
                    bg='white', anchor='w').pack(fill='x', padx=10)
            self.prop_vars['valor'] = tk.StringVar(value=el.valor)
            tk.Entry(self.props_frame, textvariable=self.prop_vars['valor'],
                    font=('Arial', 9)).pack(fill='x', pady=(0,10), padx=10)
            self.prop_vars['valor'].trace_add('write', lambda *a: self.update_from_properties())
        else:
            tk.Label(self.props_frame, text=f"💬 Valor: {{{{{el.nombre_variable}}}}}",
                    font=('Arial', 9), bg='#FFF9C4', fg='#F57C00',
                    relief='ridge', bd=1).pack(fill='x', padx=10, pady=5)

        # Botón para cargar logo
        if el.tipo == 'logo':
            tk.Button(self.props_frame, text="📁 Seleccionar Imagen Logo",
                     command=self.seleccionar_logo,
                     bg=self.colors['success'], fg='white', font=('Arial', 9, 'bold'),
                     cursor='hand2').pack(fill='x', pady=5, padx=10)

            if el.ruta_logo:
                tk.Label(self.props_frame, text=f"✅ Logo: {Path(el.ruta_logo).name}",
                        font=('Arial', 8), fg='green', bg='white',
                        wraplength=280).pack(padx=10, anchor='w')

        # Posición
        tk.Label(self.props_frame, text="📍 Posición:",
                font=('Arial', 9, 'bold'), bg='white', anchor='w').pack(fill='x', padx=10)

        pos_frame = tk.Frame(self.props_frame, bg='white')
        pos_frame.pack(fill='x', pady=(0,10), padx=10)

        tk.Label(pos_frame, text="X:", bg='white', width=3).pack(side='left')
        self.prop_vars['x'] = tk.IntVar(value=int(el.x))
        tk.Spinbox(pos_frame, from_=0, to=self.canvas_width, textvariable=self.prop_vars['x'],
                  width=6, command=self.update_from_properties).pack(side='left', padx=5)

        tk.Label(pos_frame, text="Y:", bg='white', width=3).pack(side='left', padx=(10,0))
        self.prop_vars['y'] = tk.IntVar(value=int(el.y))
        tk.Spinbox(pos_frame, from_=0, to=self.canvas_height, textvariable=self.prop_vars['y'],
                  width=6, command=self.update_from_properties).pack(side='left', padx=5)

        # Tamaño
        tk.Label(self.props_frame, text="📏 Tamaño:", font=('Arial', 9, 'bold'),
                bg='white', anchor='w').pack(fill='x', padx=10)

        size_frame = tk.Frame(self.props_frame, bg='white')
        size_frame.pack(fill='x', pady=(0,10), padx=10)

        tk.Label(size_frame, text="W:", bg='white', width=3).pack(side='left')
        self.prop_vars['width'] = tk.IntVar(value=int(el.width))
        tk.Spinbox(size_frame, from_=50, to=self.canvas_width, textvariable=self.prop_vars['width'],
                  width=6, command=self.update_from_properties).pack(side='left', padx=5)

        tk.Label(size_frame, text="H:", bg='white', width=3).pack(side='left', padx=(10,0))
        self.prop_vars['height'] = tk.IntVar(value=int(el.height))
        tk.Spinbox(size_frame, from_=30, to=self.canvas_height, textvariable=self.prop_vars['height'],
                  width=6, command=self.update_from_properties).pack(side='left', padx=5)

        # Fuentes
        if el.tipo != 'logo' or not el.ruta_logo:
            # Tamaño fuente del VALOR
            tk.Label(self.props_frame, text="🔤 Tamaño Fuente (Valor):", font=('Arial', 9, 'bold'),
                    bg='white', anchor='w').pack(fill='x', padx=10)
            self.prop_vars['font_size'] = tk.IntVar(value=el.font_size)
            tk.Spinbox(self.props_frame, from_=8, to=72, textvariable=self.prop_vars['font_size'],
                      command=self.update_from_properties).pack(fill='x', pady=(0,5), padx=10)

            # Tamaño fuente del LABEL (solo para campos)
            if el.tipo == 'campo':
                tk.Label(self.props_frame, text="🔤 Tamaño Fuente (Etiqueta):", font=('Arial', 9, 'bold'),
                        bg='white', anchor='w').pack(fill='x', padx=10)
                self.prop_vars['label_font_size'] = tk.IntVar(value=el.label_font_size)
                tk.Spinbox(self.props_frame, from_=6, to=32, textvariable=self.prop_vars['label_font_size'],
                          command=self.update_from_properties).pack(fill='x', pady=(0,10), padx=10)

        # Colores
        tk.Label(self.props_frame, text="🎨 Colores:", font=('Arial', 9, 'bold'),
                bg='white', anchor='w').pack(fill='x', padx=10)

        tk.Button(self.props_frame, text="Color de Fondo",
                 command=lambda: self.choose_color('bg_color'),
                 bg=el.bg_color, fg=self._contrast_color(el.bg_color),
                 cursor='hand2').pack(fill='x', pady=2, padx=10)

        tk.Button(self.props_frame, text="Color de Texto",
                 command=lambda: self.choose_color('text_color'),
                 bg=el.text_color, fg=self._contrast_color(el.text_color),
                 cursor='hand2').pack(fill='x', pady=2, padx=10)

        tk.Button(self.props_frame, text="Color de Borde",
                 command=lambda: self.choose_color('border_color'),
                 bg=el.border_color, fg=self._contrast_color(el.border_color),
                 cursor='hand2').pack(fill='x', pady=2, padx=10)

    def _contrast_color(self, hex_color):
        """Determina si usar texto blanco o negro según el fondo"""
        try:
            hex_color = hex_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            luminance = (0.299 * r + 0.587 * g + 0.114 * b)
            return 'white' if luminance < 128 else 'black'
        except:
            return 'black'

    def toggle_variable_mode(self):
        """Cambia el modo variable del elemento"""
        if self.elemento_seleccionado:
            es_var = self.prop_vars['es_variable'].get()
            self.elemento_seleccionado.es_variable = es_var

            # Si se activa como variable, sugerir nombre
            if es_var and not self.elemento_seleccionado.nombre_variable:
                sugerencia = self.elemento_seleccionado.label.lower()
                sugerencia = sugerencia.replace(' ', '_')
                sugerencia = re.sub(r'[^a-z0-9_]', '', sugerencia)
                self.elemento_seleccionado.nombre_variable = sugerencia

            self.elemento_seleccionado.draw()
            self.create_properties_panel()

    def seleccionar_logo(self):
        """Selecciona un logo y permite especificar la ruta para el HTML"""
        filename = filedialog.askopenfilename(
            title="Seleccionar imagen logo",
            filetypes=[("Imágenes", "*.jpg *.jpeg *.png"), ("Todos", "*.*")]
        )

        if filename and self.elemento_seleccionado:
            try:
                logo_path = Path(filename)
                nombre_archivo = logo_path.name

                # Sugerir ruta según el nombre del logo
                # IMPORTANTE: Usar barras normales / para HTML
                # Ruta genérica basada en el nombre del archivo
                ruta_sugerida = f"../../logos/{nombre_archivo}"

                # Diálogo para confirmar/editar la ruta
                ventana_ruta = tk.Toplevel(self.root)
                ventana_ruta.title("Configurar Ruta del Logo")
                ventana_ruta.geometry("600x280")
                ventana_ruta.transient(self.root)
                ventana_ruta.grab_set()

                # Título
                tk.Label(ventana_ruta, text="📝 Configurar Ruta del Logo en HTML",
                        font=('Arial', 12, 'bold'), fg=self.colors['primary']).pack(pady=10)

                # Explicación
                explicacion = (
                    "Esta ruta se escribirá DENTRO del código HTML exportado.\n"
                    "Debe ser la ruta donde estará el logo cuando uses el HTML."
                )
                tk.Label(ventana_ruta, text=explicacion,
                        font=('Arial', 9), fg='#666', justify='left').pack(pady=5, padx=20)

                # Archivo seleccionado
                tk.Label(ventana_ruta, text=f"✅ Archivo seleccionado: {nombre_archivo}",
                        font=('Arial', 9, 'bold'), fg='green').pack(pady=5)

                # Separador
                ttk.Separator(ventana_ruta, orient='horizontal').pack(fill='x', padx=20, pady=10)

                # Entrada de ruta
                tk.Label(ventana_ruta, text="Ruta que irá en el código HTML:",
                        font=('Arial', 9, 'bold')).pack(pady=5)

                entry_ruta = tk.Entry(ventana_ruta, font=('Courier', 10), width=55)
                entry_ruta.insert(0, ruta_sugerida)
                entry_ruta.pack(pady=5, padx=20)

                # Ejemplo
                ejemplo = "Ejemplo: ../../logos/logo_cliente.jpg (relativa desde etiquetas/templates/)"
                tk.Label(ventana_ruta, text=ejemplo,
                        font=('Arial', 8, 'italic'), fg='gray').pack(pady=2)

                resultado = {'ruta': None, 'ruta_absoluta': str(logo_path)}

                def confirmar():
                    resultado['ruta'] = entry_ruta.get()
                    ventana_ruta.destroy()

                def cancelar():
                    ventana_ruta.destroy()

                btn_frame = tk.Frame(ventana_ruta)
                btn_frame.pack(pady=20)

                tk.Button(btn_frame, text="✅ Confirmar", command=confirmar,
                         bg=self.colors['success'], fg='white', font=('Arial', 10, 'bold'),
                         padx=20, pady=5).pack(side='left', padx=5)

                tk.Button(btn_frame, text="❌ Cancelar", command=cancelar,
                         bg=self.colors['secondary'], fg='white', font=('Arial', 10, 'bold'),
                         padx=20, pady=5).pack(side='left', padx=5)

                ventana_ruta.wait_window()

                if resultado['ruta']:
                    # Guardar AMBAS rutas: la del HTML y la absoluta para visualizar
                    self.elemento_seleccionado.ruta_logo = resultado['ruta']  # Para HTML
                    self.elemento_seleccionado.ruta_logo_absoluta = resultado['ruta_absoluta']  # Para visualizar
                    self.elemento_seleccionado.draw()

                    # Mensaje de confirmación más claro
                    mensaje = (
                        f"Logo configurado correctamente!\n\n"
                        f"📁 Archivo físico:\n{resultado['ruta_absoluta']}\n\n"
                        f"📝 Ruta en HTML exportado:\n{resultado['ruta']}\n\n"
                        f"El logo se verá en el editor y funcionará en el HTML."
                    )
                    messagebox.showinfo("✅ Logo Configurado", mensaje)
                    self.create_properties_panel()

            except Exception as e:
                messagebox.showerror("❌ Error", f"No se pudo configurar el logo:\n{e}")

    def update_from_properties(self):
        """Actualiza el elemento desde los valores del panel"""
        if self.elemento_seleccionado and self.prop_vars:
            updates = {}
            for key, var in self.prop_vars.items():
                try:
                    updates[key] = var.get()
                except:
                    pass
            self.elemento_seleccionado.update_properties(**updates)

    def update_properties_values(self):
        """Actualiza los valores en el panel de propiedades"""
        if self.elemento_seleccionado and self.prop_vars:
            if 'x' in self.prop_vars:
                self.prop_vars['x'].set(int(self.elemento_seleccionado.x))
            if 'y' in self.prop_vars:
                self.prop_vars['y'].set(int(self.elemento_seleccionado.y))
            if 'width' in self.prop_vars:
                self.prop_vars['width'].set(int(self.elemento_seleccionado.width))
            if 'height' in self.prop_vars:
                self.prop_vars['height'].set(int(self.elemento_seleccionado.height))

    def select_elemento(self, elemento):
        """Selecciona un elemento"""
        if self.elemento_seleccionado:
            self.elemento_seleccionado.selected = False
            self.elemento_seleccionado.draw()

        self.elemento_seleccionado = elemento
        elemento.selected = True
        elemento.draw()

        self.create_properties_panel()
        self.update_elementos_list_selection()

    def update_elementos_list_selection(self):
        """Actualiza la selección en la lista"""
        if self.elemento_seleccionado:
            try:
                idx = self.elementos.index(self.elemento_seleccionado)
                self.elementos_list.selection_clear(0, tk.END)
                self.elementos_list.selection_set(idx)
                self.elementos_list.see(idx)
            except:
                pass

    def crear_plantilla_inicial(self):
        """Crea una plantilla inicial de ejemplo"""
        # Logos - intentar cargar desde el sistema si existen
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        logo_cliente_abs = os.path.join(base_dir, "logos", "logo_cliente.jpg")
        logo_empresa_abs = os.path.join(base_dir, "logos", "logo_empresa.jpg")

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'logo', 50, 50, 150, 60,
            label="LOGO CLIENTE",
            ruta_logo="../../logos/logo_cliente.jpg",  # Para HTML (ruta relativa con /)
            ruta_logo_absoluta=logo_cliente_abs if os.path.exists(logo_cliente_abs) else None,  # Para visualizar
            editor=self
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'logo', 900, 50, 150, 50,
            label="LOGO EMPRESA",
            ruta_logo="../../logos/logo_empresa.jpg",  # Para HTML (ruta relativa con /)
            ruta_logo_absoluta=logo_empresa_abs if os.path.exists(logo_empresa_abs) else None,  # Para visualizar
            editor=self
        ))

        # Campos con VARIABLES
        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 50, 150, 400, 100,
            label="VARIEDAD", valor="", editor=self,
            es_variable=True, nombre_variable="variedad"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 50, 280, 400, 100,
            label="PLATAFORMA", valor="", editor=self,
            es_variable=True, nombre_variable="plataforma"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 50, 410, 400, 100,
            label="PRODUCTO", valor="", editor=self,
            es_variable=True, nombre_variable="producto"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 500, 150, 550, 200,
            label="TIPO PALET", valor="",
            font_size=72, bg_color="white", text_color="black",
            border_color="black", editor=self,
            es_variable=True, nombre_variable="tipo_palet"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 500, 380, 170, 80,
            label="BULTOS", valor="", font_size=18, editor=self,
            es_variable=True, nombre_variable="bultos"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 690, 380, 170, 80,
            label="PESO BRUTO", valor="", font_size=18, editor=self,
            es_variable=True, nombre_variable="peso_bruto"
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 880, 380, 170, 80,
            label="PESO NETO", valor="", font_size=18, editor=self,
            es_variable=True, nombre_variable="peso_neto"
        ))

        # Campo FIJO
        self.elementos.append(ElementoArrastrable(
            self.canvas, 'titulo', 50, 650, 300, 60,
            valor="INCA", font_size=32, text_color=self.colors['primary'], editor=self
        ))

        self.elementos.append(ElementoArrastrable(
            self.canvas, 'campo', 800, 650, 250, 80,
            label="DÍA", valor="", font_size=28, editor=self,
            es_variable=True, nombre_variable="dia"
        ))

        self.update_elementos_list()

    def add_campo(self):
        """Añade un nuevo campo"""
        el = ElementoArrastrable(
            self.canvas, 'campo', 100, 100, 300, 80,
            label="NUEVO CAMPO", valor="Texto", editor=self
        )
        self.elementos.append(el)
        self.update_elementos_list()
        self.select_elemento(el)

    def add_logo(self):
        """Añade un nuevo logo"""
        el = ElementoArrastrable(
            self.canvas, 'logo', 100, 100, 150, 60,
            label="LOGO", editor=self
        )
        self.elementos.append(el)
        self.update_elementos_list()
        self.select_elemento(el)

    def duplicate_elemento(self):
        """Duplica el elemento seleccionado"""
        if self.elemento_seleccionado:
            nuevo = self.elemento_seleccionado.clone()
            self.elementos.append(nuevo)
            self.update_elementos_list()
            self.select_elemento(nuevo)

    def delete_elemento(self):
        """Elimina el elemento seleccionado"""
        if self.elemento_seleccionado:
            self.elementos.remove(self.elemento_seleccionado)
            for item in self.elemento_seleccionado.items:
                self.canvas.delete(item)
            for handle in self.elemento_seleccionado.resize_handles:
                self.canvas.delete(handle)
            self.elemento_seleccionado = None
            self.update_elementos_list()
            self.create_properties_panel()

    def undo(self):
        """Deshacer (básico)"""
        # TODO: Implementar sistema de deshacer completo
        pass

    def choose_color(self, prop):
        """Abre selector de color"""
        if self.elemento_seleccionado:
            color = colorchooser.askcolor(title="Elegir color")[1]
            if color:
                self.elemento_seleccionado.update_properties(**{prop: color})
                self.create_properties_panel()

    def update_elementos_list(self):
        """Actualiza la lista de elementos"""
        self.elementos_list.delete(0, tk.END)
        for i, el in enumerate(self.elementos):
            tipo_icon = {'campo': '📦', 'logo': '🖼️', 'titulo': '📝', 'cuadro': '⬜'}
            var_icon = '🔧' if el.es_variable else ''
            self.elementos_list.insert(tk.END,
                f"{tipo_icon.get(el.tipo, '•')} {var_icon} {el.label or el.valor[:20]}")

    def on_elemento_select(self, event):
        """Maneja la selección de elementos desde la lista"""
        selection = self.elementos_list.curselection()
        if selection:
            idx = selection[0]
            self.select_elemento(self.elementos[idx])

    def import_html(self):
        """Importa una plantilla HTML existente"""
        filename = filedialog.askopenfilename(
            title="Seleccionar archivo HTML",
            filetypes=[("HTML", "*.html"), ("Todos", "*.*")]
        )

        if not filename:
            return

        try:
            with open(filename, 'r', encoding='utf-8') as f:
                html_content = f.read()

            # Limpiar canvas actual
            respuesta = messagebox.askyesno(
                "Confirmar Importación",
                "¿Limpiar elementos actuales y cargar desde HTML?\n\n"
                "Se perderán los cambios no guardados."
            )

            if not respuesta:
                return

            # Limpiar elementos
            for el in self.elementos:
                for item in el.items:
                    self.canvas.delete(item)
            self.elementos = []
            self.elemento_seleccionado = None

            # Parsear HTML
            parser = HTMLTemplateParser()
            parser.feed(html_content)

            # Crear elementos desde el HTML parseado
            px_to_mm = 0.2646
            mm_to_px = 1 / px_to_mm

            for elem_data in parser.elementos:
                style = elem_data.get('style', {})

                # Extraer posición y tamaño (convertir mm a px)
                x = self._parse_mm(style.get('left', '0mm')) * mm_to_px
                y = self._parse_mm(style.get('top', '0mm')) * mm_to_px
                width = self._parse_mm(style.get('width', '100mm')) * mm_to_px
                height = self._parse_mm(style.get('height', '50mm')) * mm_to_px

                # Extraer colores
                bg_color = style.get('background', 'white')
                text_color = style.get('color', 'black')
                border_color = self._extract_border_color(style.get('border', 'black'))

                # Extraer tamaño de fuente
                font_size = self._parse_pt(style.get('font-size', '20pt'))

                if elem_data['tipo'] == 'logo':
                    # Intentar encontrar ruta absoluta del logo
                    ruta_html = elem_data['ruta_logo']
                    ruta_absoluta = None

                    # Intentar construir ruta absoluta desde ruta del HTML
                    # Usamos la carpeta del proyecto como base (dos niveles arriba de "Proyecto etiquetado")
                    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    logos_dir = os.path.join(base_dir, "logos")
                    nombre_logo = Path(ruta_html).name
                    ruta_posible = os.path.join(logos_dir, nombre_logo)
                    if os.path.exists(ruta_posible):
                        ruta_absoluta = ruta_posible

                    el = ElementoArrastrable(
                        self.canvas, 'logo', x, y, width, height,
                        label=elem_data['label'],
                        ruta_logo=ruta_html,  # Mantener ruta del HTML
                        ruta_logo_absoluta=ruta_absoluta if ruta_absoluta and os.path.exists(ruta_absoluta) else None,
                        editor=self
                    )
                else:
                    el = ElementoArrastrable(
                        self.canvas, 'campo', x, y, width, height,
                        label=elem_data.get('label', ''),
                        valor=elem_data['valor'],
                        font_size=font_size,
                        bg_color=bg_color,
                        text_color=text_color,
                        border_color=border_color,
                        es_variable=elem_data['es_variable'],
                        nombre_variable=elem_data['nombre_variable'],
                        editor=self
                    )

                self.elementos.append(el)

            self.update_elementos_list()
            messagebox.showinfo("✅ Importado",
                              f"HTML importado correctamente.\n\n"
                              f"Elementos cargados: {len(self.elementos)}")

        except Exception as e:
            messagebox.showerror("❌ Error", f"No se pudo importar el HTML:\n{e}")

    def _parse_mm(self, value):
        """Extrae el valor numérico de una medida en mm"""
        try:
            return float(re.search(r'([\d.]+)', value).group(1))
        except:
            return 0

    def _parse_pt(self, value):
        """Extrae el valor numérico de una medida en pt"""
        try:
            return int(re.search(r'(\d+)', value).group(1))
        except:
            return 20

    def _extract_border_color(self, border_style):
        """Extrae el color del borde de un estilo CSS"""
        try:
            # Formato: "2px solid #000000"
            parts = border_style.split()
            for part in parts:
                if part.startswith('#') or part in ['black', 'white', 'red', 'blue', 'green']:
                    return part
        except:
            pass
        return 'black'

    def export_html(self):
        """Exporta la etiqueta como HTML con variables Jinja2"""
        html = self.generate_html()

        filename = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML", "*.html"), ("All files", "*.*")]
        )

        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html)

            # Contar variables
            variables = [el.nombre_variable for el in self.elementos if el.es_variable and el.nombre_variable]

            messagebox.showinfo("✅ Exportado",
                              f"HTML guardado en:\n{filename}\n\n"
                              f"Variables Jinja2: {len(variables)}\n"
                              f"{', '.join(variables[:5])}" +
                              (f" y {len(variables)-5} más..." if len(variables) > 5 else ""))
            webbrowser.open(f'file://{filename}')

    def generate_html(self, datos_variables=None):
        """Genera HTML a partir de los elementos con sintaxis Jinja2

        Args:
            datos_variables: Diccionario con valores para las variables (opcional)
        """
        html = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Etiqueta Palet</title>
    <style>
        @page { size: A4 landscape; margin: 0; }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            width: 297mm; height: 210mm;
            font-family: Arial, sans-serif;
            background: white; position: relative;
        }
        .elemento {
            position: absolute;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
        }
        .label {
            font-weight: bold;
            margin-bottom: 5px;
            align-self: flex-start;
            margin-left: 10px;
        }
        .valor { font-weight: bold; }
        .logo-img {
            width: 100%;
            height: 100%;
            object-fit: contain;
        }
    </style>
</head>
<body>
"""

        px_to_mm = 0.2646

        for el in self.elementos:
            x_mm = el.x * px_to_mm
            y_mm = el.y * px_to_mm
            w_mm = el.width * px_to_mm
            h_mm = el.height * px_to_mm

            # Determinar valor a mostrar
            valor_mostrar = el.valor
            if el.es_variable and el.nombre_variable:
                if datos_variables and el.nombre_variable in datos_variables:
                    valor_mostrar = datos_variables[el.nombre_variable]
                else:
                    # Sintaxis Jinja2
                    valor_mostrar = f"{{{{ {el.nombre_variable} }}}}"

            style = f"left: {x_mm:.2f}mm; top: {y_mm:.2f}mm; "
            style += f"width: {w_mm:.2f}mm; height: {h_mm:.2f}mm; "

            if el.tipo == 'logo' and el.ruta_logo:
                html += f'    <div class="elemento" style="{style}">\n'
                html += f'        <img class="logo-img" src="{el.ruta_logo}" alt="{el.label}">\n'
                html += '    </div>\n'
            else:
                style += f"background: {el.bg_color}; color: {el.text_color}; "
                style += f"border: 2px solid {el.border_color}; "
                style += f"font-size: {el.font_size}pt; "
                style += "border-radius: 4px; padding: 8px;"

                html += f'    <div class="elemento" style="{style}">\n'
                if el.label and el.tipo == 'campo':
                    label_style = f"font-size: {el.label_font_size}pt;"
                    html += f'        <div class="label" style="{label_style}">{el.label}</div>\n'
                html += f'        <div class="valor">{valor_mostrar}</div>\n'
                html += '    </div>\n'

        html += """</body>
</html>"""
        return html

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    editor = EditorWYSIWYG()
    editor.run()
