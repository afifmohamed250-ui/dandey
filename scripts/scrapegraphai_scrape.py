#!/usr/bin/env python3
"""Scrape URLs with ScrapeGraphAI's v2 /api/scrape endpoint and save markdown output.

Built to answer one question: can ScrapeGraphAI reach page bodies (e.g. Reddit
threads) that Firecrawl returned but couldn't open? Point it at the same URLs
Firecrawl failed on and compare the output.

Usage:
    export SGAI_API_KEY="sgai-..."
    python scripts/scrapegraphai_scrape.py https://reddit.com/r/foo/comments/abc
    python scripts/scrapegraphai_scrape.py --file references/discovery.md

--file extracts every http(s) URL found in the given file (one scrape per URL).

Output: one markdown file per URL under out/scrapegraphai/, plus a summary
table on stdout (URL, status, character count) so you can see at a glance
which pages actually returned a body.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

API_URL = "https://api.scrapegraphai.com/v2/scrape"
URL_RE = re.compile(r"https?://[^\s)\]>\"']+")


def extract_urls(file_path: str) -> list[str]:
    text = Path(file_path).read_text()
    seen = dict.fromkeys(URL_RE.findall(text))
    return list(seen)


def slug_for(url: str) -> str:
    parsed = urlparse(url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", parsed.netloc + parsed.path).strip("-")
    return slug[:120] or "page"


def scrape(url: str, api_key: str, timeout: int) -> dict:
    payload = {
        "url": url,
        "formats": [{"type": "markdown", "mode": "reader"}],
        "fetchConfig": {"mode": "js", "stealth": True, "timeout": timeout * 1000},
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "SGAI-APIKEY": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return {"status": "error", "error": f"HTTP {e.code}: {e.read().decode(errors='replace')}"}
    except urllib.error.URLError as e:
        return {"status": "error", "error": str(e.reason)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("urls", nargs="*", help="URLs to scrape")
    parser.add_argument("--file", help="Markdown/text file to extract URLs from (e.g. references/discovery.md)")
    parser.add_argument("--out", default="out/scrapegraphai", help="Output directory for markdown results")
    parser.add_argument("--timeout", type=int, default=30, help="Per-request timeout in seconds")
    args = parser.parse_args()

    api_key = os.environ.get("SGAI_API_KEY")
    if not api_key:
        print("error: SGAI_API_KEY environment variable is not set", file=sys.stderr)
        return 1

    urls = list(args.urls)
    if args.file:
        if not Path(args.file).exists():
            print(f"error: --file {args.file} does not exist", file=sys.stderr)
            return 1
        urls.extend(extract_urls(args.file))
    urls = list(dict.fromkeys(urls))

    if not urls:
        print("error: no URLs given (pass URLs directly or --file)", file=sys.stderr)
        return 1

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for url in urls:
        result = scrape(url, api_key, args.timeout)
        markdown = ""
        status = result.get("status", "unknown")
        if status == "success":
            markdown = (
                result.get("data", {})
                .get("results", {})
                .get("markdown", {})
                .get("data", "")
            ) or ""
        out_path = out_dir / f"{slug_for(url)}.md"
        out_path.write_text(markdown if markdown else json.dumps(result, indent=2))
        rows.append((url, status, len(markdown)))
        print(f"{status:>8}  {len(markdown):>7} chars  {url}")

    reached = sum(1 for _, status, chars in rows if status == "success" and chars > 0)
    print(f"\n{reached}/{len(rows)} URLs returned a non-empty body. Results saved to {out_dir}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
