import os

import numpy as np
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
    page_title="EPTC | Painel de Gestão de Segurança Viária",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==============================================================================
# DESIGN TOKENS
# ==============================================================================
COLORS = {
    "ink": "#0F172A",
    "text": "#334155",
    "muted": "#64748B",
    "faint": "#94A3B8",
    "border": "#E2E8F0",
    "bg": "#F6F8FB",
    "surface": "#FFFFFF",
    "primary": "#2563EB",
    "primary_soft": "#BFDBFE",
    "danger": "#E11D48",
    "danger_dark": "#BE123C",
    "danger_soft": "#FECDD3",
    "amber": "#D97706",
    "good": "#059669",
    "male": "#1E293B",
    "female": "#EA580C",
}
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
PLOTLY_CONFIG = {"displayModeBar": False}

SCALE_BLUE = ["#F8FAFC", "#BFDBFE", "#3B82F6", "#1E3A8A"]
SCALE_RED = ["#FFF5F6", "#FECDD3", "#F43F5E", "#881337"]

MESES_MAPA = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr",
    5: "Mai", 6: "Jun", 7: "Jul", 8: "Ago",
    9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

# ==============================================================================
# ESTILO
# ==============================================================================
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --ink: #0F172A;
            --text: #334155;
            --muted: #64748B;
            --faint: #94A3B8;
            --border: #E2E8F0;
            --bg: #F6F8FB;
            --surface: #FFFFFF;
            --primary: #2563EB;
            --danger: #E11D48;
            --amber: #F59E0B;
            --good: #059669;
            --radius: 12px;
            --shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 1px 2px rgba(15, 23, 42, 0.03);
        }

        html, body, .stApp, [class*="st-"], button, input, textarea, p, li, span, div {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        span[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded {
            font-family: 'Material Symbols Rounded', 'Material Icons' !important;
        }

        .stApp { background-color: var(--bg); }
        header[data-testid="stHeader"] { background: transparent; }

        /* Respiro adequado no topo para nunca cortar a capa */
        .block-container {
            padding-top: 3.4rem;
            padding-bottom: 3rem;
            max-width: 1460px;
        }

        /* ---------- Sidebar ---------- */
        section[data-testid="stSidebar"] {
            background-color: var(--surface);
            border-right: 1px solid var(--border);
        }
        .side-brand {
            padding-bottom: 0.85rem;
            margin-bottom: 0.9rem;
            border-bottom: 1px solid var(--border);
        }
        .side-eyebrow {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--primary);
            margin-bottom: 0.2rem;
        }
        .side-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: var(--ink);
            letter-spacing: -0.02em;
            margin: 0;
        }
        .side-section-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.4rem;
            margin: 0.35rem 0 0.55rem 0;
        }
        .side-section-title {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--muted);
        }
        .side-scope-tag {
            font-size: 0.66rem;
            font-weight: 600;
            color: #1D4ED8;
            background: #DBEAFE;
            padding: 0.1rem 0.48rem;
            border-radius: 999px;
            white-space: nowrap;
        }
        .side-helper {
            font-size: 0.74rem;
            color: var(--muted);
            line-height: 1.45;
            margin-top: -0.25rem;
            margin-bottom: 0.6rem;
        }
        .side-box {
            background: #F8FAFC;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 0.75rem 0.85rem;
            margin-top: 0.6rem;
        }
        .side-note {
            font-size: 0.76rem;
            color: var(--muted);
            line-height: 1.55;
        }
        .side-note strong {
            color: var(--ink);
            font-weight: 600;
        }
        .author-card {
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px solid var(--border);
            border-top: 3px solid var(--primary);
            border-radius: 10px;
            padding: 0.8rem 0.9rem;
            margin-top: 0.75rem;
        }
        .author-eyebrow {
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.07em;
            text-transform: uppercase;
            color: var(--muted);
            margin-bottom: 0.25rem;
        }
        .author-name {
            font-size: 0.92rem;
            font-weight: 700;
            color: var(--ink);
            margin-bottom: 0.45rem;
        }
        .author-link {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            font-size: 0.76rem;
            font-weight: 600;
            color: #1D4ED8 !important;
            background: #EFF6FF;
            border: 1px solid #BFDBFE;
            padding: 0.3rem 0.65rem;
            border-radius: 8px;
            text-decoration: none !important;
            transition: background 0.15s ease;
        }
        .author-link:hover {
            background: #DBEAFE;
        }

        /* ---------- Capa Executiva ---------- */
        .pbi-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            padding: 1.35rem 1.85rem;
            border-radius: 14px;
            color: #FFFFFF;
            margin-top: 0.15rem;
            margin-bottom: 0.85rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 1.25rem;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12);
        }
        .pbi-header h1 {
            margin: 0;
            padding: 0;
            font-size: 1.6rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: #FFFFFF;
            line-height: 1.25;
        }
        .pbi-header p {
            margin: 0.35rem 0 0 0;
            font-size: 0.88rem;
            color: #CBD5E1;
            line-height: 1.4;
        }
        .pbi-badge {
            background: rgba(37, 99, 235, 0.22);
            border: 1px solid rgba(96, 165, 250, 0.48);
            color: #DBEAFE;
            padding: 0.45rem 0.95rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            white-space: nowrap;
            flex-shrink: 0;
        }

        /* ---------- Filtros Ativos (Chips) ---------- */
        .chips {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-bottom: 1.15rem;
            align-items: center;
        }
        .chips-label {
            font-size: 0.76rem;
            color: var(--muted);
            font-weight: 600;
            margin-right: 0.2rem;
        }
        .chip {
            background: var(--surface);
            border: 1px solid #CBD5E1;
            color: var(--text);
            padding: 0.2rem 0.72rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        .chip.on {
            background: #FEF3C7;
            border-color: #FCD34D;
            color: #92400E;
        }

        /* ---------- Faixa de Escopo por Aba ---------- */
        .scope-bar {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.55rem;
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 0.55rem 0.95rem;
            margin-bottom: 0.9rem;
            box-shadow: var(--shadow);
        }
        .scope-badge {
            font-size: 0.72rem;
            font-weight: 700;
            padding: 0.16rem 0.6rem;
            border-radius: 999px;
            white-space: nowrap;
        }
        .scope-badge.dynamic {
            background: #DBEAFE;
            color: #1D4ED8;
        }
        .scope-badge.fixed {
            background: #F1F5F9;
            color: #334155;
        }
        .scope-badge.warn {
            background: #FEF3C7;
            color: #92400E;
        }
        .scope-text {
            font-size: 0.8rem;
            color: var(--muted);
            line-height: 1.4;
        }

        /* ---------- Faixa de Contexto / Guia Rápido ---------- */
        .context-bar {
            background: var(--surface);
            border: 1px solid var(--border);
            border-left: 3.5px solid var(--primary);
            border-radius: 10px;
            padding: 0.75rem 1.1rem;
            margin-bottom: 1rem;
            box-shadow: var(--shadow);
        }
        .context-bar-text {
            font-size: 0.83rem;
            color: var(--text);
            line-height: 1.5;
        }

        /* ---------- Expanders Padronizados ---------- */
        div[data-testid="stExpander"] {
            background-color: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            box-shadow: var(--shadow);
            margin-bottom: 0.65rem;
            overflow: hidden;
        }
        div[data-testid="stExpander"] details summary {
            padding: 0.85rem 1.1rem;
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--ink);
            background-color: var(--surface);
        }
        div[data-testid="stExpander"] details summary p {
            font-size: 0.9rem;
            font-weight: 600;
            color: var(--ink);
        }

        /* ---------- Seção Metodológica Padronizada ---------- */
        .meth-wrap {
            padding: 0.45rem 0.55rem 0.95rem 0.55rem;
        }
        .meth-lead {
            font-size: 0.83rem;
            color: var(--text);
            line-height: 1.55;
            margin-bottom: 0.95rem;
        }
        .meth-subtitle {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--muted);
            margin: 1rem 0 0.55rem 0;
            padding-bottom: 0.35rem;
            border-bottom: 1px solid var(--border);
        }
        .meth-subtitle.first {
            margin-top: 0.1rem;
        }
        .meth-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
            margin-bottom: 0.85rem;
        }
        .meth-card {
            background: #F8FAFC;
            border: 1px solid var(--border);
            border-left: 3px solid var(--primary);
            border-radius: 10px;
            padding: 0.82rem 0.95rem;
            display: flex;
            flex-direction: column;
            gap: 0.35rem;
            box-sizing: border-box;
        }
        .meth-card.accent-slate { border-left-color: var(--ink); }
        .meth-card.accent-danger { border-left-color: var(--danger); }
        .meth-card.accent-amber { border-left-color: var(--amber); }
        .meth-card.accent-good { border-left-color: var(--good); }

        .meth-card-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
        }
        .meth-card-title {
            font-size: 0.84rem;
            font-weight: 700;
            color: var(--ink);
            line-height: 1.3;
        }
        .meth-tag {
            font-size: 0.67rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #1D4ED8;
            background: #DBEAFE;
            padding: 0.13rem 0.52rem;
            border-radius: 999px;
            white-space: nowrap;
            flex-shrink: 0;
        }
        .meth-tag.slate { color: #334155; background: #E2E8F0; }
        .meth-tag.red   { color: #BE123C; background: #FFE4E6; }
        .meth-tag.amber { color: #B45309; background: #FEF3C7; }
        .meth-tag.green { color: #047857; background: #D1FAE5; }

        .meth-card-desc {
            font-size: 0.8rem;
            color: var(--text);
            line-height: 1.52;
        }
        .meth-pill {
            display: inline-block;
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--ink);
            background: #E2E8F0;
            padding: 0.03rem 0.4rem;
            border-radius: 6px;
        }
        .meth-note {
            background: #F1F5F9;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 0.68rem 0.9rem;
            font-size: 0.79rem;
            color: var(--text);
            line-height: 1.5;
            margin-bottom: 0.85rem;
        }
        .meth-strip {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 0.85rem;
            margin: 0.65rem 0 0.25rem 0;
        }
        .meth-stat {
            background: #F8FAFC;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 0.85rem 1rem;
        }
        .meth-stat-label {
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--muted);
            margin-bottom: 0.22rem;
        }
        .meth-stat-value {
            font-size: 0.92rem;
            font-weight: 700;
            color: var(--ink);
            font-variant-numeric: tabular-nums;
        }
        .meth-stat-sub {
            font-size: 0.72rem;
            color: var(--muted);
            margin-top: 0.12rem;
        }

        /* ---------- Cartões KPI (Listra Superior + Sparkline + Pílula + Delta) ---------- */
        .kpi {
            background: var(--surface);
            border: 1px solid var(--border);
            border-top: 3.5px solid var(--primary);
            border-radius: var(--radius);
            padding: 1rem 1.2rem 1rem 1.2rem;
            box-shadow: var(--shadow);
            min-height: 132px;
            margin-bottom: 1rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-sizing: border-box;
        }
        .kpi.with-delta { min-height: 158px; }
        .kpi.stacked { min-height: 150px; }
        .kpi.accent-primary { border-top-color: var(--primary); }
        .kpi.accent-danger  { border-top-color: var(--danger); }
        .kpi.accent-amber   { border-top-color: var(--amber); }
        .kpi.accent-slate   { border-top-color: var(--ink); }
        .kpi.accent-good    { border-top-color: var(--good); }

        .kpi-head {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.65rem;
        }
        .kpi-main {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
            min-width: 0;
        }
        .kpi-title {
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--muted);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .kpi-number {
            font-size: 1.9rem;
            font-weight: 700;
            color: var(--ink);
            letter-spacing: -0.03em;
            line-height: 1.12;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }
        .kpi-number.text {
            font-size: 1.2rem;
            letter-spacing: -0.02em;
            line-height: 1.25;
            white-space: normal;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
        }
        .kpi-spark-wrap {
            flex-shrink: 0;
            padding-top: 2px;
        }

        .kpi-footer {
            display: flex;
            flex-direction: column;
            gap: 0.38rem;
            margin-top: 0.65rem;
        }
        .kpi-row {
            display: flex;
            align-items: center;
            gap: 0.42rem;
            font-size: 0.79rem;
            color: #475569;
            line-height: 1.25;
            min-height: 22px;
            flex-wrap: nowrap;
            overflow: hidden;
        }
        .kpi-meta-txt {
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .kpi-pill {
            display: inline-flex;
            align-items: center;
            padding: 0.14rem 0.56rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.73rem;
            white-space: nowrap;
            flex-shrink: 0;
        }
        .pill-red   { background: #FFE4E6; color: #BE123C; }
        .pill-blue  { background: #DBEAFE; color: #1D4ED8; }
        .pill-amber { background: #FEF3C7; color: #B45309; }
        .pill-green { background: #D1FAE5; color: #047857; }
        .pill-gray  { background: #F1F5F9; color: #475569; }

        /* ---------- Cards de Gráfico (Listra Sutil na Borda Superior) ---------- */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: var(--surface);
            border: 1px solid var(--border) !important;
            border-top: 3px solid #CBD5E1 !important;
            border-radius: var(--radius) !important;
            box-shadow: var(--shadow);
            padding: 1rem 1.2rem 0.75rem 1.2rem;
        }
        .card-head {
            min-height: 44px;
            margin-bottom: 0.35rem;
        }
        .card-title {
            font-size: 0.96rem;
            font-weight: 600;
            color: var(--ink);
            letter-spacing: -0.015em;
            margin: 0;
            line-height: 1.3;
        }
        .card-sub {
            font-size: 0.78rem;
            color: var(--muted);
            margin-top: 0.18rem;
            line-height: 1.35;
        }

        /* ---------- Abas ---------- */
        .stTabs [data-baseweb="tab-list"] {
            gap: 1.75rem;
            background-color: transparent;
            border-bottom: 1px solid var(--border);
            margin-bottom: 1.25rem;
        }
        .stTabs [data-baseweb="tab"] {
            background-color: transparent !important;
            border: none !important;
            padding: 0.65rem 0.1rem;
            font-weight: 500;
            font-size: 0.92rem;
            color: var(--muted);
        }
        .stTabs [aria-selected="true"] {
            color: var(--ink) !important;
            font-weight: 600 !important;
        }
        .stTabs [data-baseweb="tab-highlight"] {
            background-color: var(--primary) !important;
            height: 2.5px !important;
        }
        .stTabs [data-baseweb="tab-border"] { display: none; }

        /* ---------- Callouts ---------- */
        .callout {
            background: var(--surface);
            border: 1px solid var(--border);
            border-left: 3.5px solid var(--ink);
            border-radius: 10px;
            padding: 0.9rem 1.15rem;
            font-size: 0.86rem;
            color: var(--text);
            margin: 0.85rem 0 1rem 0;
            line-height: 1.6;
            box-shadow: var(--shadow);
        }
        .callout.alert {
            border-left-color: var(--danger);
            background: #FFF5F6;
            border-color: #FECDD3;
        }

        /* ---------- Escada de Severidade (EDA Visão Geral) ---------- */
        .sev-wrap {
            padding: 0.05rem 0 0.65rem 0;
        }
        .sev-track {
            display: flex;
            width: 100%;
            height: 12px;
            border-radius: 999px;
            overflow: hidden;
            gap: 2px;
            background: #F1F5F9;
            margin: 0.35rem 0 0.95rem 0;
        }
        .sev-seg {
            height: 100%;
            min-width: 0;
            transition: flex-grow 0.25s ease;
        }
        .sev-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
        }
        .sev-item {
            background: #F8FAFC;
            border: 1px solid var(--border);
            border-left: 3px solid #CBD5E1;
            border-radius: 10px;
            padding: 0.72rem 0.9rem;
            box-sizing: border-box;
        }
        .sev-item.sev-leves { border-left-color: #3B82F6; }
        .sev-item.sev-graves { border-left-color: #F59E0B; }
        .sev-item.sev-fatais { border-left-color: #E11D48; }
        .sev-head {
            display: flex;
            align-items: center;
            gap: 0.42rem;
            font-size: 0.73rem;
            font-weight: 600;
            color: var(--muted);
            margin-bottom: 0.32rem;
        }
        .sev-dot {
            width: 8px;
            height: 8px;
            border-radius: 999px;
            flex-shrink: 0;
        }
        .sev-val-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.45rem;
        }
        .sev-pct {
            font-size: 1.12rem;
            font-weight: 700;
            color: var(--ink);
            letter-spacing: -0.02em;
            line-height: 1.2;
        }
        .sev-abs {
            font-size: 0.74rem;
            font-weight: 600;
            color: var(--text);
            background: #FFFFFF;
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 0.1rem 0.52rem;
            white-space: nowrap;
        }
        .sev-sub {
            font-size: 0.71rem;
            color: var(--muted);
            margin-top: 0.24rem;
            line-height: 1.35;
        }
        .eda-section-head {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin: 1.05rem 0 0.55rem 0;
        }
        .eda-section-title {
            font-size: 1.02rem;
            font-weight: 700;
            color: var(--ink);
            letter-spacing: -0.02em;
        }
        .eda-section-sub {
            font-size: 0.78rem;
            color: var(--muted);
        }

        @media (max-width: 900px) {
            .pbi-header { flex-direction: column; align-items: flex-start; padding: 1.2rem 1.25rem; }
            .pbi-header h1 { font-size: 1.35rem; }
            .card-sub { white-space: normal; }
            .meth-grid { grid-template-columns: 1fr; }
            .sev-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# HELPERS DE FORMATAÇÃO E DADOS
# ==============================================================================
def fmt_int(n) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def fmt_dec(x, casas: int = 1) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_dt_br(val, fmt: str = "%d/%m/%Y %H:%M") -> str:
    """Converte timestamp UTC (ou naive UTC do Postgres) para horário de Brasília."""
    ts = pd.to_datetime(val, errors="coerce")
    if pd.isna(ts):
        return "-"
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    try:
        ts = ts.tz_convert("America/Sao_Paulo")
    except Exception:
        pass
    return ts.strftime(fmt)


def safe_div(a, b, default=0.0):
    return a / b if b else default


def join_pt(itens) -> str:
    itens = list(itens)
    if len(itens) <= 1:
        return "".join(itens)
    return ", ".join(itens[:-1]) + " e " + itens[-1]


def fmt_via(nome: str) -> str:
    """Converte logradouros em CAIXA ALTA para leitura limpa."""
    if not isinstance(nome, str) or not nome.strip():
        return ""
    prefixos = {
        "AV": "Av.", "R": "R.", "ESTR": "Estr.", "TRAV": "Trav.",
        "BC": "Bc.", "PCA": "Pça.", "LG": "Lg.", "AL": "Al.",
        "VDT": "Vdt.", "PROF": "Prof.", "TEN": "Ten.", "DR": "Dr.",
        "GEN": "Gen.", "CEL": "Cel.", "ENG": "Eng.", "PRES": "Pres.",
    }
    minusculas = {"DE", "DA", "DO", "DAS", "DOS", "E"}
    palavras = nome.strip().upper().split()
    out = []
    for i, p in enumerate(palavras):
        if p in prefixos:
            out.append(prefixos[p])
        elif i > 0 and p in minusculas:
            out.append(p.lower())
        else:
            out.append(p.capitalize())
    return " ".join(out)


def calc_delta(df, col, den=None, df_base=None):
    """
    Compara o último ano do recorte com o ano anterior usando exatamente os mesmos
    meses disponíveis em ambos os anos (YTD vs. YTD), eliminando viés sazonal.
    - den=None: variação % do volume nos meses em comum.
    - den informado: variação em p.p. da taxa 100 * sum(col) / sum(den).
    """
    anos_df = [int(a) for a in sorted(df["ano"].dropna().unique())]
    if not anos_df:
        return None
    if len(anos_df) >= 2:
        a, b = anos_df[-1], anos_df[-2]
        da, db = df[df["ano"] == a], df[df["ano"] == b]
    elif df_base is not None:
        a = anos_df[0]
        b = a - 1
        da = df[df["ano"] == a]
        db = df_base[df_base["ano"] == b]
        if db.empty:
            return None
    else:
        return None

    meses_comuns = sorted(
        set(da["mes_num"].dropna().astype(int))
        & set(db["mes_num"].dropna().astype(int))
    )
    if not meses_comuns:
        return None

    da = da[da["mes_num"].isin(meses_comuns)]
    db = db[db["mes_num"].isin(meses_comuns)]

    if len(meses_comuns) == 12:
        periodo_lbl = f"vs {b} ({a})"
    elif len(meses_comuns) == 1:
        periodo_lbl = f"vs {b} ({MESES_MAPA[meses_comuns[0]]}/{str(a)[-2:]})"
    elif meses_comuns == list(range(meses_comuns[0], meses_comuns[-1] + 1)):
        periodo_lbl = f"vs {b} ({MESES_MAPA[meses_comuns[0]]}-{MESES_MAPA[meses_comuns[-1]]})"
    else:
        periodo_lbl = f"vs {b} ({len(meses_comuns)} meses)"

    if den is None:
        va, vb = da[col].sum(), db[col].sum()
        if not vb or pd.isna(vb) or pd.isna(va):
            return None
        return 100.0 * (va - vb) / vb, "%", periodo_lbl

    if not da[den].sum() or not db[den].sum():
        return None
    va = 100.0 * da[col].sum() / da[den].sum()
    vb = 100.0 * db[col].sum() / db[den].sum()
    return va - vb, "p.p.", periodo_lbl


def delta_row_html(delta, neutral: bool = False) -> str:
    """Para acidentes e mortes, subir é ruim (vermelho) e cair é bom (verde); taxas estruturais podem usar neutral=True."""
    if delta is None:
        return '<div class="kpi-row"><span class="kpi-pill pill-gray">-</span><span class="kpi-meta-txt">sem base anterior</span></div>'
    valor, unidade, periodo_lbl = delta
    if abs(valor) < 0.05:
        cls, seta = "pill-gray", "•"
    elif valor > 0:
        cls, seta = ("pill-gray" if neutral else "pill-red"), "▲"
    else:
        cls, seta = ("pill-gray" if neutral else "pill-green"), "▼"
    texto = f"{seta} {fmt_dec(abs(valor), 1)} {unidade}"
    return (
        f'<div class="kpi-row">'
        f'<span class="kpi-pill {cls}">{texto}</span>'
        f'<span class="kpi-meta-txt">{periodo_lbl}</span>'
        f"</div>"
    )


# ==============================================================================
# HELPERS DE COMPONENTES VISUAIS
# ==============================================================================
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


def _preparar_sparkline_kpi(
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


# ==============================================================================
# CONEXÃO E CARGA (CAMADA GOLD)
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
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_recycle=300,
    )


def _read_sql_safe(sql: str, engine) -> pd.DataFrame:
    """Executa consulta em conexão limpa e garante rollback em caso de falha."""
    with engine.connect() as conn:
        try:
            return pd.read_sql(sql, conn)
        except Exception:
            conn.rollback()
            raise


@st.cache_data(ttl=900)
def load_gold_data():
    engine = get_engine()

    df_kpi = _read_sql_safe("SELECT * FROM gold.kpi_mensal ORDER BY mes;", engine)
    df_hora = _read_sql_safe("SELECT * FROM gold.risco_horario ORDER BY num_dia, hora_int;", engine)
    df_vias = _read_sql_safe("SELECT * FROM gold.ranking_vias;", engine)
    df_vit = _read_sql_safe("SELECT * FROM gold.perfil_vitimas;", engine)

    if "ano" in df_hora.columns:
        df_hora["ano"] = df_hora["ano"].astype(int)
    if "ano" in df_vit.columns:
        df_vit["ano"] = df_vit["ano"].astype(int)

    if "via" in df_vias.columns:
        df_vias["via_label"] = df_vias["via"].apply(fmt_via)

    try:
        df_eb = _read_sql_safe("SELECT * FROM gold.vias_risco_eb ORDER BY ranking_conservador;", engine)
        cols_geo = [c for c in ["via", "lat_media", "lon_media", "total_mortes"] if c in df_vias.columns]
        if "via" in cols_geo:
            df_eb = df_eb.merge(df_vias[cols_geo], left_on="logradouro_1", right_on="via", how="left")
            df_eb = df_eb.drop(columns=["via"])
        if "total_mortes" not in df_eb.columns:
            df_eb["total_mortes"] = 0
        df_eb["total_mortes"] = df_eb["total_mortes"].fillna(0).astype(int)

        df_eb["via_label"] = df_eb["logradouro_1"].apply(fmt_via)
        df_eb["risco_estimado_pct"] = df_eb["taxa_eb"] * 100.0
        df_eb["taxa_bruta_pct"] = df_eb["taxa_bruta"] * 100.0
        df_eb["piso_risco_pct"] = df_eb["ic_inf"] * 100.0
        df_eb["teto_risco_pct"] = df_eb["ic_sup"] * 100.0
        df_eb["media_cidade_pct"] = df_eb["media_prior"] * 100.0
        df_eb["fator_media"] = df_eb["taxa_eb"] / df_eb["media_prior"]
        df_eb["prioridade"] = df_eb["status_risco"].map(
            {
                "Crítico Confirmado": "Prioridade Alta",
                "Dentro da Média / Em Observação": "Monitoramento",
                "Abaixo da Média": "Baixa Severidade",
            }
        ).fillna("Monitoramento")
        df_eb["evidencia"] = np.select(
            [df_eb["peso_dados"] >= 0.75, df_eb["peso_dados"] >= 0.40],
            ["Alta", "Média"],
            default="Inicial",
        )
    except Exception:
        df_eb = pd.DataFrame()

    try:
        df_logit = _read_sql_safe("SELECT * FROM gold.fatores_risco_logit;", engine)
        if not df_logit.empty and "fator" in df_logit.columns:
            df_logit["fator"] = (
                df_logit["fator"]
                .astype(str)
                .str.replace("–", "-", regex=False)
                .str.replace("—", "-", regex=False)
            )
    except Exception:
        df_logit = pd.DataFrame()

    try:
        df_logit_hist = _read_sql_safe(
            "SELECT * FROM gold.historico_metricas_logit ORDER BY executado_em;",
            engine,
        )
        if not df_logit_hist.empty and "executado_em" in df_logit_hist.columns:
            df_logit_hist["executado_em"] = pd.to_datetime(df_logit_hist["executado_em"])
    except Exception:
        df_logit_hist = pd.DataFrame()

    try:
        df_logit_cov = _read_sql_safe(
            "SELECT termo_i, termo_j, cov FROM gold.fatores_risco_logit_cov;",
            engine,
        )
    except Exception:
        df_logit_cov = pd.DataFrame()

    try:
        df_eda = _read_sql_safe("SELECT * FROM gold.eda_dimensoes;", engine)
        if not df_eda.empty:
            df_eda["ano"] = df_eda["ano"].astype(int)
            df_eda["mes_num"] = df_eda["mes_num"].astype(int)
    except Exception:
        df_eda = pd.DataFrame()

    try:
        df_eda_clima = _read_sql_safe("SELECT * FROM gold.eda_clima;", engine)
        if not df_eda_clima.empty:
            df_eda_clima["ano"] = df_eda_clima["ano"].astype(int)
            df_eda_clima["mes_num"] = df_eda_clima["mes_num"].astype(int)
            df_eda_clima["ordem_clima"] = df_eda_clima["ordem_clima"].astype(int)
    except Exception:
        df_eda_clima = pd.DataFrame()

    df_kpi["mes"] = pd.to_datetime(df_kpi["mes"])
    df_kpi["ano"] = df_kpi["mes"].dt.year.astype(int)
    df_kpi["mes_num"] = df_kpi["mes"].dt.month.astype(int)
    return (
        df_kpi,
        df_hora,
        df_vias,
        df_vit,
        df_eb,
        df_logit,
        df_logit_hist,
        df_logit_cov,
        df_eda,
        df_eda_clima,
    )


(
    df_kpi,
    df_hora,
    df_vias,
    df_vit,
    df_eb,
    df_logit,
    df_logit_hist,
    df_logit_cov,
    df_eda,
    df_eda_clima,
) = load_gold_data()

# ==============================================================================
# BARRA LATERAL (FILTROS, CONTEXTO E AUTORIA)
# ==============================================================================
anos = [int(a) for a in sorted(df_kpi["ano"].dropna().unique())]
default_anos = (anos[0], anos[-1]) if len(anos) > 1 else anos[0]


def _restaurar_filtros():
    if len(anos) > 1:
        st.session_state["filtro_anos_v2"] = default_anos
    st.session_state["filtro_meses_v2"] = []
    st.session_state["filtro_consolidacao_v2"] = True


with st.sidebar:
    st.markdown(
        '<div class="side-brand">'
        '  <div class="side-eyebrow">EPTC Porto Alegre</div>'
        '  <div class="side-title">Segmentação de Dados</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="side-section-head">'
        '  <span class="side-section-title">Recorte de Período</span>'
        '  <span class="side-scope-tag">3 abas</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    if len(anos) > 1:
        ano_ini, ano_fim = st.select_slider(
            "Intervalo de anos",
            options=anos,
            value=default_anos,
            key="filtro_anos_v2",
        )
        ano_ini, ano_fim = int(ano_ini), int(ano_fim)
    else:
        ano_ini = ano_fim = int(anos[0])

    st.markdown(
        '<div class="side-section-head" style="margin-top:0.75rem;">'
        '  <span class="side-section-title">Sazonalidade e Qualidade</span>'
        '  <span class="side-scope-tag">Visão Geral</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    meses_sel = st.multiselect(
        "Filtrar meses",
        options=[int(m) for m in MESES_MAPA.keys()],
        default=[],
        format_func=lambda m: MESES_MAPA[int(m)],
        placeholder="Todos os meses",
        key="filtro_meses_v2",
        help="Compare meses específicos entre os anos selecionados na Visão Geral. Deixe vazio para ver a série completa.",
    )

    excluir_consolidacao = st.toggle(
        "Excluir últimos 60 dias",
        value=True,
        key="filtro_consolidacao_v2",
        help="Remove meses em janela de consolidação (óbitos ocorridos até 30 dias após o acidente).",
    )
    st.markdown(
        '<div class="side-helper">'
        'Evita subnotificação de óbitos registrados até 30 dias após a ocorrência.'
        '</div>',
        unsafe_allow_html=True,
    )

    filtros_alterados = (
        (len(anos) > 1 and (ano_ini, ano_fim) != default_anos)
        or bool(meses_sel)
        or not excluir_consolidacao
    )
    if filtros_alterados:
        st.button(
            "Restaurar filtros padrão",
            on_click=_restaurar_filtros,
            use_container_width=True,
        )

    ultima_att = fmt_dt_br(df_kpi["atualizado_em"].max())
    st.markdown(
        f'<div class="side-box">'
        f'  <div class="side-note">'
        f'    <strong>Fonte:</strong> Dados Abertos EPTC<br>'
        f'    <strong>Banco:</strong> Neon PostgreSQL<br>'
        f'    <strong>Atualização:</strong> {ultima_att} (BRT)<br><br>'
        f'    <strong>Anos:</strong> Visão Geral, Horários e Vítimas.<br>'
        f'    <strong>Modelos:</strong> Fatores de Risco e Corredores usam todo o histórico consolidado.'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height: 0.45rem;'></div>", unsafe_allow_html=True)
    if st.button(
        "Atualizar dados",
        use_container_width=True,
        help="Limpa o cache local e recarrega as tabelas mais recentes do Neon PostgreSQL.",
    ):
        st.cache_data.clear()
        st.rerun()

    st.markdown(
        '<div class="author-card">'
        '  <div class="author-eyebrow">Autoria do Projeto</div>'
        '  <div class="author-name">Miguel Santos</div>'
        '  <a class="author-link" href="https://www.linkedin.com/in/miguelgms31/" target="_blank" rel="noopener noreferrer">'
        '    LinkedIn - /in/miguelgms31'
        '  </a>'
        '</div>',
        unsafe_allow_html=True,
    )

# Base filtrada por qualidade e mês (permite delta YoY mesmo quando apenas 1 ano é escolhido)
df_kpi_base = df_kpi.copy()
if excluir_consolidacao:
    df_kpi_base = df_kpi_base[~df_kpi_base["is_em_consolidacao"]]
if meses_sel:
    df_kpi_base = df_kpi_base[df_kpi_base["mes_num"].isin(meses_sel)]

df_kpi_f = (
    df_kpi_base[(df_kpi_base["ano"] >= ano_ini) & (df_kpi_base["ano"] <= ano_fim)]
    .sort_values("mes")
    .copy()
)

periodo_str = f"{ano_ini}" if ano_ini == ano_fim else f"{ano_ini}-{ano_fim}"
recorte_reduzido = len(anos) > 1 and (ano_ini, ano_fim) != default_anos

# ==============================================================================
# CAPA EXECUTIVA + CHIPS DE FILTROS ATIVOS
# ==============================================================================
st.markdown(
    f"""
    <div class="pbi-header">
        <div>
            <h1>Monitoramento de Acidentes de Trânsito - Porto Alegre (RS)</h1>
            <p>Painel Executivo de Segurança Viária • Base Oficial EPTC ({periodo_str})</p>
        </div>
        <div class="pbi-badge">Atualizado em {ultima_att}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

chips = [f'<span class="chip {"on" if recorte_reduzido else ""}">Período: {periodo_str}</span>']
if meses_sel and len(meses_sel) < 12:
    meses_txt = ", ".join(MESES_MAPA[int(m)] for m in sorted(meses_sel))
    chips.append(f'<span class="chip on">Meses: {meses_txt}</span>')
else:
    chips.append('<span class="chip">Meses: Todos</span>')
chips.append(
    '<span class="chip on">Sem últimos 60 dias</span>' if excluir_consolidacao
    else '<span class="chip">Com meses em consolidação</span>'
)
st.markdown(
    f'<div class="chips"><span class="chips-label">Filtros ativos</span>{"".join(chips)}</div>',
    unsafe_allow_html=True,
)

if df_kpi_f.empty:
    st.warning("Sem dados para os filtros selecionados. Ajuste o período ou os meses na barra lateral.")
    st.stop()

# ==============================================================================
# ABAS (FUNIL EXECUTIVO: O QUÊ -> POR QUÊ -> ONDE -> QUANDO -> QUEM)
# ==============================================================================
tab_geral, tab_fatores, tab_corredores, tab_horarios, tab_vitimas = st.tabs([
    "Visão Geral",
    "Fatores de Risco",
    "Corredores Prioritários",
    "Horários de Ação",
    "Perfil das Vítimas",
])

# ------------------------------------------------------------------------------
# ABA 1 - VISÃO GERAL
# ------------------------------------------------------------------------------
with tab_geral:
    txt_meses_scope = (
        f"Meses: {', '.join(MESES_MAPA[int(m)] for m in sorted(meses_sel))}"
        if (meses_sel and len(meses_sel) < 12)
        else "Todos os meses"
    )
    txt_cons_scope = "sem últimos 60 dias" if excluir_consolidacao else "inclui meses em consolidação"
    scope_bar(
        f"Recorte Ativo: {periodo_str}",
        f"Atualizado dinamicamente pelos filtros na barra lateral ({txt_meses_scope} • {txt_cons_scope}).",
        kind="dynamic",
    )

    total_acid = int(df_kpi_f["total_acidentes"].sum())
    total_graves = int(df_kpi_f["graves_fatais"].sum())
    taxa_grav = 100.0 * safe_div(total_graves, total_acid)
    total_mortes = int(df_kpi_f["total_mortes"].sum())
    mortes_local = int(df_kpi_f["mortes_local"].sum())
    mortes_post = int(df_kpi_f["mortes_posteriores"].sum())
    pct_post = 100.0 * safe_div(mortes_post, total_mortes)
    media_mensal = int(df_kpi_f["total_acidentes"].mean())

    usando_filtro_mes = bool(meses_sel) and len(meses_sel) < 12
    spark_acid, tip_acid = _preparar_sparkline_kpi(df_kpi_f, "total_acidentes", usando_filtro_mes=usando_filtro_mes)
    spark_graves, tip_graves = _preparar_sparkline_kpi(df_kpi_f, "graves_fatais", usando_filtro_mes=usando_filtro_mes)
    spark_mortes, tip_mortes = _preparar_sparkline_kpi(df_kpi_f, "total_mortes", usando_filtro_mes=usando_filtro_mes)
    spark_post, tip_post = _preparar_sparkline_kpi(
        df_kpi_f, "mortes_posteriores", den="total_mortes", usando_filtro_mes=usando_filtro_mes
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_box(
            "Total de Ocorrências",
            fmt_int(total_acid),
            pill=f"~{fmt_int(media_mensal)}/mês",
            pill_class="pill-blue",
            sub="inclui danos e leves",
            accent="primary",
            delta=calc_delta(df_kpi_f, "total_acidentes", df_base=df_kpi_base),
            show_delta=True,
            spark=spark_acid,
            spark_color=COLORS["primary"],
            spark_tooltip=tip_acid,
        )
    with c2:
        kpi_box(
            "Acidentes Graves ou Fatais",
            fmt_int(total_graves),
            pill=f"{fmt_dec(taxa_grav, 2)}%",
            pill_class="pill-red",
            sub="das ocorrências",
            accent="danger",
            delta=calc_delta(df_kpi_f, "graves_fatais", df_base=df_kpi_base),
            show_delta=True,
            spark=spark_graves,
            spark_color=COLORS["danger"],
            spark_tooltip=tip_graves,
        )
    with c3:
        kpi_box(
            "Total de Óbitos",
            fmt_int(total_mortes),
            pill=f"{fmt_int(mortes_local)} no local",
            pill_class="pill-amber",
            sub=f"e {fmt_int(mortes_post)} posteriores",
            accent="slate",
            delta=calc_delta(df_kpi_f, "total_mortes", df_base=df_kpi_base),
            show_delta=True,
            spark=spark_mortes,
            spark_color=COLORS["ink"],
            spark_tooltip=tip_mortes,
        )
    with c4:
        kpi_box(
            "Mortes Posteriores (30d)",
            f"{fmt_dec(pct_post, 1)}%",
            pill=f"{fmt_int(mortes_post)} óbitos",
            pill_class="pill-red",
            sub="até 30 dias após",
            accent="amber",
            delta=calc_delta(df_kpi_f, "mortes_posteriores", den="total_mortes", df_base=df_kpi_base),
            show_delta=True,
            delta_neutral=True,
            spark=spark_post,
            spark_color=COLORS["amber"],
            spark_tooltip=tip_post,
        )

    col_main, col_side = st.columns([2.25, 1])

    with col_main:
        with bordered_card():

            if usando_filtro_mes:
                card_head(
                    "Evolução nos meses selecionados: volume e gravidade",
                    "Barras = total de acidentes (inclui leves e danos) • Linha = % com vítimas graves ou fatais",
                )
                x_vals = df_kpi_f["mes"].dt.strftime("%m/%Y")
                y_linha = df_kpi_f["pct_grave_fatal"]
                nome_linha = "Gravidade mensal (%)"
                modo_linha = "lines+markers"
            else:
                card_head(
                    "Evolução mensal: volume e gravidade",
                    "Barras = total de acidentes (inclui leves e danos) • Linha = % de graves/fatais (média móvel 3m)",
                )
                x_vals = df_kpi_f["mes"]
                y_linha = (
                    100.0
                    * df_kpi_f["graves_fatais"].rolling(3, min_periods=3).sum()
                    / df_kpi_f["total_acidentes"].rolling(3, min_periods=3).sum()
                )
                nome_linha = "Gravidade (média móvel 3m)"
                modo_linha = "lines"

            fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
            fig_trend.add_trace(
                go.Bar(
                    x=x_vals,
                    y=df_kpi_f["total_acidentes"],
                    name="Volume mensal",
                    marker_color=COLORS["primary_soft"],
                    marker_line_width=0,
                    hovertemplate="%{y:,.0f} acidentes<extra></extra>",
                ),
                secondary_y=False,
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=x_vals,
                    y=y_linha,
                    name=nome_linha,
                    mode=modo_linha,
                    line=dict(color=COLORS["danger"], width=2.8),
                    marker=dict(size=6, color=COLORS["danger"]),
                    hovertemplate="%{y:.2f}% graves/fatais<extra></extra>",
                ),
                secondary_y=True,
            )

            if (
                not usando_filtro_mes
                and "is_enchente_2024" in df_kpi_f.columns
                and df_kpi_f["is_enchente_2024"].any()
            ):
                fig_trend.add_vrect(
                    x0="2024-04-20",
                    x1="2024-06-20",
                    fillcolor="#FEF3C7",
                    opacity=0.65,
                    line_width=0,
                    annotation_text="Enchente 2024",
                    annotation_position="top left",
                    annotation_font=dict(size=11, color="#B45309"),
                )

            style_fig(fig_trend, height=360, legend_top=True)
            fig_trend.update_layout(hovermode="x unified", bargap=0.28)
            if usando_filtro_mes:
                fig_trend.update_xaxes(type="category")
            fig_trend.update_yaxes(title_text=None, secondary_y=False, rangemode="tozero")
            fig_trend.update_yaxes(
                title_text=None, secondary_y=True, ticksuffix="%", showgrid=False, rangemode="tozero"
            )
            show_chart(fig_trend)

    with col_side:
        with bordered_card():
            card_head("Momento do óbito", "No local do acidente vs. até 30 dias depois")
            if total_mortes > 0:
                fig_donut = px.pie(
                    names=["No local", "Até 30 dias após"],
                    values=[mortes_local, mortes_post],
                    hole=0.72,
                    color_discrete_sequence=[COLORS["ink"], COLORS["danger"]],
                )
                fig_donut.update_traces(
                    textposition="outside",
                    textinfo="percent",
                    textfont=dict(size=12, color=COLORS["text"]),
                    sort=False,
                    marker=dict(line=dict(color="#FFFFFF", width=2.5)),
                    hovertemplate="%{label}: %{value:,} óbitos (%{percent})<extra></extra>",
                )
                fig_donut.add_annotation(
                    text=f"<b style='font-size:26px;color:{COLORS['ink']}'>{fmt_int(total_mortes)}</b>"
                         f"<br><span style='font-size:12px;color:{COLORS['muted']}'>óbitos</span>",
                    x=0.5, y=0.5, showarrow=False,
                )
                style_fig(fig_donut, height=360, margin=dict(l=16, r=16, t=34, b=36))
                fig_donut.update_layout(
                    legend=dict(
                        orientation="h",
                        yanchor="top",
                        y=-0.04,
                        xanchor="center",
                        x=0.5,
                        font=dict(size=11, color=COLORS["muted"]),
                    ),
                )
                show_chart(fig_donut)
            else:
                st.info("Sem óbitos no recorte selecionado.")

    callout(
        f"<strong>Atenção à letalidade real:</strong> {fmt_dec(pct_post, 1)}% dos óbitos acontecem após o "
        f"atendimento inicial ({fmt_int(mortes_post)} casos em até 30 dias). Avaliar apenas boletins registrados "
        f"no local subestima severamente a mortalidade no trânsito.",
        alert=pct_post >= 30,
    )

    # ---------- Escada de Severidade (compacta e proporcional) ----------
    if {
        "danos_materiais",
        "feridos_leves_acidentes",
        "graves_nao_fatais",
        "acidentes_fatais",
    }.issubset(df_kpi_f.columns):
        n_danos = int(df_kpi_f["danos_materiais"].sum())
        n_leves = int(df_kpi_f["feridos_leves_acidentes"].sum())
        n_graves_nf = int(df_kpi_f["graves_nao_fatais"].sum())
        n_fatais_ac = int(df_kpi_f["acidentes_fatais"].sum())
    else:
        n_com_vit = int(df_kpi_f["com_vitima"].sum()) if "com_vitima" in df_kpi_f.columns else total_graves
        n_danos = max(0, total_acid - n_com_vit)
        n_leves = max(0, n_com_vit - total_graves)
        n_graves_nf = total_graves
        n_fatais_ac = 0

    pct_danos = 100.0 * safe_div(n_danos, total_acid)
    pct_leves = 100.0 * safe_div(n_leves, total_acid)
    pct_graves_nf = 100.0 * safe_div(n_graves_nf, total_acid)
    pct_fatais_ac = 100.0 * safe_div(n_fatais_ac, total_acid)

    with st.container(border=True):
        card_head(
            "Escada de severidade das ocorrências",
            f"Composição dos {fmt_int(total_acid)} sinistros no recorte • Graves + Fatais = {fmt_int(total_graves)} ({fmt_dec(taxa_grav, 2)}%)",
        )
        fatal_min_css = "min-width:8px;" if n_fatais_ac > 0 else ""
        st.markdown(
            f'<div class="sev-wrap">'
            f'  <div class="sev-track">'
            f'    <div class="sev-seg" style="flex:{pct_danos:.4f} 1 0%;background:#CBD5E1;" title="Danos materiais: {fmt_dec(pct_danos, 2)}%"></div>'
            f'    <div class="sev-seg" style="flex:{pct_leves:.4f} 1 0%;background:#60A5FA;" title="Com feridos leves: {fmt_dec(pct_leves, 2)}%"></div>'
            f'    <div class="sev-seg" style="flex:{pct_graves_nf:.4f} 1 0%;background:#F59E0B;" title="Com feridos graves: {fmt_dec(pct_graves_nf, 2)}%"></div>'
            f'    <div class="sev-seg" style="flex:{pct_fatais_ac:.4f} 1 0%;{fatal_min_css}background:#E11D48;" title="Sinistros fatais: {fmt_dec(pct_fatais_ac, 2)}%"></div>'
            f'  </div>'
            f'  <div class="sev-grid">'
            f'    <div class="sev-item">'
            f'      <div class="sev-head"><span class="sev-dot" style="background:#94A3B8;"></span>Danos materiais</div>'
            f'      <div class="sev-val-row"><span class="sev-pct">{fmt_dec(pct_danos, 1)}%</span><span class="sev-abs">{fmt_int(n_danos)}</span></div>'
            f'      <div class="sev-sub">ocorrências sem vítimas</div>'
            f'    </div>'
            f'    <div class="sev-item sev-leves">'
            f'      <div class="sev-head"><span class="sev-dot" style="background:#3B82F6;"></span>Com feridos leves</div>'
            f'      <div class="sev-val-row"><span class="sev-pct">{fmt_dec(pct_leves, 1)}%</span><span class="sev-abs">{fmt_int(n_leves)}</span></div>'
            f'      <div class="sev-sub">ocorrências sem lesão grave</div>'
            f'    </div>'
            f'    <div class="sev-item sev-graves">'
            f'      <div class="sev-head"><span class="sev-dot" style="background:#D97706;"></span>Com feridos graves</div>'
            f'      <div class="sev-val-row"><span class="sev-pct">{fmt_dec(pct_graves_nf, 1)}%</span><span class="sev-abs">{fmt_int(n_graves_nf)}</span></div>'
            f'      <div class="sev-sub">ocorrências graves sem óbito</div>'
            f'    </div>'
            f'    <div class="sev-item sev-fatais">'
            f'      <div class="sev-head"><span class="sev-dot" style="background:#E11D48;"></span>Sinistros fatais</div>'
            f'      <div class="sev-val-row"><span class="sev-pct">{fmt_dec(pct_fatais_ac, 1)}%</span><span class="sev-abs">{fmt_int(n_fatais_ac)}</span></div>'
            f'      <div class="sev-sub">resultaram em {fmt_int(total_mortes)} óbitos</div>'
            f'    </div>'
            f'  </div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # ---------- Raio-X Exploratório (EDA sob demanda - 1 lente por vez) ----------
    st.markdown(
        '<div class="eda-section-head">'
        '  <span class="eda-section-title">Raio-X Exploratório</span>'
        '  <span class="eda-section-sub">Alterne a dimensão para comparar onde está o volume vs. onde está a gravidade</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    lentes_eda = [
        "Tipo de Sinistro",
        "Modais Envolvidos",
        "Regiões",
        "Anual & Sazonalidade",
        "Clima & Precipitação",
    ]
    with st.container(border=True):
        lente_sel = st.radio(
            "Dimensão exploratória",
            options=lentes_eda,
            horizontal=True,
            label_visibility="collapsed",
            key="eda_lente_visao_geral",
        )

    df_eda_f = df_eda.copy()
    if not df_eda_f.empty:
        df_eda_f = df_eda_f[(df_eda_f["ano"] >= ano_ini) & (df_eda_f["ano"] <= ano_fim)]
        if excluir_consolidacao and "is_em_consolidacao" in df_eda_f.columns:
            df_eda_f = df_eda_f[~df_eda_f["is_em_consolidacao"]]
        if meses_sel:
            df_eda_f = df_eda_f[df_eda_f["mes_num"].isin(meses_sel)]

    st.markdown("<div style='height: 0.45rem;'></div>", unsafe_allow_html=True)

    if lente_sel in ("Tipo de Sinistro", "Modais Envolvidos", "Regiões"):
        mapa_dim = {
            "Tipo de Sinistro": "tipo_acidente",
            "Modais Envolvidos": "modal",
            "Regiões": "regiao",
        }
        dim_chave = mapa_dim[lente_sel]

        if df_eda_f.empty or dim_chave not in df_eda_f["dimensao"].values:
            st.info("Dados exploratórios ainda não disponíveis em gold.eda_dimensoes. Execute o pipeline (src/gold.py).")
        else:
            df_dim = (
                df_eda_f[df_eda_f["dimensao"] == dim_chave]
                .groupby("categoria", as_index=False)
                .agg(
                    total_acidentes=("total_acidentes", "sum"),
                    com_vitima=("com_vitima", "sum"),
                    graves_fatais=("graves_fatais", "sum"),
                    acidentes_fatais=("acidentes_fatais", "sum"),
                    total_mortes=("total_mortes", "sum"),
                )
            )
            # Para Tipo de Sinistro, exibe até as 8 categorias principais (mantendo gráfico limpo)
            if dim_chave == "tipo_acidente" and len(df_dim) > 8:
                df_dim = df_dim.sort_values("total_acidentes", ascending=False).head(8).copy()

            denom_pct = total_acid if dim_chave == "modal" else int(df_dim["total_acidentes"].sum())
            df_dim["pct_vol"] = 100.0 * df_dim["total_acidentes"] / max(denom_pct, 1)
            df_dim["pct_grave_fatal"] = 100.0 * df_dim["graves_fatais"] / df_dim["total_acidentes"].clip(lower=1)

            df_vol_ord = df_dim.sort_values("total_acidentes", ascending=True).copy()
            df_sev_ord = df_dim.sort_values("pct_grave_fatal", ascending=True).copy()

            top_vol_row = df_vol_ord.iloc[-1]
            top_sev_row = df_sev_ord.iloc[-1]

            sub_vol = (
                "% dos sinistros com presença do modal (um acidente pode envolver múltiplos modais)"
                if dim_chave == "modal"
                else "Participação no total de ocorrências do recorte selecionado"
            )
            e1, e2 = st.columns(2)
            altura_eda = max(300, len(df_dim) * 38 + 75)

            with e1:
                with bordered_card():
                    card_head(f"Volume por {lente_sel.lower()}", sub_vol)
                    fig_vol = go.Figure(
                        go.Bar(
                            x=df_vol_ord["total_acidentes"],
                            y=df_vol_ord["categoria"],
                            orientation="h",
                            marker=dict(
                                color=df_vol_ord["total_acidentes"],
                                colorscale=["#DBEAFE", "#3B82F6", "#1D4ED8"],
                                showscale=False,
                                line_width=0,
                            ),
                            text=[
                                f"{fmt_int(v)} ({fmt_dec(p, 1)}%)"
                                for v, p in zip(df_vol_ord["total_acidentes"], df_vol_ord["pct_vol"])
                            ],
                            textposition="outside",
                            textfont=dict(size=11, color=COLORS["text"]),
                            customdata=df_vol_ord[["pct_vol", "graves_fatais", "total_mortes"]].values,
                            hovertemplate=(
                                "<b>%{y}</b><br>"
                                "Ocorrências: %{x:,} (%{customdata[0]:.1f}%)<br>"
                                "Graves/fatais: %{customdata[1]:,} • Óbitos: %{customdata[2]:,}"
                                "<extra></extra>"
                            ),
                        )
                    )
                    max_v = float(df_vol_ord["total_acidentes"].max())
                    style_fig(fig_vol, height=altura_eda, margin=dict(l=4, r=18, t=12, b=16))
                    fig_vol.update_xaxes(range=[0, max_v * 1.34], showgrid=True, gridcolor="#F1F5F9")
                    fig_vol.update_yaxes(showgrid=False, automargin=True)
                    show_chart(fig_vol)

            with e2:
                with bordered_card():
                    card_head(
                        f"Taxa de gravidade por {lente_sel.lower()}",
                        f"% de ocorrências graves ou fatais • linha tracejada = média do recorte ({fmt_dec(taxa_grav, 1)}%)",
                    )
                    fig_sev = go.Figure(
                        go.Bar(
                            x=df_sev_ord["pct_grave_fatal"],
                            y=df_sev_ord["categoria"],
                            orientation="h",
                            marker=dict(
                                color=df_sev_ord["pct_grave_fatal"],
                                colorscale=SCALE_RED,
                                showscale=False,
                                line_width=0,
                            ),
                            text=[
                                f"{fmt_dec(p, 1)}% ({fmt_int(m)} ób.)"
                                for p, m in zip(df_sev_ord["pct_grave_fatal"], df_sev_ord["total_mortes"])
                            ],
                            textposition="outside",
                            textfont=dict(size=11, color=COLORS["text"]),
                            customdata=df_sev_ord[["total_acidentes", "graves_fatais", "total_mortes"]].values,
                            hovertemplate=(
                                "<b>%{y}</b><br>"
                                "Gravidade: <b>%{x:.2f}%</b><br>"
                                "Graves/fatais: %{customdata[1]:,} de %{customdata[0]:,}<br>"
                                "Óbitos: %{customdata[2]:,}"
                                "<extra></extra>"
                            ),
                        )
                    )
                    fig_sev.add_vline(
                        x=taxa_grav,
                        line_dash="dash",
                        line_color=COLORS["ink"],
                        line_width=1.2,
                    )
                    max_s = max(float(df_sev_ord["pct_grave_fatal"].max()), taxa_grav)
                    style_fig(fig_sev, height=altura_eda, margin=dict(l=4, r=20, t=12, b=16))
                    fig_sev.update_xaxes(
                        range=[0, max_s * 1.38],
                        ticksuffix="%",
                        showgrid=True,
                        gridcolor="#F1F5F9",
                    )
                    fig_sev.update_yaxes(showgrid=False, automargin=True)
                    show_chart(fig_sev)

            # Insight curto + tabela completa sob demanda (sem poluir)
            fator_vs_media = safe_div(float(top_sev_row["pct_grave_fatal"]), taxa_grav)
            st.markdown(
                f'<div class="context-bar" style="margin-top:0.5rem;">'
                f'  <div class="context-bar-text">'
                f'    <strong>Contraste volume vs. risco ({lente_sel}):</strong> '
                f'    <strong>{top_vol_row["categoria"]}</strong> lidera em volume '
                f'    ({fmt_int(top_vol_row["total_acidentes"])} ocorrências; {fmt_dec(top_vol_row["pct_vol"], 1)}%), '
                f'    enquanto <strong>{top_sev_row["categoria"]}</strong> concentra a maior taxa de gravidade '
                f'    (<strong>{fmt_dec(top_sev_row["pct_grave_fatal"], 1)}%</strong> - '
                f'    {fmt_dec(fator_vs_media, 1)}x a média do recorte, com {fmt_int(top_sev_row["total_mortes"])} óbitos).'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            with st.expander(f"Tabela resumo - {lente_sel} (números completos)", expanded=False):
                df_tab_eda = df_dim.sort_values("total_acidentes", ascending=False).copy()
                df_tab_eda = df_tab_eda[
                    ["categoria", "total_acidentes", "pct_vol", "graves_fatais", "pct_grave_fatal", "total_mortes"]
                ].rename(
                    columns={
                        "categoria": lente_sel,
                        "total_acidentes": "Ocorrências",
                        "pct_vol": "% do Total",
                        "graves_fatais": "Graves/Fatais",
                        "pct_grave_fatal": "Taxa Gravidade (%)",
                        "total_mortes": "Óbitos",
                    }
                )
                df_tab_eda["% do Total"] = df_tab_eda["% do Total"].round(1)
                df_tab_eda["Taxa Gravidade (%)"] = df_tab_eda["Taxa Gravidade (%)"].round(2)
                show_df(df_tab_eda)

    elif lente_sel == "Anual & Sazonalidade":
        # Lente 4: Comparativo Anual & Sazonalidade Mensal (Jan-Dez)
        df_anual = (
            df_kpi_f.groupby("ano", as_index=False)
            .agg(
                meses_disp=("mes", "count"),
                total_acidentes=("total_acidentes", "sum"),
                graves_fatais=("graves_fatais", "sum"),
                total_mortes=("total_mortes", "sum"),
            )
            .sort_values("ano")
        )
        df_anual["pct_grave_fatal"] = 100.0 * df_anual["graves_fatais"] / df_anual["total_acidentes"].clip(lower=1)
        df_anual["ano_label"] = [
            f"{int(a)}*" if int(m) < 12 else f"{int(a)}"
            for a, m in zip(df_anual["ano"], df_anual["meses_disp"])
        ]

        df_saz = (
            df_kpi_f.groupby("mes_num", as_index=False)
            .agg(
                media_acidentes=("total_acidentes", "mean"),
                graves_fatais=("graves_fatais", "sum"),
                total_acidentes=("total_acidentes", "sum"),
                total_mortes=("total_mortes", "sum"),
            )
            .sort_values("mes_num")
        )
        df_saz["mes_nome"] = df_saz["mes_num"].map(MESES_MAPA)
        df_saz["pct_grave_fatal"] = 100.0 * df_saz["graves_fatais"] / df_saz["total_acidentes"].clip(lower=1)

        s1, s2 = st.columns(2)
        with s1:
            with bordered_card():
                tem_parcial = bool((df_anual["meses_disp"] < 12).any())
                card_head(
                    "Comparativo anual: volume e severidade",
                    "Barras = total de ocorrências • Linha = % graves/fatais"
                    + (" (*ano parcial no recorte)" if tem_parcial else ""),
                )
                fig_an = make_subplots(specs=[[{"secondary_y": True}]])
                fig_an.add_trace(
                    go.Bar(
                        x=df_anual["ano_label"],
                        y=df_anual["total_acidentes"],
                        name="Ocorrências",
                        marker_color=COLORS["primary_soft"],
                        customdata=df_anual[["meses_disp", "total_mortes"]].values,
                        hovertemplate=(
                            "<b>%{x}</b> (%{customdata[0]} meses)<br>"
                            "Ocorrências: %{y:,.0f}<br>Óbitos: %{customdata[1]:,}<extra></extra>"
                        ),
                    ),
                    secondary_y=False,
                )
                fig_an.add_trace(
                    go.Scatter(
                        x=df_anual["ano_label"],
                        y=df_anual["pct_grave_fatal"],
                        name="Gravidade (%)",
                        mode="lines+markers+text",
                        text=[f"{fmt_dec(v, 1)}%" for v in df_anual["pct_grave_fatal"]],
                        textposition="top center",
                        textfont=dict(size=10, color=COLORS["danger"]),
                        line=dict(color=COLORS["danger"], width=2.5),
                        marker=dict(size=7, color=COLORS["danger"]),
                        hovertemplate="Gravidade: %{y:.2f}%<extra></extra>",
                    ),
                    secondary_y=True,
                )
                style_fig(fig_an, height=340, legend_top=True)
                fig_an.update_layout(hovermode="x unified", bargap=0.35)
                fig_an.update_xaxes(type="category")
                fig_an.update_yaxes(title_text=None, secondary_y=False, rangemode="tozero")
                fig_an.update_yaxes(
                    title_text=None,
                    secondary_y=True,
                    ticksuffix="%",
                    showgrid=False,
                    range=[0, float(df_anual["pct_grave_fatal"].max()) * 1.35],
                )
                show_chart(fig_an)

        with s2:
            with bordered_card():
                card_head(
                    "Sazonalidade mensal (média do período)",
                    "Barras = média de ocorrências no mês • Linha = % graves/fatais agregada",
                )
                fig_saz = make_subplots(specs=[[{"secondary_y": True}]])
                fig_saz.add_trace(
                    go.Bar(
                        x=df_saz["mes_nome"],
                        y=df_saz["media_acidentes"],
                        name="Média mensal",
                        marker_color=COLORS["primary_soft"],
                        hovertemplate="<b>%{x}</b><br>Média: %{y:,.0f} acidentes/mês<extra></extra>",
                    ),
                    secondary_y=False,
                )
                fig_saz.add_trace(
                    go.Scatter(
                        x=df_saz["mes_nome"],
                        y=df_saz["pct_grave_fatal"],
                        name="Gravidade (%)",
                        mode="lines+markers",
                        line=dict(color=COLORS["danger"], width=2.5),
                        marker=dict(size=6, color=COLORS["danger"]),
                        hovertemplate="Gravidade média: %{y:.2f}%<extra></extra>",
                    ),
                    secondary_y=True,
                )
                style_fig(fig_saz, height=340, legend_top=True)
                fig_saz.update_layout(hovermode="x unified", bargap=0.28)
                fig_saz.update_xaxes(type="category")
                fig_saz.update_yaxes(title_text=None, secondary_y=False, rangemode="tozero")
                fig_saz.update_yaxes(
                    title_text=None,
                    secondary_y=True,
                    ticksuffix="%",
                    showgrid=False,
                    rangemode="tozero",
                )
                show_chart(fig_saz)

        if not df_saz.empty:
            mes_pico_vol = df_saz.sort_values("media_acidentes", ascending=False).iloc[0]
            mes_pico_sev = df_saz.sort_values("pct_grave_fatal", ascending=False).iloc[0]
            st.markdown(
                f'<div class="context-bar" style="margin-top:0.5rem;">'
                f'  <div class="context-bar-text">'
                f'    <strong>Padrão sazonal ({periodo_str}):</strong> '
                f'    <strong>{mes_pico_vol["mes_nome"]}</strong> registra a maior média mensal de sinistros '
                f'    (~{fmt_int(round(mes_pico_vol["media_acidentes"]))}/mês), enquanto '
                f'    <strong>{mes_pico_sev["mes_nome"]}</strong> apresenta a maior taxa agregada de gravidade '
                f'    (<strong>{fmt_dec(mes_pico_sev["pct_grave_fatal"], 2)}%</strong>).'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    else:
        # Lente 5: Clima & Precipitação (ECMWF IFS ~9 km) — Exposição horária vs. Severidade e Motos
        df_cl_f = df_eda_clima.copy()
        if not df_cl_f.empty:
            df_cl_f = df_cl_f[(df_cl_f["ano"] >= ano_ini) & (df_cl_f["ano"] <= ano_fim)]
            if excluir_consolidacao and "is_em_consolidacao" in df_cl_f.columns:
                df_cl_f = df_cl_f[~df_cl_f["is_em_consolidacao"]]
            if meses_sel:
                df_cl_f = df_cl_f[df_cl_f["mes_num"].isin(meses_sel)]

        if df_cl_f.empty:
            st.info(
                "Dados climáticos exploratórios ainda não disponíveis em gold.eda_clima. "
                "Execute 'python -m src.clima' e 'python -m src.gold'."
            )
        else:
            # Exclui mai-jun/2024 (enchente) por padrão para não distorcer taxas de chuva forte
            tem_ench_cl = "is_enchente_2024" in df_cl_f.columns and bool(df_cl_f["is_enchente_2024"].any())
            if tem_ench_cl and bool((~df_cl_f["is_enchente_2024"]).any()):
                df_cl_use = df_cl_f[~df_cl_f["is_enchente_2024"]].copy()
                nota_ench = " • sem mai-jun/24"
            else:
                df_cl_use = df_cl_f.copy()
                nota_ench = ""

            df_cl_agg = (
                df_cl_use.groupby(["ordem_clima", "condicao_clima"], as_index=False)
                .agg(
                    horas_clima=("horas_clima", "sum"),
                    total_acidentes=("total_acidentes", "sum"),
                    graves_fatais=("graves_fatais", "sum"),
                    total_mortes=("total_mortes", "sum"),
                    com_moto=("com_moto", "sum"),
                    atropelamentos=("atropelamentos", "sum"),
                )
                .sort_values("ordem_clima")
                .reset_index(drop=True)
            )

            total_horas_cl = max(int(df_cl_agg["horas_clima"].sum()), 1)
            total_acid_cl = max(int(df_cl_agg["total_acidentes"].sum()), 1)
            total_graves_cl = int(df_cl_agg["graves_fatais"].sum())
            media_hora_cl = total_acid_cl / total_horas_cl
            taxa_grav_cl = 100.0 * total_graves_cl / total_acid_cl

            df_cl_agg["pct_horas"] = 100.0 * df_cl_agg["horas_clima"] / total_horas_cl
            df_cl_agg["sinistros_por_hora"] = df_cl_agg["total_acidentes"] / df_cl_agg["horas_clima"].clip(lower=1)
            df_cl_agg["pct_grave_fatal"] = (
                100.0 * df_cl_agg["graves_fatais"] / df_cl_agg["total_acidentes"].clip(lower=1)
            )
            df_cl_agg["pct_moto"] = 100.0 * df_cl_agg["com_moto"] / df_cl_agg["total_acidentes"].clip(lower=1)

            rotulos_curtos_cl = {
                "Seco": "Seco",
                "Pista molhada / Fraca": "Pista molhada / Fraca",
                "Chuva moderada (2-5 mm/h)": "Chuva moderada<br>(2-5 mm/h)",
                "Chuva forte (≥ 5 mm/h)": "Chuva forte<br>(≥ 5 mm/h)",
            }
            df_cl_agg["x_label"] = df_cl_agg["condicao_clima"].map(rotulos_curtos_cl).fillna(df_cl_agg["condicao_clima"])

            row_seco_ref = df_cl_agg[df_cl_agg["ordem_clima"] == 1]
            taxa_seco_ref = float(row_seco_ref["sinistros_por_hora"].iloc[0]) if not row_seco_ref.empty else 0.0

            cl1, cl2 = st.columns(2)
            with cl1:
                with bordered_card():
                    card_head(
                        "Ocorrências médias por hora observada",
                        f"Sinistros/hora reais (ECMWF IFS) • média: {fmt_dec(media_hora_cl, 2)}/h{nota_ench}",
                    )
                    max_fh_bar = float(df_cl_agg["sinistros_por_hora"].max() or 1.0)
                    hover_freq_cl = []
                    for row_cl in df_cl_agg.itertuples():
                        if int(row_cl.ordem_clima) > 1 and taxa_seco_ref > 0:
                            var_vs_seco = 100.0 * (row_cl.sinistros_por_hora / taxa_seco_ref - 1.0)
                            sinal_var = "+" if var_vs_seco >= 0 else ""
                            comp_seco = f" ({sinal_var}{fmt_dec(var_vs_seco, 0)}% vs. Seco)"
                        else:
                            comp_seco = ""
                        hover_freq_cl.append(
                            f"<b>{row_cl.condicao_clima}</b><br>"
                            f"Taxa média: <b>{fmt_dec(row_cl.sinistros_por_hora, 2)} sinistros/hora</b>{comp_seco}<br>"
                            f"Total no período: {fmt_int(row_cl.total_acidentes)} ocorrências<br>"
                            f"Ocorrência do clima: {fmt_dec(row_cl.pct_horas, 1)}% do período"
                        )
                    fig_cl_freq = go.Figure(
                        go.Bar(
                            x=df_cl_agg["x_label"],
                            y=df_cl_agg["sinistros_por_hora"],
                            name="Sinistros / hora",
                            marker=dict(
                                color=df_cl_agg["sinistros_por_hora"],
                                colorscale=["#93C5FD", "#3B82F6", "#1D4ED8"],
                                cmin=0,
                                cmax=max_fh_bar,
                                showscale=False,
                                line_width=0,
                            ),
                            text=[f"<b>{fmt_dec(v, 2)}/h</b>" for v in df_cl_agg["sinistros_por_hora"]],
                            textposition="inside",
                            insidetextanchor="end",
                            textfont=dict(size=11.5, color="#FFFFFF"),
                            hovertext=hover_freq_cl,
                            hovertemplate="%{hovertext}<extra></extra>",
                        )
                    )
                    fig_cl_freq.add_hline(
                        y=media_hora_cl,
                        line_dash="dash",
                        line_color=COLORS["ink"],
                        line_width=1.2,
                    )
                    max_fh = max(max_fh_bar, media_hora_cl)
                    style_fig(fig_cl_freq, height=340, margin=dict(l=8, r=14, t=18, b=16))
                    fig_cl_freq.update_layout(bargap=0.42, showlegend=False)
                    fig_cl_freq.update_xaxes(type="category", showgrid=False)
                    fig_cl_freq.update_yaxes(
                        range=[0, max_fh * 1.18],
                        ticksuffix="/h",
                        showgrid=True,
                        gridcolor="#F1F5F9",
                    )
                    show_chart(fig_cl_freq)

            with cl2:
                with bordered_card():
                    card_head(
                        "Taxa de gravidade por condição climática",
                        f"% com vítima grave ou fatal • média do recorte: {fmt_dec(taxa_grav_cl, 1)}%",
                    )
                    max_g_bar = float(df_cl_agg["pct_grave_fatal"].max() or 1.0)
                    hover_sev_cl = []
                    for row_cl in df_cl_agg.itertuples():
                        detalhe_ob = (
                            f"sendo {fmt_int(row_cl.total_mortes)} óbito{'s' if int(row_cl.total_mortes) != 1 else ''}"
                            if int(row_cl.total_mortes) > 0
                            else "todas com feridos graves, sem óbitos"
                        )
                        hover_sev_cl.append(
                            f"<b>{row_cl.condicao_clima}</b><br>"
                            f"Gravidade: <b>{fmt_dec(row_cl.pct_grave_fatal, 2)}%</b><br>"
                            f"Ocorrências graves ou fatais: {fmt_int(row_cl.graves_fatais)} de {fmt_int(row_cl.total_acidentes)} "
                            f"({detalhe_ob})"
                        )
                    fig_cl_sev = go.Figure(
                        go.Bar(
                            x=df_cl_agg["x_label"],
                            y=df_cl_agg["pct_grave_fatal"],
                            name="Gravidade (%)",
                            marker=dict(
                                color=df_cl_agg["pct_grave_fatal"],
                                colorscale=["#FDA4AF", "#F43F5E", "#BE123C"],
                                cmin=0,
                                cmax=max_g_bar,
                                showscale=False,
                                line_width=0,
                            ),
                            text=[f"<b>{fmt_dec(p, 1)}%</b>" for p in df_cl_agg["pct_grave_fatal"]],
                            textposition="inside",
                            insidetextanchor="end",
                            textfont=dict(size=11.5, color="#FFFFFF"),
                            hovertext=hover_sev_cl,
                            hovertemplate="%{hovertext}<extra></extra>",
                        )
                    )
                    fig_cl_sev.add_hline(
                        y=taxa_grav_cl,
                        line_dash="dash",
                        line_color=COLORS["ink"],
                        line_width=1.2,
                    )
                    max_g_cl = max(max_g_bar, taxa_grav_cl)
                    style_fig(fig_cl_sev, height=340, margin=dict(l=8, r=14, t=18, b=16))
                    fig_cl_sev.update_layout(bargap=0.42, showlegend=False)
                    fig_cl_sev.update_xaxes(type="category", showgrid=False)
                    fig_cl_sev.update_yaxes(
                        ticksuffix="%",
                        range=[0, max_g_cl * 1.18],
                        showgrid=True,
                        gridcolor="#F1F5F9",
                    )
                    show_chart(fig_cl_sev)

            row_seco = df_cl_agg[df_cl_agg["ordem_clima"] == 1]
            row_chuva = df_cl_agg[df_cl_agg["ordem_clima"] >= 3]
            if not row_seco.empty and not row_chuva.empty:
                r_s = row_seco.iloc[0]
                r_c = row_chuva.iloc[-1]
                st.markdown(
                    f'<div class="context-bar" style="margin-top:0.5rem;">'
                    f'  <div class="context-bar-text">'
                    f'    <strong>Leitura do recorte ({periodo_str}):</strong> '
                    f'    de <strong>{r_s["condicao_clima"]}</strong> para <strong>{r_c["condicao_clima"]}</strong>, '
                    f'    a frequência varia de <strong>{fmt_dec(r_s["sinistros_por_hora"], 2)}/h</strong> para '
                    f'    <strong>{fmt_dec(r_c["sinistros_por_hora"], 2)}/h</strong>, enquanto a gravidade bruta '
                    f'    passa de <strong>{fmt_dec(r_s["pct_grave_fatal"], 1)}%</strong> para '
                    f'    <strong>{fmt_dec(r_c["pct_grave_fatal"], 1)}%</strong>. '
                    f'    Como a base não possui contagem de fluxo viário, parte dessa queda na severidade bruta '
                    f'    reflete menor circulação de usuários mais vulneráveis sob chuva '
                    f'    (ex.: participação de motocicletas recua de {fmt_dec(r_s["pct_moto"], 1)}% para '
                    f'    {fmt_dec(r_c["pct_moto"], 1)}%), e não menor perigo em pista molhada.'
                    f'  </div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            with st.expander("Tabela resumo - Clima & Precipitação (números completos)", expanded=False):
                df_tab_cl = df_cl_agg[
                    [
                        "condicao_clima",
                        "horas_clima",
                        "pct_horas",
                        "total_acidentes",
                        "sinistros_por_hora",
                        "graves_fatais",
                        "pct_grave_fatal",
                        "total_mortes",
                        "pct_moto",
                    ]
                ].rename(
                    columns={
                        "condicao_clima": "Condição Climática",
                        "horas_clima": "Horas Observadas",
                        "pct_horas": "% do Tempo",
                        "total_acidentes": "Ocorrências",
                        "sinistros_por_hora": "Sinistros/h",
                        "graves_fatais": "Graves/Fatais",
                        "pct_grave_fatal": "Taxa Gravidade (%)",
                        "total_mortes": "Óbitos",
                        "pct_moto": "% c/ Moto",
                    }
                )
                df_tab_cl["% do Tempo"] = df_tab_cl["% do Tempo"].round(1)
                df_tab_cl["Sinistros/h"] = df_tab_cl["Sinistros/h"].round(2)
                df_tab_cl["Taxa Gravidade (%)"] = df_tab_cl["Taxa Gravidade (%)"].round(2)
                df_tab_cl["% c/ Moto"] = df_tab_cl["% c/ Moto"].round(1)
                show_df(df_tab_cl)

# ------------------------------------------------------------------------------
# ABA 2 - FATORES DE RISCO (REGRESSÃO LOGÍSTICA / ODDS RATIOS)
# ------------------------------------------------------------------------------
with tab_fatores:
    scope_bar(
        "Histórico Consolidado Completo",
        "Modelo estatístico ajustado sobre toda a série consolidada para preservar a precisão dos Odds Ratios e ICs (não alterado pelo filtro de anos).",
        kind="fixed",
    )

    if df_logit.empty:
        st.info(
            "Tabela gold.fatores_risco_logit ainda não disponível. "
            "Execute o pipeline (main.py) para gerar os fatores de risco."
        )
    else:
        def _rotulo_curto(fator: str) -> str:
            txt = str(fator)
            for pref in ("Tipo: ", "Turno: ", "Região: ", "Envolve "):
                if txt.startswith(pref):
                    txt = txt[len(pref):]
            if " (vs." in txt:
                txt = txt.split(" (vs.")[0]
            return txt.strip()

        def _extrair_ref(fator: str, padrao: str) -> str:
            txt = str(fator)
            if "(vs." in txt:
                return txt.split("(vs.", 1)[1].rstrip(")").strip()
            return padrao

        df_mod = df_logit[df_logit["grupo"] != "Controle Anual"].copy()
        df_mod["rotulo_curto"] = df_mod["fator"].apply(_rotulo_curto)

        n_obs_logit = int(df_logit["n_observacoes"].iloc[0])
        n_clusters_logit = (
            int(df_logit["n_clusters"].iloc[0])
            if "n_clusters" in df_logit.columns and pd.notna(df_logit["n_clusters"].iloc[0])
            else None
        )
        roc_logit = float(df_logit["roc_auc"].iloc[0])
        pr_logit = float(df_logit["pr_auc"].iloc[0])
        r2_logit = float(df_logit["pseudo_r2"].iloc[0])
        prev_logit = (
            float(df_logit["prevalencia_alvo"].iloc[0])
            if "prevalencia_alvo" in df_logit.columns and pd.notna(df_logit["prevalencia_alvo"].iloc[0])
            else None
        )
        att_logit = fmt_dt_br(df_logit["atualizado_em"].iloc[0])

        def _top_grupo(grupo: str):
            sub = df_mod[(df_mod["grupo"] == grupo) & (df_mod["significativo"])]
            if sub.empty:
                sub = df_mod[df_mod["grupo"] == grupo]
            return None if sub.empty else sub.sort_values("odds_ratio", ascending=False).iloc[0]

        top_tipo = _top_grupo("Tipo de Sinistro")
        top_modal = _top_grupo("Modal")
        top_temp = _top_grupo("Temporal")
        top_reg = _top_grupo("Região")

        modal_curto_map = {
            "Motocicleta": "moto",
            "Bicicleta": "bicicleta",
            "Automóvel": "carro",
            "Ônibus": "ônibus",
            "Caminhão": "caminhão",
            "Patinete": "patinete",
        }

        # ---------- 4 Cards de Destaque (padrão compacto de 1 linha no rodapé) ----------
        r1, r2, r3, r4 = st.columns(4)
        with r1:
            if top_tipo is not None:
                ref_tipo_kpi = _extrair_ref(top_tipo["fator"], "Colisão")
                kpi_box(
                    "Tipo Mais Severo",
                    top_tipo["rotulo_curto"],
                    pill=f"{fmt_dec(top_tipo['odds_ratio'], 1)}x",
                    pill_class="pill-red",
                    sub=f"chances (OR) vs. {ref_tipo_kpi}",
                    accent="danger",
                    text_value=True,
                )
        with r2:
            if top_modal is not None:
                nome_modal_curto = modal_curto_map.get(
                    top_modal["rotulo_curto"],
                    top_modal["rotulo_curto"].lower(),
                )
                kpi_box(
                    "Modal Mais Vulnerável",
                    top_modal["rotulo_curto"],
                    pill=f"{fmt_dec(top_modal['odds_ratio'], 1)}x",
                    pill_class="pill-red",
                    sub=f"chances (OR) vs. sem {nome_modal_curto}",
                    accent="amber",
                    text_value=True,
                )
        with r3:
            if top_temp is not None:
                ref_temp_raw = _extrair_ref(top_temp["fator"], "Tarde/Pico")
                ref_temp_kpi = ref_temp_raw.split(" ")[0] if "Tarde/Pico" in ref_temp_raw else ref_temp_raw
                kpi_box(
                    "Janela Mais Severa",
                    top_temp["rotulo_curto"],
                    pill=f"{fmt_dec(top_temp['odds_ratio'], 1)}x",
                    pill_class="pill-red",
                    sub=f"chances (OR) vs. {ref_temp_kpi}",
                    accent="slate",
                    text_value=True,
                )
        with r4:
            if top_reg is not None:
                ref_reg_kpi = _extrair_ref(top_reg["fator"], "Centro")
                reg_kpi_label = (
                    f"Zona {top_reg['rotulo_curto']}"
                    if top_reg["rotulo_curto"] in {"Sul", "Norte", "Leste", "Oeste"}
                    else top_reg["rotulo_curto"]
                )
                kpi_box(
                    "Região Mais Severa",
                    reg_kpi_label,
                    pill=f"{fmt_dec(top_reg['odds_ratio'], 1)}x",
                    pill_class="pill-amber",
                    sub=f"chances (OR) vs. {ref_reg_kpi}",
                    accent="primary",
                    text_value=True,
                )

        tem_ame = {"ame_pp", "ame_ic_inf_pp", "ame_ic_sup_pp"}.issubset(df_mod.columns)
        tem_paf = {"paf_pct", "casos_atribuiveis", "prevalencia_fator_pct"}.issubset(df_mod.columns)

        # ---------- Controles do Forest Plot ----------
        with st.container(border=True):
            if tem_ame or tem_paf:
                fc1, fc2, fc3 = st.columns([1.6, 1.6, 0.85])
            else:
                fc1, fc3 = st.columns([2.2, 1])
                fc2 = None

            with fc1:
                grupos_disp = ["Todos"] + [
                    str(g) for g in ["Tipo de Sinistro", "Modal", "Temporal", "Região"]
                    if g in df_mod["grupo"].unique()
                ]
                grupo_label_map = {"Tipo de Sinistro": "Tipo de Acidente"}
                grupo_sel = st.radio(
                    "Dimensão de risco",
                    options=grupos_disp,
                    format_func=lambda g: grupo_label_map.get(g, g),
                    horizontal=True,
                )

            if fc2 is not None:
                op_metricas = ["Odds Ratio (OR)"]
                if tem_ame:
                    op_metricas.append("Efeito Marginal (p.p.)")
                if tem_paf:
                    op_metricas.append("Impacto na Cidade (PAF %)")
                with fc2:
                    metrica_fp = st.radio(
                        "Métrica do gráfico",
                        options=op_metricas,
                        horizontal=True,
                        key="metrica_forest_plot",
                    )
            else:
                metrica_fp = "Odds Ratio (OR)"

            with fc3:
                apenas_sig = st.toggle(
                    "Ocultar neutros (p ≥ 0,05)",
                    value=False,
                    help="Exibe apenas fatores com impacto estatisticamente confirmado.",
                )

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

        # ---------- Forest Plot (esq) + Simulador de Cenário (dir) ----------
        col_fp, col_sim = st.columns([1.45, 1])
        modo_ame = tem_ame and ("Marginal" in metrica_fp)
        modo_paf = tem_paf and ("PAF" in metrica_fp)

        with col_fp:
            with bordered_card():
                if modo_paf:
                    card_head(
                        "Impacto populacional na cidade (PAF %)",
                        "Fração de graves/fatais associada ao risco extra do fator • fatores se sobrepõem (não somam 100%)",
                    )
                elif modo_ame:
                    card_head(
                        "Efeito marginal médio de cada fator (p.p.)",
                        "Variação média na probabilidade de gravidade (diferença discreta) • IC 95% clusterizado",
                    )
                else:
                    card_head(
                        "Impacto isolado de cada fator (Odds Ratios)",
                        "OR = razão de chances p/(1-p), não multiplicador direto de probabilidade • IC 95% em escala log",
                    )

                df_fp = df_mod.copy()
                if grupo_sel != "Todos":
                    df_fp = df_fp[df_fp["grupo"] == grupo_sel]
                if modo_paf:
                    df_fp = df_fp[(df_fp["significativo"]) & (df_fp["paf_pct"] > 0)].copy()
                    col_ord_fp = "paf_pct"
                else:
                    if apenas_sig:
                        df_fp = df_fp[df_fp["significativo"]]
                    col_ord_fp = "ame_pp" if modo_ame else "odds_ratio"
                df_fp = df_fp.sort_values(col_ord_fp, ascending=True).reset_index(drop=True)
                df_fp["grupo_label"] = df_fp["grupo"].replace(grupo_label_map)

                if df_fp.empty:
                    st.info("Nenhum fator encontrado para o filtro selecionado.")
                else:
                    mapa_cores = {
                        "Aumenta risco": COLORS["danger"],
                        "Menor gravidade relativa": COLORS["good"],
                        "Neutro (não significativo)": COLORS["faint"],
                    }

                    fig_fp = go.Figure()

                    if modo_paf:
                        max_paf = max(10.0, float(df_fp["paf_pct"].max()))
                        fig_fp.add_trace(
                            go.Bar(
                                x=df_fp["paf_pct"],
                                y=df_fp["fator"],
                                orientation="h",
                                marker=dict(
                                    color=df_fp["paf_pct"],
                                    colorscale=SCALE_RED,
                                    showscale=False,
                                    line_width=0,
                                ),
                                text=[
                                    f"<b>{fmt_dec(p, 1)}%</b> (~{fmt_int(c)} casos)"
                                    for p, c in zip(df_fp["paf_pct"], df_fp["casos_atribuiveis"])
                                ],
                                textposition="outside",
                                textfont=dict(size=10.5, color=COLORS["text"]),
                                cliponaxis=False,
                                customdata=df_fp[
                                    ["casos_atribuiveis", "prevalencia_fator_pct", "odds_ratio", "ame_pp", "grupo_label"]
                                ].values,
                                hovertemplate=(
                                    "<b>%{y}</b><br>"
                                    "Dimensão: %{customdata[4]}<br>"
                                    "PAF (impacto na cidade): <b>%{x:.1f}%</b> (~%{customdata[0]:,.0f} graves/fatais)<br>"
                                    "Frequência na base: %{customdata[1]:.2f}% das ocorrências<br>"
                                    "Risco individual: OR %{customdata[2]:.2f}x • AME %{customdata[3]:+.1f} p.p."
                                    "<extra></extra>"
                                ),
                            )
                        )
                        altura_fp = max(580, len(df_fp) * 34 + 90)
                        style_fig(fig_fp, height=altura_fp, margin=dict(l=4, r=20, t=18, b=16))
                        fig_fp.update_layout(bargap=0.32)
                        fig_fp.update_xaxes(
                            range=[0, max_paf * 1.38],
                            ticksuffix="%",
                            showgrid=True,
                            gridcolor="#F1F5F9",
                        )
                    elif modo_ame:
                        x_min_ame = min(-2.5, float(df_fp["ame_ic_inf_pp"].min()) - 1.5)
                        x_max_data = max(4.0, float(df_fp["ame_ic_sup_pp"].max()))
                        span_ame = max(6.0, x_max_data - x_min_ame)
                        x_right_ame = x_max_data + span_ame * 0.42

                        fig_fp.add_vline(
                            x=0.0,
                            line_dash="dash",
                            line_color=COLORS["ink"],
                            line_width=1.25,
                        )

                        for direcao_nome, cor in mapa_cores.items():
                            sub = df_fp[df_fp["direcao"] == direcao_nome]
                            if sub.empty:
                                continue
                            fig_fp.add_trace(
                                go.Scatter(
                                    x=sub["ame_pp"],
                                    y=sub["fator"],
                                    mode="markers",
                                    name=direcao_nome,
                                    marker=dict(color=cor, size=9, line=dict(color="#FFFFFF", width=1.2)),
                                    error_x=dict(
                                        type="data",
                                        symmetric=False,
                                        array=(sub["ame_ic_sup_pp"] - sub["ame_pp"]).values,
                                        arrayminus=(sub["ame_pp"] - sub["ame_ic_inf_pp"]).values,
                                        color=cor,
                                        thickness=2.2,
                                        width=0,
                                    ),
                                    customdata=sub[
                                        ["ame_ic_inf_pp", "ame_ic_sup_pp", "odds_ratio", "p_valor", "grupo_label"]
                                    ].values,
                                    hovertemplate=(
                                        "<b>%{y}</b><br>"
                                        "Dimensão: %{customdata[4]}<br>"
                                        "Efeito Marginal (AME): <b>%{x:+.1f} p.p.</b><br>"
                                        "IC 95%: %{customdata[0]:+.1f} a %{customdata[1]:+.1f} p.p.<br>"
                                        "Odds Ratio (OR): %{customdata[2]:.2f}x • p-valor: %{customdata[3]:.4f}"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                        x_texto = df_fp["ame_ic_sup_pp"].values + span_ame * 0.025
                        fig_fp.add_trace(
                            go.Scatter(
                                x=x_texto,
                                y=df_fp["fator"],
                                mode="text",
                                text=[
                                    f"<b>{'+' if v >= 0 else ''}{fmt_dec(v, 1)} p.p.</b> [{fmt_dec(lo, 1)} a {fmt_dec(hi, 1)}]"
                                    for v, lo, hi in zip(df_fp["ame_pp"], df_fp["ame_ic_inf_pp"], df_fp["ame_ic_sup_pp"])
                                ],
                                textposition="middle right",
                                textfont=dict(size=10.5, color=COLORS["text"]),
                                hoverinfo="skip",
                                showlegend=False,
                            )
                        )

                        altura_fp = max(580, len(df_fp) * 31 + 90)
                        style_fig(fig_fp, height=altura_fp, legend_top=True, margin=dict(l=4, r=12, t=38, b=16))
                        fig_fp.update_xaxes(
                            range=[x_min_ame, x_right_ame],
                            ticksuffix=" p.p.",
                            showgrid=True,
                            gridcolor="#F1F5F9",
                        )
                    else:
                        log_min = np.log10(max(0.18, float(df_fp["ic_inf"].min()) * 0.82))
                        log_max_data = np.log10(max(1.35, float(df_fp["ic_sup"].max())))
                        log_span = max(0.55, log_max_data - log_min)
                        log_right = log_max_data + log_span * 0.44

                        fig_fp.add_vline(
                            x=1.0,
                            line_dash="dash",
                            line_color=COLORS["ink"],
                            line_width=1.25,
                        )

                        for direcao_nome, cor in mapa_cores.items():
                            sub = df_fp[df_fp["direcao"] == direcao_nome]
                            if sub.empty:
                                continue
                            if tem_ame:
                                cdata = sub[
                                    ["ic_inf", "ic_sup", "ame_pp", "p_valor", "grupo_label"]
                                ].values
                                htmpl = (
                                    "<b>%{y}</b><br>"
                                    "Dimensão: %{customdata[4]}<br>"
                                    "Odds Ratio (OR): <b>%{x:.2f}x</b><br>"
                                    "IC 95% (OR): %{customdata[0]:.2f}x a %{customdata[1]:.2f}x<br>"
                                    "Efeito Marginal (AME): <b>%{customdata[2]:+.1f} p.p.</b><br>"
                                    "p-valor: %{customdata[3]:.4f}"
                                    "<extra></extra>"
                                )
                            else:
                                cdata = sub[
                                    ["ic_inf", "ic_sup", "efeito_pct", "p_valor", "grupo_label"]
                                ].values
                                htmpl = (
                                    "<b>%{y}</b><br>"
                                    "Dimensão: %{customdata[4]}<br>"
                                    "Odds Ratio (OR): <b>%{x:.2f}x</b> (%{customdata[2]:+.1f}%)<br>"
                                    "IC 95%: %{customdata[0]:.2f}x a %{customdata[1]:.2f}x<br>"
                                    "p-valor: %{customdata[3]:.4f}"
                                    "<extra></extra>"
                                )
                            fig_fp.add_trace(
                                go.Scatter(
                                    x=sub["odds_ratio"],
                                    y=sub["fator"],
                                    mode="markers",
                                    name=direcao_nome,
                                    marker=dict(color=cor, size=9, line=dict(color="#FFFFFF", width=1.2)),
                                    error_x=dict(
                                        type="data",
                                        symmetric=False,
                                        array=(sub["ic_sup"] - sub["odds_ratio"]).values,
                                        arrayminus=(sub["odds_ratio"] - sub["ic_inf"]).values,
                                        color=cor,
                                        thickness=2.2,
                                        width=0,
                                    ),
                                    customdata=cdata,
                                    hovertemplate=htmpl,
                                )
                            )

                        x_texto = 10.0 ** (np.log10(df_fp["ic_sup"].values) + log_span * 0.025)
                        fig_fp.add_trace(
                            go.Scatter(
                                x=x_texto,
                                y=df_fp["fator"],
                                mode="text",
                                text=[
                                    f"<b>{fmt_dec(o, 2)}x</b> [{fmt_dec(lo, 2)}-{fmt_dec(hi, 2)}]"
                                    for o, lo, hi in zip(df_fp["odds_ratio"], df_fp["ic_inf"], df_fp["ic_sup"])
                                ],
                                textposition="middle right",
                                textfont=dict(size=10.5, color=COLORS["text"]),
                                hoverinfo="skip",
                                showlegend=False,
                            )
                        )

                        ticks_cand = [0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0]
                        ticks_vis = [t for t in ticks_cand if 10**log_min <= t <= 10**log_right]
                        if 1.0 not in ticks_vis:
                            ticks_vis.append(1.0)
                            ticks_vis.sort()

                        altura_fp = max(580, len(df_fp) * 31 + 90)
                        style_fig(fig_fp, height=altura_fp, legend_top=True, margin=dict(l=4, r=12, t=38, b=16))
                        fig_fp.update_xaxes(
                            type="log",
                            range=[log_min, log_right],
                            tickvals=ticks_vis,
                            ticktext=[f"{fmt_dec(t, 2 if t < 1 else 0)}x" for t in ticks_vis],
                            showgrid=True,
                            gridcolor="#F1F5F9",
                        )

                    fig_fp.update_yaxes(
                        categoryorder="array",
                        categoryarray=df_fp["fator"].tolist(),
                        automargin=True,
                        showgrid=False,
                        tickfont=dict(size=11, color=COLORS["ink"]),
                    )
                    show_chart(fig_fp)

        with col_sim:
            with bordered_card():
                card_head(
                    "Simulador de perfil de risco",
                    "Compare o risco médio de diferentes perfis no histórico da EPTC",
                )

                df_turnos = df_mod[df_mod["termo_modelo"].str.contains("faixa_horaria_19h", na=False)]
                df_tipos = df_mod[df_mod["termo_modelo"].str.contains("tipo_acidente", na=False)]
                df_regs = df_mod[df_mod["termo_modelo"].str.contains("regiao", na=False)]
                df_modais = df_mod[df_mod["grupo"] == "Modal"]
                row_fds = df_mod[df_mod["termo_modelo"] == "is_fim_de_semana"]
                row_feriado = df_mod[df_mod["termo_modelo"] == "is_feriado"]

                mapa_beta = dict(zip(df_mod["rotulo_curto"], df_mod["beta"]))
                mapa_or = dict(zip(df_mod["rotulo_curto"], df_mod["odds_ratio"]))
                mapa_termo = dict(zip(df_mod["rotulo_curto"], df_mod["termo_modelo"]))
                mapa_ame = (
                    dict(zip(df_mod["rotulo_curto"], df_mod["ame_pp"]))
                    if tem_ame
                    else {}
                )

                op_turnos = ["Tarde/Pico 12h-18h (Ref.)"] + [str(x) for x in sorted(df_turnos["rotulo_curto"].tolist())]
                op_tipos = ["Colisão (Ref.)"] + [str(x) for x in sorted(df_tipos["rotulo_curto"].tolist())]
                op_regs = ["Centro (Ref.)"] + [str(x) for x in sorted(df_regs["rotulo_curto"].tolist())]
                op_modais = [str(x) for x in sorted(df_modais["rotulo_curto"].tolist())]

                idx_noite = next((i for i, t in enumerate(op_turnos) if "Noite" in t), 0)
                default_modais = [m for m in ["Motocicleta"] if m in op_modais]

                sel_turno = st.selectbox("Turno da ocorrência", options=op_turnos, index=idx_noite)
                sel_tipo = st.selectbox("Tipo de acidente", options=op_tipos, index=0)
                sel_regiao = st.selectbox("Região", options=op_regs, index=0)
                sel_modais = st.multiselect(
                    "Veículos envolvidos",
                    options=op_modais,
                    default=default_modais,
                    max_selections=2,
                    placeholder="Selecione até 2 veículos",
                    help="Limitado a 2 modais simultâneos para evitar combinações raras sem suporte histórico.",
                )
                if not row_feriado.empty:
                    t1, t2 = st.columns(2)
                    with t1:
                        sel_fds = st.toggle("Fim de semana", value=False)
                    with t2:
                        sel_feriado = st.toggle("Feriado", value=False)
                else:
                    sel_fds = st.toggle("Ocorrência em fim de semana", value=False)
                    sel_feriado = False

                if not sel_modais:
                    st.info("Selecione ao menos um veículo envolvido para simular o perfil de risco.")
                else:
                    beta_ref_carro = float(mapa_beta.get("Automóvel", 0.0))
                    soma_beta = 0.0
                    componentes = []
                    termos_ativos_sim = ["Intercept"]

                    for escolha, rotulo_dim in [
                        (sel_turno, "Turno"),
                        (sel_tipo, "Tipo"),
                        (sel_regiao, "Região"),
                    ]:
                        if not escolha.endswith("(Ref.)") and escolha in mapa_beta:
                            soma_beta += float(mapa_beta[escolha])
                            componentes.append((rotulo_dim, escolha, float(mapa_or[escolha]), mapa_ame.get(escolha)))
                            termos_ativos_sim.append(str(mapa_termo[escolha]))

                    for m in sel_modais:
                        if m in mapa_beta:
                            soma_beta += float(mapa_beta[m])
                            componentes.append(("Modal", m, float(mapa_or[m]), mapa_ame.get(m)))
                            termos_ativos_sim.append(str(mapa_termo[m]))

                    if sel_fds and not row_fds.empty:
                        soma_beta += float(row_fds["beta"].iloc[0])
                        ame_fds = float(row_fds["ame_pp"].iloc[0]) if tem_ame else None
                        componentes.append(("Dia", "Fim de semana", float(row_fds["odds_ratio"].iloc[0]), ame_fds))
                        termos_ativos_sim.append(str(row_fds["termo_modelo"].iloc[0]))

                    if sel_feriado and not row_feriado.empty:
                        soma_beta += float(row_feriado["beta"].iloc[0])
                        ame_fer = float(row_feriado["ame_pp"].iloc[0]) if tem_ame else None
                        componentes.append(("Dia", "Feriado", float(row_feriado["odds_ratio"].iloc[0]), ame_fer))
                        termos_ativos_sim.append(str(row_feriado["termo_modelo"].iloc[0]))

                    or_combinado = float(np.exp(soma_beta - beta_ref_carro))

                    if abs(or_combinado - 1.0) < 0.01:
                        cls_pill, badge_txt, accent_sim = "pill-blue", "Cenário de Referência", "primary"
                    elif or_combinado >= 5.0:
                        cls_pill, badge_txt, accent_sim = "pill-red", "Severidade Crítica", "danger"
                    elif or_combinado >= 2.0:
                        cls_pill, badge_txt, accent_sim = "pill-amber", "Severidade Elevada", "amber"
                    elif or_combinado >= 0.9:
                        cls_pill, badge_txt, accent_sim = "pill-blue", "Próximo à Referência", "primary"
                    else:
                        cls_pill, badge_txt, accent_sim = "pill-green", "Abaixo da Referência", "good"

                    # Gravidade esperada usando intercepto + controle do ano mais recente
                    tem_intercepto = (
                        "intercepto" in df_logit.columns
                        and pd.notna(df_logit["intercepto"].iloc[0])
                    )

                    st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)

                    if tem_intercepto:
                        intercepto = float(df_logit["intercepto"].iloc[0])
                        df_anos_ctrl = df_logit[df_logit["grupo"] == "Controle Anual"].copy()
                        beta_ano_recente = 0.0
                        ano_ref_sim = (
                            int(df_logit["ano_max"].iloc[0])
                            if "ano_max" in df_logit.columns and pd.notna(df_logit["ano_max"].iloc[0])
                            else None
                        )
                        termo_ano_recente = None
                        if not df_anos_ctrl.empty:
                            df_anos_ctrl["ano_num"] = pd.to_numeric(
                                df_anos_ctrl["termo_modelo"].str.extract(r"\[T\.(\d+)\]", expand=False),
                                errors="coerce",
                            )
                            df_anos_ctrl = df_anos_ctrl.dropna(subset=["ano_num"]).sort_values("ano_num")
                            if not df_anos_ctrl.empty:
                                beta_ano_recente = float(df_anos_ctrl.iloc[-1]["beta"])
                                termo_ano_recente = str(df_anos_ctrl.iloc[-1]["termo_modelo"])
                                if ano_ref_sim is None:
                                    ano_ref_sim = int(df_anos_ctrl.iloc[-1]["ano_num"])

                        if termo_ano_recente:
                            termos_ativos_sim.append(termo_ano_recente)

                        z_base = float(np.clip(intercepto + beta_ano_recente + beta_ref_carro, -30.0, 30.0))
                        z_sim = float(np.clip(intercepto + beta_ano_recente + soma_beta, -30.0, 30.0))
                        prob_base_pct = 100.0 / (1.0 + np.exp(-z_base))
                        prob_sim_pct = 100.0 / (1.0 + np.exp(-z_sim))

                        # Intervalo de Confiança 95% via matriz de covariância clusterizada (escala logit -> sigmoide)
                        prob_inf_pct = prob_sup_pct = None
                        if not df_logit_cov.empty:
                            cov_piv = df_logit_cov.pivot(index="termo_i", columns="termo_j", values="cov")
                            ativos_validos = [t for t in dict.fromkeys(termos_ativos_sim) if t in cov_piv.index]
                            if ativos_validos:
                                sub_cov = cov_piv.loc[ativos_validos, ativos_validos].to_numpy(dtype=float)
                                var_eta = float(np.sum(sub_cov))
                                if np.isfinite(var_eta) and var_eta >= 0.0:
                                    se_eta = float(np.sqrt(var_eta))
                                    z95 = 1.959963984540054
                                    prob_inf_pct = 100.0 / (1.0 + np.exp(-np.clip(z_sim - z95 * se_eta, -30.0, 30.0)))
                                    prob_sup_pct = 100.0 / (1.0 + np.exp(-np.clip(z_sim + z95 * se_eta, -30.0, 30.0)))

                        rotulo_ano = f" ({ano_ref_sim})" if ano_ref_sim else ""
                        rr_prob = safe_div(prob_sim_pct, prob_base_pct, default=1.0)
                        casos_em_100 = max(1, int(round(prob_sim_pct))) if prob_sim_pct >= 0.5 else 0
                        leitura_100 = (
                            f"~{casos_em_100} em cada 100 ocorrências"
                            if casos_em_100 >= 1
                            else "< 1 em cada 100 ocorrências"
                        )
                        if prob_inf_pct is not None and prob_sup_pct is not None:
                            pill_sim = f"IC 95%: {fmt_dec(prob_inf_pct, 1)}% a {fmt_dec(prob_sup_pct, 1)}% • {leitura_100}"
                            sub_sim = (
                                f"{fmt_dec(rr_prob, 1)}x a taxa-base{rotulo_ano} ({fmt_dec(prob_base_pct, 1)}%) • {badge_txt}"
                            )
                        else:
                            pill_sim = f"{fmt_dec(rr_prob, 1)}x a taxa-base • {leitura_100}"
                            sub_sim = f"{badge_txt} • Base{rotulo_ano}: {fmt_dec(prob_base_pct, 1)}% (carro, dia útil, 12h-18h, Centro)"

                        kpi_box(
                            "Gravidade Esperada do Perfil (Grave/Fatal)",
                            f"{fmt_dec(prob_sim_pct, 1)}%",
                            pill=pill_sim,
                            pill_class=cls_pill,
                            sub=sub_sim,
                            accent=accent_sim,
                            stack_sub=True,
                        )
                    else:
                        kpi_box(
                            "Odds Ratio Combinado do Perfil",
                            f"OR {fmt_dec(or_combinado, 2)}x",
                            pill=badge_txt,
                            pill_class=cls_pill,
                            sub="razão de chances vs. carro, dia útil, 12h-18h, Centro",
                            accent=accent_sim,
                        )

                    if componentes:
                        itens_html = "".join(
                            f"<div style='display:flex;justify-content:space-between;align-items:center;"
                            f"font-size:0.81rem;padding:0.28rem 0;border-bottom:1px solid #F1F5F9;'>"
                            f"<span style='color:{COLORS['text']}'><strong>{dim}:</strong> {nome_f}</span>"
                            f"<span style='font-weight:700;color:"
                            f"{COLORS['danger'] if or_f > 1.05 else (COLORS['good'] if or_f < 0.95 else COLORS['muted'])}"
                            f"'>OR {fmt_dec(or_f, 2)}x"
                            + (
                                f" <span style='font-weight:500;color:{COLORS['muted']}'>"
                                f"({'+' if ame_f >= 0 else ''}{fmt_dec(ame_f, 1)} p.p.)</span>"
                                if ame_f is not None and pd.notna(ame_f)
                                else ""
                            )
                            + "</span></div>"
                            for dim, nome_f, or_f, ame_f in sorted(componentes, key=lambda x: x[2], reverse=True)
                        )
                        bloco_fatores = (
                            f"<div style='margin-top:0.55rem;'>"
                            f"<div style='font-size:0.83rem;font-weight:700;color:{COLORS['ink']};"
                            f"margin-bottom:0.25rem;'>Fatores ativos (OR e Efeito Marginal)</div>"
                            f"{itens_html}"
                            f"</div>"
                        )
                    else:
                        bloco_fatores = (
                            f"<div style='font-size:0.78rem;color:{COLORS['muted']};margin-top:0.5rem;'>"
                            f"Cenário idêntico à referência (OR = 1,00x)."
                            f"</div>"
                        )

                    st.markdown(
                        f"{bloco_fatores}"
                        f"<div style='font-size:0.73rem;color:{COLORS['muted']};margin-top:0.65rem;line-height:1.45;'>"
                        f"<strong>Nota de uso:</strong> os fatores individuais são <em>Odds Ratios</em> (razão de chances), "
                        f"convertidos pela função logística na probabilidade média (%) acima. Modelo estatístico de inferência "
                        f"(não Machine Learning) para planejamento, sem variáveis ausentes no boletim (velocidade e álcool)."
                        f"</div>",
                        unsafe_allow_html=True,
                    )

        # ---------- Callout Executivo ----------
        row_noite = df_mod[df_mod["termo_modelo"].str.contains(r"\[T\.Noite\]", na=False)]
        row_madrug = df_mod[df_mod["termo_modelo"].str.contains(r"\[T\.Madrugada\]", na=False)]
        trecho_turno = ""
        if not row_noite.empty and not row_madrug.empty:
            trecho_turno = (
                f" No recorte horário, o bloco <strong>19h-23h ({fmt_dec(row_noite['odds_ratio'].iloc[0], 2)}x)</strong> "
                f"supera estatisticamente a própria madrugada <strong>00h-05h ({fmt_dec(row_madrug['odds_ratio'].iloc[0], 2)}x)</strong>, "
                f"justificando reforço de fiscalização já a partir das 19h."
            )

        callout(
            f"<strong>Síntese estatística ({fmt_int(n_obs_logit)} acidentes consolidados):</strong> "
            f"mesmo controlando simultaneamente horário, região, tipo e tendência anual, "
            f"<strong>{top_tipo['rotulo_curto'] if top_tipo is not None else 'Atropelamento'}</strong> "
            f"({fmt_dec(top_tipo['odds_ratio'], 1) if top_tipo is not None else '-'}x) e "
            f"<strong>{top_modal['rotulo_curto'] if top_modal is not None else 'Motocicleta'}</strong> "
            f"({fmt_dec(top_modal['odds_ratio'], 1) if top_modal is not None else '-'}x) dominam a severidade."
            f"{trecho_turno}",
            alert=True,
        )

        # ---------- Aplicação na Gestão Pública (colapsado para manter a tela limpa) ----------
        st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)

        with st.expander("Aplicação Prática - Como usar os fatores de risco na gestão da EPTC", expanded=False):
            st.markdown(
                '<div class="meth-wrap">'
                '  <div class="meth-lead">'
                '    Em gestão pública com equipes e orçamento limitados, estratificar a <strong>gravidade esperada por perfil</strong> '
                '    permite direcionar recursos para onde o retorno em vidas salvas é maior (na validação de 2026, os '
                '    <strong>20% de cenários de maior risco concentraram 66% dos sinistros graves e fatais</strong>).'
                '  </div>'
                '  <div class="meth-grid">'
                '    <div class="meth-card">'
                '      <div class="meth-card-head">'
                '        <span class="meth-card-title">Escalas e Blitz</span>'
                '        <span class="meth-tag">Operação</span>'
                '      </div>'
                '      <div class="meth-card-desc">'
                '        Concentra fluidez no horário comercial (07h-18h) e antecipa blitz de velocidade, alcoolemia e motos '
                '        para as <span class="meth-pill">19h-23h</span> e fins de semana.'
                '      </div>'
                '    </div>'
                '    <div class="meth-card accent-slate">'
                '      <div class="meth-card-head">'
                '        <span class="meth-card-title">Prontidão de Emergência</span>'
                '        <span class="meth-tag slate">Resposta</span>'
                '      </div>'
                '      <div class="meth-card-desc">'
                '        Perfis de ~30% (ex.: moto à noite) sinalizam ~3 traumas graves a cada 10 ocorrências, apoiando o '
                '        posicionamento prévio de equipes e viaturas.'
                '      </div>'
                '    </div>'
                '    <div class="meth-card accent-good">'
                '      <div class="meth-card-head">'
                '        <span class="meth-card-title">Obras e Orçamento</span>'
                '        <span class="meth-tag green">Engenharia</span>'
                '      </div>'
                '      <div class="meth-card-desc">'
                '        Fornece lastro técnico auditado para notas técnicas, radares, iluminação e travessias elevadas '
                '        nos perfis e regiões de maior letalidade.'
                '      </div>'
                '    </div>'
                '    <div class="meth-card accent-danger">'
                '      <div class="meth-card-head">'
                '        <span class="meth-card-title">Campanhas Direcionadas</span>'
                '        <span class="meth-tag red">Educação</span>'
                '      </div>'
                '      <div class="meth-card-desc">'
                '        Troca ações genéricas por foco direto nos cenários de maior gravidade real '
                '        (motociclistas à noite, travessias de pedestres e Zona Sul).'
                '      </div>'
                '    </div>'
                '  </div>'
                '</div>',
                unsafe_allow_html=True,
            )

        # ---------- Seção Metodológica Unificada + Monitoramento ----------

        pr_sub = (
            f"{fmt_dec(pr_logit / prev_logit, 2)}x acima do acaso"
            if prev_logit
            else "base desbalanceada"
        )
        base_sub_logit = (
            f"acidentes em {fmt_int(n_clusters_logit)} clusters de via"
            if n_clusters_logit
            else "acidentes válidos"
        )
        texto_cluster_lead = (
            f" com <strong>erros-padrão robustos clusterizados por logradouro</strong> "
            f"({fmt_int(n_clusters_logit)} clusters) para corrigir a correlação entre sinistros ocorridos na mesma via,"
            if n_clusters_logit
            else ""
        )
        with st.expander("Seção Metodológica - Regressão Logística, Referências e Auditoria", expanded=False):
            st.markdown(
                f'<div class="meth-wrap">'
                f'  <div class="meth-lead">'
                f'    Esta aba utiliza uma <strong>Regressão Logística clássica</strong> (estatística inferencial via '
                f'    <code>statsmodels</code>, por Máxima Verossimilhança pura e sem regularização){texto_cluster_lead} '
                f'    sobre todo o histórico consolidado para isolar o efeito líquido de cada fator sobre a chance de um '
                f'    acidente resultar em <strong>vítima grave ou fatal</strong>.'
                f'  </div>'
                f'  <div class="meth-subtitle first">1. Como interpretar o Forest Plot e o Simulador</div>'
                f'  <div class="meth-grid">'
                f'    <div class="meth-card">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">OR, Efeito Marginal (AME) e PAF</span>'
                f'        <span class="meth-tag">Magnitude</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        O <span class="meth-pill">OR</span> mede a razão de chances p/(1-p); o '
                f'        <span class="meth-pill">AME</span> mede o impacto médio individual em p.p.; e a '
                f'        <span class="meth-pill">PAF</span> (Greenland &amp; Drescher) combina risco e frequência para '
                f'        mostrar o peso real de cada fator nos graves/fatais da cidade (fatores se sobrepõem e não somam 100%).'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-slate">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Efeito isolado (ceteris paribus)</span>'
                f'        <span class="meth-tag slate">Controle</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Cada fator é medido comparando acidentes equivalentes em tipo, veículos, horário, dia, região e ano. '
                f'        Por isso, <span class="meth-pill">Automóvel</span> neutro não significa que carro é seguro - '
                f'        apenas que não adiciona risco extra além das demais variáveis.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-good">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Largura da barra (IC 95%)</span>'
                f'        <span class="meth-tag green">Incerteza</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        As barras horizontais e o <span class="meth-pill">IC 95%</span> do Simulador usam erros-padrão '
                f'        clusterizados por logradouro (via matriz de covariância). Categorias com menor volume '
                f'        (como <span class="meth-pill">Patinete</span>) exibem faixas mais largas, refletindo maior incerteza.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-danger">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Estatística Inferencial</span>'
                f'        <span class="meth-tag red">Validado OOT</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Modelo estatístico para explicar fatores e estratificar perfis de risco - não um classificador de '
                f'        Machine Learning para prever acidentes individuais. Auditado fora do tempo '
                f'        (<span class="meth-pill">2021-2025 → 2026</span>; ROC-AUC 0,854, PR-AUC 0,269, Brier Skill +12,3%), '
                f'        confirmando boa calibração das taxas médias por perfil e estabilidade frente a modelos caixa-preta.'
                f'      </div>'
                f'    </div>'
                f'  </div>'
                f'  <div class="meth-subtitle">2. Por que Colisão, 12h-18h, Centro e Automóvel são a referência (1,0x)</div>'
                f'  <div class="meth-lead">'
                f'    Na Regressão Logística, uma categoria de cada grupo precisa ficar como <strong>régua de comparação (1,0x)</strong> '
                f'    para evitar multicolinearidade perfeita. A escolha prioriza <strong>estabilidade estatística</strong> '
                f'    (categorias numerosas) e <strong>clareza de negócio</strong> (cenário mais comum no trânsito).'
                f'  </div>'
                f'  <div class="meth-grid">'
                f'    <div class="meth-card">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Colisão</span>'
                f'        <span class="meth-tag">Tipo</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Tipo mais frequente na base (~42% das ocorrências) e de severidade moderada, garantindo '
                f'        erros-padrão estáveis e comparação intuitiva frente a atropelamentos e quedas.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-slate">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Tarde/Pico (12h-18h)</span>'
                f'        <span class="meth-tag slate">Turno</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Concentra o maior volume diurno e o pico de congestionamento, destacando com clareza '
                f'        o salto de severidade na Noite (19h-23h) e na Madrugada (00h-05h).'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-good">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Centro</span>'
                f'        <span class="meth-tag green">Região</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Âncora geográfica de tráfego denso e menor velocidade média, permitindo medir o risco '
                f'        extra de corredores periféricos como a Zona Sul.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-danger">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Automóvel</span>'
                f'        <span class="meth-tag red">Simulador</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Entra como variável própria no modelo (efeito neutro de 1,00x) e serve de cenário-base '
                f'        no simulador por representar a ocorrência mais típica do cotidiano.'
                f'      </div>'
                f'    </div>'
                f'  </div>'
                f'  <div class="meth-note">'
                f'    <strong>Nota técnica:</strong> alterar a categoria de referência não muda a qualidade do modelo '
                f'    (ROC-AUC, PR-AUC) nem a gravidade esperada (%) no simulador - muda apenas o ponto zero (1,0x) da régua de comparação.<br>'
                f'    <strong>Auditoria de dados (2025):</strong> a partir de 2025 houve mudança de critério de tipificação '
                f'    na EPTC entre <em>Colisão</em> (mais sinistros leves) e <em>Abalroamento</em> (maior concentração de graves), '
                f'    monitorada no histórico de execuções abaixo.<br>'
                f'    <strong>Variáveis climáticas (teste de robustez):</strong> precipitação horária (ECMWF IFS ~9 km) e '
                f'    luminosidade astronômica foram testadas fora do tempo (2021-2025 → 2026) e mantidas fora da especificação '
                f'    oficial por parcimônia - sem ganho preditivo relevante (PR-AUC e Brier estáveis, piora de BIC e variação '
                f'    &lt; 0,4% nos fatores principais), permanecendo como lente exploratória na <em>Visão Geral</em>.'
                f'  </div>'
                f'  <div class="meth-subtitle">3. Selo de Auditoria do Modelo Atual</div>'
                f'  <div class="meth-strip">'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Base Consolidada</div>'
                f'      <div class="meth-stat-value">{fmt_int(n_obs_logit)}</div>'
                f'      <div class="meth-stat-sub">{base_sub_logit}</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">ROC-AUC</div>'
                f'      <div class="meth-stat-value">{fmt_dec(roc_logit, 3)}</div>'
                f'      <div class="meth-stat-sub">capacidade discriminatória</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">PR-AUC</div>'
                f'      <div class="meth-stat-value">{fmt_dec(pr_logit, 3)}</div>'
                f'      <div class="meth-stat-sub">{pr_sub}</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Pseudo-R²</div>'
                f'      <div class="meth-stat-value">{fmt_dec(r2_logit, 3)}</div>'
                f'      <div class="meth-stat-sub">McFadden</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Última Atualização</div>'
                f'      <div class="meth-stat-value">{att_logit}</div>'
                f'      <div class="meth-stat-sub">pipeline automatizado</div>'
                f'    </div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        with st.expander("Monitoramento do Modelo - Histórico de Execuções do Pipeline", expanded=False):
            if df_logit_hist.empty:
                st.info("Histórico de execuções ainda não registrado em gold.historico_metricas_logit.")
            else:
                df_hist_tab = df_logit_hist.copy()
                if "executado_em" in df_hist_tab.columns:
                    dt_col = pd.to_datetime(df_hist_tab["executado_em"], errors="coerce")
                    df_hist_tab = df_hist_tab.assign(_ord_dt=dt_col).sort_values("_ord_dt", ascending=False)
                    df_hist_tab["executado_em"] = df_hist_tab["_ord_dt"].apply(fmt_dt_br)
                    df_hist_tab = df_hist_tab.drop(columns=["_ord_dt"])

                if "prevalencia_alvo" in df_hist_tab.columns:
                    prev_num = pd.to_numeric(df_hist_tab["prevalencia_alvo"], errors="coerce")
                    if prev_num.dropna().le(1.0).all():
                        df_hist_tab["prevalencia_alvo"] = prev_num * 100.0

                mapa_colunas_hist = {
                    "executado_em": "Executado em",
                    "n_observacoes": "Base (N)",
                    "prevalencia_alvo": "Taxa Grave/Fatal (%)",
                    "roc_auc": "ROC-AUC",
                    "pr_auc": "PR-AUC",
                    "pseudo_r2": "Pseudo-R²",
                    "aic": "AIC",
                    "or_atropelamento": "OR Atropelamento",
                    "or_moto": "OR Motocicleta",
                    "or_noite": "OR Noite",
                }
                cols_presentes = [c for c in mapa_colunas_hist if c in df_hist_tab.columns]
                df_hist_view = df_hist_tab[cols_presentes].rename(columns=mapa_colunas_hist)

                qtd_exec = len(df_hist_view)
                rotulo_exec = "execução registrada" if qtd_exec == 1 else "execuções registradas"
                st.caption(f"{qtd_exec} {rotulo_exec} em gold.historico_metricas_logit (mais recente no topo).")

                show_df(
                    df_hist_view,
                    column_config={
                        "Base (N)": st.column_config.NumberColumn(format="%d"),
                        "Taxa Grave/Fatal (%)": st.column_config.NumberColumn(format="%.2f%%"),
                        "ROC-AUC": st.column_config.NumberColumn(format="%.4f"),
                        "PR-AUC": st.column_config.NumberColumn(format="%.4f"),
                        "Pseudo-R²": st.column_config.NumberColumn(format="%.4f"),
                        "AIC": st.column_config.NumberColumn(format="%.1f"),
                        "OR Atropelamento": st.column_config.NumberColumn(format="%.2fx"),
                        "OR Motocicleta": st.column_config.NumberColumn(format="%.2fx"),
                        "OR Noite": st.column_config.NumberColumn(format="%.2fx"),
                    },
                )

# ------------------------------------------------------------------------------
# ABA 3 - CORREDORES PRIORITÁRIOS
# ------------------------------------------------------------------------------
with tab_corredores:
    scope_bar(
        "Histórico Consolidado Completo",
        "Ranking Empirical Bayes e mapeamento de vias calculados sobre toda a série consolidada (não alterados pelo filtro de anos).",
        kind="fixed",
    )

    tem_eb = not df_eb.empty
    opcoes_visao = (
        ["Prioridade por Risco Real (Recomendado)", "Prioridade por Volume de Graves"]
        if tem_eb
        else ["Prioridade por Volume de Graves"]
    )
    visao_atual = st.session_state.get("visao_vias_corr", opcoes_visao[0])
    if visao_atual not in opcoes_visao:
        visao_atual = opcoes_visao[0]

    # ---------- 3 KPIs no topo (sempre acima dos filtros, nos dois modos) ----------
    if tem_eb:
        media_cidade = float(df_eb["media_cidade_pct"].iloc[0])
        n_alta = int((df_eb["prioridade"] == "Prioridade Alta").sum())
        n_total_vias = len(df_eb)
        dt_ini_eb = pd.to_datetime(df_eb["data_inicio"].iloc[0]).strftime("%m/%Y")
        dt_fim_eb = pd.to_datetime(df_eb["data_fim"].iloc[0]).strftime("%m/%Y")
        top1_eb = df_eb.iloc[0]

    df_vias_ord = df_vias.sort_values("graves_fatais", ascending=False).reset_index(drop=True)
    v1, v2, v3 = st.columns(3)
    if tem_eb and "Risco Real" in visao_atual:
        with v1:
            kpi_box(
                "Corredores de Prioridade Alta",
                fmt_int(n_alta),
                pill="Risco confirmado",
                pill_class="pill-red",
                sub=f"de {fmt_int(n_total_vias)} vias avaliadas",
                accent="danger",
            )
        with v2:
            kpi_box(
                "Via #1 em Prioridade",
                top1_eb["via_label"],
                pill=f"{fmt_dec(top1_eb['fator_media'], 1)}x a média",
                pill_class="pill-red",
                sub=f"{fmt_int(top1_eb['k_graves_fatais'])} graves/fatais em {fmt_int(top1_eb['n_sinistros'])}",
                accent="amber",
                text_value=True,
            )
        with v3:
            kpi_box(
                "Média de Referência da Cidade",
                f"{fmt_dec(media_cidade, 2)}%",
                pill=f"{dt_ini_eb} - {dt_fim_eb}",
                pill_class="pill-blue",
                sub="base consolidada (sem 60d)",
                accent="primary",
            )
    elif not df_vias_ord.empty:
        top1_v = df_vias_ord.iloc[0]
        tot_graves_vias = int(df_vias_ord["graves_fatais"].sum())
        top_n_atual = int(st.session_state.get("top_n_vias_corr", 15))
        graves_top_n = int(df_vias_ord.head(top_n_atual)["graves_fatais"].sum())
        pct_conc = 100.0 * safe_div(graves_top_n, tot_graves_vias)
        with v1:
            kpi_box(
                "Via #1 em Volume de Graves",
                top1_v["via_label"],
                pill=f"{fmt_int(top1_v['graves_fatais'])} graves/fatais",
                pill_class="pill-red",
                sub=f"{fmt_int(top1_v['total_mortes'])} óbitos no histórico",
                accent="danger",
                text_value=True,
            )
        with v2:
            kpi_box(
                f"Concentração no Top {top_n_atual}",
                f"{fmt_dec(pct_conc, 1)}%",
                pill=f"{fmt_int(graves_top_n)} casos",
                pill_class="pill-amber",
                sub=f"de {fmt_int(tot_graves_vias)} graves/fatais mapeados",
                accent="amber",
            )
        with v3:
            kpi_box(
                "Total de Vias Mapeadas",
                fmt_int(len(df_vias_ord)),
                pill=f"{fmt_int(df_vias_ord['total_acidentes'].sum())} sinistros",
                pill_class="pill-blue",
                sub="base consolidada (sem 60d)",
                accent="primary",
            )

    with st.container(border=True):
        col_ctrl1, col_ctrl2 = st.columns([2.2, 1])
        with col_ctrl1:
            visao_vias = st.radio(
                "Critério de priorização",
                options=opcoes_visao,
                horizontal=True,
                key="visao_vias_corr",
            )
        with col_ctrl2:
            top_n = st.selectbox(
                "Exibir no gráfico e mapa",
                options=[10, 15, 20],
                index=1,
                format_func=lambda x: f"Top {x} vias",
                key="top_n_vias_corr",
            )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    if tem_eb and "Risco Real" in visao_vias:
        df_top = df_eb.head(top_n).copy()
        col_bar, col_map = st.columns([1.2, 1])

        with col_bar:
            with bordered_card():
                card_head(
                    f"Top {top_n} corredores prioritários",
                    "Barra forte = risco mínimo confirmado (define a ordem) • Barra clara = risco estimado",
                )
                df_plot = df_top.iloc[::-1].copy()
                df_plot["label"] = [
                    f"<b>#{int(r)}</b> {v} <span style='color:#94A3B8'>({fmt_int(n)})</span>"
                    for r, v, n in zip(
                        df_plot["ranking_conservador"],
                        df_plot["via_label"],
                        df_plot["n_sinistros"],
                    )
                ]

                is_alta = df_plot["prioridade"] == "Prioridade Alta"
                cor_base = np.where(is_alta, COLORS["danger_soft"], "#E2E8F0")
                cor_piso = np.where(is_alta, COLORS["danger"], "#64748B")

                fig_rank = go.Figure()

                fig_rank.add_vrect(
                    x0=0,
                    x1=media_cidade,
                    fillcolor="#F1F5F9",
                    opacity=0.85,
                    layer="below",
                    line_width=0,
                )

                fig_rank.add_trace(
                    go.Bar(
                        x=df_plot["risco_estimado_pct"],
                        y=df_plot["label"],
                        orientation="h",
                        name="Risco estimado",
                        marker=dict(color=cor_base, line=dict(width=0)),
                        text=[
                            f"<b>{fmt_dec(v, 1)}%</b> · {fmt_dec(f, 1)}x"
                            for v, f in zip(df_plot["risco_estimado_pct"], df_plot["fator_media"])
                        ],
                        textposition="outside",
                        textfont=dict(size=11, color=COLORS["text"]),
                        cliponaxis=False,
                        customdata=df_plot[
                            [
                                "via_label",
                                "piso_risco_pct",
                                "k_graves_fatais",
                                "n_sinistros",
                                "total_mortes",
                                "evidencia",
                            ]
                        ].values,
                        hovertemplate=(
                            "<b>%{customdata[0]}</b><br>"
                            "Risco estimado: <b>%{x:.1f}%</b><br>"
                            "Risco mínimo confirmado: <b>%{customdata[1]:.1f}%</b><br>"
                            "Graves/Fatais: %{customdata[2]:.0f} de %{customdata[3]:.0f} acidentes<br>"
                            "Óbitos registrados: %{customdata[4]:.0f}<br>"
                            "Evidência histórica: %{customdata[5]}"
                            "<extra></extra>"
                        ),
                    )
                )

                fig_rank.add_trace(
                    go.Bar(
                        x=df_plot["piso_risco_pct"],
                        y=df_plot["label"],
                        orientation="h",
                        name="Risco mínimo confirmado",
                        marker=dict(color=cor_piso, line=dict(width=0)),
                        hoverinfo="skip",
                    )
                )

                fig_rank.add_vline(
                    x=media_cidade,
                    line_dash="dash",
                    line_color=COLORS["ink"],
                    line_width=1.25,
                    annotation_text=f"Média POA ({fmt_dec(media_cidade, 1)}%)",
                    annotation_position="top right",
                    annotation_font=dict(size=11, color=COLORS["ink"]),
                )

                altura_rank = max(480, top_n * 30 + 60)
                style_fig(fig_rank, height=altura_rank, legend_top=True, margin=dict(l=4, r=18, t=38, b=6))
                fig_rank.update_layout(barmode="overlay", bargap=0.34)
                fig_rank.update_xaxes(
                    range=[0, float(df_plot["risco_estimado_pct"].max()) * 1.32],
                    showticklabels=False,
                    showgrid=False,
                    showline=False,
                )
                fig_rank.update_yaxes(
                    automargin=True,
                    showgrid=False,
                    tickfont=dict(size=11.5, color=COLORS["ink"]),
                )
                show_chart(fig_rank)

        with col_map:
            with bordered_card():
                card_head("Localização dos corredores", "Tamanho = volume de graves/fatais • Cor = risco estimado (%)")
                df_mapa = df_top.dropna(subset=["lat_media", "lon_media"])
                if not df_mapa.empty:
                    fig_map = mapa_vias(
                        df_mapa,
                        lat="lat_media",
                        lon="lon_media",
                        size="k_graves_fatais",
                        color="risco_estimado_pct",
                        hover_name="via_label",
                        hover_data={
                            "n_sinistros": True,
                            "k_graves_fatais": True,
                            "total_mortes": True,
                            "risco_estimado_pct": ":.1f",
                            "lat_media": False,
                            "lon_media": False,
                        },
                        height=altura_rank,
                    )
                    show_chart(fig_map)
                else:
                    st.info("Coordenadas não disponíveis para este recorte.")

        df_alta = df_eb[df_eb["prioridade"] == "Prioridade Alta"].head(3)
        if n_alta > 0 and not df_alta.empty:
            nomes = join_pt([f"<strong>{v}</strong>" for v in df_alta["via_label"]])
            callout(
                f"<strong>Recomendação prática:</strong> {fmt_int(n_alta)} vias estão em <strong>Prioridade Alta</strong>, "
                f"lideradas por {nomes}. Todas apresentam evidência consistente de gravidade acima da média de "
                f"Porto Alegre ({fmt_dec(media_cidade, 1)}%), sendo candidatas diretas a fiscalização eletrônica e "
                f"intervenções viárias.",
                alert=True,
            )

        with st.container(border=True):
            card_head("Consultar logradouro", "Pesquise qualquer rua ou filtre pelo nível de prioridade")
            f1, f2 = st.columns([1.2, 1])
            with f1:
                busca = st.text_input(
                    "Buscar rua ou avenida",
                    placeholder="Ex.: Protasio Alves, Edgar Pires, Lami...",
                )
            with f2:
                filtro_prio = st.multiselect(
                    "Nível de prioridade",
                    options=["Prioridade Alta", "Monitoramento", "Baixa Severidade"],
                    default=["Prioridade Alta"],
                )

            df_cons = df_eb.copy()
            if busca.strip():
                termo = busca.strip()
                df_cons = df_cons[
                    df_cons["logradouro_1"].str.contains(termo, case=False, na=False, regex=False)
                    | df_cons["via_label"].str.contains(termo, case=False, na=False, regex=False)
                ]
            elif filtro_prio:
                df_cons = df_cons[df_cons["prioridade"].isin(filtro_prio)]

            df_view = df_cons[
                [
                    "ranking_conservador",
                    "via_label",
                    "prioridade",
                    "n_sinistros",
                    "k_graves_fatais",
                    "total_mortes",
                    "risco_estimado_pct",
                    "fator_media",
                    "evidencia",
                ]
            ].rename(
                columns={
                    "ranking_conservador": "#",
                    "via_label": "Logradouro",
                    "prioridade": "Prioridade",
                    "n_sinistros": "Acidentes",
                    "k_graves_fatais": "Graves/Fatais",
                    "total_mortes": "Óbitos",
                    "risco_estimado_pct": "Risco Estimado (%)",
                    "fator_media": "Vs. Média POA",
                    "evidencia": "Evidência Histórica",
                }
            )

            if df_view.empty:
                st.info("Nenhuma via encontrada para o filtro informado.")
            else:
                show_df(
                    df_view,
                    column_config={
                        "#": st.column_config.NumberColumn(format="%d", width="small"),
                        "Acidentes": st.column_config.NumberColumn(format="%d"),
                        "Graves/Fatais": st.column_config.NumberColumn(format="%d"),
                        "Óbitos": st.column_config.NumberColumn(format="%d"),
                        "Risco Estimado (%)": st.column_config.ProgressColumn(
                            "Risco Estimado (%)",
                            format="%.1f%%",
                            min_value=0,
                            max_value=float(df_eb["risco_estimado_pct"].max() or 1),
                        ),
                        "Vs. Média POA": st.column_config.NumberColumn(format="%.1fx"),
                    },
                )

        # ---------- Seção Metodológica Unificada (Empirical Bayes) ----------
        st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)
        with st.expander("Seção Metodológica - Índice Empirical Bayes e Evidência Histórica", expanded=False):
            st.markdown(
                f'<div class="meth-wrap">'
                f'  <div class="meth-lead">'
                f'    O ranking de corredores utiliza modelagem hierárquica <strong>Empirical Bayes (Beta-Binomial)</strong> '
                f'    para separar vias com severidade estruturalmente alta de distorções causadas por amostras pequenas '
                f'    (como uma rua com apenas 1 acidente grave em 1 ocorrência total).'
                f'  </div>'
                f'  <div class="meth-subtitle first">1. Como o índice e a classificação funcionam</div>'
                f'  <div class="meth-grid">'
                f'    <div class="meth-card">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Ajuste Empirical Bayes (Shrinkage)</span>'
                f'        <span class="meth-tag">Estabilização</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Para evitar que taxas brutas extremas (como <span class="meth-pill">1/1 = 100%</span>) dominem o topo, '
                f'        a taxa de cada via é ponderada entre seus dados próprios e a média geral de Porto Alegre '
                f'        (<span class="meth-pill">{fmt_dec(media_cidade, 2)}%</span>). Quanto mais acidentes a via acumula, '
                f'        maior o peso de sua própria taxa.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-slate">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Risco mínimo confirmado (Ordenação)</span>'
                f'        <span class="meth-tag slate">Critério</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Corresponde ao limite inferior do intervalo de credibilidade de 95% (97,5% de confiança de que o risco '
                f'        real da via supera esse piso). Ordenar pelo piso garante que o topo combine gravidade elevada e volume '
                f'        suficiente de evidências.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-good">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Faixas de Prioridade</span>'
                f'        <span class="meth-tag green">Decisão</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        <span class="meth-pill">Prioridade Alta</span> marca vias cujo risco mínimo confirmado supera a '
                f'        média da cidade. <span class="meth-pill">Monitoramento</span> indica vias compatíveis com a média '
                f'        ou ainda com amostra em consolidação, e <span class="meth-pill">Baixa Severidade</span> fica abaixo.'
                f'      </div>'
                f'    </div>'
                f'    <div class="meth-card accent-danger">'
                f'      <div class="meth-card-head">'
                f'        <span class="meth-card-title">Evidência Histórica</span>'
                f'        <span class="meth-tag red">Volume</span>'
                f'      </div>'
                f'      <div class="meth-card-desc">'
                f'        Traduz o peso dos dados próprios da via na estimativa final: '
                f'        <span class="meth-pill">Alta</span> (peso ≥ 75%), '
                f'        <span class="meth-pill">Média</span> (40% a 74%) ou '
                f'        <span class="meth-pill">Inicial</span> (&lt; 40%, fortemente ancorada na média da cidade).'
                f'      </div>'
                f'    </div>'
                f'  </div>'
                f'  <div class="meth-note">'
                f'    <strong>Nota prática:</strong> use <em>Prioridade por Risco Real</em> para identificar vias onde a '
                f'    chance de gravidade por ocorrência é comprovadamente alta, e <em>Prioridade por Volume de Graves</em> '
                f'    para mapear grandes arteriais que concentram o maior número absoluto de vítimas.'
                f'  </div>'
                f'  <div class="meth-subtitle">2. Parâmetros da Base Consolidada Atual</div>'
                f'  <div class="meth-strip">'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Vias Avaliadas</div>'
                f'      <div class="meth-stat-value">{fmt_int(n_total_vias)}</div>'
                f'      <div class="meth-stat-sub">logradouros consolidados</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Prioridade Alta</div>'
                f'      <div class="meth-stat-value">{fmt_int(n_alta)}</div>'
                f'      <div class="meth-stat-sub">risco confirmado &gt; média</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Média da Cidade (Prior)</div>'
                f'      <div class="meth-stat-value">{fmt_dec(media_cidade, 2)}%</div>'
                f'      <div class="meth-stat-sub">taxa base de graves/fatais</div>'
                f'    </div>'
                f'    <div class="meth-stat">'
                f'      <div class="meth-stat-label">Janela Consolidada</div>'
                f'      <div class="meth-stat-value">{dt_ini_eb} - {dt_fim_eb}</div>'
                f'      <div class="meth-stat-sub">exclui últimos 60 dias</div>'
                f'    </div>'
                f'  </div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    else:
        df_vias_vol = df_vias.sort_values("graves_fatais", ascending=False).head(top_n).copy().reset_index(drop=True)
        df_vias_vol["pos"] = df_vias_vol.index + 1
        altura_vol = max(480, top_n * 30 + 60)

        col_esq, col_dir = st.columns([1.2, 1])

        with col_esq:
            with bordered_card():
                card_head(f"Top {top_n} vias por volume de graves/fatais", "Cor indica a taxa percentual de gravidade da via")
                df_vol_plot = df_vias_vol.iloc[::-1].copy()
                df_vol_plot["label"] = [
                    f"<b>#{int(r)}</b> {v}" for r, v in zip(df_vol_plot["pos"], df_vol_plot["via_label"])
                ]

                fig_vol_vias = px.bar(
                    df_vol_plot,
                    x="graves_fatais",
                    y="label",
                    orientation="h",
                    color="pct_grave_fatal",
                    text="graves_fatais",
                    color_continuous_scale=SCALE_RED,
                    hover_data=["total_acidentes", "total_mortes", "pct_grave_fatal"],
                    labels={
                        "label": "",
                        "graves_fatais": "Graves/Fatais",
                        "pct_grave_fatal": "Taxa (%)",
                        "total_acidentes": "Total",
                        "total_mortes": "Óbitos",
                    },
                )
                fig_vol_vias.update_traces(
                    texttemplate="<b>%{text:,.0f}</b>",
                    textposition="outside",
                    textfont=dict(size=11, color=COLORS["text"]),
                    cliponaxis=False,
                )
                style_fig(fig_vol_vias, height=altura_vol, margin=dict(l=4, r=18, t=12, b=6))
                fig_vol_vias.update_layout(coloraxis_showscale=False, bargap=0.34)
                fig_vol_vias.update_xaxes(
                    range=[0, float(df_vias_vol["graves_fatais"].max()) * 1.2],
                    showticklabels=False,
                    showgrid=False,
                    showline=False,
                )
                fig_vol_vias.update_yaxes(
                    automargin=True,
                    showgrid=False,
                    tickfont=dict(size=11.5, color=COLORS["ink"]),
                )
                show_chart(fig_vol_vias)

        with col_dir:
            with bordered_card():
                card_head("Distribuição espacial", "Tamanho = volume de graves/fatais • Cor = taxa de gravidade (%)")
                df_mapa = df_vias_vol.dropna(subset=["lat_media", "lon_media"])
                if not df_mapa.empty:
                    fig_map = mapa_vias(
                        df_mapa,
                        lat="lat_media",
                        lon="lon_media",
                        size="graves_fatais",
                        color="pct_grave_fatal",
                        hover_name="via_label",
                        hover_data={
                            "total_acidentes": True,
                            "graves_fatais": True,
                            "total_mortes": True,
                            "lat_media": False,
                            "lon_media": False,
                        },
                        height=altura_vol,
                    )
                    show_chart(fig_map)
                else:
                    st.info("Coordenadas não disponíveis.")

        top_v = df_vias_vol.iloc[0]
        callout(
            f"<strong>Foco em escala:</strong> <strong>{top_v['via_label']}</strong> lidera em número absoluto de "
            f"ocorrências graves/fatais ({fmt_int(top_v['graves_fatais'])} em {fmt_int(top_v['total_acidentes'])} "
            f"acidentes e {fmt_int(top_v['total_mortes'])} óbitos). Grandes arteriais concentram o maior número total "
            f"de vítimas mesmo quando a taxa percentual é moderada."
        )

# ------------------------------------------------------------------------------
# ABA 4 - HORÁRIOS DE AÇÃO
# ------------------------------------------------------------------------------
with tab_horarios:
    scope_bar(
        f"Recorte Ativo: {periodo_str}",
        "Atualizado dinamicamente pelo filtro de anos na barra lateral (base consolidada, sem últimos 60 dias).",
        kind="dynamic",
    )
    df_hora_f = df_hora[(df_hora["ano"] >= ano_ini) & (df_hora["ano"] <= ano_fim)].copy()
    n_anos_hora = max(1, ano_fim - ano_ini + 1)

    if df_hora_f.empty:
        st.warning(f"Sem registros consolidados de horários para o período {periodo_str}.")
    else:
        df_hora_agg = (
            df_hora_f.groupby(["num_dia", "dia_semana", "hora_int", "is_noturno"], as_index=False)
            .agg(
                total_acidentes=("total_acidentes", "sum"),
                graves_fatais=("graves_fatais", "sum"),
            )
            .sort_values(["num_dia", "hora_int"])
        )
        df_hora_agg["pct_grave_fatal"] = (
            100.0
            * df_hora_agg["graves_fatais"]
            / df_hora_agg["total_acidentes"].where(df_hora_agg["total_acidentes"] > 0)
        ).round(2)

        diurno = df_hora_agg[~df_hora_agg["is_noturno"]]
        noturno = df_hora_agg[df_hora_agg["is_noturno"]]

        vol_diurno = int(diurno["total_acidentes"].sum())
        vol_noturno = int(noturno["total_acidentes"].sum())
        taxa_diurna = 100.0 * safe_div(diurno["graves_fatais"].sum(), vol_diurno)
        taxa_noturna = 100.0 * safe_div(noturno["graves_fatais"].sum(), vol_noturno)
        fator_noturno = safe_div(taxa_noturna, taxa_diurna)

        k1, k2, k3 = st.columns(3)
        with k1:
            kpi_box(
                "Gravidade Diurna",
                f"{fmt_dec(taxa_diurna, 2)}%",
                pill=f"{fmt_int(vol_diurno)} acidentes",
                pill_class="pill-blue",
                sub="maior volume, menor severidade",
                accent="primary",
            )
        with k2:
            diff_not = taxa_noturna - taxa_diurna
            sinal_not = "+" if diff_not >= 0 else "-"
            kpi_box(
                "Gravidade Noturna",
                f"{fmt_dec(taxa_noturna, 2)}%",
                pill=f"{sinal_not}{fmt_dec(abs(diff_not), 2)} p.p.",
                pill_class="pill-red",
                sub=f"{fmt_int(vol_noturno)} acidentes no período",
                accent="danger",
            )
        with k3:
            kpi_box(
                "Risco Relativo Noturno",
                f"{fmt_dec(fator_noturno, 2)}x",
                pill="Foco de blitz",
                pill_class="pill-amber",
                sub="chance maior à noite vs. dia",
                accent="amber",
            )

        MIN_N = 30 if n_anos_hora >= 3 else (15 if n_anos_hora == 2 else 10)
        horas_noturnas = set(df_hora_agg.loc[df_hora_agg["is_noturno"], "hora_int"].astype(int))
        por_hora = (
            df_hora_agg.groupby("hora_int", as_index=False)
            .agg(total=("total_acidentes", "sum"), graves=("graves_fatais", "sum"))
            .sort_values("hora_int")
        )
        por_hora["hora_int"] = por_hora["hora_int"].astype(int)
        por_hora["taxa"] = 100.0 * por_hora["graves"] / por_hora["total"].where(por_hora["total"] > 0)
        por_hora["noturno"] = por_hora["hora_int"].isin(horas_noturnas)
        por_hora_ok = por_hora[por_hora["total"] >= MIN_N].dropna(subset=["taxa"])

        with st.container(border=True):
            card_head(
                "Perfil por hora do dia",
                "Barras escuras = período noturno • Linha vermelha = % de acidentes graves ou fatais",
            )
            fig_perfil = make_subplots(specs=[[{"secondary_y": True}]])
            fig_perfil.add_trace(
                go.Bar(
                    x=por_hora["hora_int"],
                    y=por_hora["total"],
                    name="Acidentes",
                    marker_color=np.where(por_hora["noturno"], COLORS["ink"], COLORS["primary_soft"]),
                    hovertemplate="%{x}h • %{y:,.0f} acidentes<extra></extra>",
                ),
                secondary_y=False,
            )
            fig_perfil.add_trace(
                go.Scatter(
                    x=por_hora["hora_int"],
                    y=por_hora["taxa"].where(por_hora["total"] >= MIN_N),
                    name="% graves/fatais",
                    mode="lines+markers",
                    line=dict(color=COLORS["danger"], width=2.6),
                    marker=dict(size=6, color=COLORS["danger"]),
                    connectgaps=False,
                    hovertemplate="%{x}h • %{y:.2f}% graves/fatais<extra></extra>",
                ),
                secondary_y=True,
            )
            style_fig(fig_perfil, height=280, legend_top=True)
            fig_perfil.update_layout(hovermode="x unified", bargap=0.22)
            fig_perfil.update_xaxes(dtick=2, ticksuffix="h")
            fig_perfil.update_yaxes(secondary_y=False, rangemode="tozero")
            fig_perfil.update_yaxes(secondary_y=True, ticksuffix="%", showgrid=False, rangemode="tozero")
            show_chart(fig_perfil)

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

        ordem_dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
        piv_vol = df_hora_agg.pivot(index="dia_semana", columns="hora_int", values="total_acidentes").reindex(ordem_dias)
        piv_grav = df_hora_agg.pivot(index="dia_semana", columns="hora_int", values="pct_grave_fatal").reindex(ordem_dias)
        piv_grav_mask = piv_grav.where(piv_vol >= MIN_N)

        col_h1, col_h2 = st.columns(2)

        with col_h1:
            with bordered_card():
                card_head("Onde está o volume", "Acidentes acumulados por dia da semana e hora")
                fig_vol = px.imshow(
                    piv_vol,
                    color_continuous_scale=SCALE_BLUE,
                    zmin=0,
                    labels=dict(x="", y="", color=""),
                    aspect="auto",
                )
                fig_vol.update_traces(
                    xgap=2,
                    ygap=2,
                    hovertemplate="%{y} às %{x}h<br>%{z:,.0f} acidentes<extra></extra>",
                )
                style_fig(fig_vol, height=300, margin=dict(l=8, r=8, t=8, b=24))
                fig_vol.update_xaxes(dtick=2, ticksuffix="h")
                fig_vol.update_yaxes(showgrid=False)
                fig_vol.update_layout(coloraxis_colorbar=dict(thickness=10, len=0.88, title=""))
                show_chart(fig_vol)

        with col_h2:
            with bordered_card():
                card_head("Onde está a gravidade", f"% graves/fatais • células com menos de {MIN_N} casos ocultas")
                fig_grav = px.imshow(
                    piv_grav_mask,
                    color_continuous_scale=SCALE_RED,
                    zmin=0,
                    labels=dict(x="", y="", color=""),
                    aspect="auto",
                )
                fig_grav.update_traces(
                    xgap=2,
                    ygap=2,
                    hovertemplate="%{y} às %{x}h<br>%{z:.2f}% graves/fatais<extra></extra>",
                )
                style_fig(fig_grav, height=300, margin=dict(l=8, r=8, t=8, b=24))
                fig_grav.update_xaxes(dtick=2, ticksuffix="h")
                fig_grav.update_yaxes(showgrid=False)
                fig_grav.update_layout(coloraxis_colorbar=dict(thickness=10, len=0.88, ticksuffix="%", title=""))
                show_chart(fig_grav)

        if not por_hora.empty and not por_hora_ok.empty:
            h_vol = por_hora.loc[por_hora["total"].idxmax()]
            h_risco = por_hora_ok.loc[por_hora_ok["taxa"].idxmax()]
            risco_noturno = bool(h_risco["noturno"])
            coincide = int(h_vol["hora_int"]) == int(h_risco["hora_int"])

            if coincide:
                acao = "Volume e severidade coincidem no mesmo horário, permitindo uma única janela de atuação."
            elif risco_noturno:
                acao = (
                    "Gestão de fluidez deve concentrar-se no horário comercial; fiscalização de velocidade e blitz "
                    "precisam priorizar o período noturno."
                )
            else:
                acao = "A hora mais grave não é noturna, exigindo cobertura também nessa janela."

            callout(
                f"<strong>Direcionamento de escala:</strong> o pico de volume ocorre às "
                f"<strong>{int(h_vol['hora_int']):02d}h</strong> ({fmt_int(h_vol['total'])} acidentes), enquanto o pico "
                f"de severidade acontece às <strong>{int(h_risco['hora_int']):02d}h</strong> "
                f"({fmt_dec(h_risco['taxa'], 2)}% graves/fatais). {acao}",
                alert=risco_noturno and not coincide,
            )

# ------------------------------------------------------------------------------
# ABA 5 - PERFIL DAS VÍTIMAS
# ------------------------------------------------------------------------------
with tab_vitimas:
    scope_bar(
        f"Recorte Ativo: {periodo_str}",
        "Atualizado dinamicamente pelo filtro de anos na barra lateral (base consolidada, sem últimos 60 dias).",
        kind="dynamic",
    )
    df_vit_periodo = df_vit[(df_vit["ano"] >= ano_ini) & (df_vit["ano"] <= ano_fim)].copy()
    papeis_validos = [str(p) for p in sorted(df_vit["papel_vitima"].dropna().unique())]
    default_papeis = [p for p in papeis_validos if p != "Não informado"]
    papeis_atual = st.session_state.get("papeis_vitima_sel", default_papeis)

    df_vit_kpi_f = df_vit_periodo[
        (df_vit_periodo["papel_vitima"].isin(papeis_atual))
        & (df_vit_periodo["sexo"].isin(["Masculino", "Feminino"]))
    ].copy()

    if not df_vit_kpi_f.empty:
        total_vit_f = int(df_vit_kpi_f["total_vitimas"].sum())
        total_vit_grav = int(df_vit_kpi_f["em_acidente_grave_fatal"].sum())
        taxa_vit_grav = 100.0 * safe_div(total_vit_grav, total_vit_f)
        vit_masc = int(df_vit_kpi_f.loc[df_vit_kpi_f["sexo"] == "Masculino", "total_vitimas"].sum())
        pct_masc = 100.0 * safe_div(vit_masc, total_vit_f)

        df_faixa_kpi = (
            df_vit_kpi_f.groupby("faixa_etaria", as_index=False)
            .agg(v=("total_vitimas", "sum"), g=("em_acidente_grave_fatal", "sum"))
        )
        df_faixa_kpi["taxa"] = 100.0 * df_faixa_kpi["g"] / df_faixa_kpi["v"].where(df_faixa_kpi["v"] > 0)
        faixa_top_vuln = df_faixa_kpi.dropna(subset=["taxa"]).sort_values("taxa", ascending=False).iloc[0]
        faixa_lbl = str(faixa_top_vuln["faixa_etaria"]).replace(" A ", " a ").replace(" +", "+")

        df_papel_kpi = (
            df_vit_kpi_f.groupby("papel_vitima", as_index=False)
            .agg(v=("total_vitimas", "sum"), g=("em_acidente_grave_fatal", "sum"))
        )
        df_papel_kpi["taxa"] = 100.0 * df_papel_kpi["g"] / df_papel_kpi["v"].where(df_papel_kpi["v"] > 0)
        papel_top_sev = df_papel_kpi.dropna(subset=["taxa"]).sort_values("taxa", ascending=False).iloc[0]

        vk1, vk2, vk3 = st.columns(3)
        with vk1:
            kpi_box(
                "Total de Vítimas",
                fmt_int(total_vit_f),
                pill=f"{fmt_dec(pct_masc, 1)}% masculino",
                pill_class="pill-blue",
                sub=f"{fmt_dec(taxa_vit_grav, 1)}% em graves/fatais",
                accent="primary",
            )
        with vk2:
            kpi_box(
                "Faixa Mais Vulnerável",
                f"{faixa_lbl} anos",
                pill=f"{fmt_dec(faixa_top_vuln['taxa'], 1)}% graves/fatais",
                pill_class="pill-red",
                sub=f"{fmt_int(faixa_top_vuln['g'])} de {fmt_int(faixa_top_vuln['v'])} vítimas",
                accent="danger",
                text_value=True,
            )
        with vk3:
            kpi_box(
                "Papel Mais Severo",
                str(papel_top_sev["papel_vitima"]),
                pill=f"{fmt_dec(papel_top_sev['taxa'], 1)}% graves/fatais",
                pill_class="pill-amber",
                sub=f"{fmt_int(papel_top_sev['g'])} de {fmt_int(papel_top_sev['v'])} vítimas",
                accent="amber",
                text_value=True,
            )

    with st.container(border=True):
        papeis_sel = st.multiselect(
            "Filtrar por papel da vítima no trânsito",
            options=papeis_validos,
            default=default_papeis,
            key="papeis_vitima_sel",
        )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    df_vit_f = df_vit_periodo[
        (df_vit_periodo["papel_vitima"].isin(papeis_sel))
        & (df_vit_periodo["sexo"].isin(["Masculino", "Feminino"]))
    ].copy()

    if df_vit_f.empty:
        st.info("Selecione ao menos um papel de vítima ou ajuste o período na barra lateral para visualizar os dados.")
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
            with bordered_card():
                card_head("Volume de vítimas por faixa etária", "Total de vítimas registradas por sexo")
                fig_vol_vit = px.bar(
                    df_demo,
                    x="faixa_etaria",
                    y="total_vitimas",
                    color="sexo",
                    barmode="group",
                    category_orders={"faixa_etaria": ordem_faixas},
                    color_discrete_map=palette,
                    labels={"faixa_etaria": "", "total_vitimas": "", "sexo": ""},
                )
                fig_vol_vit.update_traces(hovertemplate="%{x}<br>%{y:,.0f} vítimas<extra>%{fullData.name}</extra>")
                style_fig(fig_vol_vit, height=360, legend_top=True)
                fig_vol_vit.update_layout(bargap=0.24)
                show_chart(fig_vol_vit)

        with col_v2:
            with bordered_card():
                card_head("Vulnerabilidade por idade", "% de vítimas envolvidas em acidentes graves ou fatais")
                fig_grav_vit = px.bar(
                    df_demo,
                    x="faixa_etaria",
                    y="pct_grave_fatal",
                    color="sexo",
                    barmode="group",
                    category_orders={"faixa_etaria": ordem_faixas},
                    color_discrete_map=palette,
                    labels={"faixa_etaria": "", "pct_grave_fatal": "", "sexo": ""},
                )
                fig_grav_vit.update_traces(
                    hovertemplate="%{x}<br>%{y:.2f}% graves/fatais<extra>%{fullData.name}</extra>"
                )
                style_fig(fig_grav_vit, height=360, legend_top=True)
                fig_grav_vit.update_layout(bargap=0.24)
                fig_grav_vit.update_yaxes(ticksuffix="%", rangemode="tozero")
                show_chart(fig_grav_vit)

        df_faixa = (
            df_demo.groupby("faixa_etaria", as_index=False)
            .agg(v=("total_vitimas", "sum"), g=("em_acidente_grave_fatal", "sum"))
        )
        df_faixa["taxa"] = 100.0 * df_faixa["g"] / df_faixa["v"].where(df_faixa["v"] > 0)
        df_faixa = df_faixa.dropna(subset=["taxa"])
        if not df_faixa.empty:
            f_vol = df_faixa.loc[df_faixa["v"].idxmax()]
            f_grav = df_faixa.loc[df_faixa["taxa"].idxmax()]
            mesma = f_vol["faixa_etaria"] == f_grav["faixa_etaria"]
            complemento = (
                f"A faixa <strong>{f_vol['faixa_etaria']}</strong> lidera tanto em volume "
                f"({fmt_int(f_vol['v'])} vítimas) quanto em gravidade ({fmt_dec(f_grav['taxa'], 1)}%)."
                if mesma
                else f"O maior volume está na faixa <strong>{f_vol['faixa_etaria']}</strong> "
                     f"({fmt_int(f_vol['v'])} vítimas), mas a maior vulnerabilidade está em "
                     f"<strong>{f_grav['faixa_etaria']}</strong> ({fmt_dec(f_grav['taxa'], 1)}% em ocorrências "
                     f"graves ou fatais)."
            )
            callout(f"<strong>Público-alvo de campanhas:</strong> {complemento}")

        with st.container(border=True):
            card_head("Resumo por papel da vítima", "Distribuição e severidade por categoria selecionada")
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

            df_papel_tab = df_papel.sort_values("total_vitimas", ascending=False).rename(
                columns={
                    "papel_vitima": "Papel",
                    "total_vitimas": "Vítimas",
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
                    "Vítimas": st.column_config.NumberColumn(format="%d"),
                    "Em Grave/Fatal": st.column_config.NumberColumn(format="%d"),
                    "Em Fatal": st.column_config.NumberColumn(format="%d"),
                },
            )