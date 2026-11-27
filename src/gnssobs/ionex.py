"""Read CODE global ionosphere maps (IONEX) and sample VTEC at a station (bilinear). Independent TEC check for ROTI."""
import gzip, re, numpy as np

def read_ionex(path):
    op = gzip.open if path.endswith(".gz") else open
    L = op(path, "rt").read().splitlines()
    exp = -1; lats = lons = None; maps = []; i = 0
    while i < len(L):
        l = L[i]
        if "EXPONENT" in l: exp = int(l[:6])
        elif "LAT1 / LAT2 / DLAT" in l: la = [float(x) for x in l[2:38].split()]; lats = np.arange(la[0], la[1] + la[2] / 2, la[2])
        elif "LON1 / LON2 / DLON" in l: lo = [float(x) for x in l[2:38].split()]; lons = np.arange(lo[0], lo[1] + lo[2] / 2, lo[2])
        elif "START OF TEC MAP" in l:
            grid = np.full((len(lats), len(lons)), np.nan); i += 1; hour = None
            while "END OF TEC MAP" not in L[i]:
                if "EPOCH OF CURRENT MAP" in L[i]: hour = int(L[i].split()[3]) + int(L[i].split()[4]) / 60
                if "LAT/LON1/LON2/DLON/H" in L[i]:
                    lat = float(L[i][2:8]); r = int(round((lat - lats[0]) / (lats[1] - lats[0]))); vals = []
                    i += 1
                    while len(vals) < len(lons):
                        vals += [int(x) for x in L[i].split()]; i += 1
                    grid[r] = np.array(vals[:len(lons)]) * 10.0 ** exp; continue
                i += 1
            maps.append((hour, grid))
        i += 1
    return lats, lons, maps

def vtec_at(lats, lons, grid, lat, lon):
    r = np.interp(lat, lats[::-1], np.arange(len(lats))[::-1]) if lats[0] > lats[-1] else np.interp(lat, lats, np.arange(len(lats)))
    c = np.interp(lon, lons, np.arange(len(lons))); r0, c0 = int(r), int(c); r1, c1 = min(r0 + 1, len(lats) - 1), min(c0 + 1, len(lons) - 1)
    fr, fc = r - r0, c - c0
    return (grid[r0, c0] * (1 - fr) * (1 - fc) + grid[r1, c0] * fr * (1 - fc) + grid[r0, c1] * (1 - fr) * fc + grid[r1, c1] * fr * fc)

def station_series(path, lat, lon):
    la, lo, maps = read_ionex(path)
    return [(h, vtec_at(la, lo, g, lat, lon)) for h, g in maps]
