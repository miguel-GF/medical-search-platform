"""Observe real exported core/catalog plus proposed RX contracts on isolated PG17.

No remote client or production write. This checks the core and protocol guard,
not the complete ingest importer, public RPCs, geography, prices or JWT boundary.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from uuid import NAMESPACE_URL, uuid5

import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'database/scripts'))
from normalization_memory import digest, now
from run_clinical_core_local import quote, relation
from render_imaging_review import validate


def save(path: Path, value) -> None:
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, default=str)


def run(source: Path, contracts: Path, runtime: Path, pg_bin: Path, expected_orders: int, expected_rows: int) -> None:
    for path in (source, contracts, runtime, pg_bin):
        path.resolve().relative_to(ROOT / 'collectors/artifacts')
    receipt = json.loads((source / 'export-receipt.json').read_bytes())
    for name, expected in receipt['files_sha256'].items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Frozen source export changed')
    metadata = json.loads((source / 'metadata.json').read_bytes())
    ddl = json.loads((source / 'local-ddl-additions.json').read_bytes())
    if metadata['enums'] or any(c['type_schema'] != 'pg_catalog' or c['generated'] for c in metadata['columns']):
        raise ValueError('Do not substitute unsupported source types')
    documents = [json.loads(p.read_bytes()) for p in sorted(contracts.glob('contract-*-PROPOSED.json'))]
    for document in documents:
        validate(document)
    orders = [order for document in documents for order in document['orders']]
    if len(orders) != expected_orders or sum(len(o['source_contexts']) for o in orders) != expected_rows:
        raise ValueError('Unexpected cohort; prepare a different observation explicitly')
    runtime.mkdir(exist_ok=False)
    save(runtime / 'started.json', {'at': now(), 'remote_connections': 0,
         'export_receipt_sha256': hashlib.sha256((source / 'export-receipt.json').read_bytes()).hexdigest(),
         'ddl_additions_sha256': hashlib.sha256((source / 'local-ddl-additions.json').read_bytes()).hexdigest(),
         'contract_hashes': [digest(d) for d in documents],
         'protocol_schema_sha256': hashlib.sha256((HERE / 'protocol-schema-PROPOSED.sql').read_bytes()).hexdigest(),
         'protocol_gate_sha256': hashlib.sha256((HERE / 'radiography-gate-PROPOSED.sql').read_bytes()).hexdigest()})
    password_file = runtime / 'password.local'
    password = secrets.token_hex(32)
    password_file.write_text(password, encoding='utf-8')
    env = dict(os.environ, PGPASSWORD=password, PGCLIENTENCODING='UTF8')
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

    def native(tool, arguments, log):
        with (runtime / log).open('ab') as handle:
            result = subprocess.run([str(pg_bin / (tool + '.exe')), *arguments],
                                    stdout=handle, stderr=subprocess.STDOUT, env=env,
                                    timeout=60, creationflags=flags)
        if result.returncode:
            raise RuntimeError('Local ' + tool + ' failed; inspect its owned log')

    connection = None
    start_attempted = False
    try:
        native('initdb', ['-D', str(runtime / 'data'), '-A', 'scram-sha-256', '-U', 'postgres',
                         '--locale=C', '--encoding=UTF8', '--pwfile=' + str(password_file)], 'initdb.log')
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        start_attempted = True
        native('pg_ctl', ['-D', str(runtime / 'data'), '-l', str(runtime / 'server.log'),
                          '-o', f'-h 127.0.0.1 -p {port}', '-w', 'start'], 'pgctl.log')
        save(runtime / 'runtime.json', {'host': '127.0.0.1', 'port': port, 'at': now()})
        connection = psycopg.connect(host='127.0.0.1', port=port, user='postgres', password=password,
                                     dbname='postgres', autocommit=True)
        connection.execute("set timezone='UTC'; set statement_timeout='30s'")
        connection.execute('create schema extensions; create extension unaccent with schema extensions; '
                           'create extension pg_trgm with schema extensions; create schema catalog; '
                           'create schema health; create schema core; '
                           'create role anon nologin; create role authenticated nologin; '
                           'create role service_role nologin bypassrls')
        for table in receipt['tables']:
            columns = [c for c in metadata['columns'] if c['table'] == table]
            connection.execute('create table ' + relation(table) + ' (' + ','.join(
                quote(c['name']) + ' ' + c['type'] + (' not null' if c['not_null'] else '')
                for c in columns) + ')')
            for default in [d for d in ddl['defaults'] if d['relation'] == table]:
                connection.execute('alter table ' + relation(table) + ' alter column ' +
                                   quote(default['column_name']) + ' set default ' + default['expression'])
            records = json.loads((source / (table + '.json')).read_bytes())
            connection.execute('insert into ' + relation(table) + ' select * from '
                               'jsonb_populate_recordset(null::' + relation(table) + ',%s::jsonb)', [Jsonb(records)])
            mismatch = connection.execute("with expected as (select value as r from jsonb_array_elements(%s::jsonb)),"
                'actual as (select to_jsonb(t) as r from ' + relation(table) + ' t) '
                'select count(*) from ((select r from expected except all select r from actual) '
                'union all (select r from actual except all select r from expected)) differences', [Jsonb(records)]).fetchone()[0]
            if mismatch:
                raise ValueError('Exported table values changed during local loading')
        for pk in ddl['primary_keys']:
            connection.execute('alter table ' + relation(pk['relation']) + ' add constraint ' +
                               quote(pk['conname']) + ' ' + pk['definition'])
        functions = {f['schema'] + '.' + f['name']: f['definition'] for f in metadata['functions']}
        for name in ['core.normalized_text', 'catalog.resolve_items'] + [f'catalog.resolve_items_v{v}' for v in range(2, 7)]:
            connection.execute(functions[name])
        print(json.dumps({'stage': 'loaded', 'tables': len(receipt['tables']), 'actual_core_functions': 7,
                          'server_version': connection.execute('show server_version').fetchone()[0]}), flush=True)
        active = {r['id'] for r in json.loads((source / 'catalog.items.json').read_bytes()) if r['status'] == 'active'}
        names = [r for r in json.loads((source / 'catalog.item_names.json').read_bytes()) if r['is_primary'] and r['item_id'] in active]

        def resolve(query, provider=None, guarded=False):
            function = 'catalog.resolve_items_radiography_guarded' if guarded else 'catalog.resolve_items_v6'
            return connection.execute("select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) from " +
                                      function + "(%s,'health_diagnostics',%s::uuid,10) r", [query, provider]).fetchone()[0]

        def status(rows):
            return 'resolved' if any(r['resolution_status'] == 'resolved' for r in rows) else 'ambiguous' if rows else 'no_match'

        baseline = []
        for index, name in enumerate(names):
            rows = resolve(name['name'])
            baseline.append({'name': name['name'], 'expected_item_id': name['item_id'], 'rows': rows})
            if index % 50 == 0:
                print(json.dumps({'stage': 'baseline_names', 'done': index + 1, 'total': len(names)}), flush=True)
        save(runtime / 'baseline-names.json', baseline)
        protected_before = {t: connection.execute('select md5(coalesce(string_agg(h,\'\' order by h),\'\')) '
            'from (select md5(to_jsonb(t)::text) h from ' + relation(t) + ' t) h').fetchone()[0] for t in receipt['tables']}
        connection.execute('begin')
        connection.execute((HERE / 'protocol-schema-PROPOSED.sql').read_text(encoding='utf-8'))
        domain, = connection.execute("select id from catalog.domains where code='health_diagnostics' and status='active'").fetchone()
        for document in documents:
            for site in document['new_anatomical_sites']:
                connection.execute('insert into health.anatomical_sites(id,code,name,normalized_name,laterality_applicable,status) '
                                   "values(%s,%s,%s,%s,%s,'active')", [site[k] for k in ('id', 'code', 'name', 'normalized_name', 'laterality_applicable')])
            for order in document['orders']:
                item_id = order['item_id']
                connection.execute("insert into catalog.items(id,domain_id,item_type,status) values(%s,%s,'service','active')", [item_id, domain])
                connection.execute("insert into catalog.item_names(item_id,locale,name,normalized_name,name_type,is_primary) "
                                   "values(%s,'es-MX',%s,core.normalized_text(%s),'canonical',true)", [item_id, order['canonical_name'], order['canonical_name']])
                connection.execute("insert into health.services(catalog_item_id,service_type,modality,laterality,contrast_mode,clinical_equivalence_policy) "
                                   "values(%s,'imaging','radiography',%s,%s,'strict')", [item_id, order['laterality'], order['contrast_mode']])
                connection.execute("insert into health.service_anatomy(service_id,anatomical_site_id,role) select %s,id,'target' "
                                   'from health.anatomical_sites where code=%s', [item_id, order['anatomy_code']])
                alias_id = str(uuid5(NAMESPACE_URL, document['review_id'] + ':' + order['normalized_alias'] + ':' + order['provider_brand_id']))
                connection.execute("insert into catalog.item_aliases(id,item_id,alias,normalized_alias,alias_type,locale,provider_brand_id,confidence,status,source_note,approved_at) "
                                   "values(%s,%s,%s,%s,'synonym','es-MX',%s,1,'approved','Local proposed contract, not production approval',now())",
                                   [alias_id, item_id, order['normalized_alias'], order['normalized_alias'], order['provider_brand_id']])
                facts = {k: v for k, v in order.items() if k != 'source_contexts'}
                connection.execute('insert into health.imaging_protocols(service_id,contract_version,acquisition_variant,projection_set_complete,view_count,'
                                   'patient_posture,comparative,source_review_id,source_contract_sha256,source_normalized_title,clinical_contract) '
                                   'values(%s,1,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                                   [item_id, order['acquisition_variant'], order['projection_set_complete'], order['view_count'], order['patient_posture'],
                                    order['comparative'], document['review_id'], digest(document), order['normalized_alias'], Jsonb(facts)])
                for ordinal, view in enumerate(order['views'], 1):
                    connection.execute('insert into health.imaging_protocol_views(service_id,ordinal,projection_code,projection_side,patient_posture,angle_degrees) '
                                       'values(%s,%s,%s,%s,%s,%s)', [item_id, ordinal, view['projection_code'], view['projection_side'], view['patient_posture'], view['angle_degrees']])
        connection.execute((HERE / 'radiography-gate-PROPOSED.sql').read_text(encoding='utf-8'))
        observations = []
        for index, order in enumerate(orders):
            title = order['source_contexts'][0]['raw_text']
            cases = [('provider_literal', title, order['provider_brand_id']),
                     ('canonical_literal', order['canonical_name'], None),
                     ('added_INR', title + ' INR', order['provider_brand_id']),
                     ('added_quantity', title + ' x2', order['provider_brand_id'])]
            for kind, query, provider in cases:
                actual = resolve(query, provider, True)
                gate = connection.execute('select health.radiography_protocol_gate(%s,%s::uuid,false)', [query, order['item_id']]).fetchone()[0]
                observations.append({'kind': kind, 'query': query, 'expected_item_id': order['item_id'],
                                     'status': status(actual), 'gate': gate, 'rows': actual})
            if index % 10 == 0:
                print(json.dumps({'stage': 'proposed_orders', 'done': index + 1, 'total': len(orders)}), flush=True)
        save(runtime / 'order-observations.json', observations)
        after = []
        for index, name in enumerate(names):
            actual = resolve(name['name'], guarded=True)
            after.append({'name': name['name'], 'expected_item_id': name['item_id'], 'rows': actual})
            if index % 50 == 0:
                print(json.dumps({'stage': 'after_names', 'done': index + 1, 'total': len(names)}), flush=True)
        save(runtime / 'after-names.json', after)
        legacy_ids = {s['catalog_item_id'] for s in json.loads((source / 'health.services.json').read_bytes())
                      if s['modality'] == 'radiography'}
        legacy_controls = []
        for name in [n for n in names if n['item_id'] in legacy_ids]:
            for suffix in (' AP', ' x2'):
                query = name['name'] + suffix
                actual = resolve(query, guarded=True)
                legacy_controls.append({'query': query, 'legacy_item_id': name['item_id'], 'rows': actual,
                                        'legacy_resolved': any(r['item_id'] == name['item_id'] and r['resolution_status'] == 'resolved' for r in actual)})
        save(runtime / 'legacy-requirement-observations.json', legacy_controls)
        connection.execute('rollback')
        protected_after = {t: connection.execute('select md5(coalesce(string_agg(h,\'\' order by h),\'\')) '
            'from (select md5(to_jsonb(t)::text) h from ' + relation(t) + ' t) h').fetchone()[0] for t in receipt['tables']}
        if protected_before != protected_after:
            raise ValueError('Local data did not return to the loaded baseline')
        counts = Counter((r['kind'], r['status']) for r in observations)
        summary = {'at': now(), 'orders': len(orders), 'source_rows_represented': expected_rows,
                   'observations': len(observations), 'counts': [{'kind': k[0], 'status': k[1], 'count': v} for k, v in sorted(counts.items())],
                   'local_baseline_restored': True, 'remote_connections': 0, 'production_rows_closed': 0,
                   'full_importer_executed': False, 'public_rpc_chain_executed': False,
                   'limits': ['Only actual exported core/catalog and proposed protocol records',
                              'Ingest decisions, audit, prices, public wrappers, JWT and source permissions not reproduced',
                              'Only the two source primary keys required by the new FK were replicated',
                              'Local proposed records are not production clinical approvals']}
        save(runtime / 'summary.json', summary)
        print(json.dumps(summary), flush=True)
    except Exception as error:
        save(runtime / 'error.json', {'at': now(), 'error_type': type(error).__name__,
                                     'sqlstate': getattr(error, 'sqlstate', None), 'message': str(error)[:1500], 'remote_connections': 0})
        raise
    finally:
        if connection:
            connection.close()
        if start_attempted and (runtime / 'data/postmaster.pid').exists():
            native('pg_ctl', ['-D', str(runtime / 'data'), '-m', 'fast', '-w', 'stop'], 'pgctl-stop.log')
        password_file.unlink(missing_ok=True)
        if (runtime / 'data/postmaster.pid').exists():
            raise RuntimeError('Owned local server may still be running; inspect before starting anything else')
        save(runtime / 'shutdown.json', {'at': now(), 'server_stopped': True, 'password_file_removed': not password_file.exists()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, required=True)
    parser.add_argument('--contracts', type=Path, required=True)
    parser.add_argument('--runtime', type=Path, required=True)
    parser.add_argument('--pg-bin', type=Path, required=True)
    parser.add_argument('--expected-orders', type=int, required=True)
    parser.add_argument('--expected-rows', type=int, required=True)
    args = parser.parse_args()
    run(args.export.resolve(), args.contracts.resolve(), args.runtime.resolve(), args.pg_bin.resolve(),
        args.expected_orders, args.expected_rows)
