"""Read-only validation of exact public projections; private archive checks separate."""
import argparse
import hashlib
import json
from pathlib import Path
from scripts.processors.build_portal_feed import build as build_index, encode, require
from scripts.processors.build_manual_references import build as build_references
from scripts.processors.build_environmental_release import load_approvals
from scripts.processors.build_timeline_references import project as build_timeline

from scripts.processors.build_funding_references import project as build_funding

from scripts.processors.build_research_references import project as build_research
from scripts.processors.build_monitoring_references import project as build_monitoring

MAP_SHA256='2b7cd8467a4759842394e4455cdb9752fa0b7ee321fb78c718db9e097388347d'

def check(root):
    root=Path(root);d=root/'data/portal'
    expected={'environmental_release.json','kilderegister.json','lagoon_map.json','manual_references.json','timeline_references.json','funding_references.json','research_references.json','monitoring_references.json'}
    require({x.name for x in d.iterdir()}==expected,'unexpected public projection file; review required')
    require(all((d/n).is_file() and not (d/n).is_symlink() for n in expected),'invalid projection path')
    # Index builder also checks canonical released observations against exact approval digests.
    index=build_index(root)
    require((d/'kilderegister.json').read_bytes()==encode(index).encode(),'registry differs from reviewed projection')
    refs=build_references(root)
    require((d/'manual_references.json').read_bytes()==encode(refs).encode(),'manual reference differs from reviewed projection')
    timeline=build_timeline(index)
    require((d/'timeline_references.json').read_bytes()==encode(timeline).encode(),
            'timeline references differ from reviewed projection')
    funding=build_funding(index)
    require((d/'funding_references.json').read_bytes()==encode(funding).encode(),
            'funding references differ from reviewed projection')
    research=build_research(index,refs)
    require((d/'research_references.json').read_bytes()==encode(research).encode(),
            'research references differ from reviewed projection')
    monitoring=build_monitoring(index)
    require((d/'monitoring_references.json').read_bytes()==encode(monitoring).encode(),
            'monitoring references differ from reviewed projection')
    require(hashlib.sha256((d/'lagoon_map.json').read_bytes()).hexdigest()==MAP_SHA256,
            'map snapshot changed; archive-backed review and pin update required')
    approvals=load_approvals(root)
    release=json.loads((d/'environmental_release.json').read_text())
    require((d/'environmental_release.json').read_bytes()==encode(release).encode(),'release is not canonical')
    # Initial CI must stop and require additional private evidence before accepting nonempty releases.
    require(not approvals['approved'] and not release['products'],
            'nonempty observation release requires separate archive-backed verification and CI policy revision')
    return {'registry_entries':len(index['sources']),'manual_references':len(refs['references']),
            'dated_official_references':len(timeline['events']), 'funding_report_references':len(funding['reports']), 'funding_project_references':len(funding['projects']), 'research_references':len(research['references']), 'monitoring_references':len(monitoring['references']), 'approved_observation_products':0,'reviewed_map_sha256':MAP_SHA256}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    print(json.dumps(check(a.root),indent=2))
if __name__=='__main__':main()
