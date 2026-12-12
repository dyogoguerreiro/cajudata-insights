"""
🌰 CajuData Insights — Inteligência de Dados da Cajucultura
Streamlit + Supabase (Postgres) · Plotly · HTML/CSS

Sete dashboards sobre os MESMOS dados do banco (IBGE/PAM, MDIC/Comex, FAOSTAT, Open-Meteo, BCB, tarifas
EUA). O índice ONI de El Niño/La Niña é lido direto da NOAA (não é gravado no banco).

Rodar localmente:  streamlit run app.py
"""
from __future__ import annotations

import datetime as dt
import io
import warnings
from functools import partial

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from plotly.subplots import make_subplots
from streamlit_option_menu import option_menu

import etl

warnings.filterwarnings("ignore")

st.set_page_config(page_title="CajuData Insights", page_icon="🌰", layout="wide",
                   initial_sidebar_state="auto")

# =============================================================================
# 1. IDENTIDADE VISUAL — verde (principal), bege (fundo), marrom (castanha), laranja/vermelho (alertas)
# =============================================================================
TINTA, TINTA2, BORDA = "#1E2A26", "#5F6E68", "#E6DCC8"
VERDE_ESC, VERDE, VERDE_MED, VERDE_CLARO = "#1B4332", "#2D6A4F", "#40916C", "#95D5B2"
BEGE, AREIA = "#F7F1E5", "#EFE4CF"
MARROM, MARROM_CLARO = "#7B4A2A", "#B07D4F"
LARANJA, VERMELHO = "#E07A2E", "#C0392B"
CINZA_OUTROS = "#9AA5A0"
# Paleta categórica validada (daltonismo/contraste) — ordem fixa, nunca reciclada
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SEQ_VERDE = ["#EEF6EF", "#B7DCC4", "#73B78F", "#2D6A4F", "#1B4332"]
SEQ_CASTANHA = ["#FBF3E6", "#EAD1AE", "#CFA273", "#A06A3C", "#6B3F1F"]
DIV_CHUVA = [[0, "#B5462F"], [0.5, "#F4F1EA"], [1, "#257de0"]]  # seco ← neutro → úmido
CORES_ENSO = {"El Niño": "#D1495B", "La Niña": "#2E86AB", "Neutro": "#A8B0AB"}
CORES_CENARIO = {"Base": "#5F6E68", "Clima": "#f47230", "Tarifaço": "#257de0", "Combinado": "#6a4ce2"}
FOCO_UFS = ["CE", "PI", "RN"]

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');
:root{--verde-esc:#1B4332;--verde:#2D6A4F;--verde-med:#40916C;--bege:#F7F1E5;--areia:#EFE4CF;
      --marrom:#7B4A2A;--laranja:#E07A2E;--vermelho:#C0392B;--tinta:#1E2A26;--tinta2:#5F6E68;--borda:#E6DCC8;}
html, body, [class*="css"], .stMarkdown {font-family:'Inter',system-ui,sans-serif;}
.stApp{background:var(--bege);}
.block-container{padding-top:3.4rem;padding-bottom:2.5rem;max-width:1480px;}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--borda);}
.sb-marca{display:flex;gap:.55rem;align-items:center;margin:.1rem 0 .15rem;}
.sb-marca .logo{width:38px;height:38px;border-radius:11px;background:linear-gradient(140deg,var(--verde-esc),var(--verde-med));
      display:flex;align-items:center;justify-content:center;font-size:1.3rem;box-shadow:0 3px 8px rgba(27,67,50,.25);}
.sb-marca .nome{font-family:'Fraunces',serif;font-size:1.22rem;color:var(--verde-esc);line-height:1.05;}
.sb-marca .sub{font-size:.7rem;color:var(--marrom);letter-spacing:.04em;text-transform:uppercase;font-weight:600;}
.hero{background:linear-gradient(118deg,var(--verde-esc) 0%,var(--verde) 58%,var(--verde-med) 100%);color:#fff;
      border-radius:18px;padding:20px 26px 18px;margin-bottom:12px;position:relative;overflow:hidden;}
.hero:before{content:"";position:absolute;right:-50px;bottom:-90px;width:300px;height:300px;border-radius:50%;
      background:radial-gradient(circle,rgba(176,125,79,.55),transparent 66%);}
.hero:after{content:"";position:absolute;right:120px;top:-80px;width:200px;height:200px;border-radius:50%;
      background:radial-gradient(circle,rgba(224,122,46,.35),transparent 70%);}
.hero .eyebrow{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;opacity:.8;font-weight:600;}
.hero h1{font-family:'Fraunces',serif;font-size:1.8rem;margin:.1rem 0 0;color:#fff;line-height:1.15;}
.hero p{margin:.35rem 0 .2rem;opacity:.9;font-size:.94rem;max-width:920px;}
.hero .tag{display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.18);
      padding:2px 11px;border-radius:999px;font-size:.72rem;margin:6px 6px 0 0;}
.kpi{background:#fff;border:1px solid var(--borda);border-radius:14px;padding:12px 15px;min-height:118px;
      box-shadow:0 1px 2px rgba(27,67,50,.05);border-top:3px solid var(--verde);transition:transform .15s ease;}
