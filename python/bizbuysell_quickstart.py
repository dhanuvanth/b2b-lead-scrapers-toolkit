"""Run BizBuySell Acquisition Deals with Python's standard library."""
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main():
    token = os.environ.get("APIFY_API_TOKEN")
    if not token:
        raise SystemExit("Set APIFY_API_TOKEN before running this script.")
    payload = {
      "searchUrlsOrLocations": [
        "california",
        "texas"
      ],
      "keyword": "hvac",
      "fetchListingDetails": True,
      "maxItems": 10
    }
    request = Request(
        "https://api.apify.com/v2/acts/kullet_nunu~bizbuysell-scraper/run-sync-get-dataset-items",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=310) as response:
            print(json.dumps(json.load(response), indent=2))
    except HTTPError as error:
        raise SystemExit(f"Apify returned HTTP {error.code}") from None


if __name__ == "__main__":
    main()
