"""Local observations of the real SQL helpers, using explicit diagnostic payloads.

Payloads are diagnostic inputs, not real RPC responses or commercial offers.
This module cannot establish HTTP, OCR extraction or production authorization.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from psycopg.types.json import Jsonb

from render_imaging_review import digest, render, validate


def observe_frozen_context(db, document: dict) -> list:
    """Try changed snapshots before any eligible source run is processed."""
    observations = []
    for kind in ('preparation', 'source_url', 'source_policy'):
        changed = copy.deepcopy(document)
        context = changed['orders'][0]['source_contexts'][0]
        if kind == 'preparation':
            previous = context['clinical_context']['raw_study'].get('Preparacion')
            context['clinical_context']['raw_study']['Preparacion'] = 'NINGUNA' if previous != 'NINGUNA' else ''
        elif kind == 'source_url':
            context['source_url'] += '/diagnostic-changed-source'
        else:
            context['source_usage_policy_status'] = 'diagnostic_changed'
        validate(changed)
        sql = render(changed)
        if sql.count('begin;\n') != 1 or not sql.endswith('rollback;\n'):
            raise ValueError('Unexpected observation boundaries')
        body = sql.replace('begin;\n', '', 1)[:-len('rollback;\n')]
        db.execute('savepoint frozen_context_observation')
        rejected = False
        try:
            db.execute("select set_config('pruevia.imaging_evaluation_contract',%s,true)", [digest(changed)])
            db.execute(body, prepare=False)
        except Exception as error:
            if getattr(error, 'sqlstate', None) != 'P0001' or 'Frozen imaging evidence or eligibility changed' not in str(error):
                raise
            rejected = True
        finally:
            db.execute('rollback to savepoint frozen_context_observation')
            db.execute('release savepoint frozen_context_observation')
        if not rejected:
            raise ValueError('Changed frozen source evidence was accepted')
        observations.append(dict(kind=kind, actual_sql_guard_rejected=True))
    return observations


def observe_helpers(db, orders: list, here: Path) -> dict:
    source = (here / 'package-gate-PROPOSED.sql').read_text(encoding='utf-8')
    marker = '-- New Worker entry keeps both the pre-normalization originals and resolver inputs.'
    if source.count(marker) != 1:
        raise ValueError('Package helper boundary changed')
    # Execute its unchanged actual definition. The Worker entry below the marker
    # depends on the complete public RPC chain, which is not cloned here.
    db.execute(source.split(marker, 1)[0])
    selections, packages = [], []
    for order in orders:
        title, item = order['source_contexts'][0]['raw_text'], order['item_id']
        for kind, query, allowed in (
            ('literal', title, True), ('added_INR', title + ' INR', False),
            ('added_quantity', title + ' x2', False), ('added_side', title + ' izquierda', False),
            ('added_contrast', title + ' con contraste', False),
        ):
            actual = db.execute('select public.api_validate_radiography_selection(%s,%s::uuid)', [query, item]).fetchone()[0]
            if actual.get('selection_allowed') is not allowed:
                raise ValueError('Selection helper bypassed source requirements')
            selections.append(dict(kind=kind, item_id=item, query=query, result=actual))
        # The input shape follows the exported public package contract. The
        # sentinel is intentionally not a real price or availability assertion.
        payload = dict(items=[dict(index=1, input=title, status='resolved', reason_code=None,
            candidates=[dict(service_id=item, resolution_status='resolved')])],
            offers=[dict(item_index=1, item_id=item, diagnostic_sentinel=True)])
        for kind, originals, status, offer_count in (
            ('literal', [title], 'resolved', 1),
            ('original_requirement_removed_by_correction', [title + ' INR'], 'no_match', 0),
            ('quantity_removed_by_correction', [title + ' x2'], 'no_match', 0),
            ('missing_original_mapping', [], 'ambiguous', 0),
        ):
            actual = db.execute('select public.guard_radiography_package(%s,%s)', [Jsonb(payload), Jsonb(originals)]).fetchone()[0]
            if actual['items'][0]['status'] != status or len(actual['offers']) != offer_count:
                raise ValueError('Original package requirement or diagnostic offer was mishandled')
            if kind == 'literal' and (actual['items'] != payload['items'] or actual['offers'] != payload['offers']):
                raise ValueError('Literal package data changed')
            packages.append(dict(kind=kind, item_id=item, originals=originals, result=actual))
    first = orders[0]
    # A post-import edit to the typed service must invalidate literal approval.
    db.execute('savepoint changed_service_observation')
    try:
        db.execute("update health.services set laterality='left' where catalog_item_id=%s::uuid", [first['item_id']])
        result = db.execute('select public.api_validate_radiography_selection(%s,%s::uuid)',
            [first['source_contexts'][0]['raw_text'], first['item_id']]).fetchone()[0]
        if result.get('selection_allowed') is not False or result.get('gate') != 'clarify':
            raise ValueError('Changed service inherited the original approval')
    finally:
        db.execute('rollback to savepoint changed_service_observation')
        db.execute('release savepoint changed_service_observation')
    immutable = []
    for table, key in (('health.imaging_protocols', 'service_id'), ('health.imaging_protocol_views', 'service_id')):
        db.execute('savepoint immutable_observation')
        rejected = False
        try:
            db.execute('update ' + table + ' set ' + key + '=' + key + ' where ' + key + '=%s::uuid', [first['item_id']])
        except Exception as error:
            if getattr(error, 'sqlstate', None) != 'P0001' or 'immutable' not in str(error).lower():
                raise
            rejected = True
        finally:
            db.execute('rollback to savepoint immutable_observation')
            db.execute('release savepoint immutable_observation')
        if not rejected:
            raise ValueError('Reviewed protocol was mutable')
        immutable.append(dict(table=table, update_rejected=True))
    return dict(selection_observations=selections, package_observations=packages,
                changed_service_invalidates_approval=True, immutable_observations=immutable,
                payloads_are_diagnostic=True, real_commercial_offers_tested=False,
                public_rpc_chain_executed=False, actual_ocr_extraction_executed=False)


def observe_recovery_data(db, orders: list, release: Path) -> dict:
    manifest = json.loads((release / 'release-manifest.json').read_bytes())
    path = release / 'recovery-ROLLBACK.sql'
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest['files_sha256'][path.name]:
        raise ValueError('Recovery candidate changed')
    sql = path.read_text(encoding='utf-8')
    marker = '-- RESTORE ORIGINAL FUNCTIONS'
    if sql.count('begin;\n') != 1 or sql.count(marker) != 1:
        raise ValueError('Recovery boundary changed')
    data_body = sql.split(marker, 1)[0].replace('begin;\n', '', 1)
    ids = [o['item_id'] for o in orders]
    before = db.execute('select count(*) from ingest.normalization_decisions').fetchone()[0]
    db.execute('savepoint recovery_data_observation')
    try:
        db.execute(data_body, prepare=False)
        hidden = db.execute("select count(*) from catalog.items where id=any(%s::uuid[]) and status='hidden'", [ids]).fetchone()[0]
        aliases = db.execute("select count(*) from catalog.item_aliases where item_id=any(%s::uuid[]) and status='approved'", [ids]).fetchone()[0]
        after = db.execute('select count(*) from ingest.normalization_decisions').fetchone()[0]
        gates = [db.execute('select public.api_validate_radiography_selection(%s,%s::uuid)',
            [o['source_contexts'][0]['raw_text'], o['item_id']]).fetchone()[0] for o in orders]
        if hidden != len(orders) or aliases or after != before or any(g['selection_allowed'] for g in gates):
            raise ValueError('Data suspension did not preserve decisions and reject new selections')
    finally:
        db.execute('rollback to savepoint recovery_data_observation')
        db.execute('release savepoint recovery_data_observation')
    return dict(hidden_identities=hidden, remaining_approved_aliases=aliases, retained_decisions=after,
        blocked_selections=len(gates), savepoint_restored=True,
        original_six_functions_restoration_executed=False, worker_restoration_executed=False)
