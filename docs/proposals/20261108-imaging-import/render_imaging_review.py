"""Render a bounded radiography import proposal ending exclusively in ROLLBACK.

Local preparation only: no database client, deployment, migration or apply mode.
Requires investigated structured orders, complete frozen public contexts, and the
separately approved protocol schema. Literal descriptors are not valid input.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlparse
from uuid import UUID

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
from normalization_memory import context_sql, digest, normalize_text
from render_ingest_artifact import q
from reviewed_alias_batch import render as render_aliases

POSTURES = {None, 'upright', 'decubitus_unspecified', 'supine', 'prone', 'lateral_decubitus'}
PROJECTIONS = {'AP', 'PA', 'lateral', 'oblique', 'axial', 'tangential', 'unspecified'}
# Reviewed literal source profile. Unknown anatomy, qualifiers or preparation
# require a new investigated rule; enumerated field types alone are not evidence.
REGIONS = {
    'abdomen': ('abdomen', None, 'Abdomen', False),
    'forearm': ('antebrazo', 'cubito y radio', 'Antebrazo', True),
    'upper_arm': ('brazo', 'humero', 'Brazo', True),
    'calcaneus': ('calcaneo', 'talon', 'Calcáneo', True),
    'clavicle': ('clavicula', None, 'Clavícula', True),
    'elbow': ('codo', None, 'Codo', True),
    'hip': ('cadera', None, 'Cadera', True),
    'skull': ('craneo', None, 'Cráneo', False),
    'scapula': ('escapula', None, 'Escápula', True),
    'femur': ('femur', 'muslo', 'Fémur', True),
    'shoulder': ('hombro', None, 'Hombro', True),
    'mandible': ('mandibula', None, 'Mandíbula', False),
    'hand': ('mano', None, 'Mano', True),
    'wrist': ('muneca', None, 'Muñeca', True),
    'orbit': ('orbita', None, 'Órbita', True),
    'foot': ('pie', None, 'Pie', True),
    'lower_leg': ('pierna', 'tibia y perone', 'Pierna', True),
    'knee': ('rodilla', None, 'Rodilla', True),
    'ankle': ('tobillo', None, 'Tobillo', True),
    'chest': ('torax', None, 'Tórax', False),
    'cervical_spine': ('columna cervical', 'cuello', 'Columna cervical', False),
    'thoracic_spine': ('columna dorsal', None, 'Columna dorsal', False),
    'lumbar_spine': ('columna lumbar', None, 'Columna lumbar', False),
    'sacrococcygeal_spine': ('columna sacrocoxigea', None, 'Columna sacrococcígea', False),
    'sella_turcica': ('silla turca', None, 'Silla turca', False),
    'paranasal_sinuses': ('senos paranasales', None, 'Senos paranasales', True),
}
PREPARATION_PROFILE = {
    '', 'ninguna', 'se recomienda presentar orden medica',
    'se recomienda presentar orden medica en caso de contar con ella',
    'cabello seco y limpio sin fijador ni crema para cabello se recomienda presentar orden medica de contar con ella',
}
ORDER_FIELDS = {
    'item_id', 'canonical_name', 'provider_brand_id', 'normalized_alias', 'anatomy_code',
    'laterality', 'contrast_mode', 'acquisition_variant', 'projection_set_complete',
    'view_count', 'patient_posture', 'comparative', 'views', 'evidence_url', 'reason',
    'source_contexts',
}


def literal_title_facts(title: str, code: str) -> dict:
    """Return only facts explicitly represented by the reviewed literal grammar."""
    if not re.fullmatch(r'[A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s-]+', title):
        raise ValueError('Unmodeled operator, number or character in source title')
    if code not in REGIONS:
        raise ValueError('Anatomy is outside the reviewed literal profile')
    prefix, anatomical_qualifier, _, _ = REGIONS[code]
    normalized = normalize_text(title)
    if not normalized.startswith(prefix + ' '):
        raise ValueError('Declared anatomy is not the source anatomy')
    remainder = normalized[len(prefix):].strip()
    if anatomical_qualifier and remainder.startswith(anatomical_qualifier + ' '):
        remainder = remainder[len(anatomical_qualifier):].strip()
    comparative = None
    if remainder.endswith(' comparativo'):
        comparative = True
        remainder = remainder[:-len(' comparativo')]
    posture = None
    if remainder == 'ap en decubito':
        posture, remainder = 'decubitus_unspecified', 'ap'
    projection_words = {'ap': 'AP', 'pa': 'PA', 'lateral': 'lateral',
                        'oblicua': 'oblique', 'axial': 'axial', 'tangencial': 'tangential'}
    word = '(?:' + '|'.join(projection_words) + ')'
    if not re.fullmatch(word + '(?: (?:y )?' + word + ')*', remainder):
        raise ValueError('Unmodeled source qualifier cannot be discarded')
    declared = [projection_words[w] for w in remainder.split() if w != 'y']
    if len(declared) != len(set(declared)):
        raise ValueError('Repeated projection wording requires quantity investigation')
    expected_views = [{'projection_code': projection, 'projection_side': None,
                       'patient_posture': posture if len(declared) == 1 else None,
                       'angle_degrees': None} for projection in declared]
    return {'views': expected_views, 'comparative': comparative, 'patient_posture': posture,
            'projection_set_complete': True, 'view_count': None, 'laterality': 'unspecified',
            'contrast_mode': 'unknown', 'acquisition_variant': 'unspecified',
            'canonical_name': 'Radiografía de ' + title}


def validate_literal_facts(order: dict) -> None:
    """Check every claimed attribute against this bounded, researched source profile."""
    expected = literal_title_facts(order['source_contexts'][0]['raw_text'], order['anatomy_code'])
    if any(order[key] != value or type(order[key]) is not type(value)
           for key, value in expected.items()):
        raise ValueError('Claimed imaging facts differ from the literal source evidence')
    for row in order['source_contexts']:
        ctx = row['clinical_context']
        for key, value in ctx.items():
            if key not in {'provider_display_name', 'raw_study', 'unknown_fields',
                           'unknown_study_fields', 'patient_data_present'} and value not in (None, ''):
                raise ValueError('Additional clinical context requires source profile review')
        prep = (ctx.get('raw_study') or {}).get('Preparacion') or ''
        # Normalize newline notation for comparison only; the SQL guard keeps
        # the complete original preparation byte for byte as JSON text.
        prep = normalize_text(prep.replace('\\r\\n', '\n').replace('\\n', '\n'))
        if prep not in PREPARATION_PROFILE:
            raise ValueError('Changed preparation is outside the reviewed source profile')


def validate(document: dict) -> None:
    if set(document) != {'review_id', 'research_date', 'scope', 'proposal_only',
                         'queue_eligible', 'new_anatomical_sites', 'orders'}:
        raise ValueError('Unexpected or missing contract fields')
    if document['proposal_only'] is not True or document['queue_eligible'] is not False:
        raise ValueError('Only an isolated, nonqueueable proposal is supported')
    if not re.fullmatch(r'pruevia:evidence-review:[0-9]{8}:[0-9]{2}', document['review_id']):
        raise ValueError('A dated review identity is required')
    if (not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', document['research_date'])
            or document['research_date'].replace('-', '') != document['review_id'].split(':')[2]
            or not document['scope'].strip()):
        raise ValueError('Research date and scope are required')
    orders, sites = document['orders'], document['new_anatomical_sites']
    if not isinstance(orders, list) or not 1 <= len(orders) <= 25:
        raise ValueError('Each proposal contains 1..25 investigated orders')
    if not isinstance(sites, list) or len(sites) > 25:
        raise ValueError('Anatomical reference list is invalid')
    seen_sites, seen_ids = set(), set()
    for site in sites:
        if set(site) != {'id', 'code', 'name', 'normalized_name', 'laterality_applicable'}:
            raise ValueError('Unexpected anatomical reference fields')
        UUID(site['id'])
        if (not re.fullmatch(r'[a-z][a-z0-9_]+', site['code']) or not site['name'].strip()
                or not site['normalized_name'].strip()
                or site['normalized_name'] != normalize_text(site['name'])
                or '\ufffd' in site['name'] or '?' in site['name']
                or type(site['laterality_applicable']) is not bool
                or site['code'] in seen_sites or site['id'] in seen_ids):
            raise ValueError('Invalid or duplicate anatomical reference')
        if (site['code'] not in REGIONS
                or site['name'] != REGIONS[site['code']][2]
                or site['laterality_applicable'] != REGIONS[site['code']][3]):
            raise ValueError('Anatomical reference differs from the reviewed source profile')
        seen_sites.add(site['code']); seen_ids.add(site['id'])
    keys, item_ids, input_ids = set(), set(), set()
    for order in orders:
        if set(order) != ORDER_FIELDS:
            raise ValueError('Every clinical field must be explicit; unknown fields cannot be dropped')
        UUID(order['item_id']); UUID(order['provider_brand_id'])
        key = (order['provider_brand_id'], order['normalized_alias'])
        if key in keys or order['item_id'] in item_ids:
            raise ValueError('Duplicate order identity or source label')
        keys.add(key); item_ids.add(order['item_id'])
        if not all(isinstance(order[k], str) and order[k].strip()
                   for k in ('canonical_name', 'normalized_alias', 'anatomy_code', 'reason')):
            raise ValueError('Explicit reviewed anatomy, name, label and rationale are required')
        url = urlparse(order['evidence_url'])
        if url.scheme != 'https' or not url.hostname or url.username or url.password:
            raise ValueError('Source URL must be HTTPS and contain no credentials')
        if order['laterality'] not in {'not_applicable', 'none', 'left', 'right', 'bilateral', 'unspecified'}:
            raise ValueError('Invalid anatomical laterality')
        if order['contrast_mode'] not in {'not_applicable', 'none', 'with', 'without', 'with_and_without', 'unknown'}:
            raise ValueError('Invalid contrast state')
        if order['acquisition_variant'] not in {'radiography', 'teleradiography', 'unspecified'}:
            raise ValueError('Only reviewed radiography acquisition is supported')
        if (type(order['projection_set_complete']) is not bool
                or order['patient_posture'] not in POSTURES
                or (order['comparative'] is not None and type(order['comparative']) is not bool)
                or (order['view_count'] is not None and
                    (type(order['view_count']) is not int or not 1 <= order['view_count'] <= 50))):
            raise ValueError('Explicit protocol values are invalid')
        if not isinstance(order['views'], list) or not 1 <= len(order['views']) <= 50:
            raise ValueError('An explicit projection list is required')
        for view in order['views']:
            if (set(view) != {'projection_code', 'projection_side', 'patient_posture', 'angle_degrees'}
                    or view['projection_code'] not in PROJECTIONS
                    or view['projection_side'] not in {None, 'left', 'right'}
                    or view['patient_posture'] not in POSTURES
                    or (view['angle_degrees'] is not None and
                        (type(view['angle_degrees']) not in {int, float} or not 0 <= view['angle_degrees'] <= 360))):
                raise ValueError('Invalid projection; do not merge position or side into its code')
        if order['projection_set_complete'] and any(v['projection_code'] == 'unspecified' for v in order['views']):
            raise ValueError('An unspecified projection cannot form a complete reviewed set')
        contexts = order['source_contexts']
        if not isinstance(contexts, list) or not contexts:
            raise ValueError('Frozen complete public crawler contexts are required')
        for row in contexts:
            UUID(row['id'])
            ctx = row['clinical_context']
            if (row['id'] in input_ids or row['input_type'] != 'crawler'
                    or row['provider_brand_id'] != order['provider_brand_id']
                    or row['normalized_input'] != order['normalized_alias']
                    or normalize_text(row['raw_text']) != order['normalized_alias']
                    or normalize_text((ctx.get('raw_study') or {}).get('Descripcion') or '') != order['normalized_alias']
                    or row.get('source_type') != 'provider_official'
                    or ctx.get('patient_data_present') is not False
                    or ctx.get('unknown_fields') or ctx.get('unknown_study_fields')
                    or (ctx.get('raw_study') or {}).get('Estudio') != 'RAYOS X'
                    or not ctx.get('provider_display_name')
                    or ctx['provider_display_name'] != row['raw_text']):
                raise ValueError('Unsupported, incomplete, changed or private source context')
            input_ids.add(row['id'])
        if len({r['raw_text'] for r in contexts}) != 1:
            raise ValueError('Review differing source titles separately')
        validate_literal_facts(order)
    if len(input_ids) > 200 or seen_sites - {o['anatomy_code'] for o in orders}:
        raise ValueError('Scope exceeds 200 rows or includes unused anatomical references')


def render(document: dict) -> str:
    validate(document)
    aliases = []
    for order in document['orders']:
        aliases.append({
            'item_id': order['item_id'], 'canonical_name': order['canonical_name'],
            'service_type': 'imaging', 'provider_brand_id': order['provider_brand_id'],
            'alias': order['normalized_alias'], 'alias_scope': 'provider',
            'expected_rows': len(order['source_contexts']), 'evidence_url': order['evidence_url'],
            'reason': order['reason'], 'raw_guard': {'path': ['provider_display_name'],
                                                   'value': order['source_contexts'][0]['raw_text']},
        })
    review = {k: document[k] for k in ('review_id', 'research_date', 'scope', 'proposal_only', 'queue_eligible')}
    review.update(reviewed_by='Codex, investigación delegada por el operador', human_review=False,
                  authorization='D-021/D-022 research; D-006 activation not yet authorized',
                  imaging_contract_sha256=digest(document), aliases=aliases)
    with tempfile.TemporaryDirectory(prefix='pruevia-imaging-proposal-') as folder:
        fixture = Path(folder) / 'isolated-review.json'
        fixture.write_text(json.dumps(review, ensure_ascii=False), encoding='utf-8')
        sql = render_aliases(fixture=fixture, apply=False)
    orders_json = q(json.dumps(document['orders'], ensure_ascii=False))
    sites_json = q(json.dumps(document['new_anatomical_sites'], ensure_ascii=False))
    rid = q(document['review_id']); contract_hash = q(digest(document))
    clinical_sql = f"""
