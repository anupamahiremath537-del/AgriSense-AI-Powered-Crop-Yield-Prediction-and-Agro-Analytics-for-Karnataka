"""AgriSense database access layer backed by Supabase Postgres with offline CSV fallback."""

from __future__ import annotations

import uuid
import httpx
import pandas as pd

from .config import ROOT, SUPABASE_KEY, SUPABASE_URL

import os

DATA_DIR = ROOT / "data"
SYN_DIR = DATA_DIR / "synthetic"

_SUPABASE_PUBLIC_KEY = (
    os.getenv("SUPABASE_KEY", "").strip()
    or os.getenv("SUPABASE_ANON_KEY", "").strip()
    or SUPABASE_KEY
)

_TABLE_SELECTS: dict[str, str] = {
    "districts": "district,zone,lat,lon",
    "crops": "crop,default_season,est_cost_per_ha",
    "soil_profile": "district,soil_type,ph,organic_carbon_pct,nitrogen_kg_ha,phosphorus_kg_ha,potassium_kg_ha",
    "crop_production": "year_label,start_year,district,crop,season,area_ha,production_t,yield_t_per_ha,source",
    "land_use": "year_label,start_year,district,geographical_area_ha,net_sown_ha,irrigated_ha,irrigation_pct",
    "mandi_prices": "start_year,month,crop,modal_price_rs_qtl",
    "msp": "start_year,crop,msp_rs_qtl",
    "rainfall_monthly": "district,start_year,month,rainfall_mm",
    "temperature_monthly": "district,start_year,month,avg_temp_c",
}


def _read_csv_fallback(name: str) -> pd.DataFrame:
    for base in (DATA_DIR, SYN_DIR):
        p = base / f"{name}.csv"
        if p.is_file():
            return pd.read_csv(p)
    return pd.DataFrame()


