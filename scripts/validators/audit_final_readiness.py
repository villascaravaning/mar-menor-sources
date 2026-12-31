"""Offline cross-manifest review. Output only diagnostic metadata, never observations."""
import argparse
import calendar
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path

from .validate_sources import index, require, validate_repository

DOI = "10.5281/zenodo.25014052"
SOURCE = "historical-integrated-24086446"

# Planned queues, not a declaration of approval or relative scientific importance.
FIRST = {SOURCE, "csic-sgd-general", "canal-dashboard", "canal-ctd",
         "canal-imida-nutrients", "miteco-buoys", "imida-siam",
         "aemet-opendata", "chs-piezometry-series", "chs-coastal-groundwater",
         "chs-saih", "chs-albujon-2025", "chs-piezometry"}
CATEGORY_ACTIONS = {
    "historical_science": "Pin the exact member/version, verify variable methods, source licence, coordinates, flags, time, depth and independently scoped quality.",
    "regional_monitoring": "Obtain authoritative dated observation product and update cadence; distinguish measured values, derived summaries and report dates.",
    "hydrology": "Obtain station IDs, exact coordinates, catchment definitions, units and authorized series; keep inflows and groundwater distinct from lagoon observations.",
    "meteorology": "Confirm authorized station/product access, time zone and complete intervals; separate models/reanalysis from observations.",
    "legislation": "Verify official document identifier, original/consolidated distinction and relevant status/date; link rather than infer legal applicability.",
    "restoration": "Verify exact project ID, dated stage and official source; separate plans from physical completion and expenditure.",
    "research": "Validate exact bibliographic record and licence/field scope; exclude full text or abstracts unless separately cleared.",
    "economy_funding": "Verify project identifiers, local scope, dates and event types; keep awarded, contracted, paid and executed amounts separate.",
    "biodiversity": "Verify taxonomy, sampling effort, dataset licence and sensitive records; no precise sensitive sites or inferred abundance.",
    "agriculture": "Verify product vintage, spatial boundary, crop/area definitions and rights; exclude ownership or identifying personal data.",
    "satellite_marine": "Verify product mask, model/observation kind, timing, resolution, licence and local scientific fitness; do not infer lagoon coverage.",
}
SPECIAL = {
    SOURCE: "First resolve exact member-level use/attribution, station/depth methods and QC; private candidates below remain isolated. Confirm catchment and local time separately.",
    "csic-sgd-general": "Resolve water type, depth, coordinate datum and method for 136 strict-lagoon candidate rows; do not pool all 272 workbook rows.",
    "canal-dashboard": "Request authorized machine-readable current observations with observation timestamps and station/depth/units/flags; report index is not payload.",
    "canal-ctd": "Request dated CTD series beyond CKAN's verified 2024-07-18 endpoint, official aggregation and QC.",
    "canal-imida-nutrients": "Request IMIDA station-level nutrient data and LOD/censoring policy; report index not measurement.",
    "miteco-buoys": "Ask for BELICH machine-readable station data, deployment IDs, cadence, source licence and dates; report cover is not data payload.",
    "imida-siam": "Confirm full catchment polygon, station class/time zone, missing-hour/zero convention and current authorized endpoint.",
    "aemet-opendata": "Obtain authorized API key via owner-controlled secret and official station selection; do not request credentials in chat.",
    "open-meteo-historical": "Retry documented API on approved runner later; validate product terms and label model vs station observations.",
    "chs-piezometry-series": "Resolve station-specific public series route; prior bounded public requests returned 404.",
    "chs-coastal-groundwater": "Resolve authorized numeric endpoint and hydrogeological scope; map is not series.",
    "chs-saih": "Confirm exact official time-series route, gauge units and day/hour boundaries; no derived mass loads.",
    "chs-albujon-2025": "Request ALB1 concentration/flow with compatible timing and QC; no mass load until paired coverage validated.",
    "chs-piezometry": "Request series for verified stations, datum, level definition and use terms; map links alone insufficient.",
    "zenodo-nitrate-14865102": "Resolve raster units, Ebro/Segura wording and groundwater scope; 0 numeric pixels in water polygon.",
    "upct-current-model": "Decode actual model times, not filenames; verify staggered-grid rotation, masks, vertical transformations, skill and rights.",
    "emodnet-bathymetry": "Resolve rendered zero codes, NoData/land mask, datum and local survey coverage; no valid depth established.",
    "portuscopia": "Identify observed lagoon-relevant station vs coastal wave/model products; no numeric payload verified.",
    "socib-data": "Confirm authorized product access, station/location and data rights; no credential storage in repo.",
    "csic-sgd-microbial-supplement": "Resolve NC-ND rights for exact supplementary content; no public adaptations before clearance.",
    "zenodo-sediment-carbon-23170105": "Resolve documented 406 via publisher-authorized access; inspect exact workbook before any reuse.",
    "gbif-seahorse": "Resolve sampling-method break, NC scope, privacy and precise sensitive localities; no inferred population trend.",
    "sigpac-mapa-fega": "Confirm appropriate polygon, year, official land-use categories and reusable non-personal aggregate.",
    "placsp-open-data": "Use contract IDs, award vs execution vs payment distinctions; do not sum overlapping contract notices.",
    "bdns-api": "Use verified grant/event IDs and omit personal data; do not equate grant awards with actual payments.",
}


