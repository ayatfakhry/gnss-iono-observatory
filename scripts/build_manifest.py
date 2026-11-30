"""Write data/manifest.json: every processed file with its size, hash and where it came from."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

SOURCE = {
    "ionex": ("CODE final global ionosphere maps (IONEX), via the open BKG mirror",
              "https://igs.bkg.bund.de/root_ftp/IGS/products/ionex/"),
    "indices": ("Kp index, GFZ Potsdam", "https://kp.gfz-potsdam.de/"),
}
DESCR = {
    "roti_": "hourly ROTI and tracking quality per station-day, computed from IGS/EUREF RINEX",
    "rotimulti_": "hourly ROTI per constellation per station-day",
    "quality_": "daily tracking-quality metrics per station-day",
    "spp_": "single-point positioning residuals per station-day",
    "gradient_hourly": "hourly VTEC and horizontal gradient sampled from the CODE maps",
}


def describe(name: str) -> dict:
    for prefix, text in DESCR.items():
        if name.startswith(prefix):
            return {"kind": prefix.rstrip("_"), "description": text}
    return {"kind": "other", "description": "processed data"}


def main():
    files = []
    for p in sorted(DATA.rglob("*")):
        if not p.is_file() or "raw" in p.parts or p.name == "manifest.json":
            continue
        rel = str(p.relative_to(ROOT))
        entry = {"path": rel, "bytes": p.stat().st_size,
                 "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        entry.update(describe(p.name))
        if p.parent.name in SOURCE:
            entry["source"] = SOURCE[p.parent.name][0]
            entry["source_url"] = SOURCE[p.parent.name][1]
        elif p.suffix == ".csv":
            entry.setdefault("source", "IGS and EUREF (EPN) daily RINEX via the open BKG mirror")
            entry.setdefault("source_url", "https://igs.bkg.bund.de/root_ftp/IGS")
        files.append(entry)
    out = {
        "generated_for": "GNSS Ionosphere & Positioning Quality Observatory v2.0.0",
        "note": ("Raw RINEX and navigation files are not bundled; they are downloaded by the "
                 "scripts from the open BKG mirror. Everything here is derived from them."),
        "count": len(files),
        "files": files,
    }
    (DATA / "manifest.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(files)} files, {sum(f['bytes'] for f in files)/1e6:.1f} MB")


if __name__ == "__main__":
    main()
