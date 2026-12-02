"""Módulo de detecção robusta de outliers em instrumentação espectroscópica NIR.

Implementa dois níveis complementares de detecção:
1. Nível Intra-Amostra: Z-score robusto baseado em Mediana e MAD (Median Absolute Deviation)
   nos filtros ópticos (F1..F4), identificando leituras anômalas dentro da mesma amostra.
2. Nível Inter-Amostras: Diagnóstico de regressão multivariada (Leverage, Resíduos
   Padronizados/Studentizados e Distância de Cook), identificando amostras cuja
   relação óptica vs laboratorial destoa do modelo global de calibração.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


@dataclass
class IntraOutlierResult:
    """Diagnóstico intra-amostra de uma leitura espectral."""

    nom: str
    sample_id: str
    reading_idx: str
    f1: float
    f2: float
    f3: float
    f4: float
    z_mad_f1: float
    z_mad_f2: float
    z_mad_f3: float
    z_mad_f4: float
    max_z_mad: float
    distance_to_center: float
    is_outlier: bool
    is_centroid_closest: bool
    diagnostic_reason: str


@dataclass
class InterOutlierResult:
    """Diagnóstico inter-amostras (calibração multivariada)."""

    sample_id: str
    p1_actual: float
    p1_predicted: float
    p1_cv_predicted: float
    residual: float
    cv_residual: float
    leverage: float
    std_residual: float
    cook_distance: float
    is_leverage_outlier: bool
    is_residual_outlier: bool
    is_cook_outlier: bool
    is_outlier: bool
    diagnostic_reason: str


class IntraSampleDetector:
    """Detector de anomalias dentro de leituras da mesma amostra via Z-Score MAD."""

    def __init__(self, z_threshold: float = 3.0):
        self.z_threshold = z_threshold

    def analyze_sample(
        self, readings_df: pd.DataFrame
    ) -> List[IntraOutlierResult]:
        """Analisa um DataFrame contendo leituras de uma única amostra.

        Args:
            readings_df: DataFrame com colunas ['nom', 'sample_id', 'reading_idx', 'f1', 'f2', 'f3', 'f4']

        Returns:
            Lista de IntraOutlierResult com diagnósticos individuais.
        """
        if readings_df.empty:
            return []

        n = len(readings_df)
        f_cols = ["f1", "f2", "f3", "f4"]
        X = readings_df[f_cols].values.astype(float)

        # Se houver menos de 3 leituras, não há estatística suficiente para MAD confiável
        if n < 3:
            results = []
            for _, row in readings_df.iterrows():
                results.append(
                    IntraOutlierResult(
                        nom=str(row["nom"]),
                        sample_id=str(row["sample_id"]),
                        reading_idx=str(row.get("reading_idx", "0")),
                        f1=float(row["f1"]),
                        f2=float(row["f2"]),
                        f3=float(row["f3"]),
                        f4=float(row["f4"]),
                        z_mad_f1=0.0,
                        z_mad_f2=0.0,
                        z_mad_f3=0.0,
                        z_mad_f4=0.0,
                        max_z_mad=0.0,
                        distance_to_center=0.0,
                        is_outlier=False,
                        is_centroid_closest=True,
                        diagnostic_reason="Amostra com menos de 3 leituras (insuficiente para MAD)",
                    )
                )
            return results

        # Mediana e MAD por coluna
        medians = np.median(X, axis=0)
        diffs = np.abs(X - medians)
        mads = np.median(diffs, axis=0)

        # Z-scores robustos (Iglewicz & Hoaglin: Z = 0.6745 * |x - median| / MAD)
        z_scores = np.zeros_like(X)
        for j in range(4):
            mad_val = mads[j]
            if mad_val > 1e-9:
                z_scores[:, j] = 0.6745 * diffs[:, j] / mad_val
            else:
                # Se MAD for 0 (quase todas leituras idênticas), usa desvio padrão clássico
                std_val = np.std(X[:, j])
                if std_val > 1e-9:
                    z_scores[:, j] = diffs[:, j] / std_val
                else:
                    z_scores[:, j] = 0.0

        max_z = np.max(z_scores, axis=1)

        # Distância Euclidiana normalizada até o centroide da amostra
        stds = np.std(X, axis=0)
        stds[stds < 1e-9] = 1.0
        normalized_diffs = (X - medians) / stds
        distances = np.linalg.norm(normalized_diffs, axis=1)
        best_reading_idx = int(np.argmin(distances))

        results: List[IntraOutlierResult] = []
        for i, (_, row) in enumerate(readings_df.iterrows()):
            mz = float(max_z[i])
            is_out = bool(mz > self.z_threshold)
            reasons = []
            if is_out:
                for j, col_name in enumerate(["F1", "F2", "F3", "F4"]):
                    if z_scores[i, j] > self.z_threshold:
                        reasons.append(
                            f"{col_name} (Z={z_scores[i, j]:.2f} > {self.z_threshold})"
                        )
                reason_str = "Oscilação óptica: " + ", ".join(reasons)
            else:
                reason_str = "Leitura estável"

            results.append(
                IntraOutlierResult(
                    nom=str(row["nom"]),
                    sample_id=str(row["sample_id"]),
                    reading_idx=str(row.get("reading_idx", str(i))),
                    f1=float(row["f1"]),
                    f2=float(row["f2"]),
                    f3=float(row["f3"]),
                    f4=float(row["f4"]),
                    z_mad_f1=round(float(z_scores[i, 0]), 2),
                    z_mad_f2=round(float(z_scores[i, 1]), 2),
                    z_mad_f3=round(float(z_scores[i, 2]), 2),
                    z_mad_f4=round(float(z_scores[i, 3]), 2),
                    max_z_mad=round(mz, 2),
                    distance_to_center=round(float(distances[i]), 4),
                    is_outlier=is_out,
                    is_centroid_closest=(i == best_reading_idx),
                    diagnostic_reason=reason_str,
                )
            )

        return results


class InterSampleDetector:
    """Detector de outliers de calibração entre amostras (Leverage, Resíduos e Cook)."""

    def __init__(
        self,
        res_threshold: float = 2.5,
        leverage_factor: float = 3.0,
        cook_factor: float = 4.0,
    ):
        self.res_threshold = res_threshold
        self.leverage_factor = leverage_factor
        self.cook_factor = cook_factor

    def analyze_calibration(
        self, samples_df: pd.DataFrame
    ) -> List[InterOutlierResult]:
        """Calcula diagnósticos de regressão para cada amostra.

        Args:
            samples_df: DataFrame contendo ['sample_id', 'p1', 'f1', 'f2', 'f3', 'f4']

        Returns:
            Lista de InterOutlierResult.
        """
        if samples_df.empty or len(samples_df) < 6:
            return []

        n = len(samples_df)
        f_cols = ["f1", "f2", "f3", "f4"]
        X_raw = samples_df[f_cols].values.astype(float)
        y = samples_df["p1"].values.astype(float)

        # Matriz de planejamento com intercepto
        X = np.column_stack([np.ones(n), X_raw])
        p = X.shape[1]  # 5 parâmetros (intercepto + 4 filtros)

        try:
            # Resolução dos coeficientes beta via mínimos quadrados regulares
            beta, residuals_sum, rank, s = np.linalg.lstsq(X, y, rcond=None)
            y_pred = X @ beta
            residuals = y - y_pred

            # Hat Matrix H = X (X^T X)^(-1) X^T
            # h_ii é a alavancagem de cada amostra
            XtX_inv = np.linalg.pinv(X.T @ X)
            H = X @ XtX_inv @ X.T
            h = np.diag(H)
            # Evita h_ii >= 1 para cálculo numérico estável
            h = np.clip(h, 0.0, 0.9999)

            # Erro padrão da regressão: s_e = sqrt(SSE / (n - p))
            dof = max(1, n - p)
            sse = np.sum(residuals**2)
            s_e = np.sqrt(sse / dof)

            # Resíduos padronizados / studentizados internamente
            std_residuals = np.zeros(n)
            if s_e > 1e-9:
                std_residuals = residuals / (s_e * np.sqrt(1.0 - h))

            # Distância de Cook: D_i = (std_residuals^2 / p) * (h / (1 - h))
            cook_d = (std_residuals**2 / p) * (h / (1.0 - h))

            # LOOCV predições analíticas fechadas: y_loo_i = y_i - e_i / (1 - h_ii)
            y_cv_pred = y - (residuals / (1.0 - h))
            cv_residuals = y - y_cv_pred

        except Exception as err:
            # Fallback seguro caso haja singularidade matemática estrita
            y_pred = np.full(n, np.mean(y))
            y_cv_pred = y_pred.copy()
            residuals = y - y_pred
            cv_residuals = residuals.copy()
            h = np.full(n, p / n)
            std_residuals = np.zeros(n)
            cook_d = np.zeros(n)

        # Limiares
        leverage_thresh = self.leverage_factor * (p / n)
        cook_thresh = self.cook_factor / n

        results: List[InterOutlierResult] = []
        for i, (_, row) in enumerate(samples_df.iterrows()):
            sid = str(row["sample_id"])
            lev = float(h[i])
            sres = float(std_residuals[i])
            cd = float(cook_d[i])

            is_lev_out = bool(lev > leverage_thresh)
            is_res_out = bool(abs(sres) > self.res_threshold)
            is_cook_out = bool(cd > cook_thresh)
            is_global_out = bool(is_lev_out or is_res_out or is_cook_out)

            reasons = []
            if is_res_out:
                reasons.append(
                    f"Resíduo padronizado alto (|{sres:.2f}| > {self.res_threshold})"
                )
            if is_lev_out:
                reasons.append(
                    f"Alavancagem óptica extrema (h={lev:.3f} > {leverage_thresh:.3f})"
                )
            if is_cook_out:
                reasons.append(
                    f"Alta influência / Distância de Cook (D={cd:.3f} > {cook_thresh:.3f})"
                )

            diag_str = " | ".join(reasons) if reasons else "Amostra alinhada à curva"

            results.append(
                InterOutlierResult(
                    sample_id=sid,
                    p1_actual=round(float(y[i]), 3),
                    p1_predicted=round(float(y_pred[i]), 3),
                    p1_cv_predicted=round(float(y_cv_pred[i]), 3),
                    residual=round(float(residuals[i]), 3),
                    cv_residual=round(float(cv_residuals[i]), 3),
                    leverage=round(lev, 4),
                    std_residual=round(sres, 3),
                    cook_distance=round(cd, 4),
                    is_leverage_outlier=is_lev_out,
                    is_residual_outlier=is_res_out,
                    is_cook_outlier=is_cook_out,
                    is_outlier=is_global_out,
                    diagnostic_reason=diag_str,
                )
            )

        return results
