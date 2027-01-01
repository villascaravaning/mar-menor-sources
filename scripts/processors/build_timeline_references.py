"""Build exact, manually reviewed publication-date references, not legislation or project data."""
import argparse
from datetime import date
import json
from pathlib import Path
from scripts.processors.build_portal_feed import encode, require, safe_url

REVIEW = '2027-01-01'
# Source registry IDs, BOE publication/press release date, immutable publication identifier.
# Dates are from the respective official document headers. No legal-effectiveness claims.
BOE = (
    ('boe-ley-3-2020', '2020-08-17', 'BOE-A-2020-9793'),
    ('boe-stc-112-2021', '2021-06-15', 'BOE-A-2021-10025'),
    ('boe-ley-19-2022', '2022-10-03', 'BOE-A-2022-16019'),
    ('boe-stc-126-2023', '2023-11-01', 'BOE-A-2023-22421'),
    ('boe-rd-118-2024', '2024-02-15', 'BOE-A-2024-2850'),
    ('boe-stc-142-2024', '2024-12-26', 'BOE-A-2024-27140'),
    ('boe-rd-90-2025', '2025-02-12', 'BOE-A-2025-2577'),
)
MITECO = (
    ('miteco-buoys', '2025-01-24', 'https://www.miteco.gob.es/es/prensa/ultimas-noticias/2025/enero/el-gobierno-de-espana-instala-y-pone-en-marcha-la-red-de-boyas--.html'),
    ('miteco-evaluation', '2026-04-30', 'https://www.miteco.gob.es/es/prensa/ultimas-noticias/2026/abril/el-miteco-suscribe-un-convenio-con-las-universidades-de-murcia-y.html'),
)
# Exact registered link/category must remain the reviewed source identity. Link-only
# means reference, not permission to ingest underlying documents or measurements.
LINKS = {
    'boe-ley-3-2020': 'https://www.boe.es/eli/es-mc/l/2020/07/27/3/con',
    'boe-stc-112-2021': 'https://www.boe.es/diario_boe/txt.php?id=BOE-A-2021-10025',
    'boe-ley-19-2022': 'https://boe.es/buscar/act.php?id=BOE-A-2022-16019',
    'boe-stc-126-2023': 'https://boe.es/diario_boe/txt.php?id=BOE-A-2023-22421&lang=es',
    'boe-rd-118-2024': 'https://www.boe.es/buscar/act.php?id=BOE-A-2024-2850',
    'boe-stc-142-2024': 'https://boe.es/diario_boe/txt.php?id=BOE-A-2024-27140',
    'boe-rd-90-2025': 'https://www.boe.es/buscar/doc.php?id=BOE-A-2025-2577',
    **{sid: url for sid, _, url in MITECO},
}

def project(registry):
    rows = []
    for sid, published, target in BOE + MITECO:
        law = sid.startswith('boe-')
        category = 'legislation' if law else 'restoration'
        matching = [s for s in registry['sources'] if s['source_id'] == sid]
        require(len(matching) == 1, 'timeline source missing or duplicate')
        source = matching[0]
        require(source['category'] == category and source['source_url'] == LINKS[sid] and
                source['approval_status'] == 'link_only', 'timeline registry scope changed')
        link = 'https://www.boe.es/buscar/doc.php?id=' + target if law else target
        require(safe_url(link) and date.fromisoformat(published) <= date.fromisoformat(REVIEW),
                'invalid timeline reference')
        rows.append({'source_id': sid, 'kind': 'boe_publication' if law else 'miteco_announcement',
                     'publication_date': published, 'identifier': target if law else None,
                     'source_link': link})
    return {'schema_version': 1, 'kind': 'dated_official_references_only',
            'source_registry_blob_sha': registry['source_registry_blob_sha'],
            'reviewed_on': REVIEW,
            'events': sorted(rows, key=lambda x: (x['publication_date'], x['source_id']))}

def build(root):
    root = Path(root)
    registry = json.loads((root/'data/portal/kilderegister.json').read_text())
    return project(registry)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--check', action='store_true')
    a = parser.parse_args()
    output = a.root/'data/portal/timeline_references.json'
    data = build(a.root)
    raw = encode(data).encode()
    if a.check:
        require(output.read_bytes() == raw, 'timeline references changed')
    else:
        tmp = output.with_suffix('.json.tmp')
        tmp.write_bytes(raw)
        tmp.replace(output)
    print('PASS:', len(data['events']), 'dated official references; no observations or project-status claims')

if __name__ == '__main__':
    main()
