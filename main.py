"""Ponto de Entrada Principal — NIR Calibration Assistant (Cefem / EDIT).

Permite execução em dois modos:
1. Modo Interface Gráfica (Padrão):
   python main.py

2. Modo Linha de Comando (CLI para automações e pipelines):
   python main.py --cli [--file data/calibration.csv] [--export-clean results/clean.csv] [--export-audit results/audit.xlsx]
"""

import argparse
import sys
from pathlib import Path


def run_cli(args):
    """Executa o diagnóstico e auditoria quimiométrica via linha de comando."""
    from src.loader import load_nir_csv
    from src.outlier_detector import IntraSampleDetector, InterSampleDetector
    from src.regression import NIRCalibrationModel
    from src.exporter import export_clean_nir_csv, export_audit_report
    import numpy as np
    import pandas as pd

    filepath = args.file
    print("=" * 70)
    print(" NIR CALIBRATION ASSISTANT — AUDITORIA & DIAGNÓSTICO (SENSOR NIRONE)")
    print(" Cefem / EDIT • Quimiometria & Instrumentação Industrial")
    print("=" * 70)
    print(f"\n[1/4] Carregando arquivo: {filepath}")

    try:
        load_res = load_nir_csv(filepath)
    except Exception as err:
        print(f"❌ Erro ao carregar arquivo: {err}")
        sys.exit(1)

    print(f"  • Encoding detectado: {load_res.encoding_used}")
    print(f"  • Total de leituras brutas: {len(load_res.readings)}")
    print(f"  • Total de amostras identificadas: {len(load_res.samples_validation)}")

    # Validação de consistência de P1
    if load_res.has_inconsistencies:
        print("\n⚠️ AVISO DE CONSISTÊNCIA DE LABORATÓRIO (P1):")
        for sid, val in load_res.samples_validation.items():
            if not val.is_p1_consistent:
                print(f"  - Amostra '{sid}': {val.warning_message}")
    else:
        print("\n✅ Todas as amostras possuem valor de referência P1 uniforme e consistente.")

    # Detecção Nível 1: Intra-Amostra (MAD Z-Score)
    print("\n[2/4] Executando Detecção Nível 1: Estabilidade Intra-Amostra (MAD Z-Score)...")
    intra_detector = IntraSampleDetector(z_threshold=args.z_threshold)
    all_intra = []
    intra_outliers_count = 0

    for sid, group in load_res.df_raw.groupby("sample_id", sort=False):
        results = intra_detector.analyze_sample(group)
        all_intra.extend(results)
        for r in results:
            if r.is_outlier:
                intra_outliers_count += 1
                print(f"  ⚠️ Leitura anômala: {r.nom:<10} | {r.diagnostic_reason}")

    if intra_outliers_count == 0:
        print("  ✅ Nenhuma leitura individual com oscilação óptica extrema detectada.")
    else:
        print(f"  ℹ️ Total de {intra_outliers_count} leitura(s) sinalizada(s) para revisão do técnico.")

    # Detecção Nível 2: Inter-Amostras (Regressão F1..F4 -> P1)
    print("\n[3/4] Executando Detecção Nível 2: Diagnóstico Inter-Amostras (Regressão & LOOCV)...")
    agg_df = load_res.df_raw.groupby("sample_id", as_index=False)[["f1", "f2", "f3", "f4", "p1"]].mean()

    inter_detector = InterSampleDetector(res_threshold=args.res_threshold)
    inter_results = inter_detector.analyze_calibration(agg_df)

    inter_outliers_count = 0
    for r in inter_results:
        if r.is_outlier:
            inter_outliers_count += 1
            print(
                f"  ⚠️ Amostra atípica: {r.sample_id:<6} | P1 Real: {r.p1_actual:6.3f} | "
                f"P1 Est: {r.p1_predicted:6.3f} | Res: {r.residual:+6.3f} | {r.diagnostic_reason}"
            )

    if inter_outliers_count == 0:
        print("  ✅ Todas as amostras apresentam alinhamento adequado à curva de calibração.")

    # Ajuste do Modelo e Métricas Quimiométricas
    print("\n[4/4] Métricas Analíticas da Calibração Global:")
    model = NIRCalibrationModel()
    model_res = model.fit_and_evaluate(agg_df, total_active_readings=len(load_res.readings))
    m = model_res.metrics

    print("-" * 55)
    print(f"  • R² Calibração:              {m.r2:.4f}")
    print(f"  • R²cv Validação Cruzada:     {m.r2_cv:.4f}")
    print(f"  • RMSE Calibração:            {m.rmse:.4f} % P1")
    print(f"  • RMSECV Validação Cruzada:   {m.rmsecv:.4f} % P1")
    print(f"  • Viés Médio (Bias):          {m.bias:+.4f}")
    print(f"  • Erro Padrão Predição (SEP): {m.sep:.4f}")
    print(f"  • Equação de Calibração:")
    print(f"      {m.formula_str}")
    print("-" * 55)

    # Exportações solicitadas via flags
    if args.export_clean:
        clean_path = Path(args.export_clean)
        mode = args.clean_mode
        n_exp = export_clean_nir_csv(
            readings=load_res.readings,
            filepath=clean_path,
            mode=mode,
            intra_results=all_intra,
        )
        print(f"\n💾 Arquivo NIRControl limpo salvo em: {clean_path} ({n_exp} linhas, modo '{mode}')")

    if args.export_audit:
        audit_path = Path(args.export_audit)
        export_audit_report(
            readings=load_res.readings,
            filepath=audit_path,
            metrics=m,
            inter_results=inter_results,
            intra_results=all_intra,
        )
        print(f"📊 Relatório de Auditoria salvo em: {audit_path}")

    print("\n[Auditoria Concluída com Sucesso]\n")


def main():
    parser = argparse.ArgumentParser(
        description="NIR Calibration Assistant — Auditoria de Qualidade, Detecção de Outliers e Diagnóstico de Calibração (Sensor NIROne)"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Executa em modo linha de comando (sem abrir a interface gráfica)",
    )
    parser.add_argument(
        "--file",
        type=str,
        default="data/calibration.csv",
        help="Caminho do arquivo CSV exportado pelo NIRControl (padrão: data/calibration.csv)",
    )
    parser.add_argument(
        "--z-threshold",
        type=float,
        default=3.0,
        help="Limiar do Z-score robusto MAD para detecção intra-amostra (padrão: 3.0)",
    )
    parser.add_argument(
        "--res-threshold",
        type=float,
        default=2.5,
        help="Limiar do resíduo padronizado para detecção inter-amostras (padrão: 2.5)",
    )
    parser.add_argument(
        "--export-clean",
        type=str,
        default=None,
        help="Caminho para exportar CSV limpo para o NIRControl (ex: results/calibration_clean.csv)",
    )
    parser.add_argument(
        "--clean-mode",
        choices=["all_valid", "mean_consolidated", "centroid_closest"],
        default="all_valid",
        help="Modo de exportação do CSV limpo (padrão: all_valid)",
    )
    parser.add_argument(
        "--export-audit",
        type=str,
        default=None,
        help="Caminho para exportar Relatório de Auditoria (ex: results/relatorio_auditoria.xlsx ou .csv)",
    )

    args = parser.parse_args()

    if args.cli:
        run_cli(args)
    else:
        from src.gui.app import launch_app
        launch_app()


if __name__ == "__main__":
    main()
