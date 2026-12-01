import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

# ==============================================================================
# CONFIGURAÇÃO DA PÁGINA
# ==============================================================================
st.set_page_config(
    page_title="EPTC Analytics | Sinistros de Trânsito — Porto Alegre",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# PALETA CENTRALIZADA
# ==============================================================================
COLORS = {
    "primary": "#2563EB",
    "primary_soft": "#BFDBFE",
    "danger": "#E11D48",
    "danger_soft": "#FECDD3",
    "amber": "#F59E0B",
    "good": "#059669",
    "slate": "#0F172A",
    "text": "#334155",
    "muted": "#64748B",
    "grid": "#E2E8F0",
    "male": "#2563EB",
    "female": "#F97316",
}
FONT = "Inter, -apple-system, 'Segoe UI', sans-serif"

# ==============================================================================
# ESTILO (CSS CUSTOMIZADO)
# ==============================================================================
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, .stApp, [class*="st-"], button, input, textarea {
            font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif;
        }
        /* Preserva a fonte de ícones do Streamlit */
        span[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded {
            font-family: 'Material Symbols Rounded', 'Material Icons' !important;
        }

        .stApp { background-color: #F1F5F9; }

        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 1480px;
        }

        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }

        /* Banner superior */
        .pbi-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            padding: 1.25rem 1.75rem;
            border-radius: 12px;
            color: #FFFFFF;
            margin-bottom: 0.75rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
        }
        .pbi-header h1 {
            margin: 0;
            padding: 0;
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .pbi-header p {
            margin: 0.25rem 0 0 0;
            font-size: 0.88rem;
            color: #CBD5E1;
        }
        .pbi-badge {
            background: rgba(37, 99, 235, 0.22);
            border: 1px solid rgba(96, 165, 250, 0.45);
            color: #DBEAFE;
            padding: 0.4rem 0.85rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            white-space: nowrap;
        }

        /* Filtros ativos (chips) */
        .chips { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 1rem; align-items: center; }
        .chips-label { font-size: 0.75rem; color: #64748B; font-weight: 600; margin-right: 0.15rem; }
        .chip {
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            color: #334155;
            padding: 0.15rem 0.65rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        .chip.on { background: #FEF3C7; border-color: #FCD34D; color: #92400E; }

        /* KPI cards */
        .kpi-card {
            position: relative;
            background-color: #FFFFFF;
            border-radius: 10px;
            padding: 1.1rem 1.25rem;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #2563EB;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
            margin-bottom: 0.75rem;
            min-height: 132px;
        }
        .kpi-card.danger { border-left-color: #E11D48; }
        .kpi-card.amber  { border-left-color: #F59E0B; }
        .kpi-card.slate  { border-left-color: #0F172A; }

        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            color: #64748B;
            margin-bottom: 0.3rem;
        }
        .kpi-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.15;
            font-variant-numeric: tabular-nums;
        }
        .kpi-sub {
            font-size: 0.80rem;
            color: #475569;
            margin-top: 0.4rem;
            line-height: 1.7;
        }
        .kpi-pill {
            display: inline-block;
            padding: 0.12rem 0.5rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.74rem;
            margin-right: 0.35rem;
        }
        .pill-red   { background: #FFE4E6; color: #BE123C; }
        .pill-blue  { background: #DBEAFE; color: #1D4ED8; }
        .pill-amber { background: #FEF3C7; color: #B45309; }
        .pill-green { background: #D1FAE5; color: #047857; }
        .pill-gray  { background: #F1F5F9; color: #475569; }

        .kpi-spark { position: absolute; right: 14px; top: 14px; opacity: 0.95; }

        /* Containers com borda = cards brancos */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0 !important;
            border-radius: 10px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
            padding: 0.5rem 0.75rem;
        }

        /* Abas */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background-color: transparent;
            border-bottom: 2px solid #E2E8F0;
            padding-bottom: 0;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-bottom: none;
            border-radius: 8px 8px 0 0;
            padding: 0.55rem 1.15rem;
            font-weight: 600;
            font-size: 0.88rem;
            color: #475569;
        }
        .stTabs [aria-selected="true"] {
            background-color: #2563EB !important;
            color: #FFFFFF !important;
            border-color: #2563EB !important;
        }
        .stTabs [data-baseweb="tab-highlight"] { background-color: transparent !important; }

        /* Insight dinâmico */
        .insight-box {
            background-color: #F8FAFC;
            border-left: 3px solid #2563EB;
            padding: 0.7rem 1rem;
            border-radius: 0 8px 8px 0;
            font-size: 0.85rem;
            color: #334155;
            margin-top: 0.5rem;
            line-height: 1.5;
        }
        .insight-box.alert { border-left-color: #E11D48; background-color: #FFF1F2; }

        .chart-note { font-size: 0.78rem; color: #64748B; margin: 0.15rem 0 0.35rem 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

PLOTLY_CONFIG = {"displayModeBar": False}


# ==============================================================================
# HELPERS DE FORMATAÇÃO
# ==============================================================================
def fmt_int(n) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def fmt_dec(x, casas: int = 2) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def safe_div(a, b, default=0.0):
    return a / b if b else default


# ==============================================================================
# HELPERS DE COMPONENTES
# ==============================================================================
def show_chart(fig):
    """Compatível com versões novas (width='stretch') e antigas do Streamlit."""
    try:
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG)


def show_df(df, **kwargs):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)


def sparkline_svg(values, color=COLORS["primary"], w=96, h=34) -> str:
    """Mini gráfico de linha em SVG puro, para dentro do card de KPI."""
    vals = [float(v) for v in values if pd.notna(v)]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1.0
    pad = 3
    step = (w - 2 * pad) / (len(vals) - 1)
    pts = [(pad + i * step, h - pad - (v - lo) / rng * (h - 2 * pad)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pad},{h - pad} {line} {pts[-1][0]:.1f},{h - pad}"
    lx, ly = pts[-1]
    return (
        f'<svg class="kpi-spark" width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
        f'<polygon points="{area}" fill="{color}" fill-opacity="0.12"/>'
        f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="1.8" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.4" fill="{color}"/>'
        f"</svg>"
    )


def calc_delta(df, col, den=None):
    """
    Compara o último ano do recorte com o anterior.
    - den=None: variação % da média mensal (robusto a ano incompleto).
    - den informado: variação em p.p. da taxa 100*sum(col)/sum(den).
    Retorna (valor, unidade, ano_atual, ano_anterior) ou None.
    """
    anos = sorted(df["ano"].unique())
    if len(anos) < 2:
        return None
    a, b = anos[-1], anos[-2]
    da, db = df[df["ano"] == a], df[df["ano"] == b]
    if den is None:
        va, vb = da[col].mean(), db[col].mean()
        if not vb or pd.isna(vb) or pd.isna(va):
            return None
        return 100.0 * (va - vb) / vb, "%", a, b
    if not da[den].sum() or not db[den].sum():
        return None
    va = 100.0 * da[col].sum() / da[den].sum()
    vb = 100.0 * db[col].sum() / db[den].sum()
    return va - vb, "p.p.", a, b


def delta_html(delta) -> str:
    """Para sinistros e mortes, subir é ruim (vermelho) e cair é bom (verde)."""
    if delta is None:
        return ""
    valor, unidade, a, b = delta
    if abs(valor) < 0.05:
        cls, seta = "pill-gray", "•"
    elif valor > 0:
        cls, seta = "pill-red", "▲"
    else:
        cls, seta = "pill-green", "▼"
    texto = f"{seta} {fmt_dec(abs(valor), 1)} {unidade}"
    return f'<span class="kpi-pill {cls}">{texto}</span><span>vs {b} ({a})</span>'


def kpi_card(label, value, pill="", pill_class="pill-blue", sub="", accent="",
             delta=None, spark=None, spark_color=COLORS["primary"]):
    pill_html = f'<span class="kpi-pill {pill_class}">{pill}</span>' if pill else ""
    delta_line = f"<div class='kpi-sub'>{delta_html(delta)}</div>" if delta else ""
    spark_html = sparkline_svg(spark, spark_color) if spark is not None else ""
    html = (
        f'<div class="kpi-card {accent}">'
        f"{spark_html}"
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-sub">{pill_html}{sub}</div>'
        f"{delta_line}"
        f"</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def insight(texto: str, alerta: bool = False):
    cls = "insight-box alert" if alerta else "insight-box"
    st.markdown(f'<div class="{cls}">{texto}</div>', unsafe_allow_html=True)


def style_plotly(fig, height=400, title=""):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=COLORS["slate"]), x=0, xanchor="left") if title else None,
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=COLORS["text"], size=12),
        margin=dict(l=12, r=12, t=52 if title else 20, b=12),
        separators=",.",  # formato brasileiro: 1.234,5
        hoverlabel=dict(bgcolor="white", font_size=12, font_family=FONT, bordercolor=COLORS["grid"]),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor=COLORS["grid"], zeroline=False)
    return fig


def chips_filtros(ano_ini, ano_fim, excl_cons, excl_ench, min_via):
    chips = [f'<span class="chip">Período: {ano_ini}–{ano_fim}</span>']
    chips.append(
        f'<span class="chip on">Sem últimos 60 dias</span>' if excl_cons
        else '<span class="chip">Com meses em consolidação</span>'
    )
    chips.append(
        '<span class="chip on">Sem enchente 2024</span>' if excl_ench
        else '<span class="chip">Com enchente 2024</span>'
    )
    chips.append(f'<span class="chip">Vias com ≥ {min_via} sinistros</span>')
    st.markdown(
        f'<div class="chips"><span class="chips-label">Filtros ativos</span>{"".join(chips)}</div>',
        unsafe_allow_html=True,
    )


# ==============================================================================
# CONEXÃO E CARGA DA CAMADA GOLD
# ==============================================================================
@st.cache_resource
def get_engine():
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url and "DATABASE_URL" in st.secrets:
        db_url = st.secrets["DATABASE_URL"]
    if not db_url:
        st.error("Variável DATABASE_URL não encontrada no .env ou em st.secrets.")
        st.stop()
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(db_url)


@st.cache_data(ttl=3600)
def load_gold_data():
    engine = get_engine()
    df_kpi = pd.read_sql("SELECT * FROM gold.kpi_mensal ORDER BY mes;", engine)
    df_hora = pd.read_sql("SELECT * FROM gold.risco_horario ORDER BY num_dia, hora_int;", engine)
    df_vias = pd.read_sql("SELECT * FROM gold.ranking_vias;", engine)
    df_vit = pd.read_sql("SELECT * FROM gold.perfil_vitimas;", engine)

    df_kpi["mes"] = pd.to_datetime(df_kpi["mes"])
    df_kpi["ano"] = df_kpi["mes"].dt.year
    return df_kpi, df_hora, df_vias, df_vit


df_kpi, df_hora, df_vias, df_vit = load_gold_data()

# ==============================================================================
# SIDEBAR — SEGMENTAÇÃO DE DADOS
# ==============================================================================
with st.sidebar:
    st.markdown("### Segmentação de Dados")
    st.caption("Ajuste o recorte temporal e os filtros analíticos")

    anos_disponiveis = sorted(df_kpi["ano"].unique())
    if len(anos_disponiveis) > 1:
        ano_ini, ano_fim = st.select_slider(
            "Período (Anos)",
            options=anos_disponiveis,
            value=(anos_disponiveis[0], anos_disponiveis[-1]),
        )
    else:
        ano_ini = ano_fim = anos_disponiveis[0]

    st.markdown("---")
    st.markdown("**Controles de Qualidade**")
    excluir_consolidacao = st.toggle(
        "Excluir últimos 60 dias",
        value=True,
        help="Remove meses em janela de consolidação (óbitos até 30 dias após o sinistro).",
    )
    excluir_enchente = st.toggle(
        "Excluir enchente (mai–jun/2024)",
        value=False,
        help="Isola a anomalia histórica das enchentes de Porto Alegre.",
    )

    st.markdown("---")
    st.markdown("**Filtro de Vias**")
    min_acidentes_via = st.slider(
        "Mínimo de sinistros por via",
        min_value=20,
        max_value=500,
        value=100,
        step=20,
    )

    st.markdown("---")
    ultima_att = pd.to_datetime(df_kpi["atualizado_em"].max()).strftime("%d/%m/%Y %H:%M")
    st.caption(f"**Fonte:** Dados Abertos EPTC\n\n**Camada Gold:** Neon PostgreSQL\n\n**Atualização:** {ultima_att}")

# Aplica filtros
df_kpi_f = df_kpi[(df_kpi["ano"] >= ano_ini) & (df_kpi["ano"] <= ano_fim)].copy()
if excluir_consolidacao:
    df_kpi_f = df_kpi_f[~df_kpi_f["is_em_consolidacao"]]
if excluir_enchente:
    df_kpi_f = df_kpi_f[~df_kpi_f["is_enchente_2024"]]
df_kpi_f = df_kpi_f.sort_values("mes")

# ==============================================================================
# BANNER EXECUTIVO + FILTROS ATIVOS
# ==============================================================================
st.markdown(
    f"""
    <div class="pbi-header">
        <div>
            <h1>Monitoramento de Sinistros de Trânsito — Porto Alegre</h1>
            <p>Painel Executivo de Segurança Viária • Base Oficial EPTC ({ano_ini}–{ano_fim})</p>
        </div>
        <div class="pbi-badge">Camada Gold • Atualizado em {ultima_att}</div>
    </div>
    """,
    unsafe_allow_html=True,
)
chips_filtros(ano_ini, ano_fim, excluir_consolidacao, excluir_enchente, min_acidentes_via)

if df_kpi_f.empty:
    st.warning("Nenhum dado para o recorte selecionado. Amplie o período ou desative algum filtro na barra lateral.")
    st.stop()

# ==============================================================================
# ABAS
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "Visão Geral",
    "Risco Horário (Dia × Hora)",
    "Vias Críticas & Mapa",
    "Perfil das Vítimas",
])

# ------------------------------------------------------------------------------
# ABA 1 — VISÃO GERAL
# ------------------------------------------------------------------------------
with tab1:
    total_acid = int(df_kpi_f["total_acidentes"].sum())
    total_graves = int(df_kpi_f["graves_fatais"].sum())
    taxa_grav = 100.0 * safe_div(total_graves, total_acid)
    total_mortes = int(df_kpi_f["total_mortes"].sum())
    mortes_local = int(df_kpi_f["mortes_local"].sum())
    mortes_post = int(df_kpi_f["mortes_posteriores"].sum())
    pct_post = 100.0 * safe_div(mortes_post, total_mortes)
    media_mensal = int(df_kpi_f["total_acidentes"].mean())

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card(
            "Total de Sinistros",
            fmt_int(total_acid),
            pill=f"~{fmt_int(media_mensal)}/mês",
            pill_class="pill-blue",
            sub="média no recorte",
            delta=calc_delta(df_kpi_f, "total_acidentes"),
            spark=df_kpi_f["total_acidentes"],
            spark_color=COLORS["primary"],
        )
    with c2:
        kpi_card(
            "Graves ou Fatais",
            fmt_int(total_graves),
            pill=f"{fmt_dec(taxa_grav, 2)}%",
            pill_class="pill-red",
            sub="taxa de gravidade",
            accent="danger",
            delta=calc_delta(df_kpi_f, "graves_fatais"),
            spark=df_kpi_f["graves_fatais"],
            spark_color=COLORS["danger"],
        )
    with c3:
        kpi_card(
            "Total de Óbitos",
            fmt_int(total_mortes),
            pill=f"{fmt_int(mortes_local)} no local",
            pill_class="pill-amber",
            sub=f"e {fmt_int(mortes_post)} posteriores",
            accent="slate",
            delta=calc_delta(df_kpi_f, "total_mortes"),
            spark=df_kpi_f["total_mortes"],
            spark_color=COLORS["slate"],
        )
    with c4:
        kpi_card(
            "Mortes Posteriores (30d)",
            f"{fmt_dec(pct_post, 1)}%",
            pill=f"{fmt_int(mortes_post)} óbitos",
            pill_class="pill-red",
            sub="até 30 dias após",
            accent="amber",
            delta=calc_delta(df_kpi_f, "mortes_posteriores", den="total_mortes"),
            spark=df_kpi_f["mortes_posteriores"],
            spark_color=COLORS["amber"],
        )

    col_main, col_side = st.columns([2.4, 1])

    with col_main:
        with st.container(border=True):
            # Média móvel de 3 meses calculada com somas (mais correta que média de taxas)
            roll_grav = (
                100.0
                * df_kpi_f["graves_fatais"].rolling(3, min_periods=3).sum()
                / df_kpi_f["total_acidentes"].rolling(3, min_periods=3).sum()
            )

            fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
            fig_trend.add_trace(
                go.Bar(
                    x=df_kpi_f["mes"],
                    y=df_kpi_f["total_acidentes"],
                    name="Total de Sinistros",
                    marker_color=COLORS["primary_soft"],
                    marker_line_width=0,
                    hovertemplate="%{y:,.0f}<extra>Sinistros</extra>",
                ),
                secondary_y=False,
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=df_kpi_f["mes"],
                    y=df_kpi_f["pct_grave_fatal"],
                    name="% Graves/Fatais (mensal)",
                    mode="lines",
                    line=dict(color=COLORS["danger_soft"], width=1.5),
                    hovertemplate="%{y:.2f}%<extra>Mensal</extra>",
                ),
                secondary_y=True,
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=df_kpi_f["mes"],
                    y=roll_grav,
                    name="Média móvel 3 meses",
                    mode="lines",
                    line=dict(color=COLORS["danger"], width=3),
                    hovertemplate="%{y:.2f}%<extra>Média móvel 3m</extra>",
                ),
                secondary_y=True,
            )

            # Destaque da enchente, só se houver dados do período no recorte
            if not excluir_enchente and df_kpi_f["is_enchente_2024"].any():
                fig_trend.add_vrect(
                    x0="2024-04-20",
                    x1="2024-06-20",
                    fillcolor=COLORS["amber"],
                    opacity=0.14,
                    line_width=0,
                    annotation_text="Enchente 2024",
                    annotation_position="top left",
                    annotation_font=dict(size=11, color="#B45309"),
                )

            style_plotly(fig_trend, height=400, title="Evolução Mensal — Volume de Sinistros vs. Taxa de Gravidade")
            fig_trend.update_layout(
                hovermode="x unified",
                bargap=0.25,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            )
            fig_trend.update_yaxes(title_text="Sinistros", secondary_y=False, rangemode="tozero")
            fig_trend.update_yaxes(
                title_text="% Graves/Fatais", secondary_y=True, ticksuffix="%", showgrid=False, rangemode="tozero"
            )
            show_chart(fig_trend)

    with col_side:
        with st.container(border=True):
            if total_mortes > 0:
                fig_donut = px.pie(
                    names=["Óbitos no Local", "Óbitos Posteriores (30d)"],
                    values=[mortes_local, mortes_post],
                    hole=0.64,
                    color_discrete_sequence=[COLORS["slate"], COLORS["danger"]],
                )
                fig_donut.update_traces(
                    textposition="auto",
                    textinfo="percent+value",
                    insidetextfont=dict(color="#FFFFFF", size=12),
                    outsidetextfont=dict(color=COLORS["slate"], size=12),
                    sort=False,
                    hovertemplate="%{label}<br>%{value:,} óbitos (%{percent})<extra></extra>",
                )
                fig_donut.add_annotation(
                    text=f"<b style='font-size:26px;color:{COLORS['slate']}'>{fmt_int(total_mortes)}</b>"
                         f"<br><span style='font-size:12px;color:{COLORS['muted']}'>óbitos</span>",
                    x=0.5, y=0.5, showarrow=False,
                )
                style_plotly(fig_donut, height=320, title="Composição da Letalidade")
                fig_donut.update_layout(
                    legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5),
                )
                show_chart(fig_donut)
            else:
                st.info("Sem óbitos no recorte selecionado.")

            insight(
                f"<strong>Ponto de atenção:</strong> {fmt_dec(pct_post, 1)}% das fatalidades ocorrem após o "
                f"atendimento inicial. Análises focadas apenas no local deixam de contar {fmt_int(mortes_post)} "
                f"óbitos no recorte.",
                alerta=pct_post >= 30,
            )

# ------------------------------------------------------------------------------
# ABA 2 — RISCO HORÁRIO (DIA × HORA)
# ------------------------------------------------------------------------------
with tab2:
    diurno = df_hora[~df_hora["is_noturno"]]
    noturno = df_hora[df_hora["is_noturno"]]

    vol_diurno = int(diurno["total_acidentes"].sum())
    vol_noturno = int(noturno["total_acidentes"].sum())
    taxa_diurna = 100.0 * safe_div(diurno["graves_fatais"].sum(), vol_diurno)
    taxa_noturna = 100.0 * safe_div(noturno["graves_fatais"].sum(), vol_noturno)
    fator_noturno = safe_div(taxa_noturna, taxa_diurna)

    k1, k2, k3 = st.columns(3)
    with k1:
        kpi_card(
            "Gravidade Diurna",
            f"{fmt_dec(taxa_diurna, 2)}%",
            pill=f"{fmt_int(vol_diurno)} sinistros",
            pill_class="pill-blue",
            sub="maior volume, menor severidade",
        )
    with k2:
        kpi_card(
            "Gravidade Noturna",
            f"{fmt_dec(taxa_noturna, 2)}%",
            pill=f"{taxa_noturna - taxa_diurna:+.2f} p.p.".replace(".", ","),
            pill_class="pill-red",
            sub=f"{fmt_int(vol_noturno)} sinistros no período",
            accent="danger",
        )
    with k3:
        kpi_card(
            "Fator de Risco Noturno",
            f"{fmt_dec(fator_noturno, 2)}x",
            pill="Prioridade de blitz",
            pill_class="pill-amber",
            sub="chance relativa de gravidade à noite",
            accent="amber",
        )

    ordem_dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
    piv_vol = df_hora.pivot(index="dia_semana", columns="hora_int", values="total_acidentes").reindex(ordem_dias)
    piv_grav = df_hora.pivot(index="dia_semana", columns="hora_int", values="pct_grave_fatal").reindex(ordem_dias)

    with st.container(border=True):
        min_n = st.slider(
            "Amostra mínima por célula (dia × hora) para exibir a taxa de gravidade",
            min_value=0,
            max_value=100,
            value=30,
            step=5,
            help="Células com poucos sinistros geram taxas instáveis. Abaixo do mínimo, a célula fica vazia.",
        )

    piv_grav_mask = piv_grav.where(piv_vol >= min_n)

    col_h1, col_h2 = st.columns(2)

    with col_h1:
        with st.container(border=True):
            fig_vol = px.imshow(
                piv_vol,
                color_continuous_scale="Blues",
                zmin=0,
                labels=dict(x="Hora do Dia", y="", color="Sinistros"),
                aspect="auto",
            )
            fig_vol.update_traces(hovertemplate="%{y} às %{x}h<br>%{z:,.0f} sinistros<extra></extra>")
            style_plotly(fig_vol, height=330, title="Volume — Dia × Hora")
            fig_vol.update_xaxes(dtick=2, side="bottom")
            fig_vol.update_layout(coloraxis_colorbar=dict(thickness=10, len=0.9, title=""))
            show_chart(fig_vol)

    with col_h2:
        with st.container(border=True):
            fig_grav = px.imshow(
                piv_grav_mask,
                color_continuous_scale="Reds",
                zmin=0,
                labels=dict(x="Hora do Dia", y="", color="% Graves"),
                aspect="auto",
            )
            fig_grav.update_traces(hovertemplate="%{y} às %{x}h<br>%{z:.2f}% graves ou fatais<extra></extra>")
            style_plotly(fig_grav, height=330, title="Severidade — % Graves ou Fatais")
            fig_grav.update_xaxes(dtick=2, side="bottom")
            fig_grav.update_layout(coloraxis_colorbar=dict(thickness=10, len=0.9, ticksuffix="%", title=""))
            show_chart(fig_grav)

    # Insight dinâmico, calculado a partir dos próprios dados
    por_hora = (
        df_hora.groupby("hora_int", as_index=False)
        .agg(total=("total_acidentes", "sum"), graves=("graves_fatais", "sum"))
    )
    por_hora["taxa"] = 100.0 * por_hora["graves"] / por_hora["total"].where(por_hora["total"] > 0)
    por_hora_ok = por_hora[por_hora["total"] >= 30].dropna(subset=["taxa"])

    if not por_hora.empty and not por_hora_ok.empty:
        h_vol = por_hora.loc[por_hora["total"].idxmax()]
        h_risco = por_hora_ok.loc[por_hora_ok["taxa"].idxmax()]
        insight(
            f"<strong>Leitura rápida:</strong> o maior volume está às <strong>{int(h_vol['hora_int']):02d}h</strong> "
            f"({fmt_int(h_vol['total'])} sinistros), mas a hora mais grave é <strong>{int(h_risco['hora_int']):02d}h</strong>, "
            f"com {fmt_dec(h_risco['taxa'], 2)}% de sinistros graves ou fatais. "
            f"Volume e severidade não coincidem, então ações de fiscalização devem olhar os dois mapas.",
            alerta=int(h_vol["hora_int"]) != int(h_risco["hora_int"]),
        )

# ------------------------------------------------------------------------------
# ABA 3 — VIAS CRÍTICAS & MAPA
# ------------------------------------------------------------------------------
with tab3:
    with st.container(border=True):
        criterio = st.radio(
            "Critério de ranqueamento (Top 15 vias):",
            options=["Volume Absoluto (Graves/Fatais)", "Taxa de Gravidade (%)"],
            horizontal=True,
        )

    col_ord = "graves_fatais" if "Volume" in criterio else "pct_grave_fatal"
    df_vias_f = (
        df_vias[df_vias["total_acidentes"] >= min_acidentes_via]
        .sort_values(col_ord, ascending=False)
        .head(15)
    )

    if df_vias_f.empty:
        st.info("Nenhuma via atende ao mínimo de sinistros selecionado. Reduza o filtro na barra lateral.")
    else:
        col_esq, col_dir = st.columns([1.15, 1])

        with col_esq:
            with st.container(border=True):
                fig_vias = px.bar(
                    df_vias_f.sort_values(col_ord, ascending=True),
                    x=col_ord,
                    y="via",
                    orientation="h",
                    color="pct_grave_fatal",
                    text=col_ord,
                    color_continuous_scale="Reds",
                    hover_data=["total_acidentes", "graves_fatais", "total_mortes"],
                    labels={
                        "via": "",
                        "graves_fatais": "Sinistros Graves/Fatais",
                        "pct_grave_fatal": "% Graves/Fatais",
                        "total_acidentes": "Total",
                        "total_mortes": "Óbitos",
                    },
                )
                fig_vias.update_traces(
                    texttemplate="%{text:.1f}%" if col_ord == "pct_grave_fatal" else "%{text:,.0f}",
                    textposition="outside",
                    cliponaxis=False,
                )
                style_plotly(fig_vias, height=470, title=f"Top 15 Vias — {criterio}")
                fig_vias.update_layout(coloraxis_showscale=False)
                fig_vias.update_xaxes(range=[0, float(df_vias_f[col_ord].max()) * 1.18], showticklabels=False)
                fig_vias.update_yaxes(automargin=True)
                show_chart(fig_vias)

        with col_dir:
            with st.container(border=True):
                df_mapa = df_vias_f.dropna(subset=["lat_media", "lon_media"])
                if not df_mapa.empty:
                    map_kwargs = dict(
                        data_frame=df_mapa,
                        lat="lat_media",
                        lon="lon_media",
                        size="graves_fatais",
                        color="pct_grave_fatal",
                        hover_name="via",
                        hover_data={
                            "total_acidentes": True,
                            "graves_fatais": True,
                            "total_mortes": True,
                            "lat_media": False,
                            "lon_media": False,
                        },
                        color_continuous_scale="Reds",
                        size_max=26,
                        zoom=10.8,
                        center=dict(lat=float(df_mapa["lat_media"].mean()), lon=float(df_mapa["lon_media"].mean())),
                    )
                    if hasattr(px, "scatter_map"):
                        fig_map = px.scatter_map(**map_kwargs, map_style="carto-positron")
                    else:
                        fig_map = px.scatter_mapbox(**map_kwargs, mapbox_style="carto-positron")

                    style_plotly(fig_map, height=470, title="Distribuição Espacial das Vias Críticas")
                    fig_map.update_layout(
                        margin=dict(l=0, r=0, t=42, b=0),
                        coloraxis_colorbar=dict(thickness=10, len=0.6, ticksuffix="%", title=""),
                    )
                    show_chart(fig_map)
                    st.markdown(
                        '<div class="chart-note">Tamanho da bolha = sinistros graves/fatais. '
                        "Cor = taxa de gravidade (%).</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.info("Sem coordenadas válidas para o filtro selecionado.")

        top_via = df_vias_f.iloc[0]
        insight(
            f"<strong>{top_via['via']}</strong> lidera o ranking por "
            f"{'volume de sinistros graves/fatais' if col_ord == 'graves_fatais' else 'taxa de gravidade'}: "
            f"{fmt_int(top_via['graves_fatais'])} graves/fatais em {fmt_int(top_via['total_acidentes'])} sinistros "
            f"({fmt_dec(top_via['pct_grave_fatal'], 1)}%) e {fmt_int(top_via['total_mortes'])} óbitos."
        )

        with st.container(border=True):
            st.markdown("**Detalhamento das Vias Selecionadas**")
            df_tabela = df_vias_f[
                ["via", "total_acidentes", "graves_fatais", "pct_grave_fatal", "total_mortes"]
            ].rename(
                columns={
                    "via": "Logradouro",
                    "total_acidentes": "Total Sinistros",
                    "graves_fatais": "Graves/Fatais",
                    "pct_grave_fatal": "Taxa Gravidade (%)",
                    "total_mortes": "Óbitos",
                }
            )
            show_df(
                df_tabela,
                column_config={
                    "Taxa Gravidade (%)": st.column_config.ProgressColumn(
                        "Taxa Gravidade (%)",
                        format="%.1f%%",
                        min_value=0,
                        max_value=float(df_tabela["Taxa Gravidade (%)"].max()),
                    ),
                    "Total Sinistros": st.column_config.NumberColumn(format="%d"),
                    "Graves/Fatais": st.column_config.NumberColumn(format="%d"),
                    "Óbitos": st.column_config.NumberColumn(format="%d"),
                },
            )
            st.download_button(
                "Baixar tabela (CSV)",
                data=df_tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                file_name="vias_criticas.csv",
                mime="text/csv",
            )

# ------------------------------------------------------------------------------
# ABA 4 — PERFIL DAS VÍTIMAS
# ------------------------------------------------------------------------------
with tab4:
    with st.container(border=True):
        papeis_validos = sorted(df_vit["papel_vitima"].dropna().unique())
        papeis_sel = st.multiselect(
            "Filtrar por papel da vítima no trânsito:",
            options=papeis_validos,
            default=[p for p in papeis_validos if p != "Não informado"],
        )

    df_vit_f = df_vit[
        (df_vit["papel_vitima"].isin(papeis_sel))
        & (df_vit["sexo"].isin(["Masculino", "Feminino"]))
    ].copy()

    if df_vit_f.empty:
        st.info("Selecione ao menos um papel de vítima para visualizar os gráficos.")
    else:
        ordem_faixas = ["0 A 10", "11 A 17", "18 A 25", "26 A 35", "36 A 45", "46 A 59", "60 +"]
        df_demo = (
            df_vit_f.groupby(["faixa_etaria", "sexo"], as_index=False)
            .agg(
                total_vitimas=("total_vitimas", "sum"),
                em_acidente_grave_fatal=("em_acidente_grave_fatal", "sum"),
            )
        )
        df_demo["pct_grave_fatal"] = (
            100.0 * df_demo["em_acidente_grave_fatal"] / df_demo["total_vitimas"].where(df_demo["total_vitimas"] > 0)
        ).round(2)

        palette = {"Masculino": COLORS["male"], "Feminino": COLORS["female"]}
        col_v1, col_v2 = st.columns(2)

        with col_v1:
            with st.container(border=True):
                fig_vol_vit = px.bar(
                    df_demo,
                    x="faixa_etaria",
                    y="total_vitimas",
                    color="sexo",
                    barmode="group",
                    category_orders={"faixa_etaria": ordem_faixas},
                    color_discrete_map=palette,
                    labels={"faixa_etaria": "Faixa Etária", "total_vitimas": "Vítimas", "sexo": "Sexo"},
                )
                fig_vol_vit.update_traces(hovertemplate="%{x}<br>%{y:,.0f} vítimas<extra>%{fullData.name}</extra>")
                style_plotly(fig_vol_vit, height=400, title="Volume de Vítimas por Faixa Etária e Sexo")
                fig_vol_vit.update_layout(
                    bargap=0.2,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=""),
                )
                show_chart(fig_vol_vit)

        with col_v2:
            with st.container(border=True):
                fig_grav_vit = px.bar(
                    df_demo,
                    x="faixa_etaria",
                    y="pct_grave_fatal",
                    color="sexo",
                    barmode="group",
                    category_orders={"faixa_etaria": ordem_faixas},
                    color_discrete_map=palette,
                    labels={"faixa_etaria": "Faixa Etária", "pct_grave_fatal": "% Graves/Fatais", "sexo": "Sexo"},
                )
                fig_grav_vit.update_traces(hovertemplate="%{x}<br>%{y:.2f}% graves ou fatais<extra>%{fullData.name}</extra>")
                style_plotly(fig_grav_vit, height=400, title="Curva em U — % em Acidentes Graves ou Fatais")
                fig_grav_vit.update_layout(
                    bargap=0.2,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=""),
                )
                fig_grav_vit.update_yaxes(ticksuffix="%", rangemode="tozero")
                show_chart(fig_grav_vit)

        # Insight dinâmico por faixa etária
        df_faixa = (
            df_demo.groupby("faixa_etaria", as_index=False)
            .agg(v=("total_vitimas", "sum"), g=("em_acidente_grave_fatal", "sum"))
        )
        df_faixa["taxa"] = 100.0 * df_faixa["g"] / df_faixa["v"].where(df_faixa["v"] > 0)
        df_faixa = df_faixa.dropna(subset=["taxa"])
        if not df_faixa.empty:
            f_vol = df_faixa.loc[df_faixa["v"].idxmax()]
            f_grav = df_faixa.loc[df_faixa["taxa"].idxmax()]
            insight(
                f"<strong>Leitura rápida:</strong> a faixa com mais vítimas é <strong>{f_vol['faixa_etaria']}</strong> "
                f"({fmt_int(f_vol['v'])}), e a de maior gravidade é <strong>{f_grav['faixa_etaria']}</strong>, "
                f"com {fmt_dec(f_grav['taxa'], 2)}% das vítimas em sinistros graves ou fatais."
            )

        with st.container(border=True):
            df_papel = (
                df_vit_f.groupby("papel_vitima", as_index=False)
                .agg(
                    total_vitimas=("total_vitimas", "sum"),
                    em_acidente_grave_fatal=("em_acidente_grave_fatal", "sum"),
                    em_acidente_fatal=("em_acidente_fatal", "sum"),
                )
            )
            denom = df_papel["total_vitimas"].where(df_papel["total_vitimas"] > 0)
            df_papel["pct_grave_fatal"] = (100.0 * df_papel["em_acidente_grave_fatal"] / denom).round(2)
            df_papel["pct_fatal"] = (100.0 * df_papel["em_acidente_fatal"] / denom).round(2)

            st.markdown("**Resumo Consolidado por Papel da Vítima**")
            df_papel_tab = df_papel.sort_values("total_vitimas", ascending=False).rename(
                columns={
                    "papel_vitima": "Papel",
                    "total_vitimas": "Total Vítimas",
                    "em_acidente_grave_fatal": "Em Grave/Fatal",
                    "em_acidente_fatal": "Em Fatal",
                    "pct_grave_fatal": "% Grave/Fatal",
                    "pct_fatal": "% Fatal",
                }
            )
            show_df(
                df_papel_tab,
                column_config={
                    "% Grave/Fatal": st.column_config.ProgressColumn(
                        "% Grave/Fatal",
                        format="%.1f%%",
                        min_value=0,
                        max_value=float(df_papel_tab["% Grave/Fatal"].max() or 1),
                    ),
                    "% Fatal": st.column_config.ProgressColumn(
                        "% Fatal",
                        format="%.2f%%",
                        min_value=0,
                        max_value=float(df_papel_tab["% Fatal"].max() or 1),
                    ),
                    "Total Vítimas": st.column_config.NumberColumn(format="%d"),
                    "Em Grave/Fatal": st.column_config.NumberColumn(format="%d"),
                    "Em Fatal": st.column_config.NumberColumn(format="%d"),
                },
            )
            st.download_button(
                "Baixar resumo (CSV)",
                data=df_papel_tab.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                file_name="perfil_vitimas.csv",
                mime="text/csv",
            )