-- Requires separately approved schema and clinical evaluation. Never send by discovery.
do $$ begin
 if current_setting('pruevia.imaging_evaluation_contract',true) is distinct from {contract_hash}
 then raise exception 'Explicit imaging evaluation authorization and contract are required'; end if;
 if to_regclass('health.imaging_protocols') is null or to_regclass('health.imaging_protocol_views') is null
 then raise exception 'Approved imaging protocol representation is missing'; end if;
end $$;
create temporary table imaging_orders on commit drop as
 select value as facts from jsonb_array_elements({orders_json}::jsonb);
create temporary table imaging_sites on commit drop as
 select * from jsonb_to_recordset({sites_json}::jsonb)
 as s(id uuid,code text,name text,normalized_name text,laterality_applicable boolean);
create temporary table imaging_contexts on commit drop as
 select o.facts->>'item_id' as item_id,r.* from imaging_orders o,
 jsonb_to_recordset(o.facts->'source_contexts') as r(id uuid,provider_brand_id uuid,
 normalized_input text,raw_text text,clinical_context jsonb,source_url text,
 source_name text,source_type text,source_usage_policy_status text);
do $$ begin
 if exists(select 1 from imaging_contexts c
  left join ingest.normalization_runs nr on nr.id=c.id
  left join ingest.raw_records rr on rr.id=nr.raw_record_id
  left join ingest.raw_documents rd on rd.id=rr.raw_document_id
  left join ingest.sources s on s.id=rr.source_id
  where nr.id is null or nr.input_type<>'crawler'
   or nr.status not in ('pending','ambiguous','no_match')
   or nr.provider_brand_id is distinct from c.provider_brand_id
   or nr.normalized_input is distinct from c.normalized_input or nr.raw_text is distinct from c.raw_text
   or s.name is distinct from c.source_name or s.source_type is distinct from c.source_type
   or s.usage_policy_status is distinct from c.source_usage_policy_status
   or {context_sql()} is distinct from c.clinical_context
   or coalesce(nullif(rd.source_url,''),nullif(rr.payload->>'source_url',''),nullif(rr.payload->>'product_url',''))
      is distinct from c.source_url
   or exists(select 1 from ingest.normalization_decisions d where d.normalization_run_id=nr.id
    and d.decision_type in ('automatic','manual','ambiguous','rejected','no_match')))
 then raise exception 'Frozen imaging evidence or eligibility changed'; end if;
 if exists(select 1 from imaging_sites r where r.normalized_name<>core.normalized_text(r.name)
  or exists(select 1 from health.anatomical_sites s where s.id=r.id or s.code=r.code
    or s.normalized_name=r.normalized_name))
 then raise exception 'Anatomical reference changed or collides'; end if;
 if exists(select 1 from imaging_orders o where exists(select 1 from catalog.items i
   where i.id=(o.facts->>'item_id')::uuid)
  or exists(select 1 from catalog.item_names n where n.normalized_name=core.normalized_text(o.facts->>'canonical_name'))
  or exists(select 1 from catalog.item_aliases a where a.normalized_alias=core.normalized_text(o.facts->>'canonical_name') and a.status<>'rejected')
  or exists(select 1 from catalog.disambiguation_terms d where d.normalized_term=core.normalized_text(o.facts->>'canonical_name') and d.status='approved'))
 then raise exception 'New imaging identity collides; review existing catalogue'; end if;
 if (select count(*) from catalog.domains where code='health_diagnostics' and status='active')<>1
  or (select count(*) from catalog.categories c join catalog.domains d on d.id=c.domain_id
      where d.code='health_diagnostics' and c.code='imaging')<>1
 then raise exception 'Imaging domain or category is missing'; end if;
