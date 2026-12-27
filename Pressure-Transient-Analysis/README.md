# Pressure Transient Analysis

An interactive web-based Pressure Transient Analysis (PTA) tool built with Streamlit to automate well-test data processing and visualization.

- Built an interactive Web-based PTA tool with Streamlit to automate well test data processing and visualization.
- Implemented straight-line and Horner plot methods to estimate permeability, skin factor, and wellbore storage.
- Developed log-log derivative plots for improved flow regime identification and reservoir diagnostics.
- Integrated modular Python workflows (NumPy, Pandas, Matplotlib) for scalable reservoir engineering analysis.

**Author:** Samhitha ([github.com/pranavasamhitha](https://github.com/pranavasamhitha))

## What it does

Upload a shut-in pressure buildup test (time vs. pressure) as an Excel file and the app:

1. Fits a **Horner plot** (Pws vs. log[(tp+Δt)/Δt]) and an **MDH straight-line plot** (Pws vs. log Δt) over a selectable middle/late-time fit window.
2. Computes a **log-log diagnostic plot** of Δp and a smoothed Bourdet derivative (using Agarwal equivalent time) vs. Δt, for flow-regime identification.
3. Estimates **permeability (k)**, **skin factor (s)**, the extra pressure drop due to skin, an approximate **wellbore storage coefficient (C)**, the extrapolated initial pressure **p\*** and **p1hr**.
4. Lets you download the processed data and summary results as an Excel file.

## Input file format

Any `.xlsx` / `.xls` file with two numeric columns is accepted — the app tries to auto-detect the time and pressure columns by header name (e.g. "Time (hr)", "Pressure (psi)") and lets you override the mapping if it guesses wrong.

## Sample data

- **Published test:** Bourdet, D. et al., "A New Set of Type Curves Simplifies Well Test Analysis", *World Oil*, May 1983, Example 1. The digital data comes from [captas](https://github.com/capico/captas) (GPL-3.0) and was converted to shut-in hours and psi. The file is `sample_data/bourdet_1983_buildup.xlsx`.
- **Synthetic check:** generated data with known answers, used to check the calculations.

Choosing either one fills in its matching inputs.

## Checks

| Test | Quantity | This app | Reference |
|---|---|---|---|
| Synthetic | Permeability | 43.7 md | 45 md (true value) |
| Synthetic | Skin | 5.2 | 5.6 (true value) |
| Published | Permeability | 10.7 md | 11.7 md (captas) |
| Published | Skin | 7.4 | 8.8 (captas) |

captas fits a full reservoir model to the whole curve. This app fits a straight line to the late points, so small differences are expected.

## Limits

- The user must choose a fit window that covers only the straight-line part.
- Wellbore storage is shown only when the early log-log slope is between 0.8 and 1.2.
- It assumes one constant flow rate before shut-in, oil flow and a vertical well.

## Running locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

A standalone synthetic test file (for offline testing outside the app) can also be regenerated with:

```bash
python make_sample.py
```

## Deploying

1. Push this folder to a GitHub repository under your own account (e.g. `github.com/pranavasamhitha/pressure-transient-analysis`).
2. Deploy it on [Streamlit Community Cloud](https://streamlit.io/cloud), pointing at `app.py`.
3. Streamlit will generate a public URL of the form
   `https://pranavasamhitha-pressure-transient-analysis-app-xxxxx.streamlit.app`
   — use that as the **WebLink** for this project.

## Tech stack

Python · Streamlit · Pandas · NumPy · Matplotlib · openpyxl
