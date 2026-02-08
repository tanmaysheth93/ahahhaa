#!/usr/bin/env python3
"""Serve the static UI and generate combined feeds on demand."""

from __future__ import annotations

import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from scripts.aggregate import generate  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the news UI with live feeds.")
    parser.add_argument(
        "--feeds",
        default="feeds.json",
        help="Path to feeds JSON file (default: feeds.json)",
    )
    parser.add_argument(
        "--out-dir",
        default="public",
        help="Directory for generated feeds and UI assets (default: public)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to serve on (default: 8000)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=200,
        help="Maximum number of items to output (default: 200)",
    )
    return parser.parse_args()


class FeedHandler(SimpleHTTPRequestHandler):
    def __init__(
        self,
        *args,
        feeds_path: Path,
        out_dir: Path,
        limit: int,
        **kwargs,
    ) -> None:
        self._feeds_path = feeds_path
        self._out_dir = out_dir
        self._limit = limit
        super().__init__(*args, directory=str(out_dir), **kwargs)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in {"/combined.json", "/combined.xml"}:
            generate(self._feeds_path, self._out_dir, self._limit)
        super().do_GET()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.out_dir)
    feeds_path = Path(args.feeds)

    handler = lambda *handler_args, **handler_kwargs: FeedHandler(
        *handler_args,
        feeds_path=feeds_path,
        out_dir=out_dir,
        limit=args.limit,
        **handler_kwargs,
    )

    server = ThreadingHTTPServer(("0.0.0.0", args.port), handler)
    print(f"Serving on http://localhost:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
