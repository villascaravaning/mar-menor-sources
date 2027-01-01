"""A curated bibliography: verified public citation facts, never abstracts or measurements."""
import argparse
from datetime import date
import calendar
import json
from pathlib import Path
import re
from scripts.processors.build_portal_feed import encode, require, safe_url

REVIEW = '2027-01-01'
# Source registry identities are exact. These are manual links to specific works,
# not an extension of API, payload, data-download or observation approvals.
SOURCES = {
    'pubmed-eutils':('research','conditional','https://www.ncbi.nlm.nih.gov/books/NBK25501/'),
    'crossref-works':('research','approved','https://www.crossref.org/documentation/retrieve-metadata/rest-api/'),
    'datacite-metadata':('research','approved','https://support.datacite.org/docs/datacite-public-data-file'),
    'digital-csic-pfas-study':('research','link_only','https://digital.csic.es/bitstream/10261/321065/4/STOTEN%20Phthatales%20OTCs%20and%20PFAS%20in%20coastal%20areas%20Concha-Grana%20et%20al%202021%201pag.pdf#page=3'),
    'cordis-smartlagoon':('economy_funding','link_only','https://cordis.europa.eu/project/id/101017861'),
    'zenodo-nautilus-11359174':('historical_science','conditional','https://zenodo.org/records/11359174'),
    'historical-integrated-24086446':('historical_science','conditional','https://zenodo.org/records/25014052'),
    'smartlagoon-swatplus-14929893':('historical_science','conditional','https://zenodo.org/records/14929893'),
}
PM = 'https://pubmed.ncbi.nlm.nih.gov/'
ST = 'Science of The Total Environment'
MP = 'Marine Pollution Bulletin'
ME = 'Marine Environmental Research'
# DOI, original bibliographic title, published date (precision intact), date basis,
# type, editorial subject, study scope, venue, registered source, metadata evidence.
# PubMed date is issue publication, not the online date. 2027-01 was already
# indexed with article date 2026-11-06. No invented days or absolute time series.
ROWS = (
 ('10.1016/j.marpolbul.2005.09.014','Changes in benthic fish assemblages as a consequence of coastal works in a coastal lagoon: The Mar Menor (Spain, Western Mediterranean)','2006','issue','article','biodiversity','lagoon',MP,'pubmed-eutils',PM+'16253291/'),
 ('10.1016/j.marenvres.2012.05.001','Physiological response and photoacclimation capacity of Caulerpa prolifera (Forsskål) J.V. Lamouroux and Cymodocea nodosa (Ucria) Ascherson meadows in the Mar Menor lagoon (SE Spain)','2012-08','issue','article','biodiversity','lagoon',ME,'pubmed-eutils',PM+'22658780/'),
 ('10.1016/j.scitotenv.2019.01.375','Hydrogeological modelling for the watershed management of the Mar Menor coastal lagoon (Spain)','2019-05-01','issue','article','hydrology','catchment',ST,'pubmed-eutils',PM+'30738269/'),
 ('10.1016/j.scitotenv.2021.146314','Greenhouse gas dynamics in a coastal lagoon during the recovery of the macrophyte meadow (Mar Menor, SE Spain)','2021-07-20','issue','article','water_quality','lagoon',ST,'pubmed-eutils',PM+'34030236/'),
 ('10.1016/j.scitotenv.2021.146450','Phthalates, organotin compounds and per-polyfluoroalkyl substances in semiconfined areas of the Spanish coast: Occurrence, sources and risk assessment','2021-08-01','issue','article','contamination','comparative',ST,'digital-csic-pfas-study',PM+'34030294/'),
 ('10.3390/jmse10101521','Extreme Flooding Events in Coastal Lagoons: Seawater Parameters and Rainfall over A Six-Year Period in the Mar Menor (SE Spain)','2022-10-18','online','article','meteorology','catchment','Journal of Marine Science and Engineering','cordis-smartlagoon','https://www.mdpi.com/2077-1312/10/10/1521'),
 ('10.1016/j.scitotenv.2022.157388','Nutrient overload promotes the transition from top-down to bottom-up control and triggers dystrophic crises in a Mediterranean coastal lagoon','2022-11-10','issue','article','water_quality','lagoon',ST,'pubmed-eutils',PM+'35850350/'),
 ('10.1016/j.marpolbul.2023.115074','Phytoplankton dynamics in the Mar Menor, a Mediterranean coastal lagoon strongly impacted by eutrophication','2023-07','issue','article','water_quality','lagoon',MP,'pubmed-eutils',PM+'37236094/'),
 ('10.1016/j.scitotenv.2023.166417','Long-term sediment records reveal over three thousand years of heavy metal inputs in the Mar Menor coastal lagoon (SE Spain)','2023-12-01','issue','article','contamination','lagoon',ST,'pubmed-eutils',PM+'37611719/'),
 ('10.3233/ais-230461','Enhancing shallow water quality monitoring efficiency with deep learning and remote sensing: A case study in Mar Menor','2024-03-01','online','article','satellite_marine','lagoon','Journal of Ambient Intelligence and Smart Environments','cordis-smartlagoon','https://journals.sagepub.com/doi/10.3233/AIS-230461'),
 ('10.5281/zenodo.11359174','Dataset collected by the s-Nautilus profiler at "La Isleta" yacht club in the Mar Menor','2024-05-27','archive','dataset','water_quality','lagoon','Zenodo','zenodo-nautilus-11359174','https://zenodo.org/records/11359174'),
 ('10.1016/j.ecoinf.2024.102554','Assessment of oceanographic services for the monitoring of highly anthropised coastal lagoons: The Mar Menor case study','2024-07','issue','article','satellite_marine','lagoon','Ecological Informatics','cordis-smartlagoon','https://www.sciencedirect.com/science/article/pii/S1574954124000967'),
 ('10.5281/zenodo.14929893','Model files - SWATPlus Mar Menor','2025-02-26','archive','model_archive','hydrology','catchment','Zenodo','smartlagoon-swatplus-14929893','https://zenodo.org/records/14929893'),
 ('10.1016/j.marpolbul.2025.118347',"A century of sediment metal contamination of Mar Menor, Europe's largest saltwater lagoon",'2025-11','issue','article','contamination','lagoon',MP,'crossref-works',PM+'40614404/'),
 ('10.5281/zenodo.25014052','An integrated dataset of hydrological, meteorological, oceanographic and water-column biogeochemical observations in the Mar Menor coastal lagoon','2026-12-09','archive','dataset','historical_science','catchment','Zenodo','datacite-metadata','https://zenodo.org/records/25014052'),
 ('10.1016/j.marpolbul.2026.120535','Spatial and temporal reorganization of Polychaeta assemblages and trophic structure across the main habitats of the Mar Menor lagoon, Spain','2027-01','issue','article','biodiversity','lagoon',MP,'pubmed-eutils',PM+'42994210/'),
)

