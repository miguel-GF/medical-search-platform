"""Render only the pinned two SD sputum microscopy orders; never execute SQL.

Adds explicit sputum reference data, preserving method and source preparation.
No shared functions or global query interpretation changes.
"""
from pathlib import Path
import hashlib,json,sys
from uuid import uuid5,NAMESPACE_URL
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'database/scripts'))
from reviewed_alias_batch import render as base_render
from render_ingest_artifact import q

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def render(case_path:Path,*,apply:bool=False)->str:
    case_path=case_path.resolve();case_path.relative_to(ROOT/'collectors/artifacts')
    case=json.loads(case_path.read_bytes())
    assert case['version']==1 and case['review_id']=='pruevia:evidence-review:20261029:02'
    assert case['fixture_file']=='reviewed-aliases-20261029-02.json'
    fixture=case_path.parent/case['fixture_file']
    assert sha(fixture)==case['fixture_sha256']
    raw_path=case_path.parent/'selected-raw.json'
    assert sha(raw_path)==case['raw_snapshot_sha256']
    raw=json.loads(raw_path.read_bytes());review=json.loads(fixture.read_bytes())
    assert len(raw)==16 and len(review['new_concepts'])==len(review['aliases'])==len(case['entries'])==2
    assert review['review_id']==case['review_id'] and {e['count'] for e in case['entries']}=={2,3}
    assert case['specimen_code']=='sputum' and case['specimen_name']=='Esputo'
    assert case['method_code']=='microscopy_unspecified' and case['method_name']=='Microscopía' and case['method_text']=='Microscopy'
    assert not case['global_lexicon_changes'] and not case['function_changes']
    source=(ROOT/case['source_pin']['path']).resolve();source.relative_to(ROOT/'collectors/artifacts')
    assert sha(source)==case['source_pin']['sha256']
    source_rows=[json.loads(l) for l in source.read_text(encoding='utf-8').splitlines()]
    sid=str(uuid5(NAMESPACE_URL,'pruevia:specimen:sputum'))
    specimen_sql=f"""
do $$ begin
 if exists(select 1 from health.specimen_types where code='sputum' or id={q(sid)}::uuid)
 then raise exception 'Sputum reference changed; do not reuse unreviewed row'; end if;
end $$;
insert into health.specimen_types(id,code,name,normalized_name,status)
values({q(sid)}::uuid,'sputum','Esputo','esputo','active');
"""
    extension='';final=''
    for e in case['entries']:
        n=e['count'];label=f'baar en esputo microscopia {n} muestras'
        assert e['label']==label and e['source_title'].strip()==f'BAAR EN ESPUTO -MICROSCOPIA- {n} MUESTRAS'
        concept=next(c for c in review['new_concepts'] if c['item_id']==e['item_id'])
        alias=next(a for a in review['aliases'] if a['item_id']==e['item_id'])
        assert concept['specimen_code']=='sputum' and concept['time_aspect'] is None
        assert concept['canonical_name']==f'Búsqueda microscópica de bacilos ácido-alcohol resistentes en {n} muestras de esputo'
        assert alias['provider_brand_id']=='f86e479a-548d-5ef9-a689-ee7cf8b78a05' and alias['alias_scope']=='provider'
        assert alias['alias']==label and alias['expected_rows']==8 and alias['source_attributes']=={'specimen_code':'sputum'}
        assert alias['raw_guard']=={'path':['raw_study','Descripcion'],'value':e['source_title']}
        group=[r for r in raw if r['normalized_input']==label]
        assert sorted(r['id'] for r in group)==e['normalization_run_ids'] and len(group)==8
        own=[r for r in source_rows if (r['payload'].get('raw_study') or {}).get('Descripcion')==e['source_title']]
        assert len(own)==1 and own[0]['payload']['raw_study']['Preparacion']==e['source_preparation']
        for r in group:
            study=r['payload']['raw_study']
            assert r['provider_brand_id']==alias['provider_brand_id'] and r['input_type']=='crawler'
            assert study['Descripcion']==e['source_title'] and study['Preparacion']==e['source_preparation'] and study['Estudio']=='LABORATORIO'
            assert all(study.get(k) in (None,'',0,'0') for k in ('IdPaciente','IdPacienteSisPrev'))
        metadata={'method_code':'microscopy_unspecified','method_text':'Microscopy','method_name':'Microscopía',
            'specimen_code':'sputum','specimen_name':'Esputo','specimen_type_id':sid,'order_specimen_count':n,
            'source_title':e['source_title'],'source_preparation':e['source_preparation'],'source_pin':case['source_pin'],
            'raw_snapshot_sha256':case['raw_snapshot_sha256'],'unknown_attributes':['species','stain','scale'],
            'preparation_is_not_pruevia_instruction':True,'preparation_does_not_set_order_timing':True,
            'source_quantity_discrepancy_requires_provider_clarification':n==2,'global_lexicon_changed':False,'shared_functions_changed':False}
        m=q(json.dumps(metadata,ensure_ascii=False))+'::jsonb';item=q(e['item_id'])+'::uuid';rid=q(case['review_id'])
        note=q(case['review_id']+'; '+alias['evidence_url']+'; Literal source microscopy and sputum; preparation retained separately in method_evidence')
        extension+=f"""
do $$ begin
 if (select count(*) from reviewed_new_concepts where item_id={item})<>1
 or exists(select 1 from health.service_methods where service_id={item})
 then raise exception 'Literal method scope changed'; end if;
end $$;
update health.lab_service_definitions set method='Microscopy',source_note=source_note || '; ' || {note}
where service_id={item} and method is null;
insert into health.service_methods(service_id,method_code,method_name,normalized_method_name,is_primary,status,source_note)
values({item},'microscopy_unspecified','Microscopía','microscopia',true,'approved',{note});
update audit.events set metadata=metadata || jsonb_build_object('method_evidence',{m})
where action='catalog.concept_evidence_review' and request_id={rid} and entity_id={item};
do $$ begin
 if not exists(select 1 from health.lab_service_definitions where service_id={item} and method='Microscopy' and system='Sputum')
 or not exists(select 1 from health.service_specimens where service_id={item} and specimen_type_id={q(sid)}::uuid and is_primary)
 then raise exception 'Explicit specimen or method lost'; end if;
end $$;
"""
        final+=f"""
update audit.events set metadata=metadata || jsonb_build_object('method_evidence',{m})
where action='catalog.alias_evidence_review' and request_id={rid} and metadata->>'item_id'={q(e['item_id'])};
update ingest.normalization_decisions set metadata=metadata || jsonb_build_object('method_evidence',{m})
where selected_item_id={item} and metadata->>'terminology_review_id'={rid};
do $$ begin
 if (select count(*) from ingest.normalization_decisions where selected_item_id={item}
 and metadata->>'terminology_review_id'={rid} and metadata->'method_evidence'={m})<>8
 or not exists(select 1 from audit.events where action='catalog.alias_evidence_review' and request_id={rid}
 and metadata->>'item_id'={q(e['item_id'])} and metadata->'method_evidence'={m})
 then raise exception 'Reviewed evidence lost'; end if;
end $$;
"""
    base=base_render(fixture=fixture,apply=apply)
    anchor='create temporary table reviewed_new_concepts('
    assert base.count(anchor)==1;base=base.replace(anchor,specimen_sql+'\n'+anchor,1)
    anchor='do $$ begin\n if exists(select 1 from reviewed_aliases r where core.normalized_text(r.alias) <> r.alias)'
    assert base.count(anchor)==1;base=base.replace(anchor,extension+'\n'+anchor,1)
    anchor="select jsonb_build_object('review_id'"
    assert base.count(anchor)==1;base=base.replace(anchor,final+'\n'+anchor,1)
    assert all(t not in base.lower() for t in ('create or replace function','alter function','drop function','insert into health.query_lexicon','update health.query_lexicon'))
    return base
