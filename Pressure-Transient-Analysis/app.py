"""
app.py
------
Pressure Transient Analysis (PTA) - Streamlit web app.

Upload a well-test Excel file (shut-in time vs. buildup pressure) and get:
    - Horner plot with semilog straight-line fit
    - MDH straight-line plot
    - Log-log diagnostic plot with the Bourdet derivative
    - Estimated permeability, skin factor, wellbore-storage coefficient,
      extrapolated initial pressure (p*) and p at 1 hour

Author: Samhitha
GitHub: github.com/varayurupranavasamhitha
"""

import io
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from pta_calculations import (
    bourdet_derivative,
    early_time_slope,
    equivalent_time,
    estimate_permeability,
    estimate_skin,
    estimate_wellbore_storage,
    fit_straight_line,
    generate_sample_data,
    guess_columns,
    horner_ratio,
    load_well_test_data,
    value_on_line,
)

st.set_page_config(page_title="Pressure Transient Analysis", layout="wide")


# --------------------------------------------------------------------------
# Data sources and their matching inputs
# --------------------------------------------------------------------------

UPLOAD = "Upload my own file"
PUBLISHED = "Published test (Bourdet, 1983)"
SYNTHETIC = "Synthetic check (known answer)"
SAMPLE_PATH = Path(__file__).parent / "sample_data" / "bourdet_1983_buildup.xlsx"

PRESETS = {
    PUBLISHED: dict(tp=15.33, pwf0=3086.33, viscosity=2.5, flow_rate=174.0,
                    rw=0.29, pi=3877.0, fvf=1.06, h=107.0, phi=0.25,
                    ct=0.0000042, fit=10, L=0.3),
    SYNTHETIC: dict(tp=240.0, pwf0=5800.0, viscosity=0.80, flow_rate=500.0,
                    rw=0.20, pi=6102.0, fvf=1.13, h=70.0, phi=0.10,
                    ct=0.0000170, fit=50, L=0.5),
}

# Start with a full set of values; choosing a sample replaces them.
for name, value in PRESETS[SYNTHETIC].items():
    st.session_state.setdefault(name, value)


def load_preset():
    """Fill the sidebar with the inputs that belong to the chosen sample."""
    st.session_state.update(PRESETS.get(st.session_state["source"], {}))


# --------------------------------------------------------------------------
# Sidebar - reservoir / test parameters
# --------------------------------------------------------------------------

st.sidebar.header("Test & Reservoir Parameters")

tp = st.sidebar.number_input(
    "Producing time before shut-in, tp (hr)", min_value=0.1, step=1.0, key="tp")
pwf0 = st.sidebar.number_input(
    "Flowing BHP at shut-in, Pwf (psi)", min_value=0.0, step=1.0, key="pwf0")
flow_rate = st.sidebar.number_input(
    "Flow rate before shut-in, q (stb/day)", min_value=1.0, step=10.0, key="flow_rate")
viscosity = st.sidebar.number_input(
    "Viscosity, μ (cp)", min_value=0.01, step=0.01, format="%.2f", key="viscosity")
fvf = st.sidebar.number_input(
    "Formation volume factor, B (rb/stb)", min_value=0.5, step=0.01, format="%.2f", key="fvf")
thickness = st.sidebar.number_input(
    "Formation thickness, h (ft)", min_value=1.0, step=1.0, key="h")
porosity = st.sidebar.number_input(
    "Porosity, φ (fraction)", min_value=0.01, max_value=1.0, step=0.01, format="%.2f", key="phi")
compressibility = st.sidebar.number_input(
    "Total compressibility, ct (1/psi)", min_value=1e-7, step=1e-6, format="%.7f", key="ct")
wellbore_radius = st.sidebar.number_input(
    "Wellbore radius, rw (ft)", min_value=0.01, step=0.01, format="%.2f", key="rw")
initial_pressure = st.sidebar.number_input(
    "Initial reservoir pressure, Pi (psi)", min_value=0.0, step=1.0, key="pi",
    help="Only compared with p*. It does not affect permeability or skin.")

st.sidebar.divider()
fit_frac_pct = st.sidebar.slider(
    "Straight-line fit window (% of latest points)", min_value=5, max_value=100, key="fit",
    help="Use only the late points that lie on the straight line.")
smoothing = st.sidebar.slider(
    "Derivative smoothing, L", min_value=0.0, max_value=1.0, step=0.05, key="L")

# --------------------------------------------------------------------------
# Main area
# --------------------------------------------------------------------------

st.title("Pressure Transient Analysis")

data_source = st.radio("Data source", [UPLOAD, PUBLISHED, SYNTHETIC],
                       horizontal=True, key="source", on_change=load_preset)

