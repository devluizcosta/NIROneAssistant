from src.loader import load_csv
from src.statistics import describe
from src.statistics import correlation
from src.plotting import plot_reference
from src.regression import linear_regression
from src.sample_selection import select_best_samples
from src.export import export_selected

def main():

    df = load_csv("data/calibration.csv")

    print(df.head())

    describe(df)

    corr = correlation(df)

    print(corr)

    #plot_reference(df)

    #linear_regression(df)

    selected, report = select_best_samples(df)

    print("\n============================")
    print("LEITURAS ESCOLHIDAS")
    print("============================")

    print(report)

    export_selected(selected)


if __name__ == "__main__":

    main()