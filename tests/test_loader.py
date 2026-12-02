"""Testes unitários para o parser de CSV do NIRControl e validação de consistência."""

import tempfile
from pathlib import Path
import pytest
import pandas as pd

from src.loader import load_nir_csv, parse_nir_line, validate_samples


def test_parse_nir_line_valid():
    """Valida o parsing de uma linha real do NIRControl."""
    line = "381,SX_1,07/16/2026 15:57:56,Sand,1.00000,1.76555,1.10296,4.64564,1.58730,1.51228,10.300,46.0,"
    res = parse_nir_line(line)
    assert res is not None
    assert res["ech_num"] == "381"
    assert res["nom"] == "SX_1"
    assert res["sample_id"] == "SX"
    assert res["reading_idx"] == "1"
    assert res["date"] == "07/16/2026 15:57:56"
    assert res["produit"] == "Sand"
    assert res["f1"] == 1.00000
    assert res["f2"] == 1.76555
    assert res["f3"] == 1.10296
    assert res["f4"] == 4.64564
    assert res["p1"] == 10.300
    assert res["gain"] == 46.0


def test_parse_nir_line_trailing_semicolon():
    """Valida o tratamento de linhas que contenham ponto e vírgula no final."""
    line = "391,S2_0,07/17/2026 10:23:22,Sand,0.99999,2.06819,1.12734,6.33378,1.95846,1.79019,9.280,40.0,;;;"
    res = parse_nir_line(line)
    assert res is not None
    assert res["sample_id"] == "S2"
    assert res["reading_idx"] == "0"
    assert res["p1"] == 9.280
    assert res["gain"] == 40.0


def test_load_real_calibration_csv():
    """Carrega o arquivo calibration.csv real e verifica fidelidade aos dados."""
    res = load_nir_csv("data/calibration.csv")
    assert len(res.readings) == 338
    assert len(res.samples_validation) == 31
    assert res.encoding_used in ["cp1252", "latin1"]

    # Verifica que SX tem exatamente 8 leituras (não 10!)
    val_sx = res.samples_validation["SX"]
    assert val_sx.total_readings == 8
    assert val_sx.p1_values == [10.300]
    assert val_sx.is_p1_consistent is True

    # Verifica detecção de inconsistência em A11, A12, A15
    assert res.has_inconsistencies is True
    val_a11 = res.samples_validation["A11"]
    assert val_a11.is_p1_consistent is False
    assert 5.140 in val_a11.p1_values
    assert 5.430 in val_a11.p1_values


def test_load_csv_utf8_fallback():
    """Verifica que o loader funciona também com arquivos codificados em UTF-8."""
    csv_content = (
        "N°Ech;nom;date;produit;F1;F2;F3;F4;C1;P1;C2;P2;C3;P3;C4;P4;Gain\n\n"
        "101,TEST_0,01/01/2026 10:00:00,Minério,1.00000,2.00000,1.20000,5.00000,1.5,1.4,8.500,45.0,\n"
        "102,TEST_1,01/01/2026 10:01:00,Minério,1.00000,2.01000,1.20500,5.02000,1.5,1.4,8.500,45.0,\n"
    )
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, suffix=".csv") as f:
        f.write(csv_content)
        temp_path = f.name

    try:
        res = load_nir_csv(temp_path)
        assert len(res.readings) == 2
        assert res.readings[0].sample_id == "TEST"
        assert res.readings[0].p1 == 8.500
        assert res.samples_validation["TEST"].is_p1_consistent is True
    finally:
        Path(temp_path).unlink()
