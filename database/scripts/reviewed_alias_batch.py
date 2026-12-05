"""Render one evidence-reviewed alias batch with bounded exact reprocessing.

No model score approves an alias here: this dated fixture records the actual
terminology investigation. SQL aborts on changed targets, collisions, unrelated
eligible inputs, patient inputs, unexpected counts or source-policy changes.
The caller supplies the authorizing admin privately as a transaction setting;
the research audit identifies Codex, rather than claiming a human review.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import unicodedata
from uuid import UUID, uuid5, NAMESPACE_URL
from urllib.parse import urlparse

try:
    from .render_ingest_artifact import q
except ImportError:
    from render_ingest_artifact import q


FIXTURE = Path(__file__).resolve().parents[1] / "data/reviewed-aliases-20261009.json"

# Literal source matrices, not interchangeable fluids or global query rules.
REVIEWED_FLUID_SPECIMENS = {
    'ascitic_fluid': ('Líquido ascítico', 'Ascitic fluid', 'ascitico'),
    'pericardial_fluid': ('Líquido pericárdico', 'Pericardial fluid', 'pericardico'),
    'pleural_fluid': ('Líquido pleural', 'Pleural fluid', 'pleural'),
    'synovial_fluid': ('Líquido sinovial', 'Synovial fluid', 'sinovial'),
    'cerebrospinal_fluid': ('Líquido cefalorraquídeo', 'Cerebrospinal fluid', 'cefalorraquideo'),
}
REVIEWED_SECRETION_SPECIMENS = {
    'nasal_secretion': ('Secreción nasal', 'Nasal secretion', 'nasal'),
    'ocular_secretion': ('Secreción ocular', 'Ocular secretion', 'ocular'),
    'otic_secretion': ('Secreción ótica', 'Otic secretion', 'otica'),
    'urethral_secretion': ('Secreción uretral', 'Urethral secretion', 'uretral'),
}
REVIEWED_LITERAL_SPECIMENS = {**REVIEWED_FLUID_SPECIMENS, **REVIEWED_SECRETION_SPECIMENS}


def reviewed_title_specimen(row: dict, guard: dict, specimen: str) -> bool:
    """Accept a complete, provider-scoped laboratory title as specimen evidence.

    The investigator still approves the order. No extraction or alias approval
    happens here; the SQL subsequently checks the complete original RAW value.
    Both literal constructions "en orina" and "de orina" identify the matrix;
    the complete title and provider scope remain mandatory.
    Multiple matrices, negation and partial title aliases remain unsupported.
    """
    def words(value: str) -> str:
        value = unicodedata.normalize("NFKD", value.casefold())
        return re.sub(r"[^a-z0-9]+", " ", "".join(
            c for c in value if not unicodedata.combining(c))).strip()

    title = words(guard.get("value", ""))
    if (guard.get("path") != ["provider_display_name"]
            or row.get("alias_scope") != "provider" or row.get("service_type") != "lab_test"
            or title != words(row.get("alias", ""))
            or re.search(r"\b(?:sin|no|ni|excepto)\b", title)):
        return False
    matrices = {"serum": "suero", "plasma": "plasma", "urine": "orina",
                "stool": "heces", "saliva": "saliva"}
    if specimen == "nasal_mucus":
        matrices["nasal_mucus"] = "moco nasal"
        if re.search(
                r"\b(?:y|e|o|u|hisopos?|swabs?|secrecion|secreciones|exudados?|"
                r"nasofaringe|nasofaringeos?|nasofaringeas?|lavados?|aspirados?|"
                r"esputos?|orina|suero|plasma|heces|saliva|sangre|lcr|semen)\b", title):
            return False
    marker = matrices.get(specimen)
    present = {code for code, word in matrices.items() if re.search(r"\b" + word + r"\b", title)}
    return (marker is not None and present == {specimen}
            and not re.search(r"\b(?:sangre|seric[ao]s?|urinari[ao]s?|fecales?|salivales?|lcr|semen)\b", title)
            and re.search(r"\b(?:en|de) " + marker + r"\b", title) is not None)


def reviewed_targets(row: dict) -> list[dict]:
    """One alias may have several independently reviewed crawler contexts."""
    extra = row.get("additional_targets", [])
    if not isinstance(extra, list) or (extra and row.get("alias_scope", "global") != "global"):
        raise ValueError("Additional targets require one global alias")
    targets = [{k: row[k] for k in ("provider_brand_id", "expected_rows", "raw_guard", "source_attributes")
                if k in row}]
    allowed = {"provider_brand_id", "expected_rows", "raw_guard", "source_attributes"}
    for target in extra:
        if not isinstance(target, dict) or set(target) - allowed:
            raise ValueError("Invalid additional target fields")
        targets.append(target)
    brands = set()
    for target in targets:
        brand = str(UUID(target["provider_brand_id"]))
        if brand in brands or type(target["expected_rows"]) is not int or target["expected_rows"] < 1:
            raise ValueError("Duplicate target brand or invalid row count")
        brands.add(brand)
        guard = target.get("raw_guard", {})
        if (guard and (not isinstance(guard.get("path"), list) or not guard["path"]
                       or any(not isinstance(p, str) or not p for p in guard["path"])
                       or not isinstance(guard.get("value"), str))) or (extra and not guard):
            raise ValueError("Each additional context requires an explicit RAW field guard")
        attributes = target.get("source_attributes", {})
        if not isinstance(attributes, dict) or set(attributes) - {"specimen_code", "specimen_family"}:
            raise ValueError("Unsupported reviewed source attributes")
        if attributes:
            if set(attributes) == {"specimen_code"}:
                specimen = attributes["specimen_code"]
                markers = {
                    "serum": ("suero", "serica", "serico"),
                    "plasma": ("plasma",),
                    "urine": ("orina", "urinaria", "urinario"),
                    "stool": ("heces", "fecal", "fecales"),
                    "saliva": ("saliva", "salival"),
                    "nasal_mucus": ("moco nasal",),
                    "sputum": ("esputo",),
                    "blood": ("sangre",),
                    **{code: ('liquido ' + values[2],) for code, values in REVIEWED_FLUID_SPECIMENS.items()},
                    **{code: ('secrecion ' + values[2],) for code, values in REVIEWED_SECRETION_SPECIMENS.items()},
                }.get(specimen)
                original = unicodedata.normalize("NFKD", guard.get("value", "").casefold())
                normalized = "".join(c for c in original if not unicodedata.combining(c))
                if (not markers or (guard.get("path") not in
                        [["sample_type"], ["raw_study", "Descripcion"], ["raw_study", "Preparacion"]]
                        and not reviewed_title_specimen(row, guard, specimen))
                        or not any(re.search(r"\b" + marker + r"\b", normalized) for marker in markers)):
                    raise ValueError("Source specimen requires an explicit reviewed RAW specimen marker")
                if specimen == "nasal_mucus" and not reviewed_title_specimen(row, guard, specimen):
                    raise ValueError("Nasal mucus requires a complete positive provider title with literal moco nasal")
                if specimen == "sputum":
                    title_words = re.sub(r"[^a-z0-9]+", " ", normalized).strip()
                    if (row.get("alias_scope") != "provider"
                            or row.get("service_type") != "lab_test"
                            or guard.get("path") != ["raw_study", "Descripcion"]
                            or title_words != row.get("alias")
                            or not re.search(r"\ben esputo\b", title_words)
                            or re.search(r"\b(?:sin|no|ni|excepto|o|u|orina|suero|plasma|heces|saliva|sangre|lcr|semen|lavado|aspirado|hisopo)\b", title_words)):
                        raise ValueError("Sputum requires one complete positive provider title with literal en esputo")
                if specimen == "blood":
                    title_words = re.sub(r"[^a-z0-9]+", " ", normalized).strip()
                    if (row.get("alias_scope") != "provider" or row.get("service_type") != "lab_test"
                            or guard.get("path") != ["raw_study", "Descripcion"]
                            or title_words != row.get("alias")
                            or not re.search(r"\b(?:de|en) sangre\b", title_words)
                            or re.search(r"\b(?:sin|no|ni|excepto|o|u|orina|suero|plasma|heces|saliva|lcr|semen|esputo|hisopo|tejido)\b", title_words)
                            or re.search(r"\bsangre (?:total|completa|arterial|venosa|capilar|de cordon)\b", title_words)):
                        raise ValueError("Blood requires one complete positive provider title with literal de/en sangre")
                if specimen in REVIEWED_LITERAL_SPECIMENS:
                    title_words = re.sub(r'[^a-z0-9]+', ' ', normalized).strip()
                    suffix = REVIEWED_LITERAL_SPECIMENS[specimen][2]
                    matrix_word = 'liquido' if specimen in REVIEWED_FLUID_SPECIMENS else 'secrecion'
                    expected_title = 'cultivo de ' + matrix_word + ' ' + suffix
                    if specimen == 'cerebrospinal_fluid':
                        expected_title += ' p lumbar'
                    if specimen == 'otic_secretion':
                        expected_title += ' oido'
                    if (row.get('alias_scope') != 'provider' or row.get('service_type') != 'lab_test'
                            or guard.get('path') != ['raw_study', 'Descripcion']
                            or row.get('alias') != title_words or title_words != expected_title):
                        raise ValueError('Literal matrix requires its complete provider culture title and source qualifier')
            elif set(attributes) == {"specimen_family"} and attributes["specimen_family"] == "blood":
                if (guard.get("path") not in [["raw_study", "Preparacion"], ["raw_study", "Descripcion"], ["sample_type"]]
                        or not re.search(r"\bsangre\b", guard.get("value", ""), re.IGNORECASE)):
                    raise ValueError("Source blood family requires an explicit reviewed RAW blood marker")
            else:
                raise ValueError("Declare one reviewed specimen or the explicit blood family")
    return targets


def expected_rows(review: dict) -> int:
    return sum(target["expected_rows"] for row in review["aliases"] for target in reviewed_targets(row))


def reviewed_specimen_references(review: dict) -> list[dict]:
    """Validate explicit reference data only for researched literal culture matrices."""
    references = review.get('specimen_references', [])
    if not isinstance(references, list) or len(references) > len(REVIEWED_LITERAL_SPECIMENS):
        raise ValueError('Expected a bounded list of literal specimen references')
    seen = set()
    for ref in references:
        if (not isinstance(ref, dict) or set(ref) != {'id', 'code', 'name', 'normalized_name', 'source_note'}
                or ref.get('code') not in REVIEWED_LITERAL_SPECIMENS or ref['code'] in seen):
            raise ValueError('Unknown, duplicated or incomplete specimen reference')
        seen.add(ref['code'])
        expected_name = REVIEWED_LITERAL_SPECIMENS[ref['code']][0]
        name = unicodedata.normalize('NFKD', expected_name.casefold())
        normalized = ''.join(c for c in name if not unicodedata.combining(c))
        if (ref['id'] != str(uuid5(NAMESPACE_URL, 'pruevia:specimen:' + ref['code']))
                or ref['name'] != expected_name or ref['normalized_name'] != normalized
                or not isinstance(ref['source_note'], str) or not ref['source_note'].strip()):
            raise ValueError('Specimen reference identity or source note differs from its literal matrix')
        concepts = [c for c in review.get('new_concepts', []) if c['specimen_code'] == ref['code']]
        if not concepts:
            raise ValueError('New reference data requires its own reviewed new concept')
        for concept in concepts:
            aliases = [a for a in review['aliases'] if a['item_id'] == concept['item_id']]
            if not aliases or any(t.get('source_attributes') != {'specimen_code': ref['code']}
                                  for a in aliases for t in reviewed_targets(a)):
                raise ValueError('Every reference requires matching literal source specimen evidence')
    return references


def render_specimen_references(review: dict) -> tuple[str, str, str]:
    refs = reviewed_specimen_references(review)
    if not refs:
        return '', '', ''
    values = ','.join('(' + ','.join([q(r['id'])+'::uuid', q(r['code']), q(r['name']),
        q(r['normalized_name']), q(json.dumps(r, ensure_ascii=False))+'::jsonb']) + ')' for r in refs)
    rid = q(review['review_id'])
    prefix = f"""