end $$;
insert into health.anatomical_sites(id,code,name,normalized_name,laterality_applicable,status)
 select id,code,name,normalized_name,laterality_applicable,'active' from imaging_sites;
do $$ begin
 if exists(select 1 from imaging_orders o where (select count(*) from health.anatomical_sites s
   where s.code=o.facts->>'anatomy_code' and s.status='active')<>1)
 then raise exception 'Explicit reviewed anatomy is unavailable'; end if;
end $$;
insert into catalog.items(id,domain_id,item_type,status)
 select (o.facts->>'item_id')::uuid,d.id,'service','active'
 from imaging_orders o cross join catalog.domains d where d.code='health_diagnostics';
insert into catalog.item_names(item_id,locale,name,normalized_name,name_type,is_primary)
 select (facts->>'item_id')::uuid,'es-MX',facts->>'canonical_name',
 core.normalized_text(facts->>'canonical_name'),'canonical',true from imaging_orders;
insert into health.services(catalog_item_id,service_type,modality,laterality,contrast_mode,clinical_equivalence_policy)
 select (facts->>'item_id')::uuid,'imaging','radiography',facts->>'laterality',facts->>'contrast_mode','strict'
 from imaging_orders;
insert into catalog.item_categories(item_id,category_id,is_primary)
 select (o.facts->>'item_id')::uuid,c.id,true from imaging_orders o cross join catalog.categories c
 join catalog.domains d on d.id=c.domain_id where d.code='health_diagnostics' and c.code='imaging';
