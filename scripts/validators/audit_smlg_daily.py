"""Audit upstream v1.0.1 daily and hourly files, returning diagnostic counts only."""
import argparse
from collections import Counter
import csv
from datetime import datetime, date
import json
import math
from pathlib import Path
import zipfile
from .audit_priority_four import git_blob, sha, UPSTREAM_DOI, BLOB
from .audit_smlg_v2 import rows_by_time, val
from .validate_sources import require

ROOT=Path(__file__).resolve().parents[2]
START=date(2022,10,14)
END=date(2024,6,15)
# Separate nominal depths and statistics; do not identify columns merely by
# repeated daily header or merge minima/maxima with the average.
THERM={f"ThermTemp{i}_Avg":(j,d) for i,(j,d) in enumerate(
    [(12,"0.5 m"),(15,"1.5 m"),(16,"2.0 m"),(17,"2.5 m"),(20,"4.0 m"),(21,"5.0 m")],1)}
OXY={f"O2_conc{i}_{stat}":(36+4*(i-1)+j,d,method)
     for i,d in enumerate(["1.0 m","3.0 m","6.5 m"],1)
     for j,(stat,method) in enumerate([("Avg","Mean"),("Min","Min"),("Max","Max"),("Std","Std Dev")])}
HOURLY=tuple(THERM)+tuple(k for k in OXY if k.endswith("_Avg"))
DAILY=tuple(THERM)+tuple(OXY)
DAILY_FILES={
 "FinalBuoyData--MarMenor_Daily_QC.xlsx":(650401,"66b2fd2222af21e623bd2e17bee4fb3cdad95f61","c7353e76205a0013245a38a144270c350e59f09261f6db0dcde79beea043c726"),
 "FinalBuoyData--MarMenor_Daily.xlsx":(683925,"09a08a85a9dbf0ee72a4d4b3ce5c8b320b9a845d","296d97e336efc5b8875e8cd9099767ffabf1eaa9be3cad6e1cb6c7de03d902be"),
 "BuoyDataBeforeMay7--MarMenorIP_OutputDaily.dat":(124085,"80057e9078b608de0f20e68110837546730dac6e","5f30d044cb58a8a77634884e93fd34681b1d73ba4c46fd4e5d09bbf99c48bc6f"),
 "BuoyDataAfterMay25--MarMenorIP_OutputDaily.dat":(237209,"1e1f2f6f58f6fab79248cc0c2555e9e09670d4fb","5a56e5e7edf16c5684b5138fea83c12597444527873b3b4596301716d223ca72"),
}

def pinned(path,expected):
    raw=path.read_bytes()
    require((len(raw),git_blob(raw),sha(raw))==tuple(expected),"upstream file changed")
    return dict(file=path.name,bytes=len(raw),git_blob_sha1=git_blob(raw),sha256=sha(raw))

def parse_daily(path):
    import openpyxl
    with zipfile.ZipFile(path) as z:require(z.testzip() is None,"workbook CRC failure")
    w=openpyxl.load_workbook(path,data_only=True,read_only=True)
    require(w.sheetnames==["MarMenorIP_OutputDaily.dat"],"daily sheet changed")
    it=iter(w.active.values);first=next(it);next(it);labels=next(it);depths=next(it);stats=next(it);next(it)
    require(first[0]=="TOA5" and first[7]=="OutputDaily" and labels[0]=="TMSTAMP","daily header changed")
    for key,(j,d) in THERM.items():
        require(labels[j]==key and depths[j].strip()==d,"daily thermistor name/depth changed")
    for key,(j,d,method) in OXY.items():
        require(labels[j]==key.rsplit("_",1)[0] and depths[j].strip()==d and stats[j]==method,"daily oxygen header changed")
    columns=[THERM[k][0] if k in THERM else OXY[k][0] for k in DAILY]
    selected=[[row[0],*(row[i] for i in columns)] for row in it]
    rows,details=rows_by_time(["TIMESTAMP",*DAILY],selected)
    counts=Counter(r[0] for r in selected if isinstance(r[0],datetime))
    duplicates=[]
    for t,count in sorted(counts.items()):
        if count>1:
            same=[r[1:] for r in selected if r[0]==t]
            duplicates.append(dict(label=t.isoformat(),rows=count,
                                   identical_selected_raw_fields=all(r==same[0] for r in same)))
    details["duplicate_groups"]=duplicates
    w.close()
    return convert(rows,DAILY),details

