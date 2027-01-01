"""Reviewed measurement-period metadata only: no observations or implied coverage."""
import argparse
from datetime import date
import json
from pathlib import Path
from scripts.processors.build_portal_feed import encode, require, safe_url

REVIEW = '2027-01-01'
ARCHIVE = 'https://zenodo.org/records/25014052'
DESCRIPTOR = 'https://doi.org/10.1038/s41597-026-09151-6'
REPORT = 'https://canalmarmenor.carm.es/wp-content/uploads/informe_cdg_10_12_2026_revisado_director-copia.pdf'
# Dates are programme month bounds, actual source date-label bounds, or a campaign
# date. These must not be interpreted as continuous coverage.
ROWS = (
    ('eurogel','EUROGEL','historical-integrated-24086446','2003-01','2004-12','programme_months','original_export',DESCRIPTOR,'eurogel-upstream-review.md'),
    ('csic-sgd','CSIC · SGD','csic-sgd-general','2021-03-10','2022-05-10','sample_labels','station_time_qc','https://zenodo.org/records/17045205','csic-sgd-study-scope-review.md'),
    ('smartlagoon','SMARTLAGOON','historical-integrated-24086446','2022-10-14','2024-06-15','deployment','calibration_time','https://doi.org/10.5281/zenodo.14959846','first-environmental-product-gate.md'),
    ('imida-ctd','IMIDA · CTD','canal-ctd','2026-12-02','2026-12-02','campaign','report_only',REPORT,'current-monitoring-review.md'),
)
PARAMETERS = (
    ('temperature','2017-03-22'),('salinity','2017-03-22'),('oxygen','2017-03-22'),
    ('turbidity','2017-03-22'),('transparency','2016-08-08'),('chlorophyll','2017-05-19'),
)

def project(registry):
    sources = {s['source_id']:s for s in registry['sources']}
    rows = []
    def add(id,label,sid,start,end,basis,blocker,evidence,review):
        source = sources.get(sid)
        require(source is not None, 'monitoring source missing')
        expected = 'link_only' if sid == 'canal-ctd' else 'conditional'
        require(source['approval_status'] == expected, 'monitoring source scope changed')
        require(safe_url(source['source_url']) and safe_url(evidence), 'invalid monitoring link')
        require(len(start)==len(end) and len(start) in (7,10), 'period precision changed')
        for d in (start,end):
            date.fromisoformat(d+'-01' if len(d)==7 else d)
        require(start<=end<=REVIEW, 'invalid monitoring period')
        rows.append(dict(id=id,label=label,source_id=sid,source_status=expected,
                         start=start,end=end,date_basis=basis,blocker=blocker,
                         source_link=evidence,registered_link=source['source_url'],
                         review_link='https://github.com/villascaravaning/mar-menor-sources/blob/main/metadata/'+review))
    for row in ROWS: add(*row)
    for param,start in PARAMETERS:
        sid='upct-l4-'+param
        require(sid in sources, 'L4 source missing')
        add('l4-'+param,'UPCT L4 · '+param,sid,start,'2024-07-18','sample_labels',
            'aggregation_units' if param!='transparency' else 'transparency_sign',sources[sid]['source_url'],'current-monitoring-review.md')
    require(len({r['id'] for r in rows})==len(rows),'duplicate monitoring reference')
    return dict(schema_version=1,kind='monitoring_period_references_only',
                source_registry_blob_sha=registry['source_registry_blob_sha'],
                reviewed_on=REVIEW,references=sorted(rows,key=lambda r:(r['start'],r['id'])))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    args=parser.parse_args(); portal=args.root/'data/portal'
    registry=json.loads((portal/'kilderegister.json').read_text())
    (portal/'monitoring_references.json').write_text(encode(project(registry)),encoding='utf-8')
if __name__=='__main__':main()
