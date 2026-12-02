"""Gerenciador de Estado Compartilhado (AppState) da Aplicação NIR."""

from pathlib import Path
from typing import Callable, Dict, List, Optional, Set
import numpy as np
import pandas as pd

from src.loader import LoadResult, Reading, load_nir_csv
from src.outlier_detector import (
    IntraOutlierResult,
    IntraSampleDetector,
    InterOutlierResult,
    InterSampleDetector,
)
from src.regression import NIRCalibrationModel, RegressionModelResult


class AppState:
    """Gerencia o ciclo de vida dos dados, curadoria e recálculo reativo em tempo real."""

    def __init__(self):
        self.load_result: Optional[LoadResult] = None
        self.readings: List[Reading] = []
        self.readings_by_nom: Dict[str, Reading] = {}
        self.readings_by_sample: Dict[str, List[Reading]] = {}

        self.intra_detector = IntraSampleDetector(z_threshold=3.0)
        self.inter_detector = InterSampleDetector(res_threshold=2.5)
        self.model = NIRCalibrationModel()

        self.intra_results: List[IntraOutlierResult] = []
        self.intra_by_nom: Dict[str, IntraOutlierResult] = {}
        self.inter_results: List[InterOutlierResult] = []
        self.inter_by_sample: Dict[str, InterOutlierResult] = {}

        self.model_result: Optional[RegressionModelResult] = None

        # Callbacks para notificar as abas de atualizações
        self._listeners: List[Callable[[], None]] = []

    def register_listener(self, callback: Callable[[], None]) -> None:
        """Registra um callback a ser acionado em caso de mutação de estado."""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def notify_listeners(self) -> None:
        """Notifica todas as abas e componentes registrados."""
        for cb in self._listeners:
            try:
                cb()
            except Exception as err:
                print(f"[AppState Warning] Erro no callback: {err}")

    def load_file(self, filepath: str) -> None:
        """Carrega e analisa um novo arquivo CSV do NIRControl."""
        self.load_result = load_nir_csv(filepath)
        self.readings = self.load_result.readings

        self.readings_by_nom = {r.nom: r for r in self.readings}
        self.readings_by_sample = {}
        for r in self.readings:
            self.readings_by_sample.setdefault(r.sample_id, []).append(r)

        # Executa detecção inicial de outliers
        self._run_intra_detection()
        self._recalculate_calibration()
        self.notify_listeners()

    def _run_intra_detection(self) -> None:
        """Executa a detecção de outliers intra-amostra (Z-score MAD)."""
        self.intra_results.clear()
        self.intra_by_nom.clear()

        if self.load_result is None or self.load_result.df_raw.empty:
            return

        for sid, group in self.load_result.df_raw.groupby("sample_id", sort=False):
            res_list = self.intra_detector.analyze_sample(group)
            self.intra_results.extend(res_list)
            for item in res_list:
                self.intra_by_nom[item.nom] = item
                # Vincula ao objeto Reading correspondente
                r = self.readings_by_nom.get(item.nom)
                if r:
                    r.is_intra_outlier = item.is_outlier
                    r.intra_outlier_detail = item.diagnostic_reason

    def _recalculate_calibration(self) -> None:
        """Recalcula a calibração multivariada e outliers inter-amostras com base nas leituras ativas."""
        active_readings = [r for r in self.readings if r.is_active]
        if not active_readings:
            self.inter_results.clear()
            self.inter_by_sample.clear()
            self.model_result = None
            return

        # Agrupa leituras ativas por amostra
        sample_rows = []
        for sid, group_readings in self.readings_by_sample.items():
            active_in_group = [r for r in group_readings if r.is_active]
            if not active_in_group:
                # Amostra com todas as leituras desmarcadas: não entra na regressão
                continue

            f1_mean = float(np.mean([r.f1 for r in active_in_group]))
            f2_mean = float(np.mean([r.f2 for r in active_in_group]))
            f3_mean = float(np.mean([r.f3 for r in active_in_group]))
            f4_mean = float(np.mean([r.f4 for r in active_in_group]))
            p1_val = float(active_in_group[0].p1)

            sample_rows.append({
                "sample_id": sid,
                "f1": f1_mean,
                "f2": f2_mean,
                "f3": f3_mean,
                "f4": f4_mean,
                "p1": p1_val,
            })

        if not sample_rows:
            self.inter_results.clear()
            self.inter_by_sample.clear()
            self.model_result = None
            return

        samples_df = pd.DataFrame(sample_rows)

        # Diagnóstico inter-amostras
        self.inter_results = self.inter_detector.analyze_calibration(samples_df)
        self.inter_by_sample = {item.sample_id: item for item in self.inter_results}

        # Modelo e métricas
        self.model_result = self.model.fit_and_evaluate(
            samples_df, total_active_readings=len(active_readings)
        )

    def set_reading_active(
        self, nom: str, is_active: bool, reason: str = ""
    ) -> None:
        """Modifica o status de ativação de uma leitura individual."""
        r = self.readings_by_nom.get(nom)
        if not r:
            return

        r.is_active = is_active
        if not is_active:
            r.exclusion_reason = reason.strip() or "Exclusão manual sem justificativa informada"
        else:
            r.exclusion_reason = ""

        self._recalculate_calibration()
        self.notify_listeners()

    def set_sample_active(
        self, sample_id: str, is_active: bool, reason: str = ""
    ) -> None:
        """Modifica o status de ativação de todas as leituras de uma amostra inteira."""
        group = self.readings_by_sample.get(sample_id, [])
        if not group:
            return

        for r in group:
            r.is_active = is_active
            if not is_active:
                r.exclusion_reason = reason.strip() or "Exclusão manual da amostra completa"
            else:
                r.exclusion_reason = ""

        self._recalculate_calibration()
        self.notify_listeners()

    def get_sample_active_count(self, sample_id: str) -> int:
        """Retorna o número de leituras ativas de uma amostra."""
        group = self.readings_by_sample.get(sample_id, [])
        return sum(1 for r in group if r.is_active)

    def is_sample_fully_active(self, sample_id: str) -> bool:
        """Retorna se todas as leituras da amostra estão ativas."""
        group = self.readings_by_sample.get(sample_id, [])
        return all(r.is_active for r in group) if group else False
