"""Build literal contracts for the large-lab pending titles (4/5-dic-2026).

usage: build_literal.py PENDING_JSONL REVIEW_JSON CATALOG_JSON OUTDIR

* PENDING_JSONL comes from export_pending.py.
* REVIEW_JSON holds the decisions read and written by the reviewer:
    {"reuse": {"<brand>|<normalized>": ["<existing item id>", "<primary name>", "<service type>", "<reason>"]},
     "no_match": {"<brand>|<normalized>": "<reason>"}}
  Only those entries reuse an existing concept or close a title; everything else becomes
  a new literal concept named after the provider title.
* Titles of different providers whose normalized text is identical share one concept.

Classification uses only words in the title or the provider department: modality,
service type, contrast and laterality are never inferred beyond what is written.
"""
import json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'database/scripts'))
sys.path.insert(0, str(ROOT / 'docs/proposals/20261203-literal-imaging'))
from normalization_memory import normalize_text  # noqa: E402
from build_contracts import laterality  # noqa: E402

URL = {'ab44ecd3-3bbd-5171-920b-7f0d47861db3': 'https://laboratoriosruiz.com',
       'edad5c4c-9cb7-5098-bb6d-4d9f58907cbc': 'https://www.chopo.com.mx/puebla',
       'f86e479a-548d-5ef9-a689-ee7cf8b78a05': 'https://www.salud-digna.org/puebla',
       '44bf5c74-20ae-5f71-9a2d-9c3973c7c1cd': 'https://www.ssdrsimi.com.mx/estudios'}
BRAND = {'ab44': 'Laboratorios Ruiz', 'edad': 'Chopo', 'f86e': 'Salud Digna', '44bf': 'Dr. Simi'}


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', (s or '').upper()) if not unicodedata.combining(c))


def classify(title, dept):
    """(service_type, category, modality) from explicit words only."""
    t, d = fold(title), fold(dept)
    both = t + ' | ' + d
    if re.search(r'\bMASTOGRAF', t):
        return 'imaging', 'imaging', 'mammography'
    if re.search(r'\bDENSITOMETR', both):
        return 'imaging', 'imaging', 'densitometry'
    if re.search(r'\b(ANGIO)?RESONANCIA\b', both) or re.match(r'RM\b', t):
        return 'imaging', 'imaging', 'magnetic_resonance'
    if re.search(r'\b(ANGIO)?TOMOGRAF|\bTAC\b|\bURO ?TAC\b', both) or re.match(r'TC\b', t):
        return 'imaging', 'imaging', 'tomography'
    if re.search(r'\bECOCARDIOGRA', t):
        return 'cardiology', 'cardiology', None
    if re.search(r'\bULTRASONIDO|\bECOGRAF|\bDOPPLER\b|\bUSG\b', both):
        return 'imaging', 'imaging', 'ultrasound'
    if re.search(r'\bRAYOS X\b|\bRADIOGRAF|\bRX\b|\bSERIE OSEA\b|\bEDAD OSEA\b', both):
        return 'imaging', 'imaging', 'radiography'
    if re.search(r'\bELECTROCARDIOGRA|\bHOLTER\b|PRUEBA DE ESFUERZO|\bMAPA\b|CARDIOLOG', both):
        return 'cardiology', 'cardiology', None
    if re.search(r'\bELECTROENCEFALOGRA|\bELECTROMIOGRA|POTENCIALES EVOCADOS|NEUROLOG', both):
        return 'neurophysiology', 'neurophysiology', None
    if re.search(r'\bESPIROMETR|\bAUDIOMETR|\bTIMPANOMETR|NEUMOLOG', both):
        return 'functional_test', 'functional_tests', None
    if re.search(r'\bBIOPSIA|HISTOPATOL|INMUNOHISTOQ|\bIHQ\b|\bCITOLOG|PAPANICOLAOU|\bPATOLOG|CITOMETRIA DE FLUJO DE MEDULA', t):
        return 'pathology', 'pathology', None
    if re.search(r'^(PERFIL|CHECK ?UP|PAQUETE|PANEL)\b|\bPERFIL\b|\bQUIMICA (SANGUINEA )?(DE )?\d+|\b\d+ ELEMENTOS\b|PAQUETES Y PERFILES', both):
        return 'lab_panel', 'laboratory', None
    return 'lab_test', 'laboratory', None


def contrast(title, service, modality):
    if service != 'imaging' or modality in ('ultrasound', 'densitometry', 'mammography'):
        return 'not_applicable'
    if modality == 'radiography':
        return 'unknown'
    t = fold(title)
    simple, contr = re.search(r'\bSIMPLE\b|\bSIN CONTRASTE', t), re.search(r'\bCONTRAST|\bGADOLINIO|\bCON MEDIO', t)
    if simple and contr:
        return 'with_and_without' if not re.search(r'\bSIN CONTRASTE', t) or re.search(r'\bCON CONTRASTE', t) else 'without'
    if contr or t.startswith('ANGIO'):
        return 'with'
    if simple:
        return 'without'
    return 'unknown'


