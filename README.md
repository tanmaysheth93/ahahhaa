# India Business News Aggregator

This repo aggregates RSS feeds from top Indian business news outlets, plus private
_equity and investment banking_ coverage, into a single combined feed and a simple
web interface.

## What's included

- `feeds.json` lists the sources grouped by category.
- `scripts/aggregate.py` pulls each feed, merges items, and outputs:
  - `public/combined.json`
  - `public/combined.xml`
- `public/index.html` provides a simple interface for browsing the combined feed.

## Generate the combined feed

```bash
python scripts/aggregate.py --feeds feeds.json --out-dir public
```

## Preview the news interface

```bash
python scripts/serve.py --feeds feeds.json --out-dir public --port 8000
```

Open <http://localhost:8000>.

## Notes

Some publishers may throttle or block automated requests, or require
subscriptions for full content. Adjust `feeds.json` as needed.

If your browser shows an offline message or the status banner lists failed feeds,
verify that `python scripts/serve.py --feeds feeds.json --out-dir public --port 8000`
is running and that your machine can reach the feed URLs from the command line.
