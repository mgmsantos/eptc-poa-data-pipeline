import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ui.components import bordered_card, callout, card_head, kpi_box, scope_bar, show_chart, show_df, style_fig
from ui.formatters import fmt_dec, fmt_dt_br, fmt_int, safe_div
from ui.theme import COLORS, SCALE_RED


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


def render_fatores_risco(
    df_logit: pd.DataFrame,
    df_logit_hist: pd.DataFrame,
    df_logit_cov: pd.DataFrame,
) -> None:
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
        return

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