def parse_hourly(path):
    import openpyxl
    with zipfile.ZipFile(path) as z:require(z.testzip() is None,"workbook CRC failure")
    w=openpyxl.load_workbook(path,data_only=True,read_only=True);it=iter(w.active.values)
    next(it);labels=next(it);units=next(it);depths=next(it)
    ids=[labels.index(k) for k in HOURLY]
    for k,i in zip(HOURLY,ids):
        require(units[i]==("Deg C" if k in THERM else "mg/l"),"hourly unit changed")
        require(depths[i].strip()==(THERM[k][1] if k in THERM else OXY[k][1]),"hourly depth changed")
    rows,details=rows_by_time(["TIMESTAMP",*HOURLY],([row[0],*(row[i] for i in ids)] for row in it));w.close()
    return convert(rows,HOURLY),details

def convert(rows,keys):
    return {t:{k:val(v) for k,v in zip(keys,row[1:])} for t,row in rows.items()}

def parse_logger(path,keys,table):
    with path.open(encoding="utf-8-sig",newline="") as fp:
        reader=csv.reader(fp);logger=next(reader);headers=next(reader);units=next(reader);methods=next(reader)
        require(logger[0]=="TOA5" and logger[7]==table and len(headers)==len(units)==len(methods),"unexpected logger table")
        ids=[headers.index(k) for k in keys]
        for k,i in zip(keys,ids):
            require(units[i]==("Deg C" if k in THERM else "mg/l") and methods[i]==k.rsplit("_",1)[1],"logger unit or statistic changed")
        rows,details=rows_by_time(headers,reader)
    selected={t:[row[0],*(row[i] for i in ids)] for t,row in rows.items()}
    return convert(selected,keys),details

def screen(left,right,keys):
    """Left is QC. Count every exact common label and preserve missing masks."""
    common=sorted(set(left)&set(right));out={}
    for k in keys:
        stats=Counter()
        for t in common:
            a,b=left[t][k],right[t][k]
            if math.isfinite(a) and math.isfinite(b):
                stats["common_numeric"]+=1
                stats["strict_matches"]+=math.isclose(a,b,abs_tol=1e-6,rel_tol=1e-6)
                stats["exact_matches"]+=a==b
            elif math.isfinite(a):stats["qc_only_numeric_common_label"]+=1
            elif math.isfinite(b):stats["other_only_numeric_common_label"]+=1
            else:stats["both_missing"]+=1
        stats["qc_numeric_outside_common_labels"]=sum(math.isfinite(left[t][k]) for t in set(left)-set(right))
        stats["other_numeric_outside_common_labels"]=sum(math.isfinite(right[t][k]) for t in set(right)-set(left))
        fields=("common_numeric","strict_matches","exact_matches","qc_only_numeric_common_label","other_only_numeric_common_label","both_missing","qc_numeric_outside_common_labels","other_numeric_outside_common_labels")
        out[k]={f:stats[f] for f in fields}
    return dict(exact_common_labels=len(common),columns=out)

