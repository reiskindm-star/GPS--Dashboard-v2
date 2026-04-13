# ============================================================
# styles.py — Nationals light theme
# Navy #14225A | Red #AB0003 | White #FFFFFF
# ============================================================

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Lato:wght@400;700;900&family=Oswald:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Lato', 'Gill Sans', sans-serif !important;
}

.stApp {
    background-color: #f0f2f6 !important;
}

.main .block-container {
    background-color: #ffffff;
    border-radius: 12px;
    padding: 2rem 2.5rem;
    box-shadow: 0 2px 16px rgba(20,34,90,0.08);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #14225A 0%, #0d1940 100%) !important;
    border-right: 3px solid #AB0003 !important;
}

[data-testid="stSidebar"] * { color: #ffffff !important; }

[data-testid="stSidebar"] .stRadio label {
    font-family: 'Oswald', sans-serif !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.04em !important;
    padding: 6px 10px !important;
    border-radius: 4px !important;
    transition: background 0.15s !important;
}

[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(171,0,3,0.3) !important;
}

h1 {
    font-family: 'Oswald', sans-serif !important;
    font-weight: 700 !important;
    font-size: 2.4rem !important;
    color: #14225A !important;
    letter-spacing: 0.03em !important;
    text-transform: uppercase !important;
    border-bottom: 4px solid #AB0003 !important;
    padding-bottom: 8px !important;
    margin-bottom: 20px !important;
}

h2, h3 {
    font-family: 'Oswald', sans-serif !important;
    font-weight: 600 !important;
    color: #14225A !important;
    text-transform: uppercase !important;
    letter-spacing: 0.02em !important;
}

[data-testid="metric-container"] {
    background: #ffffff !important;
    border: 1px solid #e8ecf4 !important;
    border-top: 4px solid #AB0003 !important;
    border-radius: 8px !important;
    padding: 16px !important;
    box-shadow: 0 2px 8px rgba(20,34,90,0.08) !important;
}

[data-testid="metric-container"] label {
    color: #6b7280 !important;
    font-family: 'Oswald', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.72rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
}

[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #14225A !important;
    font-family: 'Oswald', sans-serif !important;
    font-weight: 700 !important;
    font-size: 2.2rem !important;
}

.stButton > button {
    background: #AB0003 !important;
    color: white !important;
    font-family: 'Oswald', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
    border: none !important;
    border-radius: 4px !important;
    padding: 8px 20px !important;
    box-shadow: 0 2px 8px rgba(171,0,3,0.25) !important;
    transition: all 0.2s !important;
}

.stButton > button:hover {
    background: #8a0002 !important;
    transform: translateY(-1px) !important;
}

[data-testid="stSelectbox"] > div > div {
    background: #ffffff !important;
    border: 1px solid #ccd0df !important;
    color: #14225A !important;
    border-radius: 4px !important;
}

[data-testid="stDataFrame"] {
    border-radius: 8px !important;
    border: 1px solid #e8ecf4 !important;
}

hr { border-color: #e8ecf4 !important; }

div[data-testid="stSidebarNav"] { display: none; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
</style>
"""


def inject_css():
    import streamlit as st
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = ""):
    import streamlit as st
    st.markdown(f"# {title}")
    if subtitle:
        st.caption(subtitle)


def flag_card(athlete: str, affiliate: str, session: str,
              position: str, reasons: list) -> str:
    reasons_html = "".join(
        f'<li style="margin:4px 0;color:#374151;font-size:0.88rem;">{r}</li>'
        for r in reasons
    )
    pos_colors = {
        "Infielder": "#14225A", "Outfielder": "#1a6b4a",
        "Catcher": "#7c3d0f", "Pitcher": "#4a1942", "DH": "#374151",
    }
    pos_color  = pos_colors.get(position, "#374151")
    sess_color = "#AB0003" if "high" in session.lower() else (
                 "#b45309" if "mod" in session.lower() else (
                 "#065f46" if "low" in session.lower() else "#374151"))

    return f"""
<div style="background:#ffffff;border-left:5px solid #AB0003;border-radius:8px;
            padding:14px 18px;margin-bottom:10px;
            box-shadow:0 2px 8px rgba(20,34,90,0.1);">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;flex-wrap:wrap;">
        <span style="font-family:'Oswald',sans-serif;font-weight:700;
                     font-size:1.1rem;color:#14225A;">🚩 {athlete}</span>
        <span style="background:{pos_color};color:white;padding:2px 8px;
                     border-radius:3px;font-size:0.7rem;font-weight:700;">{position}</span>
        <span style="background:#e8ecf4;color:#14225A;padding:2px 8px;
                     border-radius:3px;font-size:0.7rem;font-weight:600;">{affiliate}</span>
        <span style="background:{sess_color};color:white;padding:2px 8px;
                     border-radius:3px;font-size:0.7rem;font-weight:700;">{session}</span>
    </div>
    <ul style="margin:0;padding-left:18px;font-family:'Lato',sans-serif;">
        {reasons_html}
    </ul>
</div>
"""


def leaderboard_row(rank: int, athlete: str, position: str, session: str,
                    values: dict, flagged: bool, flag_reason: str = "") -> str:
    bg        = "#fff5f5" if flagged else "#ffffff"
    border    = "#AB0003" if flagged else "transparent"
    flag_icon = "🚩 " if flagged else ""
    pos_colors = {
        "Infielder": "#14225A", "Outfielder": "#1a6b4a",
        "Catcher": "#7c3d0f", "Pitcher": "#4a1942", "DH": "#374151",
    }
    pos_color  = pos_colors.get(position, "#374151")
    sess_color = "#AB0003" if "high" in session.lower() else (
                 "#b45309" if "mod" in session.lower() else (
                 "#065f46" if "low" in session.lower() else "#374151"))

    vals_html = "".join(
        f'<td style="padding:10px 12px;text-align:center;font-family:Oswald,sans-serif;'
        f'font-weight:700;font-size:1rem;color:#14225A;">{v}</td>'
        for v in values.values()
    )

    return f"""
<tr style="background:{bg};border-left:4px solid {border};border-bottom:1px solid #f0f2f6;">
    <td style="padding:10px 12px;font-weight:700;color:#9ca3af;font-size:0.85rem;">{rank}</td>
    <td style="padding:10px 12px;">
        <span style="font-family:'Oswald',sans-serif;font-weight:700;font-size:1rem;color:#14225A;">
        {flag_icon}{athlete}</span>
    </td>
    <td style="padding:10px 12px;">
        <span style="background:{pos_color};color:white;padding:3px 8px;border-radius:3px;
                     font-size:0.7rem;font-weight:700;">{position}</span>
    </td>
    <td style="padding:10px 12px;">
        <span style="background:{sess_color};color:white;padding:3px 8px;border-radius:3px;
                     font-size:0.7rem;font-weight:700;">{session}</span>
    </td>
    {vals_html}
</tr>
"""


def leaderboard_table(headers: list, rows_html: str) -> str:
    header_cells = "".join(
        f'<th style="padding:12px;text-align:{"center" if i>3 else "left"};'
        f'font-family:Oswald,sans-serif;font-weight:600;font-size:0.72rem;'
        f'color:#6b7280;letter-spacing:0.08em;text-transform:uppercase;'
        f'border-bottom:2px solid #e8ecf4;background:#f9fafb;">{h}</th>'
        for i, h in enumerate(headers)
    )
    return f"""
<div style="overflow-x:auto;border-radius:8px;border:1px solid #e8ecf4;
            box-shadow:0 2px 8px rgba(20,34,90,0.06);">
<table style="width:100%;border-collapse:collapse;font-family:'Lato',sans-serif;background:white;">
    <thead><tr>{header_cells}</tr></thead>
    <tbody>{rows_html}</tbody>
</table>
</div>
"""
