"""Download daily RINEX3 observation and broadcast-nav files from the open BKG IGS mirror (no login)."""
import gzip, shutil, subprocess, urllib.request
from pathlib import Path
BASE = "https://igs.bkg.bund.de/root_ftp/IGS"

EUREF = "https://igs.bkg.bund.de/root_ftp/EUREF"

def obs_url(station9: str, year: int, doy: int) -> str:
    """IGS daily obs URL; falls back to the EUREF (EPN) archive on the same open mirror if the IGS file is absent."""
    name = f"{station9}_R_{year}{doy:03d}0000_01D_30S_MO.crx.gz"
    igs = f"{BASE}/obs/{year}/{doy:03d}/{name}"
    try:
        urllib.request.urlopen(urllib.request.Request(igs, method="HEAD"), timeout=30)
        return igs
    except Exception:
        return f"{EUREF}/obs/{year}/{doy:03d}/{name}"

def nav_url(year: int, doy: int) -> str:
    return f"{BASE}/BRDC/{year}/{doy:03d}/BRDC00IGS_R_{year}{doy:03d}0000_01D_MN.rnx.gz"

def download(url: str, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 0:
        return out
    tmp = out.with_suffix(out.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    tmp.rename(out)
    return out

def to_rinex(gz_path: Path) -> Path:
    """Unzip and, for Hatanaka .crx, decompress to .rnx."""
    import hatanaka
    raw = Path(str(gz_path)[:-3])
    with gzip.open(gz_path, "rb") as a, open(raw, "wb") as b:
        shutil.copyfileobj(a, b)
    if raw.suffix == ".crx":
        hatanaka.decompress_on_disk(str(raw))
        return raw.with_suffix(".rnx")
    return raw
