"""Weekly evidence capture for approved provider websites (small and large labs).

Two kinds of jobs:

* Generic small-laboratory sites: every ``Generic provider discovery — <host>``
  source, run through the bounded generic crawler.
* Dedicated collectors for large providers (``DEDICATED`` below), each bound to
  its stable source id.

A job runs only when its persisted source policy is ``approved``, the source and
an endpoint are active and its linked provider brand is ``active`` (the Admin
switch). The approval is re-checked before publishing. Publication writes only
ingest evidence (raw records and observations) through the Supabase Management
API; it never writes catalog, offers or prices and never changes a policy.

Token: ``SUPABASE_ACCESS_TOKEN`` (CI) or the local Supabase CLI credential (Windows).
usage: python -m pruevia_collectors.weekly_small_labs --artifact-root DIR [--dry-run] [--only KEY]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "database" / "scripts"))
from publish_denue_bulk_linked import management_token  # noqa: E402
from render_ingest_artifact import render_chunks  # noqa: E402

PROJECT_REF = "ymtcmfgwuzdqtsbuvzqf"
PREFIX = "Generic provider discovery — "

SALUD_DIGNA_PUEBLA_SLUGS = (
    "puebla", "puebla-angelopolis", "puebla-azaleas", "puebla-azcarate", "puebla-capu", "puebla-el-porvenir",
    "puebla-municipio-libre", "puebla-san-sebastian", "puebla-xilotzingo", "san-andres-cholula",
    "san-martin-texmelucan", "san-pedro-cholula", "tehuacan",
)

# source_key -> (module, arguments). Keys match the collectors' SourceSpec.
DEDICATED: dict[str, tuple[str, tuple[str, ...]]] = {
    # Salud Digna returns prices per clinic: collect all 13 Puebla clinics.
    "salud_digna_puebla": ("pruevia_collectors.cli_salud_digna", tuple(
        arg for slug in SALUD_DIGNA_PUEBLA_SLUGS for arg in ("--location-slug", slug))),
    "salud_digna_puebla_locations": ("pruevia_collectors.cli_salud_digna_locations", ()),
    "chopo_puebla": ("pruevia_collectors.cli_chopo", ("--max-pages", "80")),
    "ruiz_puebla": ("pruevia_collectors.cli_ruiz", ()),
    "linfolab_puebla": ("pruevia_collectors.cli_linfolab", ()),
    "dr_simi_puebla": ("pruevia_collectors.cli_dr_simi", ()),
    "dr_simi_catalog_puebla": ("pruevia_collectors.cli_dr_simi_catalog", ()),
    # SEMIN's catalog API is disallowed by its robots.txt; it stays out until that changes.
}


def source_id(key: str) -> str:
    return str(uuid5(NAMESPACE_URL, "https://pruevia.local/ingest-source/" + key))


ELIGIBLE = (
    "select s.id::text as id, s.name, se.url from ingest.sources s "
    "join ingest.source_endpoints se on se.source_id=s.id and se.status='active' "
    # A provider switched off in Admin (status 'suspended') is never collected.
    "join core.provider_brands b on b.id=s.provider_brand_id and b.status='active' "
    "where s.status='active' and s.usage_policy_status='approved' "
)
GENERIC = ELIGIBLE + (
    "and s.name like 'Generic provider discovery — %' and s.source_type='public_website' order by s.name"
)


def query(client: httpx.Client, sql: str) -> list[dict]:
    response = client.post(f"/v1/projects/{PROJECT_REF}/database/query", json={"query": sql})
    if response.status_code not in (200, 201):
        # Upstream bodies may echo SQL or identifiers; report the status only.
        raise RuntimeError(f"Management SQL HTTP {response.status_code}")
    return response.json()


def still_approved(client: httpx.Client, sid: str) -> bool:
    return len(query(client, ELIGIBLE + f"and s.id='{sid}'::uuid")) >= 1


def jobs(client: httpx.Client, max_pages: int) -> list[dict]:
    result = []
    for row in query(client, GENERIC):
        result.append({"label": row["name"][len(PREFIX):], "id": row["id"], "module": "pruevia_collectors.cli_generic",
                       "args": ("--seed-url", row["url"], "--max-pages", str(max_pages))})
    ids = {source_id(key): key for key in DEDICATED}
    approved = query(client, ELIGIBLE + "and s.id in (" + ",".join(f"'{i}'::uuid" for i in ids) + ")")
    for sid in sorted({row["id"] for row in approved}, key=lambda i: ids[i]):
        module, args = DEDICATED[ids[sid]]
        result.append({"label": ids[sid], "id": sid, "module": module, "args": args})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--max-pages", type=int, default=25)
    parser.add_argument("--dry-run", action="store_true", help="Collect locally; do not publish")
    parser.add_argument("--only", action="append", default=[], help="Run only these labels (host or source key)")
    parser.add_argument("--skip-recent-days", type=int, default=0,
                        help="Backup mode: skip sources with a succeeded run in the last N days")
    args = parser.parse_args()
    results, failures = [], 0
    with httpx.Client(base_url="https://api.supabase.com", timeout=120,
                      headers={"Authorization": "Bearer " + management_token()}) as client:
        for job in jobs(client, args.max_pages):
            if args.only and job["label"] not in args.only:
                continue
            if args.skip_recent_days > 0:
                recent = query(client, "select count(*) as n from ingest.crawl_runs r join ingest.source_endpoints se "
                               "on se.id=r.source_endpoint_id where se.source_id='" + job["id"] + "'::uuid "
                               "and r.status='succeeded' and r.started_at > now() - interval '"
                               + str(int(args.skip_recent_days)) + " days'")
                if recent[0]["n"] > 0:
                    results.append({"source": job["label"], "status": "skipped_recent_run", "records": None, "published": False})
                    continue
            try:
                run = subprocess.run(
                    [sys.executable, "-m", job["module"], *job["args"], "--artifact-root", str(args.artifact_root)],
                    capture_output=True, text=True, encoding="utf-8", cwd=ROOT / "collectors", timeout=3600,
                )
                summary = json.loads(run.stdout)
            except (json.JSONDecodeError, subprocess.TimeoutExpired):
                summary = {"status": "failed"}
            entry = {"source": job["label"], "status": summary.get("status"),
                     "records": summary.get("records_valid", summary.get("records_received")), "published": False}
            if summary.get("status") == "succeeded" and not args.dry_run:
                if not still_approved(client, job["id"]):
                    entry["status"] = "skipped_policy_changed"
                else:
                    for chunk in render_chunks(Path(summary["artifact_directory"]), 450_000):
                        if "insert into ingest.sources" in chunk and f"'{job['id']}'" not in chunk:
                            raise RuntimeError("artifact source does not match the approved source")
                        query(client, chunk)
                    entry["published"] = True
            if entry["status"] != "succeeded":
                failures += 1
            results.append(entry)
            print(json.dumps(entry, ensure_ascii=False), file=sys.stderr, flush=True)
    print(json.dumps({"sources": len(results), "failures": failures, "results": results}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