.kpi.marrom{border-top-color:var(--marrom);} .kpi.laranja{border-top-color:var(--laranja);}
.kpi.cinza{border-top-color:#C9C2B4;background:#FCFAF6;}
.kpi:hover{transform:translateY(-2px);box-shadow:0 6px 16px rgba(27,67,50,.08);}
.kpi .rot{font-size:.7rem;color:var(--tinta2);text-transform:uppercase;letter-spacing:.05em;font-weight:600;}
.kpi .val{font-size:1.3rem;font-weight:700;color:var(--tinta);margin-top:3px;line-height:1.2;}
.kpi .sub{font-size:.76rem;color:var(--tinta2);margin-top:3px;}
.pos{color:#1B7A3E;font-weight:600}.neg{color:var(--vermelho);font-weight:600}
.secao{font-family:'Fraunces',serif;font-size:1.2rem;color:var(--verde-esc);margin:18px 0 4px;
      border-left:4px solid var(--marrom);padding-left:10px;}
.pergunta{color:var(--tinta2);font-size:.84rem;margin:0 0 8px 14px;}
.nota{background:var(--areia);border-radius:10px;padding:10px 14px;font-size:.85rem;color:var(--tinta);margin:6px 0 10px;}
.aviso{background:#FFF4E8;border:1px solid #F3C99F;border-left:4px solid var(--laranja);border-radius:10px;
      padding:10px 14px;font-size:.85rem;color:var(--tinta);margin:6px 0 10px;}
.sim{display:inline-block;background:var(--laranja);color:#fff;font-size:.68rem;font-weight:700;letter-spacing:.06em;
      padding:2px 8px;border-radius:6px;margin-right:6px;vertical-align:middle;}
.destaques{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin:4px 0 8px;}
.dest{background:#fff;border:1px solid var(--borda);border-radius:12px;padding:10px 13px;display:flex;gap:10px;align-items:flex-start;}
.dest .ic{font-size:1.25rem;line-height:1.2;}
.dest .t{font-size:.7rem;color:var(--tinta2);text-transform:uppercase;letter-spacing:.04em;font-weight:600;}
.dest .v{font-size:1rem;font-weight:700;color:var(--tinta);}
.dest .s{font-size:.75rem;color:var(--tinta2);}
.concl{background:#fff;border:1px solid var(--borda);border-left:4px solid var(--verde-med);border-radius:12px;
      padding:10px 16px 6px;margin:10px 0;}
.concl h4{font-family:'Fraunces',serif;font-size:1rem;color:var(--verde-esc);margin:0 0 4px;}
.concl ul{margin:0 0 4px 0;padding-left:18px;} .concl li{font-size:.86rem;margin:3px 0;color:var(--tinta);}
.chips{margin:-2px 0 10px;}
.chip{display:inline-block;background:#fff;border:1px solid var(--borda);border-radius:999px;padding:2px 10px;
      margin:2px 4px 2px 0;font-size:.75rem;color:var(--tinta);}
.chip b{color:var(--verde);}
div[data-testid="stPlotlyChart"]{background:#fff;border:1px solid var(--borda);border-radius:14px;padding:4px 6px;}
div[data-testid="stTabs"] button[aria-selected="true"] p{color:var(--verde-esc);font-weight:600;}
div[data-testid="stTabs"] [data-baseweb="tab-highlight"]{background-color:var(--marrom);}
.rodape{color:var(--tinta2);font-size:.74rem;margin-top:28px;border-top:1px solid var(--borda);padding-top:10px;}
@media (max-width: 640px){
  .hero{padding:16px 16px 14px;} .hero h1{font-size:1.35rem;} .hero p{font-size:.86rem;}
  .kpi .val{font-size:1.1rem;} .block-container{padding-left:.7rem;padding-right:.7rem;}
}
</style>
""", unsafe_allow_html=True)


# =============================================================================
# 2. FORMATAÇÃO E COMPONENTES (padrão brasileiro: 1.234,5)
# =============================================================================
def br(x, dec: int = 0) -> str:
    if x is None or (isinstance(x, (float, np.floating, int, np.integer)) and not np.isfinite(x)):
        return "—"
    return f"{x:,.{dec}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def compacto(x, prefixo: str = "", dec: int = 1) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    a = abs(x)
    for lim, suf in ((1e9, " bi"), (1e6, " mi"), (1e3, " mil")):
        if a >= lim:
            return f"{prefixo}{br(x / lim, dec)}{suf}"
    return f"{prefixo}{br(x, 0)}"


def var_pct(atual, anterior):
    try:
        return (atual / anterior - 1) if anterior and np.isfinite(anterior) and anterior != 0 else np.nan
    except Exception:
        return np.nan


def pct_txt(v, dec: int = 1, cor: bool = True) -> str:
    if v is None or not np.isfinite(v):
        return "—"
    t = f"{'+' if v > 0 else ''}{br(v * 100, dec)}%"
    return f'<span class="{"pos" if v >= 0 else "neg"}">{t}</span>' if cor else t


def kpi(rotulo: str, valor: str, delta: float | None = None, sub: str = "", inverter: bool = False,
        tom: str = "") -> str:
    d = ""
    if delta is not None and np.isfinite(delta):
        bom = (delta >= 0) != inverter
        d = f'<span class="{"pos" if bom else "neg"}">{"▲" if delta >= 0 else "▼"} {br(abs(delta) * 100, 1)}%</span> '
    return (f'<div class="kpi {tom}"><div class="rot">{rotulo}</div><div class="val">{valor}</div>'
            f'<div class="sub">{d}{sub}</div></div>')


def kpi_indisponivel(rotulo: str, motivo: str) -> str:
    return kpi(rotulo, "Indisponível", None, motivo, tom="cinza")


def linha_kpis(cards: list[str]):
    cards = [c for c in cards if c]
    if not cards:
        return
    for i in range(0, len(cards), 6):  # no máximo 6 por linha
        lote = cards[i:i + 6]
        for col, html in zip(st.columns(len(lote)), lote):
            col.markdown(html, unsafe_allow_html=True)


def secao(txt: str, pergunta: str = ""):
    st.markdown(f'<div class="secao">{txt}</div>', unsafe_allow_html=True)
    if pergunta:
        st.markdown(f'<div class="pergunta">❓ {pergunta}</div>', unsafe_allow_html=True)


def nota(txt: str):
    st.markdown(f'<div class="nota">{txt}</div>', unsafe_allow_html=True)


def aviso(txt: str):
    st.markdown(f'<div class="aviso">{txt}</div>', unsafe_allow_html=True)


def hero(titulo: str, sub: str, tags: list[str] = (), eyebrow: str = "CajuData Insights"):
    t = "".join(f'<span class="tag">{x}</span>' for x in tags)
    st.markdown(f'<div class="hero"><div class="eyebrow">{eyebrow}</div><h1>{titulo}</h1><p>{sub}</p>{t}</div>',
                unsafe_allow_html=True)


def destaques(itens: list[tuple[str, str, str, str]]):
    """itens = (ícone, título, valor, detalhe)."""
    html = "".join(f'<div class="dest"><div class="ic">{i}</div><div><div class="t">{t}</div>'
                   f'<div class="v">{v}</div><div class="s">{s}</div></div></div>' for i, t, v, s in itens if v)
    if html:
        st.markdown(f'<div class="destaques">{html}</div>', unsafe_allow_html=True)


def conclusoes(itens: list[str], titulo: str = "Conclusões automáticas"):
    """Só frases calculadas a partir dos dados filtrados; itens vazios são descartados."""
    itens = [i for i in itens if i]
    if not itens:
        return
    li = "".join(f"<li>{i}</li>" for i in itens)
    st.markdown(f'<div class="concl"><h4>🧭 {titulo}</h4><ul>{li}</ul></div>', unsafe_allow_html=True)


def estilo(fig: go.Figure, titulo: str | None = None, h: int = 360, legenda: bool = True) -> go.Figure:
    fig.update_layout(
        height=h, template="plotly_white", separators=",.",
        title=dict(text=titulo, x=0.01, font=dict(size=15, color=TINTA, family="Inter")) if titulo else None,
        margin=dict(l=8, r=8, t=48 if titulo else 18, b=8),
        font=dict(family="Inter, sans-serif", color=TINTA, size=12),
        legend=dict(orientation="h", yanchor="top", y=-0.2, x=0, title=None, font=dict(size=11)),
        showlegend=legenda, hovermode="x unified" if fig.data and fig.data[0].type in ("scatter",) else "closest",
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=BORDA),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", barcornerradius=4, bargap=0.25,
    )
    if legenda:
        fig.update_layout(margin_b=64)
    fig.update_xaxes(showgrid=False, linecolor="#D6D0C4", tickfont=dict(color=TINTA2), title_font=dict(color=TINTA2))
    fig.update_yaxes(gridcolor="#F0EBE1", zeroline=False, tickfont=dict(color=TINTA2), title_font=dict(color=TINTA2))
    fig.update_traces(selector=dict(type="scatter", mode="lines"), line=dict(width=2.2))
    return fig


def grafico(fig: go.Figure, alvo=None, **kw):
    (alvo or st).plotly_chart(fig, width="stretch", config={"displaylogo": False}, **kw)


def mapa_cores(entidades_ordenadas: list[str]) -> dict:
    """Cor segue a ENTIDADE (ordem estável pelo total histórico), não o ranking filtrado."""
    m = {e: CAT[i] for i, e in enumerate(entidades_ordenadas[: len(CAT)])}
    m["Outros"] = CINZA_OUTROS
    return m


def dobrar_outros(df: pd.DataFrame, col: str, manter: list[str]) -> pd.DataFrame:
    df = df.copy()
    df[col] = np.where(df[col].isin(manter), df[col], "Outros")
    return df


def baixar(df: pd.DataFrame, nome: str, chave: str):
    """Exporta CSV (padrão brasileiro: ; e vírgula decimal) e Excel."""
    e, d, _ = st.columns([1, 1, 3])
    e.download_button("⬇️ CSV", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                      file_name=f"{nome}.csv", mime="text/csv", key=f"csv_{chave}", width="stretch")
    try:
        buf = io.BytesIO()
        df2 = df.copy()
        for c in df2.select_dtypes(include=["datetimetz"]).columns:
            df2[c] = df2[c].dt.tz_localize(None)
        df2.to_excel(buf, index=False, engine="openpyxl", sheet_name=nome[:31])
        d.download_button("⬇️ Excel", buf.getvalue(), file_name=f"{nome}.xlsx", key=f"xlsx_{chave}",
                          mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    except ImportError:
        d.caption("Excel: instale `openpyxl`.")


# =============================================================================
# 3. DADOS (Supabase) + modo demonstração
# =============================================================================
def _conn():
    return st.connection("supabase", type="sql")


CONSULTAS = {
    "pam": "SELECT ano, cod_uf, uf, uf_nome, regiao, area_colhida_ha, qtd_t, rendimento_kg_ha, valor_mil_reais FROM pam_producao",
    "comex": "SELECT ano, mes, ncm, produto, uf, pais, fob_usd, kg_liquido FROM comex_exportacao",
    "fao": "SELECT dominio, iso3, pais, item_cod, item, elemento, unidade, ano, valor FROM fao_indicadores",
    "clima": "SELECT ano, mes, local, pais_iso3, uf, lat, lon, precip_mm, et0_mm, temp_media_c, temp_max_c FROM clima_mensal",
    "bcb": "SELECT data, serie, descricao, valor FROM indicadores_bcb",
    "tarifa": "SELECT inicio, fim, aliquota_caju_pct, aliquota_geral_brasil_pct, descricao, fonte FROM tarifa_eua ORDER BY inicio",
    "log": "SELECT fonte, executado_em, linhas, status, mensagem, duracao_s FROM etl_log ORDER BY executado_em DESC LIMIT 50",
}


@st.cache_data(ttl=3600, show_spinner="Carregando dados do Supabase…")
def carregar_banco() -> tuple[dict, str | None]:
    try:
        eng = _conn().engine
    except Exception as e:
        return {}, f"Sem conexão com o banco: {e}"
    out, erros = {}, []
    for k, sql in CONSULTAS.items():
        try:
            out[k] = pd.read_sql(sql, eng)
        except Exception as e:
            out[k] = pd.DataFrame()
            erros.append(f"{k}: {type(e).__name__}")
    return out, ("; ".join(erros) or None)


@st.cache_data(ttl=86400, show_spinner=False)
def carregar_oni() -> pd.DataFrame:
    """Índice Oceânico Niño (ONI) oficial da NOAA/CPC — médias móveis de 3 meses da anomalia de TSM no Niño 3.4."""
    try:
        r = requests.get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", timeout=30,
                         headers={"User-Agent": "cajudata-insights/1.0"})
        r.raise_for_status()
    except Exception:
        return pd.DataFrame()
    centro = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8, "ASO": 9,
              "SON": 10, "OND": 11, "NDJ": 12}
    linhas = []
    for ln in r.text.splitlines()[1:]:
        p = ln.split()
        if len(p) == 4 and p[0] in centro:
            linhas.append({"trimestre": p[0], "ano": int(p[1]), "mes": centro[p[0]], "oni": float(p[3])})
    df = pd.DataFrame(linhas)
    if df.empty:
        return df
    df["data"] = pd.to_datetime(dict(year=df["ano"], month=df["mes"], day=1))
    return df.sort_values("data").reset_index(drop=True)


def episodios_enso(oni: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Critério NOAA/CPC: ONI (1 casa decimal) ≥ +0,5 (El Niño) ou ≤ −0,5 (La Niña) por ≥ 5 trimestres
    móveis consecutivos. Intensidade pelo pico: fraca 0,5–0,9 · moderada 1,0–1,4 · forte 1,5–1,9 · muito forte ≥ 2,0."""
    if oni.empty:
        return oni, pd.DataFrame()
    o = oni.copy()
    v = o["oni"].round(1)
    o["sinal"] = np.where(v >= 0.5, 1, np.where(v <= -0.5, -1, 0))
    o["bloco"] = (o["sinal"] != o["sinal"].shift()).cumsum()
    o["fase"] = "Neutro"
    eps = []
    for _, g in o.groupby("bloco"):
        s = g["sinal"].iloc[0]
        if s == 0 or len(g) < 5:
            continue
        fen = "El Niño" if s > 0 else "La Niña"
        o.loc[g.index, "fase"] = fen
        pico = g["oni"].abs().max()
        inten = ("Muito forte" if pico >= 2.0 else "Forte" if pico >= 1.5 else
                 "Moderada" if pico >= 1.0 else "Fraca")
        o.loc[g.index, "intensidade"] = inten
        eps.append({"fenomeno": fen, "inicio": g["data"].min(), "fim": g["data"].max(), "meses": len(g),
                    "pico_oni": float(g["oni"].iloc[g["oni"].abs().argmax()]), "intensidade": inten})
    return o, pd.DataFrame(eps)


ORDEM_INTENS = ["Fraca", "Moderada", "Forte", "Muito forte"]


def classificar_anos(o: pd.DataFrame, criterio: str) -> pd.DataFrame:
    """Um ano só recebe El Niño/La Niña se o episódio cobrir pelo menos metade da janela escolhida."""
    if o.empty:
        return pd.DataFrame()
    meses = list(range(1, 13)) if criterio == "civil" else list(range(1, 7))
    linhas = []
    for ano, g in o[o["mes"].isin(meses)].groupby("ano"):
        if len(g) < len(meses):
            continue  # janela incompleta: não classifica
        cont = g["fase"].value_counts()
        fase = "Neutro"
        for f in ("El Niño", "La Niña"):
            if cont.get(f, 0) >= len(meses) / 2 and cont.get(f, 0) == cont.drop("Neutro", errors="ignore").max():
                fase = f
        it = g.loc[g["fase"] == fase, "intensidade"].dropna() if fase != "Neutro" else pd.Series(dtype=str)
        inten = max(it, key=ORDEM_INTENS.index) if len(it) else "—"
        linhas.append({"ano": int(ano), "fase": fase, "intensidade": inten,
                       "meses_fase": int(cont.get(fase, 0)) if fase != "Neutro" else 0,
                       "oni_medio": float(g["oni"].mean())})
    return pd.DataFrame(linhas)


@st.cache_data(show_spinner=False)
def dados_demo() -> dict:
    """Dados sintéticos com formato idêntico ao banco — só para explorar o app antes da 1ª carga."""
    rng = np.random.default_rng(7)
    anos = range(2005, 2025)
    pesos = {"CE": .52, "PI": .17, "RN": .16, "MA": .04, "BA": .03, "PE": .02, "PB": .02, "PA": .015,
             "TO": .01, "MT": .005, "GO": .005, "AL": .005}
    pam = []
    for a in anos:
        seca = 0.45 if 2012 <= a <= 2016 else 1.0
        total = 230_000 * seca * (1 + 0.01 * (a - 2005)) * rng.normal(1, .06)
        for uf, p in pesos.items():
            q = total * p * rng.normal(1, .08)
            area = q / (rng.uniform(0.18, 0.32) * seca + 0.05)
            pam.append({"ano": a, "cod_uf": etl.SIGLA_PARA_COD[uf], "uf": uf, "uf_nome": etl.NOME_UF_POR_SIGLA[uf],
                        "regiao": etl.REGIAO_POR_UF[uf], "area_colhida_ha": area, "qtd_t": q,
                        "rendimento_kg_ha": q / area * 1000, "valor_mil_reais": q * rng.uniform(1.8, 4.5)})
    pam = pd.DataFrame(pam)

    paises = {"Estados Unidos": .38, "Países Baixos (Holanda)": .1, "Canadá": .1, "Argentina": .08,
              "Emirados Árabes Unidos": .06, "Alemanha": .05, "Itália": .05, "Chile": .04, "Líbano": .03}
    ufs_exp = {"CE": .78, "RN": .14, "PI": .08}
    meses = pd.date_range("2015-01-01", "2025-11-01", freq="MS")
    com = []
    for d in meses:
        saz = 1 + 0.25 * np.sin((d.month - 9) / 12 * 2 * np.pi)
        base = 1_300_000 * saz * (0.75 if 2016 <= d.year <= 2017 else 1) * rng.normal(1, .1)
        preco = 7.2 + 0.25 * (d.year - 2015) + rng.normal(0, .35)
        for pais, ps in paises.items():
            f = ps
            if pais == "Estados Unidos" and dt.date(2025, 8, 1) <= d.date() <= dt.date(2025, 11, 1):
                f *= 0.35
            for uf, pu in ufs_exp.items():
                for ncm, pn in (("08013200", .93), ("08013100", .07)):
                    kg = base * f * pu * pn * rng.normal(1, .15)
                    pr = preco if ncm == "08013200" else preco * .22
                    com.append({"ano": d.year, "mes": d.month, "ncm": ncm, "produto": etl.NCMS[ncm], "uf": uf,
                                "pais": pais, "kg_liquido": max(kg, 0), "fob_usd": max(kg, 0) * pr})
    com = pd.DataFrame(com)

    prod = {"CIV": ("Côte d'Ivoire", 600e3, .07), "IND": ("India", 700e3, .02), "VNM": ("Viet Nam", 300e3, .03),
            "KHM": ("Cambodia", 100e3, .12), "BRA": ("Brazil", 120e3, -.01), "NGA": ("Nigeria", 200e3, .01),
            "TZA": ("United Republic of Tanzania", 150e3, .04), "BEN": ("Benin", 120e3, .05),
            "GNB": ("Guinea-Bissau", 150e3, .02), "IDN": ("Indonesia", 130e3, .01)}
    fao = []
    for iso, (nome, p0, g) in prod.items():
        for a in range(2005, 2024):
            p = p0 * (1 + g) ** (a - 2005) * rng.normal(1, .07) * (0.6 if iso == "BRA" and 2012 <= a <= 2016 else 1)
            y = rng.uniform(300, 1200)
            exp_val = p * rng.uniform(.1, 1.6) * (1.2 if iso in ("VNM", "IND") else .5)
            fao += [
                {"dominio": "QCL", "iso3": iso, "pais": nome, "item_cod": "217", "item": "Cashew nuts, in shell",
                 "elemento": "Production", "unidade": "t", "ano": a, "valor": p},
                {"dominio": "QCL", "iso3": iso, "pais": nome, "item_cod": "217", "item": "Cashew nuts, in shell",
                 "elemento": "Area harvested", "unidade": "ha", "ano": a, "valor": p / y * 1000},
                {"dominio": "QCL", "iso3": iso, "pais": nome, "item_cod": "217", "item": "Cashew nuts, in shell",
                 "elemento": "Yield", "unidade": "kg/ha", "ano": a, "valor": y},
                {"dominio": "TCL", "iso3": iso, "pais": nome, "item_cod": "230", "item": "Cashew nuts, shelled",
                 "elemento": "Export value", "unidade": "1000 USD", "ano": a, "valor": exp_val},
                {"dominio": "TCL", "iso3": iso, "pais": nome, "item_cod": "230", "item": "Cashew nuts, shelled",
                 "elemento": "Export quantity", "unidade": "t", "ano": a, "valor": exp_val / rng.uniform(5.5, 8.5)},
                {"dominio": "PP", "iso3": iso, "pais": nome, "item_cod": "217", "item": "Cashew nuts, in shell",
                 "elemento": "Producer Price (USD/tonne)", "unidade": "USD", "ano": a,
                 "valor": rng.uniform(700, 1600) * (1 + .02 * (a - 2005))},
            ]
    fao = pd.DataFrame(fao)
    w = fao[fao["dominio"] == "QCL"].groupby(["elemento", "ano", "item_cod", "item", "unidade", "dominio"],
                                             as_index=False)["valor"].sum()
    w["valor"] = np.where(w["elemento"] == "Production", w["valor"] * 1.25, w["valor"])
    fao = pd.concat([fao, w.assign(iso3="WLD", pais="World")], ignore_index=True)

    cli = []
    for loc in etl.LOCAIS:
        chuva_anual = 1100 if loc["pais_iso3"] == "BRA" else 1400
        pico = 3 if loc["pais_iso3"] == "BRA" else 7
        for a in range(2005, 2026):
            fator = 0.55 if loc["pais_iso3"] == "BRA" and 2012 <= a <= 2016 else rng.normal(1, .15)
            for m in range(1, 13):
                if a == 2025 and m > 11:
                    continue
                pr = max(0, chuva_anual * fator * np.exp(-((m - pico) % 12 - 0) ** 2 / 6) / 3.6 * rng.normal(1, .3))
                cli.append({"ano": a, "mes": m, **{k: loc[k] for k in ("local", "pais_iso3", "uf", "lat", "lon")},
                            "precip_mm": pr, "et0_mm": rng.uniform(110, 170),
                            "temp_media_c": 27 + 1.5 * np.sin(m / 12 * 2 * np.pi) + .03 * (a - 2005),
                            "temp_max_c": 32 + 2 * np.sin(m / 12 * 2 * np.pi) + .03 * (a - 2005)})
    cli = pd.DataFrame(cli)

    datas = pd.date_range("2005-01-01", "2025-11-01", freq="MS")
    camb = 2.2 + np.cumsum(rng.normal(0.012, 0.06, len(datas)))
    camb = np.clip(camb, 1.6, 6.2)
    bcb = pd.concat([
        pd.DataFrame({"data": datas.date, "serie": 3698, "descricao": etl.SERIES_BCB[3698], "valor": camb}),
        pd.DataFrame({"data": datas.date, "serie": 433, "descricao": etl.SERIES_BCB[433],
                      "valor": rng.normal(.4, .3, len(datas))}),
    ])
    return {"pam": pam, "comex": com, "fao": fao, "clima": cli, "bcb": bcb,
            "tarifa": etl.coletar_tarifa(0, 0), "log": pd.DataFrame()}


def preparar(D: dict) -> dict:
    D = {k: (v.copy() if isinstance(v, pd.DataFrame) else v) for k, v in D.items()}
    for k in ("pam", "comex", "fao", "clima", "bcb", "tarifa", "log"):
        D.setdefault(k, pd.DataFrame())

    p = D["pam"]
    if not p.empty:
        for c in ("area_colhida_ha", "qtd_t", "rendimento_kg_ha", "valor_mil_reais"):
            p[c] = pd.to_numeric(p[c], errors="coerce")
        p["cod_str"] = p["cod_uf"].astype(int).astype(str)
        p["preco_r_kg"] = p["valor_mil_reais"] / p["qtd_t"].replace(0, np.nan)  # mil R$ / t = R$/kg

    b = D["bcb"]
    cambio, ipca_idx = pd.Series(dtype=float), pd.Series(dtype=float)
    if not b.empty:
        b["data"] = pd.to_datetime(b["data"])
        b["valor"] = pd.to_numeric(b["valor"], errors="coerce")
        cambio = b[b["serie"] == 3698].set_index("data")["valor"].sort_index()
        cambio.index = cambio.index.to_period("M").to_timestamp()
        cambio = cambio.groupby(level=0).mean()
        ip = b[b["serie"] == 433].set_index("data")["valor"].sort_index()
        ip.index = ip.index.to_period("M").to_timestamp()
        ip = ip.groupby(level=0).mean().dropna()
        if not ip.empty:
            ipca_idx = (1 + ip / 100).cumprod()
    D["cambio"], D["ipca_idx"] = cambio, ipca_idx

    c = D["comex"]
    if not c.empty:
        c["fob_usd"] = pd.to_numeric(c["fob_usd"], errors="coerce").fillna(0)
        c["kg_liquido"] = pd.to_numeric(c["kg_liquido"], errors="coerce").fillna(0)
        c["data"] = pd.to_datetime(dict(year=c["ano"], month=c["mes"], day=1))
        c["regiao"] = c["uf"].map(etl.REGIAO_POR_UF).fillna("Não declarada")
        tx = cambio.reindex(c["data"]).ffill().bfill().to_numpy() if not cambio.empty else np.full(len(c), np.nan)
        c["fob_brl"] = c["fob_usd"] * tx
        c["pais"] = c["pais"].fillna("Não declarado")

    f = D["fao"]
    if not f.empty:
        f["valor"] = pd.to_numeric(f["valor"], errors="coerce")
        f["ano"] = f["ano"].astype(int)

    cl = D["clima"]
    if not cl.empty:
        for col in ("precip_mm", "et0_mm", "temp_media_c", "temp_max_c"):
            cl[col] = pd.to_numeric(cl[col], errors="coerce")
        cl["data"] = pd.to_datetime(dict(year=cl["ano"], month=cl["mes"], day=1))
        cl["balanco_mm"] = cl["precip_mm"] - cl["et0_mm"]

    t = D["tarifa"]
    if not t.empty:
        t["inicio"] = pd.to_datetime(t["inicio"])
        t["fim"] = pd.to_datetime(t["fim"])
        t["aliquota_caju_pct"] = pd.to_numeric(t["aliquota_caju_pct"], errors="coerce")
        t["aliquota_geral_brasil_pct"] = pd.to_numeric(t["aliquota_geral_brasil_pct"], errors="coerce")

    o, eps = episodios_enso(carregar_oni())
    D["oni"], D["enso_eps"] = o, eps
    return D


def fator_real_anual(D) -> tuple[pd.Series, str]:
    """Multiplicador que leva R$ de cada ano a R$ do último mês com IPCA (média anual do índice)."""
    idx = D.get("ipca_idx", pd.Series(dtype=float))
    if idx is None or idx.empty:
        return pd.Series(dtype=float), ""
    anual = idx.groupby(idx.index.year).mean()
    return idx.iloc[-1] / anual, f"{idx.index[-1]:%m/%Y}"


def anual_pam(p: pd.DataFrame, D=None) -> pd.DataFrame:
    """Totais anuais: produção (t), área colhida (ha), valor (mil R$), preço implícito (R$/kg) e rendimento."""
    an = p.groupby("ano")[["qtd_t", "area_colhida_ha", "valor_mil_reais"]].sum(min_count=1)
    an["preco"] = an["valor_mil_reais"] / an["qtd_t"].replace(0, np.nan)
    an["rend"] = an["qtd_t"] / an["area_colhida_ha"].replace(0, np.nan) * 1000
    if D is not None:
        fr, _ = fator_real_anual(D)
        an["preco_real"] = an["preco"] * fr.reindex(an.index) if not fr.empty else np.nan
    return an


# =============================================================================
# 4. FILTROS GLOBAIS SINCRONIZADOS (session_state + cross-filter por clique)
# =============================================================================
def _valores_selecionados(chave_widget: str, campo_idx: int = 0) -> list:
    estado = st.session_state.get(chave_widget)
    if not estado:
        return []
    try:
        pontos = estado["selection"]["points"]
    except Exception:
        try:
            pontos = estado.selection.points
        except Exception:
            return []
    vals = []
    for p in pontos:
        cd = p.get("customdata")
        if isinstance(cd, (list, tuple)) and cd:
            vals.append(cd[campo_idx])
        elif cd is not None:
            vals.append(cd)
        else:
            vals.append(p.get("location") or p.get("x") or p.get("y"))
    return [v for v in dict.fromkeys(vals) if v is not None]


def cb_grafico(chave_widget: str, filtro: str, opcoes: list):
    """Callback: clique/seleção num gráfico vira filtro global (sincroniza todo o app)."""
    vals = [v for v in _valores_selecionados(chave_widget) if v in opcoes]
    if vals:
        st.session_state[filtro] = vals


def cb_tabela(chave_widget: str, filtro: str, valores_por_linha: list):
    try:
        linhas = st.session_state[chave_widget]["selection"]["rows"]
    except Exception:
        linhas = []
    if linhas:
        st.session_state[filtro] = [valores_por_linha[i] for i in linhas if i < len(valores_por_linha)]


FILTROS_PADRAO = {"f_regioes": [], "f_ufs": [], "f_produtos": [], "f_paises": [], "f_moeda": "US$",
                  "f_paises_mundo": [], "f_locais": []}

PAGINAS = ["Visão Geral", "Análise de Preços", "Produção Agrícola", "Clima e El Niño", "Rentabilidade",
           "Correlações e Previsões", "Dados e Metodologia"]
ICONES = ["speedometer2", "tags", "flower1", "cloud-sun", "cash-coin", "graph-up-arrow", "journal-text"]


def limpar_filtros(anos_padrao):
    for k, v in FILTROS_PADRAO.items():
        st.session_state[k] = v
    st.session_state["f_anos"] = anos_padrao


def focar_nordeste():
    st.session_state["f_ufs"] = list(FOCO_UFS)
    st.session_state["f_regioes"] = []


def barra_lateral(D: dict) -> str:
    with st.sidebar:
        st.markdown('<div class="sb-marca"><div class="logo">🌰</div><div><div class="nome">CajuData Insights</div>'
                    '<div class="sub">Inteligência da cajucultura</div></div></div>', unsafe_allow_html=True)
        pagina = option_menu(
            None, PAGINAS, icons=ICONES, key="menu", default_index=0,
            styles={
                "container": {"padding": "4px", "background-color": BEGE, "border-radius": "12px",
                              "border": f"1px solid {BORDA}"},
                "icon": {"color": MARROM, "font-size": "15px"},
                "nav-link": {"font-size": "13.5px", "margin": "2px", "border-radius": "8px", "color": TINTA,
                             "--hover-color": AREIA},
                "nav-link-selected": {"background-color": VERDE, "color": "white", "font-weight": "600"},
            },
        )

        anos = sorted(set(D["pam"].get("ano", pd.Series(dtype=int)).tolist()
                          + D["comex"].get("ano", pd.Series(dtype=int)).tolist()
                          + D["fao"].get("ano", pd.Series(dtype=int)).tolist()))
        a_min, a_max = (min(anos), max(anos)) if anos else (2005, dt.date.today().year)
        padrao = (a_min, a_max)
        for k, v in FILTROS_PADRAO.items():
            st.session_state.setdefault(k, v)
        st.session_state.setdefault("f_anos", padrao)
        lo, hi = st.session_state["f_anos"]
        st.session_state["f_anos"] = (max(a_min, min(lo, a_max)), min(a_max, max(hi, a_min)))

        st.markdown("##### 🎛️ Filtros globais")
        st.slider("Período (ano inicial – final)", a_min, max(a_max, a_min + 1), key="f_anos")
        st.multiselect("Região", ["Nordeste", "Norte", "Centro-Oeste", "Sudeste", "Sul"], key="f_regioes",
                       placeholder="Todas")
        ufs_opc = [v[0] for v in etl.UFS.values()]
        st.multiselect("Estado (UF)", ufs_opc, key="f_ufs", placeholder="Todos · clique no mapa/barras")
        st.button("⭐ Foco CE · PI · RN", on_click=focar_nordeste, width="stretch",
                  help="Os três maiores produtores do Nordeste")
        with st.expander("Mercado externo", expanded=False):
            st.multiselect("Produto (NCM)", list(etl.NCMS.values()), key="f_produtos", placeholder="Ambos")
            paises_opc = (D["comex"].groupby("pais")["fob_usd"].sum().sort_values(ascending=False).index.tolist()
                          if not D["comex"].empty else [])
            st.session_state["f_paises"] = [p for p in st.session_state["f_paises"] if p in paises_opc]
            st.multiselect("Destino das exportações", paises_opc, key="f_paises", placeholder="Todos")
            st.radio("Moeda (exportações)", ["US$", "R$"], key="f_moeda", horizontal=True)
        st.caption("Tipo de produção: **agrícola** (IBGE/PAM). Município: a base atual é estadual.")
        st.button("↺ Limpar filtros", on_click=limpar_filtros, args=(padrao,), width="stretch")
        st.caption("Clique em barras, mapas ou linhas de tabela para filtrar todas as páginas.")
    return pagina


def ufs_ativas() -> list[str] | None:
    ufs = set(st.session_state["f_ufs"]) if st.session_state["f_ufs"] else None
    regs = st.session_state["f_regioes"]
    if regs:
        por_reg = {u for u, r in etl.REGIAO_POR_UF.items() if r in regs}
        ufs = (ufs & por_reg) if ufs else por_reg
    return sorted(ufs) if ufs is not None else None


def chips_filtros(externo: bool = False):
    a0, a1 = st.session_state["f_anos"]
    partes = [f"<span class='chip'>Período <b>{a0}–{a1}</b></span>"]
    rotulos = [("Região", "f_regioes"), ("UF", "f_ufs")]
    if externo:
        rotulos += [("Produto", "f_produtos"), ("Destino", "f_paises")]
    for rot, k in rotulos:
        if st.session_state[k]:
            v = ", ".join(map(str, st.session_state[k][:4])) + ("…" if len(st.session_state[k]) > 4 else "")
            partes.append(f"<span class='chip'>{rot} <b>{v}</b></span>")
    if externo:
        partes.append(f"<span class='chip'>Moeda <b>{st.session_state['f_moeda']}</b></span>")
    st.markdown(f"<div class='chips'>{''.join(partes)}</div>", unsafe_allow_html=True)


def f_pam(p: pd.DataFrame, usar_anos: bool = True) -> pd.DataFrame:
    if p.empty:
        return p
    if usar_anos:
        a0, a1 = st.session_state["f_anos"]
        p = p[p["ano"].between(a0, a1)]
    u = ufs_ativas()
    return p[p["uf"].isin(u)] if u is not None else p


def f_comex(c: pd.DataFrame, usar_paises: bool = True, usar_anos: bool = True) -> pd.DataFrame:
    if c.empty:
        return c
    if usar_anos:
        a0, a1 = st.session_state["f_anos"]
        c = c[c["ano"].between(a0, a1)]
    u = ufs_ativas()
    if u is not None:
        c = c[c["uf"].isin(u)]
    if st.session_state["f_produtos"]:
        c = c[c["produto"].isin(st.session_state["f_produtos"])]
    if usar_paises and st.session_state["f_paises"]:
        c = c[c["pais"].isin(st.session_state["f_paises"])]
    return c


def col_valor() -> tuple[str, str]:
    return ("fob_brl", "R$") if st.session_state["f_moeda"] == "R$" else ("fob_usd", "US$")


# =============================================================================
# 5. ESTATÍSTICA E PREVISÃO
# =============================================================================
def prever(y, h: int, sazonal: int | None = 12):
    """Holt-Winters amortecido (statsmodels), com fallback linear. Banda ≈ 95% pelos resíduos."""
    y = np.asarray(y, dtype=float)
    y = y[np.isfinite(y)]
    if len(y) < 4:
        return np.full(h, np.nan), np.full(h, np.nan), np.full(h, np.nan)
    try:
        from statsmodels.tsa.holtwinters import ExponentialSmoothing

        usa_saz = bool(sazonal) and len(y) >= 2 * sazonal + 2
        m = ExponentialSmoothing(y, trend="add", damped_trend=True,
                                 seasonal="add" if usa_saz else None,
                                 seasonal_periods=sazonal if usa_saz else None,
                                 initialization_method="estimated").fit()
        fc, resid = np.asarray(m.forecast(h)), y - np.asarray(m.fittedvalues)
    except Exception:
        t = np.arange(len(y))
        a, b = np.polyfit(t, y, 1)
        fc, resid = a * np.arange(len(y), len(y) + h) + b, y - (a * t + b)
    banda = 1.96 * np.nanstd(resid) * np.sqrt(np.arange(1, h + 1))
    fc = np.maximum(fc, 0)
    return fc, np.maximum(fc - banda, 0), fc + banda


def _prev_linear(y: np.ndarray, h: int):
    t = np.arange(len(y))
    a, b = np.polyfit(t, y, 1)
    fc = a * np.arange(len(y), len(y) + h) + b
    banda = 1.96 * np.std(y - (a * t + b)) * np.sqrt(1 + np.arange(1, h + 1) / len(y))
    return np.maximum(fc, 0), np.maximum(fc - banda, 0), fc + banda


def _prev_ingenuo(y: np.ndarray, h: int, sazonal: int | None):
    if sazonal and len(y) >= sazonal:
        fc = np.array([y[-sazonal + (i % sazonal)] for i in range(h)])
        erro = np.std(y[sazonal:] - y[:-sazonal]) if len(y) > sazonal else np.std(np.diff(y))
        banda = 1.96 * erro * np.sqrt(1 + np.arange(h) // sazonal)
    else:
        fc = np.full(h, y[-1])
        banda = 1.96 * np.std(np.diff(y)) * np.sqrt(np.arange(1, h + 1))
    return fc, np.maximum(fc - banda, 0), fc + banda


MODELOS = {
    "Ingênuo (referência)": lambda y, h, s: _prev_ingenuo(y, h, s),
    "Regressão linear (tendência)": lambda y, h, s: _prev_linear(y, h),
    "Holt-Winters amortecido": lambda y, h, s: prever(y, h, s),
}


def avaliar_modelos(y: pd.Series, n_teste: int, sazonal: int | None) -> tuple[pd.DataFrame, dict]:
    """Separação temporal: treina com tudo antes dos últimos `n_teste` pontos e mede o erro neles."""
    yv = y.to_numpy(dtype=float)
    treino, teste = yv[:-n_teste], yv[-n_teste:]
    linhas, prevs = [], {}
    for nome, f in MODELOS.items():
        fc = f(treino, n_teste, sazonal)[0]
        prevs[nome] = fc
        err = teste - fc
        mape = np.mean(np.abs(err) / np.where(teste == 0, np.nan, np.abs(teste))) * 100
        linhas.append({"Modelo": nome, "MAE": np.mean(np.abs(err)), "RMSE": np.sqrt(np.mean(err ** 2)),
                       "MAPE (%)": mape})
    return pd.DataFrame(linhas), prevs


def correlacao(x: pd.Series, y: pd.Series) -> dict:
    from scipy import stats

    m = pd.concat([x, y], axis=1).dropna()
    n = len(m)
    if n < 4 or m.iloc[:, 0].nunique() < 3 or m.iloc[:, 1].nunique() < 3:
        return {"n": n}
    pr, pp = stats.pearsonr(m.iloc[:, 0], m.iloc[:, 1])
    sr, sp = stats.spearmanr(m.iloc[:, 0], m.iloc[:, 1])
    a, b = np.polyfit(m.iloc[:, 0], m.iloc[:, 1], 1)
    return {"n": n, "pearson": pr, "p_pearson": pp, "spearman": sr, "p_spearman": sp, "inclinacao": a,
            "intercepto": b, "r2": pr ** 2}


def ler_correlacao(r: float, p: float) -> str:
    forca = "muito fraca" if abs(r) < .2 else "fraca" if abs(r) < .4 else "moderada" if abs(r) < .6 else "forte"
    sinal = "positiva" if r > 0 else "negativa"
    sig = "estatisticamente significativa (p < 0,05)" if p < 0.05 else "sem significância estatística (p ≥ 0,05)"
    return f"correlação {sinal} {forca}, {sig}"


def grafico_previsao(hist: pd.Series, fut_idx, fc, li, ls, titulo, eixo_y, cor=VERDE, janela: int = 48) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=list(fut_idx) + list(fut_idx)[::-1], y=list(ls) + list(li)[::-1], fill="toself",
                             fillcolor="rgba(224,122,46,.15)", line=dict(width=0), hoverinfo="skip",
                             name="Intervalo ~95%"))
    hist = hist.iloc[-janela:]
    fig.add_trace(go.Scatter(x=hist.index, y=hist.values, mode="lines", name="Histórico (observado)",
                             line=dict(color=cor)))
    fig.add_trace(go.Scatter(x=fut_idx, y=fc, mode="lines", name="Previsto", line=dict(color=LARANJA, dash="dash")))
    fig.update_yaxes(title=eixo_y)
    return estilo(fig, titulo)


# =============================================================================
# 6. AGREGAÇÕES REUTILIZADAS
# =============================================================================
def _clima_anual(cl: pd.DataFrame) -> pd.DataFrame:
    """Só anos com 12 meses (evita somar chuva de ano incompleto)."""
    return cl.groupby(["local", "pais_iso3", "uf", "ano"], dropna=False).agg(
        precip=("precip_mm", "sum"), meses=("mes", "nunique"), tmax=("temp_max_c", "mean"),
        tmed=("temp_media_c", "mean")).reset_index().query("meses == 12")


def clima_uf_anual(D) -> pd.DataFrame:
    """Chuva/temperatura anual por UF = média dos polos monitorados naquela UF (critério geográfico documentado)."""
    cl = D["clima"]
    if cl.empty:
        return pd.DataFrame()
    ca = _clima_anual(cl[cl["pais_iso3"] == "BRA"])
    return ca.groupby(["uf", "ano"], as_index=False).agg(precip=("precip", "mean"), tmed=("tmed", "mean"),
                                                         tmax=("tmax", "mean"), polos=("local", "nunique"))


def elasticidade_clima(D) -> tuple[float, float, int, pd.DataFrame]:
    """ln(rendimento) ~ ln(chuva) por UF — β = % de variação do rendimento para 1% a mais de chuva."""
    ca, p = clima_uf_anual(D), D["pam"]
    if ca.empty or p.empty:
        return np.nan, np.nan, 0, pd.DataFrame()
    m = ca.merge(p[["uf", "ano", "rendimento_kg_ha"]], on=["uf", "ano"]).dropna()
    m = m[(m["precip"] > 0) & (m["rendimento_kg_ha"] > 0)]
    if len(m) < 8:
        return np.nan, np.nan, len(m), m
    m["lx"] = np.log(m["precip"]) - m.groupby("uf")["precip"].transform(lambda s: np.log(s).mean())
    m["ly"] = np.log(m["rendimento_kg_ha"]) - m.groupby("uf")["rendimento_kg_ha"].transform(lambda s: np.log(s).mean())
    beta, _ = np.polyfit(m["lx"], m["ly"], 1)
    r2 = np.corrcoef(m["lx"], m["ly"])[0, 1] ** 2
    return float(beta), float(r2), len(m), m


def base_anual(D) -> pd.DataFrame:
    """Painel anual nacional (UFs filtradas) que une produção, preço, clima, ENSO e exportação pelo ANO."""
    p = f_pam(D["pam"], usar_anos=False)
    if p.empty:
        return pd.DataFrame()
    an = anual_pam(p, D).rename(columns={"qtd_t": "producao_t", "area_colhida_ha": "area_ha"})
    ca = clima_uf_anual(D)
    if not ca.empty:
        u = ufs_ativas()
        ca = ca[ca["uf"].isin(u)] if u is not None else ca
        cl = ca.groupby("ano").agg(chuva_mm=("precip", "mean"), temp_c=("tmed", "mean"))
        an = an.join(cl, how="left")
    o = D["oni"]
    if not o.empty:
        cont = o.groupby("ano")["oni"].agg(["mean", "count"])
        an = an.join(cont.loc[cont["count"] == 12, "mean"].rename("oni"), how="left")
    c = f_comex(D["comex"], usar_paises=False, usar_anos=False)
    if not c.empty:
        e = c.groupby("ano").agg(usd=("fob_usd", "sum"), kg=("kg_liquido", "sum"), meses=("mes", "nunique"))
        e = e[e["meses"] == 12]
        an = an.join((e["usd"] / e["kg"].replace(0, np.nan)).rename("fob_usd_kg"), how="left")
    a0, a1 = st.session_state["f_anos"]
    return an[(an.index >= a0) & (an.index <= a1)]


ROTULOS = {"producao_t": "Produção (t)", "area_ha": "Área colhida (ha)", "rend": "Produtividade (kg/ha)",
           "preco": "Preço ao produtor (R$/kg, nominal)", "preco_real": "Preço ao produtor (R$/kg, real)",
           "valor_mil_reais": "Valor da produção (mil R$)", "chuva_mm": "Chuva anual (mm)",
           "temp_c": "Temperatura média (°C)", "oni": "ONI médio anual (°C)", "fob_usd_kg": "Preço FOB (US$/kg)"}


# =============================================================================
# 7. DASHBOARD 1 — VISÃO GERAL
# =============================================================================
def pagina_visao_geral(D):
    hero("Visão Geral da cajucultura",
         "Resumo executivo: quanto o Brasil produz, a que preço, com que produtividade e como isso evolui — "
         "calculado com os filtros ativos.",
         ["IBGE · PAM", "MDIC · Comex Stat", "FAOSTAT", "BCB · IPCA"], eyebrow="Dashboard 1")
    chips_filtros()
    p = f_pam(D["pam"])
    if p.empty:
        st.info("Sem dados da PAM para os filtros atuais.")
        return
    an = anual_pam(p, D)
    a = int(an.index[-1])
    u, ant = an.iloc[-1], (an.iloc[-2] if len(an) > 1 else None)
    g = (lambda c: var_pct(u[c], ant[c]) if ant is not None else None)
    p0, p1 = an.iloc[0], an.iloc[-1]
    linha_kpis([
        kpi(f"Produção {a}", f"{compacto(u['qtd_t'])} t", g("qtd_t"), "vs ano anterior"),
        kpi(f"Preço médio {a}", f"R$ {br(u['preco'], 2)}/kg", g("preco"), "ao produtor (valor ÷ produção)",
            tom="marrom"),
        kpi("Área colhida", f"{compacto(u['area_colhida_ha'])} ha", g("area_colhida_ha"), "vs ano anterior"),
        kpi("Produtividade média", f"{br(u['rend'])} kg/ha", g("rend"), "vs ano anterior"),
        kpi("Variação da produção", pct_txt(var_pct(p1["qtd_t"], p0["qtd_t"])), None,
            f"{int(an.index[0])} → {a}"),
        kpi("Variação do preço", pct_txt(var_pct(p1["preco"], p0["preco"])), None,
            f"nominal · {int(an.index[0])} → {a}", tom="marrom"),
    ])

    # ---- destaques automáticos
    por_uf = p.groupby("uf_nome")["qtd_t"].sum().sort_values(ascending=False)
    yoy_p, yoy_q = an["preco"].pct_change(), an["qtd_t"].pct_change()
    itens = [("🏆", "Estado com maior produção", por_uf.index[0],
              f"{br(por_uf.iloc[0] / por_uf.sum() * 100, 1)}% do total no período"),
             ("📈", "Ano de maior produção", str(int(an["qtd_t"].idxmax())), f"{compacto(an['qtd_t'].max())} t"),
             ("📉", "Ano de menor produção", str(int(an["qtd_t"].idxmin())), f"{compacto(an['qtd_t'].min())} t")]
    if yoy_p.notna().any():
        itens.append(("💰", "Maior valorização do preço", str(int(yoy_p.idxmax())),
                      f"{pct_txt(yoy_p.max(), cor=False)} sobre o ano anterior"))
    if yoy_q.notna().any() and yoy_q.min() < 0:
        itens.append(("⚠️", "Maior redução de produção", str(int(yoy_q.idxmin())),
                      f"{pct_txt(yoy_q.min(), cor=False)} sobre o ano anterior"))
    secao("Destaques do período")
    destaques(itens)

    fr, ref = fator_real_anual(D)
    secao("Preço e produção", "O preço ao produtor acompanhou a produção?")
    e, d = st.columns(2)
    fig = go.Figure(go.Scatter(x=an.index, y=an["preco"], mode="lines+markers", name="Nominal",
                               line=dict(color=MARROM), hovertemplate="%{x}: R$ %{y:.2f}/kg<extra>Nominal</extra>"))
    if an["preco_real"].notna().any():
        fig.add_trace(go.Scatter(x=an.index, y=an["preco_real"], mode="lines", name=f"Real (R$ de {ref})",
                                 line=dict(color=MARROM_CLARO, dash="dot"),
                                 hovertemplate="%{x}: R$ %{y:.2f}/kg<extra>Real IPCA</extra>"))
    fig.update_yaxes(title="R$/kg")
    grafico(estilo(fig, "1 · Evolução do preço da castanha ao produtor (R$/kg)"), e)
    cor = np.where(an.index == an["qtd_t"].idxmax(), VERDE_ESC, np.where(an.index == an["qtd_t"].idxmin(),
                                                                          LARANJA, VERDE_MED))
    fig = go.Figure(go.Bar(x=an.index, y=an["qtd_t"], marker_color=cor,
                           hovertemplate="%{x}: %{y:,.0f} t<extra></extra>"))
    fig.update_yaxes(title="toneladas")
    grafico(estilo(fig, "2 · Produção anual (t) · máx. em verde-escuro, mín. em laranja", legenda=False), d)

    e, d = st.columns(2)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=an.index, y=an["qtd_t"], name="Produção (t)", marker_color=VERDE_CLARO,
                         hovertemplate="%{x}: %{y:,.0f} t<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=an.index, y=an["preco"], name="Preço (R$/kg)", mode="lines+markers",
                             line=dict(color=MARROM), hovertemplate="R$ %{y:.2f}/kg<extra></extra>"), secondary_y=True)
    fig.update_yaxes(title_text="t", secondary_y=False)
    fig.update_yaxes(title_text="R$/kg", secondary_y=True, showgrid=False)
    grafico(estilo(fig, "3 · Produção × preço"), e)
    fig = go.Figure(go.Scatter(x=an.index, y=an["rend"], mode="lines+markers", line=dict(color=VERDE),
                               fill="tozeroy", fillcolor="rgba(64,145,108,.12)",
                               hovertemplate="%{x}: %{y:,.0f} kg/ha<extra></extra>"))
    fig.update_yaxes(title="kg/ha")
    grafico(estilo(fig, "6 · Produtividade média (kg/ha)", legenda=False), d)

    secao("Estados produtores", "Quem concentra a produção? Clique para filtrar todo o app.")
    e, d = st.columns([1.2, 1])
    rk = p.groupby(["uf", "uf_nome"], as_index=False)["qtd_t"].sum().sort_values("qtd_t", ascending=False).head(12)
    rk["cor"] = np.where(rk["uf"].isin(FOCO_UFS), VERDE_ESC, VERDE_MED)
    rk["cor"] = np.where(rk["uf"].isin(st.session_state["f_ufs"]), LARANJA, rk["cor"])
    fig = go.Figure(go.Bar(x=rk["qtd_t"], y=rk["uf_nome"], orientation="h", marker_color=rk["cor"],
                           customdata=rk[["uf"]], hovertemplate="%{y}: %{x:,.0f} t<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    grafico(estilo(fig, "4 · Ranking dos estados (t, soma do período)", h=400, legenda=False), e, key="vg_rank",
            on_select=partial(cb_grafico, "vg_rank", "f_ufs", [v[0] for v in etl.UFS.values()]),
            selection_mode="points")
    part = dobrar_outros(p.groupby("uf_nome", as_index=False)["qtd_t"].sum(), "uf_nome",
                         por_uf.index[:6].tolist()).groupby("uf_nome", as_index=False)["qtd_t"].sum()
    ordem = por_uf.index[:6].tolist()
    fig = px.pie(part, names="uf_nome", values="qtd_t", hole=.55, color="uf_nome",
                 color_discrete_map=mapa_cores(ordem), category_orders={"uf_nome": ordem + ["Outros"]})
    fig.update_traces(textinfo="percent", hovertemplate="%{label}: %{value:,.0f} t (%{percent})<extra></extra>",
                      sort=False)
    grafico(estilo(fig, "5 · Participação na produção (%)", h=400), d)

    # ---- mercado externo (resumo)
    c = f_comex(D["comex"])
    vcol, moeda = col_valor()
    cards = []
    if not c.empty:
        fim = c["data"].max()
        ult = c[c["data"] > fim - pd.DateOffset(months=12)]
        ant12 = c[(c["data"] <= fim - pd.DateOffset(months=12)) & (c["data"] > fim - pd.DateOffset(months=24))]
        cards.append(kpi("Exportações · 12 meses", compacto(ult[vcol].sum(), moeda + " "),
                         var_pct(ult[vcol].sum(), ant12[vcol].sum()), f"até {fim:%m/%Y}", tom="laranja"))
        pr, pr0 = (ult["fob_usd"].sum() / max(ult["kg_liquido"].sum(), 1),
                   ant12["fob_usd"].sum() / max(ant12["kg_liquido"].sum(), 1))
        cards.append(kpi("Preço médio exportado", f"US$ {br(pr, 2)}/kg", var_pct(pr, pr0), "FOB · 12 meses",
                         tom="laranja"))
        call = f_comex(D["comex"], usar_paises=False)
        ult_all = call[call["data"] > fim - pd.DateOffset(months=12)]
        sh = ult_all.loc[ult_all["pais"] == "Estados Unidos", "fob_usd"].sum() / max(ult_all["fob_usd"].sum(), 1)
        cards.append(kpi("Fatia dos EUA", f"{br(sh * 100, 1)}%", None, "das exportações (12m)", tom="laranja"))
    cards.append(kpi(f"Valor da produção {a}", compacto(u["valor_mil_reais"] * 1000, "R$ "), g("valor_mil_reais"),
                     "IBGE/PAM", tom="marrom"))
    f = D["fao"]
    if not f.empty:
        q = f[(f["elemento"] == "Production") & (f["item_cod"] == "217") & (f["iso3"].str.len() == 3)
              & (f["iso3"] != "WLD")]
        if not q.empty:
            af = q["ano"].max()
            r = q[q["ano"] == af].sort_values("valor", ascending=False).reset_index(drop=True)
            pos = r.index[r["iso3"] == "BRA"]
            mundo = f[(f["iso3"] == "WLD") & (f["elemento"] == "Production") & (f["ano"] == af)]["valor"].sum() \
                or r["valor"].sum()
            if len(pos):
                cards.append(kpi(f"Brasil no mundo {af}", f"{pos[0] + 1}º produtor", None,
                                 f"{br(r.loc[pos[0], 'valor'] / mundo * 100, 1)}% da produção (FAO)"))
    secao("Mercado externo e posição global")
    linha_kpis(cards)

    txt = []
    dq = var_pct(p1["qtd_t"], p0["qtd_t"])
    if np.isfinite(dq):
        txt.append(f"A produção {'aumentou' if dq > 0 else 'diminuiu'} <b>{pct_txt(dq, cor=False)}</b> entre "
                   f"{int(an.index[0])} e {a}.")
    if an["preco_real"].notna().sum() >= 2:
        dr = var_pct(an["preco_real"].iloc[-1], an["preco_real"].dropna().iloc[0])
        txt.append(f"Descontada a inflação (IPCA), o preço ao produtor {'valorizou' if dr > 0 else 'desvalorizou'} "
                   f"<b>{pct_txt(dr, cor=False)}</b> no período.")
    if len(por_uf) >= 3:
        top3 = por_uf.iloc[:3].sum() / por_uf.sum()
        txt.append(f"Os três maiores estados ({', '.join(por_uf.index[:3])}) concentram <b>{br(top3 * 100, 1)}%</b> "
                   f"da produção do período.")
    if len(an) >= 6:
        h = len(an) // 2
        dr_ = var_pct(an["rend"].iloc[h:].mean(), an["rend"].iloc[:h].mean())
        txt.append(f"A produtividade média da 2ª metade do período ficou <b>{pct_txt(dr_, cor=False)}</b> em relação "
                   f"à 1ª metade.")
    conclusoes(txt)


# =============================================================================
# 8. DASHBOARD 2 — ANÁLISE DE PREÇOS
# =============================================================================
def pagina_precos(D):
    hero("Análise de Preços", "Preço recebido pelo produtor (IBGE), preço de exportação (MDIC), preços "
         "internacionais (FAO) e o efeito do tarifaço dos EUA.",
         ["Nominal e real (IPCA)", "Mensal e anual", "Sazonalidade"], eyebrow="Dashboard 2")
    chips_filtros(externo=True)
    t1, t2, t3, t4 = st.tabs(["🌰 Preço ao produtor", "🚢 Preço de exportação", "🌍 Preços internacionais",
                              "🇺🇸 Tarifaço EUA"])
    with t1:
        precos_produtor(D)
    with t2:
        precos_exportacao(D)
    with t3:
        mundo_precos(D)
    with t4:
        tarifaco(D)


def precos_produtor(D):
    p = f_pam(D["pam"])
    if p.empty:
        st.info("Sem dados da PAM para os filtros atuais.")
        return
    an = anual_pam(p, D)
    fr, ref = fator_real_anual(D)
    medio = an["valor_mil_reais"].sum() / an["qtd_t"].sum()
    yoy = an["preco"].pct_change()
    linha_kpis([
        kpi("Preço médio do período", f"R$ {br(medio, 2)}/kg", None, "ponderado pela produção", tom="marrom"),
        kpi("Preço mínimo", f"R$ {br(an['preco'].min(), 2)}/kg", None, f"em {int(an['preco'].idxmin())}"),
        kpi("Preço máximo", f"R$ {br(an['preco'].max(), 2)}/kg", None, f"em {int(an['preco'].idxmax())}"),
        kpi("Variação anual", pct_txt(yoy.iloc[-1]) if len(an) > 1 else "—", None,
            f"{int(an.index[-1])} vs {int(an.index[-1]) - 1}"),
        kpi(f"Preço nominal {int(an.index[-1])}", f"R$ {br(an['preco'].iloc[-1], 2)}/kg", None, "valor corrente",
            tom="marrom"),
        kpi(f"Preço real {int(an.index[-1])}", f"R$ {br(an['preco_real'].iloc[-1], 2)}/kg"
            if np.isfinite(an["preco_real"].iloc[-1]) else "—", None, f"R$ de {ref} (IPCA)" if ref else "sem IPCA",
            tom="marrom"),
    ])
    nota("Preço ao produtor = <b>valor da produção ÷ quantidade produzida</b> (IBGE/PAM), anual. "
         "A variação mensal e a sazonalidade usam o preço de exportação (aba ao lado), que é mensal.")

    e, d = st.columns(2)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=an.index, y=an["preco"], mode="lines+markers", name="Nominal", line=dict(color=MARROM)))
    if an["preco_real"].notna().any():
        fig.add_trace(go.Scatter(x=an.index, y=an["preco_real"], mode="lines+markers", name=f"Real (R$ de {ref})",
                                 line=dict(color=VERDE)))
    fig.update_traces(hovertemplate="%{x}: R$ %{y:.2f}/kg")
    fig.update_yaxes(title="R$/kg")
    grafico(estilo(fig, "Evolução histórica: nominal × corrigido pela inflação"), e)

    por_uf = p.groupby("uf")["qtd_t"].sum().sort_values(ascending=False)
    ufs = list(dict.fromkeys([u for u in FOCO_UFS if u in por_uf.index] + por_uf.index[:5].tolist()))[:6]
    pu = p[p["uf"].isin(ufs)]
    fig = px.line(pu, x="ano", y="preco_r_kg", color="uf", markers=True, color_discrete_map=mapa_cores(ufs),
                  category_orders={"uf": ufs}, labels={"preco_r_kg": "R$/kg", "ano": "", "uf": ""})
    fig.update_traces(hovertemplate="%{x}: R$ %{y:.2f}/kg")
    grafico(estilo(fig, "Comparação entre estados (R$/kg nominal)"), d)

    e, d = st.columns([1.2, 1])
    hm = p[p["uf"].isin(por_uf.index[:12])].pivot_table(index="uf", columns="ano", values="preco_r_kg")
    hm = hm.loc[[u for u in por_uf.index[:12] if u in hm.index]]
    fig = px.imshow(hm, color_continuous_scale=SEQ_CASTANHA, aspect="auto",
                    labels=dict(color="R$/kg", x="", y=""))
    fig.update_traces(hovertemplate="%{y} · %{x}<br>R$ %{z:.2f}/kg<extra></extra>")
    grafico(estilo(fig, "Mapa de calor do preço · estado × ano"), e)
    sc = an.reset_index()
    fig = px.scatter(sc, x="qtd_t", y="preco_real" if sc["preco_real"].notna().any() else "preco", text="ano",
                     labels={"qtd_t": "Produção (t)", "preco_real": f"Preço real (R$ de {ref}/kg)", "preco": "R$/kg"},
                     color_discrete_sequence=[MARROM])
    fig.update_traces(textposition="top center", textfont=dict(size=9, color=TINTA2),
                      marker=dict(size=10, line=dict(width=1.5, color="white")))
    grafico(estilo(fig, "Preço médio × volume produzido", legenda=False), d)

    # ---- análises automáticas
    txt = []
    if yoy.notna().sum() >= 3:
        alta, baixa = yoy.nlargest(3), yoy.nsmallest(3)
        txt.append("Maiores valorizações anuais: " + ", ".join(f"<b>{int(a)}</b> ({pct_txt(v, cor=False)})"
                                                                for a, v in alta.items() if v > 0) + ".")
        neg = [(a, v) for a, v in baixa.items() if v < 0]
        if neg:
            txt.append("Desvalorizações: " + ", ".join(f"<b>{int(a)}</b> ({pct_txt(v, cor=False)})"
                                                       for a, v in neg) + ".")
        cv = an["preco_real"].std() / an["preco_real"].mean() if an["preco_real"].notna().sum() > 2 else np.nan
        if np.isfinite(cv):
            txt.append(f"Oscilação do preço real: coeficiente de variação de <b>{br(cv * 100, 1)}%</b> "
                       f"({'alta' if cv > .25 else 'moderada' if cv > .12 else 'baixa'} volatilidade).")
    ult = p[p["ano"] == p["ano"].max()]
    ult = ult[ult["qtd_t"] >= 100].dropna(subset=["preco_r_kg"])
    if len(ult) >= 2:
        mx, mn = ult.loc[ult["preco_r_kg"].idxmax()], ult.loc[ult["preco_r_kg"].idxmin()]
        txt.append(f"Diferença regional em {int(ult['ano'].iloc[0])}: <b>{mx['uf']}</b> R$ {br(mx['preco_r_kg'], 2)}/kg "
                   f"× <b>{mn['uf']}</b> R$ {br(mn['preco_r_kg'], 2)}/kg (estados com ≥ 100 t).")
    r = correlacao(an["qtd_t"].pct_change(), an["preco_real"].pct_change() if an["preco_real"].notna().any()
                   else an["preco"].pct_change())
    if "spearman" in r:
        txt.append(f"Oferta × preço (variações anuais, n = {r['n']}): {ler_correlacao(r['spearman'], r['p_spearman'])} "
                   f"(Spearman ρ = {br(r['spearman'], 2)}). Isso indica associação, <b>não</b> que a produção "
                   f"tenha causado a variação do preço — câmbio, mercado internacional e estoques também pesam.")
    conclusoes(txt, "Análises automáticas · preço ao produtor")


