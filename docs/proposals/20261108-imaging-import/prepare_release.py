"""Freeze a reviewable evaluation/recovery package locally; no remote operations."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from render_imaging_review import ROOT, digest, render, validate
from render_ingest_artifact import q


def prepare(candidate: Path, contracts: Path, snapshot: Path, output: Path, baseline: Path):
    for path in (candidate, contracts, snapshot, output, baseline):
        path.resolve().relative_to(ROOT / 'collectors/artifacts')
    metadata = json.loads((candidate / 'prepared.json').read_bytes())
    baseline_value = json.loads(baseline.read_bytes())
    baseline_value = baseline_value.get('baseline', baseline_value)
    if not all(type(baseline_value.get(key)) is int for key in ('active_catalog_items', 'pending_crawler_rows')):
        raise ValueError('An explicit observed production baseline is required')
    integration = (candidate / 'integration-ROLLBACK-PROPOSED.sql').read_text(encoding='utf-8')
    if hashlib.sha256(integration.encode()).hexdigest() != metadata['sql_sha256']:
        raise ValueError('Integration changed')
    if hashlib.sha256(snapshot.read_bytes()).hexdigest() != metadata['snapshot_sha256']:
        raise ValueError('Function snapshot changed')
    for name, expected in metadata['source_hashes'].items():
        if hashlib.sha256((ROOT / 'apps/api/src' / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Root API source changed')
    documents = [json.loads(p.read_bytes()) for p in sorted(contracts.glob('contract-*-PROPOSED.json'))]
    for document in documents:
        validate(document)
    orders = [o for d in documents for o in d['orders']]
    if len(orders) != 138 or sum(len(o['source_contexts']) for o in orders) != 966:
        raise ValueError('Unexpected cohort')
    if integration.count('begin;\n') != 1 or not integration.endswith('rollback;\n'):
        raise ValueError('Integration boundaries changed')
    output.mkdir(exist_ok=False, parents=True)
    body = integration[:-len('rollback;\n')]
    for document in documents:
        sql = render(document)
        if sql.count('begin;\n') != 1 or not sql.endswith('rollback;\n'):
            raise ValueError('Importer boundaries changed')
        body += "\nselect set_config('pruevia.imaging_evaluation_contract'," + q(digest(document)) + ',true);\n'
        body += sql.replace('begin;\n', '', 1)[:-len('rollback;\n')]
        temporary = re.findall(r'create temporary table ([a-z_]+)', sql)
        if set(temporary) != {'reviewed_aliases', 'before_policies', 'before_offers',
            'imaging_orders', 'imaging_sites', 'imaging_contexts', 'reviewed_matches'}:
            raise ValueError('Temporary table set changed')
        body += '\n' + ''.join('drop table pg_temp.' + name + ';\n' for name in temporary)
    # No persistent migration/apply file: activation additionally needs the
    # coordinated Worker change, final verification and explicit D-006 approval.
    evaluation = ('-- REVIEW PACKAGE ONLY. Requires D-006 approval before remote evaluation.\n'
        '-- Caller must provide pruevia.authorizing_admin through its private runner.\n' + body + '\nrollback;\n')
    (output / 'evaluation-ROLLBACK.sql').write_text(evaluation, encoding='utf-8')
    ids = ','.join(q(o['item_id']) + '::uuid' for o in orders)
    original_functions = json.loads(snapshot.read_bytes())
    restored = []
    for pin in metadata['pinned_functions']:
        if (pin['schema'], pin['proname']) == ('catalog', 'resolve_items_v6'):
            continue
        original, = [f for f in original_functions if (f['schema'], f['proname']) == (pin['schema'], pin['proname'])]
        restored.append(original['definition'].rstrip().removesuffix(';') + ';\n')
    if len(restored) != 6:
        raise ValueError('Recovery scope changed')
    recovery = f"""-- REVIEW ONLY. Disable the Worker guard flag and restore its pinned deployment first.
-- Run only after verified activation of this exact batch; preserve evidence/history.
begin;
set local lock_timeout='250ms';
set local statement_timeout='10s';
do $$ begin
 if (select count(*) from catalog.items where id in ({ids}))<>138
  or exists(select 1 from supply.offers where catalog_item_id in ({ids}))
 then raise exception 'Recovery scope changed; do not deactivate unseen offers'; end if;
end $$;
update catalog.item_aliases set status='rejected' where item_id in ({ids}) and status='approved';
update catalog.items set status='hidden' where id in ({ids});
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
 select 'system','catalog.imaging_release_suspended','catalog','items',id,
 'pruevia:imaging-release:20261108:recovery',jsonb_build_object('history_preserved',true,
 'normalization_decisions_preserved',true,'reason','Suspensión de la publicación de imagen D-006')
 from catalog.items where id in ({ids});
-- RESTORE ORIGINAL FUNCTIONS
{''.join(restored)}
rollback;
"""
    (output / 'recovery-ROLLBACK.sql').write_text(recovery, encoding='utf-8')
    result = dict(proposal_only=True, remote_operations=0, orders=138, source_rows=966,
        expected_pending_after_activation=baseline_value['pending_crawler_rows']-966,
        expected_active_items_after_activation=baseline_value['active_catalog_items']+138,
        baseline_sha256=hashlib.sha256(baseline.read_bytes()).hexdigest(),
        existing_function_replacements=6, new_protocol_tables=2,
        candidate_sql_sha256=metadata['sql_sha256'],
        contract_hashes=[digest(d) for d in documents], api_source_hashes=metadata['source_hashes'],
        api_candidate_hashes=metadata['candidate_hashes'], required_flag='RADIOGRAPHY_PROTOCOL_GUARD_ENABLED=true',
        commercial_offers_created=0, deployment_authorized_by_this_file=False,
        public_rpc_evaluation_still_required=True,
        recovery_limit='Suspend new identities/aliases and restore six functions; retain source decisions/history. '
                       'Not a deletion or a reset of pending counters.',
        files_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.glob('*.sql')})
    (output / 'release-manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('candidate', 'contracts', 'snapshot', 'output', 'baseline'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.candidate, args.contracts, args.snapshot, args.output, args.baseline), ensure_ascii=True))
