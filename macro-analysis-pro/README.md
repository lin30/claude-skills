# Macro Thesis Generator

A Skill designed to analyze US and China macroeconomic factors and their impact on the A-share market.

## Methodology (Best Minds)
- **Ray Dalio Framework**: Uses the M1-M2 scissors (internal engine) and US Treasury yields/USDCNY (external pump) to determine the macro regime.
- **Polymarket Sentiment**: Integrates prediction market data to detect "black swan" risks (e.g., Geopolitics, Fed surprises).

## Features
- **Data Sources**:
  - China: AkShare (Free, M1/M2/Credit)
  - US: Yahoo Finance (Free, Yields/FX)
  - Global: Polymarket (Free API, Sentiment)
- **Output**:
  - `macro_report.md`: Detailed analysis with `<criticism>` reflection.
  - `macro_decision.json`: Actionable investment constraints (position limit, narrative).

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the main script:
```bash
python main.py
```

Check the `src/` directory for the generated report and JSON decision.
