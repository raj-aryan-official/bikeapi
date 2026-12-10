const express = require('express');
const path = require('path');
const cors = require('cors');
const helmet = require('helmet');
const compression = require('compression');
const swaggerUi = require('swagger-ui-express');

const swaggerDocument = require('./config/swagger');
const bikeRoutes = require('./routes/bikeRoutes');
const metaRoutes = require('./routes/metaRoutes');
const { notFoundHandler, errorHandler } = require('./middleware/errorHandler');

const app = express();

const IMAGES_DIR = path.resolve(__dirname, '../public/images');
const FALLBACK_IMAGE = path.join(IMAGES_DIR, 'fallback-bike.svg');

// Security headers configured to allow cross-origin frontend image loading
app.use(
  helmet({
    crossOriginResourcePolicy: { policy: 'cross-origin' },
    contentSecurityPolicy: false,
  })
);

// CORS configuration for React, Next.js, Flutter, and other frontends
const corsOrigin = process.env.CORS_ORIGIN
  ? process.env.CORS_ORIGIN.split(',').map((o) => o.trim())
  : '*';

app.use(
  cors({
    origin: corsOrigin,
    methods: ['GET', 'HEAD', 'OPTIONS'],
    allowedHeaders: ['Content-Type', 'Accept'],
  })
);

app.use(compression());
app.use(express.json({ limit: '1mb' }));

// Root discovery endpoint
app.get('/', (_req, res) => {
  res.json({
    success: true,
    name: 'India Motorcycle & Scooter REST API',
    version: '1.0.0',
    documentation: '/api-docs',
    openApiSpec: '/api-docs.json',
    endpoints: {
      bikes: '/api/bikes',
      bikeById: '/api/bikes/:id',
      brands: '/api/brands',
      categories: '/api/categories',
      byBrand: '/api/bikes/brand/:brand',
      byCategory: '/api/bikes/category/:category',
      search: '/api/bikes/search?q=r15',
      compare: '/api/bikes/compare?ids=1,2',
      imageLicenses: '/api/images/licenses',
      health: '/api/health',
    },
  });
});

// Serve locally stored motorcycle images and fallback image
app.use('/images', express.static(IMAGES_DIR, { maxAge: '7d' }));
app.get('/images/*', (_req, res) => {
  res.set('X-Image-Fallback', 'true');
  return res.sendFile(FALLBACK_IMAGE);
});

// Swagger API Documentation
app.get('/api-docs.json', (_req, res) => res.json(swaggerDocument));
app.use('/api-docs', swaggerUi.serve, swaggerUi.setup(swaggerDocument, { explorer: true }));

// API Routes
app.use('/api/bikes', bikeRoutes);
app.use('/api', metaRoutes);

// 404 and Error Handling
app.use(notFoundHandler);
app.use(errorHandler);

module.exports = app;
