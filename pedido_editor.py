import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
from datetime import datetime

# Productos predeterminados con su tipo de caja FIJO
DEFAULT_PRODUCTS = [
    {'name': 'COCER 3 KGS', 'box_type': 'LL 64×24'},
    {'name': 'FREIR 3 KGS', 'box_type': 'LL 64×24'},
    {'name': '2,5 KG AGRIA FREIR PAPEL', 'box_type': 'LL 64×24'},
    {'name': '2,5 K ATOLL COCER PAPEL', 'box_type': 'LL 64×24'},
    {'name': '2 KG 50/80', 'box_type': 'LL 64×24'},
    {'name': '2 KGS ASAR', 'box_type': 'LL 64×24'},
    {'name': 'LAVADA 65/80 6 KGS', 'box_type': 'LL 43×14'},
    {'name': 'LAVADA 5 KG CAJA', 'box_type': 'LL 64×24'},
    {'name': 'BONIATO 6 KGS GRANEL', 'box_type': 'LL 43×14'},
    {'name': 'PATATAS NUEVAS 2 KGS', 'box_type': 'LL 64×24'},
    {'name': 'LAVADA 3 KG', 'box_type': 'LL 64×24'},
    {'name': 'ROJAS', 'box_type': 'LL 64×24'},
    {'name': 'MICROONDAS 6 BOLSAS', 'box_type': 'LL 43×10'},
    {'name': 'GUARNICION 1 KGS', 'box_type': 'LL 64×16'},
    {'name': '2 KGS ECOLOGICA', 'box_type': 'LL 64×16'},
    {'name': '6 KG ECOLOGICA GRANEL', 'box_type': 'LL 43×14'},
    {'name': 'BONIATOS MICROONDAS', 'box_type': 'LL 43×14'},
    {'name': 'CAJAS 5 + 1 KGS LAVADA', 'box_type': 'LL 64×24'},
    {'name': 'MBOX 3 KGS LAVADA', 'box_type': 'MB01'},
    {'name': 'MBOX 5 + 1 KGS LAVADA', 'box_type': 'MB01'},
    {'name': '5 KGS SUCIO SACO CAJAS', 'box_type': 'LL 64×24'},
    {'name': 'SACO 20 KG AGRIA CAJA', 'box_type': 'LL 64×24'},
    {'name': '5 KGS SUCIO SACO MB01', 'box_type': 'MB01'},
    {'name': '5 KGS SUCIO SACO 750', 'box_type': 'MB01'},
    {'name': 'SACO 8 KGS MB01', 'box_type': 'MB01'},
    {'name': 'SACO LAVADA 10 KG MB01', 'box_type': 'MB01'},
    {'name': '5 KG MBOX LAVADA', 'box_type': 'MB01'},
]

