"""Prepare bounded source contracts locally; never queue, approve or apply them."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from render_imaging_review import ROOT, REGIONS, digest, literal_title_facts, normalize_text, validate


def prepare(source: Path, output: Path) -> dict:
    source.resolve().relative_to(ROOT / 'collectors/artifacts')
    output.resolve().relative_to(ROOT / 'collectors/artifacts')
    rows = json.loads(source.read_bytes())
    groups = {}
    for row in rows:
        if (row['clinical_context'].get('raw_study') or {}).get('Estudio') == 'RAYOS X':
            groups.setdefault((row['provider_brand_id'], row['raw_text']), []).append(row)
    orders, held = [], []
    for (provider, title), contexts in sorted(groups.items()):
        code = next((c for c in sorted(REGIONS, key=lambda c: len(REGIONS[c][0]), reverse=True)
                     if normalize_text(title).startswith(REGIONS[c][0] + ' ')), None)
        try:
            facts = literal_title_facts(title, code)
        except ValueError as error:
            held.append({'title': title, 'rows': len(contexts), 'reason': str(error)})
            continue
        order = dict(facts, item_id=str(uuid5(NAMESPACE_URL,
            'pruevia:imaging-reviewed-order:' + provider + ':' + contexts[0]['normalized_input'])),
            provider_brand_id=provider, normalized_alias=contexts[0]['normalized_input'],
            anatomy_code=code, source_contexts=contexts, evidence_url=contexts[0]['source_url'],
            reason=('Fuente oficial RAYOS X: se conserva el título íntegro y sólo sus proyecciones '
                    'nominales. No representa protocolo técnico completo ni cantidad de exposiciones. '
                    'Contraste, costado y adquisición desconocidos; sin oferta o disponibilidad aprobada. '
                    'Propuesta aislada pendiente de integración y aprobación D-006.'))
        orders.append(order)
    documents = []
    for index, start in enumerate(range(0, len(orders), 25), 1):
        batch = orders[start:start + 25]
        codes = {o['anatomy_code'] for o in batch} - {o['anatomy_code'] for o in orders[:start]}
        sites = [dict(id=str(uuid5(NAMESPACE_URL, 'pruevia:anatomy:' + code)), code=code,
                      name=REGIONS[code][2], normalized_name=normalize_text(REGIONS[code][2]),
                      laterality_applicable=REGIONS[code][3]) for code in sorted(codes)]
        document = dict(review_id=f'pruevia:evidence-review:20261108:{index:02}',
            research_date='2026-11-08', scope='Radiografías nominales con contexto completo; propuesta D-006.',
            proposal_only=True, queue_eligible=False, new_anatomical_sites=sites, orders=batch)
        validate(document)
        documents.append(document)
    if len(orders) != 138 or sum(len(o['source_contexts']) for o in orders) != 966:
        raise ValueError('Source cohort changed; investigate before changing the explicit bound')
    output.mkdir(exist_ok=False, parents=True)
    for index, document in enumerate(documents, 1):
        (output / f'contract-{index:02}-PROPOSED.json').write_text(
            json.dumps(document, ensure_ascii=False, indent=2), encoding='utf-8')
    (output / 'excluded-source-qualifiers.json').write_text(json.dumps(held, ensure_ascii=False, indent=2), encoding='utf-8')
    result = dict(orders=len(orders), rows=966, anatomical_sites=len({o['anatomy_code'] for o in orders}),
                  held_groups=len(held), held_rows=sum(h['rows'] for h in held),
                  contract_hashes=[digest(d) for d in documents], production_writes=0)
    (output / 'prepared.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.output)))
