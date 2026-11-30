"""Render the isolated, source-explicit SD urinary BAAR microscopy order.

No execution or shared function/lexicon changes. This extension preserves an
explicit method alongside the existing reviewed-data renderer and guards.
Only this pinned one-concept/eight-context case is supported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
from reviewed_alias_batch import render as render_base
from render_ingest_artifact import q


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(case_path: Path, *, apply: bool = False) -> str:
    case_path = case_path.resolve()
    case_path.relative_to(ROOT / 'collectors/artifacts')
    case = json.loads(case_path.read_bytes())
    fixture = case_path.parent / case['fixture_file']
    assert fixture.parent == case_path.parent and fixture.name == 'reviewed-aliases-20261029-01.json'
    assert sha(fixture) == case['fixture_sha256']
    raw_path = case_path.parent / 'original-raw.json'
    assert sha(raw_path) == case['raw_snapshot_sha256']
    raw = json.loads(raw_path.read_bytes())
    review = json.loads(fixture.read_bytes())
    assert case['version'] == 1 and case['review_id'] == review['review_id'] == 'pruevia:evidence-review:20261029:01'
    assert len(review['new_concepts']) == len(review['aliases']) == 1
    concept, alias = review['new_concepts'][0], review['aliases'][0]
    assert concept['item_id'] == alias['item_id'] == case['item_id']
    assert concept['specimen_code'] == case['specimen_code'] == 'urine'
    assert concept['time_aspect'] is None and case['specimen_count'] == 3
    assert case['method_text'] == 'Microscopy' and case['method_name'] == 'Microscopía'
    assert case['method_code'] == 'microscopy_unspecified'
    assert not case['global_lexicon_changes'] and not case['function_changes']
    assert case['provider_brand_id'] == alias['provider_brand_id'] == 'f86e479a-548d-5ef9-a689-ee7cf8b78a05'
    assert alias['alias_scope'] == 'provider' and alias['expected_rows'] == len(raw) == 8
    assert alias['alias'] == case['label'] == 'baar en orina microscopia 3 muestras'
    assert alias['raw_guard'] == {'path': ['raw_study', 'Descripcion'], 'value': case['source_title']}
    assert case['source_title'] == 'BAAR EN ORINA (MICROSCOPIA) 3 MUESTRAS'
    assert alias['source_attributes'] == {'specimen_code': 'urine'}
    assert sorted(r['id'] for r in raw) == case['normalization_run_ids']
    for row in raw:
        assert row['provider_brand_id'] == case['provider_brand_id'] and row['input_type'] == 'crawler'
        study = row['payload']['raw_study']
        assert study['Descripcion'] == case['source_title'] and study['Estudio'] == 'LABORATORIO'
        assert study['Preparacion'] == case['source_preparation_discrepancy']
        assert all(study.get(k) in (None, '', 0, '0') for k in ['IdPaciente', 'IdPacienteSisPrev'])
    source = (ROOT / case['source_pin']['path']).resolve()
    source.relative_to(ROOT / 'collectors/artifacts')
    assert sha(source) == case['source_pin']['sha256']
    observed = [json.loads(line) for line in source.read_text(encoding='utf-8').splitlines()]
    matches = [r for r in observed if r['payload'].get('provider_display_name') == case['source_title']]
    assert len(matches) == 1 and matches[0]['payload']['raw_study']['Preparacion'] == case['source_preparation_discrepancy']
    item, rid = q(case['item_id']) + '::uuid', q(review['review_id'])
    metadata = {
        'method_code': case['method_code'], 'method_name': case['method_name'],
        'method_text': case['method_text'], 'order_specimen_count': 3,
        'specimen_code': 'urine', 'source_title': case['source_title'],
        'raw_snapshot_sha256': case['raw_snapshot_sha256'], 'source_pin': case['source_pin'],
        'unknown_attributes': case['unknown_attributes'],
        'source_preparation_discrepancy': case['source_preparation_discrepancy'],
        'preparation_is_not_pruevia_instruction': True,
        'source_discrepancy_requires_provider_clarification': True,
        'global_lexicon_changed': False, 'shared_functions_changed': False,
    }
    meta_sql = q(json.dumps(metadata, ensure_ascii=False)) + '::jsonb'
    note = review['review_id'] + '; ' + alias['evidence_url'] + '; Literal provider microscopy; species, stain and timing unspecified; see method_evidence audit metadata'
    extension = f"""
do $$ begin
 if (select count(*) from reviewed_new_concepts where item_id={item})<>1
 or exists(select 1 from health.service_methods where service_id={item})
 then raise exception 'Literal method scope changed'; end if;
end $$;
update health.lab_service_definitions set method={q(case['method_text'])},
 source_note=source_note || '; ' || {q(note)}
where service_id={item} and method is null;
insert into health.service_methods(service_id,method_code,method_name,normalized_method_name,is_primary,status,source_note)
values({item},{q(case['method_code'])},{q(case['method_name'])},core.normalized_text({q(case['method_name'])}),true,'approved',{q(note)});
update audit.events set metadata=metadata || jsonb_build_object('method_evidence',{meta_sql})
where action='catalog.concept_evidence_review' and request_id={rid} and entity_id={item};
do $$ begin
 if not exists(select 1 from health.lab_service_definitions where service_id={item} and method={q(case['method_text'])})
 or not exists(select 1 from health.service_methods where service_id={item}
  and method_code={q(case['method_code'])} and method_name={q(case['method_name'])} and is_primary and status='approved')
 or not exists(select 1 from audit.events where action='catalog.concept_evidence_review'
  and request_id={rid} and entity_id={item} and metadata->'method_evidence'={meta_sql})
 then raise exception 'Explicit source method was not preserved'; end if;
end $$;
"""
    final = f"""
update audit.events set metadata=metadata || jsonb_build_object('method_evidence',{meta_sql})
where action='catalog.alias_evidence_review' and request_id={rid};
update ingest.normalization_decisions set metadata=metadata || jsonb_build_object('method_evidence',{meta_sql})
where selected_item_id={item} and metadata->>'terminology_review_id'={rid};
do $$ begin
 if (select count(*) from ingest.normalization_decisions where selected_item_id={item}
  and metadata->>'terminology_review_id'={rid} and metadata->'method_evidence'={meta_sql})<>8
 then raise exception 'Reviewed decisions lost method or source discrepancy'; end if;
end $$;
"""
    base = render_base(fixture=fixture, apply=apply)
    anchor = 'do $$ begin\n if exists(select 1 from reviewed_aliases r where core.normalized_text(r.alias) <> r.alias)'
    assert base.count(anchor) == 1
    base = base.replace(anchor, extension + '\n' + anchor, 1)
    anchor = "select jsonb_build_object('review_id'"
    assert base.count(anchor) == 1
    base = base.replace(anchor, final + '\n' + anchor, 1)
    assert all(word not in base.lower() for word in ['create or replace function', 'alter function', 'drop function', 'insert into health.query_lexicon', 'update health.query_lexicon'])
    return base


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--apply', action='store_true', help='Render only; never executes SQL')
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(ROOT / 'collectors/artifacts')
    with output.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(render(args.case, apply=args.apply))
    print(json.dumps({'rendered': True, 'applied': False, 'commit_sql': args.apply}))
