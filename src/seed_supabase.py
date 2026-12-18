"""Seed AgriSense synthetic Karnataka datasets into Supabase Postgres via PostgREST.

Run: python -m src.seed_supabase
"""

from __future__ import annotations

import math
import httpx
import pandas as pd

from .config import ROOT, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL

DATA_DIR = ROOT / "data"
SYN_DIR = DATA_DIR / "synthetic"

DEFAULT_COST_PER_HA: dict[str, float] = {
    "Arecanut": 220000.0,
    "Tomato": 165000.0,
    "Sugarcane": 145000.0,
    "Coffee": 110000.0,
    "Cotton": 68000.0,
    "Paddy": 62000.0,
    "Cashew": 58000.0,
    "Groundnut": 52000.0,
    "Maize": 48000.0,
    "Redgram": 40000.0,
    "Sunflower": 40000.0,
    "Bengalgram": 38000.0,
    "Ragi": 38000.0,
    "Jowar": 32000.0,
}


def _read_csv(name: str) -> pd.DataFrame:
    for base in (DATA_DIR, SYN_DIR):
        p = base / f"{name}.csv"
        if p.is_file():
            return pd.read_csv(p)
    raise FileNotFoundError(f"CSV dataset not found: {name}.csv")


def _clean_records(records: list[dict]) -> list[dict]:
    cleaned: list[dict] = []
    for rec in records:
        row: dict = {}
        for k, v in rec.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                row[k] = None
            elif hasattr(v, "item"):
                row[k] = v.item()
            else:
                row[k] = v
        cleaned.append(row)
    return cleaned


def _upsert_batches(
    client: httpx.Client,
    table: str,
    records: list[dict],
    on_conflict: str,
    batch_size: int = 800,
) -> None:
    if not records:
        return
    headers = {
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    for i in range(0, len(records), batch_size):
        chunk = _clean_records(records[i : i + batch_size])
        resp = client.post(
            f"/rest/v1/{table}",
            params={"on_conflict": on_conflict},
            headers=headers,
            json=chunk,
        )
        if resp.status_code >= 400:
            raise RuntimeError(f"Upsert failed for {table} (batch {i}): HTTP {resp.status_code} {resp.text[:400]}")


def _fetch_id_map(client: httpx.Client, table: str, key_col: str) -> dict[str, int]:
    resp = client.get(f"/rest/v1/{table}", params={"select": f"id,{key_col}", "limit": "1000"})
    resp.raise_for_status()
    return {str(r[key_col]): int(r["id"]) for r in resp.json()}


def main() -> None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise SystemExit("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in .env before seeding.")

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }

    dist_df = _read_csv("districts")
    crop_df = _read_csv("crop_production")
    soil_df = _read_csv("soil_profile")
    land_df = _read_csv("land_use")
    price_df = _read_csv("mandi_prices")
    msp_df = _read_csv("msp")
    rain_df = _read_csv("rainfall_monthly")
    temp_df = _read_csv("temperature_monthly")

    # Deduplicate safety on unique keys in case raw CSV has duplicate rows
    crop_df = crop_df.drop_duplicates(subset=["district", "crop", "season", "start_year"], keep="last")
    land_df = land_df.drop_duplicates(subset=["district", "start_year"], keep="last")
    price_df = price_df.drop_duplicates(subset=["crop", "start_year", "month"], keep="last")
    msp_df = msp_df.drop_duplicates(subset=["crop", "start_year"], keep="last")
    rain_df = rain_df.drop_duplicates(subset=["district", "start_year", "month"], keep="last")
    temp_df = temp_df.drop_duplicates(subset=["district", "start_year", "month"], keep="last")

    # Build crops master table rows
    season_modes = crop_df.groupby("crop")["season"].agg(lambda s: str(s.mode().iloc[0])).to_dict()
    all_crops = sorted(set(crop_df["crop"]).union(set(price_df["crop"])).union(set(msp_df["crop"])))
    crops_rows = [
        {
            "crop": c,
            "default_season": season_modes.get(c, "Kharif"),
            "est_cost_per_ha": float(DEFAULT_COST_PER_HA.get(c, 50000.0)),
        }
        for c in all_crops
    ]

    with httpx.Client(base_url=SUPABASE_URL, headers=headers, timeout=30.0) as client:
        _upsert_batches(client, "districts", dist_df.to_dict("records"), on_conflict="district")
        _upsert_batches(client, "crops", crops_rows, on_conflict="crop")

        dist_ids = _fetch_id_map(client, "districts", "district")
        crop_ids = _fetch_id_map(client, "crops", "crop")

        soil_df = soil_df.copy()
        soil_df["district_id"] = soil_df["district"].map(dist_ids)
        _upsert_batches(client, "soil_profile", soil_df.to_dict("records"), on_conflict="district_id")

        crop_df = crop_df.copy()
        crop_df["district_id"] = crop_df["district"].map(dist_ids)
        crop_df["crop_id"] = crop_df["crop"].map(crop_ids)
        _upsert_batches(client, "crop_production", crop_df.to_dict("records"), on_conflict="district_id,crop_id,season,start_year")

        land_df = land_df.copy()
        land_df["district_id"] = land_df["district"].map(dist_ids)
        _upsert_batches(client, "land_use", land_df.to_dict("records"), on_conflict="district_id,start_year")

        price_df = price_df.copy()
        price_df["crop_id"] = price_df["crop"].map(crop_ids)
        _upsert_batches(client, "mandi_prices", price_df.to_dict("records"), on_conflict="crop_id,start_year,month")

        msp_df = msp_df.copy()
        msp_df["crop_id"] = msp_df["crop"].map(crop_ids)
        _upsert_batches(client, "msp", msp_df.to_dict("records"), on_conflict="crop_id,start_year")

        rain_df = rain_df.copy()
        rain_df["district_id"] = rain_df["district"].map(dist_ids)
        _upsert_batches(client, "rainfall_monthly", rain_df.to_dict("records"), on_conflict="district_id,start_year,month")

        temp_df = temp_df.copy()
        temp_df["district_id"] = temp_df["district"].map(dist_ids)
        _upsert_batches(client, "temperature_monthly", temp_df.to_dict("records"), on_conflict="district_id,start_year,month")

    print(
        f"Seeded Supabase: districts={len(dist_df)}, crops={len(crops_rows)}, soil={len(soil_df)}, "
        f"crop_production={len(crop_df)}, land_use={len(land_df)}, mandi_prices={len(price_df)}, "
        f"msp={len(msp_df)}, rainfall_monthly={len(rain_df)}, temperature_monthly={len(temp_df)}"
    )


if __name__ == "__main__":
    main()
