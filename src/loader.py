import pandas as pd

def load_csv(path):

    dados = []

    with open(path, "r", encoding="cp1252") as f:

        linhas = f.readlines()

    # ignora cabeçalho e linha vazia
    for linha in linhas[2:]:

        linha = linha.strip()

        if linha == "":
            continue

        # remove os ;;;;;;;;; finais
        linha = linha.split(";")[0]

        partes = linha.split(",")

        # queremos apenas as 12 primeiras colunas válidas
        if len(partes) >= 12:
            dados.append(partes[:12])

    colunas = [
        "Sample",
        "Point",
        "Date",
        "Material",
        "F1",
        "F2",
        "F3",
        "F4",
        "C1",
        "P1",
        "Reference",
        "Temperature"
    ]

    df = pd.DataFrame(dados, columns=colunas)

    numeros = [
        "F1",
        "F2",
        "F3",
        "F4",
        "C1",
        "P1",
        "Reference",
        "Temperature"
    ]

    for c in numeros:
        df[c] = pd.to_numeric(df[c])

    return df