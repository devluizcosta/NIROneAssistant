"""Testes unitários para detecção de anomalias espectrais intra e inter-amostras."""

import numpy as np
import pandas as pd
import pytest

from src.outlier_detector import IntraSampleDetector, InterSampleDetector


def test_intra_sample_mad_outlier_detection():
    """Verifica detecção de leitura discrepante artificialmente introduzida."""
    np.random.seed(42)
    # Cria amostra estável com 9 leituras normais e 1 leitura com choque óptico
    records = []
    for i in range(9):
        records.append({
            "nom": f"SMP_{i}",
            "sample_id": "SMP",
            "reading_idx": str(i),
            "f1": 1.000 + np.random.normal(0, 0.0001),
            "f2": 2.000 + np.random.normal(0, 0.001),
            "f3": 1.150 + np.random.normal(0, 0.0005),
            "f4": 6.000 + np.random.normal(0, 0.002),
        })

    # Leitura 9 com perturbação forte (operador bateu no pote)
    records.append({
        "nom": "SMP_9",
        "sample_id": "SMP",
        "reading_idx": "9",
        "f1": 1.000,
        "f2": 2.500,  # +25% de salto óptico
        "f3": 1.150,
        "f4": 7.500,  # +25% de salto óptico
    })

    df = pd.DataFrame(records)
    detector = IntraSampleDetector(z_threshold=3.0)
    results = detector.analyze_sample(df)

    assert len(results) == 10
    # As primeiras 9 devem ser estáveis
    for r in results[:9]:
        assert r.is_outlier is False

    # A última leitura DEVE ser identificada como outlier
    outlier_res = results[9]
    assert outlier_res.is_outlier is True
    assert outlier_res.max_z_mad > 3.0
    assert "F2" in outlier_res.diagnostic_reason or "F4" in outlier_res.diagnostic_reason


def test_inter_sample_cook_and_leverage():
    """Verifica cálculo de leverage, resíduos studentizados e distância de Cook."""
    # Gera 20 amostras sintéticas alinhadas a P1 = 2 + 1*F1 + 3*F2 - 1*F3 + 2*F4
    np.random.seed(42)
    n = 20
    f1 = np.ones(n)
    f2 = np.linspace(1.5, 2.5, n)
    f3 = np.linspace(1.0, 1.3, n)
    f4 = np.linspace(4.0, 7.0, n)
    p1 = 2.0 + 1.0 * f1 + 3.0 * f2 - 1.0 * f3 + 2.0 * f4 + np.random.normal(0, 0.05, n)

    # Injeta um outlier extremo na amostra 19 (erro de laboratório em ponto de maior alavancagem)
    p1[19] += 4.0  # Erro de +4% de umidade

    df = pd.DataFrame({
        "sample_id": [f"S{i}" for i in range(n)],
        "p1": p1,
        "f1": f1,
        "f2": f2,
        "f3": f3,
        "f4": f4,
    })

    detector = InterSampleDetector(res_threshold=2.5)
    results = detector.analyze_calibration(df)

    assert len(results) == n
    s19_res = results[19]
    assert s19_res.sample_id == "S19"
    assert s19_res.is_outlier is True
    assert s19_res.is_residual_outlier is True
    assert s19_res.is_cook_outlier is True
    assert s19_res.cook_distance > 0.3
