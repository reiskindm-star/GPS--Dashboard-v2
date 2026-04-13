# ============================================================
# pages/athlete_view.py — Athlete dashboard, light theme
# ============================================================

import streamlit as st
import pandas as pd

from config import GPS_VARIABLES, DEFAULT_AFFILIATE
from data_processing import available_athletes, available_affiliates
from charts import athlete_multi_chart, _day_label
from styles import page_header


def render(df: pd.DataFrame):
    page_header("Athlete View", "Individual performance trends")

    if df.empty:
        st.warning("No data loaded.")
        return

    col1, col2 = st.columns([2, 3])
    with col1:
        affiliates  = available_affiliates(df)
        default_idx = affiliates.index(DEFAULT_AFFILIATE) if DEFAULT_AFFILIATE in affiliates else 0
        affiliate   = st.selectbox("Affiliate", affiliates, index=default_idx, key="av_affiliate")
    with col2:
        aff_athletes = sorted(
            df[df["Affiliate"] == affiliate]["Athlete"].dropna().unique().tolist()
        ) if affiliate else available_athletes(df)
        if not aff_athletes:
            st.warning("No athletes found.")
            return
        athlete = st.selectbox("Athlete", aff_athletes, key="av_athlete")

    athlete_df = df[df["Athlete"] == athlete].sort_values("Date", ascending=False)
    if athlete_df.empty:
        st.warning("No data for this athlete.")
        return

    pos_label = ", ".join(athlete_df["Position Group"].dropna().unique().tolist()) or "—"

    # ── Athlete header ────────────────────────────────────────
    st.markdown(f"""
    <div style="background:#14225A;border-radius:10px;padding:20px 24px;
                margin-bottom:20px;display:flex;align-items:center;gap:16px;">
        <div>
            <div style="font-family:'Oswald',sans-serif;font-weight:700;
                        font-size:2rem;color:#ffffff;letter-spacing:0.02em;">{athlete}</div>
            <div style="font-family:'Lato',sans-serif;font-size:0.9rem;
                        color:rgba(255,255,255,0.7);margin-top:2px;">
                {affiliate} &nbsp;·&nbsp; {pos_label}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    latest         = athlete_df.iloc[0]
    is_flagged_now = bool(latest.get("is_flagged", False))
    sess_label     = _day_label(latest.get("Session Type", ""))
    sess_colors    = {"High": "#AB0003", "Mod": "#b45309", "Low": "#065f46"}
    sess_color     = sess_colors.get(sess_label, "#374151")

    # ── Latest session info ───────────────────────────────────
    st.markdown("### Latest Session")
    info_cols = st.columns(3)
    info_cols[0].metric("📅 Date", str(latest.get("Date", ""))[:10])
    info_cols[1].metric("🏋️ Session", latest.get("Session Type", "—"))
    info_cols[2].metric("Status", "🚩 Flagged" if is_flagged_now else "✅ Clear")

    # ── GPS scoreboard cards ──────────────────────────────────
    st.markdown("### GPS Metrics — Latest Session")
    vars_in_data = [v for v in GPS_VARIABLES if v in athlete_df.columns]
    gps_cols     = st.columns(len(vars_in_data))

    for i, var in enumerate(vars_in_data):
        val = latest.get(var, None)
        bl  = latest.get(f"{var}_athlete_baseline", None)
        delta_str = None
        if pd.notna(val) and pd.notna(bl) and bl != 0:
            pct       = (val - bl) / bl * 100
            delta_str = f"{'+' if pct >= 0 else ''}{pct:.1f}% vs BL"
        short_lbl = var.replace("High Speed Running (Absolute)", "HSR")
        with gps_cols[i]:
            st.metric(
                label = short_lbl,
                value = f"{val:.1f}" if pd.notna(val) else "—",
                delta = delta_str,
            )

    if is_flagged_now:
        reasons = latest.get("flag_reasons", [])
        if reasons:
            st.error("🚩 **Flag Reasons:**\n" + "\n".join(f"- {r}" for r in reasons))

    st.divider()

    # ── Game Speed ────────────────────────────────────────────
    display_speeds = st.session_state.get("display_speeds", {})
    ceiling_speeds = st.session_state.get("game_speeds", {})
    athlete_key    = athlete.lower().strip()
    ytd_peak       = display_speeds.get(athlete_key)
    ceiling        = ceiling_speeds.get(athlete_key)

    if ytd_peak or ceiling:
        st.markdown("### ⚡ Game Speed")
        gs_cols = st.columns(3)
        gs_cols[0].metric("YTD Peak Game Speed", f"{ytd_peak:.1f} mph" if ytd_peak else "—")
        gs_cols[1].metric("Practice Ceiling (120%)", f"{ceiling:.1f} mph" if ceiling else "—")
        if "Max Speed" in athlete_df.columns:
            practice_max = athlete_df["Max Speed"].max()
            if pd.notna(practice_max) and ytd_peak:
                pct = (practice_max / ytd_peak) * 100
                gs_cols[2].metric("Best Practice Speed", f"{practice_max:.1f} mph",
                                  delta=f"{pct:.0f}% of game peak")
        st.divider()

    # ── Chart controls ────────────────────────────────────────
    st.markdown("### Performance Trends")
    st.caption("🔴 High  🟡 Mod  🟢 Low  — Dot with red ring = Flagged")

    col_a, col_b = st.columns([4, 1])
    with col_a:
        selected_vars = st.multiselect(
            "Variables to display", options=vars_in_data,
            default=vars_in_data, key="av_vars",
        )
    with col_b:
        show_baseline = st.checkbox("Show Lines", value=True, key="av_bl")

    if not selected_vars:
        st.info("Select at least one variable.")
    else:
        fig = athlete_multi_chart(
            athlete_df, athlete,
            variables=selected_vars,
            show_baseline=show_baseline,
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ── Session history ───────────────────────────────────────
    st.markdown("### Session History")
    display_cols = (
        ["Date", "Session Type", "Position Group"]
        + [v for v in GPS_VARIABLES if v in athlete_df.columns]
        + ["is_flagged", "flag_reason_str"]
    )
    display_cols = [c for c in display_cols if c in athlete_df.columns]
    show_df      = athlete_df[display_cols].copy()
    show_df["Date"] = show_df["Date"].dt.date
    for v in GPS_VARIABLES:
        if v in show_df.columns:
            show_df[v] = show_df[v].round(1)
    show_df = show_df.rename(columns={"is_flagged": "🚩", "flag_reason_str": "Flag Reason"})
    st.dataframe(
        show_df, use_container_width=True, hide_index=True,
        column_config={"🚩": st.column_config.CheckboxColumn("🚩", width="small")},
    )
