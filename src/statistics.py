import pandas as pd

def describe(df):
    print("\n========================")
    print("ESTATÍSTICAS")
    print("========================")
    print(df.describe())

def correlation(df):
    corr = df.corr(numeric_only=True)
    return corr