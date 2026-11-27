"""Single-point positioning (GPS, broadcast ephemeris) against the station's published header coordinate.
Two solutions per epoch: (a) ionosphere-free P1/P2, (b) single-frequency P1 with NO ionosphere model (shows raw ionospheric delay effect).
Troposphere: simple 2.3 m / sin(el) (no mapping refinement). Errors are relative to the RINEX header position, accurate to about a metre."""
import re
import numpy as np, pandas as pd
from .ephemeris import parse_nav, sat_ecef, elevation_deg, MU, OMEGA_E
C = 299792458.0; F1, F2 = 1575.42e6, 1227.60e6

def _sat_state(e, t, tt_s):
    """Satellite ECEF at transmit time (rotated to receive-time frame) and clock correction (s)."""
    n = e[1]; af0, af1, af2 = e[2]; toc = e[0]
    dt = (t - toc).total_seconds() - tt_s
    A = n[7] ** 2; ecc = n[5]; n0 = np.sqrt(MU / A ** 3) + n[2]
    tow = (t - pd.Timestamp("1980-01-06")).total_seconds() % 604800 - tt_s
    tk = (tow - n[8] + 302400) % 604800 - 302400; M = n[3] + n0 * tk; E = M
    for _ in range(6): E = M + ecc * np.sin(E)
    rel = -2 * np.sqrt(MU * A) * ecc * np.sin(E) / C ** 2
    return af0 + af1 * dt + af2 * dt * dt + rel, tow

def solve(rec0, sats, pr, el_mask=10.0):
    x = np.append(rec0, 0.0).astype(float)  # start at header position, clock 0 (solves bias)
    for _ in range(6):
        rho = np.linalg.norm(sats - x[:3], axis=1); H = np.c_[(x[:3] - sats) / rho[:, None], np.ones(len(rho))]
        y = pr - rho - x[3]; dx = np.linalg.lstsq(H, y, rcond=None)[0]; x += dx
        if np.linalg.norm(dx) < 1e-3: break
    return x

def run(rnx, nav, step=4, el_mask=10.0, start=None):
    import georinex as gr
    head = open(rnx).read(30000)
    m = re.search(r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(-?\d+\.\d+).*APPROX POSITION XYZ", head, re.M)
    ref = np.array([float(m.group(i)) for i in (1, 2, 3)]); eph = parse_nav(nav)
    o = gr.load(rnx, use="G", meas=["C1C", "C2W", "C2L", "C2S", "C2X"])
    p1 = o["C1C"].to_pandas()
    c2 = [c for c in ("C2W", "C2L", "C2X", "C2S") if c in o and o[c].notnull().sum() > 0]
    if not c2: raise RuntimeError("no L2 pseudorange")
    p2 = o[c2[0]].to_pandas()
    lat = np.arcsin(ref[2] / np.linalg.norm(ref)); lon = np.arctan2(ref[1], ref[0])
    R = np.array([[-np.sin(lon), np.cos(lon), 0], [-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)],
                  [np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]])
    rows = []
    for t in p1.index[::step]:
        sv_l, S, PF, P1 = [], [], [], []
        for sv in p1.columns:
            a, b = p1.at[t, sv], p2.at[t, sv] if sv in p2 else np.nan
            if not (np.isfinite(a) and np.isfinite(b)) or sv not in eph: continue
            e = min(eph[sv], key=lambda x: abs((x[0] - t).total_seconds()))
            if abs((e[0] - t).total_seconds()) > 7200 or e[1][21] != 0: continue   # stale or unhealthy
            tt = a / C
            clk, _ = _sat_state(e, t, tt); pos = sat_ecef(e, t - pd.Timedelta(seconds=tt))
            th = OMEGA_E * tt; pos = np.array([pos[0] * np.cos(th) + pos[1] * np.sin(th), -pos[0] * np.sin(th) + pos[1] * np.cos(th), pos[2]])
            el = elevation_deg(ref, pos)
            if el < el_mask: continue
            trop = 2.3 / np.sin(np.radians(max(el, 5)))
            pif = (F1 ** 2 * a - F2 ** 2 * b) / (F1 ** 2 - F2 ** 2)
            S.append(pos); PF.append(pif + C * clk - trop); P1.append(a + C * clk - trop - C * e[1][22])
        if len(S) < 6: continue
        S = np.array(S)
        for name, pr in (("if", np.array(PF)), ("sf", np.array(P1))):
            x = solve(ref, S, pr); d = R @ (x[:3] - ref)
            rows.append({"t": t, "sol": name, "e": d[0], "n": d[1], "u": d[2], "nsat": len(S)})
    return pd.DataFrame(rows)
