const express = require('express');
const bikeController = require('../controllers/bikeController');
const {
  validateBikeQuery,
  validateBikeId,
  validateCompareIds,
  validateSearchRequired,
} = require('../middleware/validate');

const router = express.Router();

// Specific static/named routes must come before /:id
router.get('/compare', validateCompareIds, bikeController.compareBikes);
router.get('/search', validateSearchRequired, validateBikeQuery, bikeController.searchBikes);
router.get('/brand/:brand', validateBikeQuery, bikeController.getBikesByBrand);
router.get('/category/:category', validateBikeQuery, bikeController.getBikesByCategory);

router.get('/', validateBikeQuery, bikeController.getAllBikes);
router.get('/:id', validateBikeId, bikeController.getBikeById);

module.exports = router;
