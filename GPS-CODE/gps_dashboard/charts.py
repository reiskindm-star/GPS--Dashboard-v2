# ============================================================
# charts.py — Plotly charts, light Nationals theme
# ============================================================

import math
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import GPS_VARIABLES

SESSION_DAY_COLORS = {
    "high": "#AB0003",
    "mod":  "#b45309",
    "low":  "#065f46",
}
SESSION_DAY_DEFAULT = "#6b7280"

NAT_NAVY = "#14225A"
NAT_RED  = "#AB0003"


def _day_color(session_type: str) -> str:
    if pd.isna(session_type):
        return SESSION_DAY_DEFAULT
    key = str(session_type).strip().lower()
    for k, color in SESSION_DAY_COLORS.items():
        if k in key:
            return color
    return SESSION_DAY_DEFAULT


def _day_label(session_type: str) -> str:
    if pd.isna(session_type):
        return "Other"
    key = str(session_type).strip().lower()
    if "high" in key:
        return "High"
    if "mod" in key:
        return "Mod"
    if "low" in key:
        return "Low"
    return str(session_type).strip().title()


def _apply_light_theme(fig, height=400, title_text=""):
    fig.update_layout(
        height        = height,
        plot_bgcolor  = "#ffffff",
        paper_bgcolor = "#ffffff",
        font          = dict(family="Lato, sans-serif", color="#374151"),
        title         = dict(
            text = title_text,
            font = dict(family="Oswald, sans-serif", size=16, color=NAT_NAVY),
        ),
        legend = dict(
            bgcolor     = "#f9fafb",
            bordercolor = "#e8ecf4",
            borderwidth = 1,
            font        = dict(size=11, color="#374151"),
            orientation = "h",
            yanchor     = "bottom", y=1.02,
            xanchor     = "left",   x=0,
        ),
        margin = dict(l=50, r=30, t=80, b=40),
    )
    fig.update_xaxes(
        showgrid=True, gridcolor="#f0f2f6",
        zeroline=False, color="#6b7280",
        linecolor="#e8ecf4", showline=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#f0f2f6",
        zeroline=False, color="#6b7280",
        linecolor="#e8ecf4", showline=True,
    )
    return fig


