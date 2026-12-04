"""Build literal contracts and the no-match list from final_specs.py.

usage: build_final.py PENDING_JSONL CATALOG_JSONL OUTDIR START_INDEX
"""
import json, sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'database/scripts'))
from normalization_memory import normalize_text  # noqa: E402
sys.path.insert(0, str(HERE))
from final_specs import SPECS, NO_MATCH  # noqa: E402
from build_contracts import OTHER_URL, URL  # noqa: E402

URLS = {**OTHER_URL, 'f86e479a-548d-5ef9-a689-ee7cf8b78a05': URL}


def main():
    pending = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
    catalog = {r['name']: r for r in (json.loads(l) for l in open(sys.argv[2], encoding='utf-8'))}
    out, start = Path(sys.argv[3]), int(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    find = lambda b, raw: [p for p in pending if p['b'].startswith(b) and p['raw'] == raw]
    orders, closing = [], []
    for b, raw, name, service, cat, mod, contrast, lat, reuse, reason in SPECS:
        hit = find(b, raw)
        assert len(hit) == 1, (b, raw, len(hit))
        p = hit[0]
        if reuse:
            item = catalog[reuse]; existing = True; name = item['name']; service = item['st']
            item_id = item['id']
        else:
            if normalize_text(name) in {normalize_text(n) for n in catalog}:
                raise SystemExit('collision ' + name)
            existing = False; item_id = str(uuid5(NAMESPACE_URL, 'pruevia:literal-final:' + normalize_text(name)))
        url = URLS.get(p['b'])
        if not url:
            raise SystemExit('missing evidence url for ' + p['b'])
        orders.append(dict(item_id=item_id, existing=existing, canonical_name=name, service_type=service,
                           category=cat, modality=mod, contrast_mode=contrast, laterality=lat,
                           provider_brand_id=p['b'], normalized_alias=p['l'], raw_text=p['raw'],
                           expected_rows=p['n'], evidence_url=url, reason=reason + ' Título del proveedor: «' + p['raw'] + '».'))
    for b, raw, reason in NO_MATCH:
        hit = find(b, raw)
        assert len(hit) == 1, (b, raw)
        closing.append({'provider_brand_id': hit[0]['b'], 'normalized_input': hit[0]['l'], 'raw_text': raw,
                        'expected_rows': hit[0]['n'], 'reason': reason})
    orders.sort(key=lambda o: (o['canonical_name'], o['provider_brand_id']))
    batches, cur, n = [], [], 0
    for o in orders:
        if cur and cur[-1]['item_id'] != o['item_id'] and (len(cur) >= 38 or n + o['expected_rows'] > 195):
            batches.append(cur); cur, n = [], 0
        cur.append(o); n += o['expected_rows']
    batches.append(cur)
    for i, b in enumerate(batches):
        idx = start + i
        doc = {'review_id': f'pruevia:evidence-review:20261203:{idx:02d}', 'research_date': '2026-12-03',
               'scope': f'Pendientes finales (laboratorio, perfiles, patología e imagen de otros proveedores), lote {i + 1} de {len(batches)}.',
               'orders': b}
        (out / f'contract-{idx:02d}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'no-match.json').write_text(json.dumps(closing, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(orders), 'orders', sum(o['expected_rows'] for o in orders), 'rows', len(batches), 'batches;',
          len(closing), 'no-match labels', sum(c['expected_rows'] for c in closing), 'rows')


if __name__ == '__main__':
    main()
