"""Export pending crawler labels of the large labs with the resolver's proposal (read-only).

usage: export_pending.py OUT_JSONL
Each line: b (brand id), l (normalized input), raw (provider titles), n (pending rows),
dept (provider department/category), proposal (top candidate of api_resolve_search on the
title: service_id, status, name), used only as a proposal for review.
"""
import json, sys
import httpx
sys.path.insert(0, 'database/scripts')
from publish_denue_bulk_linked import management_token
from reviewed_alias_batch import q

BRANDS = ('ab44ecd3-3bbd-5171-920b-7f0d47861db3', 'edad5c4c-9cb7-5098-bb6d-4d9f58907cbc',
          'f86e479a-548d-5ef9-a689-ee7cf8b78a05', '44bf5c74-20ae-5f71-9a2d-9c3973c7c1cd')
PENDING = """
select nr.provider_brand_id::text b, nr.normalized_input l, array_agg(distinct nr.raw_text) raw, count(*) n,
 min(coalesce(rr.payload->>'department', rr.payload->>'category', '')) dept
from ingest.normalization_runs nr join ingest.raw_records rr on rr.id=nr.raw_record_id
where nr.input_type='crawler' and nr.status in ('pending','ambiguous','no_match')
 and nr.provider_brand_id in (%s)
 and not exists(select 1 from ingest.normalization_decisions d where d.normalization_run_id=nr.id
  and d.decision_type in ('automatic','manual','ambiguous','rejected','no_match'))
group by 1,2 order by 1,2""" % ','.join(q(b) + '::uuid' for b in BRANDS)


def main():
    with httpx.Client(base_url='https://api.supabase.com', timeout=600,
                      headers={'Authorization': 'Bearer ' + management_token()}) as c:
        def run(sql):
            r = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': sql})
            if r.status_code not in (200, 201):
                raise SystemExit('HTTP %s %s' % (r.status_code, r.text[:300]))
            return r.json()
        rows = run("set statement_timeout='300s';\n" + PENDING)
        for lo in range(0, len(rows), 150):
            part = rows[lo:lo + 150]
            vals = ','.join('(%d,%s)' % (i, q(r['raw'][0])) for i, r in enumerate(part))
            res = run("set statement_timeout='300s';\nselect o.i, x.r->>'status' st, x.r->'candidates'->0->>'service_id' sid, "
                      "x.r->'candidates'->0->>'display_name' nm, x.r->'candidates'->0->>'confidence' cf from (values " + vals + ") o(i,t) cross join lateral "
                      "(select public.api_resolve_search(o.t,'health_diagnostics',null,null,null,3) r) x")
            for p in res:
                part[p['i']]['proposal'] = {'status': p['st'], 'service_id': p['sid'], 'name': p['nm'], 'confidence': p['cf']}
            print(lo + len(part), '/', len(rows), file=sys.stderr, flush=True)
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
