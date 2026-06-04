"""
app.py · Arauco México — Financial Risk Advisory Platform
==========================================================
Equipo 1 · International Financial Management · TEC GDL 2026
"""

import copy
import math
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import assumptions as A
from engine import (
    forward_rate, forward_points,
    gk_call, gk_put, gk_delta_call, gk_delta_put,
    zccollar_cap_strike, zccollar_floor_strike,
    net_usd_exposure, get_fx_scenarios, scenario_pnl,
    monte_carlo_fx, risk_metrics, budget_rate,
    ebitda_fx_sensitivity,
    resin_cost_buildup, resin_shock_impact, resin_swap_pnl,
    effective_rate_forward, effective_rate_call_buyer,
    effective_rate_put_buyer, effective_rate_receiver_collar,
    derivative_pnl_forward, derivative_pnl_call,
    derivative_pnl_put, derivative_pnl_receiver_collar,
)

# ── yfinance (optional live feed) ─────────────────────────────────────────────
try:
    import yfinance as yf
    _HAS_YF = True
except ImportError:
    _HAS_YF = False

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Arauco · Risk Advisory",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# DESIGN TOKENS
# ─────────────────────────────────────────────────────────────────────────────
C = {
    "bg":       "#0B1426",
    "card":     "#152032",
    "card2":    "#1A2744",
    "border":   "#1E3A5F",
    "emerald":  "#00C896",
    "amber":    "#F59E0B",
    "red":      "#EF4444",
    "gold":     "#D4A24C",
    "text":     "#E8EEF6",
    "subtext":  "#8FA3BF",
    "muted":    "#4A6080",
    "plotbg":   "rgba(21,32,50,0.6)",
}

