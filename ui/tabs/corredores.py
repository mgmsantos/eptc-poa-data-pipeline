import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ui.components import bordered_card, callout, card_head, kpi_box, mapa_vias, scope_bar, show_chart, show_df, style_fig
from ui.formatters import fmt_dec, fmt_int, join_pt, safe_div
from ui.theme import COLORS, SCALE_RED


def render_corredores(
    df_eb: pd.DataFrame,
    df_vias: pd.DataFrame,
) -> None:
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
