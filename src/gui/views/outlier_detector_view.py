"""Aba 2: Detector de Outliers (Nível 1 Intra-Amostra e Nível 2 Inter-Amostras)."""

from tkinter import ttk
import customtkinter as ctk
import numpy as np

from src.gui.app_state import AppState
from src.gui.components.matplotlib_widget import MatplotlibCanvas
from src.gui.theme import (
    COLOR_CARD_BG,
    COLOR_CYAN,
    COLOR_DANGER,
    COLOR_NAVY_DARK,
    COLOR_SUCCESS,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    COLOR_WARNING,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_CAPTION,
    FONT_SUBTITLE,
    FONT_TITLE,
)


class OutlierDetectorView(ctk.CTkFrame):
    """Detector de Outliers em dois níveis: Intra-Amostra e Inter-Amostras."""

    def __init__(self, master, state: AppState, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.state = state
        self.state.register_listener(self.refresh_view)

        self._build_ui()

    def _build_ui(self):
        # Header da aba
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        header_frame.pack(fill="x", padx=16, pady=(16, 8))

        h_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        h_row.pack(fill="x", padx=16, pady=10)

        title_lbl = ctk.CTkLabel(
            h_row,
            text="Detecção de Anomalias e Outliers Espectrais",
            font=FONT_TITLE,
            text_color=COLOR_NAVY_DARK,
        )
        title_lbl.pack(side="left")

        # Container principal com divisão em abas internas ou layout dividido
        self.tabs = ctk.CTkTabview(self, fg_color="transparent", segmented_button_selected_color=COLOR_CYAN)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.tab_intra = self.tabs.add("  Nível 1: Estabilidade Intra-Amostra (Leituras)  ")
        self.tab_inter = self.tabs.add("  Nível 2: Calibração Global (Entre Amostras)  ")

        self._build_tab_intra()
        self._build_tab_inter()

    def _build_tab_intra(self):
        """Constrói interface para análise intra-amostra (Z-Score MAD)."""
        # Barra de seleção de amostra
        top_bar = ctk.CTkFrame(self.tab_intra, fg_color=COLOR_CARD_BG, corner_radius=8)
        top_bar.pack(fill="x", pady=(0, 8))

        bar_inner = ctk.CTkFrame(top_bar, fg_color="transparent")
        bar_inner.pack(fill="x", padx=12, pady=10)

        sel_lbl = ctk.CTkLabel(bar_inner, text="Selecione a Amostra para Inspeção Espectral:", font=FONT_BODY_BOLD)
        sel_lbl.pack(side="left", padx=(0, 10))

        self.sample_combobox = ctk.CTkComboBox(
            bar_inner,
            values=["--"],
            command=self._on_sample_selected,
            width=160,
            font=FONT_BODY,
        )
        self.sample_combobox.pack(side="left", padx=(0, 16))

        self.intra_summary_lbl = ctk.CTkLabel(
            bar_inner,
            text="Selecione uma amostra para visualizar o perfil óptico das leituras.",
            font=FONT_BODY,
            text_color=COLOR_TEXT_MUTED,
        )
        self.intra_summary_lbl.pack(side="left")

        # Área de visualização dividida: Gráfico à esquerda, Tabela à direita
        content_frame = ctk.CTkFrame(self.tab_intra, fg_color="transparent")
        content_frame.pack(fill="both", expand=True)

        # Gráfico de perfil de filtros por leitura
        chart_card = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD_BG, corner_radius=8)
        chart_card.pack(side="left", fill="both", expand=True, padx=(0, 6))

        chart_title = ctk.CTkLabel(
            chart_card,
            text="Perfil Espectral dos Filtros F1..F4 por Leitura",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        chart_title.pack(anchor="w", padx=12, pady=(10, 4))

        self.canvas_intra = MatplotlibCanvas(chart_card, figsize=(5.0, 3.8), show_toolbar=True)
        self.canvas_intra.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Tabela de leituras individuais com Z-Scores
        table_card = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD_BG, corner_radius=8)
        table_card.pack(side="right", fill="both", expand=True, padx=(6, 0))

        t_title = ctk.CTkLabel(
            table_card,
            text="Diagnóstico Robusto MAD por Leitura",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        t_title.pack(anchor="w", padx=12, pady=(10, 4))

        # Treeview de leituras
        tree_container = ctk.CTkFrame(table_card, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        cols = ("nom", "f1", "f2", "f3", "f4", "z_mad", "dist", "status", "diag")
        self.tree_intra = ttk.Treeview(tree_container, columns=cols, show="headings", style="NIR.Treeview")

        col_defs = [
            ("nom", "Leitura", 70, "center"),
            ("f1", "F1", 60, "center"),
            ("f2", "F2", 60, "center"),
            ("f3", "F3", 60, "center"),
            ("f4", "F4", 60, "center"),
            ("z_mad", "Z-Score MAD", 85, "center"),
            ("dist", "Dist. Centroide", 90, "center"),
            ("status", "Status", 95, "center"),
            ("diag", "Diagnóstico Analítico", 180, "w"),
        ]
        for c, t, w, a in col_defs:
            self.tree_intra.heading(c, text=t)
            self.tree_intra.column(c, width=w, anchor=a)

        v_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree_intra.yview)
        self.tree_intra.configure(yscrollcommand=v_scroll.set)
        self.tree_intra.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")

    def _build_tab_inter(self):
        """Constrói interface para análise inter-amostras (Leverage, Resíduos e Cook)."""
        card = ctk.CTkFrame(self.tab_inter, fg_color=COLOR_CARD_BG, corner_radius=8)
        card.pack(fill="both", expand=True)

        top_info = ctk.CTkFrame(card, fg_color="transparent")
        top_info.pack(fill="x", padx=12, pady=10)

        t_lbl = ctk.CTkLabel(
            top_info,
            text="Diagnóstico Quimiométrico Inter-Amostras (Regressão F1..F4 -> P1)",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        t_lbl.pack(side="left")

        self.inter_summary_lbl = ctk.CTkLabel(
            top_info,
            text="Avaliando resíduos padronizados e influência de Cook...",
            font=FONT_CAPTION,
            text_color=COLOR_TEXT_MUTED,
        )
        self.inter_summary_lbl.pack(side="right")

        # Tabela com métricas de calibração inter-amostras
        tree_container = ctk.CTkFrame(card, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cols = ("sample_id", "p1_act", "p1_pred", "res", "lev", "std_res", "cook", "status", "diag")
        self.tree_inter = ttk.Treeview(tree_container, columns=cols, show="headings", style="NIR.Treeview")

        col_defs = [
            ("sample_id", "Amostra", 75, "center"),
            ("p1_act", "P1 Real (%)", 85, "center"),
            ("p1_pred", "P1 Estimado", 85, "center"),
            ("res", "Resíduo (%)", 85, "center"),
            ("lev", "Leverage (h)", 85, "center"),
            ("std_res", "Res. Padronizado", 100, "center"),
            ("cook", "Dist. de Cook", 90, "center"),
            ("status", "Status Calibração", 120, "center"),
            ("diag", "Diagnóstico Quimiométrico", 260, "w"),
        ]
        for c, t, w, a in col_defs:
            self.tree_inter.heading(c, text=t)
            self.tree_inter.column(c, width=w, anchor=a)

        v_scroll = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree_inter.yview)
        h_scroll = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree_inter.xview)
        self.tree_inter.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree_inter.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        tree_container.grid_columnconfigure(0, weight=1)
        tree_container.grid_rowconfigure(0, weight=1)

    def select_sample(self, sample_id: str):
        """Seleciona programaticamente uma amostra e atualiza a visualização."""
        if sample_id in self.sample_combobox._values:
            self.sample_combobox.set(sample_id)
            self._update_intra_view(sample_id)
            self.tabs.set("  Nível 1: Estabilidade Intra-Amostra (Leituras)  ")

    def _on_sample_selected(self, choice: str):
        self._update_intra_view(choice)

    def refresh_view(self):
        """Atualiza listas e tabelas com base no AppState."""
        samples = list(self.state.readings_by_sample.keys())
        if not samples:
            return

        current_sel = self.sample_combobox.get()
        self.sample_combobox.configure(values=samples)
        if current_sel in samples:
            self.sample_combobox.set(current_sel)
            self._update_intra_view(current_sel)
        else:
            self.sample_combobox.set(samples[0])
            self._update_intra_view(samples[0])

        self._update_inter_view()

    def _update_intra_view(self, sample_id: str):
        """Atualiza o gráfico e a tabela intra-amostra para a amostra selecionada."""
        group_readings = self.state.readings_by_sample.get(sample_id, [])
        if not group_readings:
            return

        # Popula tabela
        self.tree_intra.delete(*self.tree_intra.get_children())
        outliers_count = 0

        reading_names = []
        f1_vals, f2_vals, f3_vals, f4_vals = [], [], [], []
        outlier_mask = []

        for r in group_readings:
            intra_res = self.state.intra_by_nom.get(r.nom)
            is_out = intra_res.is_outlier if intra_res else False
            z_val = intra_res.max_z_mad if intra_res else 0.0
            dist_val = intra_res.distance_to_center if intra_res else 0.0
            diag_val = intra_res.diagnostic_reason if intra_res else ""

            if is_out:
                outliers_count += 1
                status_text = "⚠️ Outlier"
            elif intra_res and intra_res.is_centroid_closest:
                status_text = "⭐ Centroide"
            else:
                status_text = "✅ Normal"

            self.tree_intra.insert(
                "",
                "end",
                values=(
                    r.nom,
                    f"{r.f1:.4f}",
                    f"{r.f2:.4f}",
                    f"{r.f3:.4f}",
                    f"{r.f4:.4f}",
                    f"{z_val:.2f}",
                    f"{dist_val:.3f}",
                    status_text,
                    diag_val,
                ),
            )

            reading_names.append(r.nom.split("_")[-1] if "_" in r.nom else r.nom)
            f1_vals.append(r.f1)
            f2_vals.append(r.f2)
            f3_vals.append(r.f3)
            f4_vals.append(r.f4)
            outlier_mask.append(is_out)

        # Atualiza resumo textual
        total = len(group_readings)
        if outliers_count > 0:
            self.intra_summary_lbl.configure(
                text=f"Amostra {sample_id}: {total} leituras coletadas | ⚠️ {outliers_count} leitura(s) fora da estabilidade MAD.",
                text_color=COLOR_WARNING,
            )
        else:
            self.intra_summary_lbl.configure(
                text=f"Amostra {sample_id}: {total} leituras coletadas | ✅ Todas as leituras apresentam excelente estabilidade óptica.",
                text_color=COLOR_SUCCESS,
            )

        # Desenha gráfico de perfis ópticos
        fig = self.canvas_intra.figure
        fig.clf()
        ax = fig.add_subplot(111)

        x_indices = np.arange(len(reading_names))

        ax.plot(x_indices, f1_vals, marker="o", label="F1", color="#0284C7", linewidth=1.8, markersize=5)
        ax.plot(x_indices, f2_vals, marker="s", label="F2", color="#059669", linewidth=1.8, markersize=5)
        ax.plot(x_indices, f3_vals, marker="^", label="F3", color="#7C3AED", linewidth=1.8, markersize=5)
        ax.plot(x_indices, f4_vals, marker="d", label="F4", color="#EA580C", linewidth=1.8, markersize=5)

        # Destaca pontos anômalos com círculos vermelhos
        for i, is_out in enumerate(outlier_mask):
            if is_out:
                ax.axvline(x=i, color="#DC2626", linestyle="--", alpha=0.4)
                ax.plot([i, i, i, i], [f1_vals[i], f2_vals[i], f3_vals[i], f4_vals[i]], "o", color="#DC2626", markersize=9, fillstyle="none", markeredgewidth=2)

        ax.set_xticks(x_indices)
        ax.set_xticklabels(reading_names, fontfamily="Segoe UI", fontsize=9)
        ax.set_xlabel("Índice da Leitura", fontfamily="Segoe UI", fontsize=10, fontweight="bold", color="#1E293B")
        ax.set_ylabel("Sinal Óptico dos Filtros", fontfamily="Segoe UI", fontsize=10, fontweight="bold", color="#1E293B")
        ax.set_title(f"Variação Óptica Intra-Amostra ({sample_id})", fontfamily="Segoe UI", fontsize=11, fontweight="bold", color="#0F2C59")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(loc="best", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8)
        fig.tight_layout()
        self.canvas_intra.draw()

    def _update_inter_view(self):
        """Atualiza a tabela de diagnósticos inter-amostras."""
        self.tree_inter.delete(*self.tree_inter.get_children())
        outliers_count = 0

        for r in self.state.inter_results:
            is_out = r.is_outlier
            if is_out:
                outliers_count += 1
                status_text = "⚠️ Outlier"
            else:
                status_text = "✅ Alinhada"

            self.tree_inter.insert(
                "",
                "end",
                values=(
                    r.sample_id,
                    f"{r.p1_actual:.3f}",
                    f"{r.p1_predicted:.3f}",
                    f"{r.residual:+.3f}",
                    f"{r.leverage:.4f}",
                    f"{r.std_residual:+.2f}",
                    f"{r.cook_distance:.4f}",
                    status_text,
                    r.diagnostic_reason,
                ),
            )

        total = len(self.state.inter_results)
        if outliers_count > 0:
            self.inter_summary_lbl.configure(
                text=f"{total} amostras ativas | ⚠️ {outliers_count} amostra(s) com alta discrepância ou influência.",
                text_color=COLOR_WARNING,
            )
        else:
            self.inter_summary_lbl.configure(
                text=f"{total} amostras ativas | ✅ Todas as amostras apresentam bom ajuste à curva de calibração.",
                text_color=COLOR_SUCCESS,
            )
