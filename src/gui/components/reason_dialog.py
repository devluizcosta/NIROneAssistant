"""Diálogo modal para captura obrigatória de justificativa técnica de exclusão."""

from typing import Optional
import customtkinter as ctk
from src.gui.theme import (
    COLOR_CYAN,
    COLOR_NAVY_DARK,
    COLOR_TEXT_MAIN,
    COLOR_TEXT_MUTED,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SUBTITLE,
)


class ReasonDialog(ctk.CTkToplevel):
    """Janela modal para registrar o motivo de descarte de leitura ou amostra."""

    PRESETS = [
        "Operador mexeu o suporte de amostra durante as leituras",
        "Pico óptico discrepante (possível heterogeneidade na superfície)",
        "Referência de laboratório (P1) suspeita / divergente",
        "Sensibilidade de ganho inadequada / saturação óptica",
        "Bolha de ar / compactação irregular da areia no recipiente",
        "Outro motivo técnico específico",
    ]

    def __init__(self, parent, target_label: str = "leitura"):
        super().__init__(parent)
        self.target_label = target_label
        self.result_reason: Optional[str] = None

        self.title("Justificativa de Exclusão (Auditoria)")
        self.geometry("520x340")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # Centraliza a janela sobre o pai
        self.update_idletasks()
        try:
            x = parent.winfo_rootx() + (parent.winfo_width() // 2) - 260
            y = parent.winfo_rooty() + (parent.winfo_height() // 2) - 170
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass

        self._build_ui()

    def _build_ui(self):
        container = ctk.CTkFrame(self, fg_color="transparent", corner_radius=10)
        container.pack(fill="both", expand=True, padx=20, pady=16)

        title_lbl = ctk.CTkLabel(
            container,
            text=f"Exclusão de {self.target_label}",
            font=FONT_SUBTITLE,
            text_color=COLOR_NAVY_DARK,
        )
        title_lbl.pack(anchor="w", pady=(0, 4))

        sub_lbl = ctk.CTkLabel(
            container,
            text="Para fins de rastreabilidade e auditoria analítica, registre o motivo técnico:",
            font=FONT_BODY,
            text_color=COLOR_TEXT_MUTED,
            wraplength=480,
            justify="left",
        )
        sub_lbl.pack(anchor="w", pady=(0, 10))

        # Dropdown de sugestões rápidas
        preset_lbl = ctk.CTkLabel(container, text="Sugestões de justificativa padrão:", font=FONT_BODY_BOLD)
        preset_lbl.pack(anchor="w", pady=(0, 2))

        self.preset_combo = ctk.CTkComboBox(
            container,
            values=self.PRESETS,
            command=self._on_preset_select,
            width=460,
        )
        self.preset_combo.pack(fill="x", pady=(0, 10))

        # Campo de texto editável
        text_lbl = ctk.CTkLabel(container, text="Observação técnica registrada:", font=FONT_BODY_BOLD)
        text_lbl.pack(anchor="w", pady=(0, 2))

        self.textbox = ctk.CTkTextbox(container, height=75, font=FONT_BODY)
        self.textbox.pack(fill="x", pady=(0, 14))
        self.textbox.insert("1.0", self.PRESETS[0])

        # Botões Confirmar e Cancelar
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x")

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            fg_color="#94A3B8",
            hover_color="#64748B",
            width=110,
            command=self._on_cancel,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        confirm_btn = ctk.CTkButton(
            btn_frame,
            text="Confirmar Exclusão",
            fg_color=COLOR_CYAN,
            hover_color=COLOR_NAVY_DARK,
            width=160,
            command=self._on_confirm,
        )
        confirm_btn.pack(side="right")

    def _on_preset_select(self, choice: str):
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", choice)

    def _on_confirm(self):
        text = self.textbox.get("1.0", "end").strip()
        if not text:
            text = "Exclusão manual realizada pelo operador"
        self.result_reason = text
        self.grab_release()
        self.destroy()

    def _on_cancel(self):
        self.result_reason = None
        self.grab_release()
        self.destroy()


def ask_exclusion_reason(parent, target_label: str = "leitura") -> Optional[str]:
    """Exibe o diálogo modal e retorna a justificativa ou None se cancelado."""
    dialog = ReasonDialog(parent, target_label=target_label)
    parent.wait_window(dialog)
    return dialog.result_reason
