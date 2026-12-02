"""Módulo de carregamento e validação de arquivos CSV do NIRControl.

Este módulo realiza o parsing fiel do formato híbrido gerado pelo software
NIRControl (sensores NIR EDIT / Cefem), tratando encodings, separadores mistos
(cabeçalho com ';' e dados com ','), campos vazios e validação de consistência.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Union
import numpy as np
import pandas as pd


@dataclass
class Reading:
    """Representa uma leitura individual espectral do sensor NIR."""

    ech_num: str
    nom: str
    sample_id: str
    reading_idx: str
    date: str
    produit: str
    f1: float
    f2: float
    f3: float
    f4: float
    c1: float
    p1: float  # Umidade de referência de laboratório
    gain: float
    is_active: bool = True
    exclusion_reason: str = ""
    is_intra_outlier: bool = False
    intra_outlier_detail: str = ""


@dataclass
class SampleValidation:
    """Resultado da validação de uma amostra (conjunto de leituras)."""

    sample_id: str
    total_readings: int
    p1_values: List[float]
    is_p1_consistent: bool
    unique_gains: List[float]
    dates: List[str]
    warning_message: str = ""


@dataclass
class LoadResult:
    """Resultado do carregamento e validação do arquivo CSV."""

    df_raw: pd.DataFrame
    readings: List[Reading]
    samples_validation: Dict[str, SampleValidation]
    has_inconsistencies: bool
    summary_df: pd.DataFrame
    file_path: str
    encoding_used: str


def _detect_and_read_lines(filepath: Union[str, Path]) -> Tuple[List[str], str]:
    """Lê as linhas do arquivo testando encodings com fallback."""
    encodings_to_try = ["cp1252", "latin1", "utf-8", "iso-8859-1"]
    last_error: Optional[Exception] = None

    for enc in encodings_to_try:
        try:
            with open(filepath, "r", encoding=enc) as f:
                lines = [line.strip() for line in f]
            return lines, enc
        except UnicodeDecodeError as e:
            last_error = e
            continue

    if last_error:
        raise last_error
    raise ValueError(f"Não foi possível abrir o arquivo: {filepath}")


def parse_nir_line(line: str) -> Optional[Dict[str, Union[str, float]]]:
    """Realiza o parsing de uma linha de dados do NIRControl.

    Trata formatos de linha:
    - 12 a 14 campos separados por vírgula (com ou sem vírgula extra ao final).
    - Mapeamento:
      0: N°Ech, 1: nom, 2: date, 3: produit, 4..7: F1..F4, 8: C1, 9: P1_calc/extra,
      10: P1 (Referência real), 11: Gain.
    """
    if not line or not line.strip():
        return None

    # Remove ponto e vírgula se houver no final
    clean_line = line.split(";")[0].strip() if ";" in line else line.strip()

    # Separa por vírgula
    tokens = [t.strip() for t in clean_line.split(",")]

    # Se a linha termina em vírgula, o último token é vazio
    if tokens and tokens[-1] == "":
        tokens = tokens[:-1]

    if len(tokens) < 11:
        # Linha incompleta ou corrompida
        return None

    ech_num = tokens[0]
    nom = tokens[1]
    date = tokens[2]
    produit = tokens[3]

    try:
        f1 = float(tokens[4])
        f2 = float(tokens[5])
        f3 = float(tokens[6])
        f4 = float(tokens[7])
    except ValueError:
        return None

    # Extrai sample_id e índice de leitura a partir de nom (ex: "SX_1" -> "SX", "1")
    if "_" in nom:
        parts = nom.split("_", 1)
        sample_id = parts[0].strip()
        reading_idx = parts[1].strip()
    else:
        sample_id = nom.strip()
        reading_idx = "0"

    # Trata campos de constituinte, referência e ganho
    # No CSV real do NIRControl:
    # tokens[8]: C1
    # tokens[9]: P1 calculado ou valor secundário
    # tokens[10]: P1 Referência de Laboratório (ex: 10.300, 9.280, etc.)
    # tokens[11]: Gain (ex: 46.0, 40.0, etc.)
    try:
        c1 = float(tokens[8]) if len(tokens) > 8 and tokens[8] != "" else 0.0
    except ValueError:
        c1 = 0.0

    p1_ref = 0.0
    gain = 40.0

    if len(tokens) >= 12:
        try:
            p1_ref = float(tokens[10])
        except ValueError:
            p1_ref = 0.0
        try:
            gain = float(tokens[11])
        except ValueError:
            gain = 40.0
    elif len(tokens) == 11:
        try:
            p1_ref = float(tokens[9])
            gain = float(tokens[10])
        except ValueError:
            pass

    return {
        "ech_num": ech_num,
        "nom": nom,
        "sample_id": sample_id,
        "reading_idx": reading_idx,
        "date": date,
        "produit": produit,
        "f1": f1,
        "f2": f2,
        "f3": f3,
        "f4": f4,
        "c1": c1,
        "p1": p1_ref,
        "gain": gain,
    }


def load_nir_csv(filepath: Union[str, Path]) -> LoadResult:
    """Carrega o arquivo CSV do NIRControl, valida e gera o resumo das amostras.

    Args:
        filepath: Caminho para o arquivo CSV bruto.

    Returns:
        LoadResult com DataFrames, lista de leituras e validações estruturadas.
    """
    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo CSV não encontrado: {filepath}")

    lines, encoding_used = _detect_and_read_lines(path)
    if not lines:
        raise ValueError("O arquivo CSV está vazio.")

    # Linha 0 costuma ser o cabeçalho
    # Linha 1 pode ser vazia
    raw_records: List[Dict[str, Union[str, float]]] = []
    readings: List[Reading] = []

    for idx, line in enumerate(lines):
        if idx == 0:
            # Cabeçalho
            continue
        record = parse_nir_line(line)
        if record is None:
            continue

        raw_records.append(record)
        readings.append(
            Reading(
                ech_num=str(record["ech_num"]),
                nom=str(record["nom"]),
                sample_id=str(record["sample_id"]),
                reading_idx=str(record["reading_idx"]),
                date=str(record["date"]),
                produit=str(record["produit"]),
                f1=float(record["f1"]),
                f2=float(record["f2"]),
                f3=float(record["f3"]),
                f4=float(record["f4"]),
                c1=float(record["c1"]),
                p1=float(record["p1"]),
                gain=float(record["gain"]),
            )
        )

    if not raw_records:
        raise ValueError("Nenhum registro espectral válido foi encontrado no CSV.")

    df_raw = pd.DataFrame(raw_records)

    # Validação de amostras
    samples_val, has_inconsistencies = validate_samples(df_raw)

    # Gera DataFrame de resumo consolidado por amostra
    summary_df = generate_summary_df(df_raw, samples_val)

    return LoadResult(
        df_raw=df_raw,
        readings=readings,
        samples_validation=samples_val,
        has_inconsistencies=has_inconsistencies,
        summary_df=summary_df,
        file_path=str(path.resolve()),
        encoding_used=encoding_used,
    )


def validate_samples(df: pd.DataFrame) -> Tuple[Dict[str, SampleValidation], bool]:
    """Valida se todas as leituras de cada sample_id possuem o mesmo P1.

    Returns:
        Tupla (dicionário com SampleValidation de cada sample_id, booleano indicando se há inconsistências).
    """
    samples_val: Dict[str, SampleValidation] = {}
    has_any_inconsistency = False

    grouped = df.groupby("sample_id", sort=False)
    for sid, group in grouped:
        p1_list = sorted(list(group["p1"].unique()))
        gain_list = sorted(list(group["gain"].unique()))
        dates_list = list(group["date"].unique())
        is_consistent = len(p1_list) <= 1

        warn = ""
        if not is_consistent:
            has_any_inconsistency = True
            warn = (
                f"Referência P1 divergente nesta amostra: {p1_list}. "
                f"Possível duplicidade de medições em datas distintas ({len(dates_list)} datas)."
            )

        samples_val[str(sid)] = SampleValidation(
            sample_id=str(sid),
            total_readings=len(group),
            p1_values=p1_list,
            is_p1_consistent=is_consistent,
            unique_gains=gain_list,
            dates=dates_list,
            warning_message=warn,
        )

    return samples_val, has_any_inconsistency


def generate_summary_df(
    df: pd.DataFrame, samples_val: Dict[str, SampleValidation]
) -> pd.DataFrame:
    """Gera tabela de resumo estatístico agrupada por amostra."""
    rows: List[Dict[str, Union[str, int, float]]] = []

    grouped = df.groupby("sample_id", sort=False)
    for sid, group in grouped:
        sid_str = str(sid)
        val = samples_val.get(sid_str)
        count = len(group)
        gain_val = float(group["gain"].iloc[0]) if not group.empty else 0.0
        p1_val = float(group["p1"].iloc[0]) if not group.empty else 0.0

        f1_mean = float(group["f1"].mean())
        f2_mean = float(group["f2"].mean())
        f3_mean = float(group["f3"].mean())
        f4_mean = float(group["f4"].mean())

        f1_std = float(group["f1"].std()) if count > 1 else 0.0
        f2_std = float(group["f2"].std()) if count > 1 else 0.0
        f3_std = float(group["f3"].std()) if count > 1 else 0.0
        f4_std = float(group["f4"].std()) if count > 1 else 0.0

        # Coeficiente de Variação máximo entre os filtros ópticos
        cvs = [
            (f1_std / f1_mean * 100) if f1_mean > 0 else 0.0,
            (f2_std / f2_mean * 100) if f2_mean > 0 else 0.0,
            (f3_std / f3_mean * 100) if f3_mean > 0 else 0.0,
            (f4_std / f4_mean * 100) if f4_mean > 0 else 0.0,
        ]
        max_cv = max(cvs)

        # Status de estabilidade óptica intra-amostra
        if max_cv > 3.0:
            stability_status = "⚠️ Instável (CV > 3%)"
        elif max_cv > 1.5:
            stability_status = "⚡ Atenção (CV > 1.5%)"
        else:
            stability_status = "✅ Estável"

        # Status de validação de P1
        if val and not val.is_p1_consistent:
            val_status = f"⚠️ Divergente ({val.p1_values})"
        else:
            val_status = "✅ Válido"

        rows.append(
            {
                "sample_id": sid_str,
                "readings_count": count,
                "gain": gain_val,
                "p1_ref": p1_val,
                "f1_mean": round(f1_mean, 5),
                "f2_mean": round(f2_mean, 5),
                "f3_mean": round(f3_mean, 5),
                "f4_mean": round(f4_mean, 5),
                "f_max_cv_pct": round(max_cv, 2),
                "stability_status": stability_status,
                "validation_status": val_status,
            }
        )

    return pd.DataFrame(rows)
