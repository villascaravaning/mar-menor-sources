"""Publish manually reviewed, dated official financial facts, not transactions."""
import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from scripts.processors.build_portal_feed import encode, require, safe_url

REVIEW = '2027-01-01'
BASE = 'https://www.miteco.gob.es/content/dam/miteco/es/ministerio/planes-estrategias/mar-menor/'
SOURCES = {
    'miteco-mapmm-progress': ('restoration', 'https://www.miteco.gob.es/es/ministerio/planes-estrategias/mar-menor/novedades-avances.html'),
    'miteco-buoys': ('restoration', 'https://www.miteco.gob.es/es/prensa/ultimas-noticias/2025/enero/el-gobierno-de-espana-instala-y-pone-en-marcha-la-red-de-boyas--.html'),
    'miteco-evaluation': ('restoration', 'https://www.miteco.gob.es/es/prensa/ultimas-noticias/2026/abril/el-miteco-suscribe-un-convenio-con-las-universidades-de-murcia-y.html'),
    'cordis-smartlagoon': ('economy_funding', 'https://cordis.europa.eu/project/id/101017861'),
}
# Report month, plan (million EUR), committed, certified/executed, original PDF, page.
# Exact published precision as decimal strings; unknown is null. No extrapolation.
REPORTS = (
    ('2022-12', None, '97.307', '39.873', 'informeavancesdiciembre_tcm30-550056.pdf', 6, None),
    ('2023-12', '484.42', '110.904', '60.440', '240116_IA%20MAPMM_Dic.pdf', 7, 5),
    ('2024-12', '675.050', '165.041', '85.237', 'Informe%20de%20avances%20del%20cuarto%20trimestre%20de%202024.pdf', 8, 8),
    ('2025-05', '675.050', '171.479', '89.852', '250605_Informe%20de%20avances%202025_MAYO.pdf', 8, 8),
    ('2025-09', '675.050', '197.071', '100.210', 'Informe%20de%20avances%20del%20tercer%20trimestre%20de%202025.pdf', 9, 9),
    ('2026-12', '675', '314.1', '164.5', 'IA_interactivo_dic%202026_web.pdf', 93, 10),
)
# No cash-flow representation. Publication date or grant signature, not payment.
PROJECTS = (
    ('miteco-buoys', '2025-01-24', 'publication', 'network_award', {'awarded': '1220000'}, None, None),
    ('miteco-evaluation', '2026-04-30', 'publication', 'evaluation_agreement', {'total': '245000', 'miteco_contribution': '200000', 'university_contribution': '45000'}, None, None),
    ('cordis-smartlagoon', '2020-12-01', 'grant_signature', 'research_grant', {'total': '3981907.50', 'eu_contribution': '3972313.71'}, '2021-01-01', '2024-12-31'),
)

def project(registry):
    for sid, (category, url) in SOURCES.items():
        matches = [s for s in registry['sources'] if s['source_id'] == sid]
        require(len(matches) == 1, 'funding source missing or duplicate')
        require(matches[0]['category'] == category and matches[0]['source_url'] == url and
                matches[0]['approval_status'] == 'link_only', 'funding source scope changed')
    reports = []
    for month, plan, commit, executed, path, page, plan_page in REPORTS:
        require(date.fromisoformat(month+'-01') <= date.fromisoformat(REVIEW), 'future report month')
        require(Decimal('0') <= Decimal(executed) <= Decimal(commit), 'invalid reported amounts')
        require(plan is None or Decimal(commit) <= Decimal(plan), 'invalid reported plan')
        link = BASE+path+'#page='+str(page)
        plan_link = BASE+path+'#page='+str(plan_page) if plan_page else None
        require(safe_url(link) and (plan_link is None or safe_url(plan_link)), 'invalid report link')
        reports.append(dict(source_id='miteco-mapmm-progress',report_month=month,
                            plan_million_eur=plan,committed_million_eur=commit,
                            executed_million_eur=executed,source_link=link,plan_link=plan_link))
    projects = []
    for sid, day, date_kind, kind, amounts, start, end in PROJECTS:
        require(date.fromisoformat(day) <= date.fromisoformat(REVIEW), 'future funding reference')
        require(all(Decimal(a) >= 0 for a in amounts.values()), 'invalid project amount')
        projects.append(dict(source_id=sid,reference_date=day,date_kind=date_kind,kind=kind,
                             amounts_eur=amounts,period_start=start,period_end=end,
                             source_link=SOURCES[sid][1]))
    return dict(schema_version=1,kind='dated_financial_references_only',
                source_registry_blob_sha=registry['source_registry_blob_sha'],
                reviewed_on=REVIEW,reports=reports,projects=projects)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    d=a.root/'data/portal'
    data=project(json.loads((d/'kilderegister.json').read_text()))
    raw=encode(data).encode()
    output=d/'funding_references.json'
    if a.check:
        require(output.read_bytes()==raw,'funding references changed')
    else:
        tmp=output.with_suffix('.json.tmp');tmp.write_bytes(raw);tmp.replace(output)
    print('PASS:',len(data['reports']),'report references;',len(data['projects']),'project references')

if __name__=='__main__':
    main()
