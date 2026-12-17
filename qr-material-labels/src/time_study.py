"""Compare labeling-and-receiving time before and after QR labels.

Input is a simple time study log (CSV): one row per material handled, with the
method used ("manual" = hand-written label + keyed ERP entry, "qr" = printed QR
label + one scan) and the seconds it took. The script reports the average time,
the percentage saved, and the labor hours saved per week at a given volume.

The sample file in data/ is SYNTHETIC and only shows the method. Replace it
with a real time study before quoting any result.

Usage:
    python src/time_study.py data/time_study_sample.csv --weekly-volume 1500
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def compare(df: pd.DataFrame, weekly_volume: int) -> dict:
    g = df.groupby("method")["seconds"].agg(["count", "mean", "median"])
    manual, qr = g.loc["manual", "mean"], g.loc["qr", "mean"]
    saved_pct = 100 * (manual - qr) / manual
    hours_saved = (manual - qr) * weekly_volume / 3600
    errors = df.groupby("method")["keying_error"].mean() * 100 if "keying_error" in df else None
    return {
        "samples": g["count"].to_dict(),
        "avg_seconds_manual": round(manual, 1),
        "avg_seconds_qr": round(qr, 1),
        "time_saved_pct": round(saved_pct, 1),
        "labor_hours_saved_per_week": round(hours_saved, 1),
        "error_rate_pct": None if errors is None else errors.round(1).to_dict(),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--weekly-volume", type=int, default=1500, help="materials labeled per week")
    a = ap.parse_args()
    for k, v in compare(pd.read_csv(a.csv), a.weekly_volume).items():
        print(f"{k:28} {v}")


if __name__ == "__main__":
    main()
