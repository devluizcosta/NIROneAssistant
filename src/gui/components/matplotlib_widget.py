"""Componente integrado para renderização de gráficos Matplotlib no CustomTkinter."""

import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk


class MatplotlibCanvas(ctk.CTkFrame):
    """Container para gráficos Matplotlib integrados na GUI."""

    def __init__(self, master, figsize=(5.5, 4.0), dpi=100, show_toolbar=True, **kwargs):
        super().__init__(master, **kwargs)
        self.figure = Figure(figsize=figsize, dpi=dpi, facecolor="#F8FAFC")
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True, padx=2, pady=2)

        self.toolbar = None
        if show_toolbar:
            self.toolbar_frame = ctk.CTkFrame(self, fg_color="transparent")
            self.toolbar_frame.pack(fill="x", padx=4, pady=2)
            self.toolbar = NavigationToolbar2Tk(self.canvas, self.toolbar_frame)
            self.toolbar.update()

    def draw(self):
        """Atualiza a renderização do gráfico."""
        self.canvas.draw_idle()

    def clear(self):
        """Limpa todos os eixos da figura."""
        self.figure.clf()
