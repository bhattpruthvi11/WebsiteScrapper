#!/usr/bin/env python3
"""Download Capterra Australia's software category directory as a CSV file."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


DIRECTORY_URL = "https://www.capterra.com.au/directory"
EXPECTED_CATEGORY_COUNT = 1025
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def download_directory(url: str = DIRECTORY_URL, timeout: float = 30) -> str:
    """Fetch the directory HTML, retrying temporary HTTP failures."""
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-AU,en;q=0.9",
        },
    )
    for attempt in range(5):
        try:
            with urlopen(request, timeout=timeout) as response:
                encoding = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(encoding, errors="replace")
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
        except URLError:
            if attempt == 4:
                raise
        time.sleep(2**attempt)
    raise RuntimeError("unreachable")


class CategoryListParser(HTMLParser):
    """Collect anchors nested inside the category-list div."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.div_depth = 0
        self.list_depth: int | None = None
        self.found_list = False
        self.anchor_href: str | None = None
        self.anchor_text: list[str] = []
        self.categories: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "div":
            self.div_depth += 1
            if attributes.get("id") == "categories_list":
                self.list_depth = self.div_depth
                self.found_list = True
        elif self.list_depth is not None and tag == "a" and attributes.get("href"):
            self.anchor_href = attributes["href"]
            self.anchor_text = []

    def handle_data(self, data: str) -> None:
        if self.anchor_href is not None:
            self.anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor_href is not None:
            self.categories.append((" ".join("".join(self.anchor_text).split()), self.anchor_href))
            self.anchor_href = None
            self.anchor_text = []
        if tag == "div":
            if self.list_depth == self.div_depth:
                self.list_depth = None
            self.div_depth -= 1


def extract_categories(html: str, base_url: str = DIRECTORY_URL) -> list[tuple[str, str]]:
    """Extract category names and absolute links from the category list."""
    parser = CategoryListParser()
    parser.feed(html)
    if not parser.found_list:
        raise ValueError("Could not find <div id=\"categories_list\"> in the page")

    categories: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for raw_name, raw_href in parser.categories:
        name = raw_name.strip()
        href = raw_href.strip()
        if not name or not href:
            continue
        category = (name, urljoin(base_url, href))
        if category not in seen:
            categories.append(category)
            seen.add(category)
    return categories


def write_csv(categories: list[tuple[str, str]], output: Path) -> None:
    """Write category rows using the column names requested by the data consumer."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(("Category_name", "link"))
        writer.writerows(categories)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract Capterra Australia categories into a CSV file."
    )
    parser.add_argument("-o", "--output", type=Path, default=Path("categories.csv"))
    parser.add_argument("--url", default=DIRECTORY_URL, help=argparse.SUPPRESS)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument(
        "--expected-count",
        type=int,
        default=EXPECTED_CATEGORY_COUNT,
        help="fail unless this many categories are found; use 0 to disable (default: 1025)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        html = download_directory(args.url, args.timeout)
        categories = extract_categories(html, args.url)
        if args.expected_count and len(categories) != args.expected_count:
            raise ValueError(
                f"expected {args.expected_count} categories, found {len(categories)}; "
                "the page structure may have changed"
            )
        write_csv(categories, args.output)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Wrote {len(categories)} categories to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
