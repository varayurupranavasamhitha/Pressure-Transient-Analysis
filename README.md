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
2. Computes a **log-log diagnostic plot** of Δp and the Bourdet pressure derivative vs. Δt, for flow-regime identification.
3. Estimates **permeability (k)**, **skin factor (s)**, the extra pressure drop due to skin, an approximate **wellbore storage coefficient (C)**, the extrapolated initial pressure **p\*** and **p1hr**.
4. Lets you download the processed data and summary results as an Excel file.

## Input file format

Any `.xlsx` / `.xls` file with two numeric columns is accepted — the app tries to auto-detect the time and pressure columns by header name (e.g. "Time (hr)", "Pressure (psi)") and lets you override the mapping if it guesses wrong.

## Sample data

The app includes a **"Use sample data"** option (next to the file uploader) that generates a synthetic pressure buildup test on the fly — no file upload needed — so anyone opening the live link can see the full analysis immediately. Switch back to "Upload my own file" at any time to analyze real test data.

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
