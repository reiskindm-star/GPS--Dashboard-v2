# ============================================================
# app.py — GPS Dashboard entry point
# ============================================================

import time
import base64
from pathlib import Path
import streamlit as st
import pandas as pd

from config import (
    APP_TITLE, APP_ICON, GPS_VARIABLES,
    DEFAULT_ROLLING_WINDOW, ROLLING_WINDOW_OPTIONS,
    AUTO_REFRESH_SECONDS, DEFAULT_AFFILIATE,
)
from data_loader import load_all_data, clear_cache, diagnose_sheet
from data_processing import (
    process_data, filter_data,
    available_dates, available_affiliates,
)
from flags import evaluate_flags
from charts import _day_label
from styles import (
    inject_css, page_header, flag_card,
    leaderboard_row, leaderboard_table,
)

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()


def _img_to_base64(path: str) -> str:
    try:
        return base64.b64encode(Path(path).read_bytes()).decode()
    except Exception:
        return ""


# ── Session state ─────────────────────────────────────────────
for key, default in [
    ("raw_df",         None),
    ("processed_df",   None),
    ("rolling_window", DEFAULT_ROLLING_WINDOW),
    ("last_loaded_at", 0.0),
    ("load_error",     None),
    ("game_speeds",    {}),
    ("display_speeds", {}),
    ("game_efforts",   {}),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ── Data helpers ──────────────────────────────────────────────

def _get_game_efforts() -> dict:
    try:
        from pdf_parser import get_game_efforts_by_athlete
        return get_game_efforts_by_athlete()
    except Exception:
        return {}


def _load_and_process(window: int):
    with st.spinner("Pulling data from Google Sheets…"):
        raw = load_all_data()

    try:
        from pdf_parser import load_all_game_speeds
        if not st.session_state.get("game_speeds"):
            with st.spinner("Reading game speed PDFs…"):
                ceiling_speeds, display_speeds = load_all_game_speeds()
                game_efforts = _get_game_efforts()
        else:
            ceiling_speeds = st.session_state.game_speeds
            display_speeds = st.session_state.display_speeds
            game_efforts   = st.session_state.game_efforts
    except Exception:
        ceiling_speeds, display_speeds, game_efforts = {}, {}, {}

    if raw is None or raw.empty:
        st.session_state.load_error = "No data returned. Check that the Google Sheet is publicly shared."
        return

    st.session_state.load_error     = None
    st.session_state.game_speeds    = ceiling_speeds
    st.session_state.display_speeds = display_speeds
    st.session_state.game_efforts   = game_efforts

    with st.spinner(f"Computing {window}-day baselines and flags…"):
        processed = process_data(raw.copy(), window_days=window, game_speeds=ceiling_speeds)
        processed = evaluate_flags(
            processed,
            game_speeds=display_speeds,
            game_efforts=game_efforts,
        )

    st.session_state.raw_df         = raw
    st.session_state.processed_df   = processed
    st.session_state.last_loaded_at = time.time()


def _reprocess(window: int):
    raw = st.session_state.raw_df
    if raw is None or raw.empty:
        return
    game_speeds  = st.session_state.get("game_speeds", {})
    display_speeds = st.session_state.get("display_speeds", {})
    game_efforts = st.session_state.get("game_efforts", {})
    with st.spinner(f"Recomputing {window}-day baselines…"):
        processed = process_data(raw.copy(), window_days=window, game_speeds=game_speeds)
        processed = evaluate_flags(
            processed,
            game_speeds=display_speeds,
            game_efforts=game_efforts,
        )
    st.session_state.processed_df = processed


def _dedup_daily(day_df: pd.DataFrame) -> pd.DataFrame:
    if day_df.empty or "Athlete" not in day_df.columns:
        return day_df
    day_df = day_df.copy()
    day_df["_flag_count"] = day_df["flag_reasons"].apply(
        lambda x: len(x) if isinstance(x, list) else 0
    )
    gps_cols = [v for v in GPS_VARIABLES if v in day_df.columns]
    day_df["_gps_sum"] = day_df[gps_cols].sum(axis=1) if gps_cols else 0
    day_df = (
        day_df.sort_values(["_flag_count", "_gps_sum"], ascending=False)
        .drop_duplicates(subset=["Athlete"], keep="first")
    )
    return day_df.drop(columns=["_flag_count", "_gps_sum"])


# ── Sidebar ───────────────────────────────────────────────────
logo_b64 = _img_to_base64(str(Path(__file__).parent / "assets" / "curly_w.png"))
if logo_b64:
    st.sidebar.markdown(
        f'<div style="text-align:center;padding:16px 0 8px;">'
        f'<img src="data:image/png;base64,{logo_b64}" width="90" style="border-radius:4px;">'
        f'</div>',
        unsafe_allow_html=True,
    )

st.sidebar.markdown("""
<div style="text-align:center;padding:4px 0 12px;">
    <div style="font-family:'Oswald',sans-serif;font-weight:700;
                font-size:0.85rem;color:#ffffff;letter-spacing:0.2em;">
        GPS DASHBOARD
    </div>
</div>
<hr style="border-color:#AB0003;margin:0 0 12px;">
""", unsafe_allow_html=True)

page = st.sidebar.radio(
    "NAVIGATE",
    ["📅  Daily Overview", "🏃  Athlete View", "🏟️  Affiliate View",
     "🚩  Red Flags", "⚡  Game Speeds", "⚙️  Settings"],
    key="nav_page",
)

st.sidebar.markdown("<hr style='border-color:rgba(255,255,255,0.15);'>", unsafe_allow_html=True)

rolling_window = st.sidebar.selectbox(
    "Rolling Window (days)",
    ROLLING_WINDOW_OPTIONS,
    index=ROLLING_WINDOW_OPTIONS.index(st.session_state.rolling_window),
    key="global_window",
)
if rolling_window != st.session_state.rolling_window:
    st.session_state.rolling_window = rolling_window
    _reprocess(rolling_window)

st.sidebar.markdown("<hr style='border-color:rgba(255,255,255,0.15);'>", unsafe_allow_html=True)

if st.sidebar.button("🔄  Refresh Now", use_container_width=True):
    clear_cache()
    st.session_state.raw_df         = None
    st.session_state.processed_df   = None
    st.session_state.last_loaded_at = 0.0
    st.rerun()

if st.session_state.last_loaded_at > 0:
    elapsed    = time.time() - st.session_state.last_loaded_at
    remaining  = max(0, AUTO_REFRESH_SECONDS - elapsed)
    loaded_str = time.strftime("%I:%M %p", time.localtime(st.session_state.last_loaded_at))
    st.sidebar.caption(f"🕐 {loaded_str}  ·  ⏱ {int(remaining)}s")

st.sidebar.markdown(
    '<div style="position:fixed;bottom:16px;left:0;width:260px;text-align:center;">'
    '<span style="font-size:0.65rem;color:rgba(255,255,255,0.3);letter-spacing:0.08em;">'
    'INTERNAL USE ONLY</span></div>',
    unsafe_allow_html=True,
)


# ── Load data ─────────────────────────────────────────────────
if st.session_state.raw_df is None:
    _load_and_process(rolling_window)

if st.session_state.load_error:
    st.error(st.session_state.load_error)
    if "⚙️" not in page:
        st.stop()

df = st.session_state.processed_df

if (df is None or df.empty) and "⚙️" not in page:
    st.warning("No data available.")
    st.stop()


# ── Daily Overview ────────────────────────────────────────────
def render_daily_overview(df: pd.DataFrame):
    page_header("Daily Overview", "Who needs attention today?")

    col1, col2, col3 = st.columns(3)
    affiliates  = available_affiliates(df)
    default_idx = affiliates.index(DEFAULT_AFFILIATE) if DEFAULT_AFFILIATE in affiliates else 0

    with col1:
        affiliate = st.selectbox("Affiliate", affiliates, index=default_idx, key="do_affiliate")
    with col2:
        dates = available_dates(df)
        if not dates:
            st.warning("No dates found.")
            return
        date = st.selectbox("Date", dates, index=0,
                            format_func=lambda d: d.strftime("%b %d, %Y"), key="do_date")
    with col3:
        df["_day_label"] = df["Session Type"].apply(_day_label)
        day_types        = sorted(df["_day_label"].dropna().unique().tolist())
        session_type     = st.selectbox("Session Type", ["All"] + day_types, key="do_session")

    day_df = filter_data(df, affiliate=affiliate, date=date)
    if session_type != "All":
        day_df = day_df[day_df["_day_label"] == session_type]

    if day_df.empty:
        st.info("No sessions found.")
        return

    day_dedup = _dedup_daily(day_df)
    var_cols  = [v for v in GPS_VARIABLES if v in day_df.columns]
    total     = day_dedup["Athlete"].nunique()
    flagged   = int(day_dedup["is_flagged"].sum()) if "is_flagged" in day_dedup.columns else 0

    # ── Scoreboard metrics ────────────────────────────────────
    st.markdown("### 📊 Team Summary")
    n_cols   = 2 + len(var_cols)
    met_cols = st.columns(n_cols)
    met_cols[0].metric("👥 Athletes", total)
    met_cols[1].metric("🚩 Flagged", f"{flagged} / {total}")
    for i, var in enumerate(var_cols):
        avg       = day_df[var].mean()
        val_str   = f"{avg:.1f}" if pd.notna(avg) else "—"
        short_lbl = var.replace("High Speed Running (Absolute)", "HSR").replace("Sprint Distance", "Spr Dist")
        met_cols[i + 2].metric(short_lbl, val_str)

    st.divider()

    # ── Flagged athletes ──────────────────────────────────────
    if "is_flagged" in day_dedup.columns:
        flagged_df = day_dedup[day_dedup["is_flagged"]].copy()
        if not flagged_df.empty:
            st.markdown(f"### 🚩 Flagged Athletes ({len(flagged_df)})")
            for _, row in flagged_df.iterrows():
                reasons = row.get("flag_reasons", [])
                if not reasons:
                    continue
                st.markdown(flag_card(
                    athlete  = row.get("Athlete", ""),
                    affiliate= row.get("Affiliate", ""),
                    session  = row.get("Session Type", ""),
                    position = row.get("Position Group", ""),
                    reasons  = reasons,
                ), unsafe_allow_html=True)
        else:
            st.success("✅ No flags today — all athletes within normal ranges")

    st.divider()

    # ── Roster leaderboard ────────────────────────────────────
    st.markdown("### 📋 Full Roster")
    headers   = ["#", "Athlete", "Position", "Session"] + [
        v.replace("High Speed Running (Absolute)", "HSR")
         .replace("Sprint Distance", "Spr Dist") for v in var_cols
    ]
    rows_html = ""
    for rank, (_, row) in enumerate(
        day_dedup.sort_values("is_flagged", ascending=False).iterrows(), 1
    ):
        vals = {
            var: f"{row.get(var):.1f}" if pd.notna(row.get(var)) else "—"
            for var in var_cols
        }
        rows_html += leaderboard_row(
            rank       = rank,
            athlete    = row.get("Athlete", ""),
            position   = row.get("Position Group", ""),
            session    = _day_label(row.get("Session Type", "")),
            values     = vals,
            flagged    = bool(row.get("is_flagged", False)),
            flag_reason= row.get("flag_reason_str", ""),
        )
    st.markdown(leaderboard_table(headers, rows_html), unsafe_allow_html=True)


# ── Settings ──────────────────────────────────────────────────
def render_settings():
    page_header("Settings", "Configuration and diagnostics")

    from config import SHEET_ID, AUTO_REFRESH_SECONDS, RED_FLAG_THRESHOLDS

    st.markdown("### Google Sheet")
    st.markdown(
        f"Sheet ID: `{SHEET_ID}`  \n"
        f"[Open Sheet ↗](https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit)"
    )
    st.markdown("### Auto-Refresh")
    st.info(f"Data re-pulled every {AUTO_REFRESH_SECONDS}s. Use 🔄 Refresh Now for immediate reload.")

    st.divider()
    st.markdown("### Connection Diagnostic")
    if st.button("🔍 Run Diagnostic"):
        with st.spinner("Testing all tabs…"):
            results = diagnose_sheet()
        for tab, info in results.items():
            status = info.get("status", "?")
            if "✅" in status:
                with st.expander(f"{status} — {tab} ({info['rows']} rows)"):
                    gps     = info.get("gps_columns_found", [])
                    missing = [v for v in GPS_VARIABLES if v not in gps]
                    st.markdown(f"**GPS matched:** {', '.join(gps) or '⚠️ None'}")
                    if missing:
                        st.warning(f"Not matched: {', '.join(missing)}")
                    st.code(", ".join(info.get("all_columns", [])))
            else:
                st.error(f"{status} — **{tab}**")

    st.divider()
    st.markdown("### Red Flag Thresholds")
    thresh_rows = []
    for var, cfg in RED_FLAG_THRESHOLDS.items():
        thresh_rows.append({
            "Variable":     var,
            "Self ↑":       f"{(cfg.get('self_high') or 0)*100:.0f}%" if cfg.get('self_high') else "Off",
            "Self ↓":       f"{(cfg.get('self_low') or 0)*100:.0f}%"  if cfg.get('self_low')  else "Off",
            "Group ↑":      f"{(cfg.get('group_high') or 0)*100:.0f}%" if cfg.get('group_high') else "Off",
            "Group ↓":      f"{(cfg.get('group_low') or 0)*100:.0f}%"  if cfg.get('group_low')  else "Off",
            "Min Sessions": cfg.get("min_sessions", 6),
        })
    st.dataframe(pd.DataFrame(thresh_rows), use_container_width=True, hide_index=True)


# ── Auto-refresh ──────────────────────────────────────────────
if AUTO_REFRESH_SECONDS > 0:
    elapsed = time.time() - st.session_state.last_loaded_at
    if elapsed >= AUTO_REFRESH_SECONDS and st.session_state.last_loaded_at > 0:
        clear_cache()
        st.session_state.raw_df       = None
        st.session_state.processed_df = None
        time.sleep(0.5)
        st.rerun()


# ── Router ────────────────────────────────────────────────────
if "Daily Overview" in page:
    render_daily_overview(df)
elif "Athlete View" in page:
    from pages import athlete_view
    athlete_view.render(df)
elif "Affiliate View" in page:
    from pages import affiliate_view
    affiliate_view.render(df)
elif "Red Flags" in page:
    from pages import red_flags
    red_flags.render(df)
elif "Game Speeds" in page:
    from pages import game_speeds
    game_speeds.render(df)
elif "Settings" in page:
    render_settings()