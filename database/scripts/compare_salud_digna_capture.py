"""Compare public Salud Digna captures and frozen proposals; never publish data."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from normalization_memory import normalize_text, now

ROOT = Path(__file__).resolve().parents[2]
CLINICAL = ('Estudio', 'Descripcion', 'Preparacion')
PATIENT = ('IdPaciente', 'IdPacienteSisPrev')


def read_capture(path: Path) -> dict:
    path.resolve().relative_to(ROOT / 'collectors/artifacts')
    if path.stat().st_size > 256 * 1024 * 1024:
        raise ValueError('Capture exceeds its byte bound')
    result = {}
    with path.open(encoding='utf-8') as source:
        for line in source:
            row = json.loads(line)
            if len(result) >= 100000:
                raise ValueError('Capture exceeds its row bound')
            payload = row['payload']
            raw = payload.get('raw_study') or {}
            if any(raw.get(key) not in (None, 0, '') for key in PATIENT):
                raise ValueError('Public source unexpectedly contains patient identifiers')
            key = (row['record_type'], row['external_record_id'])
            if key in result:
                raise ValueError('Duplicate capture identity requires explicit review')
            content = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
            if hashlib.sha256(content).hexdigest() != row['record_hash']:
                raise ValueError('Capture payload hash changed')
            result[key] = row
    return result


def compare(before: Path, after: Path, contracts: Path, output: Path, additional_captures: list[Path]) -> dict:
    output.resolve().relative_to(ROOT / 'collectors/artifacts')
    contracts.resolve().relative_to(ROOT / 'collectors/artifacts')
    old, new = read_capture(before), read_capture(after)
    changes = []
    for key in sorted(old.keys() & new.keys()):
        a, b = old[key]['payload'], new[key]['payload']
        if a != b:
            ra, rb = a.get('raw_study') or {}, b.get('raw_study') or {}
            changes.append(dict(record_type=key[0], external_record_id=key[1],
                changed_payload_fields=sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)),
                changed_raw_study_fields=sorted(k for k in set(ra) | set(rb) if ra.get(k) != rb.get(k)),
                clinical_fields_changed=[k for k in CLINICAL if ra.get(k) != rb.get(k)],
                prices_changed=a.get('prices') != b.get('prices')))
    by_title = defaultdict(list)
    for row in new.values():
        raw = row['payload'].get('raw_study') or {}
        if raw.get('Estudio') == 'RAYOS X':
            by_title[normalize_text(raw.get('Descripcion') or '')].append(row)
    checks = []
    by_context = defaultdict(list)
    captures = [after, *additional_captures]
    for capture in captures:
        for row in read_capture(capture).values():
            raw = row['payload'].get('raw_study') or {}
            if raw.get('Estudio') == 'RAYOS X':
                by_context[(row['source_url'], normalize_text(raw.get('Descripcion') or ''))].append(row)
    context_checks = []
    for path in sorted(contracts.glob('contract-*-PROPOSED.json')):
        document = json.loads(path.read_bytes())
        for order in document['orders']:
            current = by_title.get(order['normalized_alias'], [])
            frozen = [c['clinical_context']['raw_study'] for c in order['source_contexts']]
            matched = bool(current) and all(
                all(all((r['payload'].get('raw_study') or {}).get(k) == original.get(k)
                        for k in CLINICAL) for r in current) for original in frozen)
            checks.append(dict(item_id=order['item_id'], normalized_alias=order['normalized_alias'],
                current_records=len(current), all_frozen_clinical_fields_match=matched))
            for context in order['source_contexts']:
                current_context = by_context.get((context['source_url'], context['normalized_input']), [])
                original = context['clinical_context']['raw_study']
                context_checks.append(dict(normalization_run_id=context['id'],
                    source_url=context['source_url'], item_id=order['item_id'],
                    current_records=len(current_context),
                    frozen_clinical_fields_match=bool(current_context) and all(
                        all((r['payload'].get('raw_study') or {}).get(k) == original.get(k)
                            for k in CLINICAL) for r in current_context)))
    result = dict(at=now(), read_only=True, production_writes=0,
        before_sha256=hashlib.sha256(before.read_bytes()).hexdigest(),
        after_sha256=hashlib.sha256(after.read_bytes()).hexdigest(),
        before_rows=len(old), after_rows=len(new),
        added=[list(k) for k in sorted(new.keys() - old.keys())],
        removed=[list(k) for k in sorted(old.keys() - new.keys())], changes=changes,
        proposed_orders=len(checks), current_source_matches=sum(c['all_frozen_clinical_fields_match'] for c in checks),
        order_checks=checks,
        context_checks=context_checks,
        proposed_contexts=len(context_checks),
        matching_contexts=sum(c['frozen_clinical_fields_match'] for c in context_checks),
        context_capture_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in captures},
        limits=['Historical capture comparison covers one clinic; additional captures only check proposal contexts',
                'Provider capture is evidence, not clinical equivalence or commercial approval',
                'No prices, policies, offers or source records were updated in the database'])
    with output.open('x', encoding='utf-8') as target:
        json.dump(result, target, ensure_ascii=False, indent=2)
    return {k: v for k, v in result.items() if k not in {'order_checks', 'context_checks', 'changes'}} | {
        'changed_records': len(changes), 'changed_clinical_records': sum(bool(c['clinical_fields_changed']) for c in changes)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('before', 'after', 'contracts', 'output'):
        parser.add_argument('--' + flag, type=Path, required=True)
    parser.add_argument('--additional-capture', type=Path, action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(compare(args.before.resolve(), args.after.resolve(), args.contracts.resolve(),
                             args.output.resolve(), [p.resolve() for p in args.additional_capture]), ensure_ascii=True))
