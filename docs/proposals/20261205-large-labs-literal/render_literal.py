"""Render a bounded literal import (copy of 20261203 render_literal_imaging.py for the 5-dic large-lab titles).

Creates nominal provider orders without projection protocols: the identity is the
provider's complete literal title plus explicit modality, contrast and laterality
read from that title. Unstated attributes stay ``unknown``/``unspecified``.
Existing identities are reused only when listed in the contract with a reason.
Radiography created here has no protocol, so the radiography gate only accepts
its exact canonical name (``legacy_literal``) and asks for clarification otherwise.

usage: render_literal_imaging.py CONTRACT OUTPUT [--apply]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from uuid import UUID

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
from normalization_memory import digest, normalize_text  # noqa: E402
from render_ingest_artifact import q  # noqa: E402
from reviewed_alias_batch import render as render_aliases  # noqa: E402

SERVICE = {'imaging', 'cardiology', 'other', 'lab_test', 'lab_panel', 'pathology', 'neurophysiology', 'functional_test'}
MODALITIES = {None, 'radiography', 'tomography', 'magnetic_resonance', 'ultrasound', 'densitometry', 'mammography'}
CONTRAST = {'not_applicable', 'none', 'with', 'without', 'with_and_without', 'unknown'}
LATERALITY = {'not_applicable', 'none', 'left', 'right', 'bilateral', 'unspecified'}
FIELDS = {'item_id', 'existing', 'canonical_name', 'service_type', 'category', 'modality', 'contrast_mode',
          'laterality', 'provider_brand_id', 'normalized_alias', 'raw_text', 'expected_rows',
          'evidence_url', 'reason'}


def validate(document: dict) -> None:
    if set(document) != {'review_id', 'research_date', 'scope', 'orders'}:
        raise ValueError('Unexpected contract fields')
    if not re.fullmatch(r'pruevia:evidence-review:[0-9]{8}:[0-9]{2,3}', document['review_id']):
        raise ValueError('A dated review identity is required')
    orders = document['orders']
    if not 1 <= len(orders) <= 40 or sum(o['expected_rows'] for o in orders) > 200:
        raise ValueError('1..40 orders and at most 200 rows')
    keys = set()
    for o in orders:
        if set(o) != FIELDS:
            raise ValueError('Every order field must be explicit')
        UUID(o['item_id']); UUID(o['provider_brand_id'])
        key = (o['provider_brand_id'], o['normalized_alias'])
        if key in keys:
            raise ValueError('Duplicate source label')
        keys.add(key)
        if (o['service_type'] not in SERVICE or o['modality'] not in MODALITIES
                or o['contrast_mode'] not in CONTRAST or o['laterality'] not in LATERALITY
                or o['category'] not in {'imaging', 'cardiology', 'other', 'laboratory', 'pathology', 'neurophysiology', 'functional_tests'}
                or type(o['existing']) is not bool or type(o['expected_rows']) is not int
                or o['expected_rows'] < 1 or not o['canonical_name'].strip() or not o['reason'].strip()):
            raise ValueError('Invalid order attributes')
        if normalize_text(o['raw_text']) != o['normalized_alias']:
            raise ValueError('Alias must be the complete normalized provider title')
        url = urlparse(o['evidence_url'])
        if url.scheme != 'https' or not url.hostname or url.username or url.password:
            raise ValueError('Evidence URL must be HTTPS without credentials')


def render(document: dict, apply: bool = False) -> str:
    validate(document)
    rid = document['review_id']
    aliases = [{
        'item_id': o['item_id'], 'canonical_name': o['canonical_name'], 'service_type': o['service_type'],
        'provider_brand_id': o['provider_brand_id'], 'alias': o['normalized_alias'], 'alias_scope': 'provider',
        'expected_rows': o['expected_rows'], 'evidence_url': o['evidence_url'], 'reason': o['reason'],
        'raw_guard': {'path': ['provider_display_name'], 'value': o['raw_text']},
    } for o in document['orders']]
    review = {'review_id': rid, 'research_date': document['research_date'], 'scope': document['scope'],
              'reviewed_by': 'Claude Code, investigación delegada por el operador', 'human_review': False,
              'authorization': 'D-021/D-022 research; revisión delegada por el propietario el 4-dic-2026 (D-037)',
              'literal_imaging_contract_sha256': digest(document), 'aliases': aliases}
    with tempfile.TemporaryDirectory(prefix='pruevia-literal-imaging-') as folder:
        fixture = Path(folder) / 'review.json'
        fixture.write_text(json.dumps(review, ensure_ascii=False), encoding='utf-8')
        sql = render_aliases(fixture=fixture, apply=apply)
    new = [o for o in document['orders'] if not o['existing']]
    seen, unique = set(), []
    for o in new:
        if o['item_id'] not in seen:
            seen.add(o['item_id']); unique.append({k: o[k] for k in (
                'item_id', 'canonical_name', 'service_type', 'category', 'modality', 'contrast_mode', 'laterality')})
    existing = sorted({o['item_id'] for o in document['orders'] if o['existing']})
    data = q(json.dumps(unique, ensure_ascii=False))
    clinical = f"""
