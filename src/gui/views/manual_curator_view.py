"""Aba 3: Inspeção e Curadoria Manual Auditável com Recálculo em Tempo Real."""

from tkinter import messagebox, ttk
import customtkinter as ctk

from src.gui.app_state import AppState
from src.gui.components.reason_dialog import ask_exclusion_reason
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
    FONT_KPI_VAL,
    FONT_SUBTITLE,
    FONT_TITLE,
)


class ManualCuratorView(ctk.CTkFrame):
    """Painel de Curadoria Manual com exigência de justificativa e recálculo reativo."""

    def __init__(self, master, state: AppState, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.state = state
        self.selected_sample_id: str = ""
        self.state.register_listener(self.refresh_view)

        self._build_ui()

    def _build_ui(self):
        # Header da Aba
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        header_frame.pack(fill="x", padx=16, pady=(16, 8))

        h_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        h_row.pack(fill="x", padx=16, pady=10)

        title_lbl = ctk.CTkLabel(
            h_row,
            text="Inspeção e Curadoria Manual de Amostras",
            font=FONT_TITLE,
            text_color=COLOR_NAVY_DARK,
        )
        title_lbl.pack(side="left")

        rule_badge = ctk.CTkLabel(
            h_row,
            text="🛡️ Regra de Integridade: Nenhuma amostra é excluída sem intervenção do técnico",
            font=FONT_CAPTION,
            text_color="#047857",
            fg_color="#D1FAE5",
            corner_radius=6,
            padx=8,
            pady=4,
        )
        rule_badge.pack(side="right")

        # Container Principal Dividido (Esquerda: Amostras | Direita: Leituras e Métricas)
        main_content = ctk.CTkFrame(self, fg_color="transparent")
        main_content.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        # Painel Esquerdo: Lista de Amostras
        left_panel = ctk.CTkFrame(main_content, fg_color=COLOR_CARD_BG, corner_radius=8, width=280)
        left_panel.pack(side="left", fill="both", padx=(0, 8))
        left_panel.pack_propagate(False)

        left_header = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_header.pack(fill="x", padx=12, pady=(10, 6))

        l_title = ctk.CTkLabel(left_header, text="Amostras", font=FONT_SUBTITLE, text_color=COLOR_NAVY_DARK)
        l_title.pack(side="left")

        # Árvore/Lista de Amostras
        tree_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        cols = ("sample_id", "status_active", "p1")
        self.tree_samples = ttk.Treeview(tree_frame, columns=cols, show="headings", style="NIR.Treeview")
        self.tree_samples.heading("sample_id", text="ID")
        self.tree_samples.heading("status_active", text="Ativas")
        self.tree_samples.heading("p1", text="P1 (%)")

        self.tree_samples.column("sample_id", width=65, anchor="center")
        self.tree_samples.column("status_active", width=75, anchor="center")
        self.tree_samples.column("p1", width=80, anchor="center")

        v_scroll_left = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree_samples.yview)
        self.tree_samples.configure(yscrollcommand=v_scroll_left.set)
        self.tree_samples.pack(side="left", fill="both", expand=True)
        v_scroll_left.pack(side="right", fill="y")

        self.tree_samples.bind("<<TreeviewSelect>>", self._on_sample_row_selected)

        # Botões de Ação para Amostra Inteira
        sample_btn_box = ctk.CTkFrame(left_panel, fg_color="transparent")
        sample_btn_box.pack(fill="x", padx=8, pady=(0, 10))

        self.btn_toggle_sample = ctk.CTkButton(
            sample_btn_box,
            text="Desmarcar Toda Amostra",
            fg_color="#EF4444",
            hover_color="#DC2626",
            font=FONT_CAPTION,
            command=self._on_toggle_whole_sample,
        )
        self.btn_toggle_sample.pack(fill="x")

        # Painel Direito: Leituras Individuais (Superior) e Métricas em Tempo Real (Inferior)
        right_panel = ctk.CTkFrame(main_content, fg_color="transparent")
        right_panel.pack(side="right", fill="both", expand=True)

        # Card Superior: Leituras da Amostra Selecionada
        readings_card = ctk.CTkFrame(right_panel, fg_color=COLOR_CARD_BG, corner_radius=8)
        readings_card.pack(fill="both", expand=True, pady=(0, 8))

        r_header = ctk.CTkFrame(readings_card, fg_color="transparent")
        r_header.pack(fill="x", padx=12, pady=(10, 6))

        self.readings_title = ctk.CTkLabel(
            r_header,
            text="Leituras Individuais: Selecione uma amostra",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        self.readings_title.pack(side="left")

        # Container scrollable com as checkboxes de cada leitura
        self.readings_scroll = ctk.CTkScrollableFrame(readings_card, fg_color="transparent")
        self.readings_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Card Inferior: KPIs Quimiométricos em Tempo Real
        kpi_card = ctk.CTkFrame(right_panel, fg_color=COLOR_CARD_BG, corner_radius=8)
        kpi_card.pack(fill="x")

        kpi_header = ctk.CTkFrame(kpi_card, fg_color="transparent")
        kpi_header.pack(fill="x", padx=12, pady=(8, 4))

        k_title = ctk.CTkLabel(
            kpi_header,
            text="Métricas de Calibração Recalculadas em Tempo Real",
            font=FONT_BODY_BOLD,
            text_color=COLOR_NAVY_DARK,
        )
        k_title.pack(side="left")

        self.kpi_counts_lbl = ctk.CTkLabel(
            kpi_header,
            text="31/31 amostras ativas | 338/338 leituras",
            font=FONT_CAPTION,
            text_color=COLOR_TEXT_MUTED,
        )
        self.kpi_counts_lbl.pack(side="right")

        # Grid de métricas
        metrics_grid = ctk.CTkFrame(kpi_card, fg_color="transparent")
        metrics_grid.pack(fill="x", padx=12, pady=(0, 8))

        self.m_r2 = self._create_metric_pill(metrics_grid, "R² Calibração", "--")
        self.m_r2.pack(side="left", fill="both", expand=True, padx=(0, 4))

        self.m_r2_cv = self._create_metric_pill(metrics_grid, "R²cv (LOOCV)", "--")
        self.m_r2_cv.pack(side="left", fill="both", expand=True, padx=4)

        self.m_rmse = self._create_metric_pill(metrics_grid, "RMSE Calibração", "--")
        self.m_rmse.pack(side="left", fill="both", expand=True, padx=4)

        self.m_rmsecv = self._create_metric_pill(metrics_grid, "RMSECV (LOOCV)", "--")
        self.m_rmsecv.pack(side="left", fill="both", expand=True, padx=(4, 0))

        # Fórmula atual
        self.formula_lbl = ctk.CTkLabel(
            kpi_card,
            text="Equação: Carregando modelo...",
            font=FONT_CAPTION,
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        self.formula_lbl.pack(fill="x", padx=12, pady=(0, 8))

    def _create_metric_pill(self, parent, label: str, val: str) -> ctk.CTkFrame:
        pill = ctk.CTkFrame(parent, fg_color="#F1F5F9", corner_radius=6)
        lbl = ctk.CTkLabel(pill, text=label, font=FONT_CAPTION, text_color=COLOR_TEXT_MUTED)
        lbl.pack(anchor="center", padx=6, pady=(4, 0))

        val_lbl = ctk.CTkLabel(pill, text=val, font=FONT_KPI_VAL, text_color=COLOR_NAVY_DARK)
        val_lbl.pack(anchor="center", padx=6, pady=(0, 4))

        pill.val_label = val_lbl  # type: ignore
        return pill

    def select_sample(self, sample_id: str):
        """Seleciona programaticamente uma amostra."""
        self.selected_sample_id = sample_id
        self._populate_readings_list(sample_id)
        # Seleciona na árvore
        for item in self.tree_samples.get_children():
            if self.tree_samples.item(item, "values")[0] == sample_id:
                self.tree_samples.selection_set(item)
                self.tree_samples.focus(item)
                break

    def refresh_view(self):
        """Atualiza a lista de amostras e os KPIs em tempo real."""
        if not self.state.readings_by_sample:
            return

        # Guarda seleção atual
        selected_id = self.selected_sample_id

        # Atualiza lista de amostras
        self.tree_samples.delete(*self.tree_samples.get_children())
        for sid, group in self.state.readings_by_sample.items():
            total = len(group)
            active = sum(1 for r in group if r.is_active)
            p1_val = group[0].p1 if group else 0.0

            # Badge se tiver outlier sinalizado
            has_outlier = any(r.is_intra_outlier for r in group)
            badge = "⚠️ " if has_outlier else ""

            item_id = self.tree_samples.insert(
                "",
                "end",
                values=(f"{badge}{sid}", f"{active}/{total}", f"{p1_val:.2f}%"),
            )
            if sid == selected_id:
                self.tree_samples.selection_set(item_id)

        # Se nenhuma amostra estava selecionada, seleciona a primeira
        if not selected_id and self.state.readings_by_sample:
            first_sid = list(self.state.readings_by_sample.keys())[0]
            self.select_sample(first_sid)
        elif selected_id:
            self._populate_readings_list(selected_id)

        # Atualiza métricas em tempo real
        self._update_kpis()

    def _update_kpis(self):
        """Atualiza os valores numéricos dos KPIs quimiométricos."""
        m_res = self.state.model_result
        if not m_res:
            self.m_r2.val_label.configure(text="--")  # type: ignore
            self.m_r2_cv.val_label.configure(text="--")  # type: ignore
            self.m_rmse.val_label.configure(text="--")  # type: ignore
            self.m_rmsecv.val_label.configure(text="--")  # type: ignore
            self.formula_lbl.configure(text="Modelo não ajustado.")
            return

        m = m_res.metrics
        self.m_r2.val_label.configure(text=f"{m.r2:.4f}")  # type: ignore
        self.m_r2_cv.val_label.configure(text=f"{m.r2_cv:.4f}")  # type: ignore
        self.m_rmse.val_label.configure(text=f"{m.rmse:.3f}%")  # type: ignore
        self.m_rmsecv.val_label.configure(text=f"{m.rmsecv:.3f}%")  # type: ignore
        self.formula_lbl.configure(text=f"Fórmula: {m.formula_str}")

        total_samples = len(self.state.readings_by_sample)
        active_samples = m.n_samples
        total_readings = len(self.state.readings)
        active_readings = m.n_readings

        self.kpi_counts_lbl.configure(
            text=f"{active_samples}/{total_samples} amostras ativas | {active_readings}/{total_readings} leituras ativas"
        )

    def _on_sample_row_selected(self, event):
        selected_item = self.tree_samples.focus()
        if not selected_item:
            return
        vals = self.tree_samples.item(selected_item, "values")
        if vals:
            raw_sid = vals[0].replace("⚠️ ", "").strip()
            self.selected_sample_id = raw_sid
            self._populate_readings_list(raw_sid)

    def _populate_readings_list(self, sample_id: str):
        """Preenche o painel de checkboxes com as leituras individuais da amostra."""
        group = self.state.readings_by_sample.get(sample_id, [])
        self.readings_title.configure(text=f"Leituras da Amostra: {sample_id} ({len(group)} leituras coletadas)")

        # Limpa widgets anteriores
        for widget in self.readings_scroll.winfo_children():
            widget.destroy()

        if not group:
            return

        is_all_active = all(r.is_active for r in group)
        if is_all_active:
            self.btn_toggle_sample.configure(
                text="Desmarcar Toda Amostra",
                fg_color="#EF4444",
                hover_color="#DC2626",
            )
        else:
            self.btn_toggle_sample.configure(
                text="Restaurar Toda Amostra",
                fg_color=COLOR_SUCCESS,
                hover_color="#059669",
            )

        # Cabeçalho da lista de leituras
        header_row = ctk.CTkFrame(self.readings_scroll, fg_color="#F1F5F9", corner_radius=6)
        header_row.pack(fill="x", pady=(0, 4), padx=2)

        ctk.CTkLabel(header_row, text="Ativa?", width=60, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="Leitura", width=80, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="F1", width=65, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="F2", width=65, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="F3", width=65, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="F4", width=65, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="Status Outlier", width=110, font=FONT_BODY_BOLD).pack(side="left", padx=4)
        ctk.CTkLabel(header_row, text="Motivo/Justificativa do Técnico", font=FONT_BODY_BOLD).pack(side="left", fill="x", expand=True, padx=4)

        for r in group:
            row_frame = ctk.CTkFrame(self.readings_scroll, fg_color="#FFFFFF" if r.is_active else "#FEE2E2", corner_radius=6)
            row_frame.pack(fill="x", pady=2, padx=2)

            cb_var = ctk.BooleanVar(value=r.is_active)

            def make_toggle_handler(reading=r, var=cb_var):
                return lambda: self._on_checkbox_toggled(reading, var)

            cb = ctk.CTkCheckBox(
                row_frame,
                text="",
                variable=cb_var,
                command=make_toggle_handler(),
                width=30,
                checkbox_width=20,
                checkbox_height=20,
                fg_color=COLOR_CYAN,
            )
            cb.pack(side="left", padx=(10, 4), pady=4)

            # Nome
            ctk.CTkLabel(row_frame, text=r.nom, width=80, font=FONT_BODY).pack(side="left", padx=4)
            # Filtros
            ctk.CTkLabel(row_frame, text=f"{r.f1:.4f}", width=65, font=FONT_CAPTION).pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=f"{r.f2:.4f}", width=65, font=FONT_CAPTION).pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=f"{r.f3:.4f}", width=65, font=FONT_CAPTION).pack(side="left", padx=4)
            ctk.CTkLabel(row_frame, text=f"{r.f4:.4f}", width=65, font=FONT_CAPTION).pack(side="left", padx=4)

            # Badge de outlier
            if r.is_intra_outlier:
                st_color = COLOR_DANGER
                st_text = "⚠️ Outlier MAD"
            else:
                st_color = COLOR_SUCCESS
                st_text = "✅ Normal"

            ctk.CTkLabel(row_frame, text=st_text, width=110, font=FONT_CAPTION, text_color=st_color).pack(side="left", padx=4)

            # Justificativa
            reason_text = r.exclusion_reason if not r.is_active else "(Leitura ativa)"
            r_lbl = ctk.CTkLabel(
                row_frame,
                text=reason_text,
                font=FONT_CAPTION,
                text_color=COLOR_TEXT_MUTED if r.is_active else COLOR_DANGER,
                anchor="w",
            )
            r_lbl.pack(side="left", fill="x", expand=True, padx=4)

    def _on_checkbox_toggled(self, reading, var: ctk.BooleanVar):
        """Ao desmarcar, abre modal de justificativa obrigatória."""
        new_state = var.get()

        if not new_state:
            # Usuário desmarcou a leitura -> Exige justificativa
            reason = ask_exclusion_reason(self, target_label=f"leitura {reading.nom}")
            if reason is None:
                # Cancelado: restaura checkbox
                var.set(True)
                return
            self.state.set_reading_active(reading.nom, is_active=False, reason=reason)
        else:
            # Reativou leitura
            self.state.set_reading_active(reading.nom, is_active=True, reason="")

    def _on_toggle_whole_sample(self):
        """Desmarca ou restaura todas as leituras da amostra selecionada."""
        if not self.selected_sample_id:
            return

        group = self.state.readings_by_sample.get(self.selected_sample_id, [])
        if not group:
            return

        is_all_active = all(r.is_active for r in group)

        if is_all_active:
            # Solicita justificativa para exclusão da amostra inteira
            reason = ask_exclusion_reason(self, target_label=f"amostra inteira {self.selected_sample_id}")
            if reason is None:
                return
            self.state.set_sample_active(self.selected_sample_id, is_active=False, reason=reason)
        else:
            # Restaura amostra inteira
            self.state.set_sample_active(self.selected_sample_id, is_active=True, reason="")
