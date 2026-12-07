import streamlit as st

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


def apply_styles() -> None:
    """Injeta a folha de estilos customizada do painel executivo."""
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
