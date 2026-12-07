import streamlit as st

# ==============================================================================
# CONFIGURAÇÃO DA PÁGINA (PRIMEIRA CHAMADA STREAMLIT)
# ==============================================================================
st.set_page_config(
    page_title="EPTC | Painel de Gestão de Segurança Viária",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui.data import load_gold_data
from ui.formatters import fmt_dt_br
from ui.tabs import (
    render_corredores,
    render_fatores_risco,
    render_horarios,
    render_visao_geral,
    render_vitimas,
)
from ui.theme import MESES_MAPA, apply_styles

apply_styles()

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

with tab_geral:
    render_visao_geral(
        df_kpi_f=df_kpi_f,
        df_kpi_base=df_kpi_base,
        df_eda=df_eda,
        df_eda_clima=df_eda_clima,
        ano_ini=ano_ini,
        ano_fim=ano_fim,
        meses_sel=meses_sel,
        excluir_consolidacao=excluir_consolidacao,
        periodo_str=periodo_str,
    )

with tab_fatores:
    render_fatores_risco(
        df_logit=df_logit,
        df_logit_hist=df_logit_hist,
        df_logit_cov=df_logit_cov,
    )

with tab_corredores:
    render_corredores(
        df_eb=df_eb,
        df_vias=df_vias,
    )

with tab_horarios:
    render_horarios(
        df_hora=df_hora,
        ano_ini=ano_ini,
        ano_fim=ano_fim,
        periodo_str=periodo_str,
    )

with tab_vitimas:
    render_vitimas(
        df_vit=df_vit,
        ano_ini=ano_ini,
        ano_fim=ano_fim,
        periodo_str=periodo_str,
    )