def precos_exportacao(D):
    c = f_comex(D["comex"])
    vcol, moeda = col_valor()
    if c.empty:
        st.info("Sem exportações para os filtros atuais.")
        return
    m = c.groupby("data").agg(v=(vcol, "sum"), kg=("kg_liquido", "sum"), usd=("fob_usd", "sum"))
    m = m.asfreq("MS")
    m["preco"] = m["usd"] / m["kg"].replace(0, np.nan)
    fim = m.index.max()
    u12, a12 = m[m.index > fim - pd.DateOffset(months=12)], \
        m[(m.index <= fim - pd.DateOffset(months=12)) & (m.index > fim - pd.DateOffset(months=24))]
    p12 = u12["usd"].sum() / max(u12["kg"].sum(), 1)
    pa12 = a12["usd"].sum() / max(a12["kg"].sum(), 1)
    vm = m["preco"].pct_change()
    linha_kpis([
        kpi("Preço FOB médio · 12m", f"US$ {br(p12, 2)}/kg", None, f"até {fim:%m/%Y}", tom="laranja"),
        kpi("Mínimo mensal", f"US$ {br(m['preco'].min(), 2)}/kg", None, f"{m['preco'].idxmin():%m/%Y}"),
        kpi("Máximo mensal", f"US$ {br(m['preco'].max(), 2)}/kg", None, f"{m['preco'].idxmax():%m/%Y}"),
        kpi("Variação mensal", pct_txt(vm.iloc[-1]), None, f"{fim:%m/%Y} vs mês anterior"),
        kpi("Variação anual", pct_txt(var_pct(p12, pa12)), None, "12m vs 12m anteriores"),
        kpi("Valor exportado · 12m", compacto(u12["v"].sum(), moeda + " "), var_pct(u12["v"].sum(), a12["v"].sum()),
            "vs 12m anteriores", tom="laranja"),
    ])

    gran = st.segmented_control("Granularidade", ["Mensal", "Anual"], default="Mensal", key="pe_gran")
    chave = "data" if gran != "Anual" else "ano"
    s = c.groupby(chave).agg(v=(vcol, "sum"), kg=("kg_liquido", "sum"), usd=("fob_usd", "sum")).reset_index()
    s["preco"] = s["usd"] / s["kg"].replace(0, np.nan)
    e, d = st.columns(2)
    fig = px.line(s, x=chave, y="preco", labels={"preco": "US$/kg", chave: ""}, color_discrete_sequence=[LARANJA],
                  markers=gran == "Anual")
    fig.update_traces(hovertemplate="%{x}<br>US$ %{y:.2f}/kg<extra></extra>")
    grafico(estilo(fig, "Evolução do preço médio FOB (US$/kg)", legenda=False), e)
    fig = px.bar(s, x=chave, y="v", labels={"v": f"FOB ({moeda})", chave: ""}, color_discrete_sequence=[VERDE])
    fig.update_traces(hovertemplate=f"%{{x}}<br>{moeda} %{{y:,.0f}}<extra></extra>")
    grafico(estilo(fig, f"Valor exportado ({moeda})", legenda=False), d)

    e, d = st.columns(2)
    v = (vm * 100).dropna().iloc[-36:]
    fig = go.Figure(go.Bar(x=v.index, y=v.values, marker_color=np.where(v.values >= 0, VERDE_MED, VERMELHO),
                           hovertemplate="%{x|%m/%Y}: %{y:+.1f}%<extra></extra>"))
    fig.update_yaxes(title="% vs mês anterior")
    grafico(estilo(fig, "Variação percentual mensal do preço (últimos 36 meses)", legenda=False), e)
    hm = m.assign(ano=m.index.year, mes=m.index.month).pivot_table(index="ano", columns="mes", values="preco")
    hm = hm.rename(columns=dict(enumerate(["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out",
                                            "nov", "dez"], start=1)))
    fig = px.imshow(hm, color_continuous_scale=SEQ_CASTANHA, aspect="auto", labels=dict(color="US$/kg", x="", y=""))
    fig.update_traces(hovertemplate="%{y} · %{x}<br>US$ %{z:.2f}/kg<extra></extra>")
    grafico(estilo(fig, "Mapa de calor do preço · mês × ano"), d)

    e, d = st.columns([1, 1.2])
    sz = m.dropna(subset=["preco"]).assign(mes=lambda x: x.index.month)
    sz["desvio"] = sz["preco"] / sz["preco"].rolling(12, center=True, min_periods=6).mean() - 1
    fig = px.box(sz, x="mes", y="desvio", color_discrete_sequence=[MARROM_CLARO],
                 labels={"desvio": "desvio da média móvel de 12 meses", "mes": "mês"})
    fig.update_yaxes(tickformat=".0%")
    grafico(estilo(fig, "Sazonalidade: preço em cada mês vs tendência", legenda=False), e)
    dest = (f_comex(D["comex"], usar_paises=False).groupby("pais")[vcol].sum()
            .sort_values(ascending=False).head(10).reset_index())
    dest["cor"] = np.where(dest["pais"].isin(st.session_state["f_paises"]), LARANJA, VERDE)
    fig = go.Figure(go.Bar(x=dest[vcol], y=dest["pais"], orientation="h", marker_color=dest["cor"],
                           customdata=dest[["pais"]],
                           hovertemplate=f"%{{y}}<br>{moeda} %{{x:,.0f}}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    grafico(estilo(fig, "Top destinos · clique para filtrar", legenda=False), d, key="g_destinos",
            on_select=partial(cb_grafico, "g_destinos", "f_paises", D["comex"]["pais"].unique().tolist()),
            selection_mode="points")

    ordem_uf = D["comex"].groupby("uf")["fob_usd"].sum().sort_values(ascending=False).index.tolist()
    top = ordem_uf[:5]
    s = dobrar_outros(c, "uf", top).groupby([pd.Grouper(key="data", freq="QS"), "uf"], as_index=False)[vcol].sum()
    fig = px.line(s, x="data", y=vcol, color="uf", color_discrete_map=mapa_cores(top),
                  category_orders={"uf": top + ["Outros"]}, labels={vcol: f"FOB ({moeda})", "data": "", "uf": ""})
    grafico(estilo(fig, f"Exportações trimestrais por estado de origem ({moeda})"))

    txt = []
    prof = sz.groupby("mes")["desvio"].mean().dropna()
    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    if len(prof) == 12 and len(sz) >= 24:
        txt.append(f"Sazonalidade: o preço costuma ficar mais alto em <b>{nomes[prof.idxmax() - 1]}</b> "
                   f"({pct_txt(prof.max(), cor=False)} sobre a tendência) e mais baixo em "
                   f"<b>{nomes[prof.idxmin() - 1]}</b> ({pct_txt(prof.min(), cor=False)}).")
    vv = vm.dropna()
    if len(vv) >= 12:
        txt.append(f"Oscilações relevantes: <b>{int((vv.abs() > .10).sum())}</b> meses com variação acima de ±10% "
                   f"(maior alta {vv.idxmax():%m/%Y}: {pct_txt(vv.max(), cor=False)}; maior queda "
                   f"{vv.idxmin():%m/%Y}: {pct_txt(vv.min(), cor=False)}).")
    if np.isfinite(var_pct(p12, pa12)):
        txt.append(f"Nos últimos 12 meses o preço FOB {'valorizou' if p12 > pa12 else 'desvalorizou'} "
                   f"<b>{pct_txt(var_pct(p12, pa12), cor=False)}</b> sobre os 12 meses anteriores.")
    conclusoes(txt, "Análises automáticas · exportação")


# ---- mercado mundial (FAO): produção vai para o Dashboard 3, preços para o Dashboard 2
def _fao_paises(D):
    f = D["fao"]
    if f.empty:
        return f, f
    a0, a1 = st.session_state["f_anos"]
    f = f[f["ano"].between(a0, a1)]
    return f, f[(f["iso3"].str.len() == 3) & (f["iso3"] != "WLD")]


def _selecao_paises(paises: pd.DataFrame, D, chave: str) -> tuple[list, dict]:
    prod = paises[(paises["dominio"] == "QCL") & (paises["elemento"] == "Production")]
    ordem_hist = [x for x in D["fao"].query("elemento == 'Production' and dominio == 'QCL'")
                  .groupby("pais")["valor"].sum().sort_values(ascending=False).index.tolist() if x != "World"]
    opc = paises["pais"].dropna().unique().tolist()
    st.session_state["f_paises_mundo"] = [x for x in st.session_state["f_paises_mundo"] if x in opc]
    padrao = []
    if not prod.empty:
        ult = prod[prod["ano"] == prod["ano"].max()].sort_values("valor", ascending=False)
        padrao = list(dict.fromkeys(ult["pais"].head(5).tolist() + ["Brazil"]))
    st.multiselect("Países para comparar (até 8)", opc, key="f_paises_mundo", max_selections=8,
                   placeholder="Padrão: 5 maiores produtores + Brasil")
    sel = st.session_state["f_paises_mundo"] or [x for x in padrao if x in opc]
    cores = mapa_cores([x for x in ordem_hist if x in sel] + [x for x in sel if x not in ordem_hist])
    return sel, cores


def mundo_precos(D):
    _, paises = _fao_paises(D)
    if paises.empty:
        st.info("Sem dados da FAO ainda. Rode a carga 'fao'.")
        return
    sel, cores = _selecao_paises(paises, D, "pr")
    tcl = paises[(paises["dominio"] == "TCL") & (paises["item_cod"] == "230")]
    pp = paises[(paises["dominio"] == "PP") & paises["elemento"].str.contains("USD", na=False)]
    e, d = st.columns(2)
    if not tcl.empty:
        v = tcl[tcl["elemento"] == "Export value"].pivot_table(index=["pais", "ano"], values="valor") \
            .rename(columns={"valor": "v"})
        q = tcl[tcl["elemento"] == "Export quantity"].pivot_table(index=["pais", "ano"], values="valor") \
            .rename(columns={"valor": "q"})
        uv = v.join(q, how="inner").reset_index()
        uv["usd_kg"] = uv["v"] * 1000 / (uv["q"] * 1000).replace(0, np.nan)
        uv = uv[uv["pais"].isin(sel)]
        fig = px.line(uv, x="ano", y="usd_kg", color="pais", markers=True, color_discrete_map=cores,
                      labels={"usd_kg": "US$/kg", "ano": "", "pais": ""})
        grafico(estilo(fig, "Preço de exportação da amêndoa (US$/kg)"), e)
    if not pp.empty:
        fig = px.line(pp[pp["pais"].isin(sel)], x="ano", y="valor", color="pais", markers=True,
                      color_discrete_map=cores, labels={"valor": "US$/t", "ano": "", "pais": ""})
        grafico(estilo(fig, "Preço ao produtor — castanha com casca (US$/t)"), d)
    if not tcl.empty:
        secao(f"Maiores exportadores de amêndoa · {tcl['ano'].max()}")
        ex = tcl[(tcl["elemento"] == "Export value") & (tcl["ano"] == tcl["ano"].max())] \
            .sort_values("valor", ascending=False).head(15)[["pais", "valor"]].reset_index(drop=True)
        ex["part"] = ex["valor"] / ex["valor"].sum()
        st.dataframe(ex, hide_index=True, width="stretch", column_config={
            "pais": "País", "valor": st.column_config.NumberColumn("Exportação (mil US$)", format="localized"),
            "part": st.column_config.ProgressColumn("Fatia (top 15)", format="percent", min_value=0, max_value=1)})
    st.caption("Fonte: FAOSTAT (TCL item 230 — amêndoa; PP item 217 — castanha com casca). Valores em dólares correntes.")


def periodos_tarifa(t: pd.DataFrame) -> pd.DataFrame:
    if t.empty:
        return t
    t = t.sort_values("inicio").copy()
    t["fim_ef"] = t["fim"].fillna(pd.Timestamp(dt.date.today()))
    return t


def tarifaco(D):
    t = periodos_tarifa(D["tarifa"])
    c = f_comex(D["comex"], usar_paises=False, usar_anos=False)
    vcol, moeda = col_valor()
    if c.empty or t.empty:
        st.info("Carregue 'comex' e 'tarifa' para esta análise.")
        return
    atual = t.iloc[-1]
    nota(f"<b>Situação vigente</b> (desde {atual['inicio']:%d/%m/%Y}): castanha de caju paga "
         f"<b>{br(atual['aliquota_caju_pct'], 0)}%</b> adicional; a tarifa geral sobre o Brasil é "
         f"<b>{br(atual['aliquota_geral_brasil_pct'], 0)}%</b>. {atual['descricao']}. "
         "A tabela <code>tarifa_eua</code> é de referência — confira as ordens oficiais e edite no Supabase.")

    e, d = st.columns([1, 1.6])
    tt = pd.concat([t, t.tail(1).assign(inicio=t["fim_ef"].iloc[-1])])
    tl = tt.melt(id_vars="inicio", value_vars=["aliquota_caju_pct", "aliquota_geral_brasil_pct"],
                 var_name="s", value_name="pct")
    tl["s"] = tl["s"].map({"aliquota_caju_pct": "Castanha de caju", "aliquota_geral_brasil_pct": "Geral Brasil"})
    tl = tl.sort_values("s", ascending=False, kind="stable")
    tl = tl[tl["inicio"] >= "2024-07-01"]
    fig = px.line(tl, x="inicio", y="pct", color="s", line_shape="hv",
                  color_discrete_map={"Castanha de caju": LARANJA, "Geral Brasil": CAT[0]},
                  labels={"pct": "% adicional", "inicio": "", "s": ""},
                  category_orders={"s": ["Geral Brasil", "Castanha de caju"]})
    fig.update_traces(selector=dict(name="Geral Brasil"), line=dict(dash="dot"))
    grafico(estilo(fig, "Linha do tempo das tarifas"), e)

    us = c[c["pais"] == "Estados Unidos"].groupby("data").agg(v=(vcol, "sum"), kg=("kg_liquido", "sum"),
                                                             usd=("fob_usd", "sum"))
    tot = c.groupby("data").agg(vt=(vcol, "sum"))
    m = tot.join(us, how="left").fillna(0)
    m["share"] = m["v"] / m["vt"].replace(0, np.nan) * 100
    m = m[m.index >= "2022-01-01"]
    fig = go.Figure(go.Bar(x=m.index, y=m["v"], marker_color=VERDE, name="EUA",
                           hovertemplate=f"%{{x|%m/%Y}}<br>{moeda} %{{y:,.0f}}<extra></extra>"))
    for _, r in t[t["aliquota_caju_pct"] > 0].iterrows():
        fig.add_vrect(x0=r["inicio"], x1=r["fim_ef"], fillcolor=LARANJA, opacity=0.12, line_width=0,
                      annotation_text=f"{br(r['aliquota_caju_pct'], 0)}%", annotation_position="top left",
                      annotation_font_color=TINTA2)
    grafico(estilo(fig, f"Exportações para os EUA ({moeda}) · faixas = tarifa em vigor", legenda=False), d)

    fig = px.line(m.reset_index(), x="data", y="share", labels={"share": "% do valor exportado", "data": ""},
                  color_discrete_sequence=[CAT[0]])
    for _, r in t[t["aliquota_caju_pct"] > 0].iterrows():
        fig.add_vrect(x0=r["inicio"], x1=r["fim_ef"], fillcolor=LARANJA, opacity=0.12, line_width=0)
    grafico(estilo(fig, "Fatia dos EUA nas exportações brasileiras", h=300, legenda=False))

    secao("Antes, durante e depois")
    fases = [(r["descricao"][:48], r["inicio"], r["fim_ef"], r["aliquota_caju_pct"])
             for _, r in t[t["inicio"] >= "2025-01-01"].iterrows()]
    primeiro = t[t["inicio"] >= "2025-01-01"]["inicio"].min()
    if pd.notna(primeiro):
        fases.insert(0, ("12 meses antes (referência)", primeiro - pd.DateOffset(months=12),
                         primeiro - pd.DateOffset(days=1), 0.0))
    linhas = []
    for nome, i, f_, aliq in fases:
        j = c[(c["data"] >= i.to_period("M").to_timestamp()) & (c["data"] <= f_)]
        meses = max(j["data"].nunique(), 1)
        ju, jo = j[j["pais"] == "Estados Unidos"], j[j["pais"] != "Estados Unidos"]
        linhas.append({"Fase": nome, "Tarifa caju (%)": aliq, "Meses": j["data"].nunique(),
                       f"EUA/mês ({moeda})": ju[vcol].sum() / meses,
                       "EUA t/mês": ju["kg_liquido"].sum() / meses / 1000,
                       "US$/kg EUA": ju["fob_usd"].sum() / max(ju["kg_liquido"].sum(), 1),
                       f"Outros destinos/mês ({moeda})": jo[vcol].sum() / meses,
                       "US$/kg outros": jo["fob_usd"].sum() / max(jo["kg_liquido"].sum(), 1)})
    tab = pd.DataFrame(linhas)
    st.dataframe(tab, hide_index=True, width="stretch", column_config={
        k: st.column_config.NumberColumn(k, format="localized") for k in tab.columns if k not in ("Fase",)} |
        {"US$/kg EUA": st.column_config.NumberColumn(format="%.2f"),
         "US$/kg outros": st.column_config.NumberColumn(format="%.2f")})

    secao("Perda estimada nas vendas aos EUA")
    aviso("<span class='sim'>ESTIMATIVA</span>Contrafactual = média do mesmo mês nos 3 anos anteriores × tendência "
          "dos 12 meses pré-tarifa. Perda = contrafactual − realizado, apenas nos meses com tarifa sobre a castanha.")
    us_uf = c[c["pais"] == "Estados Unidos"].groupby(["uf", "data"])[vcol].sum().unstack(0).fillna(0)
    tarifados = [d_ for d_ in us_uf.index
                 if any((d_ >= r["inicio"].to_period("M").to_timestamp()) and (d_ <= r["fim_ef"])
                        for _, r in t[t["aliquota_caju_pct"] > 0].iterrows())]
    if not tarifados:
        st.info("Nenhum mês tarifado no período com dados.")
        return
    ini_tar = min(tarifados)
    pre = us_uf[(us_uf.index < ini_tar) & (us_uf.index >= ini_tar - pd.DateOffset(months=12))].sum()
    pre_ant = us_uf[(us_uf.index < ini_tar - pd.DateOffset(months=12))
                    & (us_uf.index >= ini_tar - pd.DateOffset(months=24))].sum()
    tend = (pre / pre_ant.replace(0, np.nan)).clip(0.5, 1.5).fillna(1)
    reg = []
    for d_ in tarifados:
        hist = us_uf[us_uf.index.isin([d_ - pd.DateOffset(years=k) for k in (1, 2, 3)])].mean()
        cf = hist * tend
        for uf in us_uf.columns:
            reg.append({"data": d_, "uf": uf, "contrafactual": cf[uf], "realizado": us_uf.loc[d_, uf]})
    perdas = pd.DataFrame(reg)
    perdas["perda"] = perdas["contrafactual"] - perdas["realizado"]
    tot_p = perdas["perda"].sum()
    mens = perdas.groupby("data")[["contrafactual", "realizado", "perda"]].sum().reset_index()
    linha_kpis([
        kpi("Perda estimada", compacto(tot_p, moeda + " "), None, f"{len(tarifados)} meses tarifados", tom="laranja"),
        kpi("Queda vs contrafactual", f"{br(tot_p / max(mens['contrafactual'].sum(), 1) * 100, 1)}%", None,
            "vendas aos EUA", tom="laranja"),
        kpi("Mês mais afetado", f"{mens.loc[mens['perda'].idxmax(), 'data']:%m/%Y}", None,
            compacto(mens["perda"].max(), moeda + " "), tom="laranja"),
    ])
    e, d = st.columns([1.4, 1])
    mm = mens.melt(id_vars="data", value_vars=["contrafactual", "realizado"], var_name="s", value_name="v")
    mm["s"] = mm["s"].map({"contrafactual": "Sem tarifa (estimado)", "realizado": "Realizado"})
    fig = px.bar(mm, x="data", y="v", color="s", barmode="group",
                 color_discrete_map={"Sem tarifa (estimado)": CINZA_OUTROS, "Realizado": CAT[0]},
                 labels={"v": moeda, "data": "", "s": ""})
    grafico(estilo(fig, "Realizado × contrafactual (EUA)"), e)
    pu = perdas.groupby("uf", as_index=False)["perda"].sum().sort_values("perda", ascending=False)
    pu = pu[pu["perda"].abs() > 0]
    fig = go.Figure(go.Bar(x=pu["perda"], y=pu["uf"], orientation="h", marker_color=LARANJA, customdata=pu[["uf"]],
                           hovertemplate=f"%{{y}}: {moeda} %{{x:,.0f}}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    grafico(estilo(fig, "Perda por estado de origem · clique filtra", legenda=False), d, key="g_perda_uf",
            on_select=partial(cb_grafico, "g_perda_uf", "f_ufs", [v[0] for v in etl.UFS.values()]),
            selection_mode="points")


# =============================================================================
# 9. DASHBOARD 3 — PRODUÇÃO AGRÍCOLA
# =============================================================================
@st.cache_data(ttl=86400, show_spinner=False)
def geo_ufs():
    try:
        r = requests.get("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR",
                         params={"formato": "application/vnd.geo+json", "intrarregiao": "UF", "qualidade": "minima"},
                         timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def pagina_producao(D):
    hero("Produção Agrícola", "Produção, área colhida e produtividade da castanha de caju por estado e região — "
         "com destaque para o Nordeste — e a posição do Brasil no mundo.",
         ["Série agrícola · IBGE/PAM 5457", "Clique no mapa ou nas barras para filtrar"], eyebrow="Dashboard 3")
    chips_filtros()
    t1, t2 = st.tabs(["🇧🇷 Brasil e estados", "🌍 Brasil no mundo"])
    with t1:
        producao_brasil(D)
    with t2:
        mundo_producao(D)


def producao_brasil(D):
    p = f_pam(D["pam"])
    if p.empty:
        st.info("Sem dados da PAM para os filtros atuais.")
        return
    an = anual_pam(p)
    a = int(an.index[-1])
    ult = p[p["ano"] == a]
    part_ne = ult.loc[ult["regiao"] == "Nordeste", "qtd_t"].sum() / max(ult["qtd_t"].sum(), 1)
    linha_kpis([
        kpi(f"Produção total {a}", f"{compacto(an['qtd_t'].iloc[-1])} t",
            var_pct(an["qtd_t"].iloc[-1], an["qtd_t"].iloc[-2]) if len(an) > 1 else None, "vs ano anterior"),
        kpi_indisponivel("Área plantada", "não carregada no banco (PAM var. 8331)"),
        kpi("Área colhida", f"{compacto(an['area_colhida_ha'].iloc[-1])} ha",
            var_pct(an["area_colhida_ha"].iloc[-1], an["area_colhida_ha"].iloc[-2]) if len(an) > 1 else None,
            "vs ano anterior"),
        kpi("Produtividade média", f"{br(an['rend'].iloc[-1])} kg/ha",
            var_pct(an["rend"].iloc[-1], an["rend"].iloc[-2]) if len(an) > 1 else None, "vs ano anterior"),
        kpi("Variação anual", pct_txt(an["qtd_t"].pct_change().iloc[-1]) if len(an) > 1 else "—", None,
            f"produção {a} vs {a - 1}"),
        kpi("Participação do Nordeste", f"{br(part_ne * 100, 1)}%", None, f"da produção selecionada em {a}"),
    ])
    nota("Série <b>agrícola</b> (lavoura permanente, IBGE/PAM). A produção <b>extrativista</b> (IBGE/PEVS) não está "
         "na base e por isso não é somada aqui — as séries não se misturam. Dados municipais e área plantada também "
         "não estão carregados (a coleta atual é por UF).")

    metricas = {"qtd_t": "Quantidade produzida (t)", "area_colhida_ha": "Área colhida (ha)",
                "rendimento_kg_ha": "Rendimento (kg/ha)", "valor_mil_reais": "Valor da produção (mil R$)"}
    e, d = st.columns([2, 1])
    met = e.selectbox("Métrica do mapa e do ranking", list(metricas), format_func=metricas.get, key="br_met")
    ano = d.selectbox("Ano do mapa", sorted(p["ano"].unique(), reverse=True), key="br_ano")
    agg = "mean" if met == "rendimento_kg_ha" else "sum"
    pa = p[p["ano"] == ano].groupby(["uf", "uf_nome", "cod_str", "regiao"], as_index=False)[met].agg(agg)
    pa = pa.sort_values(met, ascending=False)

    secao("Mapa e ranking dos estados", "Onde está a produção? (clique para filtrar)")
    e, d = st.columns([1.15, 1])
    gj = geo_ufs()
    opcoes_uf = [v[0] for v in etl.UFS.values()]
    if gj:
        fig = px.choropleth(pa, geojson=gj, locations="cod_str", featureidkey="properties.codarea", color=met,
                            color_continuous_scale=SEQ_VERDE, custom_data=["uf", "uf_nome"],
                            labels={met: metricas[met]})
        fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
        fig.update_traces(marker_line_color="white", marker_line_width=1,
                          hovertemplate="%{customdata[1]}<br>%{z:,.0f}<extra></extra>")
        fig.update_layout(coloraxis_colorbar=dict(title=None, thickness=10))
        grafico(estilo(fig, f"{metricas[met]} · {ano}", h=440), e, key="g_mapa_uf",
                on_select=partial(cb_grafico, "g_mapa_uf", "f_ufs", opcoes_uf), selection_mode="points")
    else:
        e.warning("Malha do IBGE indisponível agora — veja o ranking ao lado.")
    pa["cor"] = np.where(pa["uf"].isin(st.session_state["f_ufs"]), LARANJA,
                         np.where(pa["uf"].isin(FOCO_UFS), VERDE_ESC, VERDE_MED))
    fig = go.Figure(go.Bar(x=pa[met], y=pa["uf"], orientation="h", marker_color=pa["cor"], customdata=pa[["uf"]],
                           hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    grafico(estilo(fig, "Ranking por estado · CE, PI e RN em verde-escuro", h=440, legenda=False), d,
            key="g_rank_uf", on_select=partial(cb_grafico, "g_rank_uf", "f_ufs", opcoes_uf), selection_mode="points")

    secao("Evolução e composição", "A produção cresce? Quais estados puxam a variação?")
    e, d = st.columns(2)
    ordem = p.groupby("uf")["qtd_t"].sum().sort_values(ascending=False).index.tolist()
    top = ordem[:5]
    ev = dobrar_outros(p, "uf", top).groupby(["ano", "uf"], as_index=False)["qtd_t"].sum()
    fig = px.area(ev, x="ano", y="qtd_t", color="uf", color_discrete_map=mapa_cores(top),
                  category_orders={"uf": top + ["Outros"]}, labels={"qtd_t": "t", "ano": "", "uf": ""})
    fig.update_traces(hovertemplate="%{x}: %{y:,.0f} t")
    grafico(estilo(fig, "Evolução da produção por ano (empilhado por estado)"), e)
    tm = p.groupby(["regiao", "uf"], as_index=False)["qtd_t"].sum()
    tm = tm[tm["qtd_t"] > 0]
    fig = px.treemap(tm, path=[px.Constant("Brasil"), "regiao", "uf"], values="qtd_t", color="qtd_t",
                     color_continuous_scale=SEQ_VERDE)
    fig.update_traces(hovertemplate="%{label}: %{value:,.0f} t<br>%{percentRoot:.1%} do total<extra></extra>",
                      texttemplate="%{label}<br>%{percentRoot:.1%}")
    fig.update_layout(coloraxis_showscale=False)
    grafico(estilo(fig, "Participação percentual dos estados (soma do período)", legenda=False), d)

    e, d = st.columns(2)
    rd = p.groupby(["uf"], as_index=False).agg(q=("qtd_t", "sum"), a=("area_colhida_ha", "sum"))
    rd = rd[rd["q"] >= rd["q"].sum() * 0.002]
    rd["rend"] = rd["q"] / rd["a"].replace(0, np.nan) * 1000
    rd = rd.sort_values("rend", ascending=False)
    media_br = rd["q"].sum() / rd["a"].sum() * 1000
    fig = go.Figure(go.Bar(x=rd["uf"], y=rd["rend"], marker_color=np.where(rd["rend"] >= media_br, VERDE_MED, MARROM_CLARO),
                           hovertemplate="%{x}: %{y:,.0f} kg/ha<extra></extra>"))
    fig.add_hline(y=media_br, line_dash="dot", line_color=TINTA2, annotation_text=f"média {br(media_br)} kg/ha",
                  annotation_font_color=TINTA2)
    fig.update_yaxes(title="kg/ha")
    grafico(estilo(fig, "Produtividade por estado (kg/ha · período)", legenda=False), e)
    reg = p.groupby(["ano", "regiao"], as_index=False)[["qtd_t", "area_colhida_ha"]].sum()
    reg["rend"] = reg["qtd_t"] / reg["area_colhida_ha"].replace(0, np.nan) * 1000
    ordem_reg = D["pam"].groupby("regiao")["qtd_t"].sum().sort_values(ascending=False).index.tolist()
    fig = px.line(reg, x="ano", y="rend", color="regiao", markers=True, color_discrete_map=mapa_cores(ordem_reg),
                  category_orders={"regiao": ordem_reg}, labels={"rend": "kg/ha", "ano": "", "regiao": ""})
    grafico(estilo(fig, "Produtividade por região (kg/ha)"), d)

    e, d = st.columns(2)
    ar = an.reset_index()
    fig = go.Figure(go.Scatter(x=ar["ano"], y=ar["area_colhida_ha"], mode="lines+markers", name="Área colhida",
                               line=dict(color=MARROM), fill="tozeroy", fillcolor="rgba(123,74,42,.10)",
                               hovertemplate="%{x}: %{y:,.0f} ha<extra></extra>"))
    fig.update_yaxes(title="ha")
    grafico(estilo(fig, "Evolução histórica da área colhida (ha)", legenda=False), e)
    heat = p.pivot_table(index="uf", columns="ano", values="qtd_t", aggfunc="sum")
    heat = heat.loc[heat.sum(axis=1).sort_values(ascending=False).index[:12]]
    fig = px.imshow(heat, color_continuous_scale=SEQ_VERDE, aspect="auto", labels=dict(color="t", x="", y=""))
    fig.update_traces(hovertemplate="%{y} · %{x}<br>%{z:,.0f} t<extra></extra>")
    grafico(estilo(fig, "Mapa de calor da produção · estado × ano (top 12)"), d)

    secao("Tabela por estado · selecione linhas para filtrar")
    tab = (p.groupby(["uf", "uf_nome", "regiao"], as_index=False)
           .agg(qtd_t=("qtd_t", "sum"), area_ha=("area_colhida_ha", "sum"), valor_mil=("valor_mil_reais", "sum"))
           .sort_values("qtd_t", ascending=False).reset_index(drop=True))
    tab["rend_kg_ha"] = tab["qtd_t"] / tab["area_ha"].replace(0, np.nan) * 1000
    tab["preco_r_kg"] = tab["valor_mil"] / tab["qtd_t"].replace(0, np.nan)
    tab["part"] = tab["qtd_t"] / tab["qtd_t"].sum()
    st.dataframe(
        tab, hide_index=True, width="stretch", key="t_ufs", selection_mode="multi-row",
        on_select=partial(cb_tabela, "t_ufs", "f_ufs", tab["uf"].tolist()),
        column_config={
            "uf": "UF", "uf_nome": "Estado", "regiao": "Região",
            "qtd_t": st.column_config.NumberColumn("Produção (t)", format="localized"),
            "area_ha": st.column_config.NumberColumn("Área colhida (ha)", format="localized"),
            "valor_mil": st.column_config.NumberColumn("Valor (mil R$)", format="localized"),
            "rend_kg_ha": st.column_config.NumberColumn("Produtividade (kg/ha)", format="%.0f"),
            "preco_r_kg": st.column_config.NumberColumn("Preço ao produtor (R$/kg)", format="%.2f"),
            "part": st.column_config.ProgressColumn("Participação", format="percent", min_value=0, max_value=1),
        })
    baixar(tab, "producao_por_estado", "prod_uf")

    txt = []
    if len(tab) >= 3:
        txt.append(f"Maiores produtores do período: " + ", ".join(
            f"<b>{r.uf_nome}</b> ({br(r.part * 100, 1)}%)" for r in tab.head(3).itertuples()) + ".")
    if p["ano"].nunique() >= 6:
        anos = sorted(p["ano"].unique())
        h = len(anos) // 2
        r1 = p[p["ano"].isin(anos[:h])].groupby("regiao")[["qtd_t", "area_colhida_ha"]].sum()
        r2 = p[p["ano"].isin(anos[h:])].groupby("regiao")[["qtd_t", "area_colhida_ha"]].sum()
        v = ((r2["qtd_t"] / r2["area_colhida_ha"]) / (r1["qtd_t"] / r1["area_colhida_ha"]) - 1).dropna()
        caiu = v[v < -0.05]
        if not caiu.empty:
            txt.append("Regiões com <b>redução de produtividade</b> (2ª metade vs 1ª metade do período): " +
                       ", ".join(f"{k} ({pct_txt(x, cor=False)})" for k, x in caiu.items()) + ".")
        da = var_pct(an["area_colhida_ha"].iloc[-1], an["area_colhida_ha"].iloc[0])
        txt.append(f"A área colhida {'cresceu' if da > 0 else 'encolheu'} <b>{pct_txt(da, cor=False)}</b> entre "
                   f"{int(an.index[0])} e {a}.")
    if len(rd) >= 2:
        txt.append(f"Produtividade: <b>{rd.iloc[0]['uf']}</b> lidera com {br(rd.iloc[0]['rend'])} kg/ha e "
                   f"<b>{rd.iloc[-1]['uf']}</b> tem a menor ({br(rd.iloc[-1]['rend'])} kg/ha), entre estados com "
                   f"produção relevante.")
    conclusoes(txt)


def mundo_producao(D):
    _, paises = _fao_paises(D)
    if paises.empty:
        st.info("Sem dados da FAO ainda. Rode a carga 'fao'.")
        return
    elem_opc = {"Production": "Produção (t)", "Area harvested": "Área colhida (ha)", "Yield": "Rendimento"}
    e, d = st.columns([2, 1])
    el = e.selectbox("Indicador", list(elem_opc), format_func=elem_opc.get, key="mu_el")
    qcl = paises[(paises["dominio"] == "QCL") & (paises["elemento"] == el)]
    if qcl.empty:
        st.info("Sem dados para o período.")
        return
    ano = d.selectbox("Ano", sorted(qcl["ano"].unique(), reverse=True), key="mu_ano")
    qa = qcl[qcl["ano"] == ano].sort_values("valor", ascending=False)
    prod = paises[(paises["dominio"] == "QCL") & (paises["elemento"] == "Production")]
    mundo_t = prod.groupby("ano")["valor"].sum()
    bra = prod[prod["iso3"] == "BRA"].set_index("ano")["valor"]
    linha_kpis([
        kpi(f"Produção mundial {ano}", f"{compacto(mundo_t.get(ano, np.nan))} t",
            var_pct(mundo_t.get(ano, np.nan), mundo_t.get(ano - 1, np.nan)), "soma dos países"),
        kpi("Maior produtor", qa.iloc[0]["pais"], None, f"{compacto(qa.iloc[0]['valor'])} ({elem_opc[el]})"),
        kpi("Brasil", f"{br(bra.get(ano, np.nan) / mundo_t.get(ano, np.nan) * 100, 1)}%",
            var_pct(bra.get(ano, np.nan), bra.get(ano - 1, np.nan)), "da produção mundial"),
        kpi("Países com dados", str(qa["iso3"].nunique()), None, f"em {ano}"),
    ])
    e, d = st.columns([1.4, 1])
    fig = px.choropleth(qa, locations="iso3", color="valor", hover_name="pais", custom_data=["pais"],
                        color_continuous_scale=SEQ_VERDE, labels={"valor": elem_opc[el]})
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth", bgcolor="rgba(0,0,0,0)",
                    landcolor="#F4F1EC", showland=True)
    fig.update_layout(coloraxis_colorbar=dict(title=None, thickness=10))
    opc_paises = paises["pais"].dropna().unique().tolist()
    grafico(estilo(fig, f"{elem_opc[el]} · {ano}", h=430), e, key="g_mapa_mundo",
            on_select=partial(cb_grafico, "g_mapa_mundo", "f_paises_mundo", opc_paises), selection_mode="points")
    top = qa.head(12).copy()
    top["cor"] = np.where(top["pais"].isin(st.session_state["f_paises_mundo"]), LARANJA,
                          np.where(top["iso3"] == "BRA", VERDE_ESC, VERDE_MED))
    fig = go.Figure(go.Bar(x=top["valor"], y=top["pais"], orientation="h", marker_color=top["cor"],
                           customdata=top[["pais"]], hovertemplate="%{y}: %{x:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    grafico(estilo(fig, "Top 12 · clique para comparar", h=430, legenda=False), d, key="g_top_mundo",
            on_select=partial(cb_grafico, "g_top_mundo", "f_paises_mundo", opc_paises), selection_mode="points")
    sel, cores = _selecao_paises(paises, D, "pr")
    e, d = st.columns(2)
    ev = qcl[qcl["pais"].isin(sel)]
    fig = px.line(ev, x="ano", y="valor", color="pais", markers=True, color_discrete_map=cores,
                  labels={"valor": elem_opc[el], "ano": "", "pais": ""})
    grafico(estilo(fig, f"{elem_opc[el]} — países selecionados"), e)
    share = (bra / mundo_t * 100).dropna().reset_index()
    share.columns = ["ano", "pct"]
    fig = px.area(share, x="ano", y="pct", labels={"pct": "% da produção mundial", "ano": ""},
                  color_discrete_sequence=[VERDE])
    fig.update_traces(hovertemplate="%{x}: %{y:.1f}%<extra></extra>")
    grafico(estilo(fig, "Participação do Brasil na produção mundial", legenda=False), d)


# =============================================================================
# 10. DASHBOARD 4 — CLIMA E EL NIÑO
# =============================================================================
def pagina_clima(D):
    hero("Clima e El Niño", "Chuva, temperatura, estiagens e os episódios oficiais de El Niño/La Niña (NOAA) "
         "comparados à produção e à produtividade dos cajueiros.",
         ["NOAA/CPC · ONI", "ERA5 · Open-Meteo", "Correlação ≠ causalidade"], eyebrow="Dashboard 4")
    chips_filtros()
    t1, t2, t3 = st.tabs(["🌊 El Niño / La Niña", "🌦️ Chuva e temperatura", "🌱 Clima × produção"])
    with t1:
        clima_enso(D)
    with t2:
        clima_local(D)
    with t3:
        clima_producao(D)
    nota("Interprete com cautela: a produção de castanha também depende de <b>manejo</b> (poda, adubação, "
         "substituição de copa), <b>idade dos cajueiros</b>, variação da <b>área cultivada</b>, "
         "<b>disponibilidade hídrica</b> acumulada e características regionais de solo. Associações estatísticas "
         "aqui não provam que o clima causou a variação.")


def clima_enso(D):
    o, eps = D["oni"], D["enso_eps"]
    if o.empty:
        st.warning("Não foi possível ler o índice ONI da NOAA agora (sem internet?). Tente novamente mais tarde.")
        return
    e, d = st.columns([2, 1])
    crit = d.radio("Critério para classificar o ano", ["Estação chuvosa (jan–jun)", "Ano civil (jan–dez)"],
                   key="en_crit", help="No semiárido, a chuva que forma a safra cai de fevereiro a maio; "
                   "por isso o padrão olha o 1º semestre.")
    criterio = "civil" if crit.startswith("Ano civil") else "chuvosa"
    anos_cl = classificar_anos(o, criterio)
    a0, a1 = st.session_state["f_anos"]
    ov = o[o["ano"].between(a0 - 1, a1)]
    with e:
        fig = go.Figure(go.Bar(x=ov["data"], y=ov["oni"], marker_color=ov["fase"].map(CORES_ENSO),
                               customdata=np.stack([ov["trimestre"], ov["fase"]], axis=1),
                               hovertemplate="%{customdata[0]} %{x|%Y}<br>ONI %{y:+.1f} °C · %{customdata[1]}"
                                             "<extra></extra>"))
        for y_ in (0.5, -0.5):
            fig.add_hline(y=y_, line_dash="dot", line_color=TINTA2, line_width=1)
        fig.update_yaxes(title="anomalia TSM Niño 3.4 (°C)")
        grafico(estilo(fig, "Índice Oceânico Niño (ONI) · vermelho = El Niño, azul = La Niña", h=320,
                       legenda=False))

    ep = eps[(eps["fim"].dt.year >= a0 - 1) & (eps["inicio"].dt.year <= a1)].copy() if not eps.empty else eps
    ac = anos_cl[anos_cl["ano"].between(a0, a1)]
    cont = ac["fase"].value_counts()
    ult = o.iloc[-1]
    linha_kpis([
        kpi("Situação mais recente", ult["fase"], None, f"{ult['trimestre']} {int(ult['ano'])} · ONI {br(ult['oni'], 1)}",
            tom="laranja" if ult["fase"] != "Neutro" else ""),
        kpi("Episódios de El Niño", str(int((ep["fenomeno"] == "El Niño").sum())) if not ep.empty else "0", None,
            f"no período {a0}–{a1}"),
        kpi("Episódios de La Niña", str(int((ep["fenomeno"] == "La Niña").sum())) if not ep.empty else "0", None,
            f"no período {a0}–{a1}"),
        kpi("Anos El Niño / La Niña / neutros", f"{cont.get('El Niño', 0)} / {cont.get('La Niña', 0)} / "
            f"{cont.get('Neutro', 0)}", None, crit.lower()),
    ])

    if not ep.empty:
        secao("Episódios oficiais no período", "Quando ocorreram, quanto duraram e com que intensidade?")
        tb = ep.assign(inicio=ep["inicio"].dt.strftime("%m/%Y"), fim=ep["fim"].dt.strftime("%m/%Y"))
        st.dataframe(tb.sort_values("inicio", key=lambda s: pd.to_datetime(s, format="%m/%Y")), hide_index=True,
                     width="stretch", column_config={
                         "fenomeno": "Fenômeno", "inicio": "Início (mês central)", "fim": "Fim (mês central)",
                         "meses": st.column_config.NumberColumn("Duração (trimestres móveis)", format="%d"),
                         "pico_oni": st.column_config.NumberColumn("Pico do ONI (°C)", format="%.2f"),
                         "intensidade": "Intensidade"})

    p = f_pam(D["pam"])
    if p.empty or ac.empty:
        return
    an = anual_pam(p, D).reset_index().merge(ac, on="ano")
    if an.empty:
        return
    an["var_prod"] = an["ano"].map(anual_pam(f_pam(D["pam"], usar_anos=False))["qtd_t"].pct_change())
    secao("Produção, produtividade e preço por fase", "Os anos de El Niño tiveram safra menor?")
    res = an.groupby("fase").agg(anos=("ano", "count"), producao=("qtd_t", "mean"), rend=("rend", "mean"),
                                 var_prod=("var_prod", "mean"), preco_real=("preco_real", "mean")).reindex(
        ["El Niño", "Neutro", "La Niña"]).dropna(how="all")
    e, d = st.columns(2)
    fases = [f_ for f_ in ["El Niño", "Neutro", "La Niña"] if f_ in set(an["fase"])]
    fig = px.strip(an, x="fase", y="rend", color="fase", color_discrete_map=CORES_ENSO, hover_data=["ano", "intensidade"],
                   category_orders={"fase": fases}, labels={"rend": "kg/ha", "fase": ""})
    fig.update_traces(marker=dict(size=12, line=dict(width=1.5, color="white")))
    for f_, r in res.iterrows():
        if f_ in fases and np.isfinite(r["rend"]):
            fig.add_shape(type="line", x0=fases.index(f_) - .3, x1=fases.index(f_) + .3, y0=r["rend"], y1=r["rend"],
                          line=dict(color=TINTA, width=2))
    grafico(estilo(fig, "Produtividade em cada ano, por fase (traço = média)", legenda=False), e)
    fig = px.bar(an, x="ano", y="qtd_t", color="fase", color_discrete_map=CORES_ENSO, hover_data=["intensidade"],
                 category_orders={"fase": ["El Niño", "Neutro", "La Niña"]}, labels={"qtd_t": "t", "ano": "", "fase": ""})
    grafico(estilo(fig, "Produção anual colorida pela fase do ENSO"), d)
    tab = res.reset_index().rename(columns={"fase": "Fase"})
    st.dataframe(tab, hide_index=True, width="stretch", column_config={
        "anos": st.column_config.NumberColumn("Nº de anos", format="%d"),
        "producao": st.column_config.NumberColumn("Produção média (t)", format="localized"),
        "rend": st.column_config.NumberColumn("Produtividade média (kg/ha)", format="%.0f"),
        "var_prod": st.column_config.NumberColumn("Variação média da produção a/a", format="percent"),
        "preco_real": st.column_config.NumberColumn("Preço real médio (R$/kg)", format="%.2f")})
    txt = []
    if {"El Niño", "Neutro"} <= set(res.index) and res.loc["El Niño", "anos"] >= 2 and res.loc["Neutro", "anos"] >= 2:
        dif = var_pct(res.loc["El Niño", "rend"], res.loc["Neutro", "rend"])
        txt.append(f"Nos {int(res.loc['El Niño', 'anos'])} anos de El Niño a produtividade média foi "
                   f"<b>{pct_txt(dif, cor=False)}</b> em relação aos {int(res.loc['Neutro', 'anos'])} anos neutros.")
        if np.isfinite(res.loc["El Niño", "preco_real"]) and np.isfinite(res.loc["Neutro", "preco_real"]):
            dp = var_pct(res.loc["El Niño", "preco_real"], res.loc["Neutro", "preco_real"])
            txt.append(f"O preço real médio ao produtor nos anos de El Niño ficou {pct_txt(dp, cor=False)} frente aos "
                       f"neutros — possível efeito, mas o preço também reflete câmbio e mercado externo.")
    if {"La Niña", "Neutro"} <= set(res.index) and res.loc["La Niña", "anos"] >= 2:
        dif = var_pct(res.loc["La Niña", "rend"], res.loc["Neutro", "rend"])
        txt.append(f"Nos anos de La Niña a produtividade média foi <b>{pct_txt(dif, cor=False)}</b> frente aos neutros.")
    from scipy import stats
    grupos = [g["rend"].dropna() for _, g in an.groupby("fase") if g["rend"].notna().sum() >= 2]
    if len(grupos) >= 2:
        pval = stats.kruskal(*grupos).pvalue
        txt.append(f"Teste de Kruskal-Wallis entre as fases: p = {br(pval, 3)} — "
                   + ("diferença estatisticamente significativa." if pval < .05 else
                      "<b>sem</b> diferença estatisticamente significativa com estes poucos anos."))
    conclusoes(txt, "Análise especial · El Niño")


def clima_local(D):
    cl = D["clima"]
    if cl.empty:
        st.info("Sem dados de clima no banco ainda. Rode a carga `python etl.py --fontes clima` "
                "(o Open-Meteo tem cota por hora; a carga continua de onde parou).")
        return
    a0, a1 = st.session_state["f_anos"]
    locais = cl["local"].unique().tolist()
    padrao = [x for x in locais if x.endswith(("(CE)", "(RN)", "(PI)"))][:3] or locais[:3]
    st.session_state["f_locais"] = [x for x in st.session_state["f_locais"] if x in locais] or padrao
    e, d = st.columns([3, 1])
    e.multiselect("Polos monitorados (até 8)", locais, key="f_locais", max_selections=8)
    var = d.selectbox("Variável das anomalias", ["precip_mm", "balanco_mm", "temp_media_c", "temp_max_c"],
                      key="cl_var", format_func={"precip_mm": "Chuva (mm)", "balanco_mm": "Balanço hídrico (chuva − ET0)",
                                                 "temp_media_c": "Temperatura média (°C)",
                                                 "temp_max_c": "Temperatura máx. (°C)"}.get)
    sel = st.session_state["f_locais"]
    base = cl[cl["local"].isin(sel)].copy()
    per = base[base["ano"].between(a0, a1)]
    if per.empty:
        st.info("Sem dados de clima no período filtrado.")
        return
    cores = mapa_cores([x for x in locais if x in sel])
    fim = per["data"].max()
    u12 = per[per["data"] > fim - pd.DateOffset(months=12)]
    meses12 = u12["mes"].unique()
    norm = base[base["mes"].isin(meses12)].groupby(["local", "mes"])[["precip_mm", "temp_media_c"]].mean()
    p12 = u12.groupby("local")["precip_mm"].sum().mean()
    pn = norm.groupby("local")["precip_mm"].sum().mean()
    t12 = u12["temp_media_c"].mean()
    tn = norm["temp_media_c"].mean()
    anual = _clima_anual(base)
    anual["p25"] = anual.groupby("local")["precip"].transform(lambda s: s.quantile(.25))
    anual["p75"] = anual.groupby("local")["precip"].transform(lambda s: s.quantile(.75))
    anual["classe"] = np.where(anual["precip"] < anual["p25"], "Seco (< P25)",
                               np.where(anual["precip"] > anual["p75"], "Chuvoso (> P75)", "Normal"))
    anp = anual[anual["ano"].between(a0, a1)]
    secos = anp[anp["classe"].str.startswith("Seco")]
    linha_kpis([
        kpi("Chuva acumulada · 12m", f"{br(p12)} mm", var_pct(p12, pn), f"média dos polos · até {fim:%m/%Y}"),
        kpi("Temperatura média · 12m", f"{br(t12, 1)} °C", None, f"anomalia {'+' if t12 - tn >= 0 else ''}"
            f"{br(t12 - tn, 2)} °C"),
        kpi("Anomalia de chuva", pct_txt(var_pct(p12, pn)), None, "vs normal dos mesmos meses"),
        kpi("Anomalia de temperatura", f"{'+' if t12 - tn >= 0 else ''}{br(t12 - tn, 2)} °C", None,
            "vs normal dos mesmos meses", tom="laranja" if t12 - tn > 0.5 else ""),
        kpi("Anos de estiagem", str(len(secos)), None, f"polo-anos abaixo do P25 em {a0}–{a1}", tom="laranja"),
    ])

    secao("Precipitação e temperatura", "Como a chuva e o calor evoluíram nos polos?")
    e, d = st.columns(2)
    fig = px.bar(anp, x="ano", y="precip", color="local", barmode="group", color_discrete_map=cores,
                 labels={"precip": "mm/ano", "ano": "", "local": ""})
    grafico(estilo(fig, "Evolução da precipitação anual (mm)"), e)
    tipo_t = d.segmented_control("Temperatura", ["Média", "Máxima"], default="Média", key="cl_tipo_t") or "Média"
    col_t = "tmed" if tipo_t == "Média" else "tmax"
    fig = px.line(anp, x="ano", y=col_t, color="local", markers=True, color_discrete_map=cores,
                  labels={col_t: "°C", "ano": "", "local": ""})
    grafico(estilo(fig, f"Temperatura {'média' if col_t == 'tmed' else 'máxima média'} anual (°C)"), d)

    e, d = st.columns(2)
    todos = _clima_anual(cl[cl["ano"].between(a0, a1)])
    hm = todos.pivot_table(index="local", columns="ano", values="precip")
    hm = hm.div(hm.mean(axis=1), axis=0) * 100 - 100
    fig = px.imshow(hm, color_continuous_scale=DIV_CHUVA, zmin=-60, zmax=60, aspect="auto",
                    labels=dict(color="% vs média", x="", y=""))
    fig.update_traces(hovertemplate="%{y} · %{x}<br>%{z:+.0f}% vs média do polo<extra></extra>")
    grafico(estilo(fig, "Mapa de calor da chuva · município-polo × ano (% vs média)", h=420), e)
    cmp = anp.groupby("classe", as_index=False).agg(precip=("precip", "mean"), tmed=("tmed", "mean"),
                                                    n=("ano", "count"))
    ordem_cl = ["Seco (< P25)", "Normal", "Chuvoso (> P75)"]
    fig = px.bar(cmp, x="classe", y="precip", color="classe", text="n",
                 color_discrete_map={"Seco (< P25)": "#B5462F", "Normal": CINZA_OUTROS, "Chuvoso (> P75)": "#257de0"},
                 category_orders={"classe": ordem_cl}, labels={"precip": "mm/ano (média)", "classe": ""})
    fig.update_traces(texttemplate="%{text} polo-anos", textposition="outside")
    grafico(estilo(fig, "Estiagem × anos chuvosos: chuva média de cada grupo", h=420, legenda=False), d)

    secao("Anomalias mensais")
    clim = base.groupby(["local", "mes"])[var].transform("mean")
    base["anom"] = base[var] - clim
    base["anom_pct"] = np.where(clim.abs() > 1, base["anom"] / clim.abs() * 100, np.nan)
    per = base[base["ano"].between(a0, a1)]
    loc1 = st.selectbox("Polo em destaque", sel, key="cl_loc1")
    s = per[per["local"] == loc1]
    fig = go.Figure(go.Bar(x=s["data"], y=s["anom"], marker=dict(color=s["anom"], colorscale=DIV_CHUVA, cmid=0,
                                                                 showscale=False),
                           hovertemplate="%{x|%m/%Y}<br>anomalia: %{y:,.1f}<extra></extra>"))
    grafico(estilo(fig, f"Anomalia mensal · {loc1}", h=300, legenda=False))
    e, d = st.columns(2)
    hm = s.pivot_table(index="ano", columns="mes", values="anom_pct")
    fig = px.imshow(hm, color_continuous_scale=DIV_CHUVA, zmin=-100, zmax=100, aspect="auto",
                    labels=dict(color="% vs média", x="mês", y=""))
    fig.update_traces(hovertemplate="%{y} · mês %{x}<br>%{z:.0f}%<extra></extra>")
    grafico(estilo(fig, "Mapa de calor da anomalia (%) · ano × mês"), e)
    anos_disp = sorted(s["ano"].unique(), reverse=True)
    ano_ref = d.selectbox("Comparar ano", anos_disp, key="cl_ano") if anos_disp else None
    if ano_ref:
        comp = pd.concat([
            base[base["local"] == loc1].groupby("mes")[var].mean().rename("Média histórica"),
            s[s["ano"] == ano_ref].set_index("mes")[var].rename(str(ano_ref)),
        ], axis=1).reset_index().melt(id_vars="mes", var_name="série", value_name="v")
        fig = px.bar(comp, x="mes", y="v", color="série", barmode="group",
                     color_discrete_map={"Média histórica": CINZA_OUTROS, str(ano_ref): CAT[0]},
                     labels={"v": "", "mes": "mês", "série": ""})
        grafico(estilo(fig, f"{ano_ref} × média histórica"), d)

    txt = []
    if np.isfinite(var_pct(p12, pn)):
        txt.append(f"Nos últimos 12 meses a chuva ficou <b>{pct_txt(var_pct(p12, pn), cor=False)}</b> "
                   f"{'acima' if p12 > pn else 'abaixo'} da média histórica dos mesmos meses nos polos selecionados.")
    if np.isfinite(t12 - tn):
        txt.append(f"A temperatura média ficou {br(abs(t12 - tn), 2)} °C {'acima' if t12 > tn else 'abaixo'} da normal.")
    if not secos.empty:
        piores = secos.sort_values("precip").head(3)
        txt.append("Estiagens mais severas: " + ", ".join(f"{r.local} em <b>{r.ano}</b> ({br(r.precip)} mm)"
                                                          for r in piores.itertuples()) + ".")
    conclusoes(txt)


def clima_producao(D):
    ca = clima_uf_anual(D)
    p = f_pam(D["pam"])
    if ca.empty or p.empty:
        st.info("É preciso ter clima e produção carregados para cruzar as séries.")
        return
    nota("<b>Critério geográfico:</b> cada estado recebe a chuva/temperatura <b>média dos seus municípios-polo</b> "
         "monitorados (CE: Pacajus e Beberibe · RN: Serra do Mel · PI: Picos · MA: Barreirinhas) e é cruzado com a "
         "produção do <b>mesmo estado e ano</b> (IBGE/PAM). Estados sem polo ficam fora. Só anos com 12 meses de clima.")
    m = ca.merge(p[["uf", "ano", "qtd_t", "rendimento_kg_ha"]], on=["uf", "ano"]).dropna(subset=["precip"])
    if len(m) < 4:
        st.info("Poucos anos em comum entre clima e produção para os filtros atuais.")
        return
    cores = mapa_cores(sorted(m["uf"].unique()))
    e, d = st.columns(2)
    fig = px.scatter(m, x="precip", y="qtd_t", color="uf", trendline="ols", trendline_scope="overall",
                     trendline_color_override=TINTA, color_discrete_map=cores, hover_data=["ano"],
                     labels={"precip": "Chuva anual (mm)", "qtd_t": "Produção (t)", "uf": ""})
    fig.update_traces(marker=dict(size=10, line=dict(width=1.5, color="white")), selector=dict(mode="markers"))
    grafico(estilo(fig, "Precipitação × produção (estado-ano)"), e)
    fig = px.scatter(m, x="tmed", y="rendimento_kg_ha", color="uf", trendline="ols", trendline_scope="overall",
                     trendline_color_override=TINTA, color_discrete_map=cores, hover_data=["ano"],
                     labels={"tmed": "Temperatura média anual (°C)", "rendimento_kg_ha": "Produtividade (kg/ha)", "uf": ""})
    fig.update_traces(marker=dict(size=10, line=dict(width=1.5, color="white")), selector=dict(mode="markers"))
    grafico(estilo(fig, "Temperatura × produtividade (estado-ano)"), d)

    ufs = sorted(m["uf"].unique())
    uf1 = st.selectbox("Estado para a série histórica", ufs, index=ufs.index("CE") if "CE" in ufs else 0, key="cp_uf")
    s = m[m["uf"] == uf1].sort_values("ano")
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=s["ano"], y=s["precip"], name="Chuva (mm)", marker_color="rgba(37,125,224,.35)",
                         hovertemplate="%{x}: %{y:,.0f} mm<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=s["ano"], y=s["qtd_t"], name="Produção (t)", mode="lines+markers",
                             line=dict(color=VERDE_ESC), hovertemplate="%{x}: %{y:,.0f} t<extra></extra>"),
                  secondary_y=True)
    fig.update_yaxes(title_text="mm", secondary_y=False)
    fig.update_yaxes(title_text="t", secondary_y=True, showgrid=False)
    grafico(estilo(fig, f"{uf1}: chuva anual × produção"))

    secao("Elasticidade chuva → produtividade")
    beta, r2, n, mm = elasticidade_clima({**D, "pam": p})
    if np.isfinite(beta):
        st.session_state["beta_clima"] = round(beta, 2)
        e, d = st.columns([1.4, 1])
        fig = px.scatter(mm, x="lx", y="ly", color="uf", trendline="ols", trendline_scope="overall",
                         trendline_color_override=TINTA, color_discrete_map=mapa_cores(sorted(mm["uf"].unique())),
                         hover_data={"ano": True, "precip": ":,.0f", "rendimento_kg_ha": ":,.0f"},
                         labels={"lx": "chuva anual (desvio log vs média do estado)",
                                 "ly": "produtividade (desvio log)", "uf": ""})
        fig.update_traces(marker=dict(size=9, line=dict(width=2, color="white")), selector=dict(mode="markers"))
        grafico(estilo(fig, "Anos mais secos → produtividade menor?"), e)
        with d:
            linha_kpis([kpi("Elasticidade chuva→produtividade", br(beta, 2), None, f"R² = {br(r2, 2)} · n = {n}")])
            nota(f"Leitura: cada <b>10% a menos de chuva</b> no ano está associado a "
                 f"<b>{br(abs(beta) * 10, 1)}% {'menos' if beta > 0 else 'mais'}</b> produtividade "
                 f"(efeito fixo por estado). Esse β alimenta os cenários em <b>Correlações e Previsões</b>. "
                 f"É uma associação — não prova causalidade.")
    else:
        nota("Dados insuficientes para estimar a elasticidade chuva → produtividade.")


# =============================================================================
# 11. DASHBOARD 5 — RENTABILIDADE
# =============================================================================
COMPONENTES_EXEMPLO = pd.DataFrame({
    "Componente": ["Mão de obra (poda, roçagem, tratos)", "Colheita e beneficiamento inicial", "Insumos e adubação",
                   "Máquinas e combustível", "Outros (administração, frete)"],
    "Participação (%)": [35.0, 30.0, 20.0, 10.0, 5.0],
})


def pagina_rentabilidade(D):
    hero("Rentabilidade e Economia", "Preço recebido e receita bruta (dados oficiais) confrontados com um custo de "
         "produção que <b>você</b> informa — a margem é sempre uma simulação.",
         ["Receita = produção × preço", "Margem = receita − custo"], eyebrow="Dashboard 5")
    chips_filtros()
    p = f_pam(D["pam"])
    if p.empty:
        st.info("Sem dados da PAM para os filtros atuais.")
        return
    aviso("<span class='sim'>SIMULAÇÃO</span>A base oficial carregada <b>não tem custos de produção</b> (a CONAB não "
          "publica série contínua de custo para a castanha por estado). Preço e receita são observados (IBGE); "
          "<b>custos e margens abaixo são estimativas</b> calculadas a partir do custo por hectare informado. "
          "Os valores iniciais são ilustrativos — substitua pelo custo de referência do seu produtor ou da CONAB.")
    e, d, f_ = st.columns([1, 1, 1])
    custo_ha = e.number_input("Custo de produção (R$/ha/ano)", 0.0, 50_000.0, 1_200.0, 50.0, key="rt_custo",
                              help="Custo operacional por hectare colhido, no ano de referência.")
    fr, ref = fator_real_anual(D)
    anos_disp = sorted(p["ano"].unique())
    ano_ref = d.selectbox("Ano de referência do custo", anos_disp, index=len(anos_disp) - 1, key="rt_ano")
    corrigir = f_.toggle("Corrigir o custo pelo IPCA nos outros anos", value=not fr.empty, key="rt_ipca",
                         disabled=fr.empty, help="Custo de cada ano = custo de referência ajustado pela inflação.")

    an = anual_pam(p, D)
    if corrigir and not fr.empty and ano_ref in fr.index:
        an["custo_ha"] = custo_ha * fr.get(ano_ref, 1) / fr.reindex(an.index)
    else:
        an["custo_ha"] = custo_ha
    an["receita"] = an["valor_mil_reais"] * 1000
    an["custo_total"] = an["custo_ha"] * an["area_colhida_ha"]
    an["custo_kg"] = an["custo_total"] / (an["qtd_t"] * 1000)
    an["margem"] = an["receita"] - an["custo_total"]
    an["margem_pct"] = an["margem"] / an["receita"].replace(0, np.nan)
    u = an.iloc[-1]
    a = int(an.index[-1])
    linha_kpis([
        kpi(f"Preço recebido {a}", f"R$ {br(u['preco'], 2)}/kg", None, "observado · IBGE", tom="marrom"),
        kpi("Custo por hectare", f"R$ {br(u['custo_ha'], 0)}/ha", None, "simulação", tom="cinza"),
        kpi("Custo por kg", f"R$ {br(u['custo_kg'], 2)}/kg", None, "estimado = custo total ÷ produção", tom="cinza"),
        kpi(f"Receita bruta {a}", compacto(u["receita"], "R$ "), None, "observada = produção × preço", tom="marrom"),
        kpi("Margem bruta", compacto(u["margem"], "R$ "), None, f"estimada · {pct_txt(u['margem_pct'], cor=False)} "
            "da receita", tom="laranja" if u["margem"] < 0 else "cinza"),
        kpi("Evolução dos custos", pct_txt(var_pct(an["custo_ha"].iloc[-1], an["custo_ha"].iloc[0])), None,
            f"{int(an.index[0])} → {a} (IPCA)" if corrigir else "custo constante", tom="cinza"),
    ])

    secao("Preço, custo e margem", "O preço recebido cobre o custo estimado por quilo?")
    e, d = st.columns(2)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=an.index, y=an["preco"], mode="lines+markers", name="Preço recebido (observado)",
                             line=dict(color=MARROM), hovertemplate="%{x}: R$ %{y:.2f}/kg"))
    fig.add_trace(go.Scatter(x=an.index, y=an["custo_kg"], mode="lines+markers", name="Custo por kg (estimado)",
                             line=dict(color=LARANJA, dash="dash"), hovertemplate="%{x}: R$ %{y:.2f}/kg"))
    fig.update_yaxes(title="R$/kg")
    grafico(estilo(fig, "1 · Preço de venda × custo de produção (R$/kg)"), e)
    fig = go.Figure(go.Bar(x=an.index, y=an["receita"], marker_color=VERDE_MED,
                           hovertemplate="%{x}: R$ %{y:,.0f}<extra></extra>"))
    fig.update_yaxes(title="R$")
    grafico(estilo(fig, "2 · Receita bruta (valor da produção, observado)", legenda=False), d)

    e, d = st.columns(2)
    fig = go.Figure(go.Bar(x=an.index, y=an["margem"], marker_color=np.where(an["margem"] >= 0, VERDE, VERMELHO),
                           customdata=an["margem_pct"] * 100,
                           hovertemplate="%{x}: R$ %{y:,.0f} (%{customdata:.1f}% da receita)<extra></extra>"))
    fig.update_yaxes(title="R$")
    grafico(estilo(fig, "3 · Margem bruta estimada (R$)", legenda=False), e)
    ult_ano = p[p["ano"] == p["ano"].max()].copy()
    ult_ano = ult_ano[ult_ano["qtd_t"] >= 100]
    cu = float(an["custo_ha"].iloc[-1])
    ult_ano["custo_kg"] = cu / ult_ano["rendimento_kg_ha"].replace(0, np.nan)
    ult_ano["margem_ha"] = ult_ano["preco_r_kg"] * ult_ano["rendimento_kg_ha"] - cu
    rg = ult_ano.sort_values("custo_kg")
    fig = go.Figure(go.Bar(x=rg["uf"], y=rg["custo_kg"], marker_color=np.where(rg["custo_kg"] > rg["preco_r_kg"],
                                                                                 VERMELHO, MARROM_CLARO),
                           hovertemplate="%{x}: custo R$ %{y:.2f}/kg<extra></extra>", name="Custo/kg"))
    fig.add_trace(go.Scatter(x=rg["uf"], y=rg["preco_r_kg"], mode="markers", name="Preço recebido",
                             marker=dict(color=VERDE_ESC, size=10, symbol="diamond"),
                             hovertemplate="%{x}: preço R$ %{y:.2f}/kg<extra></extra>"))
    fig.update_yaxes(title="R$/kg")
    grafico(estilo(fig, f"4 · Custo estimado por kg em cada estado ({int(p['ano'].max())}) — "
                        "mesmo custo/ha, produtividades diferentes"), d)

    e, d = st.columns([1, 1.3])
    with e:
        st.markdown("**5 · Composição dos custos** <span class='sim'>EDITÁVEL</span>", unsafe_allow_html=True)
        comp = st.data_editor(COMPONENTES_EXEMPLO, key="rt_comp", hide_index=True, width="stretch",
                              num_rows="dynamic", column_config={
                                  "Participação (%)": st.column_config.NumberColumn(min_value=0, max_value=100,
                                                                                     format="%.1f")})
        comp = comp.dropna()
        comp = comp[comp["Participação (%)"] > 0]
        if not comp.empty:
            comp["R$/ha"] = comp["Participação (%)"] / comp["Participação (%)"].sum() * cu
            fig = px.pie(comp, names="Componente", values="R$/ha", hole=.55,
                         color_discrete_sequence=[VERDE_ESC, MARROM, VERDE_MED, MARROM_CLARO, CINZA_OUTROS, CAT[0]])
            fig.update_traces(textinfo="percent", hovertemplate="%{label}<br>R$ %{value:,.0f}/ha<extra></extra>")
            grafico(estilo(fig, None, h=300), e)
    fig = px.scatter(ult_ano, x="rendimento_kg_ha", y="margem_ha", size="qtd_t", text="uf", color="regiao",
                     color_discrete_map=mapa_cores(["Nordeste", "Norte", "Centro-Oeste", "Sudeste", "Sul"]),
                     labels={"rendimento_kg_ha": "Produtividade (kg/ha)", "margem_ha": "Margem estimada (R$/ha)",
                             "regiao": ""})
    fig.add_hline(y=0, line_color=VERMELHO, line_dash="dot")
    fig.update_traces(textposition="top center")
    grafico(estilo(fig, "6 · Produtividade × rentabilidade por estado (tamanho = produção)", h=420), d)

    pe = cu / an["preco"].iloc[-1] if an["preco"].iloc[-1] else np.nan
    txt = [f"Com custo de R$ {br(cu)}/ha e preço de R$ {br(an['preco'].iloc[-1], 2)}/kg, o <b>ponto de equilíbrio</b> "
           f"é de <b>{br(pe)} kg/ha</b> — a produtividade média observada em {a} foi {br(u['rend'])} kg/ha."]
    neg = an[an["margem"] < 0]
    if not neg.empty:
        txt.append(f"Na simulação, a margem ficou <b>negativa</b> em {len(neg)} ano(s): "
                   f"{', '.join(str(int(x)) for x in neg.index[:8])}{'…' if len(neg) > 8 else ''}.")
    if len(rg) >= 2:
        acima = rg[rg["custo_kg"] > rg["preco_r_kg"]]["uf"].tolist()
        if acima:
            txt.append(f"Estados onde o custo estimado por kg supera o preço recebido: <b>{', '.join(acima)}</b> — "
                       f"efeito da baixa produtividade.")
    conclusoes(txt, "Conclusões da simulação")


# =============================================================================
# 12. DASHBOARD 6 — CORRELAÇÕES E PREVISÕES
# =============================================================================
RELACOES = {
    "Precipitação × produção": ("chuva_mm", "producao_t"),
    "Temperatura × produtividade": ("temp_c", "rend"),
    "Produção × preço": ("producao_t", "preco_real"),
    "Área colhida × produção": ("area_ha", "producao_t"),
    "El Niño (ONI) × produtividade": ("oni", "rend"),
}


def pagina_correlacoes(D):
    hero("Correlações e Previsões", "Pearson, Spearman, regressão, médias móveis, sazonalidade, comparação de "
         "períodos e modelos de previsão avaliados com separação temporal.",
         ["Sem vazamento de dados futuros", "Previsões ≠ certezas"], eyebrow="Dashboard 6")
    chips_filtros()
    t1, t2, t3, t4 = st.tabs(["🔗 Correlações", "⚖️ Comparar períodos", "🔮 Previsões", "🧪 Cenários de prejuízo"])
    with t1:
        aba_correlacoes(D)
    with t2:
        aba_periodos(D)
    with t3:
        aba_previsoes(D)
    with t4:
        aba_cenarios(D)


def aba_correlacoes(D):
    b = base_anual(D)
    if b.empty:
        st.info("Sem dados anuais para os filtros atuais.")
        return
    cols = [c for c in ROTULOS if c in b.columns and b[c].notna().sum() >= 5 and c != "preco"]
    secao("Matriz de correlação (dados anuais)", "Quais variáveis andam juntas?")
    e, d = st.columns(2)
    for alvo, met in ((e, "pearson"), (d, "spearman")):
        cm = b[cols].corr(method=met, min_periods=5)
        cm.index = cm.columns = [ROTULOS[c].split(" (")[0] for c in cols]
        fig = px.imshow(cm, zmin=-1, zmax=1, color_continuous_scale=DIV_CHUVA, text_auto=".2f", aspect="auto",
                        labels=dict(color="r"))
        fig.update_traces(hovertemplate="%{y} × %{x}<br>r = %{z:.2f}<extra></extra>")
        grafico(estilo(fig, f"{'Pearson (linear)' if met == 'pearson' else 'Spearman (ordem/monótona)'}", h=420), alvo)
    faltam = [ROTULOS[c] for c in ("chuva_mm", "temp_c", "oni") if c not in cols]
    if faltam:
        st.caption("Fora da matriz por falta de dados: " + ", ".join(faltam) + ".")

    secao("Relações investigadas", "A associação é forte, significativa e estável?")
    e, d, f_ = st.columns([2, 1, 1])
    com_dados = [k for k, (x_, y_) in RELACOES.items() if x_ in cols and y_ in cols]
    sem_dados = [k for k in RELACOES if k not in com_dados]
    if not com_dados:
        st.info("Nenhuma das relações tem dados suficientes com os filtros atuais.")
        return
    rel = e.selectbox("Relação", com_dados, key="co_rel")
    if sem_dados:
        st.caption("Aguardando dados (clima/ONI) para: " + ", ".join(sem_dados) + ".")
    lag = d.selectbox("Defasagem de X (anos)", [0, 1], key="co_lag",
                      help="1 = clima/variável do ano anterior explicando o resultado deste ano.")
    mm_n = f_.selectbox("Média móvel (anos)", [3, 5], key="co_mm")
    x, y = RELACOES[rel]
    if x not in b.columns or y not in b.columns:
        st.info("Esta relação precisa de dados que não estão carregados (ex.: clima ou ONI).")
        return
    dd = pd.DataFrame({"x": b[x].shift(lag), "y": b[y]}).dropna()
    r = correlacao(dd["x"], dd["y"])
    if "pearson" not in r:
        st.info(f"Dados insuficientes (n = {r['n']}).")
        return
    linha_kpis([
        kpi("Pearson r", br(r["pearson"], 2), None, f"p = {br(r['p_pearson'], 3)}"),
        kpi("Spearman ρ", br(r["spearman"], 2), None, f"p = {br(r['p_spearman'], 3)}"),
        kpi("R² da regressão", br(r["r2"], 2), None, f"{br(r['r2'] * 100, 0)}% da variação explicada"),
        kpi("Inclinação", br(r["inclinacao"], 3), None, f"{ROTULOS[y].split(' (')[0]} por unidade de X"),
        kpi("Anos (n)", str(r["n"]), None, "amostra pequena" if r["n"] < 12 else "", tom="laranja" if r["n"] < 12 else ""),
    ])
    e, d = st.columns(2)
    dd2 = dd.reset_index().rename(columns={"index": "ano"})
    fig = px.scatter(dd2, x="x", y="y", text="ano", trendline="ols", trendline_color_override=MARROM,
                     labels={"x": ROTULOS[x] + (f" (t−{lag})" if lag else ""), "y": ROTULOS[y]},
                     color_discrete_sequence=[VERDE])
    fig.update_traces(textposition="top center", textfont=dict(size=9, color=TINTA2),
                      marker=dict(size=10, line=dict(width=1.5, color="white")), selector=dict(mode="markers+text"))
    grafico(estilo(fig, f"{rel} · regressão linear", legenda=False), e)
    s = b[y].dropna()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines+markers", name=ROTULOS[y], line=dict(color=VERDE_CLARO)))
    fig.add_trace(go.Scatter(x=s.index, y=s.rolling(mm_n, min_periods=mm_n).mean(), mode="lines",
                             name=f"Média móvel {mm_n} anos", line=dict(color=VERDE_ESC, width=3)))
    grafico(estilo(fig, f"{ROTULOS[y]} e média móvel"), d)
    conclusoes([f"{rel}: {ler_correlacao(r['pearson'], r['p_pearson'])} (Pearson r = {br(r['pearson'], 2)}, "
                f"n = {r['n']}).",
                "Correlação não implica causalidade: outras variáveis (manejo, idade dos pomares, área, câmbio) "
                "podem explicar as duas séries ao mesmo tempo." if abs(r["pearson"]) >= .4 else
                "A associação é fraca: a variável X, sozinha, explica pouco da variação de Y."])

    c = f_comex(D["comex"])
    if not c.empty and c["data"].nunique() >= 24:
        secao("Sazonalidade das exportações", "Em que meses o Brasil exporta mais e a que preço?")
        m = c.groupby("data").agg(kg=("kg_liquido", "sum"), usd=("fob_usd", "sum")).asfreq("MS")
        m["mes"] = m.index.month
        m["preco"] = m["usd"] / m["kg"].replace(0, np.nan)
        m["kg_rel"] = m["kg"] / m["kg"].rolling(12, center=True, min_periods=6).mean()
        prof = m.groupby("mes").agg(vol=("kg_rel", "mean"), preco=("preco", "mean")).reset_index()
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=prof["mes"], y=prof["vol"] * 100 - 100, name="Volume vs tendência (%)",
                             marker_color=np.where(prof["vol"] >= 1, VERDE_MED, MARROM_CLARO),
                             hovertemplate="mês %{x}: %{y:+.0f}%<extra></extra>"), secondary_y=False)
        fig.add_trace(go.Scatter(x=prof["mes"], y=prof["preco"], name="Preço médio (US$/kg)", mode="lines+markers",
                                 line=dict(color=LARANJA), hovertemplate="US$ %{y:.2f}/kg<extra></extra>"),
                      secondary_y=True)
        fig.update_xaxes(tickvals=list(range(1, 13)),
                         ticktext=["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"])
        fig.update_yaxes(title_text="% vs tendência", secondary_y=False)
        fig.update_yaxes(title_text="US$/kg", secondary_y=True, showgrid=False)
        grafico(estilo(fig, "Perfil sazonal: volume exportado e preço por mês"))