create temporary table reviewed_specimen_references(id uuid,code text,name text,normalized_name text,evidence jsonb) on commit drop;
insert into reviewed_specimen_references values {values};
do $$ begin
 if exists(select 1 from reviewed_specimen_references r join health.specimen_types s on s.id=r.id or s.code=r.code)
 then raise exception 'Specimen reference exists or changed; inspect before reuse'; end if;
end $$;
insert into health.specimen_types(id,code,name,normalized_name,status)
select id,code,name,normalized_name,'active' from reviewed_specimen_references;
"""
    concepts = f"""
update audit.events e set metadata=e.metadata || jsonb_build_object('reviewed_specimen_reference',r.evidence)
from reviewed_new_concepts c join reviewed_specimen_references r on r.code=c.specimen_code
where e.request_id={rid} and e.action='catalog.concept_evidence_review' and e.entity_id=c.item_id;
"""
    decisions = f"""
update ingest.normalization_decisions d set metadata=d.metadata || jsonb_build_object('reviewed_specimen_reference',r.evidence)
from reviewed_new_concepts c join reviewed_specimen_references r on r.code=c.specimen_code
where d.selected_item_id=c.item_id and d.metadata->>'terminology_review_id'={rid};
do $$ begin
 if exists(select 1 from reviewed_specimen_references r where not exists(select 1 from health.specimen_types s
  where s.id=r.id and s.code=r.code and s.name=r.name and s.normalized_name=r.normalized_name and s.status='active'))
 or exists(select 1 from reviewed_new_concepts c join reviewed_specimen_references r on r.code=c.specimen_code
  where (select count(*) from ingest.normalization_decisions d where d.selected_item_id=c.item_id
   and d.metadata->>'terminology_review_id'={rid} and d.metadata->'reviewed_specimen_reference'=r.evidence)
   <> (select sum(expected_rows) from reviewed_aliases a where a.item_id=c.item_id))
 then raise exception 'Literal specimen reference or decision evidence was lost'; end if;
