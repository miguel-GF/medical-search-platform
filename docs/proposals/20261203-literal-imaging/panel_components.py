"""Declare panel composition only where the provider source lists it (3-dic-2026).

usage: panel_components.py [--apply]   (default: ROLLBACK rehearsal)
Writes health.service_components rows plus audit events. Aborts if any parent or
child identity is missing, inactive, not a lab panel/test, or already has components.
"""
import json, re, sys
from pathlib import Path
from uuid import UUID
import httpx
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
from publish_denue_bulk_linked import management_token  # noqa: E402
from reviewed_alias_batch import q  # noqa: E402

D031 = 'TEST/testosterona sin calificador = testosterona total por la convención D-031 aprobada (1-dic-2026).'
PANELS = [
    ('Perfil hormonal masculino', 'Salud Digna, preparación oficial: «DETALLE DE PRUEBAS INCLUIDAS: TSH, T3 TOTAL, T4 TOTAL, LH, FSH, PROLACTINA, TESTOSTERONA TOTAL, CORTISOL, INDICE DE TIROXINA LIBRE, YODO PROTEICO, TUPTAKE (CAPTACION)».',
     ['TSH', 'T3', 'Tiroxina total (T4 total)', 'Hormona luteinizante (LH)', 'Hormona foliculoestimulante (FSH)',
      'Prolactina', 'Testosterona total', 'Cortisol', 'Índice de tiroxina libre (ITL/FTI)', 'Yodo proteico (PBI)',
      'Captación de T3 en suero']),
    ('Química sanguínea de 3 elementos: glucosa, colesterol total y triglicéridos', 'SEMIN: composición en el título.',
     ['Glucosa', 'Colesterol total', 'Triglicéridos']),
    ('Química sanguínea de 7 elementos: glucosa, urea, creatinina, BUN, ácido úrico, triglicéridos y colesterol total',
     'SEMIN: composición en el título.',
     ['Glucosa', 'Urea', 'Creatinina', 'Nitrógeno ureico (BUN)', 'Ácido úrico', 'Triglicéridos', 'Colesterol total']),
    ('Perfil ginecológico: prolactina, progesterona, FSH, LH, estradiol, testosterona y estrógenos totales',
     'SEMIN: composición en el título (PRL, PRG, FSH, LH, E2, TEST, estrógenos totales). ' + D031,
     ['Prolactina', 'Progesterona', 'Hormona foliculoestimulante (FSH)', 'Hormona luteinizante (LH)', 'Estradiol',
      'Testosterona total', 'Estrógenos totales']),
    ('Perfil hormonal masculino: prolactina, FSH, LH y testosterona', 'SEMIN: composición en el título (PRL, FSH, LH, TEST). ' + D031,
     ['Prolactina', 'Hormona foliculoestimulante (FSH)', 'Hormona luteinizante (LH)', 'Testosterona total']),
]


def sql(apply: bool) -> str:
    rows = [(p, c, i + 1, note) for p, note, children in PANELS for i, c in enumerate(children)]
    values = ','.join('(' + ','.join([q(p), q(c), str(o), q(note)]) + ')' for p, c, o, note in rows)
    parents = ','.join(q(p) for p, _, _ in PANELS)
    return f"""begin;
create temporary table panel_rows(parent text, child text, ord int, note text) on commit drop;
insert into panel_rows values {values};
create temporary table panel_ids on commit drop as
 select r.*, (select n.item_id from catalog.item_names n join catalog.items i on i.id=n.item_id and i.status='active'
   join health.services s on s.catalog_item_id=i.id and s.service_type='lab_panel'
   where n.name=r.parent and n.is_primary) parent_id,
 (select n.item_id from catalog.item_names n join catalog.items i on i.id=n.item_id and i.status='active'
   join health.services s on s.catalog_item_id=i.id and s.service_type='lab_test'
   where n.name=r.child and n.is_primary) child_id from panel_rows r;
do $$ begin
 if exists(select 1 from panel_ids where parent_id is null or child_id is null)
  or (select count(distinct parent_id) from panel_ids)<>{len(PANELS)}
 then raise exception 'Panel or component identity is missing, inactive or of the wrong type'; end if;
 if exists(select 1 from health.service_components c join panel_ids p on p.parent_id=c.parent_service_id)
 then raise exception 'Panel already has components; review instead of overwriting'; end if;
end $$;
insert into health.service_components(parent_service_id,child_service_id,is_required,quantity,component_order,notes)
 select parent_id,child_id,true,1,ord,left(note,1000) from panel_ids;
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
 select 'system','catalog.panel_composition_review','health','services',parent_id,'pruevia:panel-composition:20261203',
 jsonb_build_object('reviewed_by','Claude Code','human_review',false,'authorization','Solicitud del usuario 3-dic-2026 («desglosa los perfiles»)',
  'source_statement',min(note),'components',jsonb_agg(child order by ord))
 from panel_ids group by parent_id;
select jsonb_build_object('panels',(select count(distinct parent_service_id) from health.service_components c join panel_ids p on p.parent_id=c.parent_service_id),
 'components',(select count(*) from health.service_components c join panel_ids p on p.parent_id=c.parent_service_id and p.child_id=c.child_service_id)) as receipt;
{'commit' if apply else 'rollback'};
"""


if __name__ == '__main__':
    with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=120) as c:
        r = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': sql('--apply' in sys.argv)})
        print(r.status_code, re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '<uuid>', r.text)[:500])
