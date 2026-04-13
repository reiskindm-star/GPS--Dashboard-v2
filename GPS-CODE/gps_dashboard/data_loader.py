# ============================================================
# data_loader.py — Google Sheet import pipeline
# ============================================================

import io
import logging

import numpy as np
import pandas as pd
import requests
import streamlit as st

from config import (
    SHEET_ID, AFFILIATE_TABS, EXCLUDED_TABS,
    COLUMN_MAP, GPS_VARIABLES, CACHE_TTL_SECONDS,
)

logger = logging.getLogger(__name__)


def _gid_csv_url(gid: int) -> str:
    return f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}"


def _gviz_csv_url(tab_name: str) -> str:
    encoded = requests.utils.quote(tab_name)
    return f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={encoded}"


def _standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip() for c in df.columns]
    rename = {}
    for col in df.columns:
        key = col.lower().strip()
        if key in COLUMN_MAP:
            rename[col] = COLUMN_MAP[key]
    return df.rename(columns=rename)


def _parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce", dayfirst=False)
    return df


def _coerce_numerics(df: pd.DataFrame) -> pd.DataFrame:
    for var in GPS_VARIABLES:
        if var in df.columns:
            if df[var].dtype == object:
                df[var] = df[var].astype(str).str.replace(r"[,$%]", "", regex=True)
            df[var] = pd.to_numeric(df[var], errors="coerce")
            df[var] = df[var].replace(0, np.nan)
    return df


def _finalize(df: pd.DataFrame, tab_name: str) -> pd.DataFrame:
    df = _standardize_columns(df)
    df = _parse_dates(df)
    df = _coerce_numerics(df)
    df["Affiliate"] = tab_name
    for col, default in [("Athlete", "Unknown"), ("Session Type", "Unknown"), ("Position", "")]:
        if col not in df.columns:
            df[col] = default
        df[col] = df[col].fillna(default)
    df.dropna(how="all", inplace=True)
    gps_present = [v for v in GPS_VARIABLES if v in df.columns]
    if gps_present:
        mask_no_athlete = df["Athlete"].isin(["", "Unknown"])
        mask_no_gps     = df[gps_present].isna().all(axis=1)
        df = df[~(mask_no_athlete & mask_no_gps)]
    return df


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def _fetch_tab(tab_name: str, gid) -> pd.DataFrame:
    urls_to_try = []
    if gid is not None:
        urls_to_try.append(("GID export", _gid_csv_url(gid)))
    urls_to_try.append(("gviz name", _gviz_csv_url(tab_name)))

    last_error = None
    for method, url in urls_to_try:
        try:
            resp = requests.get(url, timeout=25)
            if "accounts.google.com" in resp.url or resp.status_code == 302:
                st.error("🔒 Sheet is not publicly accessible. File → Share → Anyone with the link → Viewer")
                return pd.DataFrame()
            resp.raise_for_status()
            content = resp.text.strip()
            if not content or len(content) < 10:
                last_error = f"{tab_name} ({method}): empty response"
                continue
            df = pd.read_csv(io.StringIO(content))
            if df.shape[1] < 2:
                last_error = f"{tab_name} ({method}): too few columns"
                continue
            return _finalize(df, tab_name)
        except requests.exceptions.Timeout:
            last_error = f"{tab_name} ({method}): timed out"
        except Exception as e:
            last_error = f"{tab_name} ({method}): {e}"

    logger.warning(last_error)
    return pd.DataFrame()


def load_all_data() -> pd.DataFrame:
    frames = []
    failed = []
    for tab_name, gid in AFFILIATE_TABS.items():
        if tab_name in EXCLUDED_TABS:
            continue
        df = _fetch_tab(tab_name, gid)
        if df.empty:
            failed.append(tab_name)
        else:
            frames.append(df)
    if failed:
        st.sidebar.warning(f"No data for: {', '.join(failed)}")
    if not frames:
        return pd.DataFrame()
    master = pd.concat(frames, ignore_index=True)
    if "Date" in master.columns:
        master.sort_values("Date", ascending=False, inplace=True, ignore_index=True)
    return master


def clear_cache():
    _fetch_tab.clear()


def diagnose_sheet() -> dict:
    results = {}
    for tab_name, gid in AFFILIATE_TABS.items():
        if tab_name in EXCLUDED_TABS:
            continue
        try:
            url  = _gid_csv_url(gid) if gid else _gviz_csv_url(tab_name)
            resp = requests.get(url, timeout=15)
            if "accounts.google.com" in resp.url:
                results[tab_name] = {"status": "🔒 Private", "rows": 0, "cols": 0}
                continue
            resp.raise_for_status()
            df  = pd.read_csv(io.StringIO(resp.text))
            df  = _standardize_columns(df)
            gps = [v for v in GPS_VARIABLES if v in df.columns]
            results[tab_name] = {
                "status":            "✅ OK",
                "rows":              len(df),
                "cols":              df.shape[1],
                "gps_columns_found": gps,
                "all_columns":       df.columns.tolist(),
            }
        except Exception as e:
            results[tab_name] = {"status": f"❌ Error: {e}", "rows": 0, "cols": 0}
    return results
