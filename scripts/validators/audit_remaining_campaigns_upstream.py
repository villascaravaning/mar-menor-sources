"""Private-only final provenance check: DMMEM survey/channel and annual P99.

Earlier scientific screens are not independent original exporter validation.
Recheck pinned inventory, mask/flag metadata and campaign/date labels without
publishing original or derived data. No merging, time correction, or inference
of historical station identity.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .audit_nutrients import flag_masks
from .audit_temperature_salinity import align
from .audit_sat_corr_upstream import private_output
from .netcdf_read import read
from .validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
EPOCH=datetime(1970,1,1)
CAMPAIGN_MONTH={"NOV2016":"2016-11","FEB2017":"2017-02","JUN2017":"2017-06","SEP2017":"2017-09"}
GROUPS=("DMMEM_LAGOON","DMMEM_ESTACIO","IEO_PR_ANNUAL")

def group(path):
    name=Path(path).stem
    return next((g for g in GROUPS if name.startswith(g)),None)

def count(v):return int(np.count_nonzero(v))

def date_label(t):
    return (EPOCH+timedelta(days=float(t))).date().isoformat()

def time_summary(values,finite,month=None):
    require(values.shape==finite.shape,"time labels not aligned")
    selected=values[finite&np.isfinite(values)]
    out={"numeric_without_time":count(finite&~np.isfinite(values)),
         "finite_date_range":[date_label(selected.min()),date_label(selected.max())] if selected.size else None}
    if month:
        start=datetime.fromisoformat(month+"-01");end=datetime(start.year+(start.month==12),1 if start.month==12 else start.month+1,1)
        lo=(start-EPOCH).days;hi=(end-EPOCH).days
        out.update(cells_before_nominal_campaign_month=count(selected<lo),cells_after_nominal_campaign_month=count(selected>=hi),
                   nominal_month_is_not_a_validated_campaign_boundary=True)
    return out

def audit(directory):
    directory=Path(directory);prior=json.loads((ROOT/"metadata/zenodo-25014052-validation.json").read_text())
    selected={r["file"]:r for r in prior["file_index"] if group(r["file"])}
    require(Counter(group(f) for f in selected)=={"DMMEM_LAGOON":38,"DMMEM_ESTACIO":9,"IEO_PR_ANNUAL":1},"remaining inventory changed")
    archives={a["name"]:a for a in prior["archives"]};records={}
    for name in sorted({f.split("/")[0]+".zip" for f in selected}):
        f=directory/name;require(hashlib.sha256(f.read_bytes()).hexdigest()==archives[name]["sha256"],"archive changed")
        with zipfile.ZipFile(f) as z,tempfile.TemporaryDirectory() as td:
            require(z.testzip() is None,"archive CRC failed")
            for path,pinned in sorted(selected.items()):
                if not path.startswith(name[:-4]+"/"):continue
                data=z.read(path);require(hashlib.sha256(data).hexdigest()==pinned["sha256"],"member changed")
                p=Path(td)/"member.nc";p.write_bytes(data);r=read(p);v=r["variables"]
                g=group(path);stem=Path(path).stem;month=CAMPAIGN_MONTH.get(stem.split("_")[2]) if g!="IEO_PR_ANNUAL" else None
                if g!="IEO_PR_ANNUAL":require(month is not None,"unknown campaign")
                rec={"member":path,"group":g,"sha256":pinned["sha256"],"fields":{},"original_export_verified":False}
                for pm in pinned["measurements"]:
                    k=pm["name"];m=v[k];finite=~m["mask"]
                    require(m["attrs"].get("units")==pm["units"] and count(finite)==pm["nonmissing_finite_cells"] and count(~finite)==pm["missing_cells"],"pinned field mismatch")
                    require(v["time"]["attrs"].get("units")=="days since 1970-01-01 00:00:00" and v["time"]["attrs"].get("calendar","standard") in ("standard","gregorian"),"unexpected time encoding")
                    t=align(v,"time",m);require(t is not None,"missing aligned time")
                    if m["attrs"].get("ancillary_variables"):
                        _,flags=flag_masks(m,v)
                    else:
                        require(stem=="DMMEM_LAGOON_SEP2017_pH","unexpected no QC reference")
                        flags=None
                    rec["fields"][k]={"unit":pm["units"],"dimensions":m["dimensions"],"finite_cells":count(finite),"missing_cells":count(~finite),
                        "flag_consistency":flags,"numeric_without_qc_reference":count(finite) if flags is None else 0,
                        "time":time_summary(t,finite,month)}
                records[stem]=rec
    require(len(records)==48,"incomplete campaign review")
    summary={g:{"members":sum(r["group"]==g for r in records.values()),
                "arrays":sum(len(r["fields"]) for r in records.values() if r["group"]==g),
                "finite_cells":sum(f["finite_cells"] for r in records.values() if r["group"]==g for f in r["fields"].values()),
                "missing_cells":sum(f["missing_cells"] for r in records.values() if r["group"]==g for f in r["fields"].values())} for g in GROUPS}
    return {"reviewed_on":"2026-12-31","private_diagnostic_only":True,"public_release_authorized":False,"doi":prior["version_doi"],
            "scope":"Nominal month labels are screening only; the November campaign continued into December. Channel measurements never treated as lagoon average; annual P99 never treated as annual total.",
            "summary":summary,"members":records,"original_export_verified":False,"production_approved":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive-dir",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    output=private_output(a.output);output.write_text(json.dumps(audit(a.archive_dir),ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":main()
