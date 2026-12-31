"""Re-read the eight pinned DECOMAR members; export aggregate diagnostics only.

Never turn a masked source cell into a reading, relabel stations, or infer
sampling times/depth. Coordinate/time comparisons are identification screens.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta
from itertools import combinations
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from .netcdf_read import read
from .validate_sources import require

ROOT = Path(__file__).resolve().parents[2]
EPOCH = datetime(1970, 1, 1)
CUTOFF = int((datetime(2012, 1, 1) - EPOCH).total_seconds())
MANIFEST = ROOT / "metadata/zenodo-25014052-validation.json"


def station_coordinates(v):
    st = v["station"]
    require(st["dimensions"] == ["station_name", "unit_char_len"], "station axis changed")
    n, w = st["shape"]
    raw = st["text_bytes"]
    require(len(raw) == n*w, "station label length mismatch")
    codes = tuple(raw[i:i+w].decode("ascii").strip(" \0") for i in range(0, len(raw), w))
    require(len(set(codes)) == n and all(codes), "duplicate or blank station codes")
    require(v["crs"]["attrs"].get("epsg_code") == "EPSG:4326", "unexpected CRS")
    for k, unit in (("latitude", "degrees_north"), ("longitude", "degrees_east")):
        require(v[k]["dimensions"] == ["station_name"] and v[k]["shape"] == (n,)
                and v[k]["attrs"]["units"] == unit and np.isfinite(v[k]["data"]).all(),
                "invalid coordinate axis")
    return codes, {c: (float(la), float(lo)) for c, la, lo in
                   zip(codes, v["latitude"]["data"], v["longitude"]["data"])}


def aligned_time(v, m, codes):
    t = v["time"]
    require(t["attrs"]["units"] == "days since 1970-01-01 00:00:00", "unexpected time origin")
    require(t["attrs"].get("calendar", "standard") == "standard", "unexpected calendar")
    if t["dimensions"] == ["time"]:
        require(m["dimensions"] == ["time", "station_name"], "mismatched grid axes")
        require(t["shape"] == (m["shape"][0],) and m["shape"][1] == len(codes), "grid shape")
        require(np.isfinite(t["data"]).all() and np.all(np.diff(t["data"]) > 0), "invalid time grid")
        times = np.broadcast_to(t["data"][:, None], m["shape"])
        stations = np.broadcast_to(np.array(codes)[None, :], m["shape"])
    else:
        require(t["dimensions"] == m["dimensions"] == ["station_name", "obs"]
                and t["shape"] == m["shape"] and m["shape"][0] == len(codes), "observation axes differ")
        times = t["data"]
        stations = np.broadcast_to(np.array(codes)[:, None], m["shape"])
        require(all(np.all(np.diff(row[np.isfinite(row)]) > 0) for row in times), "unordered station observations")
    seconds = times * 86400
    valid = np.isfinite(seconds)
    require(np.all(np.abs(seconds[valid] - np.rint(seconds[valid])) <= 1e-4), "time labels not second-aligned")
    return np.where(valid, np.rint(seconds), np.nan), stations


def keyset(seconds, stations, mask):
    require(np.isfinite(seconds[mask]).all(), "selected value missing time")
    rows = [(str(c), int(t)) for c,t in zip(stations[mask], seconds[mask])]
    require(len(rows) == len(set(rows)), "duplicate station/time key")
    return set(rows)


def date_keys(keys):
    return {(c, (EPOCH + timedelta(seconds=t)).date().isoformat()) for c,t in keys}


def mask_counts(m, q):
    require(m["dimensions"] == q["dimensions"] and m["shape"] == q["shape"], "misaligned quality flag")
    require(q["attrs"].get("flag_values") == [1,9] and q["attrs"].get("flag_meanings") == "good_value missing_value",
            "unknown flag meaning")
    flags = q["data"]
    require(np.isin(flags, [1,9]).all(), "unknown or missing flag")
    finite = ~m["mask"]
    conflict = m["mask"] & (flags == 1)
    fill = np.atleast_1d(m["attrs"].get("_FillValue", []))
    missing = np.atleast_1d(m["attrs"].get("missing_value", []))
    return finite, conflict, {
        "finite_cells": int(finite.sum()), "missing_cells":int(m["mask"].sum()),
        "missing_flagged_good":int(conflict.sum()),
        "conflicts_equal_declared_fill":int((conflict & np.isin(m["raw"],fill)).sum()),
        "conflicts_equal_declared_missing":int((conflict & np.isin(m["raw"],missing)).sum()),
        "finite_flagged_missing":int((finite & (flags == 9)).sum()),
        "screenable_flag1_finite_cells":int((finite & (flags == 1)).sum()),
    }


def compare_coordinates(a,b):
    common = set(a) & set(b)
    matches = {c for c in common if np.allclose(a[c], b[c], atol=1e-5, rtol=0)}
    # Count different-code spatial matches but never construct or apply a remapping.
    candidates = {c: [d for d in b if d != c and np.allclose(a[c], b[d], atol=1e-5, rtol=0)]
                  for c in common-matches}
    unique = {c: ds[0] for c,ds in candidates.items() if len(ds)==1}
    return matches, {"common_station_codes":len(common), "same_code_coordinate_agreements":len(matches),
                     "same_code_coordinate_disagreements":len(common-matches),
                     "disagreeing_codes_with_unique_other_code_coordinate_match":len(unique),
                     "unique_other_code_targets":len(set(unique.values()))}


def audit(directory):
    manifest = json.loads(MANIFEST.read_text())
    selected = {x["file"]:x for x in manifest["file_index"] if Path(x["file"]).name.startswith("DECOMAR_")}
    require(len(selected)==8, "DECOMAR inventory changed")
    archives = {x["name"]:x for x in manifest["archives"]}
    records, internal = [], {}
    for archive in sorted({p.split("/")[0]+".zip" for p in selected}):
        f = Path(directory)/archive
        require(hashlib.sha256(f.read_bytes()).hexdigest()==archives[archive]["sha256"], "pinned archive changed")
        with zipfile.ZipFile(f) as z, tempfile.TemporaryDirectory() as tmp:
            for path,prior in sorted(selected.items()):
                if not path.startswith(archive[:-4]+"/"): continue
                b=z.read(path)
                require(hashlib.sha256(b).hexdigest()==prior["sha256"], "pinned member changed")
                p=Path(tmp)/"member.nc";p.write_bytes(b);v=read(p)["variables"]
                prior_m,=prior["measurements"]
                name=prior_m["name"];m=v[name];q=v[name+"_qc"]
                require(m["attrs"].get("units")==prior_m["units"], "measurement units changed")
                codes, geo=station_coordinates(v)
                times, stations=aligned_time(v,m,codes)
                finite, conflict, counts=mask_counts(m,q)
                require(counts["finite_cells"]==prior_m["nonmissing_finite_cells"] and
                        counts["missing_cells"]==prior_m["missing_cells"],"prior mask count changed")
                valid_keys=keyset(times,stations,finite);bad_keys=keyset(times,stations,conflict)
                dates=date_keys(valid_keys);late={k for k in valid_keys if k[1]>=CUTOFF}
                record={"member":path,"sha256":prior["sha256"],"parameter":name,"units":m["attrs"]["units"],
                        "measurement_dimensions":m["dimensions"],"shape":list(m["shape"]),
                        "time_dimensions":v["time"]["dimensions"],"station_count":len(codes),
                        "numeric_depth_available":"depth" in v,"source_calendar_declared":v["time"]["attrs"].get("calendar"),
                        "finite_date_span":[min(d for _,d in dates),max(d for _,d in dates)],
                        "distinct_finite_dates":len({d for _,d in dates}),
                        "source_time_labels_at_midnight":int((finite & (times%86400==0)).sum()),
                        "source_time_labels_not_midnight":int((finite & (times%86400!=0)).sum()),
                        "finite_cells_after_2011":len(late),"dates_after_2011":sorted({d for _,d in date_keys(late)}),
                        "conflicts_by_calendar_date":dict(sorted(Counter(d for _,d in date_keys(bad_keys)).items())),
                        "conflicts_unique_station_codes":len({c for c,_ in bad_keys}),
                        **counts,"independent_original_match":False,"production_approved":False}
                require(len(date_keys(bad_keys))==len(bad_keys), "conflict date count loses repeated keys")
                internal[Path(path).stem]=(geo,valid_keys,bad_keys,late)
                records.append(record)
    require(len(records)==8, "incomplete DECOMAR inventory")
    pairs=[]
    for a,b in combinations(sorted(internal),2):
        ca,ka,ma,la=internal[a];cb,kb,mb,lb=internal[b]
        spatial,comp=compare_coordinates(ca,cb)
        exact=ka&kb
        days=date_keys(ka)&date_keys(kb)
        pairs.append({"a":a,"b":b,**comp,
            "common_exact_source_time_and_station_keys":len(exact),
            "common_exact_keys_with_same_code_coordinate_agreement":sum(c in spatial for c,_ in exact),
            "common_calendar_date_station_labels_only":len(days),
            "common_calendar_date_station_labels_with_coordinate_agreement":sum(c in spatial for c,_ in days),
            "common_exact_time_station_keys_after_2011":len(la&lb),
            "shared_missing_flag1_exact_keys":len(ma&mb)})
    summary={"members":len(records),"coordinate_member_pairs":len(pairs),
             "pairs_with_same_code_coordinate_disagreements":sum(x["same_code_coordinate_disagreements"]>0 for x in pairs),
             "finite_cells":sum(x["finite_cells"] for x in records),"missing_cells":sum(x["missing_cells"] for x in records),
             "missing_flagged_good":sum(x["missing_flagged_good"] for x in records),
             "conflicts_equal_declared_fill":sum(x["conflicts_equal_declared_fill"] for x in records),
             "finite_flagged_missing":sum(x["finite_flagged_missing"] for x in records),
             "finite_cells_after_2011":sum(x["finite_cells_after_2011"] for x in records),
             "distinct_conflict_station_time_keys_across_members":len(set().union(*(row[2] for row in internal.values()))),
             "independently_matched_members":0}
    return {"reviewed_on":"2026-12-31","doi":manifest["version_doi"],
            "scope":"Pinned internal diagnostics and source-label comparisons only. No raw or derived measurement values; no station remapping or sampling depth inference.",
            "summary":summary,"members":records,"pair_screens":pairs,
            "original_payload_obtained":False,"production_approved":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(audit(args.archive_dir),indent=2,ensure_ascii=False)+"\n")

if __name__=="__main__":
    main()
