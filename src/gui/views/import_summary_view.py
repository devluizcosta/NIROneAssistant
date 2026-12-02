"""Aba 1: Importação de arquivo CSV do NIRControl e Resumo das Amostras."""

from tkinter import filedialog, ttk
import customtkinter as ctk
import pandas as pd

from src.gui.app_state import AppState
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


class ImportSummaryView(ctk.CTkFrame):
    """Visualização da importação do CSV e tabela resumo das amostras."""

    def __init__(self, master, state: AppState, on_sample_selected_cb=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.state = state
        self.on_sample_selected_cb = on_sample_selected_cb
        self.state.register_listener(self.refresh_view)

        self._build_ui()

    def _build_ui(self):
        # Cabeçalho de ações e carregamento
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        header_frame.pack(fill="x", padx=16, pady=(16, 8))

        top_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=12)

        title_lbl = ctk.CTkLabel(
            top_row,
            text="Importação e Resumo de Amostras NIR",
            font=FONT_TITLE,
            text_color=COLOR_NAVY_DARK,
        )
        title_lbl.pack(side="left")

        btn_box = ctk.CTkFrame(top_row, fg_color="transparent")
        btn_box.pack(side="right")

        load_sample_btn = ctk.CTkButton(
            btn_box,
            text="Carregar calibration.csv",
            fg_color="#64748B",
            hover_color=COLOR_NAVY_DARK,
            font=FONT_BODY_BOLD,
            command=self._load_default_sample,
        )
        load_sample_btn.pack(side="left", padx=(0, 8))

        load_file_btn = ctk.CTkButton(
            btn_box,
            text="📁 Selecionar Arquivo CSV...",
            fg_color=COLOR_CYAN,
            hover_color=COLOR_NAVY_DARK,
            font=FONT_BODY_BOLD,
            command=self._choose_file,
        )
        load_file_btn.pack(side="left")

        # Linha informativa do arquivo atual
        self.file_info_lbl = ctk.CTkLabel(
            header_frame,
            text="Nenhum arquivo carregado. Clique em 'Selecionar Arquivo CSV' para iniciar.",
            font=FONT_CAPTION,
            text_color=COLOR_TEXT_MUTED,
        )
        self.file_info_lbl.pack(anchor="w", padx=16, pady=(0, 10))

        # Cards de Indicadores Rápidos (KPIs)
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.pack(fill="x", padx=16, pady=6)

        self.card_samples = self._create_kpi_card(kpi_row, "Total de Amostras", "--", "Amostras químicas")
        self.card_samples.pack(side="left", fill="both", expand=True, padx=(0, 6))

        self.card_readings = self._create_kpi_card(kpi_row, "Total de Leituras", "--", "Espectros coletados")
        self.card_readings.pack(side="left", fill="both", expand=True, padx=6)

        self.card_moisture = self._create_kpi_card(kpi_row, "Faixa de Umidade (P1)", "--", "Referência analítica")
        self.card_moisture.pack(side="left", fill="both", expand=True, padx=6)

        self.card_status = self._create_kpi_card(kpi_row, "Validação de Referência", "--", "Consistência de P1")
        self.card_status.pack(side="left", fill="both", expand=True, padx=(6, 0))

        # Painel da Tabela de Amostras
        table_container = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        table_container.pack(fill="both", expand=True, padx=16, pady=(8, 16))

        # Barra de ferramentas da tabela (busca e contagem)
        filter_row = ctk.CTkFrame(table_container, fg_color="transparent")
        filter_row.pack(fill="x", padx=12, pady=(10, 6))

        table_title = ctk.CTkLabel(filter_row, text="Amostras Consolidadas", font=FONT_SUBTITLE, text_color=COLOR_NAVY_DARK)
        table_title.pack(side="left")

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._filter_table())
        search_entry = ctk.CTkEntry(
            filter_row,
            placeholder_text="Buscar amostra (ex: S2, SX)...",
            textvariable=self.search_var,
            width=220,
        )
        search_entry.pack(side="right")

        # Treeview ttk customizado para tabela de dados
        tree_frame = ctk.CTkFrame(table_container, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "NIR.Treeview",
            background="#FFFFFF",
            foreground=COLOR_TEXT_MAIN,
            fieldbackground="#FFFFFF",
            rowheight=26,
            font=("Segoe UI", 10),
        )
        style.configure(
            "NIR.Treeview.Heading",
            background="#F1F5F9",
            foreground=COLOR_NAVY_DARK,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
        )
        style.map("NIR.Treeview", background=[("selected", COLOR_CYAN)], foreground=[("selected", "#FFFFFF")])

        cols = (
            "sample_id",
            "count",
            "gain",
            "p1_ref",
            "f1_mean",
            "f2_mean",
            "f3_mean",
            "f4_mean",
            "f_max_cv",
            "stability",
            "validation",
        )
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", style="NIR.Treeview")

        col_configs = [
            ("sample_id", "Amostra", 85, "center"),
            ("count", "Leituras", 70, "center"),
            ("gain", "Ganho", 70, "center"),
            ("p1_ref", "Umidade P1 (%)", 110, "center"),
            ("f1_mean", "F1 Médio", 85, "center"),
            ("f2_mean", "F2 Médio", 85, "center"),
            ("f3_mean", "F3 Médio", 85, "center"),
            ("f4_mean", "F4 Médio", 85, "center"),
            ("f_max_cv", "CV Óptico (%)", 95, "center"),
            ("stability", "Estabilidade", 150, "center"),
            ("validation", "Status P1", 170, "center"),
        ]

        for col_id, title, width, align in col_configs:
            self.tree.heading(col_id, text=title)
            self.tree.column(col_id, width=width, anchor=align)

        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        h_scroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self._on_double_click)

    def _create_kpi_card(self, parent, title: str, initial_val: str, subtitle: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_BG, corner_radius=8)
        t_lbl = ctk.CTkLabel(card, text=title, font=FONT_CAPTION, text_color=COLOR_TEXT_MUTED)
        t_lbl.pack(anchor="w", padx=12, pady=(10, 0))

        v_lbl = ctk.CTkLabel(card, text=initial_val, font=FONT_KPI_VAL, text_color=COLOR_NAVY_DARK)
        v_lbl.pack(anchor="w", padx=12, pady=(2, 0))

        s_lbl = ctk.CTkLabel(card, text=subtitle, font=FONT_CAPTION, text_color=COLOR_TEXT_MUTED)
        s_lbl.pack(anchor="w", padx=12, pady=(0, 10))

        card.val_label = v_lbl  # type: ignore
        card.sub_label = s_lbl  # type: ignore
        return card

    def _choose_file(self):
        filename = filedialog.askopenfilename(
            title="Selecione o arquivo CSV do NIRControl",
            filetypes=[("Arquivos CSV", "*.csv"), ("Todos os Arquivos", "*.*")],
        )
        if filename:
            try:
                self.state.load_file(filename)
            except Exception as err:
                self.file_info_lbl.configure(text=f"❌ Erro ao abrir arquivo: {err}", text_color=COLOR_DANGER)

    def _load_default_sample(self):
        default_path = "data/calibration.csv"
        try:
            self.state.load_file(default_path)
        except Exception as err:
            self.file_info_lbl.configure(text=f"❌ Erro ao abrir data/calibration.csv: {err}", text_color=COLOR_DANGER)

    def refresh_view(self):
        """Atualiza a tabela e os cartões de indicadores."""
        res = self.state.load_result
        if not res:
            return

        # Atualiza linha informativa
        n_lines = len(res.df_raw)
        self.file_info_lbl.configure(
            text=f"📄 {res.file_path}  |  {n_lines} linhas brutas  |  Encoding: {res.encoding_used}",
            text_color=COLOR_TEXT_MUTED,
        )

        # Atualiza KPIs
        total_samples = len(res.summary_df)
        total_readings = len(res.readings)
        p1_min = res.df_raw["p1"].min()
        p1_max = res.df_raw["p1"].max()

        self.card_samples.val_label.configure(text=str(total_samples))  # type: ignore
        self.card_readings.val_label.configure(text=str(total_readings))  # type: ignore
        self.card_moisture.val_label.configure(text=f"{p1_min:.2f}% a {p1_max:.2f}%")  # type: ignore

        if res.has_inconsistencies:
            inconsistent_samples = [
                s for s, v in res.samples_validation.items() if not v.is_p1_consistent
            ]
            self.card_status.val_label.configure(text=f"⚠️ {len(inconsistent_samples)} Divergentes", text_color=COLOR_WARNING)  # type: ignore
            self.card_status.sub_label.configure(text=f"Amostras: {', '.join(inconsistent_samples[:4])}")  # type: ignore
        else:
            self.card_status.val_label.configure(text="✅ Consistente", text_color=COLOR_SUCCESS)  # type: ignore
            self.card_status.sub_label.configure(text="P1 uniforme em todas amostras")  # type: ignore

        self._filter_table()

    def _filter_table(self):
        """Filtra e preenche a tabela conforme termo de busca."""
        res = self.state.load_result
        if not res:
            return

        query = self.search_var.get().strip().upper()
        self.tree.delete(*self.tree.get_children())

        for _, row in res.summary_df.iterrows():
            sid = str(row["sample_id"])
            if query and query not in sid.upper():
                continue

            vals = (
                sid,
                row["readings_count"],
                f"{row['gain']:.1f}",
                f"{row['p1_ref']:.3f}",
                f"{row['f1_mean']:.4f}",
                f"{row['f2_mean']:.4f}",
                f"{row['f3_mean']:.4f}",
                f"{row['f4_mean']:.4f}",
                f"{row['f_max_cv_pct']:.2f}%",
                row["stability_status"],
                row["validation_status"],
            )
            self.tree.insert("", "end", values=vals)

    def _on_double_click(self, event):
        selected_item = self.tree.focus()
        if not selected_item:
            return
        vals = self.tree.item(selected_item, "values")
        if vals and self.on_sample_selected_cb:
            sample_id = vals[0]
            self.on_sample_selected_cb(sample_id)