def source_queue(root):
    validate_repository(root)
    def read(rel): return json.loads((root / rel).read_text())
    s = index(read("data/kilderegister.json")["sources"], "register")
    d = index(read("metadata/source-diagnostics.json")["source_results"], "diagnostics")
    l = index(read("metadata/source-licenses.json")["licenses"], "licenses")
    rows = []
    for sid, source in s.items():
        diag, lic = d[sid], l[sid]
        category, status = source["category"], source["approval_status"]
        require(category in CATEGORY_ACTIONS, f"unknown category: {category}")
        priority = ("P0_reference" if status == "approved" else
                    "P1_core" if sid in FIRST or sid.startswith("upct-l4-") else
                    "P3_link_only" if status == "link_only" else "P2_extended")
        action = SPECIAL.get(sid, CATEGORY_ACTIONS[category])
        if sid.startswith("upct-l4-"):
            action = ("Request exact aggregation, depth/units, sign, duplicate/conflict policy and metadata; "
                      + ("this CKAN mirror matched earlier CSV rows; " if sid not in {"upct-l4-pe","upct-l4-cdom"}
                         else "no matching CKAN mirror established for this specific product; ")
                      + "historic only, no current inference.")
        elif sid.startswith("upct-l2"):
            action = "Resolve epoch-zero, nonmonotone/duplicate times, calendar, measurement endpoint and licenced use."
        elif sid.startswith("upct-l1"):
            action = "Request documented authorized raw access; catalog visibility alone does not grant use."
        if status == "approved":
            ev = source["validation_evidence"]
            require(ev["approval_scope_type"] == "manual_reference_snapshot", "unexpected new approval; review policy first")
            action = "Preserve exact approved one-record field allowlist; review changed payload or scope separately."
        rows.append({"source_id":sid,"category":category,"priority":priority,"approval_status":status,
                     "technical_status":source["technical_status"],"source_url":source["source_url"],
                     "license":lic["license"],"license_url":lic["license_url"],
                     "rights":{"automated_access":lic["automated_access"],"redistribution":lic["redistribution"],"modification":lic["modification"]},
                     "blockers":diag["blockers"],"diagnostic_actions":diag["actions"],
                     "next_action":action, "allowed_mode":("manual_reference_only" if status=="approved" else "link_only" if status=="link_only" else "review_only_no_values")})
    return {"scope":"Offline consolidation of existing evidence; priority is project sequence, not approval. No new endpoint tests or external permissions.",
            "source_count":len(rows),"priority_counts":dict(Counter(r["priority"] for r in rows)),
            "blocker_counts":dict(Counter(b for r in rows for b in r["blockers"])),
            "approval_counts":dict(Counter(r["approval_status"] for r in rows)), "sources":rows}


