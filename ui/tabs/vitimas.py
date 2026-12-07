import pandas as pd
import plotly.express as px
import streamlit as st

from ui.components import bordered_card, callout, card_head, kpi_box, scope_bar, show_chart, show_df, style_fig
from ui.formatters import fmt_dec, fmt_int, safe_div
from ui.theme import COLORS


def render_vitimas(
    df_vit: pd.DataFrame,
    ano_ini: int,
    ano_fim: int,
    periodo_str: str,
) -> None:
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
        return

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
