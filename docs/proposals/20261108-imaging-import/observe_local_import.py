"""Execute the actual bounded importer on isolated PG17; always roll back.

No remote client. Public RPCs, JWT, historical runs, crawl parents and production
permissions are not reproduced. Auth contains one synthetic diagnostic actor.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess

import psycopg
from psycopg.types.json import Jsonb

from observe_local_core import HERE, ROOT, now, quote, relation, save
from render_imaging_review import digest, render, validate
from observe_protocol_boundaries import observe_frozen_context, observe_helpers, observe_recovery_data

ACTOR = '00000000-0000-4000-8000-000000000008'


def verify_export(source: Path) -> dict:
    receipt = json.loads((source / 'export-receipt.json').read_bytes())
    for name, expected in receipt['files_sha256'].items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Export changed: ' + name)
    return receipt


def execute_results(db, sql: str) -> list:
    cursor = db.execute(sql, prepare=False)
    results = []
    while True:
        if cursor.description:
            columns = [c.name for c in cursor.description]
            results.extend(dict(zip(columns, row)) for row in cursor.fetchall())
        if not cursor.nextset():
            break
    return results


def run(core: Path, ingest: Path, contracts: Path, runtime: Path, pg_bin: Path, release: Path):
    for path in (core, ingest, contracts, runtime, pg_bin, release):
        path.resolve().relative_to(ROOT / 'collectors/artifacts')
    core_receipt, extra_receipt = verify_export(core), verify_export(ingest)
    meta = json.loads((ingest / 'metadata.json').read_bytes())
    functions = json.loads((core / 'metadata.json').read_bytes())['functions']
    tables = list(core_receipt['tables']) + extra_receipt['extra_tables']
    if len(tables) != 28 or any(c['type_schema'] != 'pg_catalog' for c in meta['columns']):
        raise ValueError('Unsupported source model')
    documents = [json.loads(p.read_bytes()) for p in sorted(contracts.glob('contract-*-PROPOSED.json'))]
    for document in documents:
        validate(document)
    orders = [o for d in documents for o in d['orders']]
    expected = {r['id']: o['item_id'] for o in orders for r in o['source_contexts']}
    if len(orders) != 138 or len(expected) != 966:
        raise ValueError('Unexpected cohort')
    runtime.mkdir(exist_ok=False)
    save(runtime / 'started.json', dict(at=now(), remote_connections=0, contract_hashes=[digest(d) for d in documents],
        source_receipts_sha256=[hashlib.sha256((p / 'export-receipt.json').read_bytes()).hexdigest() for p in (core, ingest)],
        code_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [Path(__file__), HERE / 'render_imaging_review.py', ROOT / 'database/scripts/reviewed_alias_batch.py',
             HERE / 'protocol-schema-PROPOSED.sql', HERE / 'radiography-gate-PROPOSED.sql',
             HERE / 'observe_protocol_boundaries.py', HERE / 'package-gate-PROPOSED.sql']}))
    password = secrets.token_hex(32)
    password_file = runtime / 'password.local'
    password_file.write_text(password, encoding='utf-8')
    env = dict(os.environ, PGPASSWORD=password, PGCLIENTENCODING='UTF8')
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

    def native(tool, args, log):
        with (runtime / log).open('ab') as handle:
            result = subprocess.run([str(pg_bin / (tool + '.exe')), *args], env=env, stdout=handle,
                stderr=subprocess.STDOUT, creationflags=flags, timeout=60)
        if result.returncode:
            raise RuntimeError('Local ' + tool + ' failed; inspect owned log')

    db, start_attempted = None, False
    try:
        native('initdb', ['-D', str(runtime / 'data'), '-A', 'scram-sha-256', '-U', 'postgres',
            '--locale=C', '--encoding=UTF8', '--pwfile=' + str(password_file)], 'initdb.log')
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        start_attempted = True
        native('pg_ctl', ['-D', str(runtime / 'data'), '-l', str(runtime / 'server.log'),
            '-o', f'-h 127.0.0.1 -p {port}', '-w', 'start'], 'pgctl.log')
        save(runtime / 'runtime.json', dict(host='127.0.0.1', port=port, at=now()))
        db = psycopg.connect(host='127.0.0.1', port=port, user='postgres', password=password,
            dbname='postgres', autocommit=True)
        db.execute("set timezone='UTC'; set statement_timeout='60s'")
        schemas = sorted({t.split('.')[0] for t in tables} | {'extensions'})
        for schema in schemas:
            if schema != 'public':
                db.execute('create schema ' + quote(schema))
        db.execute('create extension unaccent with schema extensions; create extension pg_trgm with schema extensions; '
            'create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls')
        db.execute('set search_path=public,extensions')
        core_fn = {f['schema'] + '.' + f['name']: f['definition'] for f in functions}
        db.execute(core_fn['core.normalized_text'])
        for table in tables:
            columns = [c for c in meta['columns'] if c['relation'] == table]
            definitions = []
            for c in columns:
                definition = quote(c['name']) + ' ' + c['type']
                if c['identity']:
                    definition += ' generated ' + ('always' if c['identity'] == 'a' else 'by default') + ' as identity'
                elif c['generated']:
                    if c['generated'] != 's':
                        raise ValueError('Unsupported generated expression')
                    definition += ' generated always as (' + c['expression'] + ') stored'
                elif c['expression']:
                    definition += ' default ' + c['expression']
                definitions.append(definition + (' not null' if c['not_null'] else ''))
            db.execute('create table ' + relation(table) + '(' + ','.join(definitions) + ')')
            source = core if table in core_receipt['tables'] else ingest
            rows = json.loads((source / (table + '.json')).read_bytes())
            insert_columns = ','.join(quote(c['name']) for c in columns if not c['generated'])
            if rows:
                db.execute('insert into ' + relation(table) + '(' + insert_columns + ') overriding system value select ' +
                    insert_columns + ' from jsonb_populate_recordset(null::' + relation(table) + ',%s::jsonb)', [Jsonb(rows)])
            mismatch = db.execute('with expected as (select value r from jsonb_array_elements(%s::jsonb)), '
                'actual as (select to_jsonb(t) r from ' + relation(table) + ' t) select count(*) from '
                '((select r from expected except all select r from actual) union all '
                '(select r from actual except all select r from expected)) x', [Jsonb(rows)]).fetchone()[0]
            if mismatch:
                raise ValueError('Source values changed loading ' + table)
        skipped_constraints = []
        for kind in ('p', 'u', 'c', 'f'):
            for constraint in [c for c in meta['constraints'] if c['contype'] == kind]:
                if kind == 'f' and constraint['foreign_relation'] not in tables:
                    skipped_constraints.append(constraint)
                    continue
                db.execute('alter table ' + relation(constraint['relation']) + ' add constraint ' +
                    quote(constraint['conname']) + ' ' + constraint['definition'])
        for index in meta['indexes']:
            db.execute(index['definition'])
        for name in ['catalog.resolve_items'] + [f'catalog.resolve_items_v{v}' for v in range(2, 7)]:
            db.execute(core_fn[name])
        for name in ('ingest.admin_exact_normalization_matches', 'public.api_admin_reprocess_exact_normalizations'):
            db.execute(json.loads((ingest / (name + '.json')).read_bytes())['definition'])
        for trigger in {t['function_name']: t for t in meta['triggers']}.values():
            db.execute(trigger['function_definition'])
        for trigger in meta['triggers']:
            db.execute(trigger['definition'])
        # This local actor exercises the actual presence/audit checks; it is not
        # an exported account and does not establish production authorization.
        db.execute('insert into auth.users(id) values(%s)', [ACTOR])
        save(runtime / 'model-limits.json', dict(skipped_constraints=skipped_constraints,
            synthetic_local_actor=True, auth_users_exported=False, audit_history_exported=False,
            permissions_and_jwt_reproduced=False, historical_normalization_runs_exported=False,
            tables=tables, triggers=len(meta['triggers']), indexes=len(meta['indexes'])))
        print(json.dumps(dict(stage='loaded', tables=len(tables), pending=extra_receipt['pending_rows'])), flush=True)

        def fingerprints(exclude_selected=False):
            result = {}
            for table in tables:
                condition = ' where t.id <> all(%s::uuid[])' if exclude_selected and table == 'ingest.normalization_runs' else ''
                params = [list(expected)] if condition else None
                result[table] = db.execute("select md5(coalesce(string_agg(h,'' order by h),'')) from "
                    '(select md5(to_jsonb(t)::text) h from ' + relation(table) + ' t' + condition + ') x', params).fetchone()[0]
            return result

        before, unselected_before = fingerprints(), fingerprints(True)
        save(runtime / 'baseline.json', before)
        db.execute('begin')
        db.execute((HERE / 'protocol-schema-PROPOSED.sql').read_text(encoding='utf-8'))
        db.execute("select set_config('pruevia.authorizing_admin',%s,true)", [ACTOR])
        source_boundaries = observe_frozen_context(db, documents[0])
        save(runtime / 'source-boundary-observations.json', source_boundaries)
        receipts = []
        for index, document in enumerate(documents, 1):
            sql = render(document)
            if sql.count('begin;\n') != 1 or not sql.endswith('rollback;\n'):
                raise ValueError('Unexpected transaction boundaries')
            # Keep the complete actual guard/write/assertion body in one outer
            # transaction. Only its transaction delimiters are removed locally.
            body = sql.replace('begin;\n', '', 1)[:-len('rollback;\n')]
            (runtime / f'import-{index:02}-ROLLBACK.sql').write_text(sql, encoding='utf-8')
            db.execute("select set_config('pruevia.authorizing_admin',%s,true),"
                       "set_config('pruevia.imaging_evaluation_contract',%s,true)", [ACTOR, digest(document)])
            results = execute_results(db, body)
            receipt_rows = [r['receipt'] for r in results if 'receipt' in r]
            if len(receipt_rows) != 1 or receipt_rows[0]['resolved'] != sum(len(o['source_contexts']) for o in document['orders']):
                raise ValueError('Incomplete importer receipt')
            receipts.extend(receipt_rows)
            save(runtime / f'receipt-{index:02}.json', receipt_rows[0])
            temporary = re.findall(r'create temporary table ([a-z_]+)', body)
            allowed = {'reviewed_aliases', 'before_policies', 'before_offers', 'imaging_orders',
                       'imaging_sites', 'imaging_contexts', 'reviewed_matches'}
            if set(temporary) != allowed or len(temporary) != len(allowed):
                raise ValueError('Owned temporary tables changed')
            for name in temporary:
                db.execute('drop table pg_temp.' + quote(name))
            print(json.dumps(dict(stage='imported_local', batch=index, resolved=receipt_rows[0]['resolved'])), flush=True)
        decisions = db.execute('select normalization_run_id,selected_item_id,metadata '
            'from ingest.normalization_decisions order by normalization_run_id').fetchall()
        actual = {str(row[0]): str(row[1]) for row in decisions}
        if actual != expected or len(decisions) != len(expected):
            raise ValueError('Actual importer decision scope differs')
        wrong_status = db.execute("select count(*) from ingest.normalization_runs where id=any(%s::uuid[]) and status<>'resolved'",
            [list(expected)]).fetchone()[0]
        if wrong_status:
            raise ValueError('Not every selected run resolved')
        after = fingerprints(True)
        protected = [t for t in tables if t not in {'catalog.items', 'catalog.item_names', 'catalog.item_aliases',
            'catalog.item_categories', 'health.services', 'health.anatomical_sites', 'health.service_anatomy',
            'ingest.normalization_candidates', 'ingest.normalization_decisions', 'audit.events'}]
        if any(after[t] != unselected_before[t] for t in protected):
            raise ValueError('Importer modified protected data')
        # Prove preservation of preexisting rows even in tables receiving inserts.
        for table in tables:
            if table in {'ingest.normalization_runs', 'auth.users', 'audit.events'}:
                continue
            source = core if table in core_receipt['tables'] else ingest
            rows = json.loads((source / (table + '.json')).read_bytes())
            lost = db.execute('select count(*) from (select value r from jsonb_array_elements(%s::jsonb) '
                'except all select to_jsonb(t) from ' + relation(table) + ' t) x', [Jsonb(rows)]).fetchone()[0]
            if lost:
                raise ValueError('Preexisting values changed: ' + table)
        db.execute((HERE / 'radiography-gate-PROPOSED.sql').read_text(encoding='utf-8'))
        observations = []
        for order in orders:
            for suffix in ('', ' INR', ' x2'):
                query = order['source_contexts'][0]['raw_text'] + suffix
                result = db.execute("select coalesce(jsonb_agg(to_jsonb(r)),'[]'::jsonb) from "
                    "catalog.resolve_items_radiography_guarded(%s,'health_diagnostics',%s::uuid,10) r",
                    [query, order['provider_brand_id']]).fetchone()[0]
                resolved = [str(r['item_id']) for r in result if r['resolution_status'] == 'resolved']
                if (not suffix and resolved != [order['item_id']]) or (suffix and resolved):
                    raise ValueError('Imported order did not satisfy resolver observation')
                observations.append(dict(query=query, rows=result))
        save(runtime / 'resolver-observations.json', observations)
        save(runtime / 'decision-observations.json', [dict(normalization_run_id=str(i), selected_item_id=str(item), metadata=m)
             for i, item, m in decisions])
        boundaries = observe_helpers(db, orders, HERE)
        save(runtime / 'helper-boundary-observations.json', boundaries)
        recovery = observe_recovery_data(db, orders, release)
        save(runtime / 'recovery-data-observations.json', recovery)
        db.execute('rollback')
        if fingerprints() != before:
            raise ValueError('Rollback did not restore all 28 table baselines')
        summary = dict(at=now(), orders=len(orders), resolved_local=len(expected), remaining_local=3898-len(expected),
            batches=len(receipts), actual_importer_executed=True, existing_rows_preserved=True,
            protected_data_preserved=True, rollback_restored_tables=28, resolver_observations=len(observations),
            production_rows_closed=0, remote_connections=0, public_rpc_chain_executed=False,
            selection_observations=len(boundaries['selection_observations']),
            diagnostic_package_observations=len(boundaries['package_observations']),
            source_mismatch_rejections=len(source_boundaries), recovery_data_observed=True,
            security_boundary_tested=False, sequence_advances_rolled_back=False)
        save(runtime / 'summary.json', summary)
        print(json.dumps(summary), flush=True)
    except Exception as error:
        save(runtime / 'error.json', dict(at=now(), type=type(error).__name__, sqlstate=getattr(error, 'sqlstate', None),
            message=str(error)[:1600], remote_connections=0))
        raise
    finally:
        if db:
            db.close()
        if start_attempted and (runtime / 'data/postmaster.pid').exists():
            native('pg_ctl', ['-D', str(runtime / 'data'), '-m', 'fast', '-w', 'stop'], 'pgctl-stop.log')
        password_file.unlink(missing_ok=True)
        if (runtime / 'data/postmaster.pid').exists():
            raise RuntimeError('Owned local server is still running')
        save(runtime / 'shutdown.json', dict(at=now(), server_stopped=True, password_file_removed=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('core', 'ingest', 'contracts', 'runtime', 'pg-bin', 'release'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    run(args.core.resolve(), args.ingest.resolve(), args.contracts.resolve(), args.runtime.resolve(),
        args.pg_bin.resolve(), args.release.resolve())