def _supabase_headers(bearer_token: str | None = None) -> dict[str, str]:
    api_key = _SUPABASE_PUBLIC_KEY
    token = bearer_token or api_key
    return {
        "apikey": api_key,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def _fetch_all_from_supabase(
    relation: str,
    select_cols: str,
    order_col: str | None = "id.asc",
    page_size: int = 1000,
) -> pd.DataFrame:
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY:
        return pd.DataFrame()

    rows: list[dict] = []
    offset = 0
    headers = _supabase_headers()

    try:
        with httpx.Client(base_url=SUPABASE_URL, headers=headers, timeout=15.0) as client:
            while True:
                params: dict[str, str | int] = {
                    "select": select_cols,
                    "limit": page_size,
                    "offset": offset,
                }
                if order_col:
                    params["order"] = order_col
                resp = client.get(f"/rest/v1/{relation}", params=params)
                if resp.status_code >= 400:
                    return pd.DataFrame()
                batch = resp.json()
                if not isinstance(batch, list) or not batch:
                    break
                rows.extend(batch)
                if len(batch) < page_size:
                    break
                offset += page_size
    except httpx.HTTPError:
        return pd.DataFrame()

    return pd.DataFrame(rows) if rows else pd.DataFrame()


def read_table(name: str) -> pd.DataFrame:
    """Reads an agricultural table from Supabase Postgres, falling back to local CSVs if offline."""
    select_cols = _TABLE_SELECTS.get(name)
    if select_cols:
        df = _fetch_all_from_supabase(name, select_cols, order_col="id.asc")
        if not df.empty:
            return df
    return _read_csv_fallback(name)


def read_crop_data() -> pd.DataFrame:
    return read_table("crop_production")


def crop_with_weather() -> pd.DataFrame:
    """Fetches pre-joined crop production and annual climate metrics via Supabase view `v_crop_with_weather`."""
    view_cols = (
        "year_label,start_year,district,crop,season,area_ha,"
        "production_t,yield_t_per_ha,source,annual_rain_mm,avg_temp_c"
    )
    df = _fetch_all_from_supabase(
        "v_crop_with_weather",
        view_cols,
        order_col="start_year.asc,district.asc,crop.asc,season.asc",
    )
    if not df.empty:
        return df

    c = read_crop_data()
    r = read_table("rainfall_monthly")
    t = read_table("temperature_monthly")
    if c.empty or r.empty or t.empty:
        return c
    ra = r.groupby(["district", "start_year"], as_index=False)["rainfall_mm"].sum().rename(columns={"rainfall_mm": "annual_rain_mm"})
    ta = t.groupby(["district", "start_year"], as_index=False)["avg_temp_c"].mean()
    return c.merge(ra, on=["district", "start_year"], how="left").merge(ta, on=["district", "start_year"], how="left")


def _lookup_fk_id(table: str, key_col: str, key_val: str) -> int | None:
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY:
        return None
    try:
        resp = httpx.get(
            f"{SUPABASE_URL}/rest/v1/{table}",
            headers=_supabase_headers(),
            params={"select": "id", key_col: f"eq.{key_val}", "limit": 1},
            timeout=5.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data and isinstance(data, list):
                return int(data[0]["id"])
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return None


def _is_valid_uuid(val: str) -> bool:
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, TypeError):
        return False


def log_prediction(
    user: dict | None,
    district: str,
    crop: str,
    target_year: int,
    area_ha: float,
    rainfall_mm: float,
    avg_temp_c: float,
    predicted_yield_t_per_ha: float,
    expected_price_rs_qtl: float,
    cultivation_cost_per_ha: float,
    gross_revenue_rs: float,
    net_profit_rs: float,
    roi_pct: float,
) -> bool:
    """Persists a farmer's Yield & Profit prediction into `public.prediction_logs` via user JWT RLS."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY or not isinstance(user, dict):
        return False
    user_id = str(user.get("id") or "")
    access_token = str(user.get("access_token") or "")
    if not _is_valid_uuid(user_id) or not access_token:
        return False

    payload = {
        "user_id": user_id,
        "district_id": _lookup_fk_id("districts", "district", district),
        "crop_id": _lookup_fk_id("crops", "crop", crop),
        "district": district,
        "crop": crop,
        "target_year": int(target_year),
        "area_ha": float(area_ha),
        "rainfall_mm": float(rainfall_mm),
        "avg_temp_c": float(avg_temp_c),
        "predicted_yield_t_per_ha": float(predicted_yield_t_per_ha),
        "expected_price_rs_qtl": float(round(expected_price_rs_qtl, 2)),
        "cultivation_cost_per_ha": float(round(cultivation_cost_per_ha, 2)),
        "gross_revenue_rs": float(round(gross_revenue_rs, 2)),
        "net_profit_rs": float(round(net_profit_rs, 2)),
        "roi_pct": float(round(roi_pct, 2)),
    }
    try:
        headers = _supabase_headers(bearer_token=access_token)
        headers["Prefer"] = "return=minimal"
        resp = httpx.post(
            f"{SUPABASE_URL}/rest/v1/prediction_logs",
            headers=headers,
            json=payload,
            timeout=8.0,
        )
        return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False


def fetch_prediction_logs(user: dict | None, limit: int = 10) -> pd.DataFrame:
    """Fetches the signed-in user's recent saved predictions from `public.prediction_logs`."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY or not isinstance(user, dict):
        return pd.DataFrame()
    user_id = str(user.get("id") or "")
    access_token = str(user.get("access_token") or "")
    if not _is_valid_uuid(user_id) or not access_token:
        return pd.DataFrame()

    try:
        resp = httpx.get(
            f"{SUPABASE_URL}/rest/v1/prediction_logs",
            headers=_supabase_headers(bearer_token=access_token),
            params={
                "select": (
                    "created_at,district,crop,target_year,area_ha,"
                    "predicted_yield_t_per_ha,expected_price_rs_qtl,"
                    "cultivation_cost_per_ha,gross_revenue_rs,net_profit_rs,roi_pct"
                ),
                "order": "created_at.desc",
                "limit": int(limit),
            },
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and data:
                return pd.DataFrame(data)
    except httpx.HTTPError:
        pass
    return pd.DataFrame()


def _call_rpc(fn_name: str, payload: dict | None = None) -> pd.DataFrame:
    """Calls a Postgres SECURITY INVOKER RPC function via Supabase PostgREST."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY:
        return pd.DataFrame()
    try:
        resp = httpx.post(
            f"{SUPABASE_URL}/rest/v1/rpc/{fn_name}",
            headers=_supabase_headers(),
            json=payload or {},
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and data:
                return pd.DataFrame(data)
    except httpx.HTTPError:
        pass
    return pd.DataFrame()


def fetch_annual_rainfall(rain_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Gets Karnataka annual average rainfall via Supabase RPC (`rpc_annual_rainfall`)."""
    rpc_df = _call_rpc("rpc_annual_rainfall")
    if not rpc_df.empty:
        return rpc_df
    rdf = rain_df if (rain_df is not None and not rain_df.empty) else read_table("rainfall_monthly")
    if rdf.empty:
        return pd.DataFrame(columns=["start_year", "rainfall_mm"])
    an = rdf.groupby(["start_year"], as_index=False).rainfall_mm.sum()
    an["rainfall_mm"] /= max(1, rdf.district.nunique())
    return an


def fetch_district_climate_profile(
    district: str,
    year_from: int,
    year_to: int,
    rain_df: pd.DataFrame | None = None,
    temp_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Gets 12-month climate profile for one district via indexed Postgres RPC."""
    rpc_df = _call_rpc(
        "rpc_district_climate_profile",
        {"p_district": district, "p_year_from": int(year_from), "p_year_to": int(year_to)},
    )
    if not rpc_df.empty:
        return rpc_df.sort_values("month")

    rdf = rain_df if (rain_df is not None and not rain_df.empty) else read_table("rainfall_monthly")
    tdf = temp_df if (temp_df is not None and not temp_df.empty) else read_table("temperature_monthly")
    ra = rdf[(rdf.district == district) & rdf.start_year.between(year_from, year_to)].groupby("month").rainfall_mm.mean()
    te = tdf[(tdf.district == district) & tdf.start_year.between(year_from, year_to)].groupby("month").avg_temp_c.mean()
    return pd.DataFrame({"month": ra.index, "rainfall_mm": ra.values, "avg_temp_c": te.reindex(ra.index).values})


def fetch_land_use_by_zone(
    land_df: pd.DataFrame | None = None,
    dist_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Gets zone-wise irrigated share (%) by year via Postgres RPC (`rpc_land_use_by_zone`)."""
    rpc_df = _call_rpc("rpc_land_use_by_zone")
    if not rpc_df.empty:
        return rpc_df
    ldf = land_df if (land_df is not None and not land_df.empty) else read_table("land_use")
    ddf = dist_df if (dist_df is not None and not dist_df.empty) else read_table("districts")
    return ldf.merge(ddf[["district", "zone"]], on="district").groupby(["start_year", "zone"], as_index=False).irrigation_pct.mean()


def fetch_market_profitability(
    year: int,
    crop_df: pd.DataFrame | None = None,
    price_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Gets per-crop gross revenue/ha for a given year via Postgres RPC (`rpc_market_profitability`)."""
    rpc_df = _call_rpc("rpc_market_profitability", {"p_year": int(year)})
    if not rpc_df.empty:
        return rpc_df
    cdf = crop_df if (crop_df is not None and not crop_df.empty) else read_crop_data()
    pdf = price_df if (price_df is not None and not price_df.empty) else read_table("mandi_prices")
    y = cdf[cdf.start_year == year].groupby("crop").agg(a=("area_ha", "sum"), p=("production_t", "sum"))
    y["yield_t_per_ha"] = y.p / y.a
    pr = pdf[pdf.start_year == year].groupby("crop").modal_price_rs_qtl.mean()
    y["modal_price_rs_qtl"] = pr
    y["revenue_per_ha"] = y["yield_t_per_ha"] * 10.0 * pr
    return y.dropna().reset_index()[["crop", "yield_t_per_ha", "modal_price_rs_qtl", "revenue_per_ha"]].sort_values(
        "revenue_per_ha", ascending=False
    )


def fetch_top_districts_for_crop(
    crop: str,
    year: int,
    crop_df: pd.DataFrame | None = None,
    limit: int = 10,
) -> pd.DataFrame:
    """Gets top N producing districts for a crop & year via indexed Postgres RPC."""
    rpc_df = _call_rpc(
        "rpc_top_districts_for_crop",
        {"p_crop": crop, "p_year": int(year), "p_limit": int(limit)},
    )
    if not rpc_df.empty:
        return rpc_df
    cdf = crop_df if (crop_df is not None and not crop_df.empty) else read_crop_data()
    return cdf[(cdf.crop == crop) & (cdf.start_year == year)].nlargest(limit, "production_t")[
        ["district", "production_t", "yield_t_per_ha"]
    ]


def fetch_chat_history(user: dict | None, limit: int = 50) -> list[tuple[str, str]]:
    """Loads persisted Ask AgriSense chat messages for the authenticated user from Supabase."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY or not isinstance(user, dict):
        return []
    user_id = str(user.get("id") or "")
    access_token = str(user.get("access_token") or "")
    if not _is_valid_uuid(user_id) or not access_token:
        return []

    try:
        resp = httpx.get(
            f"{SUPABASE_URL}/rest/v1/chat_history",
            headers=_supabase_headers(bearer_token=access_token),
            params={"select": "role,message", "order": "created_at.asc", "limit": int(limit)},
            timeout=8.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                return [(str(r["role"]), str(r["message"])) for r in data if "role" in r and "message" in r]
    except httpx.HTTPError:
        pass
    return []


def save_chat_message(user: dict | None, role: str, message: str, lang: str = "en") -> bool:
    """Persists a single Ask AgriSense chat turn to `public.chat_history` via user JWT RLS."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY or not isinstance(user, dict):
        return False
    user_id = str(user.get("id") or "")
    access_token = str(user.get("access_token") or "")
    if not _is_valid_uuid(user_id) or not access_token or role not in ("user", "assistant"):
        return False

    try:
        headers = _supabase_headers(bearer_token=access_token)
        headers["Prefer"] = "return=minimal"
        resp = httpx.post(
            f"{SUPABASE_URL}/rest/v1/chat_history",
            headers=headers,
            json={"user_id": user_id, "role": role, "message": message, "lang": lang},
            timeout=8.0,
        )
        return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False


def clear_chat_history(user: dict | None) -> bool:
    """Deletes all saved Ask AgriSense messages for the authenticated user."""
    if not SUPABASE_URL or not _SUPABASE_PUBLIC_KEY or not isinstance(user, dict):
        return False
    user_id = str(user.get("id") or "")
    access_token = str(user.get("access_token") or "")
    if not _is_valid_uuid(user_id) or not access_token:
        return False

    try:
        resp = httpx.delete(
            f"{SUPABASE_URL}/rest/v1/chat_history",
            headers=_supabase_headers(bearer_token=access_token),
            params={"user_id": f"eq.{user_id}"},
            timeout=8.0,
        )
        return 200 <= resp.status_code < 300
    except httpx.HTTPError:
        return False