end $$;
"""
    return prefix, concepts, decisions


def reviewed_method(concept: dict, aliases: list[dict]) -> dict | None:
    """Validate a researched literal method; never infer one from arbitrary input."""
    if 'reviewed_method' not in concept:
        return None
    method = concept['reviewed_method']
    if (not isinstance(method, dict)
            or set(method) != {'code', 'name', 'text', 'source_terms', 'evidence_note'}
            or not isinstance(method['code'], str)
            or not re.fullmatch(r'[a-z][a-z0-9_]{1,63}', method['code'])
            or any(not isinstance(method[k], str) or not method[k].strip() or len(method[k]) > 2000
                   for k in ('name', 'text', 'evidence_note'))
            or not isinstance(method['source_terms'], list) or not method['source_terms']
            or any(not isinstance(term, str) or not re.fullmatch(r'[a-z0-9]+(?: [a-z0-9]+)*', term)
                   for term in method['source_terms'])):
        raise ValueError('A reviewed method requires explicit code, names, source terms and evidence note')
    targets = [a for a in aliases if a['item_id'] == concept['item_id']]
    if not targets:
        raise ValueError('A reviewed method requires its own provider title')
    for alias in targets:
        guard = alias.get('raw_guard', {})
        value = unicodedata.normalize('NFKD', guard.get('value', '').casefold())
        title = re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in value if not unicodedata.combining(c))).strip()
        if (alias.get('alias_scope') != 'provider' or alias.get('additional_targets')
                or guard.get('path') not in (["raw_study", "Descripcion"], ["provider_display_name"])
                or title != alias['alias']
                or re.search(r'\b(?:sin|no|ni|excepto)\b', title)
                or not all(re.search(r'\b' + re.escape(term) + r'\b', title) for term in method['source_terms'])):
            raise ValueError('Method requires full positive provider title and every literal source term')
    return method


def reviewed_method_evidence(review: dict, concept: dict) -> dict | None:
    method = reviewed_method(concept, review['aliases'])
    if method is None:
        return None
    aliases = [a for a in review['aliases'] if a['item_id'] == concept['item_id']]
    return {'method': method, 'evidence_url': concept['evidence_url'],
            'raw_guards': [a['raw_guard'] for a in aliases],
            'review_id': review['review_id'], 'shared_functions_changed': False,
            'global_lexicon_changed': False, 'preparation_is_not_pruevia_instruction': True}


def render_reviewed_methods(review: dict) -> tuple[str, str]:
    """Preserve optional reviewed methods and their evidence on new concepts only."""
    values = []
    for concept in review.get('new_concepts', []):
        method = reviewed_method(concept, review['aliases'])
        if method is None:
            continue
        evidence = reviewed_method_evidence(review, concept)
        values.append('(' + ','.join([q(concept['item_id']) + '::uuid', q(method['code']),
            q(method['name']), q(method['text']), q(json.dumps(evidence, ensure_ascii=False)) + '::jsonb']) + ')')
    if not values:
        return '', ''
    rid = q(review['review_id'])
    before = f"""
