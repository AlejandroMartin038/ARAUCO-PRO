"""
assumptions.py · Arauco México — Financial Risk Advisory
=========================================================
⚠  ASSUMPTION / PLACEHOLDER DATA
   ALL numeric values below are estimates for modeling purposes.
   This is the ONLY file that needs to be edited when actual
   client figures are provided.  Replace and re-run app.py.
"""

# ── FX Market (Mayo 2026) ─────────────────────────────────────────────────────
SPOT_USDMXN = 17.30    # USD/MXN spot rate
VOL_USDMXN  = 0.12    # Annualized implied volatility (12%)
RATE_MXN    = 0.0850  # Banxico overnight rate (8.50% post-cut cycle)
RATE_USD    = 0.0450  # Fed Funds midpoint (4.50%)

# ── Arauco México — Monthly P&L Exposure ─────────────────────────────────────
# Mexico ≈ 10% of Group P&L. Plants: Chihuahua, Durango (MDF), Zitácuaro.
MONTHLY_REVENUE_MXN      = 850_000_000  # MXN ~850M/month (placeholder)
PCT_REVENUE_USD          = 0.60         # 60% of revenues invoiced in USD (natural hedge)
MONTHLY_COSTS_MXN        = 620_000_000  # MXN ~620M total costs/month
PCT_COSTS_USD            = 0.45         # ~45% of costs paid in USD (resin + capex imports)
MONTHLY_DEBT_SERVICE_USD = 1_500_000    # USD/month (principal + interest, group allocation)
EBITDA_ANNUAL_USD        = 85_000_000   # Annual EBITDA in USD equivalent

# ── Resin Basket — INPUT-COST RISK (Client's primary concern) ────────────────
# "La resina es 30-40% del costo variable. La urea pasó de 575 a 875 USD/ton."
# Compras aprox.: 3,000 ton/mes urea · 2,000 ton/mes fenol · 1,500 ton/mes metanol
# No existen futuros listados líquidos para estos insumos en México.
# Cobertura viable: swaps OTC con banco o proxy via gas natural (urea).
RESIN_BASKET = {
    "Urea": {
        "volume_ton_month":   3_000,
        "price_usd_ton":      875.0,   # current spot (↑ from 575)
        "price_base_usd_ton": 575.0,   # 12-month-ago base price
        "index": "ICIS Urea Granular (CFR Lat-Am)",
    },
    "Fenol": {
        "volume_ton_month":   2_000,
        "price_usd_ton":      1_150.0,
        "price_base_usd_ton": 950.0,
        "index": "ICIS Phenol (FOB Rotterdam)",
    },
    "Metanol": {
        "volume_ton_month":   1_500,
        "price_usd_ton":      450.0,
        "price_base_usd_ton": 380.0,
        "index": "ICIS Methanol (Rotterdam)",
    },
}
RESIN_PCT_VARIABLE_COST = 0.35  # resin basket ≈ 35% of variable costs

# ── Hedging Parameters ────────────────────────────────────────────────────────
HEDGE_RATIO         = 0.70   # 70% of net exposure — conservative starting point
HORIZONS_MONTHS     = [3, 6, 9, 12]
DEFAULT_HORIZON_IDX = 1      # index into HORIZONS_MONTHS (→ 6 months)
MC_SIMULATIONS      = 10_000

# ── FX Scenario Moves (relative to current spot) ─────────────────────────────
# Positive = MXN weakens (USD/MXN goes up); negative = MXN strengthens.
FX_SCENARIO_MOVES = {
    "Peso Fuerte (+10% MXN)": -0.10,
    "Base Case":               0.00,
    "Estrés (−8% MXN)":      +0.08,
    "Crisis (−20% MXN)":     +0.20,
}

# ── Recommended hedge programme (Section 8) ──────────────────────────────────
# Illustrative ladder — update with contracted cashflow schedule.
HEDGE_LADDER = [
    {"bucket": "0–3 meses",  "coverage": 0.80, "instrument": "Forward"},
    {"bucket": "3–6 meses",  "coverage": 0.70, "instrument": "Forward / Collar"},
    {"bucket": "6–9 meses",  "coverage": 0.50, "instrument": "Zero-Cost Collar"},
    {"bucket": "9–12 meses", "coverage": 0.30, "instrument": "Zero-Cost Collar"},
]
