const bikeService = require('../services/bikeService');
const { sendSuccess } = require('../utils/apiResponse');

function getAllBikes(req, res) {
  const { items, meta } = bikeService.queryBikes(req.validatedQuery);
  return sendSuccess(res, items, meta);
}

function getBikeById(req, res) {
  const bike = bikeService.getBikeById(req.bikeId);
  return sendSuccess(res, bike);
}

function getBikesByBrand(req, res) {
  const filters = {
    ...req.validatedQuery,
    brand: decodeURIComponent(req.params.brand).trim(),
  };
  const { items, meta } = bikeService.queryBikes(filters);
  return sendSuccess(res, items, { ...meta, brand: filters.brand });
}

function getBikesByCategory(req, res) {
  const filters = {
    ...req.validatedQuery,
    category: decodeURIComponent(req.params.category).trim(),
  };
  const { items, meta } = bikeService.queryBikes(filters);
  return sendSuccess(res, items, { ...meta, category: filters.category });
}

function searchBikes(req, res) {
  const { items, meta } = bikeService.queryBikes(req.validatedQuery);
  return sendSuccess(res, items, { ...meta, query: req.validatedQuery.q });
}

function compareBikes(req, res) {
  const result = bikeService.compareBikes(req.compareIds);
  return sendSuccess(res, result);
}

function getAllBrands(_req, res) {
  const brands = bikeService.getBrandsSummary();
  return sendSuccess(res, brands, { total: brands.length });
}

function getAllCategories(_req, res) {
  const categories = bikeService.getCategoriesSummary();
  return sendSuccess(res, categories, { total: categories.length });
}

function getImageLicenses(_req, res) {
  const licenses = bikeService.getImageLicenses();
  return sendSuccess(res, licenses, { total: licenses.length });
}

function getHealth(_req, res) {
  const stats = bikeService.getStats();
  return sendSuccess(res, {
    status: 'ok',
    uptimeSeconds: Math.round(process.uptime()),
    timestamp: new Date().toISOString(),
    database: stats,
  });
}

module.exports = {
  getAllBikes,
  getBikeById,
  getBikesByBrand,
  getBikesByCategory,
  searchBikes,
  compareBikes,
  getAllBrands,
  getAllCategories,
  getImageLicenses,
  getHealth,
};