def aba_periodos(D):
    b = base_anual(D)
    if b.empty or len(b) < 4:
        st.info("São necessários pelo menos 4 anos de dados.")
        return
    anos = [int(x) for x in b.index]
    meio = anos[len(anos) // 2]
    e, d = st.columns(2)
    pa = e.slider("Período A", anos[0], anos[-1], (anos[0], meio - 1), key="cp_a")
    pb = d.slider("Período B", anos[0], anos[-1], (meio, anos[-1]), key="cp_b")
    cols = [c for c in ROTULOS if c in b.columns and b[c].notna().any() and c != "preco"]
    A = b.loc[(b.index >= pa[0]) & (b.index <= pa[1]), cols].mean()
    B = b.loc[(b.index >= pb[0]) & (b.index <= pb[1]), cols].mean()
    tab = pd.DataFrame({"Indicador": [ROTULOS[c] for c in cols], f"A ({pa[0]}–{pa[1]})": A.values,
                        f"B ({pb[0]}–{pb[1]})": B.values})
    tab["Variação B vs A"] = (B.values / np.where(A.values == 0, np.nan, A.values) - 1)
    tab.loc[[c == "oni" for c in cols], "Variação B vs A"] = np.nan  # anomalia: % não faz sentido
    e, d = st.columns([1.2, 1])
    e.dataframe(tab, hide_index=True, width="stretch", column_config={
        tab.columns[1]: st.column_config.NumberColumn(format="localized"),
        tab.columns[2]: st.column_config.NumberColumn(format="localized"),
        "Variação B vs A": st.column_config.NumberColumn(format="percent")})
    tv = tab.dropna(subset=["Variação B vs A"])
    fig = go.Figure(go.Bar(x=tv["Variação B vs A"] * 100, y=tv["Indicador"], orientation="h",
                           marker_color=np.where(tv["Variação B vs A"] >= 0, VERDE_MED, VERMELHO),
                           hovertemplate="%{y}: %{x:+.1f}%<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="% (média B vs média A)")
    grafico(estilo(fig, "Variação entre períodos", legenda=False, h=380), d)
    with e:
        baixar(tab, "comparacao_periodos", "cp")
    txt = []
    for c, rot in (("producao_t", "a produção média"), ("preco_real", "o preço real médio"),
                   ("rend", "a produtividade média"), ("chuva_mm", "a chuva média")):
        if c in cols and np.isfinite(var_pct(B[c], A[c])):
            v = var_pct(B[c], A[c])
            txt.append(f"No período B, {rot} foi <b>{pct_txt(v, cor=False)}</b> "
                       f"{'maior' if v > 0 else 'menor'} que no período A.")
    conclusoes(txt)


def aba_previsoes(D):
    b = base_anual(D)
    c = f_comex(D["comex"])
    series = {}
    if not b.empty:
        for k, rot in (("producao_t", "Produção anual (t)"), ("rend", "Produtividade anual (kg/ha)"),
                       ("preco_real", "Preço real ao produtor (R$/kg)")):
            s = b[k].dropna() if k in b else pd.Series(dtype=float)
            if len(s) >= 10:
                series[rot] = (s, None, 3, "ano")
    if not c.empty:
        m = c.groupby("data").agg(kg=("kg_liquido", "sum"), usd=("fob_usd", "sum")).asfreq("MS").fillna(0)
        m["preco"] = (m["usd"] / m["kg"].replace(0, np.nan)).interpolate().bfill()
        if len(m) >= 36:
            series["Preço FOB mensal (US$/kg)"] = (m["preco"], 12, 12, "mes")
            series["Volume exportado mensal (t)"] = (m["kg"] / 1000, 12, 12, "mes")
    if not series:
        st.info("Séries curtas demais para prever (mínimo 10 anos ou 36 meses).")
        return
    e, d = st.columns([2, 1])
    nome = e.selectbox("Série", list(series), key="pv_serie")
    s, saz, n_teste, freq = series[nome]
    h = d.slider("Horizonte", 1 if freq == "ano" else 6, 5 if freq == "ano" else 24, 3 if freq == "ano" else 12,
                 key=f"pv_h_{freq}")
    secao("1 · Avaliação com separação temporal",
          f"Os modelos treinam sem os últimos {n_teste} {'anos' if freq == 'ano' else 'meses'} e são testados neles.")
    met, prevs = avaliar_modelos(s, n_teste, saz)
    melhor = met.sort_values("MAPE (%)").iloc[0]["Modelo"]
    e, d = st.columns([1.3, 1])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines+markers" if freq == "ano" else "lines",
                             name="Observado", line=dict(color=TINTA)))
    idx_t = s.index[-n_teste:]
    for (k, v), cor in zip(prevs.items(), [CINZA_OUTROS, CAT[0], LARANJA]):
        fig.add_trace(go.Scatter(x=idx_t, y=v, mode="lines+markers", name=k, line=dict(color=cor, dash="dash")))
    fig.add_vrect(x0=idx_t[0], x1=idx_t[-1], fillcolor=AREIA, opacity=.5, line_width=0,
                  annotation_text="teste", annotation_position="top left")
    grafico(estilo(fig, "Real × previsto no período de teste"), e)
    with d:
        st.dataframe(met, hide_index=True, width="stretch", column_config={
            "MAE": st.column_config.NumberColumn(format="localized"),
            "RMSE": st.column_config.NumberColumn(format="localized"),
            "MAPE (%)": st.column_config.NumberColumn(format="%.1f")})
        nota(f"Melhor no teste: <b>{melhor}</b>. MAE = erro médio absoluto; RMSE penaliza erros grandes; "
             f"MAPE = erro percentual médio. Um modelo só agrega valor se bater o <b>ingênuo</b>.")

    secao("2 · Previsão (modelo com menor erro no teste, reajustado com toda a série)")
    fc, li, ls = MODELOS[melhor](s.to_numpy(dtype=float), h, saz)
    fut = (list(range(int(s.index[-1]) + 1, int(s.index[-1]) + 1 + h)) if freq == "ano" else
           pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS"))
    grafico(grafico_previsao(s, fut, fc, li, ls, f"{nome} · {melhor}", nome.split("(")[-1].rstrip(")"),
                             janela=len(s) if freq == "ano" else 60))
    tb = pd.DataFrame({"Período": [str(x) if freq == "ano" else f"{x:%m/%Y}" for x in fut], "Previsto": fc,
                       "Limite inferior (~95%)": li, "Limite superior (~95%)": ls})
    st.dataframe(tb, hide_index=True, width="stretch",
                 column_config={k: st.column_config.NumberColumn(format="localized") for k in tb.columns[1:]})
    baixar(tb, "previsao", "pv")
    aviso("<b>Limitações:</b> séries anuais curtas (≈ 20 pontos) geram intervalos largos; os modelos são "
          "univariados (não usam clima, câmbio ou área) e assumem que o padrão passado continua. Choques — "
          "secas, pragas, tarifas — não são antecipados. Use como referência, nunca como certeza.")


def aba_cenarios(D):
    c = f_comex(D["comex"])
    vcol, moeda = col_valor()
    if c.empty or c["data"].nunique() < 18:
        st.info("São necessários pelo menos 18 meses de exportações (com os filtros atuais) para simular cenários.")
        return
    aviso("<span class='sim'>SIMULAÇÃO</span>Receita de exportação prevista (Holt-Winters) sob choques de clima e "
          "tarifa. Os parâmetros são hipóteses ajustáveis — não são dados observados.")
    mens = c.groupby("data").agg(kg=("kg_liquido", "sum"), usd=("fob_usd", "sum")).asfreq("MS").fillna(0)
    mens["preco"] = (mens["usd"] / mens["kg"].replace(0, np.nan)).interpolate().bfill()
    h = st.slider("Horizonte (meses)", 6, 36, 18, key="pv_h")
    fut = pd.date_range(mens.index[-1] + pd.offsets.MonthBegin(1), periods=h, freq="MS")
    kg_fc = prever(mens["kg"], h)[0]
    pr_fc = prever(mens["preco"], h)[0]

    beta_padrao = float(st.session_state.get("beta_clima", np.nan))
    if not np.isfinite(beta_padrao):
        beta_padrao = elasticidade_clima(D)[0]
    beta_padrao = float(np.clip(beta_padrao if np.isfinite(beta_padrao) else 0.6, 0.05, 2.0))
    tar_atual = D["tarifa"]["aliquota_geral_brasil_pct"].iloc[-1] if not D["tarifa"].empty else 50.0
    a, b, cc = st.columns(3)
    with a:
        st.markdown("**🌦️ Clima (seca)**")
        anom = st.slider("Anomalia de chuva (%)", -70, 30, -35, key="pv_anom")
        beta = st.number_input("Elasticidade chuva→produção (β)", 0.0, 3.0, round(beta_padrao, 2), 0.05,
                               key="pv_beta", help="Estimada em Clima e El Niño (efeito fixo por estado).")
        flex = st.slider("Repasse ao preço (% do choque de oferta)", 0, 100, 30, key="pv_flex",
                         help="O Brasil é preço-tomador; use valores baixos.") / 100
    with b:
        st.markdown("**🇺🇸 Tarifaço**")
        tar = st.slider("Alíquota adicional nos EUA (%)", 0, 100, int(tar_atual or 50), key="pv_tar") / 100
        elas = st.slider("Elasticidade-preço da demanda dos EUA", -4.0, 0.0, -1.5, 0.1, key="pv_elas")
        absorve = st.slider("Parte da tarifa absorvida pelo exportador (%)", 0, 100, 30, key="pv_abs") / 100
    with cc:
        st.markdown("**🔁 Mercado e câmbio**")
        redir = st.slider("Volume perdido redirecionado a outros mercados (%)", 0, 100, 60, key="pv_redir") / 100
        desc = st.slider("Desconto no redirecionado (%)", 0, 40, 8, key="pv_desc") / 100
        dcamb = st.slider("Variação do dólar (%)", -30, 30, 0, key="pv_camb") / 100

    ult12 = c[c["data"] > c["data"].max() - pd.DateOffset(months=12)]
    s_us = ult12.loc[ult12["pais"] == "Estados Unidos", "kg_liquido"].sum() / max(ult12["kg_liquido"].sum(), 1)
    fx = 1.0
    if moeda == "R$":
        fx = (D["cambio"].iloc[-1] if not D["cambio"].empty else 5.5) * (1 + dcamb)

    def tarifar(kg, p):
        kg_us, kg_out = kg * s_us, kg * (1 - s_us)
        kg_us_t = np.maximum(kg_us * (1 + elas * tar * (1 - absorve)), 0)
        p_us = p * (1 + tar * (1 - absorve)) / (1 + tar)
        perdido = kg_us - kg_us_t
        return kg_us_t * p_us + kg_out * p + perdido * redir * p * (1 - desc), kg_us_t + kg_out + perdido * redir

    choque = beta * anom / 100
    kg_cl, pr_cl = kg_fc * (1 + choque), pr_fc * (1 - choque * flex)
    rec = {"Base": kg_fc * pr_fc, "Clima": kg_cl * pr_cl}
    rec["Tarifaço"], _ = tarifar(kg_fc, pr_fc)
    rec["Combinado"], _ = tarifar(kg_cl, pr_cl)
    cen = pd.DataFrame({k: v * fx for k, v in rec.items()}, index=fut)
    base_tot = cen["Base"].sum()
    cards = [kpi("Receita base prevista", compacto(base_tot, moeda + " "), None, f"{h} meses")]
    for k in ("Clima", "Tarifaço", "Combinado"):
        perda = base_tot - cen[k].sum()
        cards.append(kpi(f"Prejuízo · {k}", compacto(perda, moeda + " "), -perda / base_tot, "vs base", tom="laranja"))
    linha_kpis(cards)
    nota(f"Choque climático aplicado: <b>{br(choque * 100, 1)}%</b> no volume e "
         f"<b>{br(-choque * flex * 100, 1)}%</b> no preço · Fatia EUA (12m): <b>{br(s_us * 100, 1)}%</b>.")
    e, d = st.columns([1.5, 1])
    cl_ = cen.reset_index(names="data").melt(id_vars="data", var_name="Cenário", value_name="v")
    fig = px.line(cl_, x="data", y="v", color="Cenário", color_discrete_map=CORES_CENARIO,
                  labels={"v": f"Receita ({moeda})", "data": ""})
    grafico(estilo(fig, "Receita mensal de exportação por cenário"), e)
    anual = cen.groupby(cen.index.year).sum()
    pa = pd.DataFrame({k: anual["Base"] - anual[k] for k in ("Clima", "Tarifaço", "Combinado")})
    pal = pa.reset_index(names="ano").melt(id_vars="ano", var_name="Cenário", value_name="perda")
    pal["ano"] = pal["ano"].astype(str)
    fig = px.bar(pal, x="ano", y="perda", color="Cenário", barmode="group", color_discrete_map=CORES_CENARIO,
                 labels={"perda": f"Prejuízo ({moeda})", "ano": ""})
    grafico(estilo(fig, "Prejuízo anual vs base"), d)

    secao("Prejuízo regional (rateio pela receita dos últimos 12 meses por estado)")
    sh_uf = ult12.groupby("uf")[vcol].sum()
    sh_uf = (sh_uf / sh_uf.sum()).sort_values(ascending=False)
    us_uf = ult12[ult12["pais"] == "Estados Unidos"].groupby("uf")[vcol].sum()
    us_uf = us_uf / max(us_uf.sum(), 1)
    reg = pd.DataFrame({
        "UF": sh_uf.index, "Participação": sh_uf.values,
        "Clima": (base_tot - cen["Clima"].sum()) * sh_uf.values,
        "Tarifaço": (base_tot - cen["Tarifaço"].sum()) * us_uf.reindex(sh_uf.index).fillna(0).values,
    })
    reg["Combinado"] = reg["Clima"] + reg["Tarifaço"]
    st.dataframe(reg, hide_index=True, width="stretch", key="t_prej_uf", selection_mode="multi-row",
                 on_select=partial(cb_tabela, "t_prej_uf", "f_ufs", reg["UF"].tolist()),
                 column_config={"Participação": st.column_config.ProgressColumn(format="percent", min_value=0,
                                                                                max_value=1),
                                **{k: st.column_config.NumberColumn(f"{k} ({moeda})", format="localized")
                                   for k in ("Clima", "Tarifaço", "Combinado")}})

    p = f_pam(D["pam"])
    if not p.empty and p["ano"].nunique() >= 6:
        secao("Produção anual (IBGE) — previsão e quebra de safra")
        an = p.groupby("ano")[["qtd_t", "valor_mil_reais"]].sum()
        hz = st.slider("Anos à frente", 1, 5, 3, key="pv_anos")
        fc, li, ls = prever(an["qtd_t"], hz, sazonal=None)
        anos_f = list(range(an.index.max() + 1, an.index.max() + 1 + hz))
        preco_t = (an["valor_mil_reais"].iloc[-3:].sum() * 1000) / an["qtd_t"].iloc[-3:].sum()
        perda_t = -fc * choque
        e, d = st.columns([1.5, 1])
        fig = grafico_previsao(an["qtd_t"], anos_f, fc, li, ls, "Produção brasileira (t)", "t")
        fig.add_trace(go.Scatter(x=anos_f, y=fc * (1 + choque), mode="lines+markers", name="Com seca",
                                 line=dict(color=CORES_CENARIO["Clima"], dash="dot")))
        grafico(fig, e)
        tb = pd.DataFrame({"Ano": anos_f, "Produção prevista (t)": fc, "Com seca (t)": fc * (1 + choque),
                           "Quebra (t)": perda_t, "Prejuízo ao produtor (R$)": perda_t * preco_t})
        d.dataframe(tb, hide_index=True, width="stretch",
                    column_config={k: st.column_config.NumberColumn(format="localized") for k in tb.columns if k != "Ano"})
        d.caption(f"Preço médio ao produtor (3 últimos anos): R$ {br(preco_t / 1000, 2)}/kg")


# =============================================================================
# 13. DASHBOARD 7 — DADOS E METODOLOGIA
# =============================================================================
def _periodo(df: pd.DataFrame, col: str, mensal: bool = False) -> str:
    if df.empty or col not in df:
        return "sem dados"
    if mensal:
        return f"{df[col].min():%m/%Y} a {df[col].max():%m/%Y}"
    return f"{int(df[col].min())} a {int(df[col].max())}"


def pagina_dados(D, demo: bool):
    hero("Dados e Metodologia", "Fontes, períodos, tratamentos, limitações e fórmulas — e as tabelas usadas, com "
         "exportação em CSV e Excel.", ["Modo demonstração" if demo else "Fonte: Supabase", "Transparência"],
         eyebrow="Dashboard 7")
    t1, t2, t3 = st.tabs(["📚 Fontes e metodologia", "🗂️ Tabelas e exportação", "🔄 Atualizar dados"])
    with t1:
        metodologia(D, demo)
    with t2:
        tabelas(D)
    with t3:
        pagina_atualizar()


def metodologia(D, demo: bool):
    log = D["log"]
    ult = {}
    if not log.empty:
        lg = log[log["status"] == "ok"].copy()
        lg["executado_em"] = pd.to_datetime(lg["executado_em"], errors="coerce", utc=True)
        ult = lg.groupby("fonte")["executado_em"].max().dt.tz_convert("America/Fortaleza") \
            .dt.strftime("%d/%m/%Y %H:%M").to_dict()
    c, b = D["comex"], D["bcb"]
    fontes = pd.DataFrame([
        {"Fonte": "IBGE / SIDRA — PAM (tabela 5457)", "Conteúdo": "Quantidade produzida, área colhida, rendimento e "
         "valor da produção da castanha de caju (lavoura permanente)", "Granularidade": "Anual · UF",
         "Unidades": "t · ha · kg/ha · mil R$", "Período": _periodo(D["pam"], "ano"), "Atualizado": ult.get("pam", "—")},
        {"Fonte": "MDIC — Comex Stat", "Conteúdo": "Exportações NCM 0801.31 (com casca) e 0801.32 (amêndoa)",
         "Granularidade": "Mensal · UF de origem · país", "Unidades": "US$ FOB · kg líquido",
         "Período": _periodo(c, "data", True) if not c.empty else "sem dados", "Atualizado": ult.get("comex", "—")},
        {"Fonte": "FAOSTAT (QCL, TCL, PP)", "Conteúdo": "Produção, área, rendimento, comércio e preço ao produtor "
         "no mundo", "Granularidade": "Anual · país", "Unidades": "t · ha · mil US$ · US$/t",
         "Período": _periodo(D["fao"], "ano"), "Atualizado": ult.get("fao", "—")},
        {"Fonte": "Open-Meteo Archive (reanálise ERA5)", "Conteúdo": "Chuva, evapotranspiração (ET0) e temperatura "
         "em 14 municípios-polo (5 no Brasil)", "Granularidade": "Mensal · município-polo",
         "Unidades": "mm · °C", "Período": _periodo(D["clima"], "ano"), "Atualizado": ult.get("clima", "—")},
        {"Fonte": "Banco Central — SGS 3698 e 433", "Conteúdo": "Dólar PTAX (média mensal) e IPCA mensal",
         "Granularidade": "Mensal", "Unidades": "R$/US$ · %",
         "Período": _periodo(b, "data", True) if not b.empty else "sem dados", "Atualizado": ult.get("bcb", "—")},
        {"Fonte": "Tarifas dos EUA (tabela de referência)", "Conteúdo": "Alíquotas adicionais sobre a castanha e "
         "sobre o Brasil", "Granularidade": "Por vigência", "Unidades": "%",
         "Período": (f"{D['tarifa']['inicio'].min():%m/%Y} a {D['tarifa']['inicio'].max():%m/%Y}"
                     if not D["tarifa"].empty else "sem dados"), "Atualizado": ult.get("tarifa", "—")},
        {"Fonte": "NOAA / CPC — ONI", "Conteúdo": "Índice Oceânico Niño (El Niño/La Niña), lido direto da NOAA "
         "a cada abertura (não fica no banco)", "Granularidade": "Trimestre móvel",
         "Unidades": "°C (anomalia TSM Niño 3.4)",
         "Período": (f"{D['oni']['data'].min():%m/%Y} a {D['oni']['data'].max():%m/%Y}"
                     if not D["oni"].empty else "indisponível"), "Atualizado": "na abertura do app"},
    ])
    if demo:
        aviso("<span class='sim'>DEMONSTRAÇÃO</span>Os números exibidos agora são sintéticos (banco vazio). "
              "Os períodos abaixo descrevem esses dados de exemplo.")
    secao("Fontes utilizadas")
    st.dataframe(fontes, hide_index=True, width="stretch")

    secao("Dados ausentes")
    linhas = []
    for nome, k in (("PAM", "pam"), ("Comex", "comex"), ("FAO", "fao"), ("Clima", "clima"), ("BCB", "bcb")):
        df = D[k]
        if df.empty:
            linhas.append({"Tabela": nome, "Linhas": 0, "Colunas com ausentes": "tabela vazia", "% máximo ausente": np.nan})
            continue
        na = df.isna().mean()
        na = na[na > 0].sort_values(ascending=False)
        linhas.append({"Tabela": nome, "Linhas": len(df),
                       "Colunas com ausentes": ", ".join(na.index[:5]) or "nenhuma",
                       "% máximo ausente": na.max() if len(na) else 0.0})
    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch", column_config={
        "Linhas": st.column_config.NumberColumn(format="localized"),
        "% máximo ausente": st.column_config.NumberColumn(format="percent")})

    e, d = st.columns(2)
    with e:
        secao("Tratamentos realizados")
        st.markdown("""
- **Carga incremental (upsert)** no Supabase pela chave natural de cada tabela — sem duplicar linhas.
- **Preço ao produtor** = valor da produção ÷ quantidade (mil R$ ÷ t = R$/kg).
- **Preço real**: R$ de cada ano levados ao último mês do IPCA (índice encadeado do SGS 433, média anual).
- **Conversão para R$** das exportações pela PTAX média do mês (SGS 3698).
- **Clima anual** só com anos de 12 meses; anomalia = desvio da média do mesmo mês no polo.
- **Estado × clima**: média dos municípios-polo do estado, cruzada com a produção do mesmo estado e ano.
- **FAO**: só países (ISO3); agregados regionais ficam fora dos rankings.
- Nomes de estado padronizados pela sigla IBGE; datas no padrão dd/mm/aaaa.
""")
        secao("Fórmulas dos indicadores")
        st.markdown(r"""
- Produtividade (kg/ha) $= \dfrac{\text{produção (t)} \times 1000}{\text{área colhida (ha)}}$
- Receita bruta $= \text{produção} \times \text{preço de venda}$ (= valor da produção do IBGE)
- Custo por kg $= \dfrac{\text{custo total}}{\text{produção}}$, com custo total $= \text{custo/ha} \times \text{área colhida}$
- Margem bruta $= \text{receita bruta} - \text{custo total}$ · Margem (%) $= \dfrac{\text{margem}}{\text{receita}} \times 100$
- Variação (%) $= \left(\dfrac{\text{atual}}{\text{anterior}} - 1\right) \times 100$
- Preço real$_t$ $= \text{preço}_t \times \dfrac{\text{IPCA}_{\text{último mês}}}{\overline{\text{IPCA}}_t}$
""")
    with d:
        secao("Metodologia ENSO e dos modelos")
        st.markdown("""
- **El Niño / La Niña (NOAA/CPC):** episódio quando o ONI (1 casa decimal) fica ≥ +0,5 °C ou ≤ −0,5 °C por
  **5 trimestres móveis consecutivos**. Intensidade pelo pico: fraca (0,5–0,9), moderada (1,0–1,4),
  forte (1,5–1,9), muito forte (≥ 2,0). Um ano só é classificado se o episódio cobrir **pelo menos metade**
  da janela (jan–jun, estação chuvosa do semiárido, ou jan–dez); senão é **neutro**.
- **Correlações:** Pearson (linear) e Spearman (monótona), com p-valor; regressão linear simples (MQO).
- **Elasticidade chuva → produtividade:** regressão log-log com efeito fixo por estado.
- **Previsões:** três modelos — ingênuo (último valor / mesmo mês do ano anterior), regressão linear de tendência
  e Holt-Winters amortecido. Avaliação com **separação temporal** (últimos 3 anos ou 12 meses como teste),
  métricas MAE, RMSE e MAPE; o melhor no teste é reajustado com toda a série. Intervalo ≈ 95% pelos resíduos.
  Random Forest não foi usado: com ~20 observações anuais ele tende a sobreajustar.
- **Cenários e rentabilidade:** simulações com parâmetros do usuário, sempre identificadas como estimativa.
""")
        secao("Limitações")
        st.markdown("""
- A base é **estadual**: não há dados municipais nem de **área plantada** carregados (só área colhida).
- **Produção extrativista** (PEVS) não está na base — os números são só da série agrícola.
- **Custos de produção** não existem na base: a rentabilidade é simulada.
- **Preço mensal ao produtor** não está disponível; a análise mensal usa o preço FOB de exportação.
- O clima vem de **reanálise** (ERA5) em pontos-polo, não de estações INMET/FUNCEME; representa o estado de
  forma aproximada.
- Séries anuais curtas limitam testes estatísticos: resultados com n < 12 devem ser lidos como indicativos.
""")


