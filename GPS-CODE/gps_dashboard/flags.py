# ============================================================
# flags.py — Red flag detection
#
# Max Speed rule:
#   Personal best = highest across game YTD peak OR practice
#   7-day window checks ALL top 5 game efforts (by date) + practice
#   If they hit 90% in ANY game effort OR practice → no flag
# ============================================================

import pandas as pd
import numpy as np
from datetime import datetime
from config import RED_FLAG_THRESHOLDS

SD_VARIABLES        = ["Sprints", "Acceleration"]
SD_THRESHOLD        = 2.0
PCT_VARIABLES       = ["Sprint Distance", "High Speed Running (Absolute)"]
MAX_SPEED_VAR       = "Max Speed"
MAX_SPEED_THRESHOLD = 0.90
MAX_SPEED_WINDOW    = 7


def _date_str_to_datetime(date_str: str):
    try:
        parts = date_str.split("/")
        if len(parts) == 3:
            return datetime(int(parts[2]), int(parts[0]), int(parts[1]))
    except Exception:
        pass
    return None


def evaluate_flags(df: pd.DataFrame, game_speeds: dict = None,
                   game_efforts: dict = None) -> pd.DataFrame:
    if df.empty:
        df["is_flagged"]      = False
        df["flag_reasons"]    = [[] for _ in range(len(df))]
        df["flag_reason_str"] = ""
        return df

    if game_speeds  is None: game_speeds  = {}
    if game_efforts is None: game_efforts = {}

    df          = df.copy()
    all_reasons = [[] for _ in range(len(df))]
    sess_values = df["Session Type"].values if "Session Type" in df.columns else [""] * len(df)

    # ── SD variables ──────────────────────────────────────────
    for var in SD_VARIABLES:
        if var not in df.columns:
            continue
        values     = df[var].values
        athlete_bl = df[f"{var}_athlete_baseline"].values if f"{var}_athlete_baseline" in df.columns else np.full(len(df), np.nan)
        athlete_sd = df[f"{var}_athlete_sd"].values       if f"{var}_athlete_sd"       in df.columns else np.full(len(df), np.nan)
        cohort_bl  = df[f"{var}_cohort_baseline"].values  if f"{var}_cohort_baseline"  in df.columns else np.full(len(df), np.nan)
        cohort_sd  = df[f"{var}_cohort_sd"].values        if f"{var}_cohort_sd"        in df.columns else np.full(len(df), np.nan)
        for i, (val, a_bl, a_sd, c_bl, c_sd, sess) in enumerate(
            zip(values, athlete_bl, athlete_sd, cohort_bl, cohort_sd, sess_values)
        ):
            if pd.isna(val):
                continue
            sess_label = f"{sess} day" if sess else "session"
            if not pd.isna(a_bl) and not pd.isna(a_sd) and a_sd > 0:
                z = (val - a_bl) / a_sd
                if z > SD_THRESHOLD:
                    all_reasons[i].append(f"{var} is {z:.1f} SD above their {sess_label} average ({val:.1f} vs avg {a_bl:.1f}, SD {a_sd:.1f})")
                elif z < -SD_THRESHOLD:
                    all_reasons[i].append(f"{var} is {abs(z):.1f} SD below their {sess_label} average ({val:.1f} vs avg {a_bl:.1f}, SD {a_sd:.1f})")
            if not pd.isna(a_bl) and not pd.isna(c_bl) and not pd.isna(c_sd) and c_sd > 0:
                z = (val - c_bl) / c_sd
                if z > SD_THRESHOLD:
                    all_reasons[i].append(f"{var} is {z:.1f} SD above positional cohort {sess_label} average ({val:.1f} vs cohort avg {c_bl:.1f}, SD {c_sd:.1f})")
                elif z < -SD_THRESHOLD:
                    all_reasons[i].append(f"{var} is {abs(z):.1f} SD below positional cohort {sess_label} average ({val:.1f} vs cohort avg {c_bl:.1f}, SD {c_sd:.1f})")

    # ── PCT variables ─────────────────────────────────────────
    for var in PCT_VARIABLES:
        if var not in df.columns:
            continue
        cfg        = RED_FLAG_THRESHOLDS.get(var, {})
        self_high  = cfg.get("self_high",  0.15)
        self_low   = cfg.get("self_low",   0.15)
        group_high = cfg.get("group_high", 0.15)
        group_low  = cfg.get("group_low",  0.15)
        values     = df[var].values
        athlete_bl = df[f"{var}_athlete_baseline"].values if f"{var}_athlete_baseline" in df.columns else np.full(len(df), np.nan)
        cohort_bl  = df[f"{var}_cohort_baseline"].values  if f"{var}_cohort_baseline"  in df.columns else np.full(len(df), np.nan)
        for i, (val, a_bl, c_bl, sess) in enumerate(zip(values, athlete_bl, cohort_bl, sess_values)):
            if pd.isna(val):
                continue
            sess_label = f"{sess} day" if sess else "session"
            if not pd.isna(a_bl) and a_bl > 0:
                pct = (val - a_bl) / a_bl
                if pct > self_high:
                    all_reasons[i].append(f"{var} is {abs(pct)*100:.0f}% above their {sess_label} average ({val:.1f} vs baseline {a_bl:.1f})")
                elif pct < -self_low:
                    all_reasons[i].append(f"{var} is {abs(pct)*100:.0f}% below their {sess_label} average ({val:.1f} vs baseline {a_bl:.1f})")
            if not pd.isna(a_bl) and not pd.isna(c_bl) and c_bl > 0:
                pct = (val - c_bl) / c_bl
                if pct > group_high:
                    all_reasons[i].append(f"{var} is {abs(pct)*100:.0f}% above positional cohort {sess_label} average ({val:.1f} vs cohort {c_bl:.1f})")
                elif pct < -group_low:
                    all_reasons[i].append(f"{var} is {abs(pct)*100:.0f}% below positional cohort {sess_label} average ({val:.1f} vs cohort {c_bl:.1f})")

    # ── Max Speed: game Top 5 + practice combined ─────────────
    if MAX_SPEED_VAR in df.columns and "Athlete" in df.columns and "Date" in df.columns:
        from pdf_parser import _normalize_name
        df = df.sort_values(["Athlete", "Date"]).copy()

        for athlete, grp in df.groupby("Athlete", sort=False):
            grp     = grp.sort_values("Date").copy()
            dates   = grp["Date"].values
            speeds  = grp[MAX_SPEED_VAR].values
            idx     = grp.index.tolist()

            athlete_key   = _normalize_name(str(athlete))
            game_ytd_peak = game_speeds.get(athlete_key)
            game_history  = game_efforts.get(athlete_key, [])

            # Personal best = max of game YTD peak + all practice speeds
            practice_all_max = np.nanmax(speeds) if not np.all(np.isnan(speeds)) else None
            candidates = [x for x in [game_ytd_peak, practice_all_max] if x is not None]
            if not candidates:
                continue
            true_pb   = max(candidates)
            threshold = true_pb * MAX_SPEED_THRESHOLD

            for i in range(len(grp)):
                p_max = grp["Max_Speed_personal_max"].iloc[i] if "Max_Speed_personal_max" in grp.columns else np.nan
                if pd.isna(p_max):
                    continue

                current_date    = pd.Timestamp(dates[i]).to_pydatetime().replace(tzinfo=None)
                window_start_dt = current_date - pd.Timedelta(days=MAX_SPEED_WINDOW - 1)

                # ── Check practice speeds in 7-day window ─────
                window_start_np    = dates[i] - np.timedelta64(MAX_SPEED_WINDOW - 1, "D")
                mask               = (dates <= dates[i]) & (dates >= window_start_np)
                window_speeds      = speeds[mask]
                valid_practice     = window_speeds[~np.isnan(window_speeds)]
                best_7day_practice = valid_practice.max() if len(valid_practice) > 0 else np.nan

                if not pd.isna(best_7day_practice) and best_7day_practice >= threshold:
                    continue  # hit in practice — no flag

                # ── Check game efforts in 7-day window ────────
                best_7day_game = None
                for game in game_history:
                    game_dt = _date_str_to_datetime(game["date"])
                    if game_dt is None:
                        continue
                    if window_start_dt <= game_dt <= current_date:
                        for speed in game.get("speeds", []):
                            if best_7day_game is None or speed > best_7day_game:
                                best_7day_game = speed

                if best_7day_game is not None and best_7day_game >= threshold:
                    continue  # hit in a game this week — no flag

                # ── Find days since last hit 90% anywhere ─────
                all_speeds_before = speeds[dates <= dates[i]]
                all_dates_before  = dates[dates <= dates[i]]

                days_since      = None
                last_good_speed = None
                for j in range(len(all_speeds_before) - 1, -1, -1):
                    s = all_speeds_before[j]
                    if not pd.isna(s) and s >= threshold:
                        delta      = dates[i] - all_dates_before[j]
                        days_since = int(delta / np.timedelta64(1, "D"))
                        last_good_speed = s
                        break

                # Also check game history for more recent hit
                for game in reversed(game_history):
                    game_dt = _date_str_to_datetime(game["date"])
                    if game_dt is None:
                        continue
                    if game_dt <= current_date:
                        top = game.get("top_speed")
                        if top is not None and top >= threshold:
                            delta = current_date - game_dt
                            if days_since is None or delta.days < days_since:
                                days_since = delta.days
                            break

                row_idx = idx[i]
                pos     = df.index.get_loc(row_idx)

                if days_since is not None and days_since >= 7:
                    all_reasons[pos].append(
                        f"Max Speed — best this year: {true_pb:.1f} mph, "
                        f"threshold (90%): {threshold:.1f} mph, "
                        f"has not been reached in game or practice in {days_since} days"
                    )
                elif days_since is None and not pd.isna(best_7day_practice) and best_7day_practice < threshold:
                    all_reasons[pos].append(
                        f"Max Speed — best this year: {true_pb:.1f} mph, "
                        f"threshold (90%): {threshold:.1f} mph, "
                        f"has not been reached in game or practice in 7+ days"
                    )

    df["flag_reasons"]    = all_reasons
    df["is_flagged"]      = [len(r) > 0 for r in all_reasons]
    df["flag_reason_str"] = [" | ".join(r) if r else "" for r in all_reasons]
    return df


