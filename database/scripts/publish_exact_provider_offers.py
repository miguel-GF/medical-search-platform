"""Publish provider offers for crawler records whose label matches the catalog exactly (D-036).

Exact rule (the same one as ``ingest.admin_exact_normalization_matches`` plus
reuse of earlier reviewed decisions for the same provider label):

* candidates = active ``health_diagnostics`` service items whose primary or
  secondary name, or approved alias (global or of the same brand), has the same
  normalized text, plus items chosen by earlier manual/automatic decisions for
  the same brand and label;
* accept only when exactly one item remains, the label is not an approved
  disambiguation term and no earlier decision for that brand+label was
  ``no_match``/``rejected``/``ambiguous``;
* a record without a published price is skipped; several records of one
  provider (and one location, for Salud Digna) that land on one item are kept
  only when their prices are identical.

Nothing fuzzy is approved. Labels without an exact match are queued as pending
normalization runs for clinical review (``--queue-pending``).

usage:
  python database/scripts/publish_exact_provider_offers.py \
      --artifact ruiz_puebla=collectors/artifacts/.../<run-id> [--artifact ...] \
      --output-dir collectors/artifacts/exact-offers-<fecha> [--apply] [--queue-pending]

Without ``--apply`` it only writes the fixture, the SQL and a report.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_denue_bulk_linked import management_token  # noqa: E402
from publish_golden_catalog import chunk_transaction, normalize, stable_id  # noqa: E402
from render_clinical_mappings import PROVIDERS, render  # noqa: E402
from render_ingest_artifact import read_artifact  # noqa: E402

PROJECT_REF = "ymtcmfgwuzdqtsbuvzqf"
OFFER_TYPES = {"provider_offer_price", "provider_offer_discovered"}
REASON = "Coincidencia exacta con nombre o alias aprobado del catálogo (regla D-036)."
SERVICE_JOIN = ("join catalog.items i on i.id={col} and i.status='active' "
                "join catalog.domains d on d.id=i.domain_id and d.code='health_diagnostics' "
                "join health.services hs on hs.catalog_item_id=i.id")


def sql(client: httpx.Client, query: str) -> list[dict]:
    response = client.post(f"/v1/projects/{PROJECT_REF}/database/query", json={"query": query})
    if response.status_code not in (200, 201):
        raise RuntimeError(f"Management SQL HTTP {response.status_code}: {response.text[:300]}")
    return response.json()


def load_catalog(client: httpx.Client) -> dict:
    names = defaultdict(set)
    for row in sql(client, "select n.normalized_name k, n.item_id::text item from catalog.item_names n "
                   + SERVICE_JOIN.format(col="n.item_id")):
        names[row["k"]].add(row["item"])
    aliases = defaultdict(set)
    for row in sql(client, "select a.normalized_alias k, a.item_id::text item, a.provider_brand_id::text brand "
                   "from catalog.item_aliases a " + SERVICE_JOIN.format(col="a.item_id") + " where a.status='approved'"):
        aliases[(row["k"], row["brand"])].add(row["item"])
    positive, negative = defaultdict(set), set()
    for row in sql(client, "select nr.provider_brand_id::text brand, nr.normalized_input k, nd.decision_type t, "
                   "nd.selected_item_id::text item from ingest.normalization_runs nr join ingest.normalization_decisions nd "
                   "on nd.normalization_run_id=nr.id where nr.input_type='crawler'"):
        if row["t"] in ("manual", "automatic") and row["item"]:
            positive[(row["brand"], row["k"])].add(row["item"])
        elif row["t"] in ("no_match", "rejected", "ambiguous"):
            negative.add((row["brand"], row["k"]))
    return {
        "names": names, "aliases": aliases, "positive": positive, "negative": negative,
        "disambiguation": {r["k"] for r in sql(client, "select normalized_term k from catalog.disambiguation_terms where status='approved'")},
        "active": {r["id"] for r in sql(client, "select i.id::text id from catalog.items i join catalog.domains d on d.id=i.domain_id "
                                         "and d.code='health_diagnostics' join health.services hs on hs.catalog_item_id=i.id "
                                         "where i.status='active'")},
    }


def exact_item(catalog: dict, brand: str, label: str) -> tuple[str | None, str]:
    key = normalize(label)
    if not key or key in catalog["disambiguation"]:
        return None, "disambiguation"
    if (brand, key) in catalog["negative"] and not catalog["positive"].get((brand, key)):
        return None, "earlier_no_match"
    found = (catalog["names"].get(key, set()) | catalog["aliases"].get((key, None), set())
             | catalog["aliases"].get((key, brand), set()) | catalog["positive"].get((brand, key), set()))
    found &= catalog["active"]
    if len(found) != 1:
        return None, "none" if not found else "ambiguous"
    return next(iter(found)), "matched"


def build_mappings(catalog: dict, artifacts: dict[str, Path]) -> tuple[list[dict], dict]:
    report: dict = defaultdict(lambda: defaultdict(int))
    groups: dict[tuple, list[tuple[dict, str]]] = defaultdict(list)
    for source_key, run_dir in artifacts.items():
        provider_key = PROVIDERS[source_key]["provider_key"]
        brand = stable_id("provider-brand", PROVIDERS[source_key]["brand_key"])
        _, raw, _ = read_artifact(run_dir)
        for row in raw:
            if row.get("record_type") not in OFFER_TYPES:
                continue
            payload = row["payload"]
            label = str(payload.get("provider_display_name") or "").strip()
            item, outcome = exact_item(catalog, brand, label)
            if item and not payload.get("prices"):
                outcome, item = "no_price", None
            report[source_key][outcome] += 1
            if not item:
                continue
            location = payload.get("location_external_id") if source_key == "salud_digna_puebla" else None
            mapping = {"source_key": source_key, "provider_key": provider_key, "external_record_id": row["external_record_id"],
                       "catalog_item_id": item, "provider_alias": label, "observed_label": label, "method": "exact", "reason": REASON}
            groups[(source_key, item, location)].append((mapping, json.dumps(payload["prices"], sort_keys=True)))
    mappings = []
    for (source_key, _, _), members in groups.items():
        if len({price for _, price in members}) == 1:
            mappings.append(members[0][0])
            report[source_key]["duplicate_same_price"] += len(members) - 1
        else:
            report[source_key]["conflicting_prices"] += len(members)
    return mappings, report


QUEUE_SQL = """begin;
set local statement_timeout = '600s';
-- Same eligibility as ingest.admin_materialize_approved_crawler_normalizations, limited to one run.
insert into ingest.normalization_runs(input_type, raw_record_id, provider_brand_id, raw_text, normalized_input, engine_version, status, review_scope, candidate_fingerprint)
select 'crawler', rr.id, s.provider_brand_id, btrim(rr.payload->>'provider_display_name'),
       core.normalized_text(btrim(rr.payload->>'provider_display_name')), 'crawler_materializer_v1', 'pending', 'default', ''
