const { AppError } = require('../utils/apiResponse');

const ALLOWED_SORT_FIELDS = new Set([
  'id',
  'price',
  'cc',
  'displacement',
  'year',
  'mileage',
  'topspeed',
  'weight',
  'power',
  'model',
  'name',
  'brand',
]);

function parseOptionalNumber(raw, fieldName, { integer = false, min = 0 } = {}) {
  if (raw === undefined || raw === null || raw === '') {
    return undefined;
  }
  const num = Number(raw);
  if (!Number.isFinite(num) || (integer && !Number.isInteger(num)) || num < min) {
    throw new AppError(400, `Invalid query parameter '${fieldName}': expected a valid ${integer ? 'integer' : 'number'} >= ${min}.`);
  }
  return num;
}

/**
 * Validates and normalizes list/filter/sort/pagination query parameters.
 */
function validateBikeQuery(req, _res, next) {
  try {
    const q = req.query;

    const minPrice = parseOptionalNumber(q.minPrice, 'minPrice', { min: 0 });
    const maxPrice = parseOptionalNumber(q.maxPrice, 'maxPrice', { min: 0 });
    if (minPrice !== undefined && maxPrice !== undefined && minPrice > maxPrice) {
      throw new AppError(400, "'minPrice' cannot be greater than 'maxPrice'.");
    }

    const rawMinCC = q.minCC !== undefined ? q.minCC : q.mincc;
    const rawMaxCC = q.maxCC !== undefined ? q.maxCC : q.maxcc;
    const minCC = parseOptionalNumber(rawMinCC, 'minCC', { min: 0 });
    const maxCC = parseOptionalNumber(rawMaxCC, 'maxCC', { min: 0 });
    if (minCC !== undefined && maxCC !== undefined && minCC > maxCC) {
      throw new AppError(400, "'minCC' cannot be greater than 'maxCC'.");
    }

    const year = parseOptionalNumber(q.year, 'year', { integer: true, min: 1950 });
    const minYear = parseOptionalNumber(q.minYear, 'minYear', { integer: true, min: 1950 });
    const maxYear = parseOptionalNumber(q.maxYear, 'maxYear', { integer: true, min: 1950 });
    if (minYear !== undefined && maxYear !== undefined && minYear > maxYear) {
      throw new AppError(400, "'minYear' cannot be greater than 'maxYear'.");
    }

    const page = parseOptionalNumber(q.page, 'page', { integer: true, min: 1 }) || 1;
    const limit = parseOptionalNumber(q.limit, 'limit', { integer: true, min: 1 }) || 20;
    if (limit > 100) {
      throw new AppError(400, "Query parameter 'limit' cannot exceed 100.");
    }

    const sort = q.sort ? String(q.sort).trim().toLowerCase() : 'id';
    if (!ALLOWED_SORT_FIELDS.has(sort)) {
      throw new AppError(
        400,
        `Invalid 'sort' field '${q.sort}'. Allowed values: ${Array.from(ALLOWED_SORT_FIELDS).join(', ')}.`
      );
    }

    const order = q.order ? String(q.order).trim().toLowerCase() : 'asc';
    if (order !== 'asc' && order !== 'desc') {
      throw new AppError(400, "Query parameter 'order' must be either 'asc' or 'desc'.");
    }

    req.validatedQuery = {
      q: q.q ? String(q.q).trim() : undefined,
      brand: q.brand ? String(q.brand).trim() : undefined,
      category: q.category ? String(q.category).trim() : undefined,
      abs: q.abs ? String(q.abs).trim() : undefined,
      cooling: q.cooling ? String(q.cooling).trim() : undefined,
      minPrice,
      maxPrice,
      minCC,
      maxCC,
      year,
      minYear,
      maxYear,
      sort,
      order,
      page,
      limit,
    };

    return next();
  } catch (err) {
    return next(err);
  }
}

/**
 * Validates that :id route parameter is a positive integer.
 */
function validateBikeId(req, _res, next) {
  const id = Number(req.params.id);
  if (!Number.isInteger(id) || id <= 0) {
    return next(new AppError(400, `Invalid motorcycle ID '${req.params.id}'. Expected a positive integer.`));
  }
  req.bikeId = id;
  return next();
}

/**
 * Validates ?ids=1,2 query parameter for motorcycle comparison.
 */
function validateCompareIds(req, _res, next) {
  const raw = req.query.ids;
  if (!raw || typeof raw !== 'string') {
    return next(new AppError(400, "Query parameter 'ids' is required (e.g., ?ids=1,2)."));
  }

  const parts = raw
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);

  if (parts.length < 2) {
    return next(new AppError(400, 'Please provide at least 2 comma-separated motorcycle IDs to compare.'));
  }
  if (parts.length > 5) {
    return next(new AppError(400, 'You can compare at most 5 motorcycles at once.'));
  }

  const ids = [];
  const seen = new Set();
  for (const part of parts) {
    const num = Number(part);
    if (!Number.isInteger(num) || num <= 0) {
      return next(new AppError(400, `Invalid motorcycle ID '${part}' in 'ids'. Expected positive integers.`));
    }
    if (!seen.has(num)) {
      seen.add(num);
      ids.push(num);
    }
  }

  if (ids.length < 2) {
    return next(new AppError(400, 'Please provide at least 2 distinct motorcycle IDs to compare.'));
  }

  req.compareIds = ids;
  return next();
}

/**
 * Validates that ?q= search query is present and non-empty on /api/bikes/search.
 */
function validateSearchRequired(req, _res, next) {
  const q = req.query.q;
  if (!q || !String(q).trim()) {
    return next(new AppError(400, "Query parameter 'q' is required for search (e.g., ?q=r15)."));
  }
  return next();
}

module.exports = {
  validateBikeQuery,
  validateBikeId,
  validateCompareIds,
  validateSearchRequired,
};
