import { writeFile } from 'node:fs/promises';
import { parseArgs } from 'node:util';

const common = {
  'dry-run': { type: 'boolean' },
  output: { type: 'string', default: 'json' },
  'out-file': { type: 'string' },
  'max-items': { type: 'string', default: '10' },
  help: { type: 'boolean', short: 'h' },
};

const actors = {
  thomasnet: {
    query: { key: 'searchQuery', default: 'cnc machining' },
    location: { key: 'location', default: 'Texas' },
    'location-mode': { key: 'locationMode', default: 'located', choices: ['located', 'served'] },
    'company-name': { key: 'companyName' },
    'supplier-urls': { key: 'supplierUrls', list: true },
  },
  loopnet: {
    location: { key: 'location', default: 'Texas' },
    'property-type': { key: 'propertyType', default: 'retail', choices: [
      'all', 'retail', 'office', 'industrial', 'multifamily', 'land', 'hospitality',
      'healthcare', 'specialty',
    ] },
    'listing-type': { key: 'listingType', default: 'for-sale', choices: ['for-sale', 'for-lease'] },
    keyword: { key: 'keyword' },
    'listing-urls': { key: 'listingUrls', list: true },
    'no-details': { key: 'includeDetails', boolean: true, invert: true },
  },
  bizbuysell: {
    locations: { key: 'searchUrlsOrLocations', list: true, default: ['california', 'texas'] },
    keyword: { key: 'keyword', default: 'restaurant' },
    details: { key: 'fetchListingDetails', boolean: true },
  },
};

function expandListOptions(args, specs) {
  const expanded = [];
  for (let index = 0; index < args.length; index++) {
    const arg = args[index];
    const name = arg.startsWith('--') ? arg.slice(2) : '';
    if (!Object.hasOwn(specs, name) || !specs[name].list) {
      expanded.push(arg);
      continue;
    }
    if (index + 1 === args.length || args[index + 1].startsWith('-')) {
      throw new Error(`${arg} requires at least one value`);
    }
    while (index + 1 < args.length && !args[index + 1].startsWith('-')) {
      expanded.push(`${arg}=${args[++index]}`);
    }
  }
  return expanded;
}

function toCsv(rows) {
  if (!rows.length) return '';
  const fields = [...new Set(rows.flatMap(Object.keys))];
  const escape = (value) => {
    const text = value == null ? '' : typeof value === 'object' ? JSON.stringify(value) : String(value);
    return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  return [fields, ...rows.map((row) => fields.map((field) =>
    Object.hasOwn(row, field) ? row[field] : null))]
    .map((row) => row.map(escape).join(',')).join('\r\n') + '\r\n';
}

function help(actor) {
  console.log('Usage: node nodejs/b2b_leads_cli.mjs <thomasnet|loopnet|bizbuysell> [options]');
  console.log('Options: --max-items <1..1000> --dry-run --output <json|csv> --out-file <path>');
  if (actor) {
    console.log('Actor options:', Object.entries(actors[actor]).map(([name, spec]) =>
      `--${name}${spec.boolean ? '' : spec.list ? ' <value>...' : ' <value>'}`).join(' '));
  }
}

async function main(args) {
  if (!args.length || ['--help', '-h'].includes(args[0])) {
    help();
    return;
  }
  const actorIndex = args.findIndex((arg) => Object.hasOwn(actors, arg));
  if (actorIndex === -1) throw new Error('Choose thomasnet, loopnet, or bizbuysell.');
  const actor = args[actorIndex];
  const specs = actors[actor];
  const options = { ...common };
  for (const [name, spec] of Object.entries(specs)) {
    options[name] = { type: spec.boolean ? 'boolean' : 'string', multiple: !!spec.list };
  }
  const flags = [...args.slice(0, actorIndex), ...args.slice(actorIndex + 1)];
  const { values } = parseArgs({ args: expandListOptions(flags, specs), options });
  if (values.help) {
    help(actor);
    return;
  }
  const maxItems = Number(values['max-items']);
  if (!/^\d+$/.test(values['max-items']) || maxItems < 1 || maxItems > 1000) {
    throw new Error('--max-items must be an integer between 1 and 1000.');
  }
  if (!['json', 'csv'].includes(values.output)) throw new Error('--output must be json or csv.');
  const payload = { maxItems };
  for (const [name, spec] of Object.entries(specs)) {
    const value = spec.boolean ? !!values[name] !== !!spec.invert : values[name] ?? spec.default;
    if (value === undefined) continue;
    if (spec.choices && !spec.choices.includes(value)) {
      throw new Error(`--${name} must be one of: ${spec.choices.join(', ')}`);
    }
    payload[spec.key] = value;
  }

  const url = `https://api.apify.com/v2/acts/kullet_nunu~${actor}-scraper/run-sync-get-dataset-items`;
  const body = JSON.stringify(payload);
  if (values['dry-run']) {
    const quoted = "'" + body.replaceAll("'", "'\"'\"'") + "'";
    console.log(`Endpoint: ${url}\nPayload: ${body}`);
    console.log(`curl --request POST ${url} -H "Authorization: Bearer \${APIFY_API_TOKEN}" -H 'Content-Type: application/json' --data-raw ${quoted}`);
    return;
  }

  const token = process.env.APIFY_API_TOKEN;
  if (!token) throw new Error('Set APIFY_API_TOKEN before running an actor.');
  const response = await fetch(url, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body,
    signal: AbortSignal.timeout(310_000),
  });
  if (!response.ok) throw new Error(`Apify returned HTTP ${response.status}`);
  const rows = await response.json();
  if (!Array.isArray(rows) || rows.some((row) => !row || typeof row !== 'object' || Array.isArray(row))) {
    throw new Error('Expected an Apify dataset array of objects.');
  }
  const output = values.output === 'csv' ? toCsv(rows) : JSON.stringify(rows, null, 2) + '\n';
  if (values['out-file']) await writeFile(values['out-file'], output, 'utf8');
  else process.stdout.write(output);
}

main(process.argv.slice(2)).catch((error) => {
  console.error(`Error: ${error.message}`);
  process.exitCode = 1;
});