def label_screen(rows,keys):
    labels=sorted(rows); times=Counter(t.strftime("%H:%M:%S") for t in labels)
    counts={}
    for k in keys:
        valid=[t for t in labels if math.isfinite(rows[t][k])]
        entry=dict(finite=len(valid),missing=len(labels)-len(valid),
                   before_deployment=sum(t.date()<START for t in valid),
                   after_descriptor_end=sum(t.date()>END for t in valid),
                   inside_source_date_span=sum(START<=t.date()<=END for t in valid),
                   maintenance_gap=sum(date(2023,5,7)<t.date()<date(2023,5,25) for t in valid))
        if k.startswith("O2_conc") and not k.endswith("_Std"):
            entry["above_default_optode_guide_screen"]=sum(rows[t][k]>16 for t in valid)
            entry["negative_screen"]=sum(rows[t][k]<0 for t in valid)
        counts[k]=entry
    return dict(first_label=labels[0].isoformat(),last_label=labels[-1].isoformat(),unique_labels=len(labels),
                unique_calendar_labels=len({t.date() for t in labels}),time_labels=dict(sorted(times.items())),
                columns=counts)

def daily_stats(rows):
    results={}
    for i in range(1,4):
        prefix=f"O2_conc{i}_"
        triples=[(r[prefix+"Min"],r[prefix+"Avg"],r[prefix+"Max"]) for r in rows.values()]
        complete=[t for t in triples if all(math.isfinite(x) for x in t)]
        results[str(i)]={"complete_min_mean_max_triples":len(complete),"min_mean_max_order_conflicts":sum(not (a<=b<=c) for a,b,c in complete)}
    return results

def audit(root):
    root=Path(root);daily=root/"daily";hourly=root/"v2-check"
    pins=[pinned(daily/f,exp) for f,exp in DAILY_FILES.items()]
    qc,qstats=parse_daily(daily/"FinalBuoyData--MarMenor_Daily_QC.xlsx")
    merged,mstats=parse_daily(daily/"FinalBuoyData--MarMenor_Daily.xlsx")
    require(set(qc)==set(merged),"QC and merged daily label sets diverge")
    inv=json.loads((ROOT/"metadata/smlg-v2-upstream-inventory.json").read_text())
    hp=root/"MarMenor_60min_QC.xlsx"
    pins.append(pinned(hp,(9425824,BLOB,"5da0d22159b08f5db393c1cf5f611cd765a6effb05b8a39487c2f73e39c5dfb7")))
    hqc,hstats=parse_hourly(hp)
    daily_comparisons=[];hourly_comparisons=[]
    for phase in ("BuoyDataBeforeMay7","BuoyDataAfterMay25"):
        name="MarMenorIP_Output60min.dat";info=next(f for f in inv["files"] if f["directory"]==phase and f["name"]==name)
        p=hourly/(phase+"--"+name);pins.append(pinned(p,(info["bytes"],info["git_blob_sha1"],info["sha256"])))
        raw,rs=parse_logger(p,HOURLY,"Output60min")
        hourly_comparisons.append(dict(phase=phase,logger_row_screen=rs,comparison=screen(hqc,raw,HOURLY)))
        raw_daily,ds=parse_logger(daily/(phase+"--MarMenorIP_OutputDaily.dat"),DAILY,"OutputDaily")
        daily_comparisons.append(dict(phase=phase,logger_row_screen=ds,comparison=screen(qc,raw_daily,DAILY)))
    # Document only numerical lineage and missingness. No value extraction,
    # correction using calibration equations, or calendar/time-zone inference.
    return dict(reviewed_on="2027-01-01",source_doi=UPSTREAM_DOI,version="v1.0.1",
                inventory=pins,daily_qc_row_screen=qstats,daily_merged_row_screen=mstats,hourly_qc_row_screen=hstats,
                daily_qc_labels=label_screen(qc,DAILY),qc_vs_merged_daily=screen(qc,merged,DAILY),
                daily_logger_comparisons=daily_comparisons,hourly_logger_comparisons=hourly_comparisons,
                daily_oxygen_triple_screen=daily_stats(qc),
                decision="blocked_no_deployment_time_basis_calibration_and_qc_release",
                production_approved=False,public_measurement_products_approved=0)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("upstream_directory",type=Path)
    args=parser.parse_args();print(json.dumps(audit(args.upstream_directory),indent=2,allow_nan=False))
if __name__=="__main__":main()
