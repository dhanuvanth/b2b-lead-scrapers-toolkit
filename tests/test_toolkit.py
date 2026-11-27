import json
import shlex
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTORS = {
    "thomasnet": [
        "thomasnet-b2b-supplier-leads",
        "supplierId companyName profileUrl website phone address city state stateName zipCode country annualRevenue employeeCount yearFounded supplierType tier primaryCategory description certifications capabilities categories isClaimed xometryVerified scrapedAt"
    ],
    "loopnet": [
        "loopnet-commercial-real-estate-leads",
        "listingId propertyTitle listingUrl subtitle address city state zipCode price capRate buildingSize lotSize propertyType propertySubtype brokerName brokerCompany brokerPhone listingType pricePerSf occupancy zoning description imageUrl scrapedAt"
    ],
    "bizbuysell": [
        "bizbuysell-acquisition-deals",
        "listingId title askingPrice cashFlow grossRevenue ebitda location state industry description brokerName brokerCompany brokerPhone brokerProfileUrl listingUrl imageUrl scrapedAt"
    ]
}
CLI_CASES = {
    "thomasnet": (
        ["--query", "5-axis 'CNC'", "--location", "Texas", "--location-mode", "served",
         "--max-items", "13"],
        {"searchQuery": "5-axis 'CNC'", "location": "Texas", "locationMode": "served",
         "maxItems": 13},
    ),
    "loopnet": (
        ["--location", "dallas-tx", "--property-type", "industrial", "--listing-type",
         "for-lease", "--no-details", "--max-items", "14"],
        {"location": "dallas-tx", "propertyType": "industrial", "listingType": "for-lease",
         "includeDetails": False, "maxItems": 14},
    ),
    "bizbuysell": (
        ["--locations", "california", "texas", "--keyword", "hvac", "--details",
         "--max-items", "15"],
        {"searchUrlsOrLocations": ["california", "texas"], "keyword": "hvac",
         "fetchListingDetails": True, "maxItems": 15},
    ),
}
WORKFLOW_PAYLOADS = {
    "thomasnet": {"searchQuery": "cnc machining", "location": "Texas",
                  "locationMode": "located", "maxItems": 25},
    "loopnet": {"location": "Texas", "propertyType": "industrial",
                "listingType": "for-sale", "includeDetails": True, "maxItems": 25},
    "bizbuysell": {"searchUrlsOrLocations": ["california", "texas"], "keyword": "hvac",
                   "fetchListingDetails": True, "maxItems": 25},
}


