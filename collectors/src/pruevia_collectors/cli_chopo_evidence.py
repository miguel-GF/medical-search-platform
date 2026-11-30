"""Capture declared Chopo product instructions as separate, unapproved evidence.

No ingestion, clinical classification or database access. The supplied contexts
identify the exact pending product; the page itself must declare its AJAX SKU
and laboratory. Preserve the original page, response and their hashes together.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import ssl
import time
from urllib.parse import unquote, urlencode, urlparse
from urllib.robotparser import RobotFileParser
from uuid import UUID, uuid4

import httpx
import truststore

from .providers.http import bounded_response_bytes
from .providers.public_transport import PublicAddressTransport

ORIGIN = "https://www.chopo.com.mx"
BASE = ORIGIN + "/puebla/"
ENDPOINT = "redegal_indicaciones/indicaciones/indicacionesprocedimientosbyarray"
MODULE = "Redegal_MagentoCatalog/js/indicacionesprocedimientos"
USER_AGENT = "PrueviaResearch/0.1 (+https://pruevia.com.mx/)"
MAX_PRODUCTS = 20
MAX_INPUT_BYTES = 64 * 1024
MAX_BODY_BYTES = 2 * 1024 * 1024


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_contexts(path: Path) -> list[dict]:
    with path.open("rb") as handle:
        raw = handle.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("Context file exceeds 64 KiB")
    contexts = json.loads(raw)
    if not isinstance(contexts, list) or not 1 <= len(contexts) <= MAX_PRODUCTS:
        raise ValueError("Provide one to twenty explicit product contexts")
    seen = set()
    for context in contexts:
        if not isinstance(context, dict) or set(context) != {
            "normalization_run_id", "provider_brand_id", "provider_sku", "product_url"
        }:
            raise ValueError("Each product requires exact context IDs, SKU and product URL")
        UUID(context["normalization_run_id"])
        UUID(context["provider_brand_id"])
        if not isinstance(context["provider_sku"], str) or not re.fullmatch(r"[0-9]{1,20}", context["provider_sku"]):
            raise ValueError("Invalid exact product SKU")
        value = context["product_url"]
        parsed = urlparse(value)
        if (parsed.scheme != "https" or parsed.netloc != "www.chopo.com.mx"
                or parsed.query or parsed.fragment or parsed.params
                or not re.fullmatch(r"/puebla/[a-z0-9]+(?:-[a-z0-9]+)*", parsed.path)):
            raise ValueError("Only exact official Puebla product URLs are supported")
        if context["provider_sku"] in seen:
            raise ValueError("Capture each product once; retain other contexts separately")
        seen.add(context["provider_sku"])
    return contexts


class MagentoConfiguration(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.active = False
        self.buffer: list[str] = []
        self.documents: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.active = dict(attrs).get("type") == "text/x-magento-init"
            self.buffer = []

    def handle_data(self, data: str) -> None:
        if self.active:
            self.buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.active:
            self.documents.append("".join(self.buffer))
            self.active = False
            self.buffer = []


def declared_request(html: str, expected_sku: str) -> dict:
    parser = MagentoConfiguration()
    parser.feed(html)
    matches = []
    for raw in parser.documents:
        # Magento init uses selector -> module -> configuration; do not execute JS.
        document = json.loads(raw)
        if not isinstance(document, dict):
            raise ValueError("Unexpected Magento configuration shape")
        for modules in document.values():
            if isinstance(modules, dict) and MODULE in modules:
                matches.append(modules[MODULE])
    if len(matches) != 1 or not isinstance(matches[0], dict):
        raise ValueError("Exactly one declared instruction configuration is required")
    config = matches[0]
    if config.get("baseUrl") != BASE or config.get("indProcArrayUrl") != ENDPOINT:
        raise ValueError("Instruction endpoint or market differs from the supported source")
    encoded = config.get("chicha")
    if not isinstance(encoded, str) or len(encoded) > 1024:
        raise ValueError("Missing or oversized declared product identity")
    identity = json.loads(base64.b64decode(encoded, validate=True))
    if (not isinstance(identity, list) or len(identity) != 1
            or not isinstance(identity[0], dict) or set(identity[0]) != {"sku", "lab"}
            or identity[0]["sku"] != expected_sku
            or not isinstance(identity[0]["lab"], str)
            or not re.fullmatch(r"[0-9]{1,20}", identity[0]["lab"])):
        raise ValueError("Declared SKU does not match the investigated product")
    return {"url": BASE + ENDPOINT + "?" + urlencode({"chicha": encoded}),
            "sku": expected_sku, "lab": identity[0]["lab"]}


def save_json(path: Path, document: object) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(document, ensure_ascii=False, indent=2) + "\n")


def robots_allowed(robots: RobotFileParser, text: str, url: str) -> bool:
    """Conservatively honor wildcard disallows ignored by urllib.robotparser.

    The extra check may overblock if another agent group or a more specific
    Allow applies. Never use that uncertainty to continue fetching the endpoint.
    """
    if not robots.can_fetch(USER_AGENT, url):
        return False
    parsed = urlparse(url)
    target = unquote(parsed.path + ("?" + parsed.query if parsed.query else ""))
    for line in text.splitlines():
        directive, separator, value = line.split("#", 1)[0].partition(":")
        value = unquote(value.strip())
        if separator and directive.strip().lower() == "disallow" and ("*" in value or "$" in value):
            anchored = value.endswith("$")
            pattern = value[:-1] if anchored else value
            expression = "^" + ".*".join(re.escape(part) for part in pattern.split("*"))
            if re.search(expression + ("$" if anchored else ""), target):
                return False
    return True


def capture(contexts: list[dict], output: Path, frozen_contexts: bytes) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    with (output / "contexts.json").open("xb") as handle:
        handle.write(frozen_contexts)
    summary = {"started_at": now(), "status": "running", "database_writes": False,
               "clinical_approval": False, "offer_approval": False,
               "collector_module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "input_sha256": hashlib.sha256(frozen_contexts).hexdigest(), "products": []}
    save_json(output / "started.json", summary)
    headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
    try:
        tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        with httpx.Client(transport=PublicAddressTransport(ssl_context=tls),
                          timeout=30, follow_redirects=False, trust_env=False,
                          headers=headers) as client:
            def fetch(url: str, name: str) -> tuple[bytes, dict]:
                # No redirects/retries: preserve the response and stop on mismatch.
                with client.stream("GET", url) as response:
                    body = bounded_response_bytes(response, max_bytes=MAX_BODY_BYTES)
                    with (output / (name + ".body")).open("xb") as handle:
                        handle.write(body)
                    receipt = {"requested_url": url, "response_url": str(response.url),
                               "observed_at": now(), "status": response.status_code,
                               "content_type": response.headers.get("content-type", ""),
                               "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                               "body_file": name + ".body", "tls_verified": True,
                               "public_address_guard": True}
                    save_json(output / (name + ".json"), receipt)
                    if response.status_code != 200:
                        raise ValueError("Source did not return HTTP 200; inspect saved receipt")
                    return body, receipt

            robots_body, robots_receipt = fetch(ORIGIN + "/robots.txt", "robots")
            robots = RobotFileParser()
            robots_text = robots_body.decode("utf-8")
            robots.parse(robots_text.splitlines())
            summary["robots_receipt"] = robots_receipt
            for context in contexts:
                url, sku = context["product_url"], context["provider_sku"]
                if not robots_allowed(robots, robots_text, url):
                    raise ValueError("Robots policy disallows the supplied product URL")
                time.sleep(1.5)
                page, page_receipt = fetch(url, "product-" + sku)
                if "text/html" not in page_receipt["content_type"].lower():
                    raise ValueError("Expected an HTML product page")
                declared = declared_request(page.decode("utf-8"), sku)
                save_json(output / ("declared-" + sku + ".json"), declared)
                if not robots_allowed(robots, robots_text, declared["url"]):
                    summary["blocked_request"] = {**context, **declared,
                                                  "reason": "robots_policy"}
                    raise ValueError("Robots policy disallows the declared instruction endpoint")
                time.sleep(1.5)
                detail, detail_receipt = fetch(declared["url"], "instructions-" + sku)
                data = json.loads(detail)
                if (not isinstance(data, dict) or set(data) != {sku}
                        or not isinstance(data[sku], dict)
                        or set(data[sku]) != {"indicaciones", "procedimientos"}
                        or any(not isinstance(v, str) for v in data[sku].values())):
                    raise ValueError("Instruction response differs from the declared SKU contract")
                summary["products"].append({**context, "declared_lab": declared["lab"],
                    "page": page_receipt, "instructions": detail_receipt,
                    "source_fields": data[sku], "clinical_approval": False})
                save_json(output / ("context-" + sku + ".json"), summary["products"][-1])
        summary["status"] = "captured_for_review"
    except Exception as error:
        summary["status"] = "stopped_error"
        # Error messages may contain response bodies/URLs; receipts hold details.
        summary["error_type"] = type(error).__name__
        raise
    finally:
        summary["finished_at"] = now()
        save_json(output / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contexts", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, default=Path("collectors/artifacts/chopo-evidence"))
    args = parser.parse_args()
    contexts = read_contexts(args.contexts)
    workspace = Path(__file__).resolve().parents[3]
    root = args.artifact_root.resolve()
    if not root.is_relative_to(workspace / "collectors" / "artifacts"):
        raise ValueError("Keep source evidence in the ignored collectors/artifacts directory")
    output = root / str(uuid4())
    # Freeze precisely the validated input; changing the source file later cannot
    # relabel captured evidence or create a mismatched input hash.
    frozen = (json.dumps(contexts, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        summary = capture(contexts, output, frozen)
    except Exception as error:
        print(json.dumps({"status": "stopped_error", "error_type": type(error).__name__,
                          "artifacts": str(output), "database_writes": False}))
        return 2
    print(json.dumps({"status": summary["status"], "products": len(summary["products"]),
                      "artifacts": str(output), "database_writes": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
