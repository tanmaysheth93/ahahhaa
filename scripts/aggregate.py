#!/usr/bin/env python3
"""Aggregate multiple RSS/Atom feeds into combined JSON and RSS outputs."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree

USER_AGENT = "IndiaBusinessNewsAggregator/1.0"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate RSS feeds into one output.")
    parser.add_argument(
        "--feeds",
        default="feeds.json",
        help="Path to feeds JSON file (default: feeds.json)",
    )
    parser.add_argument(
        "--out-dir",
        default="public",
        help="Output directory for combined feeds (default: public)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=200,
        help="Maximum number of items to output (default: 200)",
    )
    return parser.parse_args()


def load_sources(path: Path) -> List[Dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("feeds.json must contain a 'sources' list")
    return sources


def fetch_xml(url: str) -> Optional[ElementTree.Element]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=20) as response:
            content = response.read()
    except URLError:
        return None
    try:
        return ElementTree.fromstring(content)
    except ElementTree.ParseError:
        return None


def parse_rss(channel: ElementTree.Element, source: Dict[str, str]) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for item in channel.findall("item"):
        items.append(
            {
                "title": (item.findtext("title") or "Untitled").strip(),
                "link": (item.findtext("link") or "").strip(),
                "summary": (item.findtext("description") or "").strip(),
                "published": parse_date(item.findtext("pubDate")),
                "source": source.get("name", "Unknown"),
                "category": source.get("category", "Uncategorized"),
            }
        )
    return items


def parse_atom(feed: ElementTree.Element, source: Dict[str, str]) -> List[Dict[str, Any]]:
    ns = "{http://www.w3.org/2005/Atom}"
    items: List[Dict[str, Any]] = []
    for entry in feed.findall(f"{ns}entry"):
        link_el = entry.find(f"{ns}link")
        link = link_el.attrib.get("href") if link_el is not None else ""
        summary = entry.findtext(f"{ns}summary") or entry.findtext(f"{ns}content") or ""
        items.append(
            {
                "title": (entry.findtext(f"{ns}title") or "Untitled").strip(),
                "link": link.strip(),
                "summary": summary.strip(),
                "published": parse_date(
                    entry.findtext(f"{ns}updated")
                    or entry.findtext(f"{ns}published")
                ),
                "source": source.get("name", "Unknown"),
                "category": source.get("category", "Uncategorized"),
            }
        )
    return items


def parse_date(value: Optional[str]) -> str:
    if not value:
        return datetime.now(timezone.utc).isoformat()
    for fmt in (
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S%Z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
    ):
        try:
            return datetime.strptime(value.strip(), fmt).astimezone(timezone.utc).isoformat()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(value.strip()).astimezone(timezone.utc).isoformat()
    except ValueError:
        return datetime.now(timezone.utc).isoformat()


def collect_items(
    sources: List[Dict[str, str]]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]]]:
    items: List[Dict[str, Any]] = []
    failures: List[Dict[str, str]] = []
    for source in sources:
        url = source.get("url")
        name = source.get("name", "Unknown")
        if not url:
            continue
        root = fetch_xml(url)
        if root is None:
            failures.append({"name": name, "url": url})
            continue
        if root.tag == "rss":
            channel = root.find("channel")
            if channel is not None:
                items.extend(parse_rss(channel, source))
            continue
        if root.tag.endswith("feed"):
            items.extend(parse_atom(root, source))
            continue
        failures.append({"name": name, "url": url})
    items.sort(key=lambda item: item["published"], reverse=True)
    return items, failures


def write_json(
    out_path: Path, items: List[Dict[str, Any]], failures: List[Dict[str, str]]
) -> None:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": items,
        "failures": failures,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_rss(out_path: Path, items: List[Dict[str, Any]]) -> None:
    from xml.etree.ElementTree import Element, SubElement, tostring

    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = "India Business News Aggregator"
    SubElement(channel, "link").text = "http://localhost:8000"
    SubElement(channel, "description").text = (
        "Combined feed for India business, private equity, and investment banking news."
    )
    SubElement(channel, "lastBuildDate").text = datetime.now(
        timezone.utc
    ).strftime("%a, %d %b %Y %H:%M:%S %z")

    for item in items:
        entry = SubElement(channel, "item")
        SubElement(entry, "title").text = item["title"]
        SubElement(entry, "link").text = item["link"] or ""
        SubElement(entry, "description").text = item["summary"]
        SubElement(entry, "pubDate").text = datetime.fromisoformat(
            item["published"]
        ).strftime("%a, %d %b %Y %H:%M:%S %z")
        SubElement(entry, "category").text = item["category"]
        SubElement(entry, "source").text = item["source"]

    out_path.write_text(tostring(rss, encoding="unicode"), encoding="utf-8")


def generate(feeds_path: Path, out_dir: Path, limit: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = load_sources(feeds_path)
    items, failures = collect_items(sources)
    items = items[:limit]
    if not items:
        cached = out_dir / "combined.json"
        if cached.exists():
            return
        items = [
            {
                "title": "Feeds temporarily unavailable",
                "link": "",
                "summary": (
                    "The feed sources could not be reached from this machine. "
                    "Verify your internet connection or try again."
                ),
                "published": datetime.now(timezone.utc).isoformat(),
                "source": "Aggregator",
                "category": "Status",
            }
        ]
    write_json(out_dir / "combined.json", items, failures)
    write_rss(out_dir / "combined.xml", items)


def main() -> None:
    args = parse_args()
    feeds_path = Path(args.feeds)
    out_dir = Path(args.out_dir)
    generate(feeds_path, out_dir, args.limit)


if __name__ == "__main__":
    main()
