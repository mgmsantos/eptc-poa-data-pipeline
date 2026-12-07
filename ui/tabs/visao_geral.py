import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from ui.components import (
    bordered_card,
    callout,
    card_head,
    kpi_box,
    preparar_sparkline_kpi,
    scope_bar,
    show_chart,
    show_df,
    style_fig,
)
from ui.formatters import calc_delta, fmt_dec, fmt_int, safe_div
from ui.theme import COLORS, MESES_MAPA, SCALE_RED


def render_visao_geral(
    df_kpi_f: pd.DataFrame,
    df_kpi_base: pd.DataFrame,
    df_eda: pd.DataFrame,
    df_eda_clima: pd.DataFrame,
    ano_ini: int,
    ano_fim: int,
    meses_sel: list[int],
    excluir_consolidacao: bool,
    periodo_str: str,
) -> None:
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
    spark_acid, tip_acid = preparar_sparkline_kpi(df_kpi_f, "total_acidentes", usando_filtro_mes=usando_filtro_mes)
    spark_graves, tip_graves = preparar_sparkline_kpi(df_kpi_f, "graves_fatais", usando_filtro_mes=usando_filtro_mes)
    spark_mortes, tip_mortes = preparar_sparkline_kpi(df_kpi_f, "total_mortes", usando_filtro_mes=usando_filtro_mes)
    spark_post, tip_post = preparar_sparkline_kpi(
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
        # Lente 5: Clima & Precipitação (ECMWF IFS ~9 km) — Frequência horária vs. Severidade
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
