"""Private pinned workbook screen; emits only counts, not measured values or locations."""
import argparse
from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import zipfile
from scripts.validators.audit_environmental_candidates import (
    CSIC_MEMBERS, CSIC_SHA, sha, inventory, check_file, open_workbook,
    spatial_classes, exact_lagoon, date_value, finite,
)
from scripts.validators.validate_sources import require

STUDY = 'Rodriguez-Puig et al. (2025)'
METHOD = 'https://doi.org/10.1016/j.jhydrol.2025.133616'
CROSS = 'Romano-Gude et al. (2025)'
MONITORING = {'L2','L11','L13','L17'}
VARIABLES = ('TEMP','SAL','DO_mgL')

def study_labels(row):
    value = row['Study']
    require(isinstance(value, str) and value, 'missing study label')
    return {s.strip() for s in value.split(';')}

def surface_screen(rows, classes):
    require(len(rows) == len(classes), 'geometry result count mismatch')
    depth = [r for r,c in zip(rows,classes) if exact_lagoon(r,c,True)]
    scoped = [r for r in depth if STUDY in study_labels(r)]
    surface = [r for r in scoped if r['Sampling_depth'] == 0.5]
    require(surface, 'empty documented surface scope')
    by_station = defaultdict(list)
    for r in surface:
        require(isinstance(r['Station'],str) and r['Station'], 'missing station label')
        by_station[r['Station']].append(r)
    repeats = Counter((r['Station'],date_value(r['Day'])) for r in surface)
    def counts(seq):
        return {k:{'numeric':sum(finite(r[k]) for r in seq),
                   'missing':sum(r[k] in (None,'') for r in seq),
                   'other':sum(not finite(r[k]) and r[k] not in (None,'') for r in seq)} for k in VARIABLES}
    coords_per = Counter(len({(r['Lat'],r['Lon']) for r in s}) for s in by_station.values())
    monitoring = [r for r in surface if r['Station'] in MONITORING]
    return {'strict_documented_depth_rows':len(depth),'primary_study_rows':len(scoped),
            'surface_half_metre_rows':len(surface),'surface_station_labels':len(by_station),
            'surface_sample_days':len({date_value(r['Day']) for r in surface}),
            'surface_start':str(min(date_value(r['Day']) for r in surface)),
            'surface_end':str(max(date_value(r['Day']) for r in surface)),
            'surface_also_microbiology_study_rows':sum(CROSS in study_labels(r) for r in surface),
            'surface_numeric_cells_by_parameter':counts(surface),
            'monitoring_station_surface_rows':len(monitoring),
            'monitoring_station_surface_cells':counts(monitoring),
            'repeated_station_day_keys':sum(n-1 for n in repeats.values()),
            'distinct_coordinate_pairs_per_station_label_distribution':{str(k):v for k,v in sorted(coords_per.items())},
            'unresolved': ['source coordinate datum', 'station position convention for repeated campaigns',
                           'calibration and campaign quality/exclusion policy', 'exact source day/time convention'],
            'approved':False}

def audit(raw,meta,geometry):
    require(sha(raw)==CSIC_SHA,'pinned CSIC ZIP differs')
    pub=inventory(meta,17045205,CSIC_MEMBERS)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(set(z.namelist())==set(CSIC_MEMBERS) and z.testzip() is None,'ZIP inventory changed')
        for name,(size,md5) in CSIC_MEMBERS.items():check_file(z.read(name),size,md5)
        book=z.read('Mar_Menor_SGD_general_database.xlsx')
    w=open_workbook(book)
    try:
        sheet=w['Data'];require(sheet.max_row*sheet.max_column<=1_000_000,'worksheet too large')
        it=sheet.iter_rows(values_only=True);heads=[v.strip() for v in next(it)]
        require(len(heads)==len(set(heads)),'duplicate headers')
        rows=[dict(zip(heads,r)) for r in it if any(x is not None for x in r)]
        spatial=spatial_classes(rows,geometry)
        result=surface_screen(rows,spatial['classes'])
    finally:w.close()
    return {'schema_version':1,'reviewed_on':'2027-01-01','source_id':'csic-sgd-general',
            'source_archive_sha256':sha(raw),'publisher_version_doi':pub['version_doi'],
            'publisher_rights':pub['rights_identifier'],'geometry_archive_sha256':spatial['geometry_sha256'],
            'method_reference':METHOD,'secondary_method_reference':'https://doi.org/10.1111/mec.70201',
            'geographic_assumption':'Decimal degree coordinates provisionally treated as WGS84; not verified datum.',
            'method_scope':'Primary article section 2.4 documents 0.5 m surface sampling and in-situ multiparameter probe; workbook Study field links scope.',
            'result':result,'release_policy':'Counts only; no measurements, sample IDs or coordinates; approval remains empty.'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--csic-zip',type=Path,required=True);p.add_argument('--metadata',type=Path,required=True);p.add_argument('--geometry',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.csic_zip.read_bytes(),a.metadata.read_bytes(),a.geometry),indent=2,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
