# ============================================================
# pages/affiliate_view.py — Affiliate dashboard, light theme
# ============================================================

import streamlit as st
import pandas as pd

from config import GPS_VARIABLES, DEFAULT_AFFILIATE
from data_processing import available_affiliates, available_dates, filter_data
from charts import affiliate_date_chart, affiliate_trend_over_time, _day_label
from styles import page_header, leaderboard_row, leaderboard_table


def render(df: pd.DataFrame):
    page_header("Affiliate View", "Team performance by date")

    if df.empty:
        st.warning("No data loaded.")
        return

    col1, col2, col3 = st.columns(3)
    affiliates  = available_affiliates(df)
    default_idx = affiliates.index(DEFAULT_AFFILIATE) if DEFAULT_AFFILIATE in affiliates else 0

    with col1:
        affiliate = st.selectbox("Affiliate", affiliates, index=default_idx, key="afv_affiliate")
    with col2:
        dates = available_dates(df)
        if not dates:
            st.warning("No dates.")
            return
        date = st.selectbox("Date", dates, index=0,
                            format_func=lambda d: d.strftime("%b %d, %Y"), key="afv_date")
    with col3:
        df["_day_label"] = df["Session Type"].apply(_day_label)
        day_types        = sorted(df["_day_label"].dropna().unique().tolist())
        session_filter   = st.selectbox("Session Type", ["All"] + day_types, key="afv_session")

    vars_in_data  = [v for v in GPS_VARIABLES if v in df.columns]
    selected_vars = st.multiselect(
        "Variables to display", options=vars_in_data,
        default=vars_in_data, key="afv_vars",
    )
    st.caption("🔴 High  🟡 Mod  🟢 Low  — Red outline on bars = Flagged")

    filtered = df.copy()
    if affiliate != "All":
        filtered = filtered[filtered["Affiliate"] == affiliate]

    day_data = filtered[filtered["Date"].dt.date == date].copy()
    if session_filter != "All":
        day_data = day_data[day_data["_day_label"] == session_filter]

    if day_data.empty:
        st.info("No data for this date and filters.")
        return

    # ── Summary metrics ───────────────────────────────────────
    st.markdown("### 📊 Team Summary")
    athletes_count = day_data["Athlete"].nunique()
    flagged_count  = int(day_data["is_flagged"].sum()) if "is_flagged" in day_data.columns else 0

    met_cols = st.columns(2 + len(vars_in_data))
    met_cols[0].metric("👥 Athletes", athletes_count)
    met_cols[1].metric("🚩 Flagged", f"{flagged_count} / {athletes_count}")
    for i, var in enumerate(vars_in_data):
        avg       = day_data[var].mean()
        val_str   = f"{avg:.1f}" if pd.notna(avg) else "—"
        short_lbl = var.replace("High Speed Running (Absolute)", "HSR").replace("Sprint Distance", "Spr Dist")
        met_cols[i + 2].metric(short_lbl, val_str)

    st.divider()

    # ── Bar charts ────────────────────────────────────────────
    st.markdown("### 📊 Athlete Comparison")
    if selected_vars:
        fig = affiliate_date_chart(filtered, affiliate, date, variables=selected_vars)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Leaderboard ───────────────────────────────────────────
    st.markdown("### 📋 Roster Leaderboard")
    day_data["_flag_count"] = day_data["flag_reasons"].apply(
        lambda x: len(x) if isinstance(x, list) else 0
    )
    day_dedup = (
        day_data.sort_values("_flag_count", ascending=False)
        .drop_duplicates(subset=["Athlete"], keep="first")
        .sort_values("is_flagged", ascending=False)
    )

    headers = ["#", "Athlete", "Position", "Session"] + [
        v.replace("High Speed Running (Absolute)", "HSR")
         .replace("Sprint Distance", "Spr Dist") for v in vars_in_data
    ]
    rows_html = ""
    for rank, (_, row) in enumerate(day_dedup.iterrows(), 1):
        vals = {
            var: f"{row.get(var):.1f}" if pd.notna(row.get(var)) else "—"
            for var in vars_in_data
        }
        rows_html += leaderboard_row(
            rank     = rank,
            athlete  = row.get("Athlete", ""),
            position = row.get("Position Group", ""),
            session  = _day_label(row.get("Session Type", "")),
            values   = vals,
            flagged  = bool(row.get("is_flagged", False)),
        )
    st.markdown(leaderboard_table(headers, rows_html), unsafe_allow_html=True)

    st.divider()

    # ── 30-day trend ──────────────────────────────────────────
    st.markdown("### 📈 30-Day Team Trend")
    if selected_vars:
        trend_var = st.selectbox("Variable", selected_vars, key="afv_trend_var")
        fig2      = affiliate_trend_over_time(filtered, affiliate, trend_var)
        st.plotly_chart(fig2, use_container_width=True)

    # ── Game speeds ───────────────────────────────────────────
    try:
        from pdf_parser import get_player_game_summary
        game_rows = get_player_game_summary()
        if game_rows:
            st.divider()
            st.markdown("### ⚡ Game Speeds")
            gs_df = pd.DataFrame(game_rows)
            if affiliate != "All" and "Athlete" in filtered.columns:
                aff_athletes = filtered["Athlete"].str.lower().str.strip().unique()
                gs_df = gs_df[gs_df["Athlete"].str.lower().str.strip().isin(aff_athletes)]
            if not gs_df.empty:
                st.dataframe(gs_df, use_container_width=True, hide_index=True)
    except Exception:
        pass
