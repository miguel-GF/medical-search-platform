"""Prepare literal imaging descriptors from public crawler evidence, locally.

This is research preparation, never a clinical resolver or an import fixture.
Mentioned projections are retained separately from position, side, contrast and
comparative wording. Unparsed text and the full original context are preserved;
missing information is never filled from typical acquisition protocols.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from normalization_memory import digest, now


SOURCE_CATEGORIES = {
    'RAYOS X', 'Rayos X', 'Rayos X Contrastados', 'TOMOGRAFIA',
    'RESONANCIA MAGNETICA', 'Resonancia Magnetica',
    'Resonancia Magnetica Contrastada', 'ULTRASONIDO', 'Ultrasonografia',
    'Ultrasonografia Doppler', 'DENSITOMETRIA',
}

# Labels describe literal text, not an approved combination of acquisition views.
MARKERS = {
    'projection_wording': r'\b(?:ap|pa|lateral(?:es)?|oblicu[ao]s?|axial(?:es)?|tangencial(?:es)?)\b',
    'position_wording': r'\b(?:de pie|decubito|decúbito|bipedestacion|bipedestación|supino|prono)\b',
    'side_wording': r'\b(?:izquierd[ao]s?|derech[ao]s?|bilateral(?:es)?)\b',
    'comparative_wording': r'\bcomparativ[ao]s?\b',
    'contrast_wording': r'\b(?:sin contraste|con contraste|contrastad[ao]s?|simple(?:s)?)\b',
    'maneuver_wording': r'\b(?:flexion|flexión|extension|extensión|dinamic[ao]s?|dinámic[ao]s?|con carga|sin carga)\b',
    'quantity_wording': r'\b\d+\s*(?:proyecciones?|vistas?|posiciones?|grados|°)\b',
    'negation_wording': r'\b(?:sin|no|ni|excepto)\b',
}


def describe(rows: list[dict]) -> dict:
    grouped = defaultdict(list)
    for row in rows:
        if row.get('input_type') != 'crawler':
            raise ValueError('Only public crawler evidence is supported')
        ctx = row['clinical_context']
        if ctx.get('patient_data_present'):
            raise ValueError('Private context is not supported')
        category = (ctx.get('raw_study') or {}).get('Estudio') or ctx.get('category') or ctx.get('area')
        if category in SOURCE_CATEGORIES:
            grouped[(row['provider_brand_id'], row['normalized_input'])].append(row)
    descriptions = []
    for (provider, label), contexts in grouped.items():
        variants = []
        for title in sorted({r['raw_text'] for r in contexts}):
            mentions = []
            for kind, pattern in MARKERS.items():
                for match in re.finditer(pattern, title, re.IGNORECASE):
                    mentions.append({'kind': kind, 'literal': match.group(),
                                     'start': match.start(), 'end': match.end()})
            # Offset based removal is only a display aid; retain the full source
            # and do not call the remainder an anatomical site or a complete parse.
            remainder = list(title)
            for mention in mentions:
                remainder[mention['start']:mention['end']] = ' ' * (mention['end'] - mention['start'])
            variants.append({'original_title': title, 'mentions': mentions,
                             'unparsed_text': ''.join(remainder),
                             'damaged_encoding_present': '\ufffd' in title,
                             'view_count': None, 'anatomical_site_id': None,
                             'clinical_approval': False, 'protocol_complete': False})
        descriptions.append({
            'provider_brand_id': provider, 'normalized_input': label,
            'occurrence_count': len(contexts), 'title_variants': variants,
            'contexts_sha256': digest(contexts), 'source_contexts': contexts,
            'next_action': 'review_full_source_and_represent_each_discriminating_attribute',
        })
    descriptions.sort(key=lambda group: (-group['occurrence_count'], group['normalized_input']))
    counts = Counter()
    for group in descriptions:
        kinds = {mention['kind'] for variant in group['title_variants'] for mention in variant['mentions']}
        for kind in kinds:
            counts[kind] += group['occurrence_count']
    return {'version': 'imaging-literal-descriptors-v1', 'at': now(),
            'groups': len(descriptions), 'rows': sum(g['occurrence_count'] for g in descriptions),
            'rows_by_mentioned_attribute': dict(counts),
            'clinical_approvals': 0, 'database_writes': False, 'importable_fixture': False,
            'groups_described': descriptions}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = json.loads(args.input.read_text(encoding='utf-8'))
    if not isinstance(rows, list):
        parser.error('Input must be a complete crawler context array')
    report = describe(rows)
    report['input_sha256'] = digest(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != 'groups_described'}))


if __name__ == '__main__':
    main()
