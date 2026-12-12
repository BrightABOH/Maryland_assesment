# Maryland overtime — executive dashboard

Read-only Streamlit companion to the GMI Data Scientist assessment. Includes aggregate CSV snapshots from the validated prepared-overtime run. No raw employee records or live API calls are needed.

## Launch
Extract this ZIP, open Terminal or Anaconda Prompt in the `executive_dashboard` folder, activate your environment, then run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed in the terminal (normally http://localhost:8501). Press Ctrl+C to stop.

## Use your own results
The bundled `data/` directory is the default. Enter the path to your newly generated output directory (for example `../outputs_full_test`) in the sidebar, or set the `OVERTIME_DATA_DIR` environment variable before launch. The dashboard does not write to the source folder. Use outputs from `maryland_overtime_test_ready.py` and keep the CSV names unchanged.

## Navigation
- Executive overview: FY2025 indicators, spending concentration, trend and priority.
- Agency explorer: fiscal year filter, ranking metric, agency drilldown and recent growth.
- Staffing & DPSCS: consistent-cohort indices, funded FTE ratios, operational units.
- Interstate context: Maryland, Massachusetts, Connecticut and New York; period and scope caveats.
- Decision scenarios: adjustable hypothetical gross reductions and requested data.
- Data & methodology: automated validation results and source limitations.

FY2021–22 actuals are absent in the assessment extract; line charts preserve gaps. All dollars are nominal. Funded FTE is not actual headcount. Interstate comparison is contextual, not a population-normalized ranking. The scenarios are arithmetic, not forecasts or net savings. Connecticut and New York values are previously transcribed and not independently reverified. The bundled validation snapshot is from the prepared overtime-only extract, not the full budget run.

The dashboard was syntax-checked and its bundled CSV schemas and key calculations checked; Streamlit itself is not installed in the build environment, so browser execution must be tested locally.