def athlete_multi_chart(
    df: pd.DataFrame,
    athlete: str,
    variables: list = None,
    show_baseline: bool = True,
) -> go.Figure:
    if variables is None:
        variables = [v for v in GPS_VARIABLES if v in df.columns]
    if not variables:
        return _empty_fig("No variables selected.")

    athlete_data = df[df["Athlete"] == athlete].sort_values("Date").copy()
    if athlete_data.empty:
        return _empty_fig(f"No data for {athlete}")

    affiliate = athlete_data["Affiliate"].iloc[0] if "Affiliate" in athlete_data.columns else None
    pos_group = athlete_data["Position Group"].iloc[0] if "Position Group" in athlete_data.columns else None

    cohort_raw = pd.DataFrame()
    if affiliate and pos_group:
        cohort_raw = df[
            (df["Affiliate"] == affiliate) &
            (df["Position Group"] == pos_group) &
            (df["Athlete"] != athlete)
        ].copy()

    athlete_data["_day_label"] = athlete_data["Session Type"].apply(_day_label)

    ncols = 2
    nrows = math.ceil(len(variables) / ncols)

    fig = make_subplots(
        rows=nrows, cols=ncols,
        subplot_titles=variables,
        horizontal_spacing=0.12,
        vertical_spacing=0.16,
    )

    for ann in fig.layout.annotations:
        ann.font = dict(family="Oswald, sans-serif", size=12, color=NAT_NAVY)
        ann.text = ann.text.replace("High Speed Running (Absolute)", "HSR")

    legend_days_added = set()

    for idx, var in enumerate(variables):
        row = idx // ncols + 1
        col = idx % ncols + 1

        if var not in athlete_data.columns:
            continue

        for day_label, grp in athlete_data.groupby("_day_label", sort=False):
            dot_color  = _day_color(grp["Session Type"].iloc[0])
            is_flagged = grp.get("is_flagged", pd.Series(False, index=grp.index))
            normal     = grp[~is_flagged]
            flagged    = grp[is_flagged]
            show_leg   = (day_label not in legend_days_added)

            if not normal.empty:
                fig.add_trace(go.Scatter(
                    x=normal["Date"], y=normal[var],
                    mode="markers", name=day_label,
                    marker=dict(color=dot_color, size=10,
                                line=dict(color="white", width=1.5)),
                    legendgroup=day_label, showlegend=show_leg,
                    hovertemplate=(
                        f"<b>{athlete}</b><br>Date: %{{x|%b %d}}<br>"
                        f"Session: {day_label}<br>{var}: %{{y:.1f}}<extra></extra>"
                    ),
                ), row=row, col=col)
                legend_days_added.add(day_label)

            if not flagged.empty:
                hover_texts = []
                for _, r in flagged.iterrows():
                    val = r.get(var, "N/A")
                    hover_texts.append(
                        f"<b>{athlete}</b><br>Date: {str(r.get('Date',''))[:10]}<br>"
                        f"Session: {day_label}<br>{var}: {f'{val:.1f}' if pd.notna(val) else 'N/A'}<br>"
                        f"🚩 {r.get('flag_reason_str', '')}"
                    )
                fig.add_trace(go.Scatter(
                    x=flagged["Date"], y=flagged[var],
                    mode="markers", name=f"{day_label} 🚩",
                    marker=dict(color=dot_color, size=14,
                                line=dict(color=NAT_RED, width=3)),
                    legendgroup=f"{day_label}_flag", showlegend=show_leg,
                    hovertext=hover_texts, hoverinfo="text",
                ), row=row, col=col)

        bl_col = f"{var}_athlete_baseline"
        if show_baseline and bl_col in athlete_data.columns:
            fig.add_trace(go.Scatter(
                x=athlete_data["Date"], y=athlete_data[bl_col],
                mode="lines", name="Athlete Baseline",
                line=dict(color=NAT_NAVY, width=2, dash="solid"),
                legendgroup="athlete_bl", showlegend=(idx == 0),
                hovertemplate=f"Athlete BL: %{{y:.1f}}<extra></extra>",
            ), row=row, col=col)

        if show_baseline and not cohort_raw.empty and var in cohort_raw.columns:
            cohort_daily = (
                cohort_raw.groupby("Date")[var].mean()
                .reset_index().sort_values("Date")
            )
            fig.add_trace(go.Scatter(
                x=cohort_daily["Date"], y=cohort_daily[var],
                mode="lines", name=f"{pos_group} Avg",
                line=dict(color="#9ca3af", width=2, dash="dash"),
                legendgroup="cohort", showlegend=(idx == 0),
                hovertemplate=f"{pos_group} Avg: %{{y:.1f}}<extra></extra>",
            ), row=row, col=col)

    fig = _apply_light_theme(
        fig,
        height=340 * nrows,
        title_text=f"{athlete}  ·  {pos_group} @ {affiliate}",
    )
    for ann in fig.layout.annotations:
        ann.font = dict(family="Oswald, sans-serif", size=12, color=NAT_NAVY)

    return fig