def tabelas(D):
    chips_filtros(externo=True)
    tabs = {
        "PAM (IBGE)": f_pam(D["pam"]).drop(columns=["cod_str"], errors="ignore"),
        "Exportações (MDIC)": f_comex(D["comex"]),
        "FAOSTAT": D["fao"][D["fao"]["ano"].between(*st.session_state["f_anos"])] if not D["fao"].empty else D["fao"],
        "Clima": D["clima"][D["clima"]["ano"].between(*st.session_state["f_anos"])] if not D["clima"].empty
        else D["clima"],
        "ENSO (NOAA)": D["oni"].drop(columns=["sinal", "bloco"], errors="ignore"),
        "BCB": D["bcb"], "Tarifas EUA": D["tarifa"], "Log ETL": D["log"],
    }
    for aba, (nome, df) in zip(st.tabs(list(tabs)), tabs.items()):
        with aba:
            busca = st.text_input("🔎 Buscar", key=f"busca_{nome}", placeholder="filtra qualquer coluna de texto")
            if busca and not df.empty:
                txt = df.select_dtypes(include="object").astype(str)
                df = df[txt.apply(lambda col: col.str.contains(busca, case=False, na=False)).any(axis=1)]
            st.caption(f"{br(len(df))} linhas")
            st.dataframe(df, width="stretch", hide_index=True, height=440)
            baixar(df, nome.split(" ")[0].lower(), f"tb_{nome}")


