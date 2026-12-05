"""Rollback evaluation of literal imaging contracts plus public search probes, or apply.

usage: literal_probe.py CONTRACT_DIR OUT_DIR [--apply]
Evaluation: each request imports all contracts and runs one probe slice, then ROLLBACK.
Apply: one COMMIT transaction per contract, stopping at the first failure.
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
apply = '--apply' in sys.argv
out.mkdir(parents=True, exist_ok=True)
docs = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(cdir.glob(sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else 'contract-*.json'))]
new = {o['item_id']: o['canonical_name'] for d in docs for o in d['orders'] if not o['existing']}
ids = ','.join(q(i) + '::uuid' for i in new) or 'null::uuid'
admin = str(UUID(dotenv_values('apps/api/.dev.vars')['ADMIN_USER_IDS'].split(',')[0].strip()))
TOP = "coalesce(x.r->'candidates'->0->>'service_id','')||'|'||coalesce(x.r->>'status','')"
NOCOMMIT = re.compile(r'(^|;)\s*commit\s*;', re.I | re.M)


def existing_sql(offset, limit):
    return ("select jsonb_object_agg(n.item_id::text, " + TOP + ") as m from (select n.item_id, n.name "
            "from catalog.item_names n join catalog.items i on i.id=n.item_id and n.is_primary and i.status='active' "
            "where i.id not in (" + ids + ") order by n.item_id offset " + str(offset) + " limit " + str(limit) + ") n "
            "cross join lateral (select public.api_resolve_search(n.name, 'health_diagnostics', null, null, null, 3) r) x")


def new_sql(suffix, pairs):
    vals = ','.join('(' + q(i) + ',' + q(n) + ')' for i, n in pairs)
    return ("select jsonb_object_agg(o.id, " + TOP + ") as m from (values " + vals + ") o(id,name) cross join lateral "
            "(select public.api_resolve_search(o.name" + suffix + ", 'health_diagnostics', null, null, null, 3) r) x")


def body(doc, commit):
    sql = render(doc, apply=commit)
    assert sql.startswith('begin;') and sql.rstrip().endswith('commit;' if commit else 'rollback;')
    return sql.replace('begin;', 'begin;\nset local pruevia.authorizing_admin=' + q(admin) + ';', 1)


with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=120) as c:
    def run(sql):
        r = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': sql})
        if r.status_code not in (200, 201):
            raise SystemExit('HTTP %s %s' % (r.status_code, re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '<uuid>', r.text)[:400]))
        return r.json()

    if apply:
        total = 0
        for d in docs:
            res = run(body(d, True))[-1]['receipt']
            (out / (d['review_id'].replace(':', '-') + '.receipt.json')).write_text(json.dumps(res), encoding='utf-8')
            print(d['review_id'], res, flush=True)
            total += res['resolved']
        print('resolved total', total)
        raise SystemExit(0)

    # One combined rollback body: every contract in sequence, temp tables dropped between.
    combined = 'begin;\nset local pruevia.authorizing_admin=' + q(admin) + ';\n'
    for d in docs:
        sql = render(d)
        inner = sql.split('begin;', 1)[1].rstrip()[:-len('rollback;')]
        temps = re.findall(r'create temporary table ([a-z_]+)', sql)
        combined += inner + '\n' + ''.join('drop table if exists pg_temp.' + t + ';\n' for t in temps)
    assert not NOCOMMIT.search(combined)

    def in_tx(select):
        sql = combined + "set local statement_timeout='90s';\n" + select + ';\nrollback;\n'
        assert not NOCOMMIT.search(sql)
        t = time.time(); m = run(sql)[-1]['m']
        print('  tx %.0fs' % (time.time() - t), flush=True)
        return m or {}

    print('import-only', in_tx("select jsonb_build_object('n',(select count(*) from catalog.items where id in (" + ids + "))) as m"))
    before, after = {}, {}
    for off in range(0, 2000, 100):
        m = run("set statement_timeout='90s';\n" + existing_sql(off, 100))[-1]['m']
        if not m:
            break
        before.update(m); after.update(in_tx(existing_sql(off, 100)))
    pairs = list(new.items())
    pos, neg = {}, {}
    for lo in range(0, len(pairs), 70):
        pos.update(in_tx(new_sql('', pairs[lo:lo + 70])))
        neg.update(in_tx(new_sql(" || ' con marcapasos'", pairs[lo:lo + 70])))

changed = {k: (before[k], after.get(k)) for k in before if before[k] != after.get(k)}
pos_fail = {new[i]: pos.get(i) for i in new if pos.get(i) != i + '|resolved'}
neg_bad = [new[i] for i in new if neg.get(i) == i + '|resolved']
result = {'existing_checked': len(before), 'existing_changed': len(changed), 'changed_examples': dict(list(changed.items())[:15]),
          'new_items': len(new), 'positive_exact': len(new) - len(pos_fail), 'positive_failures': dict(list(pos_fail.items())[:30]),
          'negative_wrongly_resolved': neg_bad[:20]}
(out / 'probe-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=1)[:5000])
