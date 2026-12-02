"""Testes unitários para exportação no formato NIRControl e relatório de auditoria."""

import tempfile
from pathlib import Path
import pytest
import pandas as pd

from src.loader import load_nir_csv
from src.outlier_detector import IntraSampleDetector, InterSampleDetector
from src.regression import NIRCalibrationModel
from src.exporter import export_clean_nir_csv, export_audit_report


@pytest.fixture
def loaded_dataset():
    res = load_nir_csv("data/calibration.csv")
    intra = IntraSampleDetector()
    all_intra = []
    for sid in res.df_raw["sample_id"].unique():
        sdf = res.df_raw[res.df_raw["sample_id"] == sid]
        all_intra.extend(intra.analyze_sample(sdf))

    agg = res.df_raw.groupby("sample_id", as_index=False)[["f1", "f2", "f3", "f4", "p1"]].mean()
    inter = InterSampleDetector()
    inter_res = inter.analyze_calibration(agg)

    model = NIRCalibrationModel()
    fit_res = model.fit_and_evaluate(agg, len(res.readings))
    return res, all_intra, inter_res, fit_res


def test_export_clean_nir_csv_modes(loaded_dataset):
    """Testa os 3 modos de exportação para o NIRControl."""
    res, all_intra, inter_res, fit_res = loaded_dataset

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # Modo 1: all_valid
        p1 = tmp_path / "all_valid.csv"
        count1 = export_clean_nir_csv(res.readings, p1, mode="all_valid")
        assert count1 == 338
        with open(p1, "r", encoding="cp1252") as f:
            lines = [l.strip() for l in f if l.strip()]
        assert lines[0].startswith("N°Ech;nom;date;")
        assert lines[1].endswith(",")  # Preserva vírgula final do NIRControl

        # Modo 2: mean_consolidated
        p2 = tmp_path / "mean.csv"
        count2 = export_clean_nir_csv(res.readings, p2, mode="mean_consolidated")
        assert count2 == 31
        with open(p2, "r", encoding="cp1252") as f:
            lines = [l.strip() for l in f if l.strip()]
        assert "_mean" in lines[1]

        # Modo 3: centroid_closest
        p3 = tmp_path / "centroid.csv"
        count3 = export_clean_nir_csv(res.readings, p3, mode="centroid_closest", intra_results=all_intra)
        assert count3 == 31


def test_export_audit_report(loaded_dataset):
    """Testa geração de relatório de auditoria em CSV e Excel."""
    res, all_intra, inter_res, fit_res = loaded_dataset

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # CSV
        csv_file = tmp_path / "audit.csv"
        export_audit_report(res.readings, csv_file, fit_res.metrics, inter_res, all_intra)
        assert csv_file.exists()
        df_csv = pd.read_csv(csv_file, sep=";", encoding="utf-8-sig")
        assert len(df_csv) == 338
        assert "Motivo/Justificativa do Técnico" in df_csv.columns

        # Excel
        xlsx_file = tmp_path / "audit.xlsx"
        export_audit_report(res.readings, xlsx_file, fit_res.metrics, inter_res, all_intra)
        assert xlsx_file.exists()
        with pd.ExcelFile(xlsx_file) as xl:
            excel_sheets = xl.sheet_names
        assert "Resumo da Calibração" in excel_sheets
        assert "Log de Auditoria" in excel_sheets
        assert "Diagnóstico Inter-Amostras" in excel_sheets
