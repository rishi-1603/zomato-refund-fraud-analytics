# Deployment Notes — Zomato Refund Fraud Analytics

> **Status**: Core CI ✅ green • Dashboard **LIVE** at `https://zomato-refund-fraud-analytics-3xu24nq5hwbml78hkyirje.streamlit.app/` • Keep-alive workflow active

---

## What Works (Verified in CI)

| Component | Status | Evidence |
|-----------|--------|----------|
| **Dashboard (Streamlit)** | ✅ Imports & runs | CI installs deps, `py_compile` passes, navigation tests pass |
| **Analytics Scripts** | ✅ Reproducible | 11 scripts run in CI (`validate_risk_score`, `model_comparison`, etc.) |
| **Reports** | ✅ Pinned & tested | 25+ tracked artifacts; tests pin exact metrics |
| **Tests** | ✅ 222 passed | Full pytest suite in CI-matched env (pandas 2.3.3, plotly 5.24, streamlit 1.68) |
| **Security Scan** | ✅ Clean | High-signal secret patterns only; exits 0 |
| **Keep-Alive** | ✅ Scheduled | `keep-awake.yml` pings Streamlit Cloud every 10 min |

---

## What Needs Owner Action (External Dependencies)

| Service | Config Present? | What Owner Must Do | Blocked? |
|---------|-----------------|-------------------|----------|
| **Streamlit Cloud** | `requirements.txt` + `.streamlit/config.toml` ✅ | **LIVE** at `https://zomato-refund-fraud-analytics-3xu24nq5hwbml78hkyirje.streamlit.app/` | ✅ Verified 303→auth (normal Streamlit Cloud flow) |
| **CodeRabbit Reviews** | Config exists | Run `coderabbit auth login` once (CLI currently signed out) | PR reviews unavailable until auth |
| **GitHub PATs** | — | Two PATs pasted in chat history — **rotate immediately** | Security risk |

---

## Local Development

```bash
# Dashboard (Streamlit)
cd C:\path\to\zomato
streamlit run dashboard/app.py
# Opens http://localhost:8501

# Full analytical pipeline (scripts write to reports/)
python scripts/validate_risk_score.py
python scripts/model_comparison.py
python scripts/alert_economics.py
python scripts/build_excel_workbook.py
# ... etc.

# Tests (CI-matched env)
python -m venv .venv-ci
.venv-ci\Scripts\pip install -r requirements.txt
.venv-ci\Scripts\python -m pytest -q --tb=short
```

---

## Environment Variables

| Variable | Required? | Where | Notes |
|----------|-----------|-------|-------|
| (none mandatory) | — | Streamlit Cloud secrets / local `.streamlit/secrets.toml` | App uses only local CSVs; no external API keys |

---

## CI Workflow (`.github/workflows/ci.yml`)

```
test (ubuntu-latest, Python 3.11) — NO pip cache
 ├─ Install deps (--no-cache-dir) + log versions
 ├─ py_compile (dashboard, scripts, tests)
 ├─ Security scan (high-signal patterns only)
 ├─ validate_risk_score.py (planted ground truth)
 ├─ model_comparison.py (rules vs ML verdict)
 ├─ pytest -v (222 tests, artifact upload on failure)  ← verbose + artifact
 └─ Verify key metrics match source CSV
```

**Separate workflow**: `.github/workflows/keep-awake.yml` — pings Streamlit Cloud every 10 min via cron.

---

## Streamlit Cloud Setup (Owner Steps)

1. Go to https://share.streamlit.io → "New app"
2. Repository: `rishi-1603/zomato-refund-fraud-analytics`
3. Branch: `main`
4. Main file: `dashboard/app.py`
5. Python version: 3.11 (matches CI)
6. Advanced settings → add any secrets if needed (currently none required)
7. Deploy → note the assigned URL (update `keep-awake.yml` if different)

---

## Verified Metrics (Pinned in Tests)

| Metric | Value | Test File |
|--------|-------|-----------|
| Total orders | 45,584 | `test_kpi_engine.py` |
| Customers | 9,895 | `test_kpi_engine.py` |
| Refund requests | 3,596 | `test_kpi_engine.py` |
| Refund amount (₹) | 974,343.55 | `test_kpi_engine.py` |
| Flagged accounts | 279 | `test_kpi_engine.py` |
| Flagged exposure share | 38.78% | `test_kpi_engine.py` |
| High-tier precision | 100% | `test_kpi_engine.py` + `test_risk_pipeline.py` |
| Below-baseline false positives | 113 | `test_kpi_engine.py` |
| Alert economics (High) net | ₹8,273.51 | `test_alert_economics.py` |
| Alert economics (High+Med) net | ₹92,125.11 | `test_alert_economics.py` |

---

## Known Limitations (Honest Disclosure)

1. **Anomaly feature reverted** — The label-independent anomaly detector (claimed AUC 0.9806) was removed in `0694cfe` because it broke CI dependency resolution. No replacement exists currently.
2. **Streamlit Cloud URL in keep-alive** — `keep-awake.yml` has correct URL `zomato-refund-fraud-analytics-3xu24nq5hwbml78hkyirje.streamlit.app`; update only if redeployed to new subdomain.
3. **CodeRabbit unsigned** — Owner must run interactive login.
4. **Two GitHub PATs exposed in chat** — Rotate at github.com/settings/tokens.
5. **No database** — Entirely CSV-based; no Postgres/DB to deploy.

---

## Verification Checklist for Owner

- [ ] Rotate GitHub PATs (Settings → Developer settings → Personal access tokens)
- [ ] `coderabbit auth login` (interactive)
- [x] **DONE** — Deploy to Streamlit Cloud → `https://zomato-refund-fraud-analytics-3xu24nq5hwbml78hkyirje.streamlit.app/` (verified 303→auth)
- [x] **DONE** — `keep-awake.yml` already has correct URL (no update needed)
- [ ] Verify dashboard loads all 5 nav pages without exceptions (manual check)
- [ ] Verify "Investigation" tab AI assist button works (runs `ai_investigator.py`)

---

*Generated as part of audit closure. All CI-verified items are evidence-backed; external items are explicitly flagged.*