create temporary table reviewed_methods(item_id uuid primary key,code text,name text,method_text text,evidence jsonb) on commit drop;
insert into reviewed_methods values {','.join(values)};
do $$ begin
 if exists(select 1 from reviewed_methods m where not exists(select 1 from reviewed_new_concepts c where c.item_id=m.item_id)
  or exists(select 1 from health.service_methods s where s.service_id=m.item_id)
  or not exists(select 1 from health.lab_service_definitions d where d.service_id=m.item_id and d.method is null))
 then raise exception 'Reviewed method target changed'; end if;
end $$;
update health.lab_service_definitions d set method=m.method_text,
 source_note=d.source_note || '; Literal method preserved; evidence in review ' || {rid}
from reviewed_methods m where d.service_id=m.item_id;
insert into health.service_methods(service_id,method_code,method_name,normalized_method_name,is_primary,status,source_note)
select item_id,code,name,core.normalized_text(name),true,'approved',
 {rid} || '; ' || (evidence->>'evidence_url') || '; ' || (evidence->'method'->>'evidence_note') from reviewed_methods;
update audit.events e set metadata=e.metadata || jsonb_build_object('reviewed_method',m.evidence)
from reviewed_methods m where e.entity_id=m.item_id and e.request_id={rid} and e.action='catalog.concept_evidence_review';
"""
    after = f"""
update audit.events e set metadata=e.metadata || jsonb_build_object('reviewed_method',m.evidence)
from reviewed_methods m where e.metadata->>'item_id'=m.item_id::text and e.request_id={rid}
 and e.action='catalog.alias_evidence_review';
update ingest.normalization_decisions d set metadata=d.metadata || jsonb_build_object('reviewed_method',m.evidence)
from reviewed_methods m where d.selected_item_id=m.item_id and d.metadata->>'terminology_review_id'={rid};
do $$ begin
 if exists(select 1 from reviewed_methods m where
  not exists(select 1 from health.lab_service_definitions d where d.service_id=m.item_id and d.method=m.method_text)
  or (select count(*) from health.service_methods s where s.service_id=m.item_id)<>1
  or not exists(select 1 from health.service_methods s where s.service_id=m.item_id and s.method_code=m.code
   and s.method_name=m.name and s.is_primary and s.status='approved')
  or (select count(*) from ingest.normalization_decisions d where d.selected_item_id=m.item_id
   and d.metadata->>'terminology_review_id'={rid} and d.metadata->'reviewed_method'=m.evidence)
   <> (select sum(expected_rows) from reviewed_aliases a where a.item_id=m.item_id)
  or (select count(*) from audit.events e where e.request_id={rid}
   and ((e.action='catalog.concept_evidence_review' and e.entity_id=m.item_id)
    or (e.action='catalog.alias_evidence_review' and e.metadata->>'item_id'=m.item_id::text))
   and e.metadata->'reviewed_method'=m.evidence)
   <> 1+(select count(distinct alias_id) from reviewed_aliases a where a.item_id=m.item_id))
 then raise exception 'Reviewed method or source evidence was not preserved'; end if;
