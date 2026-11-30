"""Read public pending crawler evidence and DDL for a local importer observation.

No remote write. Auth user rows and audit history are deliberately not exported.
The local observer must disclose its diagnostic actor and incomplete auth model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
from normalization_memory import context_sql, now
from publish_denue_bulk_linked import management_token
from render_ingest_artifact import q
from run_local_review_queue import query

EXTRA = ['catalog.categories', 'catalog.item_categories', 'core.provider_brands', 'supply.offers',
         'ingest.sources', 'ingest.raw_documents', 'ingest.raw_records', 'ingest.normalization_runs',
         'ingest.normalization_candidates', 'ingest.normalization_decisions', 'audit.events', 'auth.users']
PENDING = """select nr.* from ingest.normalization_runs nr where nr.input_type='crawler'
 and nr.status in ('pending','ambiguous','no_match') and not exists(
 select 1 from ingest.normalization_decisions nd where nd.normalization_run_id=nr.id
 and nd.decision_type in ('automatic','manual','ambiguous','rejected','no_match'))"""


def save(path: Path, value) -> None:
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)


def export(core: Path, output: Path) -> dict:
    output.resolve().relative_to(ROOT / 'collectors/artifacts')
    core.resolve().relative_to(ROOT / 'collectors/artifacts')
    baseline = json.loads((core / 'catalog-after.json').read_bytes())
    receipt = json.loads((core / 'export-receipt.json').read_bytes())
    tables = list(receipt['tables']) + EXTRA
    if len(tables) != len(set(tables)):
        raise ValueError('Table scopes overlap')
    output.mkdir(exist_ok=False, parents=True)
    save(output / 'started.json', {'at': now(), 'remote_writes': False, 'auth_rows_exported': False})
    ref = (ROOT / 'database/supabase/.temp/project-ref').read_text().strip()
    if ref != 'ymtcmfgwuzdqtsbuvzqf':
        raise ValueError('Wrong linked project')
    fingerprint = 'select jsonb_build_object(' + ','.join(q(t) +
        ",(select jsonb_build_object('rows',count(*),'md5',md5(coalesce(string_agg(h,'' order by h),''))) "
        'from (select md5(to_jsonb(t)::text) h from ' + t + ' t) x)' for t in receipt['tables']) + ') as state'
    allowed = ','.join(q(t) for t in tables)
    with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=60) as db:
        before = query(db, ref, fingerprint)[0]['state']
        if before != baseline:
            raise ValueError('Core export no longer matches the live catalogue')
        meta = {
            'columns': query(db, ref, "select n.nspname||'.'||c.relname as relation,a.attname as name,"
                "format_type(a.atttypid,a.atttypmod) as type,tn.nspname as type_schema,a.attnotnull as not_null,"
                "a.attidentity as identity,a.attgenerated as generated,pg_get_expr(d.adbin,d.adrelid) as expression "
                "from pg_attribute a join pg_class c on c.oid=a.attrelid join pg_namespace n on n.oid=c.relnamespace "
                "join pg_type ty on ty.oid=a.atttypid join pg_namespace tn on tn.oid=ty.typnamespace "
                "left join pg_attrdef d on d.adrelid=c.oid and d.adnum=a.attnum where a.attnum>0 and not a.attisdropped "
                'and n.nspname||\'.\'||c.relname in (' + allowed + ') order by 1,a.attnum'),
            'constraints': query(db, ref, "select n.nspname||'.'||c.relname as relation,co.conname,co.contype,"
                "case when co.confrelid=0 then null else co.confrelid::regclass::text end as foreign_relation,"
                "pg_get_constraintdef(co.oid) as definition from pg_constraint co join pg_class c on c.oid=co.conrelid "
                "join pg_namespace n on n.oid=c.relnamespace where co.contype in ('p','u','c','f') and "
                "n.nspname||'.'||c.relname in (" + allowed + ') order by 1,co.conname'),
            'indexes': query(db, ref, "select ns.nspname||'.'||c.relname as relation,pg_get_indexdef(i.indexrelid) as definition "
                "from pg_index i join pg_class c on c.oid=i.indrelid join pg_namespace ns on ns.oid=c.relnamespace "
                "where not exists(select 1 from pg_constraint co where co.conindid=i.indexrelid) and "
                "ns.nspname||'.'||c.relname in (" + allowed + ') order by 1,i.indexrelid'),
            'triggers': query(db, ref, "select ns.nspname||'.'||c.relname as relation,t.tgname,pg_get_triggerdef(t.oid) as definition,"
                "fn.nspname||'.'||p.proname as function_name,pg_get_functiondef(p.oid) as function_definition "
                "from pg_trigger t join pg_class c on c.oid=t.tgrelid join pg_namespace ns on ns.oid=c.relnamespace "
                "join pg_proc p on p.oid=t.tgfoid join pg_namespace fn on fn.oid=p.pronamespace "
                "where not t.tgisinternal and ns.nspname||'.'||c.relname in (" + allowed + ') order by 1,t.tgname'),
        }
        if any(c['type_schema'] != 'pg_catalog' for c in meta['columns']):
            raise ValueError('Nonbuiltin type requires faithful support, not substitution')
        save(output / 'metadata.json', meta)
        records = {table: {} for table in ('ingest.raw_documents', 'ingest.raw_records', 'ingest.normalization_runs')}
        ids, last_id = [], None
        while True:
            after = '' if last_id is None else ' and nr.id>' + q(last_id) + '::uuid'
            page = query(db, ref, 'with pending as (' + PENDING + ") select to_jsonb(nr) as run,to_jsonb(rr) as raw,"
                "to_jsonb(rd) as document,s.source_type," + context_sql() + ' as clinical_context from pending nr '
                'join ingest.raw_records rr on rr.id=nr.raw_record_id join ingest.sources s on s.id=rr.source_id '
                'left join ingest.raw_documents rd on rd.id=rr.raw_document_id where true' + after + ' order by nr.id limit 250')
            for row in page:
                if row['source_type'] not in {'government', 'provider_official', 'public_website'} or row['clinical_context']['patient_data_present']:
                    raise ValueError('Nonpublic or private source detected before saving its page')
                for table, field in [('ingest.normalization_runs', 'run'), ('ingest.raw_records', 'raw'), ('ingest.raw_documents', 'document')]:
                    value = row[field]
                    if value is not None:
                        old = records[table].setdefault(value['id'], value)
                        if old != value:
                            raise ValueError('A source record changed during pagination')
                ids.append(row['run']['id'])
            print(json.dumps({'stage': 'public_pending', 'rows': len(ids)}), flush=True)
            if len(page) < 250:
                break
            last_id = page[-1]['run']['id']
            if len(ids) >= 100000:
                raise ValueError('Export exceeded its bound')
        expected = {r['id'] for r in json.loads((core / 'pending-labels.json').read_bytes())}
        if set(ids) != expected or len(ids) != len(expected):
            raise ValueError('Pending public dataset does not match the full core cut')
        for table, values in records.items():
            save(output / (table + '.json'), list(values.values()))
        for table in EXTRA:
            if table in records:
                continue
            if table in {'auth.users', 'audit.events'}:
                values = []  # Explicit local scope; never export real users or private audit history.
            else:
                selection = 'select t.* from ' + table + ' t'
                if table in {'ingest.normalization_candidates', 'ingest.normalization_decisions'}:
                    selection += ' where t.normalization_run_id in (select id from (' + PENDING + ') public_pending)'
                values = query(db, ref, "select coalesce(jsonb_agg(to_jsonb(t)),'[]'::jsonb) as rows from (" + selection + ') t')[0]['rows']
            if len(values) > 50000:
                raise ValueError('Table bound exceeded')
            save(output / (table + '.json'), values)
        for name in ('ingest.admin_exact_normalization_matches', 'public.api_admin_reprocess_exact_normalizations'):
            functions = query(db, ref, "select pg_get_functiondef(p.oid) as definition,md5(pg_get_functiondef(p.oid)) as md5 "
                "from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname||'.'||p.proname=" + q(name))
            if len(functions) != 1:
                raise ValueError('Unexpected exact reprocessor overload')
            save(output / (name + '.json'), functions[0])
        after = query(db, ref, fingerprint)[0]['state']
        if before != after:
            raise ValueError('Catalogue changed while exporting')
        pending_count = query(db, ref, 'select count(*) as n from (' + PENDING + ') pending')[0]['n']
        if pending_count != len(ids):
            raise ValueError('Pending state changed during export')
    result = {'at': now(), 'project_ref': ref, 'pending_rows': len(ids), 'extra_tables': EXTRA,
              'remote_writes': False, 'auth_rows_exported': False, 'audit_history_exported': False,
              'catalogue_equals_core_cut': True,
              'files_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.glob('*.json'))}}
    save(output / 'export-receipt.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-export', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = export(args.core_export, args.output)
    print(json.dumps({k: v for k, v in result.items() if k != 'files_sha256'}))
