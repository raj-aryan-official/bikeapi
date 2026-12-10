const fs = require('fs');
const path = require('path');
const { AppError } = require('../utils/apiResponse');

const DATA_FILE = path.resolve(__dirname, '../../data/motorcycles.json');
const LICENSES_FILE = path.resolve(__dirname, '../../data/image-licenses.json');

let bikesCache = [];
let licensesCache = [];
let bikesById = new Map();

function loadData() {
  if (fs.existsSync(DATA_FILE)) {
    const raw = fs.readFileSync(DATA_FILE, 'utf-8');
    bikesCache = JSON.parse(raw);
  } else {
    bikesCache = [];
  }

  bikesById = new Map();
  for (const bike of bikesCache) {
    bikesById.set(bike.id, bike);
  }

  if (fs.existsSync(LICENSES_FILE)) {
    licensesCache = JSON.parse(fs.readFileSync(LICENSES_FILE, 'utf-8'));
  } else {
    licensesCache = [];
  }
}

loadData();

function parseLeadingNumber(val) {
  if (val === null || val === undefined) return null;
  if (typeof val === 'number') return Number.isFinite(val) ? val : null;
  const match = String(val).match(/[-+]?\d*\.?\d+/);
  return match ? Number(match[0]) : null;
}

function getSortValue(bike, sortField) {
  switch (sortField) {
    case 'id':
      return bike.id;
    case 'price':
      return bike.exShowroomPriceInr;
    case 'cc':
    case 'displacement':
      return bike.displacementCc;
    case 'year':
      return bike.year;
    case 'mileage':
      return bike.mileageKmpl;
    case 'topspeed':
      return bike.topSpeedKmph;
    case 'weight':
      return bike.kerbWeightKg;
    case 'power':
      return parseLeadingNumber(bike.maxPower);
    case 'model':
    case 'name':
      return bike.model ? bike.model.toLowerCase() : null;
    case 'brand':
      return bike.brand ? bike.brand.toLowerCase() : null;
    default:
      return bike.id;
  }
}

function splitFilterValues(raw) {
  return String(raw)
    .split(',')
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
}

/**
 * Filters, searches, sorts, and paginates motorcycles.
 */
function queryBikes(filters = {}) {
  let results = bikesCache;

  if (filters.brand) {
    const allowedBrands = new Set(splitFilterValues(filters.brand));
    results = results.filter((b) => allowedBrands.has(b.brand.toLowerCase()));
  }

  if (filters.category) {
    const allowedCategories = new Set(splitFilterValues(filters.category));
    results = results.filter((b) => allowedCategories.has(b.category.toLowerCase()));
  }

  if (filters.abs) {
    const absQuery = filters.abs.toLowerCase();
    results = results.filter((b) => b.abs && b.abs.toLowerCase().includes(absQuery));
  }

  if (filters.cooling) {
    const coolQuery = filters.cooling.toLowerCase();
    results = results.filter((b) => b.coolingSystem && b.coolingSystem.toLowerCase().includes(coolQuery));
  }

  if (filters.minPrice !== undefined) {
    results = results.filter((b) => b.exShowroomPriceInr !== null && b.exShowroomPriceInr >= filters.minPrice);
  }
  if (filters.maxPrice !== undefined) {
    results = results.filter((b) => b.exShowroomPriceInr !== null && b.exShowroomPriceInr <= filters.maxPrice);
  }

  if (filters.minCC !== undefined) {
    results = results.filter((b) => b.displacementCc !== null && b.displacementCc >= filters.minCC);
  }
  if (filters.maxCC !== undefined) {
    results = results.filter((b) => b.displacementCc !== null && b.displacementCc <= filters.maxCC);
  }

  if (filters.year !== undefined) {
    results = results.filter((b) => b.year === filters.year);
  }
  if (filters.minYear !== undefined) {
    results = results.filter((b) => b.year !== null && b.year >= filters.minYear);
  }
  if (filters.maxYear !== undefined) {
    results = results.filter((b) => b.year !== null && b.year <= filters.maxYear);
  }

  if (filters.q) {
    const tokens = filters.q.toLowerCase().split(/\s+/).filter(Boolean);
    results = results.filter((b) => {
      const searchable = [
        b.brand,
        b.model,
        `${b.brand} ${b.model}`,
        b.category,
        b.year ? String(b.year) : '',
        b.engineType || '',
        b.description || '',
      ]
        .join(' ')
        .toLowerCase();
      return tokens.every((tok) => searchable.includes(tok));
    });
  }

  const sortField = filters.sort || 'id';
  const orderMult = filters.order === 'desc' ? -1 : 1;

  const sorted = [...results].sort((a, b) => {
    const va = getSortValue(a, sortField);
    const vb = getSortValue(b, sortField);

    // Always place null/unavailable values after populated values
    if (va === null && vb === null) return a.id - b.id;
    if (va === null) return 1;
    if (vb === null) return -1;

    if (typeof va === 'string' && typeof vb === 'string') {
      const cmp = va.localeCompare(vb);
      return cmp !== 0 ? cmp * orderMult : a.id - b.id;
    }

    if (va < vb) return -1 * orderMult;
    if (va > vb) return 1 * orderMult;
    return a.id - b.id;
  });

  const page = filters.page || 1;
  const limit = filters.limit || 20;
  const total = sorted.length;
  const totalPages = total === 0 ? 0 : Math.ceil(total / limit);
  const start = (page - 1) * limit;
  const items = sorted.slice(start, start + limit);

  return {
    items,
    meta: {
      total,
      page,
      limit,
      totalPages,
      hasNextPage: page < totalPages,
      hasPrevPage: page > 1 && totalPages > 0,
      sort: sortField,
      order: filters.order || 'asc',
    },
  };
}