def date_interval(label):
    require(isinstance(label,str) and re.fullmatch(r'\d{4}(?:-\d{2}(?:-\d{2})?)?',label) is not None, 'invalid publication date')
    fields=list(map(int,label.split('-')))
    year=fields[0]
    if len(fields)==1:return date(year,1,1),date(year,12,31)
    month=fields[1]
    if len(fields)==2:return date(year,month,1),date(year,month,calendar.monthrange(year,month)[1])
    d=date(*fields);return d,d

def project(registry,manual):
    for sid, (category, status, url) in SOURCES.items():
        matches=[s for s in registry['sources'] if s['source_id']==sid]
        require(len(matches)==1,'research source missing or duplicate')
        require((matches[0]['category'],matches[0]['approval_status'],matches[0]['source_url'])==(category,status,url),'research source scope changed')
    require(manual['source_registry_blob_sha']==registry['source_registry_blob_sha'],'manual reference revision mismatch')
    existing={m['source_id']:m['fields'] for m in manual['references']}
    rows=[];seen=set()
    for doi,title,published,basis,kind,topic,scope,venue,sid,evidence in ROWS:
        require(re.fullmatch(r'10\.\d{4,9}/[a-z0-9._;()/-]+',doi) is not None and doi not in seen,'invalid or duplicate DOI');seen.add(doi)
        start,end=date_interval(published)
        require(start<=date.fromisoformat(REVIEW),'future publication label')
        require(safe_url(evidence) and safe_url('https://doi.org/'+doi),'invalid research link')
        if sid in ('crossref-works','datacite-metadata'):
            ref=existing.get(sid,{})
            require(ref.get('doi')==doi and ref.get('source_link')=='https://doi.org/'+doi and
                    ref.get('publication_month',ref.get('publication_date'))==published,'prior approved DOI or date changed')
        rows.append(dict(doi=doi,title=title,publication=published,date_basis=basis,kind=kind,topic=topic,scope=scope,
                         venue=venue,source_id=sid,source_link='https://doi.org/'+doi,evidence_link=evidence))
    return dict(schema_version=1,kind='curated_bibliographic_references_only',source_registry_blob_sha=registry['source_registry_blob_sha'],reviewed_on=REVIEW,references=sorted(rows,key=lambda r:(r['publication'],r['doi']),reverse=True))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--check',action='store_true');a=p.parse_args()
    d=a.root/'data/portal'; value=project(json.loads((d/'kilderegister.json').read_text()),json.loads((d/'manual_references.json').read_text()))
    output=d/'research_references.json';raw=encode(value).encode()
    if a.check:require(output.read_bytes()==raw,'research references changed')
    else:
        tmp=output.with_suffix('.json.tmp');tmp.write_bytes(raw);tmp.replace(output)
    print('PASS:',len(value['references']),'bibliographic references; no abstracts or measurements')
if __name__=='__main__':main()