def pagina_atualizar():
    try:
        senha_cfg = st.secrets["app"]["admin_password"]
    except Exception:
        senha_cfg = None
    if not senha_cfg:
        st.warning("Defina `[app] admin_password` no secrets para habilitar a atualização.")
        return
    st.caption("Roda o ETL das APIs públicas e grava no Supabase (upsert, sem duplicar).")
    if st.text_input("Senha de administrador", type="password", key="adm_pw") != senha_cfg:
        st.info("Informe a senha para continuar.")
        return
    e, d = st.columns([2, 1])
    fontes = e.multiselect("Fontes", list(etl.FONTES), default=list(etl.FONTES), key="adm_fontes")
    ano_ini = d.number_input("Ano inicial", 1997, dt.date.today().year, 2005, key="adm_ano")
    c1, c2 = st.columns(2)
    if c1.button("🛠️ Criar/atualizar tabelas", width="stretch"):
        try:
            etl.criar_schema(_conn().engine)
            st.success("Schema ok.")
        except Exception as ex:
            st.error(f"Falhou: {ex}")
    if c2.button("🚀 Rodar carga agora", type="primary", width="stretch"):
        with st.status("Executando ETL…", expanded=True) as status:
            res = etl.executar(fontes, int(ano_ini), engine=_conn().engine, log=status.write)
            ok = all(v["status"] == "ok" for v in res.values())
            status.update(label="Carga concluída" if ok else "Carga concluída com erros",
                          state="complete" if ok else "error")
        st.dataframe(pd.DataFrame(res).T, width="stretch")
        carregar_banco.clear()
        st.toast("Cache limpo — os painéis já usam os dados novos.", icon="✅")


