# NIR Calibration Assistant

Small utility to load near-infrared (NIR) calibration readings, compute simple statistics, select representative samples per group, and export the selected calibration readings.

## Features

- Load `data/calibration.csv` into a cleaned `pandas` DataFrame
- Print descriptive statistics and correlation matrix
- Select one representative reading per group of 10 using feature-centroid distance
- Export selected calibration rows to `results/calibration_selected.csv`

## Requirements

Install dependencies:

```bash
pip install -r requirements.txt
```

(See `requirements.txt` for full dependency list.)

## Quick start

Run the project from the workspace root:

```powershell
python main.py
```

This will:
- load `data/calibration.csv`
- print a brief statistics report
- select representative calibration readings per 10-row group
- write `results/calibration_selected.csv`

## Project structure

- `main.py` — program entrypoint
- `src/loader.py` — CSV parsing and DataFrame creation
- `src/statistics.py` — descriptive stats and correlation
- `src/plotting.py` — simple plotting helpers (MATPLOTLIB)
- `src/regression.py` — linear regression helper (scikit-learn)
- `src/sample_selection.py` — select representative samples per group
- `src/export.py` — export selected rows to CSV
- `data/` — input CSVs
- `results/` — generated outputs

## Data expectations

The loader expects the input file `data/calibration.csv` to contain at least 12 comma-separated fields per (usable) line and uses CP1252 encoding when reading. Numeric columns used by the code include: `F1,F2,F3,F4,C1,P1,Reference,Temperature`.

## Notes & suggestions

- The CSV loader uses a custom line parser — for robustness consider migrating to `pandas.read_csv()` with explicit separators and `usecols`.
- `src/regression.py` currently selects features with `df.iloc[:,1:-1]`, which may include non-numeric columns; consider selecting feature columns explicitly.
- Add input validation and clearer CLI/arguments for file paths and group size.

## License

Add a license if you want this repository public. MIT is a reasonable default.
