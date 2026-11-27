"""GPS broadcast ephemeris parsing (RINEX3 nav) and satellite position / elevation."""
import re
import numpy as np, pandas as pd
MU = 3.986005e14; OMEGA_E = 7.2921151467e-5

def parse_nav(path, prefix="G"):
    lines = open(path).read().split("\n"); i = 0
    while i < len(lines) and "END OF HEADER" not in lines[i]: i += 1
    i += 1; eph = {}
    while i < len(lines):
        l = lines[i]
        if l[:1] == prefix and i + 7 < len(lines):
            nums = []
            for k in range(1, 8):
                s = lines[i + k]
                nums += [float(s[4 + 19 * j:4 + 19 * (j + 1)].replace("D", "E") or 0) for j in range(4)]
            t = pd.Timestamp(int(l[4:8]), int(l[9:11]), int(l[12:14]), int(l[15:17]), int(l[18:20]), int(l[21:23]))
            clk = [float(l[23 + 19 * j:23 + 19 * (j + 1)].replace("D", "E") or 0) for j in range(3)]
            eph.setdefault(l[:3], []).append((t, nums, clk)); i += 8
        else:
            i += 1
    return eph

EPOCHS = {"G": ("1980-01-06", 3.986005e14, 7.2921151467e-5), "E": ("1999-08-22", 3.986004418e14, 7.2921151467e-5), "C": ("2006-01-01", 3.986004418e14, 7.2921150e-5)}

def sat_ecef(e, t, system="G"):
    epoch, MU, OMEGA_E = EPOCHS[system]
    n = e[1]; crs, dn, M0 = n[1], n[2], n[3]; cuc, ecc, cus, sqa = n[4], n[5], n[6], n[7]
    toe, cic, Om0, cis = n[8], n[9], n[10], n[11]; i0, crc, w, Omd, idot = n[12], n[13], n[14], n[15], n[16]
    A = sqa ** 2; n0 = np.sqrt(MU / A ** 3) + dn
    tow = (t - pd.Timestamp(epoch)).total_seconds() % 604800
    tk = (tow - toe + 302400) % 604800 - 302400
    M = M0 + n0 * tk; E = M
    for _ in range(10): E = M + ecc * np.sin(E)
    nu = np.arctan2(np.sqrt(1 - ecc ** 2) * np.sin(E), np.cos(E) - ecc); phi = nu + w
    u = phi + cus * np.sin(2 * phi) + cuc * np.cos(2 * phi)
    r = A * (1 - ecc * np.cos(E)) + crs * np.sin(2 * phi) + crc * np.cos(2 * phi)
    i = i0 + idot * tk + cis * np.sin(2 * phi) + cic * np.cos(2 * phi)
    xp, yp = r * np.cos(u), r * np.sin(u)
    Om = Om0 + (Omd - OMEGA_E) * tk - OMEGA_E * toe
    return np.array([xp * np.cos(Om) - yp * np.cos(i) * np.sin(Om), xp * np.sin(Om) + yp * np.cos(i) * np.cos(Om), yp * np.sin(i)])

def elevation_deg(rec, sat):
    lat = np.arcsin(rec[2] / np.linalg.norm(rec)); lon = np.arctan2(rec[1], rec[0])
    up = np.array([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])
    d = sat - rec
    return float(np.degrees(np.arcsin(d @ up / np.linalg.norm(d))))

parse_gps_nav = parse_nav
