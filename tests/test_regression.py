"""Testes unitários para o modelo quimiométrico e recálculo em tempo real."""

import numpy as np
import pandas as pd
import pytest

from src.regression import NIRCalibrationModel


def test_regression_model_metrics():
    """Valida métricas R², R²cv, RMSE e RMSECV do modelo de calibração."""
    np.random.seed(123)
    n = 25
    f1 = np.ones(n)
    f2 = np.linspace(1.5, 2.5, n)
    f3 = np.linspace(1.0, 1.2, n)
    f4 = np.linspace(3.0, 6.0, n)
    # Modelo linear com ruído leve
    p1 = 1.0 + 2.0 * f2 + 1.5 * f4 + np.random.normal(0, 0.1, n)

    df = pd.DataFrame({
        "sample_id": [f"S{i}" for i in range(n)],
        "p1": p1,
        "f1": f1,
        "f2": f2,
        "f3": f3,
        "f4": f4,
    })

    model = NIRCalibrationModel()
    res = model.fit_and_evaluate(df, total_active_readings=n * 10)

    # R² e R²cv devem ser muito altos (> 0.95)
    assert res.metrics.r2 > 0.95
    assert res.metrics.r2_cv > 0.90
    assert res.metrics.r2_cv <= res.metrics.r2
    assert res.metrics.rmse < 0.2
    assert res.metrics.rmsecv >= res.metrics.rmse
    assert res.metrics.n_samples == 25
    assert res.metrics.n_readings == 250
    assert "P1 =" in res.metrics.formula_str


def test_regression_insufficient_samples():
    """Valida comportamento defensivo para menos de 5 amostras."""
    df = pd.DataFrame({
        "sample_id": ["S1", "S2", "S3"],
        "p1": [1.0, 2.0, 3.0],
        "f1": [1.0, 1.0, 1.0],
        "f2": [1.2, 1.3, 1.4],
        "f3": [1.0, 1.0, 1.0],
        "f4": [2.0, 3.0, 4.0],
    })
    model = NIRCalibrationModel()
    res = model.fit_and_evaluate(df)
    assert res.metrics.r2 == 0.0
    assert "insuficientes" in res.metrics.formula_str