class PedidoEditor(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Editor de Pedidos")
        self.geometry("800x800")

        # Hacer ventana siempre al frente
        self.attributes('-topmost', True)

        # Variables para almacenar plataforma y palets
        self.plataforma_seleccionada = None
        self.palets_metro_config = 0
        self.palets_euro_config = 0

        self.products_widgets = []

        # Main frame
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Products section with scroll
        products_frame = ctk.CTkFrame(main_frame)
        products_frame.pack(fill="both", expand=True, pady=5)

        self.scrollable_frame = ctk.CTkScrollableFrame(products_frame)
        self.scrollable_frame.pack(fill="both", expand=True)

        # Headers
        ctk.CTkLabel(self.scrollable_frame, text="Producto").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ctk.CTkLabel(self.scrollable_frame, text="Cantidad").grid(row=0, column=1, padx=5, pady=5)
        ctk.CTkLabel(self.scrollable_frame, text="Tipo de Caja").grid(row=0, column=2, padx=5, pady=5)

        ctk.CTkLabel(self.scrollable_frame, text="Producto").grid(row=0, column=3, padx=5, pady=5, sticky="w")
        ctk.CTkLabel(self.scrollable_frame, text="Cantidad").grid(row=0, column=4, padx=5, pady=5)
        ctk.CTkLabel(self.scrollable_frame, text="Tipo de Caja").grid(row=0, column=5, padx=5, pady=5)

        # Add product rows
        for i, prod in enumerate(DEFAULT_PRODUCTS):
            self.add_product_row(prod['name'], prod['box_type'], i)

        # Config section
        config_frame = ctk.CTkFrame(main_frame)
        config_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(config_frame, text="Palets CHEP Metro:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.metro_entry = ctk.CTkEntry(config_frame, width=100)
        self.metro_entry.insert(0, "0")
        self.metro_entry.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(config_frame, text="Palets CHEP Euro:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.euro_entry = ctk.CTkEntry(config_frame, width=100)
        self.euro_entry.insert(0, "0")
        self.euro_entry.grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkLabel(config_frame, text="Sumatorio Equiv:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.sumatorio_entry = ctk.CTkEntry(config_frame, width=100)
        self.sumatorio_entry.insert(0, "0.0")
        self.sumatorio_entry.grid(row=2, column=1, padx=5, pady=5)

        # Buttons
        buttons_frame = ctk.CTkFrame(main_frame)
        buttons_frame.pack(fill="x", pady=10)

        paste_button = ctk.CTkButton(buttons_frame, text="Pegar Cantidades", command=self.paste_quantities)
        paste_button.pack(side="left", padx=10)

        save_button = ctk.CTkButton(buttons_frame, text="Guardar CSV", command=self.save_to_csv)
        save_button.pack(side="right", padx=10)

    def add_product_row(self, name, box_type, index):
        if index < 12:
            row_index = index + 1
            col_offset = 0
        else:
            row_index = index - 11
            col_offset = 3

        name_label = ctk.CTkLabel(self.scrollable_frame, text=name, anchor="w")
        name_label.grid(row=row_index, column=0 + col_offset, padx=5, pady=2, sticky="w")

        qty_entry = ctk.CTkEntry(self.scrollable_frame, width=100)
        qty_entry.insert(0, "0")
        qty_entry.grid(row=row_index, column=1 + col_offset, padx=5, pady=2)

        box_label = ctk.CTkLabel(self.scrollable_frame, text=box_type)
        box_label.grid(row=row_index, column=2 + col_offset, padx=5, pady=2)

        self.products_widgets.append({
            'name': name,
            'qty_entry': qty_entry,
            'box_type': box_type
        })

    def paste_quantities(self):
        try:
            clipboard_content = self.clipboard_get()
            lines = clipboard_content.strip().split('\n')

            ignore_positions = {2, 5, 19, 23, 30}
            product_widget_index = 0
            pasted_count = 0

            for i, line in enumerate(lines):
                if i in ignore_positions:
                    continue

                if product_widget_index >= len(self.products_widgets):
                    break

                qty_str = line.strip()
                if qty_str.isdigit():
                    qty = int(qty_str)
                    entry = self.products_widgets[product_widget_index]['qty_entry']
                    entry.delete(0, "end")
                    entry.insert(0, str(qty))
                    pasted_count += 1

                product_widget_index += 1

            self.calculate_sumatorio_equiv()

            # Abrir popup para configurar palets y plataforma
            self.open_config_popup()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo pegar: {e}")

    def calculate_sumatorio_equiv(self):
        total = 0.0
        for widget in self.products_widgets:
            try:
                qty = int(widget['qty_entry'].get().strip())
                box_type = widget['box_type']

                if box_type == 'LL 64×24':
                    total += qty * 1
                elif box_type == 'LL 64×16':
                    total += qty / 1.33
                elif box_type == 'LL 43×14':
                    total += qty / 3
                elif box_type == 'LL 43×10':
                    total += qty / 4
            except ValueError:
                continue

        self.sumatorio_entry.delete(0, "end")
        self.sumatorio_entry.insert(0, f"{total:.2f}")

    def open_config_popup(self):
        """Abre popup modal para configurar palets y plataforma"""
        popup = ctk.CTkToplevel(self)
        popup.title("Configuración del Pedido")
        popup.geometry("400x250")
        popup.attributes('-topmost', True)
        popup.transient(self)
        popup.grab_set()  # Modal: bloquea la ventana padre

        # Frame principal
        main_frame = ctk.CTkFrame(popup)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Título
        ctk.CTkLabel(main_frame, text="Configurar Palets y Plataforma",
                     font=("Arial", 16, "bold")).pack(pady=(0, 15))

        # Palets METRO
        metro_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        metro_frame.pack(fill="x", pady=5)
        ctk.CTkLabel(metro_frame, text="Palets CHEP METRO:", width=150).pack(side="left")
        metro_entry = ctk.CTkEntry(metro_frame, width=100)
        metro_entry.insert(0, "0")
        metro_entry.pack(side="left", padx=10)

        # Palets EURO
        euro_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        euro_frame.pack(fill="x", pady=5)
        ctk.CTkLabel(euro_frame, text="Palets CHEP EURO:", width=150).pack(side="left")
        euro_entry = ctk.CTkEntry(euro_frame, width=100)
        euro_entry.insert(0, "0")
        euro_entry.pack(side="left", padx=10)

        # Plataforma
        plataforma_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        plataforma_frame.pack(fill="x", pady=5)
        ctk.CTkLabel(plataforma_frame, text="Plataforma:", width=150).pack(side="left")
        plataforma_combo = ctk.CTkComboBox(plataforma_frame,
                                           values=["Sur", "Málaga", "Getafe", "Madrid", "Santander"],
                                           width=150)
        plataforma_combo.set("Sur")
        plataforma_combo.pack(side="left", padx=10)

        # Botón Aceptar
        def on_accept():
            try:
                metro = int(metro_entry.get().strip())
                euro = int(euro_entry.get().strip())
                plataforma = plataforma_combo.get()

                if metro < 0 or euro < 0:
                    messagebox.showerror("Error", "Los números de palets deben ser >= 0")
                    return

                # Guardar valores en la instancia
                self.palets_metro_config = metro
                self.palets_euro_config = euro
                self.plataforma_seleccionada = plataforma

                # Actualizar campos en el editor
                self.metro_entry.delete(0, "end")
                self.metro_entry.insert(0, str(metro))
                self.euro_entry.delete(0, "end")
                self.euro_entry.insert(0, str(euro))

                popup.destroy()
                messagebox.showinfo("Éxito", f"Configuración guardada:\n{metro} METRO, {euro} EURO\nPlataforma: {plataforma}")
            except ValueError:
                messagebox.showerror("Error", "Valores de palets inválidos")

        accept_button = ctk.CTkButton(main_frame, text="Aceptar", command=on_accept, width=150)
        accept_button.pack(pady=15)

    def save_to_csv(self):
        products_data = []
        for widgets in self.products_widgets:
            try:
                qty = int(widgets['qty_entry'].get().strip())
                if qty > 0:
                    products_data.append({
                        'Producto': widgets['name'],
                        'Cantidad': qty,
                        'Tipo de Caja': widgets['box_type']
                    })
            except ValueError:
                messagebox.showerror("Error", f"Cantidad inválida para '{widgets['name']}'.")
                return

        try:
            metro = int(self.metro_entry.get().strip())
            euro = int(self.euro_entry.get().strip())
            sumatorio_str = self.sumatorio_entry.get().strip().replace(',', '.')
            sumatorio = float(sumatorio_str)
        except ValueError:
            messagebox.showerror("Error", "Valores de configuración inválidos.")
            return

        df = pd.DataFrame(products_data)
        config_data = [
            {'Producto': 'PALETS CHEP METRO', 'Cantidad': metro, 'Tipo de Caja': ''},
            {'Producto': 'PALETS CHEP EURO', 'Cantidad': euro, 'Tipo de Caja': ''},
            {'Producto': 'SUMATORIO', 'Cantidad': sumatorio_str, 'Tipo de Caja': ''}
        ]
        df_config = pd.DataFrame(config_data)
        df_final = pd.concat([df, df_config], ignore_index=True)

        # Generar nombre automático basado en plataforma y fecha
        if self.plataforma_seleccionada:
            fecha_actual = datetime.now()
            nombre_archivo = f"{self.plataforma_seleccionada.lower()}_{fecha_actual.day:02d}-{fecha_actual.month:02d}.csv"
        else:
            # Fallback si no hay plataforma configurada
            nombre_archivo = "pedido.csv"

        # Temporalmente quitar topmost para que el diálogo aparezca al frente
        self.attributes('-topmost', False)

        file_path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=nombre_archivo
        )

        # Restaurar topmost después del diálogo
        self.attributes('-topmost', True)

        if file_path:
            df_final.to_csv(file_path, index=False, quoting=1)
            messagebox.showinfo("Éxito", f"Archivo guardado: {nombre_archivo}")