"""Close non-study source rows with the official admin review RPC (no_match + reason).

usage: no_match_close.py NO_MATCH_JSON [--apply]
Without --apply the transaction ends in ROLLBACK.
"""
import json, re, sys
from pathlib import Path
from uuid import UUID
import httpx
sys.path.insert(0, 'database/scripts')
from publish_denue_bulk_linked import management_token
from dotenv import dotenv_values
from reviewed_alias_batch import q

items = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
apply = '--apply' in sys.argv
admin = str(UUID(dotenv_values('apps/api/.dev.vars')['ADMIN_USER_IDS'].split(',')[0].strip()))
blocks = []
for it in items:
    reason = it['reason'] + ' Título del proveedor: «' + it['raw_text'] + '». Revisión D-033, 3-dic-2026.'
    blocks.append(f"""
do $$ declare r record; n int := 0; begin
 for r in select nr.id from ingest.normalization_runs nr
  where nr.input_type='crawler' and nr.provider_brand_id={q(it['provider_brand_id'])}::uuid
   and nr.normalized_input={q(it['normalized_input'])} and nr.raw_text={q(it['raw_text'])}
   and nr.status in ('pending','ambiguous','no_match')
   and not exists(select 1 from ingest.normalization_decisions d where d.normalization_run_id=nr.id
    and d.decision_type in ('automatic','manual','ambiguous','rejected','no_match'))
 loop
  perform public.api_admin_review_normalization(r.id,'no_match',null,null,{q(reason)},{q(admin)}::uuid,
   'pruevia:no-match:20261203:'||r.id::text);
  n := n + 1;
 end loop;
 if n <> {it['expected_rows']} then raise exception 'Unexpected row count for no_match label'; end if;
end $$;""")
sql = ('begin;\n' + '\n'.join(blocks) +
       "\nselect count(*) as closed from ingest.normalization_decisions where metadata->>'request_id' like 'pruevia:no-match:20261203:%';\n"
       + ('commit;\n' if apply else 'rollback;\n'))
with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=120) as c:
    r = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': sql})
    print(r.status_code, re.sub(r'[0-9a-f]{8}-[0-9a-f-]{27}', '<uuid>', r.text)[:500])
