#!/usr/bin/env node
/**
 * Data Import Script for India Motorcycle & Scooter REST API
 *
 * Usage:
 *   node scripts/import-bikes.js --file path/to/new-bikes.json
 *   node scripts/import-bikes.js --file path/to/new-bikes.csv --dry-run
 *
 * Strictly preserves null for unavailable fields and never invents specs or prices.
 */

const fs = require('fs');
const path = require('path');

const DATA_PATH = path.resolve(__dirname, '../data/motorcycles.json');
const IMAGES_PUBLIC_DIR = path.resolve(__dirname, '../public');
const FALLBACK_IMAGE = '/images/fallback-bike.svg';

function parseArgs(argv) {
  const args = { file: null, dryRun: false };
  for (let i = 2; i < argv.length; i += 1) {
    if ((argv[i] === '--file' || argv[i] === '-f') && argv[i + 1]) {
      args.file = path.resolve(process.cwd(), argv[i + 1]);
      i += 1;
    } else if (argv[i] === '--dry-run') {
      args.dryRun = true;
    }
  }
  return args;
}

function slugify(text) {
  return String(text)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

function toNullableNumber(val) {
  if (val === null || val === undefined || val === '') return null;
  const num = Number(String(val).replace(/,/g, '').trim());
  return Number.isFinite(num) ? num : null;
}

function toNullableInt(val) {
  const num = toNullableNumber(val);
  return num !== null ? Math.round(num) : null;
}

function toNullableString(val) {
  if (val === null || val === undefined) return null;
  const s = String(val).trim();
  if (!s || ['na', 'n/a', 'null', 'none', '-'].includes(s.toLowerCase())) return null;
  return s;
}

function parseCsvLine(line) {
  const result = [];
  let current = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        current += '"';
        i += 1;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === ',' && !inQuotes) {
      result.push(current);
      current = '';
    } else {
      current += ch;
    }
  }
  result.push(current);
  return result;
}

function loadInputRecords(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const content = fs.readFileSync(filePath, 'utf-8');

  if (ext === '.json') {
    const parsed = JSON.parse(content);
    if (!Array.isArray(parsed)) {
      throw new Error('JSON input file must contain an array of motorcycle objects.');
    }
    return parsed;
  }

  if (ext === '.csv') {
    const lines = content
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    if (lines.length < 2) {
      throw new Error('CSV input file must contain a header row and at least one data row.');
    }
    const headers = parseCsvLine(lines[0]).map((h) => h.trim());
    return lines.slice(1).map((line) => {
      const cols = parseCsvLine(line);
      const row = {};
      headers.forEach((h, idx) => {
        row[h] = cols[idx] !== undefined ? cols[idx] : null;
      });
      return row;
    });
  }

  throw new Error(`Unsupported file extension '${ext}'. Use .json or .csv.`);
}

function resolveLocalImage(imgPath) {
  const cleaned = toNullableString(imgPath);
  if (!cleaned || cleaned.startsWith('http://') || cleaned.startsWith('https://')) {
    return FALLBACK_IMAGE;
  }
  const normalized = cleaned.startsWith('/') ? cleaned : `/${cleaned}`;
  const diskPath = path.join(IMAGES_PUBLIC_DIR, normalized);
  return fs.existsSync(diskPath) ? normalized : FALLBACK_IMAGE;
}

function normalizeRecord(raw, nextId) {
  const brand = toNullableString(raw.brand);
  const model = toNullableString(raw.model);
  const category = toNullableString(raw.category);
  const year = toNullableInt(raw.year);

  if (!brand || !model || !category) {
    throw new Error(`Record missing required field(s) brand/model/category: ${JSON.stringify(raw)}`);
  }

  const mainImage = resolveLocalImage(raw.mainImage);
  const galleryImages = Array.isArray(raw.galleryImages)
    ? raw.galleryImages
        .map((img) => resolveLocalImage(img))
        .filter((img) => img !== FALLBACK_IMAGE)
    : [];

  let availableColors = null;
  if (Array.isArray(raw.availableColors) && raw.availableColors.length > 0) {
    availableColors = raw.availableColors.map((c) => String(c).trim()).filter(Boolean);
  } else if (typeof raw.availableColors === 'string' && raw.availableColors.trim()) {
    availableColors = raw.availableColors.split('|').map((c) => c.trim()).filter(Boolean);
  }

  return {
    id: nextId,
    slug: toNullableString(raw.slug) || slugify(`${brand}-${model}-${year || 'na'}`),
    brand,
    model,
    year,
    category,
    exShowroomPriceInr: toNullableInt(raw.exShowroomPriceInr),
    displacementCc: toNullableNumber(raw.displacementCc),
    engineType: toNullableString(raw.engineType),
    maxPower: toNullableString(raw.maxPower),
    maxTorque: toNullableString(raw.maxTorque),
    mileageKmpl: toNullableNumber(raw.mileageKmpl),
    topSpeedKmph: toNullableNumber(raw.topSpeedKmph),
    transmission: toNullableString(raw.transmission),
    fuelTankCapacityLiters: toNullableNumber(raw.fuelTankCapacityLiters),
    kerbWeightKg: toNullableNumber(raw.kerbWeightKg),
    seatHeightMm: toNullableNumber(raw.seatHeightMm),
    coolingSystem: toNullableString(raw.coolingSystem),
    brakingSystem: toNullableString(raw.brakingSystem),
    abs: toNullableString(raw.abs),
    availableColors,
    description: toNullableString(raw.description),
    mainImage,
    galleryImages,
    imageAttribution: raw.imageAttribution || null,
    dataSource: toNullableString(raw.dataSource) || 'Manual Import',
  };
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.file) {
    console.error('Usage: node scripts/import-bikes.js --file <path/to/bikes.json|csv> [--dry-run]');
    process.exit(1);
  }
  if (!fs.existsSync(args.file)) {
    console.error(`Input file not found: ${args.file}`);
    process.exit(1);
  }

  const existing = fs.existsSync(DATA_PATH) ? JSON.parse(fs.readFileSync(DATA_PATH, 'utf-8')) : [];
  const seenKeys = new Set(
    existing.map((b) => `${b.brand.toLowerCase()}|${b.model.toLowerCase()}|${b.year || ''}|${b.exShowroomPriceInr || ''}`)
  );
  let nextId = existing.reduce((max, b) => Math.max(max, b.id || 0), 0) + 1;

  const incoming = loadInputRecords(args.file);
  const added = [];
  let skippedDuplicates = 0;

  for (const raw of incoming) {
    const normalized = normalizeRecord(raw, nextId);
    const dedupKey = `${normalized.brand.toLowerCase()}|${normalized.model.toLowerCase()}|${normalized.year || ''}|${normalized.exShowroomPriceInr || ''}`;
    if (seenKeys.has(dedupKey)) {
      skippedDuplicates += 1;
      continue;
    }
    seenKeys.add(dedupKey);
    added.push(normalized);
    nextId += 1;
  }

  if (args.dryRun) {
    console.log(`[Dry Run] Would add ${added.length} motorcycle(s), skipped ${skippedDuplicates} duplicate(s).`);
    return;
  }

  const merged = [...existing, ...added];
  fs.writeFileSync(DATA_PATH, `${JSON.stringify(merged, null, 2)}\n`, 'utf-8');
  console.log(`Imported ${added.length} motorcycle(s). Skipped ${skippedDuplicates} duplicate(s). Total records: ${merged.length}`);
}

main();
