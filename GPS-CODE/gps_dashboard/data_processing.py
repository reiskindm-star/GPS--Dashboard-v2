# ============================================================
# data_processing.py — Cleaning, baselines, position groups
# ============================================================

import pandas as pd
import numpy as np

from config import (
    GPS_VARIABLES, POSITION_GROUP_MAP, DEFAULT_ROLLING_WINDOW,
)
from pdf_parser import _normalize_name

PCT_VARIABLES           = ["Sprint Distance", "High Speed Running (Absolute)"]
SD_VARIABLES            = ["Sprints", "Acceleration"]
SESSION_AWARE_VARIABLES = PCT_VARIABLES + SD_VARIABLES
MAX_SPEED_VAR           = "Max Speed"


def assign_position_groups(df: pd.DataFrame) -> pd.DataFrame:
    if "Position" not in df.columns:
        df["Position Group"] = "Unknown"
        return df
    def _map(pos):
        if pd.isna(pos) or str(pos).strip() == "":
            return "Unknown"
        return POSITION_GROUP_MAP.get(str(pos).strip().upper(), "Other")
    df["Position Group"] = df["Position"].apply(_map)
    return df


def compute_athlete_baselines(df, window_days=DEFAULT_ROLLING_WINDOW, min_sessions=6):
    if "Date" not in df.columns or "Athlete" not in df.columns:
        return df
    df = df.sort_values(["Athlete", "Session Type", "Date"]).copy()
    for var in SESSION_AWARE_VARIABLES:
        if var not in df.columns:
            continue
        mean_col = f"{var}_athlete_baseline"
        sd_col   = f"{var}_athlete_sd"
        df[mean_col] = np.nan
        df[sd_col]   = np.nan
        for (athlete, session_type), grp in df.groupby(["Athlete", "Session Type"], sort=False):
            grp    = grp.sort_values("Date").copy()
            dates  = grp["Date"].values
            values = grp[var].values
            idx    = grp.index
            for i in range(len(grp)):
                cutoff       = dates[i] - np.timedelta64(1, "D")
                window_start = cutoff - np.timedelta64(window_days - 1, "D")
                mask         = (dates <= cutoff) & (dates >= window_start)
                valid        = values[mask][~np.isnan(values[mask])]
                if len(valid) >= min_sessions:
                    df.at[idx[i], mean_col] = valid.mean()
                    if len(valid) >= 2:
                        df.at[idx[i], sd_col] = valid.std(ddof=1)
    return df


def compute_cohort_baselines(df, window_days=DEFAULT_ROLLING_WINDOW, min_sessions=6):
    required = ["Date", "Position Group", "Affiliate", "Session Type"]
    if not all(c in df.columns for c in required):
        return df
    df = df.sort_values(["Affiliate", "Position Group", "Session Type", "Date"]).copy()
    for var in SESSION_AWARE_VARIABLES:
        if var not in df.columns:
            continue
        mean_col = f"{var}_cohort_baseline"
        sd_col   = f"{var}_cohort_sd"
        df[mean_col] = np.nan
        df[sd_col]   = np.nan
        for (affiliate, pos_group, session_type), grp in df.groupby(
            ["Affiliate", "Position Group", "Session Type"], sort=False
        ):
            grp    = grp.sort_values("Date").copy()
            dates  = grp["Date"].values
            values = grp[var].values
            idx    = grp.index
            for i in range(len(grp)):
                cutoff       = dates[i] - np.timedelta64(1, "D")
                window_start = cutoff - np.timedelta64(window_days - 1, "D")
                mask         = (dates <= cutoff) & (dates >= window_start)
                valid        = values[mask][~np.isnan(values[mask])]
                if len(valid) >= min_sessions:
                    df.at[idx[i], mean_col] = valid.mean()
                    if len(valid) >= 2:
                        df.at[idx[i], sd_col] = valid.std(ddof=1)
    return df


def compute_max_speed_personal_max(df):
    if MAX_SPEED_VAR not in df.columns or "Athlete" not in df.columns:
        return df
    df = df.sort_values(["Athlete", "Date"]).copy()
    df["Max_Speed_personal_max"] = np.nan
    for athlete, grp in df.groupby("Athlete", sort=False):
        grp    = grp.sort_values("Date").copy()
        dates  = grp["Date"].values
        values = grp[MAX_SPEED_VAR].values
        idx    = grp.index
        for i in range(len(grp)):
            cutoff = dates[i] - np.timedelta64(1, "D")
            prior  = values[dates <= cutoff]
            valid  = prior[~np.isnan(prior)]
            if len(valid) > 0:
                df.at[idx[i], "Max_Speed_personal_max"] = valid.max()
    return df


