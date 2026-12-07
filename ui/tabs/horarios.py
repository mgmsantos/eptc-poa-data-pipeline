import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from ui.components import bordered_card, callout, card_head, kpi_box, scope_bar, show_chart, style_fig
from ui.formatters import fmt_dec, fmt_int, safe_div
from ui.theme import COLORS, SCALE_BLUE, SCALE_RED


def render_horarios(
    df_hora: pd.DataFrame,
    ano_ini: int,
    ano_fim: int,
    periodo_str: str,
) -> None:
    scope_bar(
        f"Recorte Ativo: {periodo_str}",
        "Atualizado dinamicamente pelo filtro de anos na barra lateral (base consolidada, sem últimos 60 dias).",
        kind="dynamic",
    )
    df_hora_f = df_hora[(df_hora["ano"] >= ano_ini) & (df_hora["ano"] <= ano_fim)].copy()
    n_anos_hora = max(1, ano_fim - ano_ini + 1)

    if df_hora_f.empty:
        st.warning(f"Sem registros consolidados de horários para o período {periodo_str}.")
        return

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