insert into health.service_anatomy(service_id,anatomical_site_id,role)
 select (o.facts->>'item_id')::uuid,s.id,'target' from imaging_orders o
 join health.anatomical_sites s on s.code=o.facts->>'anatomy_code' and s.status='active';
insert into health.imaging_protocols(service_id,contract_version,acquisition_variant,projection_set_complete,
 view_count,patient_posture,comparative,source_review_id,source_contract_sha256,source_normalized_title,clinical_contract)
 select (facts->>'item_id')::uuid,1,facts->>'acquisition_variant',(facts->>'projection_set_complete')::boolean,
 (facts->>'view_count')::integer,facts->>'patient_posture',(facts->>'comparative')::boolean,{rid},{contract_hash},
 facts->>'normalized_alias',facts-'source_contexts'
 from imaging_orders;
insert into health.imaging_protocol_views(service_id,ordinal,projection_code,projection_side,patient_posture,angle_degrees)
 -- Ordinal preserves the source enumeration, never acquisition chronology.
 select (o.facts->>'item_id')::uuid,v.ordinality::integer,v.value->>'projection_code',
 v.value->>'projection_side',v.value->>'patient_posture',(v.value->>'angle_degrees')::numeric
 from imaging_orders o,jsonb_array_elements(o.facts->'views') with ordinality v;
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
 select 'system','catalog.concept_evidence_review','catalog','items',(facts->>'item_id')::uuid,{rid},
 jsonb_build_object('reviewed_by','Codex','human_review',false,'offer_approved',false,
 'clinical_contract',facts-'source_contexts',
 'source_contract_sha256',{contract_hash},'source_context_ids',
 (select jsonb_agg(c->'id') from jsonb_array_elements(facts->'source_contexts') c)) from imaging_orders;