def endpoint(actor):
    return f"https://api.apify.com/v2/acts/kullet_nunu~{actor}-scraper/run-sync-get-dataset-items"


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ToolkitTests(unittest.TestCase):
    def test_workflows(self):
        for actor, (stem, _) in ACTORS.items():
            with self.subTest(actor=actor):
                workflow = load_json(f"n8n-workflows/{stem}.json")
                self.assertTrue({"name", "nodes", "connections", "settings", "meta",
                                 "versionId"} <= workflow.keys())
                nodes = workflow["nodes"]
                self.assertGreaterEqual(len(nodes), 4)
                self.assertEqual(len({node["id"] for node in nodes}), len(nodes))
                self.assertEqual(nodes[0]["type"], "n8n-nodes-base.manualTrigger")
                self.assertEqual(nodes[1]["type"], "n8n-nodes-base.set")
                self.assertEqual(json.loads(nodes[1]["parameters"]["jsonOutput"]),
                                 WORKFLOW_PAYLOADS[actor])
                self.assertEqual(nodes[2]["type"], "n8n-nodes-base.httpRequest")
                request = nodes[2]["parameters"]
                self.assertEqual(request["method"], "POST")
                self.assertEqual(request["url"], endpoint(actor))
                self.assertEqual(request["jsonBody"], "={{ JSON.stringify($json) }}")
                self.assertIn({"name": "Authorization", "value": "=Bearer {{$env.APIFY_API_TOKEN}}"},
                              request["headerParameters"]["parameters"])
                for source, target in zip(nodes, nodes[1:]):
                    self.assertEqual(workflow["connections"][source["name"]]["main"],
                                     [[{"node": target["name"], "type": "main", "index": 0}]])

    def test_dry_run(self):
        commands = ((sys.executable, "python/b2b_leads_cli.py"),
                    ("node", "nodejs/b2b_leads_cli.mjs"))
        for command in commands:
            for actor, (flags, expected) in CLI_CASES.items():
                with self.subTest(command=command, actor=actor):
                    result = subprocess.run(
                        [*command, "--dry-run", actor, *flags, "--output", "csv"],
                        cwd=ROOT, capture_output=True, text=True, check=True, env={},
                    )
                    url, payload, curl = result.stdout.splitlines()
                    self.assertEqual(url, f"Endpoint: {endpoint(actor)}")
                    self.assertEqual(json.loads(payload[len("Payload: "):]), expected)
                    parts = shlex.split(curl)
                    self.assertEqual(parts[:4], ["curl", "--request", "POST", endpoint(actor)])
                    self.assertIn("Authorization: Bearer ${APIFY_API_TOKEN}", parts)
                    self.assertEqual(json.loads(parts[parts.index("--data-raw") + 1]), expected)

    def test_sample_fields(self):
        for actor, (_, fields) in ACTORS.items():
            with self.subTest(actor=actor):
                rows = load_json(f"examples/{actor}-sample-output.json")
                self.assertTrue(rows)
                for row in rows:
                    self.assertEqual(set(row), set(fields.split()))

    def test_workflow_transforms(self):
        runner = """
const {rows, code} = JSON.parse(process.argv[1]);
let items = rows.map(json => ({json}));
for (const source of code) {
  items = new Function('$input', source)({all: () => items});
}
console.log(JSON.stringify(items.map(item => item.json)));
"""
        for actor, (stem, _) in ACTORS.items():
            with self.subTest(actor=actor):
                workflow = load_json(f"n8n-workflows/{stem}.json")
                rows = load_json(f"examples/{actor}-sample-output.json")
                missing = dict(rows[0])
                if actor == "thomasnet":
                    missing.update(website="  ", phone=None)
                elif actor == "loopnet":
                    missing["capRate"] = "Undisclosed"
                else:
                    missing["cashFlow"] = "$0"
                code = [node["parameters"]["jsCode"] for node in workflow["nodes"][3:]]
                result = subprocess.run(
                    ["node", "-e", runner, json.dumps({"rows": [*rows, missing], "code": code})],
                    cwd=ROOT, capture_output=True, text=True, check=True, env={},
                )
                output = json.loads(result.stdout)
                if actor == "thomasnet":
                    self.assertEqual(len(output), 1)
                    self.assertEqual(output[0]["leadScore"], 100)
                    self.assertTrue(output[0]["verified"])
                elif actor == "loopnet":
                    self.assertEqual(output[0]["capRatePercent"], 6.5)
                    self.assertTrue(output[0]["meetsCapRateScreen"])
                    self.assertEqual(output[0]["broker"]["phone"], rows[0]["brokerPhone"])
                    self.assertIsNone(output[1]["meetsCapRateScreen"])
                else:
                    self.assertEqual(output[0]["cashFlowMultiple"], 3.54)
                    self.assertTrue(output[0]["meetsMultipleScreen"])
                    self.assertIsNone(output[1]["cashFlowMultiple"])

    def test_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for phrase in (
            "ThomasNet Scraper API", "ThomasNet Supplier Scraper Python",
            "ThomasNet n8n Workflow", "LoopNet Scraper Python / n8n",
            "LoopNet Commercial Real Estate API", "Scrape LoopNet Listings",
            "BizBuySell Scraper API", "BizBuySell Business for Sale Scraper",
            "M&A Deal Flow Automation n8n",
        ):
            self.assertIn(phrase, readme)
        for actor, (stem, _) in ACTORS.items():
            self.assertIn(f"https://apify.com/kullet_nunu/{actor}-scraper", readme)
            self.assertIn(f"](n8n-workflows/{stem}.json)", readme)


if __name__ == "__main__":
    unittest.main()
