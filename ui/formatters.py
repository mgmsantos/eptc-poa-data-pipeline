import pandas as pd

from ui.theme import MESES_MAPA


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
