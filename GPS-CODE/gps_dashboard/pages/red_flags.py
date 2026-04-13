# ============================================================
# pages/red_flags.py — Red flag review page
# ============================================================

import streamlit as st
import pandas as pd

from config import GPS_VARIABLES
from data_processing import available_affiliates, available_session_types
from flags import build_flag_table
from styles import page_header
from utils import format_val, format_pct


def render(df: pd.DataFrame):
    page_header("Red Flags", "Detailed flag analysis")

    if df.empty:
        st.warning("No data loaded.")
        return

    if "is_flagged" not in df.columns:
        st.info("No flag data available.")
        return

    # Filters
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        affiliates = ["All"] + available_affiliates(df)
        affiliate  = st.selectbox("Affiliate", affiliates, key="rf_affiliate")
    with col2:
        sess_types   = ["All"] + available_session_types(df)
        session_type = st.selectbox("Session Type", sess_types, key="rf_session")
    with col3:
        variables = ["All"] + GPS_VARIABLES
        variable  = st.selectbox("Variable", variables, key="rf_variable")
    with col4:
        if "Date" in df.columns:
            dates      = sorted(df["Date"].dropna().dt.date.unique(), reverse=True)
            date_opts  = ["All Dates"] + [str(d) for d in dates]
            selected_date = st.selectbox("Date", date_opts, key="rf_date")
        else:
            selected_date = "All Dates"

    flag_df = df.copy()
    if affiliate != "All":
        flag_df = flag_df[flag_df["Affiliate"] == affiliate]
    if session_type != "All":
        flag_df = flag_df[flag_df["Session Type"] == session_type]
    if selected_date != "All Dates":
        flag_df = flag_df[flag_df["Date"].dt.date == pd.to_datetime(selected_date).date()]

    detail_table = build_flag_table(flag_df)
    if variable != "All" and not detail_table.empty:
        detail_table = detail_table[detail_table["Variable"] == variable]

    # Summary
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Flagged Rows",      len(detail_table) if not detail_table.empty else 0)
    if not detail_table.empty:
        m2.metric("Unique Athletes",   detail_table["Athlete"].nunique())
        m3.metric("Affiliates",        detail_table["Affiliate"].nunique())
        m4.metric("Variables Flagged", detail_table["Variable"].nunique())

    if detail_table.empty:
        st.markdown("""
        <div style="background:rgba(42,157,143,0.1);border:1px solid #2A9D8F;
                    border-radius:10px;padding:20px;text-align:center;margin:16px 0;">
            <div style="font-family:'Barlow Condensed',sans-serif;font-weight:700;
                        font-size:1.2rem;color:#2A9D8F;">✅ No red flags for selected filters</div>
        </div>
        """, unsafe_allow_html=True)
        return

    st.markdown("<hr style='border-color:#1e3a5f;'>", unsafe_allow_html=True)

    # Variable distribution
    st.markdown("<h2>Flags by Variable</h2>", unsafe_allow_html=True)
    var_counts = detail_table["Variable"].value_counts()
    cols = st.columns(len(var_counts))
    for i, (var, count) in enumerate(var_counts.items()):
        with cols[i]:
            st.metric(var.replace("High Speed Running (Absolute)", "HSR"), count)

    st.markdown("<hr style='border-color:#1e3a5f;'>", unsafe_allow_html=True)
    st.markdown("<h2>Flag Detail</h2>", unsafe_allow_html=True)

    display = detail_table.copy()
    if "Date" in display.columns:
        display["Date"] = pd.to_datetime(display["Date"]).dt.date

    def _highlight_val(val):
        if pd.isna(val):
            return ""
        try:
            v = float(val)
            return "color: #E63946; font-weight: 600" if v > 0 else "color: #2A9D8F; font-weight: 600"
        except (TypeError, ValueError):
            return ""

    fmt = {}
    for col in ["Value", "Athlete Avg", "Athlete SD", "Cohort Avg", "Cohort SD"]:
        if col in display.columns:
            fmt[col] = lambda x: format_val(x) if pd.notna(x) else "—"
    for col in ["Z vs Self", "Z vs Cohort"]:
        if col in display.columns:
            fmt[col] = lambda x: f"{x:+.2f}" if pd.notna(x) else "—"

    styled     = display.style.format(fmt)
    style_cols = [c for c in ["Z vs Self", "Z vs Cohort"] if c in display.columns]
    if style_cols:
        styled = styled.applymap(_highlight_val, subset=style_cols)

    st.dataframe(styled, use_container_width=True, hide_index=True)

    st.markdown("<hr style='border-color:#1e3a5f;'>", unsafe_allow_html=True)
    csv = detail_table.to_csv(index=False).encode("utf-8")
    st.download_button(
        label    = "⬇️ Download Flag Report (CSV)",
        data     = csv,
        file_name= "gps_red_flags.csv",
        mime     = "text/csv",
    )
