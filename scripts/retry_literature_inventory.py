"""Retry only incomplete Europe PMC cells in the frozen v0.2 literature run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from export_literature_priority_scores import PROTOCOL_DIR, read_yaml


def now():
    return datetime.now(timezone.utc).isoformat()


def request_page(endpoint, parameters, timeout):
    with urlopen(f"{endpoint}?{urlencode(parameters)}", timeout=timeout) as response:
        return json.load(response)


def retry_cell(cell, config, timeout, fetch=request_page):
    query = cell["configured_query"]
    result = {"cell": cell["cell"], "query": query, "started_utc": now(),
              "pages": [], "hit_count": None, "status": "incomplete"}
    cursor, seen, ids = "*", set(), set()
    try:
        while True:
            seen.add(cursor)
            parameters = dict(config["parameters"], query=query, cursorMark=cursor)
            page = fetch(config["endpoint"], parameters, timeout)
            count = page["hitCount"]
            next_cursor = page.get("nextCursorMark")
            page_ids = [f"{row['source']}:{row['id']}" for row in page["resultList"]["result"]]
            result["pages"].append({"cursor": cursor, "next_cursor": next_cursor,
                                    "hit_count": count, "ids": page_ids})
            if result["hit_count"] is None:
                result["hit_count"] = count
            if count != result["hit_count"] or ids.intersection(page_ids) or len(page_ids) != len(set(page_ids)):
                raise ValueError("Europe PMC returned changing hit counts or repeated IDs")
            ids.update(page_ids)
            if len(ids) == count:
                result["status"] = "retrieved"
                break
            if len(ids) > count or not page_ids or not next_cursor or next_cursor in seen:
                raise ValueError("Europe PMC pagination ended before the declared hit count")
            cursor = next_cursor
    except (OSError, KeyError, TypeError, ValueError) as exc:
        if isinstance(exc, HTTPError):
            result["error"] = f"HTTP {exc.code}"
        elif isinstance(exc, URLError):
            result["error"] = str(exc.reason)
        else:
            result["error"] = str(exc)
    result["unique_ids_in_responses"] = len({identifier for page in result["pages"] for identifier in page["ids"]})
    result["finished_utc"] = now()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=45)
    args = parser.parse_args()
    protocol = read_yaml(PROTOCOL_DIR / "protocol.yaml")
    manifest = json.loads((PROTOCOL_DIR / "run/manifest.json").read_text(encoding="utf-8"))
    cells = [cell for cell in manifest["cells"]
             if cell["status"] != "retrieved" and cell["cell"].startswith("europe_pmc|")]
    config = protocol["databases"]["europe_pmc"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda cell: retry_cell(cell, config, args.timeout), cells))
    args.output.write_text(json.dumps({
        "catalog_commit": manifest["catalog_commit"], "recent_end": manifest["recent_end"],
        "endpoint": config["endpoint"], "parameters": config["parameters"], "attempts": results,
    }, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(result["cell"], result["status"], result["unique_ids_in_responses"], result.get("error", ""))


if __name__ == "__main__":
    main()