def side(title, service):
    value = laterality(title)
    if service not in ('imaging',) and value == 'unspecified':
        return 'not_applicable'
    return value


def canonical(title):
    t = ' '.join(title.split())
    return t


def main():
    rows = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
    review = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
    catalog = json.loads(Path(sys.argv[3]).read_text(encoding='utf-8'))
    out = Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True)
    reuse, closing = review.get('reuse', {}), review.get('no_match', {})
    orders, no_match, skipped = [], [], []
    groups = defaultdict(list)
    for r in rows:
        key = r['b'] + '|' + r['l']
        if len(r['raw']) != 1:
            skipped.append({'key': key, 'why': 'several raw spellings', 'raw': r['raw']}); continue
        raw = r['raw'][0]
        if key in closing:
            no_match.append({'provider_brand_id': r['b'], 'normalized_input': r['l'], 'raw_text': raw,
                             'expected_rows': r['n'], 'reason': closing[key]}); continue
        if key in reuse:
            item_id, name, service, reason = reuse[key]
            orders.append({'reuse': item_id, 'name': name, 'service': service, 'reason': reason, 'row': r}); continue
        groups[r['l']].append(r)
    new = 0
    for norm, members in groups.items():
        hits = catalog.get(norm)
        if hits:
            # The complete title already is a name/alias in the catalogue (usually another
            # provider's approved alias): the same literal nominal order, reuse it.
            if len(hits) == 1 and hits[0][0] and hits[0][2]:
                item_id, name, service = hits[0]
                for m in members:
                    orders.append({'reuse': item_id, 'name': name, 'service': service, 'row': m,
                                   'reason': 'El título completo coincide literalmente con un nombre o alias aprobado del concepto «' + name + '».'})
            else:
                skipped.extend({'key': m['b'] + '|' + norm, 'why': 'catalogue term is ambiguous or inactive', 'raw': m['raw']} for m in members)
            continue
        # Prefer a mixed-case spelling for the display name; identical normalized titles share the concept.
        members.sort(key=lambda m: (m['raw'][0].isupper(), m['b']))
        first = members[0]
        name = canonical(first['raw'][0])
        service, category, modality = classify(first['raw'][0], first.get('dept'))
        item_id = str(uuid5(NAMESPACE_URL, 'pruevia:literal-large-labs:' + normalize_text(name)))
        new += 1
        for m in members:
            orders.append({'new': dict(item_id=item_id, canonical_name=name, service_type=service, category=category,
                                       modality=modality, contrast_mode=contrast(name, service, modality),
                                       laterality=side(name, service)), 'row': m})
    final = []
    for o in orders:
        r = o['row']; raw = r['raw'][0]
        base = dict(provider_brand_id=r['b'], normalized_alias=r['l'], raw_text=raw, expected_rows=r['n'],
                    evidence_url=URL[r['b']])
        if 'reuse' in o:
            category = classify(raw, r.get('dept'))[1]
            final.append(dict(item_id=o['reuse'], existing=True, canonical_name=o['name'], service_type=o['service'],
                              category=category, modality=None, contrast_mode='unknown', laterality='unspecified',
                              reason=o['reason'] + ' Título del proveedor: «' + raw + '».', **base))
        else:
            n = o['new']
            dept = (' (sección «' + r['dept'] + '»)') if r.get('dept') else ''
            final.append(dict(existing=False, **n, reason='Título oficial de ' + BRAND[r['b'][:4]] + dept +
                              ' conservado íntegro como pedido nominal; modalidad, contraste y lateralidad sólo si el título '
                              'los declara; no se infieren muestra, método, composición ni equivalencia con otro concepto.', **base))
    final.sort(key=lambda o: (o['existing'], o['category'] or '', o['canonical_name'] or '', o['item_id']))
    batches, cur, n = [], [], 0
    for o in final:
        if cur and cur[-1]['item_id'] != o['item_id'] and (len(cur) >= 38 or n + o['expected_rows'] > 195):
            batches.append(cur); cur, n = [], 0
        cur.append(o); n += o['expected_rows']
    if cur:
        batches.append(cur)
    for i, b in enumerate(batches, start=1):
        doc = {'review_id': f'pruevia:evidence-review:20261205:{i:03d}', 'research_date': '2026-12-05',
               'scope': f'Títulos de laboratorios grandes (Ruiz, Chopo, Salud Digna, Dr. Simi), lote {i} de {len(batches)}.',
               'orders': b}
        (out / f'contract-{i:03d}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'no-match.json').write_text(json.dumps(no_match, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'skipped.json').write_text(json.dumps(skipped, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'orders': len(final), 'rows': sum(o['expected_rows'] for o in final), 'new_concepts': new,
                      'reused': sum(o['existing'] for o in final), 'batches': len(batches), 'no_match': len(no_match),
                      'skipped': len(skipped)}))


if __name__ == '__main__':
    main()
