"""Weekly evidence capture for approved small-laboratory websites.

Selects only generic provider sources whose persisted policy is ``approved``,
that have an active linked provider brand (Admin switch) and an active endpoint. For each one it runs
the bounded generic crawler (robots.txt respected), re-checks the approval and
publishes the succeeded artifact as ingest evidence (raw records and
observations) through the Supabase Management API. It never writes catalog,
offers or prices and never changes a source policy.

Token: ``SUPABASE_ACCESS_TOKEN`` (CI) or the local Supabase CLI credential (Windows).
usage: python -m pruevia_collectors.weekly_small_labs --artifact-root DIR [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "database" / "scripts"))
from publish_denue_bulk_linked import management_token  # noqa: E402
from render_ingest_artifact import render_chunks  # noqa: E402

PROJECT_REF = "ymtcmfgwuzdqtsbuvzqf"
PREFIX = "Generic provider discovery — "
SELECT = (
    "select s.id::text as id, s.name, se.url from ingest.sources s "
    "join ingest.source_endpoints se on se.source_id=s.id and se.status='active' "
    # A provider switched off in Admin (status 'suspended') is never collected.
    "join core.provider_brands b on b.id=s.provider_brand_id and b.status='active' "
    "where s.name like 'Generic provider discovery — %' and s.source_type='public_website' "
    "and s.status='active' and s.usage_policy_status='approved' and s.provider_brand_id is not null "
    "order by s.name"
)


def query(client: httpx.Client, sql: str) -> list[dict]:
    response = client.post(f"/v1/projects/{PROJECT_REF}/database/query", json={"query": sql})
    if response.status_code not in (200, 201):
        # Upstream bodies may echo SQL or identifiers; report the status only.
        raise RuntimeError(f"Management SQL HTTP {response.status_code}")
    return response.json()


def still_approved(client: httpx.Client, source_id: str) -> bool:
    rows = query(client, SELECT.replace("order by s.name", f"and s.id='{source_id}'::uuid"))
    return len(rows) == 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--max-pages", type=int, default=25)
    parser.add_argument("--dry-run", action="store_true", help="Collect locally; do not publish")
    parser.add_argument("--skip-recent-days", type=int, default=0,
                        help="Backup mode: skip sources with a succeeded run in the last N days")
    args = parser.parse_args()
    results, failures = [], 0
    with httpx.Client(base_url="https://api.supabase.com", timeout=120,
                      headers={"Authorization": "Bearer " + management_token()}) as client:
        sources = query(client, SELECT)
        for source in sources:
            host = source["name"][len(PREFIX):]
            if args.skip_recent_days > 0:
                recent = query(client, "select count(*) as n from ingest.crawl_runs r join ingest.source_endpoints se "
                               "on se.id=r.source_endpoint_id where se.source_id='" + source["id"] + "'::uuid "
                               "and r.status='succeeded' and r.started_at > now() - interval '"
                               + str(int(args.skip_recent_days)) + " days'")
                if recent[0]["n"] > 0:
                    results.append({"source": host, "status": "skipped_recent_run", "records": None, "published": False})
                    continue
            run = subprocess.run(
                [sys.executable, "-m", "pruevia_collectors.cli_generic", "--seed-url", source["url"],
                 "--max-pages", str(args.max_pages), "--artifact-root", str(args.artifact_root)],
                capture_output=True, text=True, encoding="utf-8", cwd=ROOT / "collectors", timeout=1800,
            )
            try:
                summary = json.loads(run.stdout)
            except json.JSONDecodeError:
                summary = {"status": "failed"}
            entry = {"source": host, "status": summary.get("status"),
                     "records": summary.get("records_valid", summary.get("records_received")), "published": False}
            if summary.get("status") == "succeeded" and not args.dry_run:
                if not still_approved(client, source["id"]):
                    entry["status"] = "skipped_policy_changed"
                else:
                    for chunk in render_chunks(Path(summary["artifact_directory"]), 450_000):
                        if f"{PREFIX}{host}" not in chunk and "insert into ingest.sources" in chunk:
                            raise RuntimeError("artifact source does not match the approved source")
                        query(client, chunk)
                    entry["published"] = True
            if entry["status"] not in ("succeeded",):
                failures += 1
            results.append(entry)
    print(json.dumps({"sources": len(results), "failures": failures, "results": results}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
