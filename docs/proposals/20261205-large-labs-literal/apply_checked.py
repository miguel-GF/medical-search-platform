"""Apply literal contracts in groups, checking every existing search after each group.

usage: apply_checked.py CONTRACT_DIR OUT_DIR [GROUP_SIZE]
* Saves a baseline of the top result/status of every active concept name before writing.
* Applies each contract in its own COMMIT transaction (render_literal --apply semantics).
* After each group, re-runs the baseline searches; any change stops the run and lists the
  group's review ids so its concepts can be hidden (recovery in README).
Already applied contracts (receipt present in OUT_DIR) are skipped, so the run can resume.
"""
import json, re, sys, time
from pathlib import Path
from uuid import UUID
import httpx
sys.path.insert(0, 'database/scripts')
sys.path.insert(0, 'docs/proposals/20261205-large-labs-literal')
from publish_denue_bulk_linked import management_token
from dotenv import dotenv_values
from reviewed_alias_batch import q
from render_literal import render

cdir, out = Path(sys.argv[1]), Path(sys.argv[2])
size = int(sys.argv[3]) if len(sys.argv) > 3 else 10
out.mkdir(parents=True, exist_ok=True)
docs = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(cdir.glob('contract-*.json'))]
admin = str(UUID(dotenv_values('apps/api/.dev.vars')['ADMIN_USER_IDS'].split(',')[0].strip()))
TOP = "coalesce(x.r->'candidates'->0->>'service_id','')||'|'||coalesce(x.r->>'status','')"


def receipt_path(doc):
    return out / (doc['review_id'].replace(':', '-') + '.receipt.json')


with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=600) as c:
    def run(sql):
        r = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': sql})
        if r.status_code not in (200, 201):
            raise SystemExit('HTTP %s %s' % (r.status_code, re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '<uuid>', r.text)[:500]))
        return r.json()

    def read_retry(sql, tries=5):
        # read-only search queries: retry gateway timeouts and dropped connections
        for k in range(tries):
            try:
                return run(sql)
            except (SystemExit, httpx.HTTPError) as e:
                if k == tries - 1:
                    raise
                print('  retry search slice:', str(e)[:60], flush=True)
                time.sleep(20 * (k + 1))

    def searches(names):
        result = {}
        items = list(names.items())
        for lo in range(0, len(items), 60):
            vals = ','.join('(' + q(i) + ',' + q(n) + ')' for i, n in items[lo:lo + 60])
            m = read_retry("set statement_timeout='300s';\nselect jsonb_object_agg(o.id, " + TOP + ") as m from (values " + vals +
                    ") o(id,name) cross join lateral (select public.api_resolve_search(o.name,'health_diagnostics',null,null,null,3) r) x")[0]['m']
            result.update(m or {})
        return result

    base_file = out / 'baseline.json'
    if base_file.exists():
        baseline = json.loads(base_file.read_text(encoding='utf-8'))
    else:
        names = {r['id']: r['name'] for r in run(
            "select i.id::text id, n.name from catalog.items i join catalog.item_names n on n.item_id=i.id and n.is_primary "
            "where i.status='active'")}
        baseline = {'names': names, 'top': searches(names)}
        base_file.write_text(json.dumps(baseline, ensure_ascii=False), encoding='utf-8')
        print('baseline', len(names), flush=True)

    pending = [d for d in docs if not receipt_path(d).exists()]

    def check(ids):
        after = searches(baseline['names'])
        changed = {k: (v, after.get(k)) for k, v in baseline['top'].items() if after.get(k) != v}
        print('group check: changed', len(changed), flush=True)
        if changed:
            (out / 'regression.json').write_text(json.dumps({'group': ids, 'changed': changed},
                                                            ensure_ascii=False, indent=1), encoding='utf-8')
            raise SystemExit('existing search changed; stopping (see regression.json)')

    if len(pending) < len(docs):
        check(['resume: contracts applied before this run'])
    for lo in range(0, len(pending), size):
        group = pending[lo:lo + size]
        for d in group:
            sql = render(d, apply=True).replace('begin;', 'begin;\nset local pruevia.authorizing_admin=' + q(admin) + ';', 1)
            t = time.time()
            res = run(sql)[-1]['receipt']
            receipt_path(d).write_text(json.dumps(res), encoding='utf-8')
            print(d['review_id'], res['resolved'], 'rows %.0fs' % (time.time() - t), flush=True)
        check([d['review_id'] for d in group])
    print('all applied', flush=True)
