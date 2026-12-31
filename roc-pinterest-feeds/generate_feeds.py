#!/usr/bin/env python3
"""ROC Pinterest RSS feed generator.

Reads Fourthwall's public merchant feed for rallyoffcourt.com, dedupes
variants into products, routes products by keyword into eight
board-specific Pinterest RSS 2.0 feeds, and writes an audit.json.

Implements the July 22, 2026 design preserved in Notion
("Pinterest RSS Auto-Publishing System"). Rebuilt Dec 31, 2026 because
the original source attachments could not be extracted from Notion
through the connector; behavior follows the documented spec:
  - reject items missing title, product link, or product image
  - reject product links outside rallyoffcourt.com
  - exclude "(FLAG)" / Flag Colors duplicates from the evergreen layer
  - stable GUID per product (the product URL)
  - Pin titles kept under 60 characters
  - descriptions end with "Life Beyond Play. rallyoffcourt.com"
  - each board feed capped (default 8 items)
"""
import gzip
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import formatdate
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "roc-pinterest-config.json"
FEEDS_DIR = HERE / "feeds"
G = "{http://base.google.com/ns/1.0}"


def fetch_feed(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "roc-pinterest-feeds/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip" or data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
    return data


def load_products(xml_bytes: bytes, claimed_domain: str, exclude_patterns):
    root = ET.fromstring(xml_bytes)
    items = root.find("channel").findall("item")
    products = {}
    audit = {"source_items": len(items), "skipped_missing_fields": [],
             "skipped_foreign_link": [], "excluded_flag_duplicates": []}
    for it in items:
        title = (it.findtext(G + "title") or "").strip()
        link = (it.findtext(G + "link") or "").strip()
        image = (it.findtext(G + "image_link") or "").strip()
        if not title or not link or not image:
            audit["skipped_missing_fields"].append(title or link or "(untitled)")
            continue
        if urlparse(link).netloc != claimed_domain:
            audit["skipped_foreign_link"].append(link)
            continue
        if any(p.lower() in title.lower() for p in exclude_patterns):
            audit["excluded_flag_duplicates"].append(title)
            continue
        group = it.findtext(G + "item_group_id") or link
        if group not in products:  # first variant wins; one Pin per product
            products[group] = {
                "title": title,
                "link": link,
                "image": image,
                "description": (it.findtext(G + "description") or "").strip(),
                "price": (it.findtext(G + "price") or "").strip(),
                "availability": (it.findtext(G + "availability") or "").strip(),
            }
    audit["distinct_products"] = len(products)
    return list(products.values()), audit


def pin_title(title: str) -> str:
    t = title.replace("The ROC ", "").replace("The ", "")
    return t[:57].rstrip() if len(t) > 60 else t


def pin_description(product, suffix: str) -> str:
    desc = product["description"]
    first = desc.split(". ")[0].strip()
    if first and not first.endswith("."):
        first += "."
    price = product["price"].replace(" USD", "")
    parts = [p for p in [first, f"${price} at rallyoffcourt.com." if price else "", suffix] if p]
    return " ".join(parts)


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def render_feed(board_name: str, feed_url: str, products, suffix: str) -> str:
    now = formatdate(usegmt=True)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">',
           "<channel>",
           f"<title>Rally Off Court — {esc(board_name)}</title>",
           "<link>https://rallyoffcourt.com</link>",
           f"<description>ROC products for the Pinterest board “{esc(board_name)}”. Life Beyond Play.</description>",
           f"<lastBuildDate>{now}</lastBuildDate>"]
    for p in products:
        out += ["<item>",
                f"<title>{esc(pin_title(p['title']))}</title>",
                f"<link>{esc(p['link'])}</link>",
                f"<description>{esc(pin_description(p, suffix))}</description>",
                f'<guid isPermaLink="true">{esc(p["link"])}</guid>',
                f"<pubDate>{now}</pubDate>",
                f'<enclosure url="{esc(p["image"])}" type="image/jpeg" />',
                f'<media:content url="{esc(p["image"])}" medium="image" />',
                "</item>"]
    out += ["</channel>", "</rss>", ""]
    return "\n".join(out)


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    xml_bytes = fetch_feed(config["source_feed"])
    products, audit = load_products(xml_bytes, config["claimed_domain"],
                                    config["exclude_title_patterns"])
    cap = int(config.get("max_items_per_feed", 8))
    suffix = config["description_suffix"]
    FEEDS_DIR.mkdir(parents=True, exist_ok=True)
    audit["boards"] = {}
    audit["unclassified"] = []
    routed_links = set()
    for board in config["boards"]:
        matched = []
        for p in products:
            hay = (p["title"] + " " + p["link"]).lower()
            if any(k.lower() in hay for k in board["any_keywords"]):
                matched.append(p)
                routed_links.add(p["link"])
        capped = matched[:cap]
        feed_xml = render_feed(board["board"], board["file"], capped, suffix)
        (FEEDS_DIR / board["file"]).write_text(feed_xml, encoding="utf-8")
        audit["boards"][board["board"]] = {
            "file": board["file"], "matched": len(matched),
            "published_items": len(capped),
            "items": [p["link"] for p in capped],
        }
    audit["unclassified"] = [p["link"] for p in products if p["link"] not in routed_links]
    (HERE / "audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps({b: v["published_items"] for b, v in audit["boards"].items()},
                     indent=2))
    print("unclassified:", len(audit["unclassified"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