# ─────────────────────────────────────────────────────────────────────────────
# CSS INJECTION
# ─────────────────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,700;9..144,800&family=Archivo:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@300;400;500&display=swap');

    html, body, [data-testid="stAppViewContainer"] {{
        background: {C["bg"]} !important;
        font-family: 'Archivo', sans-serif !important;
        color: {C["text"]} !important;
    }}
    .stApp {{ background: {C["bg"]} !important; }}
    .main .block-container {{ padding-top: 1.5rem; max-width: 100%; }}

    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #0D1B2A 0%, #0B1620 100%) !important;
        border-right: 1px solid {C["border"]} !important;
    }}
    [data-testid="stSidebar"] .stMarkdown p,
    [data-testid="stSidebar"] label {{
        color: {C["subtext"]} !important;
        font-size: 0.82rem !important;
    }}
    [data-testid="stSidebar"] h3 {{
        color: {C["emerald"]} !important;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 0.75rem !important;
        letter-spacing: 0.1em !important;
        text-transform: uppercase !important;
    }}

    /* Slider, number input */
    .stSlider > div > div > div {{ background: {C["emerald"]} !important; }}
    .stNumberInput input, .stTextInput input, .stSelectbox select {{
        background: {C["card"]} !important;
        border: 1px solid {C["border"]} !important;
        color: {C["text"]} !important;
        border-radius: 8px !important;
    }}

    /* KPI Cards */
    .kpi-card {{
        background: linear-gradient(135deg, {C["card"]} 0%, {C["card2"]} 100%);
        border: 1px solid {C["border"]};
        border-radius: 14px;
        padding: 20px 22px;
        transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        min-height: 130px;
        position: relative;
        overflow: hidden;
    }}
    .kpi-card:hover {{
        transform: translateY(-5px);
        box-shadow: 0 16px 40px rgba(0,200,150,0.18);
        border-color: {C["emerald"]};
    }}
    .kpi-card::after {{
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 3px;
        border-radius: 14px 14px 0 0;
        background: var(--accent, {C["emerald"]});
    }}
    .kpi-label {{
        color: {C["subtext"]};
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 10px;
    }}
    .kpi-value {{
        font-family: 'IBM Plex Mono', monospace;
        font-size: 1.65rem;
        font-weight: 500;
        line-height: 1.1;
        margin-bottom: 6px;
    }}
    .kpi-sub {{
        font-size: 0.78rem;
        color: {C["subtext"]};
        font-family: 'IBM Plex Mono', monospace;
    }}

    /* Section chrome */
    .sec-eyebrow {{
        color: {C["emerald"]};
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.72rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-bottom: 4px;
    }}
    .sec-title {{
        font-family: 'Fraunces', serif;
        font-size: 1.7rem;
        font-weight: 700;
        color: {C["text"]};
        margin: 0 0 4px 0;
        line-height: 1.25;
    }}
    .sec-sub {{
        color: {C["subtext"]};
        font-size: 0.9rem;
        margin-bottom: 20px;
    }}

    /* Hero */
    .hero-wrap {{
        background: linear-gradient(135deg, {C["card"]} 0%, #162035 60%, {C["card"]} 100%);
        border: 1px solid rgba(0,200,150,0.2);
        border-radius: 18px;
        padding: 44px 48px 36px;
        margin-bottom: 28px;
        position: relative;
        overflow: hidden;
    }}
    .hero-wrap::before {{
        content: '';
        position: absolute;
        top: -80px; right: -80px;
        width: 320px; height: 320px;
        background: radial-gradient(circle, rgba(0,200,150,0.07) 0%, transparent 70%);
        pointer-events: none;
    }}
    .hero-eye {{
        color: {C["emerald"]};
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.78rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin-bottom: 12px;
    }}
    .hero-title {{
        font-family: 'Fraunces', serif;
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(135deg, {C["text"]} 30%, {C["emerald"]} 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        line-height: 1.15;
        margin-bottom: 14px;
    }}
    .hero-sub {{
        color: {C["subtext"]};
        font-size: 1.05rem;
        max-width: 720px;
        line-height: 1.65;
        margin-bottom: 0;
    }}

    /* Callout boxes */
    .mentor-note {{
        background: linear-gradient(135deg, rgba(0,200,150,0.08), rgba(0,168,255,0.04));
        border: 1px solid rgba(0,200,150,0.25);
        border-left: 4px solid {C["emerald"]};
        border-radius: 0 12px 12px 0;
        padding: 18px 22px;
        margin: 16px 0;
    }}
    .mentor-tag {{
        color: {C["emerald"]};
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.68rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-bottom: 8px;
    }}
    .mentor-body {{ color: #C5D5E8; font-size: 0.92rem; line-height: 1.7; }}

    .warn-note {{
        background: rgba(245,158,11,0.07);
        border: 1px solid rgba(245,158,11,0.3);
        border-left: 4px solid {C["amber"]};
        border-radius: 0 12px 12px 0;
        padding: 14px 18px;
        margin: 12px 0;
    }}
    .warn-body {{ color: #FCD34D; font-size: 0.88rem; line-height: 1.6; }}

    /* Assumption badge */
    .badge-assumption {{
        display: inline-block;
        background: rgba(245,158,11,0.1);
        border: 1px solid rgba(245,158,11,0.35);
        color: {C["amber"]};
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.68rem;
        padding: 3px 11px;
        border-radius: 20px;
        letter-spacing: 0.06em;
        margin-bottom: 14px;
    }}

    /* Instrument comparison table */
    .cmp-table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
    .cmp-table th {{
        background: {C["card"]};
        color: {C["subtext"]};
        padding: 10px 14px;
        text-align: left;
        font-weight: 600;
        font-size: 0.71rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        border-bottom: 1px solid {C["border"]};
    }}
    .cmp-table td {{
        padding: 10px 14px;
        border-bottom: 1px solid rgba(30,58,95,0.4);
        color: #C5D5E8;
        vertical-align: top;
    }}
    .cmp-table tr:hover td {{ background: rgba(0,200,150,0.04); }}
    .tag-rec {{
        background: rgba(0,200,150,0.15);
        color: {C["emerald"]};
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.72rem;
        font-weight: 600;
    }}

    /* Roadmap */
    .roadmap-wrap {{ display: flex; gap: 14px; }}
    .roadmap-phase {{
        flex: 1;
        background: {C["card"]};
        border-radius: 12px;
        padding: 18px 16px;
    }}
    .rp-horizon {{
        font-family: 'IBM Plex Mono', monospace;
        font-size: 0.7rem;
        color: {C["subtext"]};
        margin-bottom: 6px;
        letter-spacing: 0.06em;
    }}
    .rp-title {{
        font-family: 'Fraunces', serif;
        font-size: 1.05rem;
        font-weight: 700;
        margin-bottom: 12px;
    }}
    .rp-item {{
        color: #C5D5E8;
        font-size: 0.83rem;
        padding: 4px 0 4px 18px;
        position: relative;
        line-height: 1.5;
    }}
    .rp-item::before {{ content: '›'; position: absolute; left: 4px; }}

    /* Final recommendation */
    .rec-wrap {{
        background: linear-gradient(135deg, {C["card"]} 0%, {C["card2"]} 100%);
        border: 1px solid rgba(0,200,150,0.3);
        border-radius: 16px;
        padding: 36px 40px;
    }}
    .rec-head {{
        font-family: 'Fraunces', serif;
        font-size: 1.45rem;
        font-weight: 700;
        color: {C["text"]};
        margin-bottom: 20px;
        padding-bottom: 16px;
        border-bottom: 1px solid {C["border"]};
    }}
    .rec-row {{
        display: flex;
        gap: 18px;
        padding: 12px 0;
        border-bottom: 1px solid rgba(30,58,95,0.3);
        align-items: flex-start;
    }}
    .rec-num {{
        font-family: 'IBM Plex Mono', monospace;
        font-size: 1.1rem;
        color: {C["emerald"]};
        font-weight: 700;
        min-width: 28px;
        padding-top: 2px;
    }}
    .rec-text {{ color: #C5D5E8; font-size: 0.9rem; line-height: 1.65; }}
    .rec-bold {{ color: {C["text"]}; font-weight: 600; }}

    /* Divider */
    .sec-divider {{
        border: none;
        border-top: 1px solid rgba(30,58,95,0.45);
        margin: 36px 0;
    }}

    /* Fade-in */
    @keyframes fadeInUp {{
        from {{ opacity: 0; transform: translateY(16px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}
    .fi1 {{ animation: fadeInUp 0.5s ease 0.05s both; }}
    .fi2 {{ animation: fadeInUp 0.5s ease 0.15s both; }}
    .fi3 {{ animation: fadeInUp 0.5s ease 0.25s both; }}
    .fi4 {{ animation: fadeInUp 0.5s ease 0.35s both; }}

    /* Plotly chart background override */
    .js-plotly-plot .plotly {{ background: transparent !important; }}
    </style>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def fmt_usd(v, decimals=1):
    """Format USD millions with M suffix."""
    if abs(v) >= 1e6:
        return f"${v/1e6:.{decimals}f}M"
    return f"${v/1e3:.0f}K"

def fmt_mxn(v):
    if abs(v) >= 1e9:
        return f"MXN {v/1e9:.2f}B"
    return f"MXN {v/1e6:.1f}M"

def dark_layout(fig, title="", height=360, legend=True):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=C["plotbg"],
        font=dict(family="Archivo, sans-serif", color=C["subtext"], size=12),
        title=dict(text=title, font=dict(family="Fraunces, serif",
                   color=C["text"], size=15), x=0),
        height=height,
        margin=dict(l=12, r=12, t=36 if title else 16, b=12),
        showlegend=legend,
        legend=dict(
            bgcolor="rgba(13,27,42,0.85)",
            bordercolor=C["border"],
            borderwidth=1,
            font=dict(size=11),
        ),
    )
    fig.update_xaxes(gridcolor="rgba(30,58,95,0.4)", zerolinecolor="rgba(30,58,95,0.4)",
                     zeroline=True)
    fig.update_yaxes(gridcolor="rgba(30,58,95,0.4)", zerolinecolor="rgba(30,58,95,0.4)",
                     zeroline=True)
    return fig


def kpi_html(label, value, sub, color=None, accent=None):
    color   = color  or C["text"]
    accent  = accent or C["emerald"]
    return f"""
    <div class="kpi-card" style="--accent:{accent}">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value" style="color:{color}">{value}</div>
        <div class="kpi-sub">{sub}</div>
    </div>"""


def sec_header(num, title, subtitle=""):
    st.markdown(f"""
    <div class="fi1">
        <div class="sec-eyebrow">SECCIÓN {num}</div>
        <h2 class="sec-title">{title}</h2>
        {f'<p class="sec-sub">{subtitle}</p>' if subtitle else ''}
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# LIVE SPOT FEED
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def _fetch_live_spot() -> float | None:
    if not _HAS_YF:
        return None
    try:
        t = yf.Ticker("USDMXN=X")
        h = t.history(period="1d")
        if not h.empty:
            return float(h["Close"].iloc[-1])
    except Exception:
        pass
    return None


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="text-align:center;padding:16px 0 8px">
            <span style="font-family:'Fraunces',serif;font-size:1.3rem;
                         color:#E8EEF6;font-weight:700">🌲 Arauco México</span><br>
            <span style="font-family:'IBM Plex Mono',monospace;font-size:0.68rem;
                         color:#4A6080;letter-spacing:0.08em">RISK ADVISORY · 2026</span>
        </div>""", unsafe_allow_html=True)
        st.divider()

        # ── FX Market ─────────────────────────────────────────────────────────
        st.markdown("### FX Market")
        live_toggle = st.toggle("Precio en vivo (yfinance)", value=False,
                                disabled=not _HAS_YF,
                                help="Requiere yfinance instalado y conexión a red.")
        live_spot = None
        if live_toggle:
            live_spot = _fetch_live_spot()
            if live_spot:
                st.caption(f"Live: {live_spot:.4f} USD/MXN ✓")
            else:
                st.caption("Feed no disponible — usando manual")

        default_spot = live_spot if live_spot else A.SPOT_USDMXN
        spot = st.slider("Spot USD/MXN", 13.0, 24.0, float(default_spot), 0.05,
                         format="%.2f")
        rate_mxn = st.slider("Tasa MXN (Banxico, %)", 4.0, 15.0,
                              A.RATE_MXN * 100, 0.25, format="%.2f") / 100
        rate_usd = st.slider("Tasa USD (Fed Funds, %)", 1.0, 8.0,
                              A.RATE_USD * 100, 0.25, format="%.2f") / 100
        vol = st.slider("Vol implícita USD/MXN (%)", 5.0, 30.0,
                        A.VOL_USDMXN * 100, 0.5, format="%.1f") / 100

        st.divider()

        # ── Exposure ──────────────────────────────────────────────────────────
        st.markdown("### Exposición Arauco Mx")
        rev_mxn = st.number_input("Ingresos mensuales (MXN M)",
                                   value=A.MONTHLY_REVENUE_MXN / 1e6,
                                   step=10.0, format="%.0f") * 1e6
        pct_rev_usd = st.slider("% Ingresos en USD", 0, 100,
                                 int(A.PCT_REVENUE_USD * 100), 5) / 100
        cost_mxn = st.number_input("Costos mensuales (MXN M)",
                                    value=A.MONTHLY_COSTS_MXN / 1e6,
                                    step=10.0, format="%.0f") * 1e6
        pct_cost_usd = st.slider("% Costos en USD", 0, 100,
                                  int(A.PCT_COSTS_USD * 100), 5) / 100
        debt_usd = st.number_input("Servicio deuda USD/mes (M)",
                                    value=A.MONTHLY_DEBT_SERVICE_USD / 1e6,
                                    step=0.1, format="%.2f") * 1e6
        ebitda_annual = st.number_input("EBITDA anual USD (M)",
                                         value=A.EBITDA_ANNUAL_USD / 1e6,
                                         step=5.0, format="%.0f") * 1e6

        st.divider()

        # ── Hedging ───────────────────────────────────────────────────────────
        st.markdown("### Parámetros de Cobertura")
        horizon_months = st.selectbox("Horizonte", A.HORIZONS_MONTHS,
                                       index=A.DEFAULT_HORIZON_IDX)
        hedge_ratio = st.slider("Hedge ratio (%)", 0, 100,
                                 int(A.HEDGE_RATIO * 100), 5) / 100
        n_sims = st.selectbox("Simulaciones MC", [1_000, 5_000, 10_000, 25_000],
                               index=2)

        st.divider()

        # ── Resin Basket ──────────────────────────────────────────────────────
        st.markdown("### Canasta de Resina")
        basket = copy.deepcopy(A.RESIN_BASKET)
        for name, d in basket.items():
            with st.expander(name):
                d["volume_ton_month"] = st.number_input(
                    f"Vol {name} (ton/mes)", value=float(d["volume_ton_month"]),
                    step=100.0, key=f"vol_{name}")
                d["price_usd_ton"] = st.number_input(
                    f"Precio {name} (USD/ton)", value=float(d["price_usd_ton"]),
                    step=10.0, key=f"px_{name}")

        st.divider()
        st.markdown(
            '<span class="badge-assumption">⚠ Assumption / Placeholder Data</span>',
            unsafe_allow_html=True)

    return dict(
        spot=spot, rate_mxn=rate_mxn, rate_usd=rate_usd, vol=vol,
        rev_mxn=rev_mxn, pct_rev_usd=pct_rev_usd,
        cost_mxn=cost_mxn, pct_cost_usd=pct_cost_usd,
        debt_usd=debt_usd, ebitda_annual=ebitda_annual,
        horizon_months=horizon_months, hedge_ratio=hedge_ratio,
        n_sims=n_sims, basket=basket,
    )


# ─────────────────────────────────────────────────────────────────────────────
# COMPUTE ALL
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _mc(S0, rd, rf, sig, T, n):
    return monte_carlo_fx(S0, rd, rf, sig, T, n)


def compute_all(p: dict) -> dict:
    S, rd, rf, sig  = p["spot"], p["rate_mxn"], p["rate_usd"], p["vol"]
    T = p["horizon_months"] / 12

    F    = forward_rate(S, rd, rf, T)
    exp  = net_usd_exposure(p["rev_mxn"], p["pct_rev_usd"],
                            p["cost_mxn"], p["pct_cost_usd"],
                            p["debt_usd"], S)
    sens = ebitda_fx_sensitivity(p["rev_mxn"], p["pct_rev_usd"],
                                  p["cost_mxn"], p["pct_cost_usd"],
                                  S, p["ebitda_annual"])
    fx_scen = get_fx_scenarios(S, A.FX_SCENARIO_MOVES)
    scen    = scenario_pnl(exp["net_usd"], S, fx_scen, F,
                            p["hedge_ratio"], p["horizon_months"])

    # Options (ATM-forward)
    K_atm  = F
    c_prem = gk_call(S, K_atm, rd, rf, sig, T)
    p_prem = gk_put (S, K_atm, rd, rf, sig, T)
    c_delta = gk_delta_call(S, K_atm, rd, rf, sig, T)
    p_delta = gk_delta_put (S, K_atm, rd, rf, sig, T)

    # Collar (receiver: buy put @ floor, sell call @ cap)
    K_cap_oc  = S * 1.04          # sell call 4% OTM
    K_flr_oc  = zccollar_floor_strike(S, K_cap_oc, rd, rf, sig, T)

    # MC
    S_T = _mc(S, rd, rf, sig, T, p["n_sims"])
    rm  = risk_metrics(S_T, exp["net_usd"], S, F, p["hedge_ratio"], p["horizon_months"])
    br  = budget_rate(exp["net_usd"], S, p["ebitda_annual"], p["horizon_months"])

    # Resin
    resin = resin_cost_buildup(p["basket"], S)

    return dict(
        F=F, exp=exp, sens=sens, fx_scen=fx_scen, scen=scen,
        K_atm=K_atm, c_prem=c_prem, p_prem=p_prem,
        c_delta=c_delta, p_delta=p_delta,
        K_cap_oc=K_cap_oc, K_flr_oc=K_flr_oc,
        S_T=S_T, rm=rm, br=br, resin=resin, T=T,
    )


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1 — HERO + 6 KPI CARDS
# ─────────────────────────────────────────────────────────────────────────────
def s1_hero(p, c):
    exp  = c["exp"]
    sens = c["sens"]
    net  = exp["net_usd"]
    tag  = C["emerald"] if exp["is_receiver"] else C["amber"]

    st.markdown(f"""
    <div class="hero-wrap fi1">
        <div class="hero-eye">Equipo 1 · TEC GDL · International Financial Management 2026</div>
        <div class="hero-title">Arauco México<br>Financial Risk Advisory</div>
        <p class="hero-sub">
            Plataforma interactiva de gestión de riesgos cambiarios y de insumos
            para las operaciones de paneles MDF en México (Chihuahua · Durango · Zitácuaro).
            Todos los datos son <em>Assumption / Placeholder</em> — actualiza el sidebar.
        </p>
    </div>""", unsafe_allow_html=True)

    cols = st.columns(6)
    kpis = [
        ("Exposición Neta USD/mes",
         fmt_usd(net * 1e0), exp["position"], tag, tag),
        ("% Costos Dolarizados",
         f"{p['pct_cost_usd']*100:.0f}%", "Resina + capex importado", C["amber"], C["amber"]),
        ("% Ingresos en USD",
         f"{p['pct_rev_usd']*100:.0f}%", "Cobertura natural", C["emerald"], C["emerald"]),
        ("Sensibilidad EBITDA ±5% FX",
         f"{abs(sens['impact_pct_up']):.1f}%", "Impacto sobre EBITDA anual", C["gold"], C["gold"]),
        ("Hedge Ratio Activo",
         f"{p['hedge_ratio']*100:.0f}%", f"Horizonte {p['horizon_months']}m", C["emerald"], C["emerald"]),
        ("Forward Rate",
         f"{c['F']:.4f}", f"vs Spot {p['spot']:.4f}", C["gold"], C["gold"]),
    ]
    for col, (lbl, val, sub, color, acc) in zip(cols, kpis):
        with col:
            st.markdown(kpi_html(lbl, val, sub, color, acc), unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2 — EXECUTIVE SUMMARY
# ─────────────────────────────────────────────────────────────────────────────
def s2_exec_summary(p, c):
    sec_header("02", "Executive Summary",
               "Diagnóstico · Foco del cliente · Recomendación preliminar")

    col1, col2 = st.columns([3, 2])
    with col1:
        st.markdown(f"""
        <div class="badge-assumption">⚠ Assumption / Placeholder Data</div>
        <p style="color:{C['subtext']};line-height:1.75;font-size:0.93rem">
        Arauco México representa <strong style="color:{C['text']}">~10% del P&L del grupo</strong>,
        con plantas en Chihuahua, Durango y Zitácuaro (MDF). La operación tiene una cobertura
        natural significativa — aproximadamente el {p['pct_rev_usd']*100:.0f}% de los ingresos
        está denominado en USD — lo que limita la exposición neta cambiaria.
        </p>
        <p style="color:{C['subtext']};line-height:1.75;font-size:0.93rem">
        Sin embargo, el <strong style="color:{C['amber']}">costo de la resina (urea, fenol,
        metanol)</strong> representa el 30–40% del costo variable y ha mostrado alta volatilidad:
        la urea pasó de USD 575 a USD 875/ton en 12 meses, un incremento del
        <strong style="color:{C['red']}">52%</strong>. Estos insumos están indexados a
        benchmarks internacionales (ICIS/CRU/Platts), cotizados en USD, y
        <strong>no tienen futuros listados líquidos</strong> en México.
        </p>
        <p style="color:{C['subtext']};line-height:1.75;font-size:0.93rem">
        La recomendación preliminar es un programa <em>dual-track</em>: cobertura cambiaria
        estructurada (forwards escalonados + collar) para la exposición neta FX, y —
        con mayor urgencia — un mecanismo de fijación de precio de insumos vía
        swaps OTC o proxy (gas natural para urea) para proteger los márgenes operativos.
        </p>
        """, unsafe_allow_html=True)

        st.markdown(f"""
        <div class="mentor-note">
            <div class="mentor-tag">🎓 Nota del Tutor — Alineación con el cliente</div>
            <div class="mentor-body">
            En las sesiones con el cliente, Arauco declaró explícitamente que
            <strong>el FX no es su preocupación principal</strong>: tienen cobertura natural
            (~60% ingresos USD) y las coberturas FX previas generaron pérdidas. Su
            <strong>foco real es el costo de la resina</strong>. Esta plataforma refleja esa
            prioridad — la Sección 4 (Input-Cost Risk) es el corazón del análisis, y la
            sección FX se presenta como complemento, no como solución principal.
            El objetivo no es especular; es <em>reducir volatilidad, proteger márgenes
            y dar visibilidad al flujo de caja</em>.
            </div>
        </div>""", unsafe_allow_html=True)

    with col2:
        # Mini radar / priority card
        categories = ["Riesgo Resina", "Riesgo FX", "Riesgo Tasa", "Riesgo Liquidez", "Riesgo Operativo"]
        scores     = [9, 5, 4, 3, 4]
        fig = go.Figure(go.Scatterpolar(
            r=scores + [scores[0]],
            theta=categories + [categories[0]],
            fill="toself",
            line=dict(color=C["emerald"], width=2),
            fillcolor="rgba(0,200,150,0.12)",
            name="Risk Score",
        ))
        fig.update_layout(
            polar=dict(
                bgcolor="rgba(21,32,50,0.5)",
                radialaxis=dict(visible=True, range=[0, 10],
                                gridcolor=C["border"], tickfont=dict(size=9)),
                angularaxis=dict(gridcolor=C["border"],
                                  tickfont=dict(color=C["subtext"], size=10)),
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            height=300, margin=dict(l=20, r=20, t=30, b=20),
            showlegend=False,
            title=dict(text="Prioridad de Riesgos",
                       font=dict(family="Fraunces, serif", color=C["text"], size=13)),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown(f"""
        <div style="background:{C['card']};border:1px solid {C['border']};
             border-radius:10px;padding:16px;margin-top:8px">
            <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;letter-spacing:0.1em;margin-bottom:10px">
                RECOMENDACIÓN PRELIMINAR</div>
            <div style="color:{C['subtext']};font-size:0.84rem;line-height:1.65">
            <strong style="color:{C['amber']}">① Resina:</strong> explorar swap pay-fixed OTC
            para urea (hedge 6–12m) + cláusula de precio en contratos de compra.<br><br>
            <strong style="color:{C['emerald']}">② FX:</strong> forward escalonado sobre el
            {p['hedge_ratio']*100:.0f}% de la exposición neta para horizontes 1–6m.
            Zero-cost collar para 6–12m.<br><br>
            <strong style="color:{C['subtext']}">③ Governance:</strong> política de coberturas
            aprobada por CFO, con límites de hedge ratio y revisión trimestral.
            </div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3 — FX EXPOSURE MAP
# ─────────────────────────────────────────────────────────────────────────────
def s3_fx_exposure(p, c):
    sec_header("03", "FX Exposure Map",
               "Flujos por moneda · Impacto en EBITDA · Sensibilidad hedge × FX")

    exp = c["exp"]
    S   = p["spot"]

    # ── Row 1: Sankey + Currency Bars ────────────────────────────────────────
    col_a, col_b = st.columns([5, 4])
    with col_a:
        rev_usd_mxn = p["rev_mxn"] * p["pct_rev_usd"]
        rev_mxn_mxn = p["rev_mxn"] * (1 - p["pct_rev_usd"])
        cost_usd_mxn = p["cost_mxn"] * p["pct_cost_usd"]
        cost_mxn_mxn = p["cost_mxn"] * (1 - p["pct_cost_usd"])
        debt_mxn    = p["debt_usd"] * S
        ebitda_mxn  = max(p["rev_mxn"] - p["cost_mxn"] - debt_mxn, 0.0)

        # Scale to MXN millions
        scale = 1e6
        node_labels = ["Ingresos USD", "Ingresos MXN",
                       "Ingresos Totales",
                       "Costos USD\n(Resina+Capex)", "Costos MXN\n(Nómina+Energía)",
                       "Servicio\nDeuda", "EBITDA"]
        link_src = [0, 1, 2, 2, 2, 2]
        link_tgt = [2, 2, 3, 4, 5, 6]
        link_val = [max(rev_usd_mxn/scale, 0.01),
                    max(rev_mxn_mxn/scale, 0.01),
                    max(cost_usd_mxn/scale, 0.01),
                    max(cost_mxn_mxn/scale, 0.01),
                    max(debt_mxn/scale, 0.01),
                    max(ebitda_mxn/scale, 0.01)]
        link_colors = ["rgba(0,200,150,0.35)", "rgba(0,200,150,0.20)",
                       "rgba(245,158,11,0.35)", "rgba(245,158,11,0.20)",
                       "rgba(239,68,68,0.35)", "rgba(0,200,150,0.45)"]
        node_colors = [C["emerald"], "rgba(0,200,150,0.5)",
                       "rgba(30,80,140,0.8)",
                       C["amber"], "rgba(245,158,11,0.5)",
                       C["red"], C["emerald"]]
        fig_sk = go.Figure(go.Sankey(
            node=dict(label=node_labels, color=node_colors,
                      pad=18, thickness=22,
                      line=dict(color=C["border"], width=0.5)),
            link=dict(source=link_src, target=link_tgt,
                      value=link_val, color=link_colors),
        ))
        dark_layout(fig_sk, "Flujos por Moneda (MXN M/mes)", height=340, legend=False)
        st.plotly_chart(fig_sk, use_container_width=True)

    with col_b:
        cats = ["Ingresos", "Costos"]
        usd_vals = [rev_usd_mxn / 1e6, cost_usd_mxn / 1e6]
        mxn_vals = [rev_mxn_mxn / 1e6, cost_mxn_mxn / 1e6]
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            name="USD (convertido)", x=cats, y=usd_vals,
            marker_color=C["emerald"], opacity=0.85,
        ))
        fig_bar.add_trace(go.Bar(
            name="MXN", x=cats, y=mxn_vals,
            marker_color=C["gold"], opacity=0.85,
        ))
        fig_bar.update_layout(barmode="stack")
        dark_layout(fig_bar, "Ingresos y Costos por Moneda (MXN M/mes)", height=340)
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Row 2: Waterfall + Heatmap ────────────────────────────────────────────
    col_c, col_d = st.columns(2)
    with col_c:
        # EBITDA waterfall in USD M
        rev_usd   = exp["revenue_usd"] * 12 / 1e6
        cost_usd  = exp["cost_usd"]    * 12 / 1e6
        debt_usd  = exp["debt_usd"]    * 12 / 1e6
        ebitda_ud = (exp["revenue_usd"] - exp["cost_usd"] - exp["debt_usd"]) * 12 / 1e6
        wf_x  = ["Ingresos USD", "Costos USD", "Servicio Deuda", "EBITDA Neto USD"]
        wf_y  = [rev_usd, -cost_usd, -debt_usd, ebitda_ud]
        wf_meas = ["absolute", "relative", "relative", "total"]
        wf_col = [C["emerald"], C["red"], C["red"], C["gold"]]
        fig_wf = go.Figure(go.Waterfall(
            x=wf_x, y=wf_y, measure=wf_meas,
            connector=dict(line=dict(color=C["border"], width=1.5)),
            increasing=dict(marker_color=C["emerald"]),
            decreasing=dict(marker_color=C["red"]),
            totals=dict(marker_color=C["gold"]),
            texttemplate="%{y:.1f}M", textposition="outside",
            textfont=dict(color=C["text"], size=11),
        ))
        dark_layout(fig_wf, "Waterfall EBITDA USD Anual (M)", height=340, legend=False)
        st.plotly_chart(fig_wf, use_container_width=True)

    with col_d:
        # Heatmap: FX scenarios × hedge ratios → P&L
        hr_list = [0.0, 0.25, 0.50, 0.75, 1.0]
        scen_labels = list(A.FX_SCENARIO_MOVES.keys())
        scen_rates  = [p["spot"] * (1 + m) for m in A.FX_SCENARIO_MOVES.values()]
        net_m = exp["net_usd"] * p["horizon_months"]
        z = []
        for hr in hr_list:
            row = []
            for S_T in scen_rates:
                sign = 1 if net_m >= 0 else -1
                h_n  = abs(net_m) * hr
                uh_n = abs(net_m) * (1 - hr)
                pnl  = sign * h_n * (c["F"] - p["spot"]) + sign * uh_n * (S_T - p["spot"])
                row.append(round(pnl / 1e6, 1))
            z.append(row)
        fig_hm = go.Figure(go.Heatmap(
            z=z,
            x=scen_labels, y=[f"{int(h*100)}% Hedge" for h in hr_list],
            colorscale=[[0, C["red"]], [0.5, "#1A2744"], [1, C["emerald"]]],
            text=[[f"{v:+.1f}M" for v in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(size=10, color="white"),
            hovertemplate="FX: %{x}<br>Hedge: %{y}<br>P&L: %{text}<extra></extra>",
            showscale=True,
            colorbar=dict(tickfont=dict(color=C["subtext"]), title="P&L USD M"),
        ))
        dark_layout(fig_hm, f"Heatmap P&L (USD M, horizonte {p['horizon_months']}m)",
                    height=340, legend=False)
        st.plotly_chart(fig_hm, use_container_width=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4 — INPUT-COST RISK (RESINA)
# ─────────────────────────────────────────────────────────────────────────────
def s4_resin(p, c):
    sec_header("04", "Input-Cost Risk — Canasta de Resina",
               "El diferenciador del análisis · Urea · Fenol · Metanol")

    st.markdown(f"""
    <div class="warn-note">
        <div class="warn-body">
        <strong>Prioridad #1 del cliente.</strong> La resina representa el 30–40% del costo variable.
        Estos insumos no tienen futuros listados líquidos en México — la cobertura viable es vía
        <strong>swaps OTC pay-fixed</strong> con banco, o <strong>proxy hedge</strong> con futuros
        de gas natural (NYMEX HH) para la urea (correlación ~0.65 histórica).
        </div>
    </div>""", unsafe_allow_html=True)

    resin = c["resin"]
    items = resin["items"]

    # ── KPIs Row ───────────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    total_usd = resin["total_monthly_usd"]
    total_mxn = resin["total_monthly_mxn"]
    urea_chg  = items["Urea"]["price_chg_pct"]
    with col1:
        st.markdown(kpi_html("Costo Mensual Resina (USD)",
                             f"${total_usd/1e6:.2f}M",
                             "Urea + Fenol + Metanol", C["amber"], C["amber"]),
                    unsafe_allow_html=True)
    with col2:
        st.markdown(kpi_html("Costo Mensual Resina (MXN)",
                             fmt_mxn(total_mxn),
                             f"Al spot {p['spot']:.2f}", C["amber"], C["amber"]),
                    unsafe_allow_html=True)
    with col3:
        st.markdown(kpi_html("Incremento Precio Urea",
                             f"{urea_chg:+.0f}%",
                             "vs. base hace 12 meses", C["red"], C["red"]),
                    unsafe_allow_html=True)
    with col4:
        impact_ebitda = total_usd * 12 / p["ebitda_annual"] * 100
        st.markdown(kpi_html("Resina / EBITDA Anual",
                             f"{impact_ebitda:.0f}%",
                             "Proporción crítica", C["red"], C["red"]),
                    unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col_a, col_b = st.columns([3, 4])
    with col_a:
        # Pie of cost mix
        names  = list(items.keys())
        values = [items[n]["monthly_usd"] for n in names]
        fig_pie = go.Figure(go.Pie(
            labels=names, values=values,
            hole=0.55,
            marker=dict(colors=[C["amber"], C["gold"], C["emerald"]],
                        line=dict(color=C["bg"], width=2)),
            textinfo="label+percent",
            textfont=dict(color=C["text"], size=12),
        ))
        fig_pie.add_annotation(
            text=f"<b>${total_usd/1e6:.1f}M</b><br><span style='font-size:10px'>USD/mes</span>",
            showarrow=False, font=dict(size=14, color=C["text"]),
            x=0.5, y=0.5,
        )
        dark_layout(fig_pie, "Mix de Gasto Resina (USD/mes)", height=320, legend=False)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_b:
        # Basket detail table
        rows = []
        for n, d in items.items():
            rows.append({
                "Insumo": n,
                "Vol (ton/mes)": f"{d['volume_ton_month']:,.0f}",
                "Precio Actual (USD/ton)": f"${d['price_usd_ton']:,.0f}",
                "Costo Mensual (USD)": f"${d['monthly_usd']/1e6:.2f}M",
                "Var vs Base": f"{d['price_chg_pct']:+.1f}%",
                "Impacto vs Base (USD)": f"${d['vs_base_usd']/1e3:+.0f}K/mes",
            })
        df = pd.DataFrame(rows)
        st.markdown("<br>", unsafe_allow_html=True)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Swap P&L illustration
        st.markdown(f"""
        <div style="margin-top:16px;background:{C['card']};border:1px solid {C['border']};
             border-radius:10px;padding:16px">
            <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;letter-spacing:0.1em;margin-bottom:10px">
                ILUSTRACIÓN: SWAP PAY-FIXED (UREA)</div>
            <div style="color:{C['subtext']};font-size:0.84rem;line-height:1.65">
            Arauco paga precio fijo de <strong style="color:{C['text']}">USD 875/ton</strong>
            al banco. Si mercado sube → banco paga la diferencia.
            Si mercado baja → Arauco paga diferencia al banco.<br><br>
            P&L swap (3,000 t/mes) si precio sube a <strong style="color:{C['emerald']}">
            USD 950/ton</strong>: <strong style="color:{C['emerald']}">
            +${resin_swap_pnl(3000, 875, 950)/1e3:.0f}K/mes</strong><br>
            P&L swap si precio baja a <strong style="color:{C['red']}">USD 800/ton</strong>:
            <strong style="color:{C['red']}">
            ${resin_swap_pnl(3000, 875, 800)/1e3:.0f}K/mes</strong>
            </div>
        </div>""", unsafe_allow_html=True)

    # ── Price Shock Sliders ────────────────────────────────────────────────────
    st.markdown(f"<div style='color:{C['text']};font-weight:600;margin-top:16px'>Simulador de Shock de Precio</div>",
                unsafe_allow_html=True)
    sh_cols = st.columns(3)
    shocks = {}
    for i, name in enumerate(["Urea", "Fenol", "Metanol"]):
        with sh_cols[i]:
            shocks[name] = st.slider(f"Shock {name} (%)", -50, 100, 0, 5,
                                      key=f"shock_{name}") / 100

    impact = resin_shock_impact(p["basket"], shocks, p["spot"])
    delta  = impact["delta_usd"]
    sign_color = C["emerald"] if delta <= 0 else C["red"]
    st.markdown(f"""
    <div style="background:{C['card']};border:1px solid {sign_color};border-radius:10px;
         padding:14px 18px;margin-top:8px;display:flex;gap:32px;flex-wrap:wrap">
        <div><span style="color:{C['subtext']};font-size:0.8rem">Costo base</span><br>
             <span style="font-family:'IBM Plex Mono',monospace;color:{C['text']}">
             ${impact['base_usd']/1e6:.2f}M USD/mes</span></div>
        <div><span style="color:{C['subtext']};font-size:0.8rem">Costo con shock</span><br>
             <span style="font-family:'IBM Plex Mono',monospace;color:{C['text']}">
             ${impact['shocked_usd']/1e6:.2f}M USD/mes</span></div>
        <div><span style="color:{C['subtext']};font-size:0.8rem">Impacto mensual</span><br>
             <span style="font-family:'IBM Plex Mono',monospace;color:{sign_color}">
             {'+' if delta>=0 else ''}{delta/1e3:.0f}K USD/mes</span></div>
        <div><span style="color:{C['subtext']};font-size:0.8rem">Impacto anual vs EBITDA</span><br>
             <span style="font-family:'IBM Plex Mono',monospace;color:{sign_color}">
             {delta*12/p['ebitda_annual']*100:+.1f}% EBITDA</span></div>
    </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5 — SCENARIO SIMULATOR
# ─────────────────────────────────────────────────────────────────────────────
def s5_scenarios(p, c):
    sec_header("05", "Scenario Simulator",
               "P&L con y sin cobertura para escenarios de FX")

    scen = c["scen"]
    df = pd.DataFrame([{
        "Escenario":         s["scenario"],
        "USD/MXN":           f"{s['fx_rate']:.2f}",
        "P&L sin cobertura": f"{s['pnl_unhedged']/1e6:+.2f}M",
        "P&L con cobertura": f"{s['pnl_hedged']/1e6:+.2f}M",
        "Beneficio hedge":   f"{s['benefit']/1e6:+.2f}M",
    } for s in scen])

    col1, col2 = st.columns([3, 4])
    with col1:
        st.dataframe(df, use_container_width=True, hide_index=True)
    with col2:
        labs   = [s["scenario"] for s in scen]
        uh_v   = [s["pnl_unhedged"] / 1e6 for s in scen]
        h_v    = [s["pnl_hedged"]   / 1e6 for s in scen]
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Sin cobertura", x=labs, y=uh_v,
                             marker_color=[C["red"] if v < 0 else C["emerald"] for v in uh_v],
                             opacity=0.65))
        fig.add_trace(go.Bar(name="Con cobertura", x=labs, y=h_v,
                             marker_color=[C["emerald"] if v >= 0 else C["amber"] for v in h_v],
                             opacity=0.9))
        fig.add_hline(y=0, line_dash="dot", line_color=C["muted"])
        dark_layout(fig, f"P&L FX vs Budget (USD M, {p['horizon_months']}m)", height=340)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 6 — HEDGING INSTRUMENTS
# ─────────────────────────────────────────────────────────────────────────────
def s6_instruments(p, c):
    sec_header("06", "Instrumentos de Cobertura",
               "Payoffs en vivo · Tabla comparativa")

    S, rd, rf, sig, T = p["spot"], p["rate_mxn"], p["rate_usd"], p["vol"], c["T"]
    F   = c["F"]
    K   = c["K_atm"]
    cp  = c["c_prem"]
    pp  = c["p_prem"]
    K_flr = c["K_flr_oc"]
    K_cap = c["K_cap_oc"]
    is_rcvr = c["exp"]["is_receiver"]

    S_rng = np.linspace(S * 0.7, S * 1.3, 200)

    tab1, tab2, tab3, tab4 = st.tabs(["📌 Forward", "🔄 FX Swap", "📈 Opción", "🔒 Zero-Cost Collar"])

    with tab1:
        col_a, col_b = st.columns([5, 3])
        with col_a:
            fig = go.Figure()
            # Payoff del forward (for receiver: short forward = sell USD fwd)
            fwd_pnl = derivative_pnl_forward(S_rng, F, direction=-1 if is_rcvr else 1)
            fig.add_trace(go.Scatter(
                x=S_rng, y=fwd_pnl, name="Payoff Forward",
                line=dict(color=C["gold"], width=2.5)))
            fig.add_trace(go.Scatter(
                x=S_rng, y=S_rng - S, name="Sin cobertura",
                line=dict(color=C["subtext"], width=1.5, dash="dot")))
            fig.add_vline(x=F, line_dash="dash", line_color=C["gold"],
                          annotation_text=f"F={F:.3f}")
            fig.add_vline(x=S, line_dash="dot", line_color=C["muted"],
                          annotation_text=f"Spot={S:.3f}")
            fig.add_hline(y=0, line_color=C["border"])
            dark_layout(fig, "Forward: Payoff vs Spot al Vencimiento", height=320)
            st.plotly_chart(fig, use_container_width=True)
        with col_b:
            st.markdown(f"""
            <div style="background:{C['card']};border:1px solid {C['border']};
                 border-radius:10px;padding:18px;font-size:0.86rem">
            <div style="color:{C['gold']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;margin-bottom:12px">FORWARD PARAMS</div>
            <div style="color:{C['subtext']}">Spot</div>
            <div style="color:{C['text']};font-family:'IBM Plex Mono',monospace;
                 font-size:1.1rem;margin-bottom:8px">{S:.4f}</div>
            <div style="color:{C['subtext']}">Forward ({p['horizon_months']}m)</div>
            <div style="color:{C['gold']};font-family:'IBM Plex Mono',monospace;
                 font-size:1.1rem;margin-bottom:8px">{F:.4f}</div>
            <div style="color:{C['subtext']}">Puntos forward</div>
            <div style="color:{C['text']};font-family:'IBM Plex Mono',monospace;
                 font-size:1.1rem;margin-bottom:8px">{F-S:+.4f}</div>
            <div style="color:{C['subtext']};font-size:0.78rem;margin-top:12px;line-height:1.5">
            F = S · e^(({rd*100:.2f}% − {rf*100:.2f}%) × {T:.3f})<br>
            = {S:.4f} · e^({(rd-rf)*T:.5f})<br>
            = <strong style="color:{C['gold']}">{F:.4f}</strong>
            </div>
            </div>""", unsafe_allow_html=True)

    with tab2:
        st.markdown(f"""
        <div style="background:{C['card']};border:1px solid {C['border']};
             border-radius:12px;padding:20px;margin-bottom:16px">
        <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
             font-size:0.72rem;margin-bottom:12px">FX SWAP — ESTRUCTURA</div>
        <div style="color:{C['subtext']};font-size:0.88rem;line-height:1.7">
        Un <strong style="color:{C['text']}">FX Swap</strong> combina una transacción spot
        (compra/venta de USD al contado) con una transacción forward en sentido inverso.<br><br>
        Para Arauco como <strong>receptor neto de USD</strong>:
        <br>• <strong>Hoy:</strong> Vende USD al spot ({S:.4f}) y recibe MXN
        <br>• <strong>Al vencimiento ({p['horizon_months']}m):</strong> Recompra USD al forward ({F:.4f}) y devuelve MXN
        <br><br>
        El <strong style="color:{C['gold']}">diferencial = {(F-S):+.4f} MXN/USD</strong> refleja
        el diferencial de tasas de interés ({(rd-rf)*100:.2f}% anual).
        El swap no es especulación — es el mecanismo para <em>convertir exposición flotante en
        flujo fijo</em>.
        </div>
        </div>""", unsafe_allow_html=True)

        # Show cost of carry profile
        tenors = [1, 3, 6, 9, 12]
        fwds   = [forward_rate(S, rd, rf, t/12) for t in tenors]
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=tenors, y=fwds, mode="lines+markers",
            line=dict(color=C["gold"], width=2.5),
            marker=dict(size=8, color=C["gold"]),
            name="Forward Rate",
        ))
        fig2.add_hline(y=S, line_dash="dot", line_color=C["muted"],
                       annotation_text=f"Spot {S:.4f}")
        dark_layout(fig2, "Curva de Forwards (Paridad de Tasas)", height=280)
        st.plotly_chart(fig2, use_container_width=True)

    with tab3:
        col_a, col_b = st.columns([5, 3])
        with col_a:
            # For receiver: buy put (floor protection)
            put_eff  = effective_rate_put_buyer(S_rng, K, pp)
            call_eff = effective_rate_call_buyer(S_rng, K, cp)
            fig3 = go.Figure()
            fig3.add_trace(go.Scatter(
                x=S_rng, y=S_rng, name="Sin cobertura",
                line=dict(color=C["subtext"], width=1.5, dash="dot")))
            if is_rcvr:
                fig3.add_trace(go.Scatter(
                    x=S_rng, y=put_eff, name=f"Compra Put @ {K:.3f}",
                    line=dict(color=C["emerald"], width=2.5)))
            else:
                fig3.add_trace(go.Scatter(
                    x=S_rng, y=call_eff, name=f"Compra Call @ {K:.3f}",
                    line=dict(color=C["emerald"], width=2.5)))
            fig3.add_vline(x=K, line_dash="dash", line_color=C["emerald"],
                           annotation_text=f"K={K:.3f}")
            fig3.add_vline(x=S, line_dash="dot", line_color=C["muted"])
            dark_layout(fig3, "Opción FX: Tasa Efectiva vs Spot al Vencimiento", height=320)
            st.plotly_chart(fig3, use_container_width=True)
        with col_b:
            opt_type = "Put (USD)" if is_rcvr else "Call (USD)"
            prem     = pp if is_rcvr else cp
            delta    = c["p_delta"] if is_rcvr else c["c_delta"]
            st.markdown(f"""
            <div style="background:{C['card']};border:1px solid {C['border']};
                 border-radius:10px;padding:18px;font-size:0.86rem">
            <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;margin-bottom:12px">GK OPTION — {opt_type.upper()}</div>
            <table style="width:100%;color:{C['subtext']}">
            <tr><td>Strike (ATM-Fwd)</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{K:.4f}</td></tr>
            <tr><td>Prima</td><td style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace">{prem:.4f} MXN/USD</td></tr>
            <tr><td>Prima (%spot)</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{prem/S*100:.2f}%</td></tr>
            <tr><td>Delta</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{delta:+.4f}</td></tr>
            <tr><td>Vol implícita</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{p['vol']*100:.1f}%</td></tr>
            <tr><td>Tenor</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{p['horizon_months']}m</td></tr>
            </table>
            <div style="color:{C['subtext']};font-size:0.77rem;margin-top:12px;line-height:1.5">
            Fórmula: Garman-Kohlhagen (1983)<br>
            d₁ = [ln(S/K)+(r_d−r_f+σ²/2)T] / σ√T<br>
            d₂ = d₁ − σ√T
            </div>
            </div>""", unsafe_allow_html=True)

    with tab4:
        col_a, col_b = st.columns([5, 3])
        with col_a:
            collar_eff = effective_rate_receiver_collar(S_rng, K_flr, K_cap)
            fig4 = go.Figure()
            fig4.add_trace(go.Scatter(
                x=S_rng, y=S_rng, name="Sin cobertura",
                line=dict(color=C["subtext"], width=1.5, dash="dot")))
            fig4.add_trace(go.Scatter(
                x=S_rng, y=collar_eff, name="Zero-Cost Collar",
                line=dict(color=C["emerald"], width=2.5)))
            fig4.add_trace(go.Scatter(
                x=S_rng, y=effective_rate_forward(S_rng, F), name="Forward (ref.)",
                line=dict(color=C["gold"], width=1.5, dash="dash")))
            fig4.add_vline(x=K_flr, line_dash="dash", line_color=C["red"],
                           annotation_text=f"Floor={K_flr:.3f}")
            fig4.add_vline(x=K_cap, line_dash="dash", line_color=C["amber"],
                           annotation_text=f"Cap={K_cap:.3f}")
            fig4.add_vline(x=S, line_dash="dot", line_color=C["muted"])
            dark_layout(fig4, "Zero-Cost Collar: Tasa Efectiva (Receptor)", height=320)
            st.plotly_chart(fig4, use_container_width=True)
        with col_b:
            st.markdown(f"""
            <div style="background:{C['card']};border:1px solid {C['border']};
                 border-radius:10px;padding:18px;font-size:0.86rem">
            <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;margin-bottom:12px">ZERO-COST COLLAR — RECEPTOR</div>
            <table style="width:100%;color:{C['subtext']}">
            <tr><td>Compra Put @ Floor</td><td style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace">{K_flr:.4f}</td></tr>
            <tr><td>Vende Call @ Cap</td><td style="color:{C['amber']};font-family:'IBM Plex Mono',monospace">{K_cap:.4f}</td></tr>
            <tr><td>Prima neta</td><td style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace">≈ 0.0000</td></tr>
            <tr><td>Corredor (MXN)</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{K_flr:.3f} – {K_cap:.3f}</td></tr>
            <tr><td>Ancho corredor</td><td style="color:{C['text']};font-family:'IBM Plex Mono',monospace">{K_cap-K_flr:.4f}</td></tr>
            </table>
            <div style="color:{C['subtext']};font-size:0.77rem;margin-top:12px;line-height:1.5">
            Costo = 0 (net premium ≈ 0 por construcción).<br>
            Arauco sabe que recibirá entre {K_flr:.2f} y {K_cap:.2f} MXN/USD,
            independientemente del mercado.
            </div>
            </div>""", unsafe_allow_html=True)

    # ── Comparison Table ───────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f"<div style='color:{C['text']};font-weight:600;margin-bottom:10px'>Tabla Comparativa de Instrumentos</div>",
                unsafe_allow_html=True)
    table_html = f"""
    <table class="cmp-table">
    <tr>
        <th>Instrumento</th><th>Protección</th><th>Costo Inicial</th>
        <th>Flexibilidad</th><th>Complejidad</th><th>Mejor Uso</th><th>Recomendación</th>
    </tr>
    <tr>
        <td><strong style="color:{C['gold']}">Forward</strong></td>
        <td>100% del notional</td><td>Ninguno (OTC)</td>
        <td>Baja (obligación)</td><td>Baja</td>
        <td>Flujos contractuales ciertos (0–6m)</td>
        <td><span class="tag-rec">✓ Primaria</span></td>
    </tr>
    <tr>
        <td><strong style="color:{C['gold']}">FX Swap</strong></td>
        <td>100% del notional</td><td>Diferencial de tasas</td>
        <td>Media</td><td>Media</td>
        <td>Gestión de liquidez + cobertura simultánea</td>
        <td><span class="tag-rec">✓ Liquidez</span></td>
    </tr>
    <tr>
        <td><strong style="color:{C['emerald']}">Opción (Put)</strong></td>
        <td>Protección asimétrica (floor)</td>
        <td>Prima {pp:.4f} ({pp/S*100:.2f}%)</td>
        <td>Alta (derecho, no oblig.)</td><td>Alta</td>
        <td>Flujos inciertos; cuando FX es impredecible</td>
        <td>Flujos inciertos</td>
    </tr>
    <tr>
        <td><strong style="color:{C['emerald']}">Zero-Cost Collar</strong></td>
        <td>Floor {K_flr:.3f} / Cap {K_cap:.3f}</td>
        <td>≈ 0 (primas se cancelan)</td>
        <td>Media</td><td>Media</td>
        <td>Cuando el presupuesto no permite pagar prima</td>
        <td>6–12 meses</td>
    </tr>
    </table>"""
    st.markdown(table_html, unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 7 — RISK METRICS (Monte Carlo)
# ─────────────────────────────────────────────────────────────────────────────
def s7_risk_metrics(p, c):
    sec_header("07", "Risk Metrics — Monte Carlo",
               f"GBM risk-neutral · {p['n_sims']:,} simulaciones · horizonte {p['horizon_months']}m")

    rm = c["rm"]
    br = c["br"]

    col1, col2 = st.columns([5, 3])
    with col1:
        pnl_u = rm["pnl_unhedged"]
        pnl_h = rm["pnl_hedged"]
        fig = go.Figure()
        fig.add_trace(go.Histogram(
            x=pnl_u / 1e6, nbinsx=80,
            name="Sin cobertura",
            marker_color="rgba(239,68,68,0.45)",
            opacity=0.7,
        ))
        fig.add_trace(go.Histogram(
            x=pnl_h / 1e6, nbinsx=80,
            name="Con cobertura",
            marker_color="rgba(0,200,150,0.55)",
            opacity=0.7,
        ))
        fig.add_vline(x=-rm["var_unhedged"] / 1e6, line_dash="dash", line_color=C["red"],
                      annotation_text=f"VaR 95% ={rm['var_unhedged']/1e6:+.1f}M",
                      annotation_font_color=C["red"])
        fig.add_vline(x=-rm["var_hedged"] / 1e6, line_dash="dash", line_color=C["emerald"],
                      annotation_text=f"VaR 95% hedged ={rm['var_hedged']/1e6:+.1f}M",
                      annotation_font_color=C["emerald"])
        fig.update_layout(barmode="overlay")
        dark_layout(fig, f"Distribución P&L FX (USD M, {p['horizon_months']}m)", height=380)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        rows = [
            ("VaR 95% — Sin hedge", f"{rm['var_unhedged']/1e6:.2f}M USD", C["red"]),
            ("VaR 95% — Con hedge", f"{rm['var_hedged']/1e6:.2f}M USD", C["emerald"]),
            ("CVaR 95% — Sin hedge", f"{rm['cvar_unhedged']/1e6:.2f}M USD", C["red"]),
            ("CVaR 95% — Con hedge", f"{rm['cvar_hedged']/1e6:.2f}M USD", C["emerald"]),
            ("CFaR — Sin hedge", f"{rm['cfar_unhedged']/1e6:.2f}M USD", C["amber"]),
            ("CFaR — Con hedge", f"{rm['cfar_hedged']/1e6:.2f}M USD", C["emerald"]),
            ("Reducción de Volatilidad", f"{rm['vol_reduction']*100:.1f}%", C["emerald"]),
            ("Budget/Break-even Rate", f"{br:.4f} USD/MXN", C["gold"]),
        ]
        table = "".join(
            f"""<tr><td style="color:{C['subtext']};padding:8px 10px;border-bottom:1px solid {C['border']}">{r[0]}</td>
            <td style="font-family:'IBM Plex Mono',monospace;color:{r[2]};padding:8px 10px;
            border-bottom:1px solid {C['border']}">{r[1]}</td></tr>"""
            for r in rows
        )
        st.markdown(f"""
        <div style="background:{C['card']};border:1px solid {C['border']};border-radius:10px;
             overflow:hidden;margin-top:8px">
            <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
                 font-size:0.7rem;letter-spacing:0.1em;padding:12px 14px;
                 border-bottom:1px solid {C['border']}">MÉTRICAS DE RIESGO</div>
            <table style="width:100%">{table}</table>
        </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 8 — RECOMMENDED HEDGING POLICY
# ─────────────────────────────────────────────────────────────────────────────
def s8_hedge_policy(p, c):
    sec_header("08", "Recommended Hedging Policy",
               "Programa escalonado · más cobertura en el corto plazo cierto")

    ladder = A.HEDGE_LADDER
    buckets  = [d["bucket"] for d in ladder]
    coverage = [d["coverage"] * 100 for d in ladder]
    instrs   = [d["instrument"] for d in ladder]

    col1, col2 = st.columns([4, 3])
    with col1:
        fig = go.Figure()
        colors = [C["emerald"] if cov >= 70 else C["gold"] if cov >= 50 else C["amber"]
                  for cov in coverage]
        fig.add_trace(go.Bar(
            x=buckets, y=coverage,
            marker_color=colors,
            text=[f"{c:.0f}% — {i}" for c, i in zip(coverage, instrs)],
            textposition="outside",
            textfont=dict(color=C["text"], size=11),
            width=0.5,
        ))
        fig.add_hline(y=p["hedge_ratio"] * 100, line_dash="dot", line_color=C["gold"],
                      annotation_text=f"Hedge ratio actual: {p['hedge_ratio']*100:.0f}%")
        fig.update_yaxes(range=[0, 110])
        dark_layout(fig, "Programa de Cobertura Escalonado (%)", height=340, legend=False)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown(f"""
        <div style="background:{C['card']};border:1px solid {C['border']};
             border-radius:12px;padding:20px">
        <div style="color:{C['emerald']};font-family:'IBM Plex Mono',monospace;
             font-size:0.7rem;letter-spacing:0.1em;margin-bottom:14px">
             PRINCIPIOS DE LA POLÍTICA</div>
        <div style="color:{C['subtext']};font-size:0.86rem;line-height:1.8">
        <strong style="color:{C['text']}">1. Proporcionalidad:</strong>
        Mayor cobertura donde el flujo es más cierto (contratos firmados).<br>
        <strong style="color:{C['text']}">2. Instrumento apropiado:</strong>
        Forwards para flujo contractual; collars / opciones para flujo contingente.<br>
        <strong style="color:{C['text']}">3. No especulación:</strong>
        El notional cubierto no debe superar el 100% de la exposición real.<br>
        <strong style="color:{C['text']}">4. Revisión trimestral:</strong>
        Ajustar ladder con nuevo forecast de ventas y precios de resina.<br>
        <strong style="color:{C['text']}">5. Gobierno corporativo:</strong>
        Política aprobada por CFO con límites de hedge ratio por plazo.
        </div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 9 — IMPLEMENTATION ROADMAP
# ─────────────────────────────────────────────────────────────────────────────
def s9_roadmap():
    sec_header("09", "Implementation Roadmap",
               "Acciones concretas a corto, mediano y largo plazo")

    phases = [
        {
            "horizon": "0 – 3 meses",
            "title": "Quick Wins",
            "color": C["emerald"],
            "items": [
                "Definir política de coberturas (CFO sign-off)",
                "Auditar contratos de resina: cláusulas de precio fijo",
                "Primer forward escalonado (flujos contractuales)",
                "Identificar banco contraparte para swaps OTC de urea",
                "Benchmark de precios ICIS vs. costo actual",
            ],
        },
        {
            "horizon": "3 – 12 meses",
            "title": "Programa Estructurado",
            "color": C["gold"],
            "items": [
                "Ejecutar collar FX para horizonte 6–12 meses",
                "Negociar swap pay-fixed para 3,000 ton/mes urea",
                "Evaluar proxy hedge gas natural (NYMEX HH) para urea",
                "Sistema de reporting mensual de mark-to-market",
                "Capacitar al equipo de finanzas en instrumentos derivados",
            ],
        },
        {
            "horizon": "12 meses +",
            "title": "Madurez y Optimización",
            "color": C["amber"],
            "items": [
                "Revisión anual de la política de coberturas",
                "Expandir programa a fenol y metanol si spreads lo justifican",
                "Explorar acceso a cámaras de compensación (CCP) para OTC",
                "Integrar cobertura con planificación financiera del grupo",
                "Dashboard de riesgo en tiempo real integrado al ERP",
            ],
        },
    ]

    html = '<div class="roadmap-wrap">'
    for ph in phases:
        items_html = "".join(f'<div class="rp-item">{i}</div>' for i in ph["items"])
        html += f"""
        <div class="roadmap-phase" style="border-top:3px solid {ph['color']}">
            <div class="rp-horizon">{ph['horizon']}</div>
            <div class="rp-title" style="color:{ph['color']}">{ph['title']}</div>
            {items_html}
        </div>"""
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)

    st.markdown('<hr class="sec-divider">', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 10 — FINAL RECOMMENDATION
# ─────────────────────────────────────────────────────────────────────────────
def s10_recommendation(p, c):
    sec_header("10", "Final Recommendation",
               "Resumen ejecutivo estilo banca de inversión")

    F    = c["F"]
    K_flr = c["K_flr_oc"]
    K_cap = c["K_cap_oc"]
    rm   = c["rm"]
    resin = c["resin"]

    st.markdown(f"""
    <div class="rec-wrap fi2">
        <div class="rec-head">
            Arauco México — Programa de Gestión de Riesgos 2026<br>
            <span style="font-size:0.85rem;color:{C['subtext']};font-family:'Archivo',sans-serif;font-weight:400">
            Equipo 1 · TEC GDL · International Financial Management</span>
        </div>

        <div class="rec-row">
            <div class="rec-num">01</div>
            <div class="rec-text">
                <span class="rec-bold">PRIORIDAD #1 — Riesgo de Resina (Input-Cost Risk).</span>
                El costo de la canasta urea/fenol/metanol es
                <strong style="color:{C['red']}">${resin['total_monthly_usd']/1e6:.2f}M USD/mes</strong>
                ({resin['total_monthly_usd']*12/p['ebitda_annual']*100:.0f}% del EBITDA anual).
                Recomendamos negociar un <strong>swap pay-fixed OTC para urea</strong>
                (3,000 t/mes, 6–12 meses) con banco de primer nivel,
                y explorar proxy hedge con futuros de gas natural (NYMEX HH).
            </div>
        </div>

        <div class="rec-row">
            <div class="rec-num">02</div>
            <div class="rec-text">
                <span class="rec-bold">FX — Forward Escalonado (0–6 meses).</span>
                Para la exposición neta cambiaria, ejecutar forwards sobre el
                <strong>{p['hedge_ratio']*100:.0f}%</strong> del flujo contractual,
                bloqueando el tipo a cambio a
                <strong style="color:{C['gold']}">{F:.4f} USD/MXN</strong>
                ({p['horizon_months']}m, paridad cubierta).
                El objetivo no es eliminar el riesgo FX, sino dar certidumbre al presupuesto.
            </div>
        </div>

        <div class="rec-row">
            <div class="rec-num">03</div>
            <div class="rec-text">
                <span class="rec-bold">FX — Zero-Cost Collar (6–12 meses).</span>
                Para el tramo incierto, un collar sin prima garantiza un corredor operativo de
                <strong style="color:{C['emerald']}">{K_flr:.3f}</strong> –
                <strong style="color:{C['amber']}">{K_cap:.3f}</strong> USD/MXN.
                Arauco retiene upside parcial si el peso se fortalece,
                y está protegido si se debilita.
            </div>
        </div>

        <div class="rec-row">
            <div class="rec-num">04</div>
            <div class="rec-text">
                <span class="rec-bold">Reducción de Riesgo Cuantificada.</span>
                El programa de cobertura FX reduce la volatilidad de P&L en
                <strong style="color:{C['emerald']}">{rm['vol_reduction']*100:.1f}%</strong>
                y lleva el VaR 95% de
                <strong style="color:{C['red']}">{rm['var_unhedged']/1e6:.1f}M</strong>
                a <strong style="color:{C['emerald']}">{rm['var_hedged']/1e6:.1f}M USD</strong>
                (horizonte {p['horizon_months']}m, Monte Carlo {p['n_sims']:,} sims).
            </div>
        </div>

        <div class="rec-row">
            <div class="rec-num">05</div>
            <div class="rec-text">
                <span class="rec-bold">Governance y Riesgo de Modelo.</span>
                Todos los instrumentos deben estar dentro de una
                <strong>política de coberturas documentada</strong> (CFO sign-off),
                con límites de hedge ratio, revisión trimestral y reporte de
                mark-to-market mensual. Los datos de esta plataforma son
                <span style="color:{C['amber']}">Assumption / Placeholder</span> —
                el equipo financiero de Arauco debe actualizar con datos reales
                de contratos, forecasts y cotizaciones bancarias.
            </div>
        </div>

        <div style="margin-top:20px;padding:14px 16px;background:rgba(0,200,150,0.06);
             border-radius:8px;color:{C['subtext']};font-size:0.83rem;line-height:1.6">
        <strong style="color:{C['emerald']}">Disclaimer:</strong>
        Este análisis es de carácter académico (TEC GDL, IFM 2026) y no constituye asesoría
        financiera regulada. Todos los datos son hipotéticos. Arauco debe consultar con un
        banco de inversión y su asesor legal antes de ejecutar cualquier instrumento derivado.
        </div>
    </div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    inject_css()
    p = render_sidebar()
    c = compute_all(p)

    s1_hero(p, c)
    s2_exec_summary(p, c)
    s3_fx_exposure(p, c)
    s4_resin(p, c)
    s5_scenarios(p, c)
    s6_instruments(p, c)
    s7_risk_metrics(p, c)
    s8_hedge_policy(p, c)
    s9_roadmap()
    s10_recommendation(p, c)

    st.markdown(
        f"""<div style="text-align:center;color:{C['muted']};font-size:0.72rem;
        font-family:'IBM Plex Mono',monospace;padding:24px 0">
        Arauco México · Financial Risk Advisory · TEC GDL IFM 2026 ·
        Assumption/Placeholder Data Only
        </div>""",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