def build_flag_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "is_flagged" not in df.columns:
        return pd.DataFrame()
    flagged = df[df["is_flagged"]].copy()
    if flagged.empty:
        return pd.DataFrame()
    all_vars = SD_VARIABLES + PCT_VARIABLES + [MAX_SPEED_VAR]
    rows = []
    for _, row in flagged.iterrows():
        athlete   = row.get("Athlete", "")
        affiliate = row.get("Affiliate", "")
        date      = row.get("Date", pd.NaT)
        pos_group = row.get("Position Group", "")
        session   = row.get("Session Type", "")
        reasons   = row.get("flag_reasons", [])
        for var in all_vars:
            if var not in row.index:
                continue
            val = row.get(var, np.nan)
            if pd.isna(val):
                continue
            var_reasons = [r for r in reasons if var in r]
            if not var_reasons:
                continue
            if var in SD_VARIABLES:
                a_bl    = row.get(f"{var}_athlete_baseline", np.nan)
                a_sd    = row.get(f"{var}_athlete_sd", np.nan)
                c_bl    = row.get(f"{var}_cohort_baseline", np.nan)
                c_sd    = row.get(f"{var}_cohort_sd", np.nan)
                self_z  = ((val-a_bl)/a_sd)  if (not pd.isna(a_bl) and not pd.isna(a_sd) and a_sd>0) else np.nan
                group_z = ((val-c_bl)/c_sd)  if (not pd.isna(c_bl) and not pd.isna(c_sd) and c_sd>0) else np.nan
                rows.append({"Athlete": athlete, "Affiliate": affiliate, "Date": date,
                             "Session Type": session, "Position Group": pos_group,
                             "Variable": var, "Method": "SD", "Value": round(val,2),
                             "Athlete Avg": round(a_bl,2) if not pd.isna(a_bl) else None,
                             "Athlete SD": round(a_sd,2) if not pd.isna(a_sd) else None,
                             "Cohort Avg": round(c_bl,2) if not pd.isna(c_bl) else None,
                             "Cohort SD": round(c_sd,2) if not pd.isna(c_sd) else None,
                             "Z vs Self": round(self_z,2) if not pd.isna(self_z) else None,
                             "Z vs Cohort": round(group_z,2) if not pd.isna(group_z) else None,
                             "Flag Reason": " | ".join(var_reasons)})
            elif var in PCT_VARIABLES:
                a_bl      = row.get(f"{var}_athlete_baseline", np.nan)
                c_bl      = row.get(f"{var}_cohort_baseline", np.nan)
                self_pct  = ((val-a_bl)/a_bl*100) if (not pd.isna(a_bl) and a_bl!=0) else np.nan
                group_pct = ((val-c_bl)/c_bl*100) if (not pd.isna(c_bl) and c_bl!=0) else np.nan
                rows.append({"Athlete": athlete, "Affiliate": affiliate, "Date": date,
                             "Session Type": session, "Position Group": pos_group,
                             "Variable": var, "Method": "%", "Value": round(val,2),
                             "Athlete Avg": round(a_bl,2) if not pd.isna(a_bl) else None,
                             "Athlete SD": None,
                             "Cohort Avg": round(c_bl,2) if not pd.isna(c_bl) else None,
                             "Cohort SD": None,
                             "Z vs Self": round(self_pct,1) if not pd.isna(self_pct) else None,
                             "Z vs Cohort": round(group_pct,1) if not pd.isna(group_pct) else None,
                             "Flag Reason": " | ".join(var_reasons)})
            elif var == MAX_SPEED_VAR:
                p_max = row.get("Max_Speed_personal_max", np.nan)
                rows.append({"Athlete": athlete, "Affiliate": affiliate, "Date": date,
                             "Session Type": session, "Position Group": pos_group,
                             "Variable": var, "Method": "90% / 7-day (game+practice)",
                             "Value": round(val,2),
                             "Athlete Avg": round(p_max,2) if not pd.isna(p_max) else None,
                             "Athlete SD": None, "Cohort Avg": None, "Cohort SD": None,
                             "Z vs Self": None, "Z vs Cohort": None,
                             "Flag Reason": " | ".join(var_reasons)})
    return pd.DataFrame(rows)