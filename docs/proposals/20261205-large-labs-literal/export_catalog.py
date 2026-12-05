"""Export every active name/alias (any brand) of health services: {normalized: [[id, primary, service_type], ...]}.
usage: export_catalog.py OUT_JSON"""
import json, sys
from collections import defaultdict
import httpx
sys.path.insert(0, 'database/scripts')
from publish_denue_bulk_linked import management_token
SQL = """select k, i.id::text id, p.name, s.service_type st from (
 select normalized_name k, item_id from catalog.item_names
 union select normalized_alias, item_id from catalog.item_aliases where status<>'rejected'
 union select normalized_term, null from catalog.disambiguation_terms where status='approved') t
 left join catalog.items i on i.id=t.item_id left join catalog.item_names p on p.item_id=i.id and p.is_primary
 left join health.services s on s.catalog_item_id=i.id"""
with httpx.Client(base_url='https://api.supabase.com', headers={'Authorization': 'Bearer ' + management_token()}, timeout=300) as c:
    rows = c.post('/v1/projects/ymtcmfgwuzdqtsbuvzqf/database/query', json={'query': SQL}).json()
out = defaultdict(list)
for r in rows:
    out[r['k']].append([r['id'], r['name'], r['st']])
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
print(len(out))
