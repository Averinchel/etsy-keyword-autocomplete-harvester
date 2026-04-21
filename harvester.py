#!/usr/bin/env python3
"""Google Autocomplete harvester for Etsy-related seed queries.

Hits Google's Autocomplete suggest endpoint for a list of seeds, collects
returned suggestions, writes results as JSON + Markdown.

Python stdlib only (no dependencies). Respects 1-second rate limit between
requests. Country-specific seeds can be run against matching `gl` to get
localized suggestions.

Built during research for Brimley (https://getbrimley.com) — profit
analytics for Etsy sellers. Released as a standalone utility.

Usage:
    python3 harvester.py                    # run default Etsy fee seeds
    python3 harvester.py --output ./data    # custom output directory
    python3 harvester.py --seeds my.txt     # custom seed file (see format below)

Seed file format (one per line, "seed<TAB>gl" or just "seed"):
    etsy fee calculator
    etsy fees uk    gb
    etsy fees canada    ca

When gl is omitted, defaults to "us".
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINT = "https://suggestqueries.google.com/complete/search"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
SLEEP_SECONDS = 1.0

DEFAULT_SEEDS: list[tuple[str, str]] = [
    ("etsy fee", "us"),
    ("etsy fees", "us"),
    ("etsy seller fee", "us"),
    ("how much does etsy charge", "us"),
    ("etsy listing fee", "us"),
    ("etsy transaction fee", "us"),
    ("etsy offsite ads", "us"),
    ("etsy regulatory fee", "us"),
    ("etsy payment processing", "us"),
    ("etsy profit", "us"),
    ("etsy take home", "us"),
    ("what does etsy take", "us"),
    ("etsy fees uk", "us"),
    ("etsy fees uk", "gb"),
    ("etsy fees canada", "us"),
    ("etsy fees canada", "ca"),
    ("etsy fees australia", "us"),
    ("etsy fees australia", "au"),
    ("etsy fees germany", "us"),
    ("etsy fees germany", "de"),
    ("etsy vs shopify fees", "us"),
    ("etsy seller tax", "us"),
]


def fetch(seed: str, gl: str) -> list[str]:
    params = urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": gl, "q": seed}
    )
    url = f"{ENDPOINT}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    if len(data) > 1 and isinstance(data[1], list):
        return [s for s in data[1] if isinstance(s, str)]
    return []


def load_seeds(path: Path) -> list[tuple[str, str]]:
    seeds: list[tuple[str, str]] = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) == 1:
            seeds.append((parts[0].strip(), "us"))
        else:
            seeds.append((parts[0].strip(), parts[1].strip()))
    return seeds


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Harvest Google Autocomplete suggestions for seed queries."
    )
    parser.add_argument(
        "--seeds",
        type=Path,
        default=None,
        help="Path to seed file (tab-separated seed<TAB>gl). "
        "If omitted, uses the built-in Etsy fee seed list.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("./output"),
        help="Output directory (default: ./output).",
    )
    args = parser.parse_args()

    if args.seeds:
        if not args.seeds.exists():
            print(f"Error: seed file not found: {args.seeds}", file=sys.stderr)
            sys.exit(1)
        seeds = load_seeds(args.seeds)
        print(f"Loaded {len(seeds)} seeds from {args.seeds}")
    else:
        seeds = DEFAULT_SEEDS
        print(f"Using built-in default seed list ({len(seeds)} Etsy fee seeds)")

    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    iso_now = now.isoformat()

    args.output.mkdir(parents=True, exist_ok=True)
    json_path = args.output / f"autocomplete-{today}.json"
    md_path = args.output / f"autocomplete-{today}.md"

    results = []
    for i, (seed, gl) in enumerate(seeds):
        try:
            suggestions = fetch(seed, gl)
            results.append(
                {"seed": seed, "gl": gl, "suggestions": suggestions, "error": None}
            )
            print(
                f"[{i+1}/{len(seeds)}] {seed!r} gl={gl}: "
                f"{len(suggestions)} suggestions"
            )
        except Exception as e:
            results.append(
                {"seed": seed, "gl": gl, "suggestions": [], "error": str(e)}
            )
            print(f"[{i+1}/{len(seeds)}] {seed!r} gl={gl}: ERROR — {e}")
        if i < len(seeds) - 1:
            time.sleep(SLEEP_SECONDS)

    payload = {
        "harvested_at": iso_now,
        "endpoint": ENDPOINT,
        "params_base": {"client": "firefox", "hl": "en"},
        "user_agent": USER_AGENT,
        "results": results,
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))

    successful = sum(1 for r in results if r["error"] is None)
    total_sugs = sum(len(r["suggestions"]) for r in results)
    unique_sugs = len({s for r in results for s in r["suggestions"]})
    failed = [(r["seed"], r["gl"], r["error"]) for r in results if r["error"]]

    md_lines = [
        "# Google Autocomplete harvest",
        "",
        f"Harvested: {today}",
        f"Seeds: {len(seeds)} | Successful: {successful}/{len(seeds)} | "
        f"Total suggestions: {total_sugs} | Unique: {unique_sugs}",
        "",
    ]
    for r in results:
        md_lines.append(f"## {r['seed']} (gl={r['gl']})")
        if r["error"]:
            md_lines.append(f"_Error: {r['error']}_")
        elif not r["suggestions"]:
            md_lines.append("_No suggestions returned._")
        else:
            for s in r["suggestions"]:
                md_lines.append(f"- {s}")
        md_lines.append("")
    md_path.write_text("\n".join(md_lines))

    print()
    print(f"Successful: {successful}/{len(seeds)}")
    print(f"Total suggestions: {total_sugs}")
    print(f"Unique suggestions: {unique_sugs}")
    if failed:
        print("Failed seeds:")
        for seed, gl, err in failed:
            print(f"  - {seed!r} gl={gl}: {err}")
    print()
    print(f"JSON: {json_path}")
    print(f"MD:   {md_path}")


if __name__ == "__main__":
    main()