def month_key(s):
    require(isinstance(s,str) and re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])",s) is not None, "invalid calendar month")
    year, month = map(int,s.split("-"))
    date(year,month,1)
    return year,month


def month_range(start,end):
    y,m=month_key(start); y2,m2=month_key(end)
    require((y,m)<=(y2,m2),"reversed interval")
    while (y,m)<=(y2,m2):
        yield f"{y:04d}-{m:02d}"
        y,m=(y+1,1) if m==12 else (y,m+1)


def select_period(records, start, end):
    """Select existing calendar labels only; application integration must preserve gaps."""
    require(month_key(start)<=month_key(end), "reversed interval")
    return [dict(row) for row in records if start<=row["month"]<=end]


def inspect_records(records,key_fields,count_field,value_field, *, full_hour=False):
    require(isinstance(records,list) and records,"empty candidate")
    ids=set(); by_series={}; count=0
    for row in records:
        require(set(row)==set(key_fields)|{"month",count_field,value_field},"unexpected candidate row fields")
        y,m=month_key(row["month"])
        require(type(row[count_field]) is int and row[count_field]>0,"invalid sample count")
        require(type(row[value_field]) in (int,float) and math.isfinite(row[value_field]),"nonfinite/non-numeric value")
        if full_hour:
            require(row[count_field]==calendar.monthrange(y,m)[1]*24,"incomplete source-labelled hourly month")
            require(row[value_field]>=0,"negative accumulated precipitation")
        series=tuple(row[k] for k in key_fields)
        require(all((isinstance(v,str) and v) or type(v) in (int,float) and math.isfinite(v) for v in series),"invalid series key")
        ident=series+(row["month"],)
        require(ident not in ids,"duplicate series month")
        ids.add(ident);by_series.setdefault(series,set()).add(row["month"]);count+=row[count_field]
    # Count missing month labels strictly between each series' first and last observed labels.
    # This is not a classification of all months as expected sampling months.
    interior=sum(len(set(month_range(min(ms),max(ms)))-ms) for ms in by_series.values())
    start=min(k[-1] for k in ids);end=max(k[-1] for k in ids)
    # Verify a period selection returns only existing labels and never fills gaps.
    selected=select_period(records,start,end)
    require(selected==records,"period selection loss")
    sample_year=select_period(records,"2023-01","2023-12")
    require(len(sample_year)==sum(1 for identifier in ids if identifier[-1].startswith("2023-")),
            "period selection count mismatch")
    require(not select_period(records,"1900-01","1900-12"),"unexpected labels before source scope")
    return {"records":len(ids),"input_cells":count,"series_count":len(by_series),"first_month":start,
            "last_month":end,"interior_absent_series_month_labels":interior,"unique_series_month_keys":True,
            "finite_numeric_and_positive_counts":True,"no_imputation":True,"test_period_2023_records":len(sample_year)}


