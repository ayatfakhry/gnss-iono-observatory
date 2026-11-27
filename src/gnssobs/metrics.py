"""Per-station metrics from dual-frequency GPS phase: slips, STEC (relative), ROTI, completeness."""
import numpy as np, pandas as pd
C = 299792458.0; F1, F2 = 1575.42e6, 1227.60e6
L1W, L2W = C / F1, C / F2
K = 40.3e16 * (1 / F2 ** 2 - 1 / F1 ** 2)   # metres of geometry-free phase per TECU (sign: L4 = -K*TEC)

def k_factor(f1: float, f2: float) -> float:
    """Metres of geometry-free phase per TECU for a frequency pair (Hz)."""
    return 40.3e16 * (1 / f2 ** 2 - 1 / f1 ** 2)

def geometry_free(l1_cyc: pd.DataFrame, l2_cyc: pd.DataFrame, f1: float = F1, f2: float = F2) -> pd.DataFrame:
    return l1_cyc * (C / f1) - l2_cyc * (C / f2)

def slip_mask(l4: pd.DataFrame, thresh_m=1.0) -> pd.DataFrame:
    """True where the epoch-to-epoch jump exceeds thresh_m (30 s data)."""
    return l4.diff().abs() > thresh_m

def roti(l4: pd.DataFrame, dt_s=30.0, window=10, min_periods=7, thresh_m=1.0, K: float = K) -> pd.DataFrame:
    """Rate of TEC index (TECU/min): std of rate of TEC over `window` epochs (5 min at 30 s)."""
    stec = -l4 / K
    rot = stec.diff() / (dt_s / 60.0)
    rot = rot.where(~slip_mask(l4, thresh_m))
    return rot.rolling(window, min_periods=min_periods).std()

def completeness(l4: pd.DataFrame, epochs_expected=2880) -> float:
    return float(l4.notnull().any(axis=1).sum() / epochs_expected)

ALPHA = (F1 / F2) ** 2

def multipath_mp1(c1_m: pd.DataFrame, l1_cyc: pd.DataFrame, l2_cyc: pd.DataFrame, slips: pd.DataFrame) -> pd.DataFrame:
    """MP1 (metres): code multipath + noise on L1, with the per-arc mean (ambiguity bias) removed.
    Arcs are split at cycle slips and data gaps."""
    p1 = l1_cyc * L1W; p2 = l2_cyc * L2W
    mp = c1_m - (1 + 2 / (ALPHA - 1)) * p1 + (2 / (ALPHA - 1)) * p2
    out = mp.copy() * np.nan
    for sv in mp.columns:
        s = mp[sv]; valid = s.notnull()
        arc = ((~valid) | slips[sv].fillna(False)).cumsum()
        g = s.groupby(arc)
        cnt = g.transform("count"); mean = g.transform("mean")
        res = s - mean
        out[sv] = res.where(valid & (cnt >= 20))
    return out

def rms(df: pd.DataFrame, mask: pd.DataFrame | None = None) -> float:
    x = df.where(mask) if mask is not None else df
    v = x.values[np.isfinite(x.values)]
    return float(np.sqrt(np.mean(v ** 2))) if v.size else float("nan")
