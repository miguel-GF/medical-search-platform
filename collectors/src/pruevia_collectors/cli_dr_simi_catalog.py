from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import CollectorRunner
from .providers.dr_simi_catalog import DrSimiCatalogAdapter, DrSimiCatalogClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Dr. Simi (Similares) study catalog and Puebla price collector")
    parser.add_argument("--max-studies", type=int, default=None, help="optional pilot cap")
    parser.add_argument("--request-delay-seconds", type=float, default=0.25)
    parser.add_argument("--artifact-root", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    client = DrSimiCatalogClient(request_delay_seconds=args.request_delay_seconds)
    try:
        summary = CollectorRunner(args.artifact_root).run(DrSimiCatalogAdapter(client, max_studies=args.max_studies))
    finally:
        client.close()
    print(json.dumps(summary.__dict__, ensure_ascii=False, indent=2))
    return 0 if summary.status == "succeeded" else 2


if __name__ == "__main__":
    raise SystemExit(main())