def candidate_audit(root, private):
    def read(rel): return json.loads((root / "metadata" / rel).read_text())
    def load(name):
        x=json.loads((private/name).read_text())
        require(x["status"]=="private_candidate_not_approved" and x.get("production_approved",False) is False,"private candidate must not be approved")
        if "source_doi" in x: require(x["source_doi"]==DOI,"wrong candidate DOI")
        return x
    pinned={f["file"]:f["sha256"] for f in read("zenodo-25014052-validation.json")["file_index"]}
    output=[]
    def add(product_id,unit,member,sha,records,keys,count_field,value_field,expected_count,expected_input,gate, *, full_hour=False):
        require(pinned.get(member)==sha and re.fullmatch(r"[a-f0-9]{64}",sha),"candidate member hash mismatch")
        stats=inspect_records(records,keys,count_field,value_field,full_hour=full_hour)
        require(stats["records"]==expected_count and stats["input_cells"]==expected_input,"candidate audit totals mismatch")
        output.append({"product_id":product_id,"source_id":SOURCE,"source_doi":DOI,"source_member":member,
                       "member_sha256":sha,"unit":unit,"display_mode":"private_historical_candidate_only",
                       "gate":gate,**stats})
    temp=load("belich-temperature-candidate.json")
    t=read("temperature-salinity-audit.json")["historical"]["local_temperature_preview_summary"]
    require(temp["unit"]=="degree_Celsius" and temp["nominal_depth_m"]==4,"temperature metadata changed")
    add("belich_temperature","degree_Celsius",temp["source_member"],temp["member_sha256"],temp["records"],
        ["station_slot"],"sample_count","sample_mean_celsius",t["monthly_station_slot_records"],t["input_samples"],
        "Confirm station mappings, source depth and upstream attribution; sample means not lagoon means.")
    w=read("water-quality-audit.json")
    wm={p["parameter"]:p for p in w["private_candidate_summaries"]}
    for p in load("water-quality-candidate.json")["products"]:
        x=wm.pop(p["parameter"]);require(p["source_doi"]==DOI and x["source_member"]==p["source_member"],"water quality member mismatch")
        require(p["unit"]=={"oxygen":"mg/l","oxygen_saturation":"%","chlorophyll":"mg m-3"}[p["parameter"]],"water quality unit mismatch")
        add(p["parameter"],p["unit"],p["source_member"],p["member_sha256"],p["records"],["station_slot","file_depth_m"],"sample_count","sample_mean",
            x["monthly_station_depth_records"],x["input_samples"],"Separate oxygen and saturation; verify depth, sampling and lab/fluorescence distinction.")
    require(not wm,"missing water quality products")
    nm={p["parameter"]:p for p in read("nutrient-audit.json")["private_candidate_summaries"]}
    for p in load("nutrient-candidate.json")["products"]:
        x=nm.pop(p["parameter"]);require(p["unit"]=="umol L-1" and p["nominal_file_depth_m"]==4,"nutrient metadata mismatch")
        add(p["parameter"],p["unit"],p["source_member"],p["sha256"],p["records"],["station_slot"],"sample_count","sample_mean",
            x["monthly_records"],x["input_samples"],"Verify depth, analytical method, censoring/LOD, source precision and attribution; no nutrient load.")
    require(not nm,"missing nutrient products")
    om={p["parameter"]:p for p in read("oceanography-audit.json")["private_candidate_summaries"]}
    for p in load("oceanography-candidate.json")["products"]:
        x=om.pop(p["parameter"]);require(x["member"]==p["source_member"],"oceanography member mismatch")
        ph=p["parameter"]=="pH_total_scale_source_label"
        add(p["parameter"],"pH (source total-scale label)" if ph else "S/m",p["source_member"],p["member_sha256"],p["records"],
            ["station_slot","source_depth_label_m"],"sample_count","sample_median_pH" if ph else "arithmetic_sample_mean_S_m",
            x["monthly_records"],x["input_samples"],"Confirm pH scale/QC and instrument change; conductivity raw vs 25°C not independent observations.")
    require(not om,"missing oceanography products")
    h=read("hydrometeorology-audit.json"); rain=load("rain-candidate.json"); member="Hydrology/PR/SIAM_PR.nc"
    stations=rain["stations"]; ids=[s["station_code"] for s in stations]
    require(len(set(ids))==len(ids) and set(ids)==set(h["rain_station_documentation"]["inside_catchment"]["station_codes"]),"rain station scope mismatch")
    rows=[dict(r,station_code=s["station_code"]) for s in stations for r in s["records"]]
    hfile=next(f for f in h["files"] if f["file"]==member)
    add("siam_precipitation","mm",member,hfile["sha256"],rows,["station_code"],"hour_count","precipitation_sum_mm",
        h["private_candidate_summary"]["complete_station_months"],h["private_candidate_summary"]["hourly_inputs"],
        "Full nominal source-labelled hours, not timezone-confirmed; independent complete catchment geometry unresolved.",full_hour=True)
    require(len(output)==13 and len({p["product_id"] for p in output})==13,"candidate inventory incomplete or duplicate")
    # Earlier aggregate remains as diagnostic evidence only. Do not treat it as usable.
    crosscheck=root/"metadata/priority-four-audit.json"
    if crosscheck.exists():
        a=json.loads(crosscheck.read_text())
        if a["results"]["oxygen_saturation"]["decision"].startswith("quarantine"):
            item=next(p for p in output if p["product_id"]=="oxygen_saturation")
            item["display_mode"]="quarantined_original_required"
            item["gate"]="Earlier Zenodo-derived private candidate is superseded; exact time/depth mismatch with upstream QC workbook confirmed. Never display. See metadata/priority-four-audit.json."
    smlg=root/"metadata/smlg-upstream-audit.json"
    if smlg.exists():
        a=json.loads(smlg.read_text())
        for variable,product in (("COND","conductivity"),("COND_25C","conductivity_normalized_25C")):
            require(a["members"][variable]["decision"].startswith("quarantine"),"conductivity quarantine evidence changed")
            item=next(p for p in output if p["product_id"]==product)
            item["display_mode"]="quarantined_original_required"
            item["gate"]="Earlier Zenodo-derived private candidate has confirmed time/depth mismatch; never display. Original QC workbook candidate remains private. See metadata/smlg-upstream-audit.json."
    return {"scope":"Private artifact structure, member SHA linkage, totals and label coverage only; no recalculation or scientific approval. No values/coordinates/station IDs exported.",
            "products":output,"product_count":len(output),"records":sum(p["records"] for p in output),
            "input_cells":sum(p["input_cells"] for p in output),
            "counts_overlap":True,"production_approved":False}


