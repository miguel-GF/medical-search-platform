"""Build literal imaging contracts from a pending export (JSONL: b,l,raw,n,cat).

usage: build_contracts.py PENDING_JSONL CATALOG_JSONL OUTDIR START_INDEX
Only Salud Digna categories RAYOS X, TOMOGRAFIA, RESONANCIA MAGNETICA, ULTRASONIDO,
DENSITOMETRIA, ELECTROCARDIOGRAMA and NUTRICION are handled. Reuse of an existing
identity requires an entry in REUSE with its reason.
"""
import json, re, sys, unicodedata
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'database/scripts'))
from normalization_memory import normalize_text  # noqa: E402

SD = 'f86e479a-548d-5ef9-a689-ee7cf8b78a05'
URL = 'https://www.salud-digna.org/puebla'
D031 = 'Convención clínica D-031 aprobada por el usuario (1-dic-2026): TC sin calificador de contraste corresponde a TC simple; alias limitado a Salud Digna y marcado como convención.'
REUSE = {
    'tc de craneo': ('6d4175a9', D031),
    'tc de columna cervical': ('7bca5f0e', D031),
    'tc de orbitas': ('fef75fa2', D031),
    'tc de senos paranasales': ('d585766d', D031),
    'panoramica de columna total ap': ('5e13d1f7', 'Convención D-031 aprobada: panorámica de columna total AP es la panorámica de columna AP existente.'),
    'densitometria osea de columna y femur': ('5bd35412', 'En densitometría ósea la región «fémur» es el fémur proximal (cadera); corresponde al concepto existente de columna y cadera. Dictamen clínico del 1-dic, activado con D-033.'),
    'apicograma': ('33f225e9', 'Apicograma de Salud Digna y la radiografía apicograma existente nombran la misma proyección lordótica de vértices pulmonares.'),
}
OTHER_URL = {'50b83eca-9d70-5d36-a3b2-efd4cd5553d7': 'https://labxonaca.com/servicios/',
             '539dc30f-63a6-52d8-8ba4-8bd3e5deadab': 'https://semindigital.com/servicios',
             '73ff9590-89a5-5042-b48d-ab7bdc27898a': 'https://familylabs.com.mx/',
             'edad5c4c-9cb7-5098-bb6d-4d9f58907cbc': 'https://www.chopo.com.mx/puebla',
             '9a4520c4-4597-58d9-b8d8-38364b57284a': 'https://verkenlab.com/studies',
             'f5fb8b09-103c-5cb1-a3f2-c461be6997b5': 'https://riex.com.mx/estudios',
             '27bcf56b-99bd-585e-ad98-ffbe26b7e43a': 'https://lafer.mx/'}
CAT = {'RAYOS X': 'radiography', 'TOMOGRAFIA': 'tomography', 'RESONANCIA MAGNETICA': 'magnetic_resonance',
       'ULTRASONIDO': 'ultrasound', 'DENSITOMETRIA': 'densitometry'}


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.upper()) if not unicodedata.combining(c))


def contrast(title, modality):
    t = fold(title)
    if modality in ('ultrasound', 'densitometry') or modality is None:
        return 'not_applicable'
    if modality == 'radiography':
        return 'unknown'
    simple = re.search(r'\bSIMPLE\b', t)
    contr = re.search(r'\bCONTRAS', t)
    if simple and contr:
        return 'with_and_without'
    if contr or t.startswith('ANGIO'):
        return 'with'
    if simple:
        return 'without'
    return 'unknown'


def laterality(title):
    t = fold(title)
    if re.search(r'\bUNILAT', t):
        return 'unspecified'
    if re.search(r'\bBILATERAL\b', t) or re.search(r'\bMIEMBROS (INFERIORES|SUPERIORES|PELVICOS)\b', t):
        return 'bilateral'
    if re.search(r'\bDERECH[AO]\b', t):
        return 'right'
    if re.search(r'\bIZQUIERD[AO]\b', t):
        return 'left'
    return 'unspecified'


def canonical(title, modality):
    t = title.strip()
    if modality == 'tomography':
        if fold(t).startswith('ANGIOTOMOGRAFIA'):
            return 'Angiotomografía' + t[len('ANGIOTOMOGRAFIA'):]
        rest = re.sub(r'^TC\s+', '', t)
        return 'Tomografía ' + (rest if re.match(r'(?i)de\s', rest) else 'de ' + rest)
    if modality == 'magnetic_resonance':
        rest = re.sub(r'^RM\s+', '', t)
        return 'Resonancia magnética de ' + rest
    if modality == 'ultrasound':
        if fold(t).startswith('DOPPLER'):
            return 'Ultrasonido ' + t
        return 'Ultrasonido ' + re.sub(r'^(?i:ULTRASONIDO)\s+', '', t)
    if modality == 'densitometry':
        return 'Densitometría ' + re.sub(r'^(?i:DENSITOMETRIA)\s+', '', t)
    if modality == 'radiography':
        return 'Radiografía de ' + t
    return t[:1].upper() + t[1:].lower()


