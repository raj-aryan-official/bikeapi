const express = require('express');
const bikeController = require('../controllers/bikeController');

const router = express.Router();

router.get('/brands', bikeController.getAllBrands);
router.get('/categories', bikeController.getAllCategories);
router.get('/images/licenses', bikeController.getImageLicenses);
router.get('/health', bikeController.getHealth);

module.exports = router;