end $$;
"""
    return before, after


def render_new_concepts(review: dict, aliases: list[dict]) -> str:
    """Add researched orders without inferring analytical methods or LOINC mappings."""
    concepts = review.get("new_concepts", [])
    if not isinstance(concepts, list) or len(concepts) > 10:
        raise ValueError("At most ten researched concepts may be added per batch")
    if not concepts:
        return ""
    seen = set()
    values = []
    for concept in concepts:
        allowed_fields = {
            "item_id", "canonical_name", "component", "specimen_code", "time_aspect",
            "evidence_url", "reason", "identity_scope", "specimen_uncertainty",
            "reviewed_method",
        }
        if not isinstance(concept, dict) or set(concept) - allowed_fields:
            raise ValueError(
                "Unsupported concept fields cannot be silently discarded; "
                "preserve method, material and other clinical attributes in an isolated proposal"
            )
        item_id = str(UUID(concept["item_id"]))
        if item_id in seen:
            raise ValueError("Duplicate researched concept")
        seen.add(item_id)
        targets = [row for row in aliases if row["item_id"] == item_id]
        reviewed_method(concept, aliases)
        if not targets or any(row["canonical_name"] != concept["canonical_name"]
                              or row["service_type"] != "lab_test" for row in targets):
            raise ValueError("Each new concept must have a matching reviewed lab alias")
        specimen = concept["specimen_code"]
        identity_scope = concept.get("identity_scope", "specimen_order")
        uncertainty = concept.get("specimen_uncertainty")
        if specimen is None:
            if (identity_scope != "analyte_order" or not isinstance(uncertainty, str)
                    or not uncertainty.strip() or concept.get("time_aspect") is not None):
                raise ValueError("An analyte order without a specimen must record uncertainty and no duration")
        elif specimen not in {"serum", "plasma", "urine", "stool", "saliva", "nasal_mucus", "sputum", "blood", *REVIEWED_LITERAL_SPECIMENS} or identity_scope != "specimen_order" or uncertainty:
            raise ValueError("Explicit specimens require the specimen_order identity scope")
        if specimen == "saliva" and any(
            target.get("source_attributes") != {"specimen_code": "saliva"}
            for alias in targets for target in reviewed_targets(alias)
        ):
            raise ValueError("A saliva concept requires literal reviewed saliva on every source target")
        if specimen == "nasal_mucus" and any(
            target.get("source_attributes") != {"specimen_code": "nasal_mucus"}
            for alias in targets for target in reviewed_targets(alias)
        ):
            raise ValueError("A nasal mucus concept requires literal reviewed nasal mucus on every source target")
        if specimen == "sputum" and any(
            target.get("source_attributes") != {"specimen_code": "sputum"}
            or target.get("raw_guard", {}).get("path") != ["raw_study", "Descripcion"]
            or alias.get("alias_scope") != "provider"
            for alias in targets for target in reviewed_targets(alias)
        ):
            raise ValueError("Sputum requires a literal reviewed provider laboratory title on every target")
        if specimen == "blood" and any(
            target.get("source_attributes") != {"specimen_code": "blood"}
            for alias in targets for target in reviewed_targets(alias)
        ):
            raise ValueError("Blood concepts require explicit reviewed blood on every provider title")
        if specimen in REVIEWED_LITERAL_SPECIMENS and any(
            target.get('source_attributes') != {'specimen_code': specimen}
            for alias in targets for target in reviewed_targets(alias)
        ):
            raise ValueError('Literal matrix concepts require their own specimen on every provider title')
        if specimen == 'cerebrospinal_fluid':
            canonical = unicodedata.normalize('NFKD', concept['canonical_name'].casefold())
            canonical = re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in canonical if not unicodedata.combining(c))).strip()
            if not re.search(r'\b(?:p|puncion) lumbar\b', canonical):
                raise ValueError('This source CSF culture requires retaining its literal lumbar qualifier')
        if concept.get("time_aspect") not in {None, "Pt", "24H"}:
            raise ValueError("Unsupported collection duration")
        if not concept.get("component") or not concept.get("reason"):
            raise ValueError("Concept component and research rationale are required")
        evidence = urlparse(concept["evidence_url"])
        if evidence.scheme != "https" or not evidence.hostname or evidence.username or evidence.password:
            raise ValueError("Concept evidence must be an HTTPS URL without credentials")
        values.append("(" + ",".join([
            q(item_id) + "::uuid", q(concept["canonical_name"]),
            q(concept["component"]), q(concept["specimen_code"]),
            q(concept.get("time_aspect")), q(concept["evidence_url"]), q(concept["reason"]),
            q(identity_scope), q(uncertainty)
        ]) + ")")
    extra_system_case = " when 'saliva' then 'Saliva'" if any(
        concept["specimen_code"] == "saliva" for concept in concepts
    ) else ""
    if any(c["specimen_code"] == "nasal_mucus" for c in concepts):
        extra_system_case += " when 'nasal_mucus' then 'Nasal mucus'"
    if any(c["specimen_code"] == "sputum" for c in concepts):
        extra_system_case += " when 'sputum' then 'Sputum'"
    if any(c["specimen_code"] == "blood" for c in concepts):
        extra_system_case += " when 'blood' then 'Blood'"
    for code, (_, system, _) in REVIEWED_LITERAL_SPECIMENS.items():
        if any(c['specimen_code'] == code for c in concepts):
            extra_system_case += ' when ' + q(code) + ' then ' + q(system)
    return f"""
