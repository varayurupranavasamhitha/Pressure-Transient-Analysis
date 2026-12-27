"""
Generates a synthetic buildup-test Excel file for LOCAL testing of app.py only.
This script is not part of the deployed Streamlit app.
"""
import numpy as np
import pandas as pd

q, mu, B, h = 500.0, 0.80, 1.13, 70.0
tp = 240.0
k_true = 45.0
m_true = 162.6 * q * mu * B / (k_true * h)
p_star = 6102.0

dt = np.geomspace(0.05, 100, 45)
pws = p_star - m_true * np.log10((tp + dt) / dt)
rng = np.random.default_rng(7)
pws = pws + rng.normal(0, 1.2, size=dt.shape)

df = pd.DataFrame({"Time (hr)": np.round(dt, 4), "Pressure (psi)": np.round(pws, 1)})
df.to_excel("sample_test_data_for_local_use_only.xlsx", index=False)
print(df.head())
