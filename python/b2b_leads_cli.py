"""Run the toolkit's Apify actors from Python or the command line."""
import argparse
import csv
import io
import json
import os
import shlex
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ACTORS = ("thomasnet", "loopnet", "bizbuysell")
PROPERTY_TYPES = ("all", "retail", "office", "industrial", "multifamily",
                  "land", "hospitality", "healthcare", "specialty")


def endpoint(actor):
    if actor not in ACTORS:
        raise ValueError(f"Unknown actor {actor!r}")
    return f"https://api.apify.com/v2/acts/kullet_nunu~{actor}-scraper/run-sync-get-dataset-items"


def run_actor(actor, payload, *, backend="urllib"):
    """Return a list of dataset records. Optional backends require extra packages."""
    url = endpoint(actor)
    token = os.environ.get("APIFY_API_TOKEN")
    if not token:
        raise ValueError("Set APIFY_API_TOKEN before running an actor.")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    if backend == "urllib":
        request = Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
        try:
            with urlopen(request, timeout=310) as response:
                rows = json.load(response)
        except HTTPError as error:
            raise RuntimeError(f"Apify returned HTTP {error.code}") from None
    elif backend == "requests":
        import requests

        response = requests.post(url, json=payload, headers=headers, timeout=310)
        if not response.ok:
            raise RuntimeError(f"Apify returned HTTP {response.status_code}")
        rows = response.json()
    elif backend == "apify-client":
        from apify_client import ApifyClient

        client = ApifyClient(token)
        run = client.actor(f"kullet_nunu/{actor}-scraper").call(run_input=payload)
        if not run or run.get("status") != "SUCCEEDED":
            raise RuntimeError("Apify actor run did not succeed.")
        rows = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    else:
        raise ValueError(f"Unknown backend {backend!r}")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Expected an Apify dataset array of objects.")
    return rows


def max_items(value):
    number = int(value)
    if not 1 <= number <= 1000:
        raise argparse.ArgumentTypeError("must be between 1 and 1000")
    return number


def parser():
    common = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("--dry-run", action="store_true")
    common.add_argument("--output", choices=("json", "csv"))
    common.add_argument("--out-file", type=Path)
    cli = argparse.ArgumentParser(description=__doc__, parents=[common])
    actors = cli.add_subparsers(dest="actor", required=True)
    thomasnet, loopnet, bizbuysell = [
        actors.add_parser(name, parents=[common]) for name in ACTORS
    ]
    for command in (thomasnet, loopnet, bizbuysell):
        command.add_argument("--max-items", dest="maxItems", type=max_items, default=10)
    thomasnet.add_argument("--query", dest="searchQuery", default="cnc machining")
    thomasnet.add_argument("--location", default="Texas")
    thomasnet.add_argument("--location-mode", dest="locationMode",
                           choices=("located", "served"), default="located")
    thomasnet.add_argument("--company-name", dest="companyName", default=argparse.SUPPRESS)
    thomasnet.add_argument("--supplier-urls", dest="supplierUrls", nargs="+",
                           default=argparse.SUPPRESS)
    loopnet.add_argument("--location", default="Texas")
    loopnet.add_argument("--property-type", dest="propertyType",
                         choices=PROPERTY_TYPES, default="retail")
    loopnet.add_argument("--listing-type", dest="listingType",
                         choices=("for-sale", "for-lease"), default="for-sale")
    loopnet.add_argument("--keyword", default=argparse.SUPPRESS)
    loopnet.add_argument("--listing-urls", dest="listingUrls", nargs="+",
                         default=argparse.SUPPRESS)
    loopnet.add_argument("--no-details", dest="includeDetails", action="store_false")
    bizbuysell.add_argument("--locations", dest="searchUrlsOrLocations",
                            nargs="+", default=["california", "texas"])
    bizbuysell.add_argument("--keyword", default="restaurant")
    bizbuysell.add_argument("--details", dest="fetchListingDetails", action="store_true")
    return cli


def as_csv(rows):
    if not rows:
        return ""
    fields = list(dict.fromkeys(key for row in rows for key in row))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, ensure_ascii=False)
                         if isinstance(value, (list, dict, bool)) else value
                         for key, value in row.items()})
    return output.getvalue()


def main(argv=None):
    cli = parser()
    payload = vars(cli.parse_args(argv))
    actor = payload.pop("actor")
    output = payload.pop("output", "json")
    out_file = payload.pop("out_file", None)

    if payload.pop("dry_run", False):
        url = endpoint(actor)
        body = json.dumps(payload, ensure_ascii=False)
        curl = (
            f'curl --request POST {shlex.quote(url)} '
            '-H "Authorization: Bearer ${APIFY_API_TOKEN}" '
            f"-H 'Content-Type: application/json' --data-raw {shlex.quote(body)}"
        )
        print(f"Endpoint: {url}\nPayload: {body}\n{curl}")
        return

    try:
        rows = run_actor(actor, payload)
        result = as_csv(rows) if output == "csv" else json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
        if out_file:
            out_file.write_bytes(result.encode("utf-8"))
        else:
            print(result, end="")
    except (OSError, RuntimeError, ValueError) as error:
        cli.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