def affiliate_date_chart(
    df: pd.DataFrame,
    affiliate: str,
    date,
    variables: list = None,
) -> go.Figure:
    if variables is None:
        variables = [v for v in GPS_VARIABLES if v in df.columns]
    if not variables:
        return _empty_fig("No variables selected.")

    data = df.copy()
    if affiliate != "All":
        data = data[data["Affiliate"] == affiliate]

    data = data[data["Date"].dt.date == date].copy()
    if data.empty:
        return _empty_fig(f"No data for {date}")

    data["_day_label"] = data["Session Type"].apply(_day_label)
    data["_flag_count"] = data["flag_reasons"].apply(
        lambda x: len(x) if isinstance(x, list) else 0
    )
    data = (
        data.sort_values("_flag_count", ascending=False)
        .drop_duplicates(subset=["Athlete"], keep="first")
        .sort_values("Athlete")
    )

    ncols = 2
    nrows = math.ceil(len(variables) / ncols)

    fig = make_subplots(
        rows=nrows, cols=ncols,
        subplot_titles=[v.replace("High Speed Running (Absolute)", "HSR") for v in variables],
        horizontal_spacing=0.12,
        vertical_spacing=0.18,
    )

    for idx, var in enumerate(variables):
        row = idx // ncols + 1
        col = idx % ncols + 1
        if var not in data.columns:
            continue

        is_flagged         = data.get("is_flagged", pd.Series(False, index=data.index))
        bar_colors         = data["Session Type"].apply(_day_color).tolist()
        marker_line_colors = [NAT_RED if f else "white" for f in is_flagged]
        marker_line_widths = [2.5 if f else 0 for f in is_flagged]

        fig.add_trace(go.Bar(
            x=data["Athlete"], y=data[var],
            name=var,
            marker=dict(color=bar_colors,
                        line=dict(color=marker_line_colors, width=marker_line_widths)),
            showlegend=False,
            hovertemplate=(
                "<b>%{x}</b><br>"
                f"{var}: %{{y:.1f}}<br>"
                "Session: %{customdata}<extra></extra>"
            ),
            customdata=data["_day_label"].tolist(),
        ), row=row, col=col)

    for label, color in [("High", NAT_RED), ("Mod", "#b45309"), ("Low", "#065f46")]:
        fig.add_trace(go.Bar(x=[None], y=[None], name=label,
                             marker_color=color, showlegend=True))

    date_str = date.strftime("%b %d, %Y") if hasattr(date, "strftime") else str(date)
    fig      = _apply_light_theme(fig, height=340 * nrows, title_text=f"{affiliate}  ·  {date_str}")
    fig.update_layout(barmode="group")
    fig.update_xaxes(tickangle=-35, showgrid=False)
    for ann in fig.layout.annotations:
        ann.font = dict(family="Oswald, sans-serif", size=12, color=NAT_NAVY)

    return fig


def affiliate_trend_over_time(
    df: pd.DataFrame,
    affiliate: str,
    variable: str,
) -> go.Figure:
    data = df.copy()
    if affiliate != "All":
        data = data[data["Affiliate"] == affiliate]
    if data.empty or variable not in data.columns:
        return _empty_fig(f"No data for {variable}")

    data["_day_label"] = data["Session Type"].apply(_day_label)
    daily = (
        data.groupby(["Date", "_day_label"])[variable]
        .mean().reset_index()
    )
    daily.columns = ["Date", "Day Type", "Mean"]
    daily = daily.sort_values("Date")

    fig = go.Figure()
    for day_label, grp in daily.groupby("Day Type", sort=False):
        color = _day_color(day_label)
        fig.add_trace(go.Scatter(
            x=grp["Date"], y=grp["Mean"],
            mode="lines+markers", name=day_label,
            line=dict(color=color, width=2.5),
            marker=dict(color=color, size=8, line=dict(color="white", width=1.5)),
            hovertemplate=(
                f"<b>{day_label}</b><br>Date: %{{x|%b %d}}<br>"
                f"{variable} avg: %{{y:.1f}}<extra></extra>"
            ),
        ))

    short_var = variable.replace("High Speed Running (Absolute)", "HSR")
    fig = _apply_light_theme(
        fig, height=320,
        title_text=f"{affiliate}  ·  {short_var} — 30-Day Trend",
    )
    return fig


def _empty_fig(msg: str = "No data available") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=msg, xref="paper", yref="paper",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=14, color="#9ca3af", family="Lato, sans-serif"),
    )
    fig.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig
