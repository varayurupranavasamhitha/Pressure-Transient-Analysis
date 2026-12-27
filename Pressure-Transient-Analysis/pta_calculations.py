"""
pta_calculations.py
--------------------
Core reservoir-engineering calculations for Pressure Transient Analysis (PTA)
of a pressure buildup test.

Implements:
    - Horner plot analysis
    - Miller-Dyes-Hutchinson (MDH) semilog straight-line analysis
    - Log-log diagnostic plot with the Bourdet pressure derivative
    - Permeability, skin factor and wellbore-storage-coefficient estimation

All calculations use standard oilfield units unless noted otherwise:
    q    : stb/day        (flow rate before shut-in)
    mu   : cp              (fluid viscosity)
    B    : rb/stb           (formation volume factor)
    h    : ft               (formation thickness)
    k    : md                (permeability)
    t    : hours              (time)
    p    : psi                (pressure)
    rw   : ft                  (wellbore radius)
    phi  : fraction              (porosity)
    ct   : 1/psi                  (total compressibility)
    C    : bbl/psi                 (wellbore storage coefficient)


"""

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------
# Data loading / cleaning
# --------------------------------------------------------------------------

def guess_columns(df: pd.DataFrame):
    """Best-effort match of time / pressure columns from header names."""
    cols = list(df.columns)
    time_col = next((c for c in cols if "time" in str(c).lower()), cols[0])
    pressure_col = next(
        (c for c in cols if "pres" in str(c).lower()),
        cols[1] if len(cols) > 1 else cols[0],
    )
    return time_col, pressure_col


def generate_sample_data(tp: float = 240.0, k_true: float = 45.0,
                          q: float = 500.0, mu: float = 0.80, B: float = 1.13,
                          h: float = 70.0, p_star: float = 6102.0,
                          seed: int = 7) -> pd.DataFrame:
    """
    Generate a synthetic pressure buildup test, in the same raw format a
    user would upload (with 'Time (hr)' / 'Pressure (psi)' headers).

    Same model as make_sample.py. The true answers are known (k = 45 md,
    p* = 6102 psi), so it is used to check the calculations.
    """
    m_true = 162.6 * q * mu * B / (k_true * h)
    dt = np.geomspace(0.05, 100, 45)
    pws = p_star - m_true * np.log10((tp + dt) / dt)
    rng = np.random.default_rng(seed)
    pws = pws + rng.normal(0, 1.2, size=dt.shape)
    return pd.DataFrame({"Time (hr)": np.round(dt, 4), "Pressure (psi)": np.round(pws, 1)})


def load_well_test_data(file, time_col: str, pressure_col: str) -> pd.DataFrame:
    """
    Read an uploaded Excel file and return a cleaned, sorted DataFrame
    with 'time_hr' and 'pressure_psi' columns.
    """
    df = pd.read_excel(file)
    df = df.dropna(how="all")

    clean = pd.DataFrame(
        {
            "time_hr": pd.to_numeric(df[time_col], errors="coerce"),
            "pressure_psi": pd.to_numeric(df[pressure_col], errors="coerce"),
        }
    ).dropna()

    clean = clean[clean["time_hr"] > 0].sort_values("time_hr")
    clean = clean.drop_duplicates("time_hr").reset_index(drop=True)
    return clean


# --------------------------------------------------------------------------
# Straight-line (semilog) analysis
# --------------------------------------------------------------------------

def horner_ratio(tp: float, dt: np.ndarray) -> np.ndarray:
    """Horner time ratio (tp + dt) / dt."""
    return (tp + dt) / dt


def fit_straight_line(x: np.ndarray, y: np.ndarray, frac_points: float = 0.5):
    """
    Fit y = a + b*x through the last `frac_points` fraction of the
    chronologically-ordered data (i.e. the Middle/Late-Time Region
    conventionally used for semilog straight-line analysis).

    Returns (slope, intercept, mask_of_points_used).
    """
    n = len(x)
    n_fit = max(2, int(np.ceil(n * frac_points)))
    idx = np.arange(n - n_fit, n)
    b, a = np.polyfit(np.asarray(x)[idx], np.asarray(y)[idx], 1)  # slope, intercept
    mask = np.zeros(n, dtype=bool)
    mask[idx] = True
    return b, a, mask


def value_on_line(slope: float, intercept: float, x) -> np.ndarray:
    return intercept + slope * np.asarray(x)


# --------------------------------------------------------------------------
# Log-log diagnostic plot / Bourdet derivative
# --------------------------------------------------------------------------

def equivalent_time(tp: float, dt: np.ndarray) -> np.ndarray:
    """Agarwal equivalent time, tp*dt/(tp+dt). Corrects a buildup for a short tp."""
    dt = np.asarray(dt, dtype=float)
    return tp * dt / (tp + dt)


def bourdet_derivative(t: np.ndarray, dp: np.ndarray, L: float = 0.3) -> np.ndarray:
    """
    Smoothed Bourdet derivative dP/d(ln t).

    For each point, use the nearest neighbours that are at least L away on the
    ln(t) axis. A larger L gives a smoother curve; L = 0 uses adjacent points.
    """
    x = np.log(np.asarray(t, dtype=float))
    dp = np.asarray(dp, dtype=float)
    n = len(x)
    d = np.full(n, np.nan)

    for i in range(n):
        left = [j for j in range(i) if x[i] - x[j] >= L]
        right = [j for j in range(i + 1, n) if x[j] - x[i] >= L]
        if left:
            j = left[-1]
            d1 = x[i] - x[j]
            s1 = (dp[i] - dp[j]) / d1
        if right:
            j = right[0]
            d2 = x[j] - x[i]
            s2 = (dp[j] - dp[i]) / d2
        if left and right:
            d[i] = (s1 * d2 + s2 * d1) / (d1 + d2)
        elif left:
            d[i] = s1
        elif right:
            d[i] = s2
    return d


# --------------------------------------------------------------------------
# Reservoir property estimation
# --------------------------------------------------------------------------

def estimate_permeability(q: float, mu: float, B: float, h: float, m: float) -> float:
    """Permeability (md) from the semilog slope m (psi/log-cycle, absolute value)."""
    return 162.6 * q * mu * B / (abs(m) * h)


def estimate_skin(k: float, p1hr: float, pwf0: float, m: float,
                   phi: float, mu: float, ct: float, rw: float) -> float:
    """Skin factor (dimensionless), standard semilog skin equation."""
    return 1.151 * (
        (p1hr - pwf0) / abs(m)
        - np.log10(k / (phi * mu * ct * rw ** 2))
        + 3.23
    )


def early_time_slope(dt_early: np.ndarray, dp_early: np.ndarray) -> float:
    """Log-log slope of early dP vs dt. About 1 means wellbore storage controls."""
    return float(np.polyfit(np.log10(dt_early), np.log10(dp_early), 1)[0])


def estimate_wellbore_storage(q: float, B: float, dt_early: np.ndarray,
                               dp_early: np.ndarray) -> float:
    """
    Approximate wellbore-storage coefficient C (bbl/psi) from the
    early-time unit-slope segment of the log-log plot:
        C = q * B * dt / (24 * dP)
    Uses the median over the supplied early-time points for stability.
    """
    dt_early = np.asarray(dt_early, dtype=float)
    dp_early = np.asarray(dp_early, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        c_vals = q * B * dt_early / (24.0 * dp_early)
    c_vals = c_vals[np.isfinite(c_vals) & (c_vals > 0)]
    return float(np.median(c_vals)) if len(c_vals) else float("nan")