create temporary table reviewed_new_concepts(
 item_id uuid, canonical_name text, component text, specimen_code text,
 time_aspect text, evidence_url text, reason text, identity_scope text, specimen_uncertainty text
) on commit drop;
insert into reviewed_new_concepts values {','.join(values)};
do $$ begin
 if (select count(*) from catalog.domains where code='health_diagnostics' and status='active')<>1
 then raise exception 'Diagnostic domain changed'; end if;
 if (select count(*) from catalog.categories c join catalog.domains d on d.id=c.domain_id
  where d.code='health_diagnostics' and c.code='laboratory')<>1
 then raise exception 'Laboratory category changed'; end if;
 if exists(select 1 from reviewed_new_concepts r where exists(
  select 1 from catalog.items i where i.id=r.item_id)
  or exists(select 1 from catalog.item_names n
   where n.normalized_name=core.normalized_text(r.canonical_name))
  or exists(select 1 from catalog.item_aliases a
   where a.normalized_alias=core.normalized_text(r.canonical_name) and a.status<>'rejected')
  or exists(select 1 from catalog.disambiguation_terms d
   where d.normalized_term=core.normalized_text(r.canonical_name) and d.status='approved'))
 then raise exception 'New concept already exists or collides; inspect catalogue'; end if;
 if exists(select 1 from reviewed_new_concepts r where r.specimen_code is not null and not exists(
  select 1 from health.specimen_types s where s.code=r.specimen_code and s.status='active'))
 then raise exception 'Explicit specimen unavailable'; end if;
end $$;
insert into catalog.items(id,domain_id,item_type,status)
select r.item_id,d.id,'service','active' from reviewed_new_concepts r
 cross join catalog.domains d where d.code='health_diagnostics';
insert into catalog.item_names(item_id,locale,name,normalized_name,name_type,is_primary)
select item_id,'es-MX',canonical_name,core.normalized_text(canonical_name),'canonical',true
from reviewed_new_concepts;
insert into health.services(catalog_item_id,service_type,clinical_equivalence_policy)
select item_id,'lab_test','strict' from reviewed_new_concepts;
insert into catalog.item_categories(item_id,category_id,is_primary)
select r.item_id,c.id,true from reviewed_new_concepts r cross join catalog.categories c
 join catalog.domains d on d.id=c.domain_id
 where d.code='health_diagnostics' and c.code='laboratory';
insert into health.service_specimens(service_id,specimen_type_id,is_primary,notes)
select r.item_id,s.id,true,r.reason from reviewed_new_concepts r
 join health.specimen_types s on s.code=r.specimen_code;
insert into health.lab_service_definitions(
 service_id,component,time_aspect,system,order_observation,verified,source_note)
select item_id,component,time_aspect,
 case specimen_code when 'serum' then 'Serum' when 'plasma' then 'Plasma' when 'urine' then 'Urine' when 'stool' then 'Stool'{extra_system_case} end,
 'order',false,{q(review['review_id'])} || '; ' || evidence_url || '; ' || reason ||
 '; Method/property/scale not inferred; no approved LOINC mapping' ||
 coalesce('; Specimen unspecified: ' || specimen_uncertainty,'')
from reviewed_new_concepts;
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
select 'system','catalog.concept_evidence_review','catalog','items',item_id,
 {q(review['review_id'])},jsonb_build_object('reviewed_by','Codex','human_review',false,
 'authorization','delegated_by_operator','canonical_name',canonical_name,'component',component,
 'specimen_code',specimen_code,'time_aspect',time_aspect,'evidence_url',evidence_url,
 'identity_scope',identity_scope,'specimen_uncertainty',specimen_uncertainty,
 'reason',reason,'loinc_mapping_approved',false,'offer_approved',false)
