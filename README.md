# F1 Fantasy Simulator CLI

Data-driven team optimizer and race points predictor for F1 Fantasy.

## Setup

```bash
# Install dependencies
uv sync

# Add your credentials
cp .env.example .env
# Edit .env with your F1 Fantasy login
```

## Usage

```bash
# List current driver/constructor prices
f1f prices

# Predict points for the next race
f1f predict --races 5

# Find optimal team within budget (top 3 options)
f1f optimize --top 3 --budget 100

# Test authentication
f1f login

# View league standings
f1f league

# View your current team
f1f my-team
```

## Architecture

```
src/f1_fantasy/
├── cli.py              # Click CLI entrypoint
├── config.py           # Settings, env loading, constants
├── models.py           # Pydantic data models
├── scoring.py          # 2026 scoring rules (pure functions)
├── api/
│   ├── auth.py         # Two-step F1 auth flow
│   ├── fantasy.py      # F1 Fantasy API client
│   └── historical.py   # FastF1 wrapper for historical data
├── predictor/
│   ├── features.py     # Feature engineering (rolling avgs, streaks)
│   └── engine.py       # Weighted moving average predictions
├── optimizer/
│   └── solver.py       # OR-Tools ILP team optimizer
└── display/
    └── tables.py       # Rich terminal output
```

## Tests

```bash
uv run pytest tests/ -v
```

## Potential Enhancements

### Prediction Model
- [ ] **ML-based predictions** — Replace weighted moving average with gradient boosting (XGBoost/LightGBM) trained on multi-season historical data
- [ ] **Circuit-specific adjustments** — Weight predictions by track type (street circuit vs. high-speed) since driver performance varies significantly by circuit characteristics
- [ ] **Weather integration** — Factor in weather forecasts; wet-weather specialists (e.g., historically strong rain performers) should get adjusted predictions
- [ ] **Practice session signals** — Ingest FP1/FP2/FP3 pace data from FastF1 to refine race-weekend predictions before qualifying
- [ ] **Teammate head-to-head model** — Track and predict intra-team battles for the qualifying beat-teammate scoring component
- [ ] **Overtake probability model** — Use historical overtake data per circuit to better predict position-gained and overtake points

### Optimizer
- [ ] **Multi-race planning** — Optimize across multiple upcoming races instead of greedy single-race optimization, accounting for price changes and transfer penalties
- [ ] **Chip strategy** — Model the 6 available chips (Wildcard, Limitless, etc.) and recommend optimal timing
- [ ] **Transfer planning** — Suggest which drivers to swap in/out each week, minimizing the -10pt transfer penalty while maximizing point gain
- [ ] **Differential picks** — Factor in ownership percentages to find low-ownership high-upside picks for league climbing
- [ ] **Monte Carlo simulation** — Run thousands of race simulations to produce confidence intervals on team scores, not just point estimates

### Data & API
- [ ] **Price change predictor** — Implement the PPM-based price change algorithm (3-race avg, A/B tier step changes) to forecast which assets will rise/fall
- [ ] **Live scoring websocket** — Connect to the F1 Fantasy live stats endpoint during race weekends for real-time point tracking
- [ ] **Historical season backtest** — Run the optimizer against completed seasons to validate strategy effectiveness
- [ ] **Scrape f1fantasytools.com** — Pull community consensus predictions and ownership data for comparison

### UX
- [ ] **Interactive TUI** — Build a full terminal UI with `textual` for browsing data, comparing teams, and making picks
- [ ] **Discord/Telegram bot** — Push race-day predictions and optimal team alerts to a chat channel
- [ ] **Dashboard web app** — Simple Flask/FastAPI frontend with charts for prediction confidence and team comparison
- [ ] **Config file support** — Allow saving preferred settings (budget, excluded drivers, favorite team) in a YAML config
- [ ] **Caching layer** — Cache API responses locally with TTL to avoid redundant calls and speed up repeated runs
