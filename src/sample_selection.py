import pandas as pd
import numpy as np

FEATURES = [
    "F1",
    "F2",
    "F3",
    "F4",
    "C1",
    "P1"
]


def select_best_samples(df):

    selected = []

    report = []

    n_groups = len(df) // 5

    print(f"\nEncontrados {n_groups} grupos.\n")

    for g in range(n_groups):

        group = df.iloc[g*5:(g+1)*5].copy()

        X = group[FEATURES].values.astype(float)

        center = X.mean(axis=0)

        distances = np.linalg.norm(X-center, axis=1)

        best = distances.argmin()

        group["Distance"] = distances

        selected.append(group.iloc[best])

        report.append({
            "Grupo": g+1,
            "Leitura": best+1,
            "Reference": group.iloc[best]["Reference"],
            "Distance": distances[best],
            "StdDistance": distances.std()
        })

    selected = pd.DataFrame(selected)
    report = pd.DataFrame(report)

    return selected, report