if data_source == UPLOAD:
    uploaded_file = st.file_uploader("Choose an Excel file", type=["xlsx", "xls"])
    if uploaded_file is None:
        st.info("Upload an Excel file with a shut-in time column and a pressure "
                "column, then enter that test's values in the sidebar.")
        st.download_button("Download sample Excel file", SAMPLE_PATH.read_bytes(),
                           file_name=SAMPLE_PATH.name)
        st.stop()
    working_file = uploaded_file
elif data_source == PUBLISHED:
    working_file = io.BytesIO(SAMPLE_PATH.read_bytes())
    st.caption("Data: Bourdet et al., World Oil, May 1983, Example 1. Digital data from "
               "[captas](https://github.com/capico/captas) (GPL-3.0), converted to hours "
               "and psi. captas gives k = 11.7 md and skin = 8.8 by fitting a full model.")
    st.download_button("Download this sample", SAMPLE_PATH.read_bytes(),
                       file_name=SAMPLE_PATH.name)
else:
    working_file = io.BytesIO()
    generate_sample_data().to_excel(working_file, index=False)
    working_file.seek(0)
    st.caption("Computer-generated data with small random noise. True answers: "
               "k = 45 md, skin = 5.6, p* = 6,102 psi.")

raw_df = pd.read_excel(working_file)
working_file.seek(0)

col1, col2 = st.columns(2)
guessed_time, guessed_pressure = guess_columns(raw_df)
with col1:
    time_col = st.selectbox("Time column", raw_df.columns,
                             index=list(raw_df.columns).index(guessed_time))
with col2:
    pressure_col = st.selectbox("Pressure column", raw_df.columns,
                                 index=list(raw_df.columns).index(guessed_pressure))

data = load_well_test_data(working_file, time_col, pressure_col)

if len(data) < 4:
    st.error("Need at least 4 valid (time, pressure) rows to run the analysis.")
    st.stop()

with st.expander("Preview uploaded data", expanded=False):
    st.dataframe(data)

dt = data["time_hr"].to_numpy()
pws = data["pressure_psi"].to_numpy()
dp = pws - pwf0

if dp.min() <= 0:
    st.error(f"Pwf ({pwf0:,.1f} psi) must be lower than every shut-in pressure "
             f"(lowest is {pws.min():,.1f} psi). Check Pwf and the selected columns.")
    st.stop()

frac = fit_frac_pct / 100.0

# --- Horner analysis ------------------------------------------------------
hr = horner_ratio(tp, dt)
log_hr = np.log10(hr)
horner_slope, horner_intercept, horner_mask = fit_straight_line(log_hr, pws, frac)

if horner_slope >= 0:
    st.error("Pressure is not rising in the fit window, so this does not look like a "
             "buildup. Check the data, the columns and the fit window.")
    st.stop()

p_star = horner_intercept  # value at log10(ratio) = 0  ->  ratio = 1
p1hr = value_on_line(horner_slope, horner_intercept, np.log10((tp + 1.0) / 1.0))

m = abs(horner_slope)
k = estimate_permeability(flow_rate, viscosity, fvf, thickness, m)
skin = estimate_skin(k, p1hr, pwf0, m, porosity, viscosity, compressibility, wellbore_radius)
dp_skin = 0.87 * m * skin

# --- MDH straight-line analysis -------------------------------------------
log_dt = np.log10(dt)
mdh_slope, mdh_intercept, mdh_mask = fit_straight_line(log_dt, pws, frac)

# --- Wellbore storage (early-time unit-slope segment) ----------------------
n_early = max(3, int(0.2 * len(dt)))
early_slope = early_time_slope(dt[:n_early], dp[:n_early])
storage_ok = 0.8 <= early_slope <= 1.2  # storage needs a slope close to 1
C = (estimate_wellbore_storage(flow_rate, fvf, dt[:n_early], dp[:n_early])
     if storage_ok else float("nan"))

# --- Log-log diagnostic derivative -----------------------------------------
deriv = bourdet_derivative(equivalent_time(tp, dt), dp, smoothing)
radial_level = m / 2.303  # the derivative flattens here during radial flow

# --------------------------------------------------------------------------
# Results
# --------------------------------------------------------------------------

st.subheader("Estimated Reservoir Properties")
r1, r2, r3, r4 = st.columns(4)
r1.metric("Permeability, k", f"{k:,.2f} md")
r2.metric("Skin factor, s", f"{skin:,.2f}")
r3.metric("Wellbore storage, C (bbl/psi)", f"{C:.4f}" if storage_ok else "Not reliable")
r4.metric("Δp due to skin", f"{dp_skin:,.1f} psi")