def main():
    pending, catalog, out, start = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    cat_rows = [json.loads(l) for l in open(catalog, encoding='utf-8')]
    names = {normalize_text(r['name']): r for r in cat_rows}
    rows = [json.loads(l) for l in open(pending, encoding='utf-8')]
    orders = []
    for r in rows:
        if r['b'] != SD or r['cat'] not in (*CAT, 'ELECTROCARDIOGRAMA', 'NUTRICION'):
            continue
        title = r['raw'].strip()
        if r['cat'] == 'ELECTROCARDIOGRAMA':
            mod, service, category = None, 'cardiology', 'cardiology'
        elif r['cat'] == 'NUTRICION':
            mod, service, category = None, 'other', 'other'
        else:
            mod, service, category = CAT[r['cat']], 'imaging', 'imaging'
            if mod == 'ultrasound' and fold(title).startswith('DOPPLER'):
                mod = 'ultrasound'
        if r['l'] in REUSE:
            prefix, reason = REUSE[r['l']]
            hit = [c for c in cat_rows if c['id'].startswith(prefix)]
            assert len(hit) == 1, r['l']
            orders.append(dict(item_id=hit[0]['id'], existing=True, canonical_name=hit[0]['name'],
                               service_type=hit[0]['st'], category=category, modality=mod,
                               contrast_mode='unknown', laterality='unspecified', provider_brand_id=r['b'],
                               normalized_alias=r['l'], raw_text=r['raw'], expected_rows=r['n'],
                               evidence_url=URL, reason=reason))
            continue
        name = canonical(title, mod)
        if normalize_text(name) in names:
            raise SystemExit('collision ' + name)
        reason = ('Título oficial de Salud Digna (categoría ' + r['cat'] + ') conservado íntegro. '
                  'Modalidad, contraste y lateralidad sólo cuando el título los declara; '
                  'no se infieren proyecciones, región adicional, protocolo, vía de contraste ni equivalencia con otros proveedores.')
        orders.append(dict(item_id=str(uuid5(NAMESPACE_URL, 'pruevia:literal-imaging:' + r['b'] + ':' + r['l'])),
                           existing=False, canonical_name=name, service_type=service, category=category,
                           modality=mod, contrast_mode=contrast(title, mod), laterality=laterality(title),
                           provider_brand_id=r['b'], normalized_alias=r['l'], raw_text=r['raw'],
                           expected_rows=r['n'], evidence_url=URL, reason=reason))
    if len({normalize_text(o['canonical_name']) for o in orders if not o['existing']}) != sum(1 for o in orders if not o['existing']):
        raise SystemExit('duplicate canonical names inside batch')
    # A new canonical name is a global exact term: other providers whose complete
    # title normalizes to it are the same nominal order and must be reviewed here.
    by_name = {normalize_text(o['canonical_name']): o for o in orders if not o['existing']}
    for r in rows:
        o = by_name.get(r['l'])
        if o and r['b'] != SD:
            orders.append({**o, 'provider_brand_id': r['b'], 'normalized_alias': r['l'], 'raw_text': r['raw'],
                           'expected_rows': r['n'], 'evidence_url': OTHER_URL[r['b']],
                           'reason': 'El título completo del proveedor coincide literalmente con el nombre canónico del mismo pedido de Salud Digna.'})
    out.mkdir(parents=True, exist_ok=True)
    batches, cur, rows_n = [], [], 0
    for o in sorted(orders, key=lambda o: (o['modality'] or '', o['canonical_name'])):
        # Keep every source of one new identity in the same transaction.
        if cur and cur[-1]['item_id'] != o['item_id'] and (len(cur) >= 38 or rows_n + o['expected_rows'] > 195):
            batches.append(cur); cur, rows_n = [], 0
        cur.append(o); rows_n += o['expected_rows']
    if cur:
        batches.append(cur)
    for i, b in enumerate(batches):
        idx = start + i
        doc = {'review_id': f'pruevia:evidence-review:20261203:{idx:02d}', 'research_date': '2026-12-03',
               'scope': f'Imagen literal Salud Digna, lote {i + 1} de {len(batches)}: {len(b)} órdenes, {sum(o["expected_rows"] for o in b)} registros.',
               'orders': b}
        (out / f'contract-{idx:02d}.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(orders), 'orders', sum(o['expected_rows'] for o in orders), 'rows', len(batches), 'batches',
          sum(o['existing'] for o in orders), 'reused')


if __name__ == '__main__':
    main()
