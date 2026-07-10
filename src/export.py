def export_selected(df):

    df.to_csv(
        "results/calibration_selected.csv",
        index=False
    )

    print("\nCSV salvo em results/calibration_selected.csv")