r5, r6, r7 = st.columns(3)
r5.metric("Extrapolated p*", f"{p_star:,.1f} psi")
r6.metric("p at 1 hr (p1hr)", f"{p1hr:,.1f} psi")
r7.metric("p* minus Pi", f"{p_star - initial_pressure:,.1f} psi")

st.caption(
    f"Wellbore storage needs an early log-log slope close to 1. Here it is {early_slope:.2f}."
)

# --------------------------------------------------------------------------
# Plots
# --------------------------------------------------------------------------

plt.rcParams.update({"font.size": 9})

st.subheader("Horner Plot")
fig1, ax1 = plt.subplots(figsize=(7, 4.5))
ax1.scatter(hr[~horner_mask], pws[~horner_mask], s=18, color="#7f8c8d", label="Data")
ax1.scatter(hr[horner_mask], pws[horner_mask], s=22, color="#2980b9", label="Fit window")
x_line = np.geomspace(1.0, hr.max(), 200)
ax1.plot(x_line, value_on_line(horner_slope, horner_intercept, np.log10(x_line)),
          color="#c0392b", linewidth=1.5, label="Straight-line fit")
ax1.set_xscale("log")
ax1.invert_xaxis()
ax1.set_xlabel("Horner time ratio, (tp + Δt) / Δt")
ax1.set_ylabel("Shut-in pressure, Pws (psi)")
ax1.set_title("Horner Plot")
ax1.legend()
ax1.grid(True, which="both", linestyle=":", linewidth=0.5)
st.pyplot(fig1)

st.subheader("Straight-Line (MDH) Plot")
fig2, ax2 = plt.subplots(figsize=(7, 4.5))
ax2.scatter(dt[~mdh_mask], pws[~mdh_mask], s=18, color="#7f8c8d", label="Data")
ax2.scatter(dt[mdh_mask], pws[mdh_mask], s=22, color="#27ae60", label="Fit window")
x_line2 = np.geomspace(dt.min(), dt.max(), 200)
ax2.plot(x_line2, value_on_line(mdh_slope, mdh_intercept, np.log10(x_line2)),
          color="#c0392b", linewidth=1.5, label="Straight-line fit")
ax2.set_xscale("log")
ax2.set_xlabel("Shut-in time, Δt (hr)")
ax2.set_ylabel("Shut-in pressure, Pws (psi)")
ax2.set_title("MDH Straight-Line Plot")
ax2.legend()
ax2.grid(True, which="both", linestyle=":", linewidth=0.5)
st.pyplot(fig2)
if dt.max() > 0.1 * tp:
    st.caption("MDH assumes shut-in time is much shorter than tp. That is not true for "
               "all of this test, so the results above use the Horner plot.")

st.subheader("Log-Log Diagnostic Plot")
fig3, ax3 = plt.subplots(figsize=(7, 4.5))
ax3.loglog(dt, dp, "o", markersize=4, color="#2980b9", label="Δp")
shown = deriv > 0  # a log axis cannot show zero or negative values
ax3.loglog(dt[shown], deriv[shown], "s", markersize=4, color="#e67e22", label="Bourdet derivative")
ax3.axhline(radial_level, color="#c0392b", linestyle="--", linewidth=1,
            label="Radial-flow level from Horner slope")
ax3.set_xlabel("Shut-in time, Δt (hr)")
ax3.set_ylabel("Δp, derivative (psi)")
ax3.set_title("Log-Log Diagnostic Plot")
ax3.legend(loc="best")
ax3.grid(True, which="both", linestyle=":", linewidth=0.5)
st.pyplot(fig3)

# --------------------------------------------------------------------------
# Download results
# --------------------------------------------------------------------------

results_df = data.copy()
results_df["delta_p_psi"] = dp
results_df["bourdet_derivative"] = deriv

summary_df = pd.DataFrame(
    {
        "Parameter": ["Permeability (md)", "Skin factor", "Wellbore storage C (bbl/psi)",
                       "Δp due to skin (psi)", "Extrapolated p* (psi)", "p1hr (psi)"],
        "Value": [k, skin, C if storage_ok else "Not reliable", dp_skin, p_star, p1hr],
    }
)

buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    results_df.to_excel(writer, sheet_name="Processed Data", index=False)
    summary_df.to_excel(writer, sheet_name="Summary", index=False)

st.download_button(
    "Download results (Excel)",
    data=buffer.getvalue(),
    file_name="pta_results.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

st.divider()
st.caption("Developed by Samhitha · github.com/varayurupranavasamhitha")