function getBikeById(id) {
  const bike = bikesById.get(id);
  if (!bike) {
    throw new AppError(404, `Motorcycle with ID ${id} was not found.`);
  }
  return bike;
}

function getBrandsSummary() {
  const map = new Map();
  for (const bike of bikesCache) {
    if (!map.has(bike.brand)) {
      map.set(bike.brand, {
        brand: bike.brand,
        modelCount: 0,
        categories: new Set(),
        minPriceInr: null,
        maxPriceInr: null,
        minCC: null,
        maxCC: null,
      });
    }
    const entry = map.get(bike.brand);
    entry.modelCount += 1;
    entry.categories.add(bike.category);

    if (bike.exShowroomPriceInr !== null) {
      entry.minPriceInr =
        entry.minPriceInr === null ? bike.exShowroomPriceInr : Math.min(entry.minPriceInr, bike.exShowroomPriceInr);
      entry.maxPriceInr =
        entry.maxPriceInr === null ? bike.exShowroomPriceInr : Math.max(entry.maxPriceInr, bike.exShowroomPriceInr);
    }
    if (bike.displacementCc !== null) {
      entry.minCC = entry.minCC === null ? bike.displacementCc : Math.min(entry.minCC, bike.displacementCc);
      entry.maxCC = entry.maxCC === null ? bike.displacementCc : Math.max(entry.maxCC, bike.displacementCc);
    }
  }

  return Array.from(map.values())
    .map((e) => ({
      ...e,
      categories: Array.from(e.categories).sort(),
    }))
    .sort((a, b) => a.brand.localeCompare(b.brand));
}

function getCategoriesSummary() {
  const counts = new Map();
  for (const bike of bikesCache) {
    counts.set(bike.category, (counts.get(bike.category) || 0) + 1);
  }
  return Array.from(counts.entries())
    .map(([category, count]) => ({ category, count }))
    .sort((a, b) => b.count - a.count);
}

function pickBest(bikes, selector, mode = 'max') {
  const candidates = bikes
    .map((b) => ({ id: b.id, label: `${b.brand} ${b.model} (${b.year})`, value: selector(b) }))
    .filter((c) => c.value !== null && c.value !== undefined);

  if (!candidates.length) return null;
  candidates.sort((a, b) => (mode === 'min' ? a.value - b.value : b.value - a.value));
  return candidates[0];
}

function compareBikes(ids) {
  const bikes = [];
  const missingIds = [];

  for (const id of ids) {
    const bike = bikesById.get(id);
    if (bike) {
      bikes.push(bike);
    } else {
      missingIds.push(id);
    }
  }

  if (missingIds.length > 0) {
    throw new AppError(404, `Motorcycle(s) not found for ID(s): ${missingIds.join(', ')}.`);
  }

  const comparison = {
    lowestPriceInr: pickBest(bikes, (b) => b.exShowroomPriceInr, 'min'),
    highestDisplacementCc: pickBest(bikes, (b) => b.displacementCc, 'max'),
    highestPowerBhpOrPs: pickBest(bikes, (b) => parseLeadingNumber(b.maxPower), 'max'),
    highestTorqueNm: pickBest(bikes, (b) => parseLeadingNumber(b.maxTorque), 'max'),
    highestMileageKmpl: pickBest(bikes, (b) => b.mileageKmpl, 'max'),
    highestTopSpeedKmph: pickBest(bikes, (b) => b.topSpeedKmph, 'max'),
    lightestKerbWeightKg: pickBest(bikes, (b) => b.kerbWeightKg, 'min'),
  };

  return {
    count: bikes.length,
    bikes,
    highlights: comparison,
  };
}

function getImageLicenses() {
  return licensesCache;
}

function getStats() {
  const withVerifiedImages = bikesCache.filter(
    (b) => b.mainImage && b.mainImage !== '/images/fallback-bike.svg'
  ).length;
  return {
    totalMotorcycles: bikesCache.length,
    totalBrands: new Set(bikesCache.map((b) => b.brand)).size,
    totalCategories: new Set(bikesCache.map((b) => b.category)).size,
    bikesWithVerifiedImages: withVerifiedImages,
    bikesUsingFallbackImage: bikesCache.length - withVerifiedImages,
    totalLicensedLocalImages: licensesCache.length,
  };
}

module.exports = {
  loadData,
  queryBikes,
  getBikeById,
  getBrandsSummary,
  getCategoriesSummary,
  compareBikes,
  getImageLicenses,
  getStats,
};
