# ============================================================
# pages/game_speeds.py — Game Speed leaderboard
# ============================================================

import streamlit as st
import pandas as pd
from pathlib import Path

from styles import page_header
from config import PRACTICE_SPEED_MULTIPLIER


def render(df: pd.DataFrame):
    page_header("Game Speeds", "Top speeds from game PDFs")

    try:
        from pdf_parser import get_player_game_summary, GAME_SPEEDS_DIR
    except Exception:
        st.error("pdf_parser module not found.")
        return

    pdf_files = list(GAME_SPEEDS_DIR.glob("*.pdf")) + list(GAME_SPEEDS_DIR.glob("*.PDF"))

    if not pdf_files:
        st.markdown(f"""
        <div style="background:rgba(171,0,0,0.1);border:1px solid #ab0000;
                    border-radius:10px;padding:20px;margin:16px 0;">
            <div style="font-family:'Barlow Condensed',sans-serif;font-weight:700;
                        color:#ab0000;font-size:1.1rem;">No PDFs Found</div>
            <div style="color:#e0e0e0;margin-top:8px;font-size:0.9rem;">
                Drop your daily Game Run Volume PDFs into:<br>
                <code>{GAME_SPEEDS_DIR}</code><br><br>
                Then click 🔄 Refresh Now in the sidebar.
            </div>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown(f"""
    <div style="background:rgba(42,157,143,0.1);border:1px solid #2A9D8F;
                border-radius:8px;padding:12px 16px;margin-bottom:16px;">
        <span style="color:#2A9D8F;font-weight:700;">✅ {len(pdf_files)} PDF file(s) loaded</span>
    </div>
    """, unsafe_allow_html=True)

    game_rows = get_player_game_summary()
    if not game_rows:
        st.warning("Could not extract player data from PDFs.")
        return

    game_df = pd.DataFrame(game_rows)

    col1, col2 = st.columns(2)
    with col1:
        affiliates = ["All"]
        if df is not None and "Affiliate" in df.columns:
            affiliates += sorted(df["Affiliate"].dropna().unique().tolist())
        affiliate = st.selectbox("Filter by Affiliate", affiliates, key="gs_affiliate")
    with col2:
        sort_by = st.selectbox(
            "Sort by",
            ["YTD Peak (mph)", "Top Game Effort (mph)", "Practice Ceiling (mph)", "Athlete"],
            key="gs_sort",
        )

    if affiliate != "All" and df is not None and "Athlete" in df.columns:
        aff_athletes = df[df["Affiliate"] == affiliate]["Athlete"].str.lower().str.strip().unique()
        game_df = game_df[game_df["Athlete"].str.lower().str.strip().isin(aff_athletes)]

    if game_df.empty:
        st.info("No game speed data for this affiliate.")
        return

    ascending = sort_by == "Athlete"
    game_df   = game_df.sort_values(sort_by, ascending=ascending, na_position="last")

    # Metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("Athletes with game data", len(game_df))
    m2.metric("Fastest YTD Peak", f"{game_df['YTD Peak (mph)'].max():.1f} mph")
    m3.metric("Practice Multiplier", f"{PRACTICE_SPEED_MULTIPLIER:.0%}")

    st.markdown("<hr style='border-color:#1e3a5f;margin:16px 0;'>", unsafe_allow_html=True)
    st.markdown("<h2>Speed Leaderboard</h2>", unsafe_allow_html=True)

    def _color_speed(val):
        if pd.isna(val):
            return ""
        if val >= 20:
            return "color: #E63946; font-weight: 600"
        if val >= 18:
            return "color: #F4A261; font-weight: 600"
        return "color: #2A9D8F;"

    styled = game_df.style.applymap(
        _color_speed,
        subset=["YTD Peak (mph)", "Top Game Effort (mph)", "Practice Ceiling (mph)"]
    ).format({
        "YTD Peak (mph)":         lambda x: f"{x:.1f}" if pd.notna(x) else "—",
        "Top Game Effort (mph)":  lambda x: f"{x:.1f}" if pd.notna(x) else "—",
        "Practice Ceiling (mph)": lambda x: f"{x:.1f}" if pd.notna(x) else "—",
    })

    st.dataframe(styled, use_container_width=True, hide_index=True)

    st.markdown("<hr style='border-color:#1e3a5f;margin:16px 0;'>", unsafe_allow_html=True)
    st.markdown("<h2>Practice vs Game Speed</h2>", unsafe_allow_html=True)

    if df is not None and "Max Speed" in df.columns and "Athlete" in df.columns:
        practice_max = (
            df.groupby("Athlete")["Max Speed"].max().reset_index()
        )
        practice_max.columns = ["Athlete", "Best Practice Speed (mph)"]
        practice_max["Best Practice Speed (mph)"] = practice_max["Best Practice Speed (mph)"].round(2)

        compare = game_df.merge(practice_max, on="Athlete", how="left")
        compare["% of Game Peak"] = (
            compare["Best Practice Speed (mph)"] / compare["YTD Peak (mph)"] * 100
        ).round(1)
        compare["Status"] = compare["% of Game Peak"].apply(
            lambda x: "✅ On Track" if pd.notna(x) and x >= 85
            else ("⚠️ Below" if pd.notna(x) and x >= 70
            else ("🚩 Well Below" if pd.notna(x) else "—"))
        )
        compare = compare.sort_values("% of Game Peak", ascending=False, na_position="last")
        st.dataframe(
            compare[["Athlete", "YTD Peak (mph)", "Best Practice Speed (mph)",
                      "% of Game Peak", "Status"]],
            use_container_width=True, hide_index=True,
        )