from reviewed_new_concepts;
"""


def render(*, apply: bool = False, fixture: Path = FIXTURE) -> str:
    review = json.loads(fixture.read_text(encoding="utf-8"))
    rows = review["aliases"]
    total = expected_rows(review)
    if not 1 <= len(rows) <= 40 or not 1 <= total <= 200:
        raise ValueError("Review must contain 1..40 aliases and 1..200 crawler rows")
    if not re.fullmatch(r"pruevia:evidence-review:[0-9]{8}:[0-9]{2,3}", review["review_id"]):
        raise ValueError("A dated research review ID is required")
    if not review.get("reviewed_by") or not review.get("authorization") or not review.get("scope"):
        raise ValueError("Review attribution, authorization and scope are required")
    seen = set()
    for row in rows:
        UUID(row["item_id"])
        targets = reviewed_targets(row)
        scope = row.get("alias_scope", "global")
        if scope not in {"global", "provider"} or row["expected_rows"] < 1:
            raise ValueError("Invalid alias scope or expected row count")
        key = (row["alias"], row["provider_brand_id"] if scope == "provider" else None)
        if key in seen:
            raise ValueError("Duplicate reviewed alias scope")
        seen.add(key)
        evidence = urlparse(row["evidence_url"])
        if evidence.scheme != "https" or not evidence.hostname or evidence.username or evidence.password:
            raise ValueError("Research evidence must be an HTTPS URL without credentials")
        reference_note = (review["review_id"] + "; Codex, investigación delegada; "
                          + row["evidence_url"]
                          + "; Motivo completo en audit.events: catalog.alias_evidence_review, este review_id y alias_id")
        if len(reference_note) > 1000:
            raise ValueError("Research reference exceeds the catalogue source note limit")
        guard = row.get("raw_guard", {})
        if (guard and (not isinstance(guard.get("path"), list) or not guard["path"]
                       or any(not isinstance(p, str) or not p for p in guard["path"])
                       or not isinstance(guard.get("value"), str))) or (scope == "provider" and not guard):
            raise ValueError("Contextual provider aliases require an explicit RAW field guard")
    # Every provider has its own observed attributes. An omitted additional
    # target attribute must not inherit the first provider's specimen claim.
    expanded = [{**row, **target, "source_attributes": target.get("source_attributes", {})}
                for row in rows for target in reviewed_targets(row)]
    values = ",\n".join(
        "(" + ",".join([q(row["alias"]), q(row["item_id"]) + "::uuid",
                        q(row["canonical_name"]), q(row["service_type"]),
                        q(row["provider_brand_id"]) + "::uuid", str(row["expected_rows"]),
                        q(row["evidence_url"]), q(row["reason"]),
                        q(str(uuid5(NAMESPACE_URL, review["review_id"] + ":" + row["alias"]
                          + (":" + row["provider_brand_id"] if row.get("alias_scope") == "provider" else "")))) + "::uuid",
                        q(row.get("alias_scope", "global")),
                        q(json.dumps(row.get("raw_guard", {}))) + "::jsonb",
                        q(json.dumps(row.get("source_attributes", {}))) + "::jsonb"]) + ")"
        for row in expanded
    )
    new_concepts_sql = render_new_concepts(review, rows)
    methods_before, methods_after = render_reviewed_methods(review)
    references_before, references_concepts, references_after = render_specimen_references(review)
    metadata = {k: v for k, v in review.items() if k not in {"aliases", "new_concepts"}}
    return f"""begin;
set local lock_timeout='5s';
set local statement_timeout='60s';
select pg_advisory_xact_lock(hashtextextended('pruevia:admin:exact-reprocess',0));
create temporary table reviewed_aliases(
 alias text, item_id uuid, canonical_name text, service_type text,
 provider_brand_id uuid, expected_rows integer, evidence_url text, reason text, alias_id uuid,
 alias_scope text, raw_guard jsonb, source_attributes jsonb
) on commit drop;
insert into reviewed_aliases values {values};
create temporary table before_policies on commit drop as
 select id,usage_policy_status from ingest.sources;