from ingest.raw_records rr
join ingest.crawl_runs cr on cr.id = rr.crawl_run_id and cr.status = 'succeeded'
join ingest.sources s on s.id = rr.source_id and s.status = 'active' and s.usage_policy_status = 'approved'
  and s.source_type in ('provider_official', 'official_api') and s.provider_brand_id is not null
where rr.crawl_run_id = '{run}'::uuid and rr.parse_status = 'parsed'
  and rr.record_type in ('provider_offer_price', 'provider_offer_discovered')
  and jsonb_typeof(rr.payload->'provider_display_name') = 'string'
  and length(btrim(rr.payload->>'provider_display_name')) between 1 and 4000
  and core.normalized_text(btrim(rr.payload->>'provider_display_name')) <> ''
  and not exists (select 1 from ingest.normalization_runs nr where nr.input_type = 'crawler' and nr.raw_record_id = rr.id);
select count(*) as pending_in_run from ingest.normalization_runs nr join ingest.raw_records rr on rr.id = nr.raw_record_id
where rr.crawl_run_id = '{run}'::uuid and nr.status = 'pending';
commit;
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--artifact", action="append", required=True, help="source_key=run directory (already published)")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Write offers/prices to the linked project")
    parser.add_argument("--queue-pending", action="store_true", help="Queue labels without exact match for review")
    args = parser.parse_args()
    artifacts = {}
    for value in args.artifact:
        key, _, path = value.partition("=")
        if key not in PROVIDERS:
            raise SystemExit(f"unsupported source {key}; add it to render_clinical_mappings.PROVIDERS")
        artifacts[key] = Path(path)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url="https://api.supabase.com", timeout=600,
                      headers={"Authorization": "Bearer " + management_token()}) as client:
        for key, run_dir in artifacts.items():
            run_id = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))["run_id"]
            if not sql(client, f"select 1 from ingest.crawl_runs where id='{run_id}'::uuid and status='succeeded'"):
                raise SystemExit(f"{key}: run {run_id} is not published; publish the artifact first")
        mappings, report = build_mappings(load_catalog(client), artifacts)
        fixture = {"version": "exact-provider-offers-v1", "mappings": mappings}
        (args.output_dir / "fixture.json").write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding="utf-8")
        chunks = chunk_transaction(render(fixture, artifacts), 450_000) if mappings else []
        for index, chunk in enumerate(chunks, start=1):
            (args.output_dir / f"part-{index:03d}.sql").write_text(chunk, encoding="utf-8")
        summary = {"mappings": len(mappings), "items": len({m["catalog_item_id"] for m in mappings}),
                   "chunks": len(chunks), "report": report, "applied": False, "pending": {}}
        if args.apply:
            for chunk in chunks:
                sql(client, chunk)
            summary["applied"] = True
        if args.queue_pending:
            for key, run_dir in artifacts.items():
                run_id = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))["run_id"]
                summary["pending"][key] = sql(client, QUEUE_SQL.format(run=run_id))[0]["pending_in_run"]
    (args.output_dir / "report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
