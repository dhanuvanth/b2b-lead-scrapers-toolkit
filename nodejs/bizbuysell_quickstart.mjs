const token = process.env.APIFY_API_TOKEN;
if (!token) throw new Error('Set APIFY_API_TOKEN before running this script.');

const response = await fetch('https://api.apify.com/v2/acts/kullet_nunu~bizbuysell-scraper/run-sync-get-dataset-items', {
  method: 'POST',
  headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
  body: JSON.stringify({
  "searchUrlsOrLocations": [
    "california",
    "texas"
  ],
  "keyword": "hvac",
  "fetchListingDetails": true,
  "maxItems": 10
}),
  signal: AbortSignal.timeout(310_000),
});
if (!response.ok) throw new Error(`Apify returned HTTP ${response.status}`);
console.log(JSON.stringify(await response.json(), null, 2));