def compute_max_speed_4day(df):
    if MAX_SPEED_VAR not in df.columns or "Athlete" not in df.columns:
        return df
    df = df.sort_values(["Athlete", "Date"]).copy()
    df["Max_Speed_4day_max"] = np.nan
    for athlete, grp in df.groupby("Athlete", sort=False):
        grp    = grp.sort_values("Date").copy()
        dates  = grp["Date"].values
        values = grp[MAX_SPEED_VAR].values
        idx    = grp.index
        for i in range(len(grp)):
            window_start = dates[i] - np.timedelta64(6, "D")
            mask         = (dates <= dates[i]) & (dates >= window_start)
            valid        = values[mask][~np.isnan(values[mask])]
            if len(valid) > 0:
                df.at[idx[i], "Max_Speed_4day_max"] = valid.max()
    return df


def clean_gps_data(df: pd.DataFrame, game_speeds: dict) -> pd.DataFrame:
    from config import (
        PRACTICE_SPEED_HARD_CAP, PRACTICE_SPEED_MULTIPLIER,
        DISTANCE_HARD_CAP, HSR_HARD_CAP,
    )
    df = df.copy()
    if "Max Speed" in df.columns:
        bad = df["Max Speed"] > PRACTICE_SPEED_HARD_CAP
        if bad.any():
            df.loc[bad, "Max Speed"] = np.nan
    if "Max Speed" in df.columns and "Athlete" in df.columns and game_speeds:
        for idx, row in df.iterrows():
            athlete_key = _normalize_name(str(row.get("Athlete", "")))
            if athlete_key not in game_speeds:
                continue
            ceiling = game_speeds[athlete_key] * PRACTICE_SPEED_MULTIPLIER
            val     = row.get("Max Speed", np.nan)
            if pd.notna(val) and val > ceiling:
                df.at[idx, "Max Speed"] = np.nan
    if "Sprint Distance" in df.columns:
        bad = df["Sprint Distance"] > DISTANCE_HARD_CAP
        if bad.any():
            df.loc[bad, "Sprint Distance"] = np.nan
    if "High Speed Running (Absolute)" in df.columns:
        bad = df["High Speed Running (Absolute)"] > HSR_HARD_CAP
        if bad.any():
            df.loc[bad, "High Speed Running (Absolute)"] = np.nan
    return df


def process_data(df, window_days=DEFAULT_ROLLING_WINDOW, min_sessions=6, game_speeds=None):
    if df.empty:
        return df
    if game_speeds is None:
        game_speeds = {}
    df = clean_gps_data(df, game_speeds)
    df = assign_position_groups(df)
    df = compute_athlete_baselines(df, window_days=window_days, min_sessions=min_sessions)
    df = compute_cohort_baselines(df, window_days=window_days, min_sessions=min_sessions)
    df = compute_max_speed_personal_max(df)
    df = compute_max_speed_4day(df)
    return df


def filter_data(df, affiliate="All", date=None, session_type="All", athlete=None, date_range=None):
    if df.empty:
        return df
    filtered = df.copy()
    if affiliate and affiliate != "All":
        filtered = filtered[filtered["Affiliate"] == affiliate]
    if date is not None:
        filtered = filtered[filtered["Date"].dt.date == date]
    if date_range is not None:
        start, end = date_range
        if start and end:
            filtered = filtered[
                (filtered["Date"].dt.date >= start) &
                (filtered["Date"].dt.date <= end)
            ]
    if session_type and session_type != "All":
        filtered = filtered[filtered["Session Type"] == session_type]
    if athlete:
        filtered = filtered[filtered["Athlete"] == athlete]
    return filtered


def available_dates(df):
    if df.empty or "Date" not in df.columns:
        return []
    return sorted(df["Date"].dropna().dt.date.unique(), reverse=True)


def available_affiliates(df):
    if df.empty or "Affiliate" not in df.columns:
        return []
    return sorted(df["Affiliate"].dropna().unique().tolist())


def available_session_types(df):
    if df.empty or "Session Type" not in df.columns:
        return []
    return sorted(df["Session Type"].dropna().unique().tolist())


def available_athletes(df):
    if df.empty or "Athlete" not in df.columns:
        return []
    return sorted(df["Athlete"].dropna().unique().tolist())
