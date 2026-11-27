# B2B Lead Extraction Toolkit

[![ThomasNet on Apify](https://img.shields.io/badge/Apify-ThomasNet-blue)](https://apify.com/kullet_nunu/thomasnet-scraper)
[![LoopNet on Apify](https://img.shields.io/badge/Apify-LoopNet-blue)](https://apify.com/kullet_nunu/loopnet-scraper)
[![BizBuySell on Apify](https://img.shields.io/badge/Apify-BizBuySell-blue)](https://apify.com/kullet_nunu/bizbuysell-scraper)

Extract industrial suppliers, commercial real estate listings, and businesses for sale using Apify, importable n8n workflows, and dependency-free Python and Node.js CLIs.

| Actor | Use case | Screening in n8n |
| --- | --- | --- |
| [ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper) | Supplier sourcing and B2B prospecting | Contact availability and verification score |
| [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper) | Commercial property acquisition and leasing | Cap rate and broker contacts |
| [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper) | Search fund and M&A deal sourcing | Asking price to cash flow multiple |

## Import an n8n workflow

1. Copy any direct raw URL below (or open the workflow file and download the JSON):
   - **ThomasNet B2B Supplier Leads (`n8n` JSON):** `https://raw.githubusercontent.com/dhanuvanth/b2b-lead-scrapers-toolkit/main/n8n-workflows/thomasnet-b2b-supplier-leads.json`
   - **LoopNet Commercial Real Estate Leads (`n8n` JSON):** `https://raw.githubusercontent.com/dhanuvanth/b2b-lead-scrapers-toolkit/main/n8n-workflows/loopnet-commercial-real-estate-leads.json`
   - **BizBuySell M&A Acquisition Deals (`n8n` JSON):** `https://raw.githubusercontent.com/dhanuvanth/b2b-lead-scrapers-toolkit/main/n8n-workflows/bizbuysell-acquisition-deals.json`
2. In the n8n workflow editor, use **… → Import from URL** and paste the raw URL, or use **Import from File** and select the local JSON.
3. Make `APIFY_API_TOKEN` available to the n8n process, including its worker if you use one. If your deployment blocks environment expressions, remove the inline Authorization header from the HTTP Request node and select an n8n Header Auth credential with the header name `Authorization` and value `Bearer YOUR_APIFY_API_TOKEN`.
4. Edit **Set Search Parameters**, run **Manual Trigger**, and inspect the final node output before connecting a destination.

[ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper) · [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper) · [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper)

## ThomasNet Scraper API

ThomasNet Supplier Scraper Python · ThomasNet n8n Workflow

[Import workflow](n8n-workflows/thomasnet-b2b-supplier-leads.json) · [Sample dataset](examples/thomasnet-sample-output.json) · [ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper)

Retains suppliers with a website or phone, then ranks them by available contact channels, Xometry verification, and claimed status. The last node emits fields to map into HubSpot, Salesforce, Google Sheets, Slack, or an outreach email.

| Input | Type | Default | Meaning |
| --- | --- | --- | --- |
| `searchQuery` | string | `"cnc machining"` | Product, service, or capability |
| `location` | string | `"Texas"` | US state, Canadian province, city, or ZIP |
| `locationMode` | string | `"located"` | `located`, `served` |
| `companyName` | string | Optional | Filter by company name |
| `supplierUrls` | string array | Optional | Supplier profile URLs |
| `maxItems` | integer | `10` | 1–1000 |

Dataset fields

`supplierId`, `companyName`, `profileUrl`, `website`, `phone`, `address`, `city`, `state`, `stateName`, `zipCode`, `country`, `annualRevenue`, `employeeCount`, `yearFounded`, `supplierType`, `tier`, `primaryCategory`, `description`, `certifications`, `capabilities`, `categories`, `isClaimed`, `xometryVerified`, `scrapedAt`.

With `APIFY_API_TOKEN` set in your shell, run any of these commands from the repository root.

```bash
curl --request POST 'https://api.apify.com/v2/acts/kullet_nunu~thomasnet-scraper/run-sync-get-dataset-items' -H "Authorization: Bearer ${APIFY_API_TOKEN}" -H 'Content-Type: application/json' --data-raw '{"searchQuery":"cnc machining","location":"Texas","locationMode":"located","maxItems":10}'
python3 python/b2b_leads_cli.py thomasnet --query "cnc machining" --location "Texas" --max-items 10
node nodejs/b2b_leads_cli.mjs thomasnet --query "cnc machining" --location "Texas" --max-items 10
```

Standalone scripts are available for [Python](python/thomasnet_quickstart.py) and [Node.js](nodejs/thomasnet_quickstart.mjs).

## LoopNet Commercial Real Estate API

LoopNet Scraper Python / n8n · Scrape LoopNet Listings

[Import workflow](n8n-workflows/loopnet-commercial-real-estate-leads.json) · [Sample dataset](examples/loopnet-sample-output.json) · [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper)

Normalizes cap rate as a percentage, flags listings at or above 6%, and groups broker details. A missing or unparseable cap rate leaves the screen result unknown.

| Input | Type | Default | Meaning |
| --- | --- | --- | --- |
| `location` | string | `"Texas"` | State name or abbreviation, city-state slug such as `dallas-tx`, or `usa` |
| `propertyType` | string | `"retail"` | `all`, `retail`, `office`, `industrial`, `multifamily`, `land`, `hospitality`, `healthcare`, `specialty` |
| `listingType` | string | `"for-sale"` | `for-sale`, `for-lease` |
| `keyword` | string | Optional | Listing keyword |
| `listingUrls` | string array | Optional | Direct listing URLs |
| `includeDetails` | boolean | `true` | Fetch listing detail fields |
| `maxItems` | integer | `10` | 1–1000 |

Dataset fields

`listingId`, `propertyTitle`, `listingUrl`, `subtitle`, `address`, `city`, `state`, `zipCode`, `price`, `capRate`, `buildingSize`, `lotSize`, `propertyType`, `propertySubtype`, `brokerName`, `brokerCompany`, `brokerPhone`, `listingType`, `pricePerSf`, `occupancy`, `zoning`, `description`, `imageUrl`, `scrapedAt`.

With `APIFY_API_TOKEN` set in your shell, run any of these commands from the repository root.

```bash
curl --request POST 'https://api.apify.com/v2/acts/kullet_nunu~loopnet-scraper/run-sync-get-dataset-items' -H "Authorization: Bearer ${APIFY_API_TOKEN}" -H 'Content-Type: application/json' --data-raw '{"location":"Texas","propertyType":"industrial","listingType":"for-sale","includeDetails":true,"maxItems":10}'
python3 python/b2b_leads_cli.py loopnet --location "Texas" --property-type "industrial" --listing-type "for-sale" --max-items 10
node nodejs/b2b_leads_cli.mjs loopnet --location "Texas" --property-type "industrial" --listing-type "for-sale" --max-items 10
```

Standalone scripts are available for [Python](python/loopnet_quickstart.py) and [Node.js](nodejs/loopnet_quickstart.mjs).

## BizBuySell Scraper API

BizBuySell Business for Sale Scraper · M&A Deal Flow Automation n8n

[Import workflow](n8n-workflows/bizbuysell-acquisition-deals.json) · [Sample dataset](examples/bizbuysell-sample-output.json) · [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper)

Divides positive asking price by positive cash flow and flags deals at or below 4×. Missing, unparseable, or nonpositive values leave the screen result unknown.

| Input | Type | Default | Meaning |
| --- | --- | --- | --- |
| `searchUrlsOrLocations` | string array | `["california","texas"]` | Search or listing URLs, state or metro slugs |
| `keyword` | string | `"restaurant"` | Industry or keyword such as `hvac`, `laundromat`, `manufacturing`, or `saas` |
| `fetchListingDetails` | boolean | `false` | Enable for EBITDA and gross revenue enrichment when available |
| `maxItems` | integer | `10` | 1–1000 |

Dataset fields

`listingId`, `title`, `askingPrice`, `cashFlow`, `grossRevenue`, `ebitda`, `location`, `state`, `industry`, `description`, `brokerName`, `brokerCompany`, `brokerPhone`, `brokerProfileUrl`, `listingUrl`, `imageUrl`, `scrapedAt`.

With `APIFY_API_TOKEN` set in your shell, run any of these commands from the repository root.

```bash
curl --request POST 'https://api.apify.com/v2/acts/kullet_nunu~bizbuysell-scraper/run-sync-get-dataset-items' -H "Authorization: Bearer ${APIFY_API_TOKEN}" -H 'Content-Type: application/json' --data-raw '{"searchUrlsOrLocations":["california","texas"],"keyword":"hvac","fetchListingDetails":true,"maxItems":10}'
python3 python/b2b_leads_cli.py bizbuysell --locations california texas --keyword "hvac" --details --max-items 10
node nodejs/b2b_leads_cli.mjs bizbuysell --locations california texas --keyword "hvac" --details --max-items 10
```

Standalone scripts are available for [Python](python/bizbuysell_quickstart.py) and [Node.js](nodejs/bizbuysell_quickstart.mjs).

## Local CLI and SDK usage

Use Python 3.8+ or Node.js 18+. Add `--dry-run` to preview the endpoint, JSON input, and shell-ready cURL command without a token. Use `--output csv --out-file leads.csv` for CSV export. The default is JSON on standard output. The synchronous endpoint is best suited to small batches. For longer runs, start the Actor asynchronously and retrieve items from its default dataset after the run succeeds.

```bash
PYTHONPATH=python python3 -c 'from b2b_leads_cli import run_actor; print(run_actor("thomasnet", {"maxItems": 5}))'
```

For optional Python clients, install [requirements.txt](python/requirements.txt) and pass `backend="requests"` or `backend="apify-client"` to `run_actor`.

[ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper) · [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper) · [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper)

## MCP / AI agent integration

Add Apify’s MCP server to an MCP-capable client using its Apify integration, then authenticate through the client. Use Actor discovery with the exact ID `kullet_nunu/thomasnet-scraper`, `kullet_nunu/loopnet-scraper`, or `kullet_nunu/bizbuysell-scraper`. Ask the agent to call the selected Actor with the input fields above and return the dataset records. For an agent with HTTP tools, register one POST tool per synchronous endpoint with the same input schema and inject the bearer header from the runtime environment. For example, request industrial listings for sale in Texas with `includeDetails: true` and `maxItems: 10`, then return address, cap rate, and broker company for review.

[ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper) · [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper) · [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper)

## Offline verification

```bash
python3 -m unittest discover -s tests -v
```

The tests require Node.js 18+ and Python and run without live calls. The dataset examples use fictional records with the fields supplied for each Actor.

MIT-licensed. See [LICENSE](LICENSE). [ThomasNet on Apify](https://apify.com/kullet_nunu/thomasnet-scraper) · [LoopNet on Apify](https://apify.com/kullet_nunu/loopnet-scraper) · [BizBuySell on Apify](https://apify.com/kullet_nunu/bizbuysell-scraper)
