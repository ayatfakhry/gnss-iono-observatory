import sys, pandas as pd
sys.path.insert(0, "src")
from gnssobs import spp
st, doy = sys.argv[1], sys.argv[2]
d = spp.run(f"data/raw/{st}_R_2024{doy}0000_01D_30S_MO.rnx", f"data/raw/BRDC00IGS_R_2024{doy}0000_01D_MN.rnx", step=10)
d["h3"] = (d.e ** 2 + d.n ** 2 + d.u ** 2) ** .5; d["hour"] = pd.to_datetime(d.t).dt.hour
g = d.groupby(["sol", "hour"]).agg(h3_rms=("h3", lambda x: (x ** 2).mean() ** .5), u_mean=("u", "mean"), nsat=("nsat", "mean")).reset_index()
g.insert(0, "doy", int(doy)); g.insert(0, "station", st[:4]); g.to_csv(f"data/spp_{st[:4]}_2024{doy}.csv", index=False); print(st, doy, len(d))