# =============================================================================
# 14. MAIN
# =============================================================================
def main():
    bruto, erro = carregar_banco()
    vazio = not bruto or all(bruto.get(k, pd.DataFrame()).empty for k in ("pam", "comex", "fao"))
    demo = False
    if vazio:
        with st.sidebar:
            demo = st.toggle("Modo demonstração", value=True, key="modo_demo",
                             help="O banco está vazio ou inacessível. Mostra dados sintéticos até a 1ª carga.")
    D = preparar(dados_demo() if demo else (bruto or {}))
    pagina = barra_lateral(D)

    if demo:
        st.warning("🧪 **Modo demonstração** — dados SINTÉTICOS, só para navegar. "
                   "Rode a carga em *Dados e Metodologia → Atualizar dados* (ou `python etl.py`)."
                   + (f"\n\nDetalhe da conexão: `{erro}`" if erro else ""))
    elif erro:
        st.caption(f"⚠️ {erro}")

    {"Visão Geral": pagina_visao_geral, "Análise de Preços": pagina_precos, "Produção Agrícola": pagina_producao,
     "Clima e El Niño": pagina_clima, "Rentabilidade": pagina_rentabilidade,
     "Correlações e Previsões": pagina_correlacoes,
     "Dados e Metodologia": lambda d: pagina_dados(d, demo)}.get(pagina, pagina_visao_geral)(D)

    st.markdown('<div class="rodape">🌰 <b>CajuData Insights</b> · Fontes: IBGE/SIDRA (PAM 5457) · MDIC Comex Stat '
                '(NCM 0801.31/0801.32) · FAOSTAT (QCL, TCL, PP) · Open-Meteo (ERA5) · Banco Central SGS (3698, 433) · '
                'NOAA/CPC (ONI). Dados observados, estimados e previstos são identificados em cada painel; '
                'previsões são estimativas estatísticas, não recomendações de negócio.</div>',
                unsafe_allow_html=True)


main()
