"""Load a REAL Karnataka crop dataset (CSV/XLSX) into the local data directory.

Usage:
    python -m src.load_data data/raw/yourfile.csv --source "APY Portal, Govt of India"
"""
import argparse
import pandas as pd
from pathlib import Path
from .config import COLUMN_MAP, REQUIRED, ROOT


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    if "state" in df.columns:
        df = df[df["state"].astype(str).str.strip().str.lower() == "karnataka"]
    df = df.rename(columns={k: v for k, v in COLUMN_MAP.items() if k in df.columns})
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise SystemExit(f"Missing columns {missing}. Add your file's column names to COLUMN_MAP in src/config.py")
    df = df[REQUIRED].copy()
    for c in ["district", "crop", "season", "year_label"]:
        df[c] = df[c].astype(str).str.strip()
    for c in ["area_ha", "production_t"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["area_ha", "production_t"])
    df = df[df["area_ha"] > 0]
    df["yield_t_per_ha"] = df["production_t"] / df["area_ha"]
    df["start_year"] = df["year_label"].str[:4].astype(int)
    return df.drop_duplicates(["year_label", "district", "crop", "season"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path")
    p.add_argument("--source", required=True, help="Name of the official source")
    a = p.parse_args()

    raw = pd.read_excel(a.path) if a.path.endswith((".xlsx", ".xls")) else pd.read_csv(a.path)
    df = clean(raw)
    df["source"] = a.source

    out_file = ROOT / "data" / "synthetic" / "crop_production.csv"
    if out_file.exists():
        existing = pd.read_csv(out_file)
        existing = existing[existing["source"] != a.source]
        df = pd.concat([existing, df], ignore_index=True)

    df.to_csv(out_file, index=False)
    print(f"Loaded {len(df)} rows from {a.source} into {out_file}")


if __name__ == "__main__":
    main()
