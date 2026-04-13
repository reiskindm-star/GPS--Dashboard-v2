# ============================================================
# utils.py — Shared utilities
# ============================================================

import pandas as pd


def format_val(value, decimals: int = 1) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:.{decimals}f}"


def format_pct(value) -> str:
    if pd.isna(value):
        return "—"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}%"


def metric_card(label: str, value: str, delta: str = None, flagged: bool = False):
    import streamlit as st
    border = "2px solid #ab0000" if flagged else "1px solid #1e3a5f"
    bg     = "rgba(171,0,0,0.1)" if flagged else "#0d1b2a"
    delta_html = f'<div style="font-size:0.8em;color:#8ab4d4;">{delta}</div>' if delta else ""
    st.markdown(
        f"""<div style="border:{border};background:{bg};border-radius:8px;
                        padding:12px 16px;margin-bottom:8px;">
            <div style="font-size:0.7em;color:#8ab4d4;font-weight:600;
                        text-transform:uppercase;letter-spacing:0.08em;">{label}</div>
            <div style="font-size:1.4em;font-weight:900;color:#ffffff;">{value}</div>
            {delta_html}
        </div>""",
        unsafe_allow_html=True,
    )
