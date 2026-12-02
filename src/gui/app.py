"""Aplicação Desktop Principal — NIR Calibration Assistant (CustomTkinter)."""

from pathlib import Path
from typing import Dict
import customtkinter as ctk

from src.gui.app_state import AppState
from src.gui.theme import (
    COLOR_BG_LIGHT,
    COLOR_CYAN,
    COLOR_NAVY_DARK,
    COLOR_NAVY_LIGHT,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_CAPTION,
    FONT_SUBTITLE,
    FONT_TITLE,
)
from src.gui.views.diagnostics_export_view import DiagnosticsExportView
from src.gui.views.import_summary_view import ImportSummaryView
from src.gui.views.manual_curator_view import ManualCuratorView
from src.gui.views.outlier_detector_view import OutlierDetectorView


class NIRCalibrationApp(ctk.CTk):
    """Janela Principal da Aplicação Desktop NIR Calibration Assistant."""

    def __init__(self):
        super().__init__()

        # Configurações gerais da janela
        self.title("NIR Calibration Assistant — Auditoria de Qualidade & Diagnóstico (NIROne)")
        self.geometry("1240x800")
        self.minsize(1050, 680)

        ctk.set_appearance_mode("Light")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=COLOR_BG_LIGHT)

        # Estado global da aplicação
        self.app_state = AppState()

        self._build_sidebar()
        self._build_content_views()

        # Carrega dados padrão se existirem
        default_csv = Path("data/calibration.csv")
        if default_csv.is_file():
            try:
                self.app_state.load_file(str(default_csv))
            except Exception as err:
                print(f"[Aviso Inicial] Falha ao carregar CSV padrão: {err}")

        # Inicia na primeira aba
        self._navigate_to("summary")

    def _build_sidebar(self):
        """Barra lateral de navegação com branding industrial da Cefem/EDIT."""
        self.sidebar = ctk.CTkFrame(self, width=250, fg_color=COLOR_NAVY_DARK, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo / Título
        brand_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand_frame.pack(fill="x", padx=16, pady=(20, 20))

        brand_lbl = ctk.CTkLabel(
            brand_frame,
            text="NIROne Assistant",
            font=FONT_TITLE,
            text_color="#FFFFFF",
        )
        brand_lbl.pack(anchor="w")

        subbrand_lbl = ctk.CTkLabel(
            brand_frame,
            text="Sensor NIR Industrial • Cefem / EDIT",
            font=FONT_CAPTION,
            text_color="#94A3B8",
        )
        subbrand_lbl.pack(anchor="w")

        # Botões de Navegação
        nav_container = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_container.pack(fill="x", padx=12, pady=10)

        self.nav_buttons: Dict[str, ctk.CTkButton] = {}

        nav_items = [
            ("summary", "📁  Resumo & Importação"),
            ("outliers", "🔍  Detector de Outliers"),
            ("curation", "✏️  Curadoria Manual"),
            ("diagnostics", "📈  Gráficos & Exportação"),
        ]

        for key, label in nav_items:
            btn = ctk.CTkButton(
                nav_container,
                text=label,
                anchor="w",
                font=FONT_BODY_BOLD,
                height=42,
                corner_radius=6,
                fg_color="transparent",
                text_color="#CBD5E1",
                hover_color=COLOR_NAVY_LIGHT,
                command=lambda k=key: self._navigate_to(k),
            )
            btn.pack(fill="x", pady=3)
            self.nav_buttons[key] = btn

        # Espaçador vertical
        spacer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # Rodapé da sidebar
        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.pack(fill="x", padx=16, pady=16)

        ver_lbl = ctk.CTkLabel(
            footer,
            text="v2.0 • Auditoria & Quimiometria\nFiltros Ópticos F1..F4 • MAD / Cook",
            font=("Segoe UI", 9),
            text_color="#64748B",
            justify="left",
        )
        ver_lbl.pack(anchor="w")

    def _build_content_views(self):
        """Inicializa as 4 visualizações principais."""
        self.content_container = ctk.CTkFrame(self, fg_color="transparent")
        self.content_container.pack(side="right", fill="both", expand=True)

        self.views = {
            "summary": ImportSummaryView(
                self.content_container,
                self.app_state,
                on_sample_selected_cb=self._on_sample_drilldown,
            ),
            "outliers": OutlierDetectorView(self.content_container, self.app_state),
            "curation": ManualCuratorView(self.content_container, self.app_state),
            "diagnostics": DiagnosticsExportView(self.content_container, self.app_state),
        }

    def _navigate_to(self, target_key: str):
        """Alterna a exibição para a aba desejada."""
        for key, view in self.views.items():
            if key == target_key:
                view.pack(fill="both", expand=True)
            else:
                view.pack_forget()

        # Atualiza o realce visual dos botões de navegação
        for key, btn in self.nav_buttons.items():
            if key == target_key:
                btn.configure(fg_color=COLOR_CYAN, text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color="#CBD5E1")

    def _on_sample_drilldown(self, sample_id: str):
        """Ação de clique duplo na tabela de resumo: navega para curadoria ou detector."""
        self.views["curation"].select_sample(sample_id)
        self.views["outliers"].select_sample(sample_id)
        self._navigate_to("curation")


def launch_app():
    """Ponto de entrada para inicialização da GUI."""
    app = NIRCalibrationApp()
    app.mainloop()


if __name__ == "__main__":
    launch_app()