def display_policy(root,queue):
    reg=index(json.loads((root/"data/kilderegister.json").read_text())["sources"],"register")
    refs=[]
    for row in queue["sources"]:
        if row["allowed_mode"]=="manual_reference_only":
            s=reg[row["source_id"]]; ev=s["validation_evidence"]
            refs.append({"source_id":row["source_id"],"payload_url":ev["payload_url"],"payload_sha256":ev["sha256"],
                         "allowed_fields":ev["allowed_fields"],"scope":ev["approved_scope"],"reference_only":True})
    return {"status":"integration_preflight_only","source_register":"data/kilderegister.json",
            "approved_manual_reference_scopes":refs,"approved_measurement_products":[],
            "current_dashboard":{"temperature":"not_verified","oxygen":"not_verified","transparency":"not_verified","precipitation":"not_verified"},
            "historical_graphs":{"approved_series":[],"period_selection":"filter existing approved labels only; preserve missing intervals; no extrapolation/interpolation"},
            "map":{"approved_station_products":[],"approved_environmental_layers":[],"note":"No map geometry cleared here."},
            "other_modules":{"law":"approved manual reference scope or official links; no interpretation/validity claim",
                             "research":"approved manual reference scope or original links","restoration":"original links only",
                             "agriculture":"original links only","hydrology":"original links only","biodiversity":"original links only","funding":"original links only"},
            "export_ui":False,"access_control_claim":False,"automation_enabled":False,"website_published":False,
            "note":"No download button is a UI decision, not an assurance against copying publicly delivered data. Third-party licence rights are preserved."}


def main():
    p=argparse.ArgumentParser();p.add_argument("--private-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    args=p.parse_args();root=Path(__file__).resolve().parents[2]
    queue=source_queue(root);candidates=candidate_audit(root,args.private_dir)
    report={"reviewed_on":"2026-12-31","source_review":queue,"candidate_review":candidates,"display_policy":display_policy(root,queue)}
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"PASS: {queue['source_count']} source scopes, {candidates['product_count']} private candidates, {candidates['records']} private summary records; no approval")
if __name__=="__main__":main()