create temporary table literal_orders on commit drop as
 select * from jsonb_to_recordset({data}::jsonb) as o(item_id uuid,canonical_name text,service_type text,
 category text,modality text,contrast_mode text,laterality text);
do $$ begin
 if exists(select 1 from literal_orders o where exists(select 1 from catalog.items i where i.id=o.item_id)
  or exists(select 1 from catalog.item_names n where n.normalized_name=core.normalized_text(o.canonical_name))
  or exists(select 1 from catalog.item_aliases a where a.normalized_alias=core.normalized_text(o.canonical_name) and a.status<>'rejected')
  or exists(select 1 from catalog.disambiguation_terms d where d.normalized_term=core.normalized_text(o.canonical_name) and d.status='approved'))
 then raise exception 'New literal identity collides; review existing catalogue'; end if;
 if exists(select 1 from literal_orders o where (select count(*) from catalog.categories c
   join catalog.domains d on d.id=c.domain_id where d.code='health_diagnostics' and c.code=o.category)<>1)
 then raise exception 'Category is missing'; end if;
 if (select count(*) from catalog.items i join health.services s on s.catalog_item_id=i.id
   where i.status='active' and i.id = any(array[{','.join(q(x) + '::uuid' for x in existing) or 'null::uuid'}]))
  <> {len(existing)}
 then raise exception 'Reused identity is missing or inactive'; end if;
end $$;
insert into catalog.items(id,domain_id,item_type,status)
 select o.item_id,d.id,'service','active' from literal_orders o cross join catalog.domains d where d.code='health_diagnostics';
insert into catalog.item_names(item_id,locale,name,normalized_name,name_type,is_primary)
 select item_id,'es-MX',canonical_name,core.normalized_text(canonical_name),'canonical',true from literal_orders;
insert into health.services(catalog_item_id,service_type,modality,laterality,contrast_mode,clinical_equivalence_policy)
 select item_id,service_type,modality,laterality,contrast_mode,'strict' from literal_orders;
insert into catalog.item_categories(item_id,category_id,is_primary)
 select o.item_id,c.id,true from literal_orders o join catalog.categories c on c.code=o.category
 join catalog.domains d on d.id=c.domain_id and d.code='health_diagnostics';
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
 select 'system','catalog.concept_evidence_review','catalog','items',item_id,{q(rid)},
 jsonb_build_object('reviewed_by','Claude Code','human_review',false,'offer_approved',false,
 'literal_contract',to_jsonb(o),'source_contract_sha256',{q(digest(document))}) from literal_orders o;
"""
    anchor = "\ndo $$ begin\n if exists(select 1 from reviewed_aliases r where core.normalized_text(r.alias) <> r.alias)"
    if sql.count(anchor) != 1:
        raise ValueError('Base renderer changed; inspect the insertion point')
    final = f"""
do $$ begin
 if exists(select 1 from literal_orders o where not exists(select 1 from health.services s
   join catalog.items i on i.id=s.catalog_item_id and i.status='active'
   where s.catalog_item_id=o.item_id and s.service_type=o.service_type
   and s.modality is not distinct from o.modality and s.contrast_mode=o.contrast_mode and s.laterality=o.laterality))
  or exists(select 1 from health.imaging_protocols p join literal_orders o on o.item_id=p.service_id)
 then raise exception 'Literal identity was not preserved'; end if;
end $$;
"""
    receipt = "select jsonb_build_object('review_id',"
    if sql.count(receipt) != 1:
        raise ValueError('Base receipt changed')
    return sql.replace(anchor, clinical + anchor, 1).replace(receipt, final + receipt, 1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('contract', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    args.output.write_text(render(json.loads(args.contract.read_text(encoding='utf-8')), args.apply), encoding='utf-8')


if __name__ == '__main__':
    main()