create temporary table before_offers on commit drop as select count(*) as n from supply.offers;
{references_before}
{new_concepts_sql}
{methods_before}
{references_concepts}
do $$ begin
 if exists(select 1 from reviewed_aliases r where core.normalized_text(r.alias) <> r.alias)
 then raise exception 'Fixture normalization changed'; end if;
 if exists(select 1 from reviewed_aliases r where not exists(
  select 1 from catalog.items i join catalog.domains d on d.id=i.domain_id
  join catalog.item_names n on n.item_id=i.id
  join health.services h on h.catalog_item_id=i.id
  where i.id=r.item_id and i.status='active' and d.code='health_diagnostics'
   and n.name=r.canonical_name and n.is_primary and h.service_type=r.service_type))
 then raise exception 'Canonical target changed'; end if;
 if exists(select 1 from reviewed_aliases r join catalog.item_names n
   on n.normalized_name=r.alias where n.item_id<>r.item_id)
 or exists(select 1 from reviewed_aliases r join catalog.item_aliases a
   on a.normalized_alias=r.alias where a.item_id<>r.item_id and a.status<>'rejected'
    and (r.alias_scope='global' or a.provider_brand_id is null or a.provider_brand_id=r.provider_brand_id))
 or exists(select 1 from reviewed_aliases r join catalog.disambiguation_terms d
   on d.normalized_term=r.alias where d.status='approved')
 then raise exception 'Alias collision or ambiguity'; end if;
 if exists(select 1 from reviewed_aliases r where (
  select count(*) from ingest.normalization_runs nr
  where nr.input_type='crawler' and nr.provider_brand_id=r.provider_brand_id
   and nr.normalized_input=r.alias and nr.status in ('pending','ambiguous','no_match')
   and not exists(select 1 from ingest.normalization_decisions nd
    where nd.normalization_run_id=nr.id and nd.decision_type in ('automatic','manual','ambiguous','rejected','no_match'))
 )<>r.expected_rows) then raise exception 'Reviewed crawler scope changed'; end if;
 if exists(select 1 from reviewed_aliases r join ingest.normalization_runs nr
  on nr.provider_brand_id=r.provider_brand_id and nr.normalized_input=r.alias
  left join ingest.raw_records rr on rr.id=nr.raw_record_id
  where nr.input_type='crawler' and nr.status in ('pending','ambiguous','no_match')
   and not exists(select 1 from ingest.normalization_decisions nd
    where nd.normalization_run_id=nr.id and nd.decision_type in ('automatic','manual','ambiguous','rejected','no_match'))
   and r.raw_guard<>'{{}}'::jsonb
   and (rr.payload #>> ARRAY(select jsonb_array_elements_text(r.raw_guard->'path')))
    is distinct from r.raw_guard->>'value')
 then raise exception 'Required RAW context changed or missing'; end if;
 if exists(select 1 from reviewed_aliases r join catalog.item_aliases a
  on a.normalized_alias=r.alias and a.item_id=r.item_id
  where a.status<>'rejected' and (a.provider_brand_id is null
   or (r.alias_scope='provider' and a.provider_brand_id=r.provider_brand_id)))
 then raise exception 'Alias already present; inspect receipt before replay'; end if;
end $$;
insert into catalog.item_aliases(id,item_id,alias,normalized_alias,alias_type,locale,
 provider_brand_id,confidence,status,source_note,approved_at)
select alias_id,item_id,alias,alias,'synonym','es-MX',
 case when alias_scope='provider' then provider_brand_id else null end,1,'approved',
 case when length({q(review['review_id'])} || '; Codex, investigación delegada; ' || evidence_url || '; ' || reason)<=1000
 then {q(review['review_id'])} || '; Codex, investigación delegada; ' || evidence_url || '; ' || reason
 else {q(review['review_id'])} || '; Codex, investigación delegada; ' || evidence_url ||
  '; Motivo completo en audit.events: catalog.alias_evidence_review, este review_id y alias_id'
 end,now()
from (select distinct on (alias_id) * from reviewed_aliases order by alias_id,provider_brand_id) r;
insert into audit.events(actor_type,action,entity_schema,entity_table,entity_id,request_id,metadata)
select 'system','catalog.alias_evidence_review','catalog','item_aliases',alias_id,
 {q(review['review_id'])}, {q(json.dumps(metadata, ensure_ascii=False))}::jsonb ||
 jsonb_build_object('evidence_url',evidence_url,'reason',reason,'alias',alias,'item_id',item_id,
 'alias_scope',alias_scope,'raw_guard',raw_guard,'approved_by_human',false,'offers_published',false,
 'reviewed_targets',(select jsonb_agg(jsonb_build_object('provider_brand_id',t.provider_brand_id,
  'expected_rows',t.expected_rows,'raw_guard',t.raw_guard,'source_attributes',t.source_attributes)
  order by t.provider_brand_id) from reviewed_aliases t where t.alias_id=r.alias_id))
from (select distinct on (alias_id) * from reviewed_aliases order by alias_id,provider_brand_id) r;
create temporary table reviewed_matches on commit drop as
 select m.* from ingest.admin_exact_normalization_matches() m;
do $$ declare result jsonb; begin
 if (select count(*) from reviewed_matches)<>{total} or exists(
  select 1 from reviewed_matches m join ingest.normalization_runs nr on nr.id=m.normalization_run_id
  where nr.input_type<>'crawler' or not exists(select 1 from reviewed_aliases r
   where r.alias=m.normalized_input and r.item_id=m.catalog_item_id and r.provider_brand_id=nr.provider_brand_id))
 then raise exception 'Exact reprocessing includes unexpected inputs; batch aborted'; end if;
 result := public.api_admin_reprocess_exact_normalizations(
  current_setting('pruevia.authorizing_admin')::uuid,{total},true,{q(review['review_id'])});
 if (result->>'processed')::int<>{total} or (result->>'skipped')::int<>0
  or (result->>'remaining_eligible')::int<>0
 then raise exception 'Incomplete exact reprocessing'; end if;
 if exists(select 1 from before_policies b join ingest.sources s on s.id=b.id
  where b.usage_policy_status<>s.usage_policy_status)
  or (select count(*) from supply.offers)<>(select n from before_offers)
 then raise exception 'Publication boundary changed'; end if;
end $$;
update ingest.normalization_decisions nd set metadata=nd.metadata ||
 jsonb_build_object('terminology_review_id',{q(review['review_id'])},'reviewed_by','Codex',
 'human_review',false,'authorization','delegated_by_operator','offer_approved',false,
 'reviewed_source_attributes',r.source_attributes,'reviewed_raw_guard',r.raw_guard)
from reviewed_matches m join ingest.normalization_runs nr on nr.id=m.normalization_run_id
 join reviewed_aliases r on r.alias=m.normalized_input and r.item_id=m.catalog_item_id
  and r.provider_brand_id=nr.provider_brand_id
where nd.normalization_run_id=m.normalization_run_id
 and nd.metadata->>'request_id'={q(review['review_id'])};
{methods_after}
{references_after}
select jsonb_build_object('review_id',{q(review['review_id'])},'aliases',
 (select count(distinct alias_id) from reviewed_aliases),'new_concepts',{len(review.get('new_concepts', []))},'resolved',
 (select count(*) from reviewed_matches m join ingest.normalization_runs nr on nr.id=m.normalization_run_id
  where nr.status='resolved'),'applied',{'true' if apply else 'false'},'offers_created',0) as receipt;
{'commit' if apply else 'rollback'};
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, default=FIXTURE, help="Dated fixture with the actual research decisions")
    parser.add_argument("--apply", action="store_true", help="Render commit instead of rollback; does not execute SQL")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(apply=args.apply, fixture=args.fixture), encoding="utf-8")
    print(f"Rendered evidence-reviewed aliases and bounded crawler decisions ({'commit' if args.apply else 'rollback'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
