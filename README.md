# Arauco México — Financial Risk Advisory Platform

> **Equipo 1 · International Financial Management · TEC GDL 2026**
> Plataforma interactiva de coberturas cambiarias y de costo de insumos (resina).

---

## Arquitectura

| Archivo | Rol |
|---------|-----|
| `assumptions.py` | **Único archivo de datos** — todos los valores placeholder. Edítalo con cifras reales antes de la presentación. |
| `engine.py` | Lógica financiera pura (sin UI): forwards GK (1983), Monte Carlo GBM, VaR/CVaR, módulo de resina. |
| `app.py` | UI Streamlit: CSS editorial, sidebar interactivo, 10 secciones del dashboard. |

## Cómo correr localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy en Streamlit Cloud

1. Ve a [share.streamlit.io](https://share.streamlit.io) → **New app**
2. **Repository:** `ALUMORA/ARAUCO`
3. **Branch:** `main`
4. **Main file path:** `app.py`
5. Click **Deploy**

## Secciones del dashboard

| # | Sección |
|---|---------|
| 01 | Hero + 6 KPI cards (exposición neta, sensibilidad EBITDA, forward rate) |
| 02 | Executive Summary + Mentor's note (foco real del cliente: resina) |
| 03 | FX Exposure Map (Sankey, barras, waterfall, heatmap FX×hedge) |
| 04 | **Input-Cost Risk — Canasta de Resina** *(diferenciador)* |
| 05 | Scenario Simulator (P&L hedged vs unhedged) |
| 06 | Hedging Instruments (Forward / Swap / Opción / Collar + payoffs en vivo) |
| 07 | Risk Metrics — Monte Carlo (VaR 95%, CVaR, CFaR, reducción de volatilidad) |
| 08 | Recommended Hedging Policy (programa escalonado) |
| 09 | Implementation Roadmap (0–3m / 3–12m / 12m+) |
| 10 | Final Recommendation (estilo banca de inversión) |

## ⚠ Disclaimer

Todos los datos numéricos son **Assumption / Placeholder Data**. Este análisis es de carácter académico (TEC GDL IFM 2026) y no constituye asesoría financiera regulada.