"""
    anchor = "\ndo $$ begin\n if exists(select 1 from reviewed_aliases r where core.normalized_text(r.alias) <> r.alias)"
    if sql.count(anchor) != 1 or not sql.endswith('rollback;\n'):
        raise ValueError('Base renderer changed; inspect integration rather than guessing an insertion point')
    sql = sql.replace(anchor, clinical_sql + anchor, 1)
    # Carry the exact same structured protocol onto every processed decision.
    final_sql = f"""
update ingest.normalization_decisions d set metadata=d.metadata || jsonb_build_object(
 'reviewed_imaging_contract',o.facts-'source_contexts','source_contract_sha256',{contract_hash})
from reviewed_matches m join imaging_orders o on (o.facts->>'item_id')::uuid=m.catalog_item_id
where d.normalization_run_id=m.normalization_run_id and d.metadata->>'request_id'={rid};
do $$ begin
 if (select count(*) from imaging_orders)<>(select count(*) from imaging_orders o
   join health.imaging_protocols p on p.service_id=(o.facts->>'item_id')::uuid)
  or (select count(*) from imaging_orders)<>(select count(*) from imaging_orders o
   join health.services s on s.catalog_item_id=(o.facts->>'item_id')::uuid
   where s.service_type='imaging' and s.modality='radiography'
    and s.laterality=o.facts->>'laterality' and s.contrast_mode=o.facts->>'contrast_mode')
  or (select count(*) from imaging_orders)<>(select count(*) from imaging_orders o
   join health.service_anatomy a on a.service_id=(o.facts->>'item_id')::uuid and a.role='target'
   join health.anatomical_sites n on n.id=a.anatomical_site_id
   where n.code=o.facts->>'anatomy_code' and n.status='active')
 then raise exception 'Imaging service, protocol or anatomy count changed'; end if;
 if exists(select 1 from imaging_orders o join health.imaging_protocols p
  on p.service_id=(o.facts->>'item_id')::uuid where p.source_contract_sha256<>{contract_hash}
   or p.source_normalized_title is distinct from o.facts->>'normalized_alias'
   or p.clinical_contract is distinct from o.facts-'source_contexts'
   or p.acquisition_variant is distinct from o.facts->>'acquisition_variant'
   or p.projection_set_complete is distinct from (o.facts->>'projection_set_complete')::boolean
   or p.view_count is distinct from (o.facts->>'view_count')::integer
   or p.patient_posture is distinct from o.facts->>'patient_posture'
   or p.comparative is distinct from (o.facts->>'comparative')::boolean
   or (select jsonb_agg(jsonb_build_object('projection_code',v.projection_code,
    'projection_side',v.projection_side,'patient_posture',v.patient_posture,'angle_degrees',v.angle_degrees)
    order by v.ordinal) from health.imaging_protocol_views v where v.service_id=p.service_id)
      is distinct from o.facts->'views')
 then raise exception 'Imaging protocol was not preserved'; end if;
 if exists(select 1 from imaging_contexts c where not exists(
  select 1 from ingest.normalization_decisions d where d.normalization_run_id=c.id
  and d.selected_item_id=c.item_id::uuid and d.metadata->>'terminology_review_id'={rid}
  and d.metadata->>'source_contract_sha256'={contract_hash}
  and d.metadata->'reviewed_imaging_contract'=(select o.facts-'source_contexts'
   from imaging_orders o where o.facts->>'item_id'=c.item_id)))
 then raise exception 'Imaging decision evidence was not preserved'; end if;
end $$;
"""
    receipt_anchor = "select jsonb_build_object('review_id',"
    if sql.count(receipt_anchor) != 1:
        raise ValueError('Base receipt changed; inspect before inserting final assertions')
    return '-- ISOLATED PROPOSAL. D-006 APPROVAL REQUIRED. NO APPLY MODE.\n' + sql.replace(receipt_anchor, final_sql + receipt_anchor, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    document = json.loads(args.contract.read_text(encoding='utf-8'))
    sql = render(document)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        handle.write(sql)
    print(json.dumps({'orders': len(document['orders']), 'source_contract_sha256': digest(document),
                      'ends_in_rollback': True, 'database_writes': False}))


if __name__ == '__main__':
    main()
