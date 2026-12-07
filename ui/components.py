import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ui.formatters import delta_row_html
from ui.theme import COLORS, FONT, PLOTLY_CONFIG, SCALE_RED


def show_chart(fig):
    try:
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)


def show_df(df, **kwargs):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def bordered_card(stretch: bool = True):
    if stretch:
        try:
            return st.container(border=True, height="stretch")
        except TypeError:
            pass
    return st.container(border=True)


def card_head(title: str, sub: str = ""):
    sub_html = f'<div class="card-sub" title="{sub}">{sub}</div>' if sub else '<div class="card-sub">&nbsp;</div>'
    st.markdown(f'<div class="card-head"><div class="card-title">{title}</div>{sub_html}</div>', unsafe_allow_html=True)


def callout(text: str, alert: bool = False):
    cls = "callout alert" if alert else "callout"
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)


def scope_bar(badge: str, text: str, kind: str = "dynamic"):
    st.markdown(
        f'<div class="scope-bar">'
        f'  <span class="scope-badge {kind}">{badge}</span>'
        f'  <span class="scope-text">{text}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _monotone_cubic_path(pts: list[tuple[float, float]]) -> str:
    """Gera path SVG com spline cúbica monótona (Fritsch-Carlson), suavizando sem criar picos falsos."""
    n = len(pts)
    if n < 2:
        return ""
    if n == 2:
        return f"M {pts[0][0]:.2f},{pts[0][1]:.2f} L {pts[1][0]:.2f},{pts[1][1]:.2f}"

    h = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    d = [(pts[i + 1][1] - pts[i][1]) / h[i] for i in range(n - 1)]

    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0.0:
            m[i] = 2.0 * d[i - 1] * d[i] / (d[i - 1] + d[i])

    for i in range(n - 1):
        if abs(d[i]) < 1e-12:
            m[i] = 0.0
            m[i + 1] = 0.0
        else:
            a = m[i] / d[i]
            b = m[i + 1] / d[i]
            s = a * a + b * b
            if s > 9.0:
                t = 3.0 / (s ** 0.5)
                m[i] = t * a * d[i]
                m[i + 1] = t * b * d[i]

    cmds = [f"M {pts[0][0]:.2f},{pts[0][1]:.2f}"]
    for i in range(n - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        dx = h[i] / 3.0
        cx1, cy1 = x0 + dx, y0 + m[i] * dx
        cx2, cy2 = x1 - dx, y1 - m[i + 1] * dx
        cmds.append(f"C {cx1:.2f},{cy1:.2f} {cx2:.2f},{cy2:.2f} {x1:.2f},{y1:.2f}")
    return " ".join(cmds)


def preparar_sparkline_kpi(
    df_kpi_f: pd.DataFrame,
    col: str,
    den: str | None = None,
    usando_filtro_mes: bool = False,
) -> tuple[pd.Series, str]:
    """
    Prepara uma série legível para os sparklines dos KPIs:
    - > 24 meses contínuos: agrega por trimestre (média mensal ou taxa trimestral) + suavização leve (EMA),
      evitando ruído de contagens baixas e quedas artificiais em trimestres parciais;
    - 6 a 24 meses contínuos: média/taxa móvel de 3 meses;
    - < 6 pontos ou meses específicos selecionados: mantém os períodos selecionados sem misturar meses distantes.
    """
    if df_kpi_f.empty:
        return pd.Series(dtype=float), ""

    df_ord = df_kpi_f.sort_values("mes")
    n = len(df_ord)

    if not usando_filtro_mes and n > 24:
        trimestre = df_ord["mes"].dt.to_period("Q")
        if den is None:
            serie = df_ord.groupby(trimestre, sort=True)[col].mean()
            tooltip = "Tendência trimestral suavizada (média mensal)"
        else:
            agg = df_ord.groupby(trimestre, sort=True)[[col, den]].sum()
            serie = 100.0 * agg[col] / agg[den].replace(0, np.nan)
            tooltip = "Tendência trimestral suavizada (%)"
        serie = serie.dropna()
        if len(serie) >= 3:
            serie = serie.ewm(span=3, adjust=True).mean()
        return serie, tooltip

    if not usando_filtro_mes and n >= 6:
        if den is None:
            serie = df_ord[col].rolling(3, min_periods=1).mean()
            tooltip = "Tendência mensal suavizada (média móvel 3m)"
        else:
            num = df_ord[col].rolling(3, min_periods=1).sum()
            denom = df_ord[den].rolling(3, min_periods=1).sum().replace(0, np.nan)
            serie = (100.0 * num / denom).dropna()
            tooltip = "Tendência mensal suavizada (% • janela móvel 3m)"
        return serie, tooltip

    if den is None:
        serie = df_ord[col]
    else:
        serie = (100.0 * df_ord[col] / df_ord[den].replace(0, np.nan)).dropna()
    tooltip = "Evolução nos meses selecionados" if usando_filtro_mes else "Evolução mensal no recorte"
    return serie, tooltip


def sparkline_svg(values, color=COLORS["primary"], w=96, h=36, tooltip: str = "") -> str:
    vals = [float(v) for v in values if pd.notna(v) and np.isfinite(float(v))]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    pad_x = 4.0
    pad_y = 4.5
    step = (w - 2.0 * pad_x) / (len(vals) - 1)
    if (hi - lo) < 1e-9:
        pts = [(pad_x + i * step, h / 2.0) for i in range(len(vals))]
    else:
        rng = hi - lo
        pts = [
            (pad_x + i * step, h - pad_y - (v - lo) / rng * (h - 2.0 * pad_y))
            for i, v in enumerate(vals)
        ]

    line_d = _monotone_cubic_path(pts)
    base_y = h - 1.5
    area_d = f"{line_d} L {pts[-1][0]:.2f},{base_y:.2f} L {pts[0][0]:.2f},{base_y:.2f} Z"
    lx, ly = pts[-1]
    grad_id = f"sg_{color.lstrip('#')}_{len(vals)}_{int(abs(sum(vals) * 100)) % 100000}"
    title_attr = f' title="{tooltip}"' if tooltip else ""
    title_tag = f"<title>{tooltip}</title>" if tooltip else ""

    return (
        f'<div class="kpi-spark-wrap"{title_attr}>'
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
        f"{title_tag}"
        f"<defs>"
        f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{color}" stop-opacity="0.22"/>'
        f'<stop offset="100%" stop-color="{color}" stop-opacity="0.0"/>'
        f"</linearGradient>"
        f"</defs>"
        f'<path d="{area_d}" fill="url(#{grad_id})"/>'
        f'<path d="{line_d}" fill="none" stroke="{color}" stroke-width="1.75" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{lx:.2f}" cy="{ly:.2f}" r="2.6" fill="{color}" stroke="#FFFFFF" stroke-width="1.1"/>'
        f"</svg></div>"
    )


def kpi_box(
    title,
    value,
    pill="",
    pill_class="pill-blue",
    sub="",
    accent="primary",
    delta=None,
    show_delta=False,
    delta_neutral=False,
    spark=None,
    spark_color=COLORS["primary"],
    spark_tooltip="",
    text_value=False,
    stack_sub=False,
):
    """Cartão KPI com listra superior colorida, sparkline sem sobreposição, pílula e linha de delta."""
    extra_cls = ""
    if show_delta:
        extra_cls += " with-delta"
    if stack_sub:
        extra_cls += " stacked"
    card_cls = f"kpi accent-{accent}{extra_cls}"
    num_cls = "kpi-number text" if text_value else "kpi-number"
    spark_html = sparkline_svg(spark, spark_color, tooltip=spark_tooltip) if spark is not None else ""
    pill_html = f'<span class="kpi-pill {pill_class}">{pill}</span>' if pill else ""

    if stack_sub and pill and sub:
        sub_row = (
            f'<div class="kpi-row">{pill_html}</div>'
            f'<div class="kpi-row"><span class="kpi-meta-txt" title="{sub}">{sub}</span></div>'
        )
    elif pill or sub:
        sub_row = f'<div class="kpi-row">{pill_html}<span class="kpi-meta-txt" title="{sub}">{sub}</span></div>'
    else:
        sub_row = ""

    delta_row = delta_row_html(delta, neutral=delta_neutral) if show_delta else ""

    st.markdown(
        f'<div class="{card_cls}">'
        f'  <div class="kpi-head">'
        f'    <div class="kpi-main">'
        f'      <div class="kpi-title">{title}</div>'
        f'      <div class="{num_cls}">{value}</div>'
        f'    </div>'
        f'    {spark_html}'
        f'  </div>'
        f'  <div class="kpi-footer">'
        f'    {sub_row}'
        f'    {delta_row}'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def style_fig(fig, height=360, legend_top=False, margin=None):
    default_margin = dict(l=6, r=8, t=34 if legend_top else 12, b=6)
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=COLORS["text"], size=12),
        margin=margin or default_margin,
        separators=",.",
        hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, font_family=FONT, bordercolor=COLORS["border"]),
    )
    if legend_top:
        fig.update_layout(
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.01,
                xanchor="right",
                x=1,
                title="",
                font=dict(size=11, color=COLORS["muted"]),
            )
        )
    fig.update_xaxes(showgrid=False, linecolor=COLORS["border"], tickfont=dict(color=COLORS["muted"], size=11))
    fig.update_yaxes(gridcolor="#F1F5F9", zeroline=False, tickfont=dict(color=COLORS["muted"], size=11))
    return fig


def mapa_vias(df, lat, lon, size, color, hover_name, hover_data, height=480):
    kwargs = dict(
        data_frame=df,
        lat=lat,
        lon=lon,
        size=size,
        color=color,
        hover_name=hover_name,
        hover_data=hover_data,
        color_continuous_scale=SCALE_RED,
        size_max=25,
        zoom=10.6,
        center=dict(lat=float(df[lat].mean()), lon=float(df[lon].mean())),
    )
    if hasattr(px, "scatter_map"):
        fig = px.scatter_map(**kwargs, map_style="carto-positron")
    else:
        fig = px.scatter_mapbox(**kwargs, mapbox_style="carto-positron")
    style_fig(fig, height=height, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_layout(
        coloraxis_colorbar=dict(
            thickness=10,
            len=0.52,
            ticksuffix="%",
            title="",
            x=0.985,
            bgcolor="rgba(255,255,255,0.85)",
            outlinewidth=0,
        ),
    )
    return fig
