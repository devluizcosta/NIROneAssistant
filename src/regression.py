"""Módulo de modelagem quimiométrica e calibração multivariada.

Implementa Regressão Linear Múltipla (MLR) nos canais ópticos do sensor NIR
(F1..F4 -> P1), validação cruzada Leave-One-Out (LOOCV), extração da equação
de calibração e cálculo de métricas analíticas (R², R²cv, RMSE, RMSECV, Viés, SEP).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


@dataclass
class CalibrationMetrics:
    """Métricas de desempenho do modelo de calibração."""

    n_samples: int
    n_readings: int
    r2: float
    r2_cv: float
    rmse: float
    rmsecv: float
    bias: float
    sep: float  # Standard Error of Prediction
    intercept: float
    coefficients: Dict[str, float]
    formula_str: str
    identity_slope: float
    identity_intercept: float


@dataclass
class RegressionModelResult:
    """Resultado completo da regressão com previsões e métricas."""

    metrics: CalibrationMetrics
    sample_ids: List[str]
    y_actual: np.ndarray
    y_pred: np.ndarray
    y_cv_pred: np.ndarray
    residuals: np.ndarray
    cv_residuals: np.ndarray
    hat_diagonal: np.ndarray
    std_residuals: np.ndarray
    cook_distances: np.ndarray


class NIRCalibrationModel:
    """Modelo de regressão multivariada para calibração do sensor NIROne."""

    def __init__(self):
        self.features = ["f1", "f2", "f3", "f4"]
        self.target = "p1"

    def fit_and_evaluate(
        self, samples_df: pd.DataFrame, total_active_readings: Optional[int] = None
    ) -> RegressionModelResult:
        """Ajusta o modelo de calibração sobre o DataFrame de amostras ativas.

        Args:
            samples_df: DataFrame contendo colunas ['sample_id', 'p1', 'f1', 'f2', 'f3', 'f4']
            total_active_readings: Número total de leituras individuais ativas compondo as amostras.

        Returns:
            RegressionModelResult estruturado.
        """
        n = len(samples_df)
        readings_count = total_active_readings if total_active_readings is not None else n

        if n < 5:
            # Dados insuficientes para ajuste estável com 4 preditores
            dummy_zeros = np.zeros(n)
            dummy_metrics = CalibrationMetrics(
                n_samples=n,
                n_readings=readings_count,
                r2=0.0,
                r2_cv=0.0,
                rmse=0.0,
                rmsecv=0.0,
                bias=0.0,
                sep=0.0,
                intercept=0.0,
                coefficients={f: 0.0 for f in self.features},
                formula_str="Amostras insuficientes (mínimo de 5 amostras)",
                identity_slope=1.0,
                identity_intercept=0.0,
            )
            return RegressionModelResult(
                metrics=dummy_metrics,
                sample_ids=samples_df["sample_id"].tolist() if "sample_id" in samples_df else [],
                y_actual=dummy_zeros,
                y_pred=dummy_zeros,
                y_cv_pred=dummy_zeros,
                residuals=dummy_zeros,
                cv_residuals=dummy_zeros,
                hat_diagonal=dummy_zeros,
                std_residuals=dummy_zeros,
                cook_distances=dummy_zeros,
            )

        sample_ids = samples_df["sample_id"].astype(str).tolist()
        X_raw = samples_df[self.features].values.astype(float)
        y = samples_df[self.target].values.astype(float)

        # Matriz de planejamento com intercepto
        X = np.column_stack([np.ones(n), X_raw])
        p = X.shape[1]  # 5 parâmetros

        # Ajuste por mínimos quadrados
        beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        y_pred = X @ beta
        residuals = y - y_pred

        # Matriz Hat e Leverage
        XtX_inv = np.linalg.pinv(X.T @ X)
        H = X @ XtX_inv @ X.T
        h = np.clip(np.diag(H), 0.0, 0.9999)

        # LOOCV analítico
        y_cv_pred = y - (residuals / (1.0 - h))
        cv_residuals = y - y_cv_pred

        # Métricas estatísticas
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        ss_res = np.sum(residuals ** 2)
        ss_cv_res = np.sum(cv_residuals ** 2)

        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-9 else 0.0
        r2_cv = 1.0 - (ss_cv_res / ss_tot) if ss_tot > 1e-9 else 0.0

        rmse = np.sqrt(np.mean(residuals ** 2))
        rmsecv = np.sqrt(np.mean(cv_residuals ** 2))

        bias = float(np.mean(residuals))
        sep = float(np.std(cv_residuals))

        # Erro padrão da regressão e resíduos studentizados
        dof = max(1, n - p)
        s_e = np.sqrt(ss_res / dof)
        std_residuals = residuals / (s_e * np.sqrt(1.0 - h)) if s_e > 1e-9 else np.zeros(n)
        cook_d = (std_residuals ** 2 / p) * (h / (1.0 - h))

        # Linha de tendência y_actual vs y_pred
        if np.std(y_pred) > 1e-9:
            trend_slope, trend_intercept = np.polyfit(y_pred, y, 1)
        else:
            trend_slope, trend_intercept = 1.0, 0.0

        # Formatação amigável da equação de calibração
        intercept_val = float(beta[0])
        f_coeffs = {f: float(beta[i + 1]) for i, f in enumerate(self.features)}

        terms = [f"{intercept_val:+.4f}"]
        for f in self.features:
            terms.append(f"{f_coeffs[f]:+.4f}·{f.upper()}")
        formula_str = f"P1 = {' '.join(terms)}"

        metrics = CalibrationMetrics(
            n_samples=n,
            n_readings=readings_count,
            r2=float(r2),
            r2_cv=float(r2_cv),
            rmse=float(rmse),
            rmsecv=float(rmsecv),
            bias=bias,
            sep=sep,
            intercept=intercept_val,
            coefficients=f_coeffs,
            formula_str=formula_str,
            identity_slope=float(trend_slope),
            identity_intercept=float(trend_intercept),
        )

        return RegressionModelResult(
            metrics=metrics,
            sample_ids=sample_ids,
            y_actual=y,
            y_pred=y_pred,
            y_cv_pred=y_cv_pred,
            residuals=residuals,
            cv_residuals=cv_residuals,
            hat_diagonal=h,
            std_residuals=std_residuals,
            cook_distances=cook_d,
        )
