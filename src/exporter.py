"""Módulo de exportação de dados higienizados e relatórios de auditoria.

Suporta:
1. Exportação no formato padrão do NIRControl (EDIT/Cefem):
   - Todas as leituras válidas (ativas)
   - Média consolidada por amostra
   - Leitura mais próxima do centroide da amostra
2. Exportação de Relatório de Auditoria e Curadoria em CSV e Excel (.xlsx).
"""

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Literal, Optional, Union
import numpy as np
import pandas as pd

from src.loader import Reading
from src.outlier_detector import IntraOutlierResult, InterOutlierResult
from src.regression import CalibrationMetrics

ExportMode = Literal["all_valid", "mean_consolidated", "centroid_closest"]


def export_clean_nir_csv(
    readings: List[Reading],
    filepath: Union[str, Path],
    mode: ExportMode = "all_valid",
    intra_results: Optional[List[IntraOutlierResult]] = None,
) -> int:
    """Exporta arquivo CSV limpo no formato exato esperado pelo NIRControl.

    Args:
        readings: Lista de leituras espectrais.
        filepath: Caminho do arquivo de saída.
        mode: 'all_valid' (todas leituras ativas),
              'mean_consolidated' (média dos filtros por amostra ativa),
              'centroid_closest' (leitura mais representativa/central de cada amostra).
        intra_results: Resultados intra-amostra (necessário para modo 'centroid_closest').

    Returns:
        Número de linhas de dados exportadas.
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    header = "N°Ech;nom;date;produit;F1;F2;F3;F4;C1;P1;C2;P2;C3;P3;C4;P4;Gain"
    lines: List[str] = [header, ""]

    active_readings = [r for r in readings if r.is_active]

    if mode == "all_valid":
        for r in active_readings:
            line = (
                f"{r.ech_num},{r.nom},{r.date},{r.produit},"
                f"{r.f1:.5f},{r.f2:.5f},{r.f3:.5f},{r.f4:.5f},"
                f"{r.c1:.5f},{r.p1:.3f},{r.gain:.1f},"
            )
            lines.append(line)

    elif mode == "mean_consolidated":
        # Agrupa por sample_id e calcula média dos filtros
        df_active = pd.DataFrame(
            [
                {
                    "ech_num": r.ech_num,
                    "sample_id": r.sample_id,
                    "date": r.date,
                    "produit": r.produit,
                    "f1": r.f1,
                    "f2": r.f2,
                    "f3": r.f3,
                    "f4": r.f4,
                    "c1": r.c1,
                    "p1": r.p1,
                    "gain": r.gain,
                }
                for r in active_readings
            ]
        )

        if not df_active.empty:
            grouped = df_active.groupby("sample_id", sort=False)
            ech_counter = 1
            for sid, group in grouped:
                first = group.iloc[0]
                f1_mean = float(group["f1"].mean())
                f2_mean = float(group["f2"].mean())
                f3_mean = float(group["f3"].mean())
                f4_mean = float(group["f4"].mean())
                c1_mean = float(group["c1"].mean())
                p1_val = float(first["p1"])
                gain_val = float(first["gain"])
                date_val = str(first["date"])
                prod_val = str(first["produit"])
                nom_mean = f"{sid}_mean"

                line = (
                    f"{ech_counter},{nom_mean},{date_val},{prod_val},"
                    f"{f1_mean:.5f},{f2_mean:.5f},{f3_mean:.5f},{f4_mean:.5f},"
                    f"{c1_mean:.5f},{p1_val:.3f},{gain_val:.1f},"
                )
                lines.append(line)
                ech_counter += 1

    elif mode == "centroid_closest":
        centroid_noms = set()
        if intra_results:
            centroid_noms = {r.nom for r in intra_results if r.is_centroid_closest}

        # Filtra as leituras ativas que são centroides
        exported_samples = set()
        for r in active_readings:
            if (r.nom in centroid_noms or r.sample_id not in exported_samples) and r.sample_id not in exported_samples:
                line = (
                    f"{r.ech_num},{r.nom},{r.date},{r.produit},"
                    f"{r.f1:.5f},{r.f2:.5f},{r.f3:.5f},{r.f4:.5f},"
                    f"{r.c1:.5f},{r.p1:.3f},{r.gain:.1f},"
                )
                lines.append(line)
                exported_samples.add(r.sample_id)

    # Escreve o arquivo no encoding compatível com NIRControl (cp1252)
    content = "\n".join(lines) + "\n"
    with open(path, "w", encoding="cp1252", errors="replace") as f:
        f.write(content)

    return len(lines) - 2  # Total de linhas de dados


def export_audit_report(
    readings: List[Reading],
    filepath: Union[str, Path],
    metrics: Optional[CalibrationMetrics] = None,
    inter_results: Optional[List[InterOutlierResult]] = None,
    intra_results: Optional[List[IntraOutlierResult]] = None,
) -> None:
    """Exporta Relatório de Auditoria completo em CSV ou Excel (.xlsx).

    Args:
        readings: Lista de leituras com status de ativação e motivos registrados.
        filepath: Caminho do arquivo destino (.csv ou .xlsx).
        metrics: Métricas quimiométricas do modelo ajustado.
        inter_results: Resultados inter-amostras de calibração.
        intra_results: Resultados intra-amostra de estabilidade.
    """
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Mapeamentos auxiliares
    intra_map = {r.nom: r for r in (intra_results or [])}
    inter_map = {r.sample_id: r for r in (inter_results or [])}

    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    records = []
    for r in readings:
        intra = intra_map.get(r.nom)
        inter = inter_map.get(r.sample_id)

        is_flagged_intra = intra.is_outlier if intra else False
        intra_reason = intra.diagnostic_reason if intra else ""

        is_flagged_inter = inter.is_outlier if inter else False
        inter_reason = inter.diagnostic_reason if inter else ""

        status = "Ativa (Incluída)" if r.is_active else "Excluída Manualmente"

        records.append(
            {
                "ID Amostra": r.sample_id,
                "Nome Leitura": r.nom,
                "Data Leitura": r.date,
                "Status": status,
                "Ativa": "SIM" if r.is_active else "NÃO",
                "Motivo/Justificativa do Técnico": r.exclusion_reason if not r.is_active else "",
                "Alerta Intra-Amostra (MAD)": "SIM" if is_flagged_intra else "NÃO",
                "Detalhe Intra-Amostra": intra_reason,
                "Alerta Inter-Amostras (Regressão)": "SIM" if is_flagged_inter else "NÃO",
                "Detalhe Inter-Amostras": inter_reason,
                "P1 Referência": r.p1,
                "F1": r.f1,
                "F2": r.f2,
                "F3": r.f3,
                "F4": r.f4,
                "Ganho": r.gain,
                "Data Auditoria": now_str,
            }
        )

    df_audit = pd.DataFrame(records)

    # Resumo executivo de métricas
    metrics_records = []
    if metrics:
        metrics_records = [
            {"Métrica Quimiométrica": "Número de Amostras Utilizadas", "Valor": metrics.n_samples},
            {"Métrica Quimiométrica": "Número Total de Leituras Válidas", "Valor": metrics.n_readings},
            {"Métrica Quimiométrica": "Coeficiente de Determinação (R²)", "Valor": round(metrics.r2, 4)},
            {"Métrica Quimiométrica": "Validação Cruzada LOOCV (R²cv)", "Valor": round(metrics.r2_cv, 4)},
            {"Métrica Quimiométrica": "Erro Quadrático Médio de Calibração (RMSE)", "Valor": round(metrics.rmse, 4)},
            {"Métrica Quimiométrica": "Erro Quadrático Médio de Validação (RMSECV)", "Valor": round(metrics.rmsecv, 4)},
            {"Métrica Quimiométrica": "Viés Médio (Bias)", "Valor": round(metrics.bias, 4)},
            {"Métrica Quimiométrica": "Erro Padrão de Predição (SEP)", "Valor": round(metrics.sep, 4)},
            {"Métrica Quimiométrica": "Equação de Calibração", "Valor": metrics.formula_str},
            {"Métrica Quimiométrica": "Data/Hora de Geração", "Valor": now_str},
        ]
    df_metrics = pd.DataFrame(metrics_records)

    if path.suffix.lower() == ".xlsx":
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            df_metrics.to_excel(writer, sheet_name="Resumo da Calibração", index=False)
            df_audit.to_excel(writer, sheet_name="Log de Auditoria", index=False)
            if inter_results:
                inter_df = pd.DataFrame(
                    [
                        {
                            "ID Amostra": ir.sample_id,
                            "P1 Real": ir.p1_actual,
                            "P1 Estimado": ir.p1_predicted,
                            "P1 LOOCV": ir.p1_cv_predicted,
                            "Resíduo": ir.residual,
                            "Resíduo LOOCV": ir.cv_residual,
                            "Leverage (h)": ir.leverage,
                            "Resíduo Padronizado": ir.std_residual,
                            "Distância de Cook": ir.cook_distance,
                            "Outlier Sinalizado": "SIM" if ir.is_outlier else "NÃO",
                            "Diagnóstico": ir.diagnostic_reason,
                        }
                        for ir in inter_results
                    ]
                )
                inter_df.to_excel(writer, sheet_name="Diagnóstico Inter-Amostras", index=False)
    else:
        # Exporta como CSV UTF-8 com BOM para abrir no Excel em português
        df_audit.to_csv(path, index=False, encoding="utf-8-sig", sep=";")
