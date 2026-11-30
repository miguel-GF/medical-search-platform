"""Export the complete public crawler backlog without rebuilding review memory.

Read-only, keyset pagination. This deliberately avoids the administrative group's
candidate-count query: source evidence must remain available when that query or
an unrelated historical review cannot be read. No equivalence or offer is approved.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import httpx

from normalization_memory import context_sql, digest, now
from publish_denue_bulk_linked import management_token
from render_ingest_artifact import q
from run_local_review_queue import query, save


ROOT = Path(__file__).resolve().parents[2]


def export(client: httpx.Client, ref: str, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    # Reserve the observation before the first request; never overwrite an attempt.
    with (output / 'started.json').open('x', encoding='utf-8') as handle:
        json.dump({'at': now(), 'project_ref': ref, 'database_writes': False}, handle)
    controls = [ROOT / 'collectors/artifacts/local-review-queue' / name
                for name in ('queue.json', 'STOP')]
    pins = [hashlib.sha256(path.read_bytes()).hexdigest() for path in controls]
    baseline_sql = (ROOT / 'database/reports/puebla_growth_baseline.sql').read_text(encoding='utf-8')
    before = query(client, ref, baseline_sql)[0]['baseline']
    save(output / 'baseline-before.json', before)
    rows, pages, last_id = [], [], None
    while len(rows) < 100000:
        after = '' if last_id is None else ' and nr.id>' + q(last_id) + '::uuid'
        page = query(client, ref, f"""select nr.id,nr.provider_brand_id,
          nr.normalized_input,nr.raw_text,nr.input_type,nr.status,
          b.name as provider_brand_name,s.name as source_name,s.source_type,
          s.usage_policy_status as source_usage_policy_status,
          coalesce(nullif(rd.source_url,''),nullif(rr.payload->>'source_url',''),
                   nullif(rr.payload->>'product_url','')) as source_url,
          {context_sql()} as clinical_context
          from ingest.normalization_runs nr
          join ingest.raw_records rr on rr.id=nr.raw_record_id
          left join core.provider_brands b on b.id=nr.provider_brand_id
          left join ingest.sources s on s.id=rr.source_id
          left join ingest.raw_documents rd on rd.id=rr.raw_document_id
          where nr.input_type='crawler' and nr.status in ('pending','ambiguous','no_match')
            and not exists(select 1 from ingest.normalization_decisions nd
              where nd.normalization_run_id=nr.id and nd.decision_type in
              ('automatic','manual','ambiguous','rejected','no_match'))
          {after} order by nr.id limit 250""")
        if any(row['clinical_context'].get('patient_data_present') for row in page):
            raise ValueError('Private context detected; export stopped before saving that page')
        if page and last_id is not None and page[0]['id'] <= last_id:
            raise ValueError('Pagination did not advance')
        pages.append({'after_uuid': last_id, 'rows': len(page), 'sha256': digest(page)})
        save(output / f'page-{len(pages):03}.json', page)
        rows.extend(page)
        print(json.dumps({'stage': 'contexts', 'pages': len(pages), 'rows': len(rows)}), flush=True)
        if len(page) < 250:
            break
        last_id = page[-1]['id']
    else:
        raise ValueError('Export bound exceeded; do not report a complete inventory')
    if len(rows) != before['pending_crawler_rows'] or len({row['id'] for row in rows}) != len(rows):
        raise ValueError('Export does not match the complete pending count')
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row['provider_brand_id'], row['normalized_input'])].append(row)
    groups = []
    for (provider, label), contexts in grouped.items():
        groups.append({
            'provider_brand_id': provider, 'normalized_input': label,
            'provider_brand_name': contexts[0]['provider_brand_name'],
            'sample_raw_text': contexts[0]['raw_text'], 'occurrence_count': len(contexts),
            'context_ids': [row['id'] for row in contexts],
            'clinical_context_variants': len({digest(row['clinical_context']) for row in contexts}),
        })
    groups.sort(key=lambda group: (-group['occurrence_count'], group['provider_brand_id'] or '',
                                   group['normalized_input'] or ''))
    after = query(client, ref, baseline_sql)[0]['baseline']
    save(output / 'baseline-after.json', after)
    # Physical size can change during ordinary PostgreSQL maintenance after restore.
    # Preserve both values, but require every logical baseline field to stay equal.
    logical = lambda baseline: {k: v for k, v in baseline.items() if k != 'database_size_bytes'}
    if logical(before) != logical(after):
        raise ValueError('Concurrent logical state change; inventory is not a stable cut')
    if pins != [hashlib.sha256(path.read_bytes()).hexdigest() for path in controls]:
        raise ValueError('Queue or STOP changed during export')
    save(output / 'pending-contexts.json', rows)
    save(output / 'groups.json', groups)
    save(output / 'pagination.json', pages)
    receipt = {'at': now(), 'project_ref': ref, 'groups': len(groups), 'rows': len(rows),
               'logical_baseline_unchanged': True, 'queue_and_stop_unchanged': True,
               'database_writes': False, 'clinical_approvals': 0, 'memory_rebuilt': False,
               'physical_size_before': before['database_size_bytes'],
               'physical_size_after': after['database_size_bytes']}
    save(output / 'verified.json', receipt)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-ref', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    ref = (ROOT / 'database/supabase/.temp/project-ref').read_text().strip()
    if args.project_ref != ref:
        parser.error('Requested project differs from the linked project')
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'collectors/artifacts'):
        parser.error('Output must be inside collectors/artifacts')
    with httpx.Client(base_url='https://api.supabase.com',
                      headers={'Authorization': 'Bearer ' + management_token()}, timeout=45) as client:
        receipt = export(client, ref, output)
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
