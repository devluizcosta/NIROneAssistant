"""Aba 4: Gráficos Diagnósticos Quimiométricos e Exportação de Dados e Relatórios."""

from tkinter import filedialog, messagebox
import customtkinter as ctk
import numpy as np

from src.exporter import export_clean_nir_csv, export_audit_report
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
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_CAPTION,
    FONT_SUBTITLE,
    FONT_TITLE,
)


class DiagnosticsExportView(ctk.CTkFrame):
    """Visualização dos gráficos de diagnóstico (Real vs Estimado e Resíduos) e exportação."""

    def __init__(self, master, state: AppState, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.state = state
        self.state.register_listener(self.refresh_view)

        self._build_ui()

    def _build_ui(self):
        # Cabeçalho
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        header_frame.pack(fill="x", padx=16, pady=(16, 8))

        h_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        h_row.pack(fill="x", padx=16, pady=10)

        title_lbl = ctk.CTkLabel(
            h_row,
            text="Gráficos Diagnósticos e Exportação da Calibração",
            font=FONT_TITLE,
            text_color=COLOR_NAVY_DARK,
        )
        title_lbl.pack(side="left")

        # Container Principal
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # Linha Superior com os 2 Gráficos Matplotlib
        charts_row = ctk.CTkFrame(content_frame, fg_color="transparent")
        charts_row.pack(fill="both", expand=True, pady=(0, 8))

        # Gráfico 1: Real vs Estimado
        card1 = ctk.CTkFrame(charts_row, fg_color=COLOR_CARD_BG, corner_radius=8)
        card1.pack(side="left", fill="both", expand=True, padx=(0, 6))

        c1_title = ctk.CTkLabel(
            card1,
            text="Gráfico 1: Umidade Real (P1) vs. Umidade Estimada",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        c1_title.pack(anchor="w", padx=12, pady=(8, 2))

        self.canvas_actual_pred = MatplotlibCanvas(card1, figsize=(4.8, 3.6), show_toolbar=True)
        self.canvas_actual_pred.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # Gráfico 2: Resíduos por Amostra
        card2 = ctk.CTkFrame(charts_row, fg_color=COLOR_CARD_BG, corner_radius=8)
        card2.pack(side="right", fill="both", expand=True, padx=(6, 0))

        c2_title = ctk.CTkLabel(
            card2,
            text="Gráfico 2: Distribuição de Resíduos por Amostra (% Umidade)",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        c2_title.pack(anchor="w", padx=12, pady=(8, 2))

        self.canvas_residuals = MatplotlibCanvas(card2, figsize=(4.8, 3.6), show_toolbar=True)
        self.canvas_residuals.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        # Painel Inferior: Seção de Exportação
        export_card = ctk.CTkFrame(content_frame, fg_color=COLOR_CARD_BG, corner_radius=8)
        export_card.pack(fill="x")

        e_title = ctk.CTkLabel(
            export_card,
            text="Exportação de Dados Higienizados e Relatórios de Auditoria",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        e_title.pack(anchor="w", padx=16, pady=(10, 6))

        boxes_row = ctk.CTkFrame(export_card, fg_color="transparent")
        boxes_row.pack(fill="x", padx=16, pady=(0, 12))

        # Caixa Esquerda: Exportar CSV NIRControl
        left_box = ctk.CTkFrame(boxes_row, fg_color="#F8FAFC", corner_radius=6)
        left_box.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)

        ctk.CTkLabel(left_box, text="Exportar CSV para o NIRControl", font=FONT_BODY_BOLD, text_color=COLOR_NAVY_DARK).pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(left_box, text="Gera CSV no formato nativo do sensor NIROne (EDIT/Cefem)", font=FONT_CAPTION, text_color=COLOR_TEXT_MUTED).pack(anchor="w", padx=10, pady=(0, 6))

        self.export_mode_combo = ctk.CTkComboBox(
            left_box,
            values=[
                "Todas as leituras válidas (ativas)",
                "Média consolidada por amostra",
                "Leitura mais próxima do centroide",
            ],
            width=280,
            font=FONT_BODY,
        )
        self.export_mode_combo.pack(anchor="w", padx=10, pady=(0, 8))

        btn_exp_nir = ctk.CTkButton(
            left_box,
            text="💾 Salvar CSV NIRControl...",
            fg_color=COLOR_CYAN,
            hover_color=COLOR_NAVY_DARK,
            font=FONT_BODY_BOLD,
            command=self._export_nir_csv,
        )
        btn_exp_nir.pack(anchor="w", padx=10, pady=(0, 10))

        # Caixa Direita: Exportar Relatório de Auditoria
        right_box = ctk.CTkFrame(boxes_row, fg_color="#F8FAFC", corner_radius=6)
        right_box.pack(side="right", fill="both", expand=True, padx=(8, 0), pady=4)

        ctk.CTkLabel(right_box, text="Exportar Relatório de Auditoria e Curadoria", font=FONT_BODY_BOLD, text_color=COLOR_NAVY_DARK).pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(right_box, text="Rastreabilidade completa com justificativas e log de exclusões", font=FONT_CAPTION, text_color=COLOR_TEXT_MUTED).pack(anchor="w", padx=10, pady=(0, 8))

        audit_btn_row = ctk.CTkFrame(right_box, fg_color="transparent")
        audit_btn_row.pack(anchor="w", padx=10, pady=(0, 10))

        btn_audit_excel = ctk.CTkButton(
            audit_btn_row,
            text="📊 Relatório Excel (.xlsx)",
            fg_color="#059669",
            hover_color="#047857",
            font=FONT_BODY_BOLD,
            command=self._export_audit_excel,
        )
        btn_audit_excel.pack(side="left", padx=(0, 8))

        btn_audit_csv = ctk.CTkButton(
            audit_btn_row,
            text="📄 Relatório CSV (.csv)",
            fg_color="#475569",
            hover_color="#1E293B",
            font=FONT_BODY_BOLD,
            command=self._export_audit_csv,
        )
        btn_audit_csv.pack(side="left")

    def refresh_view(self):
        """Atualiza a renderização de ambos os gráficos diagnósticos."""
        m_res = self.state.model_result
        if not m_res or len(m_res.y_actual) < 3:
            return

        self._plot_actual_vs_predicted(m_res)
        self._plot_residuals(m_res)

    def _plot_actual_vs_predicted(self, m_res):
        """Gráfico 1: Real vs Estimado com linha de identidade y=x e rótulos de amostras."""
        fig = self.canvas_actual_pred.figure
        fig.clf()
        ax = fig.add_subplot(111)

        y_act = m_res.y_actual
        y_pred = m_res.y_pred
        sample_ids = m_res.sample_ids

        # Identifica amostras que são outliers
        outlier_sids = {r.sample_id for r in self.state.inter_results if r.is_outlier}

        # Linha de identidade y = x
        min_val = min(float(np.min(y_act)), float(np.min(y_pred))) - 0.5
        max_val = max(float(np.max(y_act)), float(np.max(y_pred))) + 0.5
        ax.plot([min_val, max_val], [min_val, max_val], "k--", alpha=0.5, label="Identidade (y = x)", linewidth=1.5)

        # Linha de tendência ajustada
        if np.std(y_pred) > 1e-9:
            slope, intercept = np.polyfit(y_pred, y_act, 1)
            x_line = np.linspace(min_val, max_val, 50)
            ax.plot(x_line, slope * x_line + intercept, color="#0088CC", alpha=0.7, label=f"Ajuste (m={slope:.2f})", linewidth=1.2)

        # Plot dos pontos normais e outliers
        normal_x, normal_y, normal_ids = [], [], []
        outlier_x, outlier_y, outlier_ids = [], [], []

        for i, sid in enumerate(sample_ids):
            if sid in outlier_sids:
                outlier_x.append(y_pred[i])
                outlier_y.append(y_act[i])
                outlier_ids.append(sid)
            else:
                normal_x.append(y_pred[i])
                normal_y.append(y_act[i])
                normal_ids.append(sid)

        if normal_x:
            ax.scatter(normal_x, normal_y, color="#0284C7", edgecolor="#0F2C59", s=45, alpha=0.85, label="Amostras Calibradas", zorder=3)
            for x, y, sid in zip(normal_x, normal_y, normal_ids):
                ax.annotate(sid, (x, y), textcoords="offset points", xytext=(4, 4), fontsize=7.5, color="#1E293B", fontfamily="Segoe UI")

        if outlier_x:
            ax.scatter(outlier_x, outlier_y, color="#DC2626", edgecolor="#7F1D1D", s=65, marker="^", label="Outliers Sinalizados", zorder=4)
            for x, y, sid in zip(outlier_x, outlier_y, outlier_ids):
                ax.annotate(f"{sid}*", (x, y), textcoords="offset points", xytext=(4, 4), fontsize=8, fontweight="bold", color="#DC2626", fontfamily="Segoe UI")

        m = m_res.metrics
        info_text = f"R² = {m.r2:.4f}\nR²cv = {m.r2_cv:.4f}\nRMSE = {m.rmse:.3f}%\nRMSECV = {m.rmsecv:.3f}%"
        ax.text(
            0.05,
            0.95,
            info_text,
            transform=ax.transAxes,
            fontsize=8.5,
            fontfamily="Segoe UI",
            verticalalignment="top",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFFFFF", edgecolor="#CBD5E1", alpha=0.9),
        )

        ax.set_xlim(min_val, max_val)
        ax.set_ylim(min_val, max_val)
        ax.set_xlabel("Umidade Estimada NIR (%)", fontfamily="Segoe UI", fontsize=9.5, fontweight="bold", color="#1E293B")
        ax.set_ylabel("Umidade Real Laboratório P1 (%)", fontfamily="Segoe UI", fontsize=9.5, fontweight="bold", color="#1E293B")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8)
        fig.tight_layout()
        self.canvas_actual_pred.draw()

    def _plot_residuals(self, m_res):
        """Gráfico 2: Resíduos por amostra com faixas de controle ±1% e ±2%."""
        fig = self.canvas_residuals.figure
        fig.clf()
        ax = fig.add_subplot(111)

        residuals = m_res.residuals
        sample_ids = m_res.sample_ids
        x_indices = np.arange(len(sample_ids))

        outlier_sids = {r.sample_id for r in self.state.inter_results if r.is_outlier}
        bar_colors = ["#DC2626" if sid in outlier_sids else "#0088CC" for sid in sample_ids]

        # Linha zero e faixas de tolerância
        ax.axhline(0, color="#0F2C59", linestyle="-", linewidth=1.2)
        ax.axhline(1.0, color="#F59E0B", linestyle="--", linewidth=1.0, alpha=0.7, label="±1.0% Tolerância")
        ax.axhline(-1.0, color="#F59E0B", linestyle="--", linewidth=1.0, alpha=0.7)
        ax.axhline(2.0, color="#DC2626", linestyle=":", linewidth=1.0, alpha=0.7, label="±2.0% Limite Crítico")
        ax.axhline(-2.0, color="#DC2626", linestyle=":", linewidth=1.0, alpha=0.7)

        # Barras de resíduos
        ax.bar(x_indices, residuals, color=bar_colors, width=0.6, alpha=0.85, zorder=3)

        ax.set_xticks(x_indices)
        ax.set_xticklabels(sample_ids, rotation=45, ha="right", fontfamily="Segoe UI", fontsize=8)
        ax.set_xlabel("Amostras", fontfamily="Segoe UI", fontsize=9.5, fontweight="bold", color="#1E293B")
        ax.set_ylabel("Resíduo = Real - Estimado (% P1)", fontfamily="Segoe UI", fontsize=9.5, fontweight="bold", color="#1E293B")
        ax.grid(True, linestyle=":", alpha=0.6, axis="y")
        ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8)
        fig.tight_layout()
        self.canvas_residuals.draw()

    def _export_nir_csv(self):
        choice = self.export_mode_combo.get()
        if "Todas as leituras" in choice:
            mode = "all_valid"
            def_name = "calibration_valid_readings.csv"
        elif "Média consolidada" in choice:
            mode = "mean_consolidated"
            def_name = "calibration_sample_means.csv"
        else:
            mode = "centroid_closest"
            def_name = "calibration_centroids.csv"

        filepath = filedialog.asksaveasfilename(
            title="Salvar CSV Compatível com NIRControl",
            initialfile=def_name,
            filetypes=[("Arquivo CSV NIRControl", "*.csv")],
            defaultextension=".csv",
        )
        if not filepath:
            return

        try:
            n_rows = export_clean_nir_csv(
                readings=self.state.readings,
                filepath=filepath,
                mode=mode,
                intra_results=self.state.intra_results,
            )
            messagebox.showinfo(
                "Exportação Concluída",
                f"Arquivo exportado com sucesso no formato NIRControl!\n\n"
                f"Modo: {choice}\n"
                f"Linhas exportadas: {n_rows}\n"
                f"Destino: {filepath}",
            )
        except Exception as err:
            messagebox.showerror("Erro na Exportação", f"Falha ao exportar CSV: {err}")

    def _export_audit_excel(self):
        filepath = filedialog.asksaveasfilename(
            title="Salvar Relatório de Auditoria Excel",
            initialfile="relatorio_auditoria_nir.xlsx",
            filetypes=[("Planilha Excel", "*.xlsx")],
            defaultextension=".xlsx",
        )
        if not filepath:
            return

        try:
            metrics = self.state.model_result.metrics if self.state.model_result else None
            export_audit_report(
                readings=self.state.readings,
                filepath=filepath,
                metrics=metrics,
                inter_results=self.state.inter_results,
                intra_results=self.state.intra_results,
            )
            messagebox.showinfo(
                "Auditoria Salva",
                f"Relatório de Auditoria Excel salvo com sucesso!\n\n"
                f"Abas geradas:\n"
                f"- Resumo da Calibração\n"
                f"- Log de Auditoria com Justificativas\n"
                f"- Diagnóstico Inter-Amostras\n\n"
                f"Destino: {filepath}",
            )
        except Exception as err:
            messagebox.showerror("Erro na Exportação", f"Falha ao gerar Excel: {err}")

    def _export_audit_csv(self):
        filepath = filedialog.asksaveasfilename(
            title="Salvar Relatório de Auditoria CSV",
            initialfile="relatorio_auditoria_nir.csv",
            filetypes=[("Arquivo CSV UTF-8", "*.csv")],
            defaultextension=".csv",
        )
        if not filepath:
            return

        try:
            metrics = self.state.model_result.metrics if self.state.model_result else None
            export_audit_report(
                readings=self.state.readings,
                filepath=filepath,
                metrics=metrics,
                inter_results=self.state.inter_results,
                intra_results=self.state.intra_results,
            )
            messagebox.showinfo(
                "Auditoria Salva",
                f"Relatório de Auditoria CSV salvo com sucesso!\n\nDestino: {filepath}",
            )
        except Exception as err:
            messagebox.showerror("Erro na Exportação", f"Falha ao gerar CSV: {err}")
