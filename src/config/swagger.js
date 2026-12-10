const swaggerDocument = {
  openapi: '3.0.3',
  info: {
    title: 'India Motorcycle & Scooter REST API',
    version: '1.0.0',
    description:
      'Free, self-hosted REST API serving verified specifications, ex-showroom prices in INR, and locally hosted CC-licensed images for 1,000+ motorcycles and scooters sold in India.',
    license: {
      name: 'MIT',
    },
  },
  servers: [
    {
      url: '/',
      description: 'Current Server',
    },
  ],
  tags: [
    { name: 'Bikes', description: 'Browse, filter, search, sort, and compare motorcycles & scooters' },
    { name: 'Metadata', description: 'Brands, categories, image licenses, and service health' },
  ],
  components: {
    schemas: {
      ImageAttribution: {
        type: 'object',
        nullable: true,
        properties: {
          source: { type: 'string', example: 'Wikimedia Commons' },
          license: { type: 'string', example: 'CC BY-SA 4.0' },
          artist: { type: 'string', example: 'Photographer Name' },
          commonsUrl: { type: 'string', example: 'https://commons.wikimedia.org/wiki/File:...' },
        },
      },
      Motorcycle: {
        type: 'object',
        properties: {
          id: { type: 'integer', example: 1 },
          slug: { type: 'string', example: 'royal-enfield-hunter-350-2025' },
          brand: { type: 'string', example: 'Royal Enfield' },
          model: { type: 'string', example: 'Hunter 350' },
          year: { type: 'integer', example: 2025 },
          category: { type: 'string', example: 'Naked' },
          exShowroomPriceInr: { type: 'integer', nullable: true, example: 149900 },
          displacementCc: { type: 'number', nullable: true, example: 349 },
          engineType: { type: 'string', nullable: true, example: 'Single-cylinder, 4-stroke, air-oil cooled' },
          maxPower: { type: 'string', nullable: true, example: '20.2 bhp @ 6100 rpm' },
          maxTorque: { type: 'string', nullable: true, example: '27 Nm @ 4000 rpm' },
          mileageKmpl: { type: 'number', nullable: true, example: 36 },
          topSpeedKmph: { type: 'number', nullable: true, example: 114 },
          transmission: { type: 'string', nullable: true, example: '5-speed manual' },
          fuelTankCapacityLiters: { type: 'number', nullable: true, example: 13 },
          kerbWeightKg: { type: 'number', nullable: true, example: 181 },
          seatHeightMm: { type: 'number', nullable: true, example: 790 },
          coolingSystem: { type: 'string', nullable: true, example: 'Air-Oil Cooled' },
          brakingSystem: { type: 'string', nullable: true, example: 'Front Disc / Rear Drum - Single Channel ABS' },
          abs: { type: 'string', nullable: true, example: 'Single Channel ABS' },
          availableColors: {
            type: 'array',
            nullable: true,
            items: { type: 'string' },
            example: null,
          },
          description: { type: 'string', nullable: true },
          mainImage: { type: 'string', example: '/images/bikes/royal-enfield-hunter-350/main.jpg' },
          galleryImages: {
            type: 'array',
            items: { type: 'string' },
          },
          imageAttribution: { $ref: '#/components/schemas/ImageAttribution' },
          dataSource: { type: 'string' },
        },
      },
      PaginationMeta: {
        type: 'object',
        properties: {
          total: { type: 'integer', example: 1006 },
          page: { type: 'integer', example: 1 },
          limit: { type: 'integer', example: 20 },
          totalPages: { type: 'integer', example: 51 },
          hasNextPage: { type: 'boolean', example: true },
          hasPrevPage: { type: 'boolean', example: false },
          sort: { type: 'string', example: 'id' },
          order: { type: 'string', example: 'asc' },
        },
      },
      ErrorResponse: {
        type: 'object',
        properties: {
          success: { type: 'boolean', example: false },
          error: {
            type: 'object',
            properties: {
              statusCode: { type: 'integer', example: 400 },
              message: { type: 'string', example: 'Invalid query parameter.' },
            },
          },
        },
      },
    },
    parameters: {
      minPrice: { name: 'minPrice', in: 'query', schema: { type: 'number' }, description: 'Minimum ex-showroom price (INR)' },
      maxPrice: { name: 'maxPrice', in: 'query', schema: { type: 'number' }, description: 'Maximum ex-showroom price (INR)' },
      minCC: { name: 'minCC', in: 'query', schema: { type: 'number' }, description: 'Minimum displacement (CC)' },
      maxCC: { name: 'maxCC', in: 'query', schema: { type: 'number' }, description: 'Maximum displacement (CC)' },
      year: { name: 'year', in: 'query', schema: { type: 'integer' }, description: 'Exact manufacturing year' },
      minYear: { name: 'minYear', in: 'query', schema: { type: 'integer' }, description: 'Minimum manufacturing year' },
      maxYear: { name: 'maxYear', in: 'query', schema: { type: 'integer' }, description: 'Maximum manufacturing year' },
      sort: {
        name: 'sort',
        in: 'query',
        schema: {
          type: 'string',
          enum: ['id', 'price', 'cc', 'displacement', 'year', 'mileage', 'topSpeed', 'weight', 'power', 'model', 'brand'],
          default: 'id',
        },
      },
      order: {
        name: 'order',
        in: 'query',
        schema: { type: 'string', enum: ['asc', 'desc'], default: 'asc' },
      },
      page: { name: 'page', in: 'query', schema: { type: 'integer', minimum: 1, default: 1 } },
      limit: { name: 'limit', in: 'query', schema: { type: 'integer', minimum: 1, maximum: 100, default: 20 } },
    },
  },
  paths: {
    '/api/bikes': {
      get: {
        tags: ['Bikes'],
        summary: 'Get all bikes with combined filters, search, sorting, and pagination',
        parameters: [
          { name: 'q', in: 'query', schema: { type: 'string' }, description: 'Search keyword (brand, model, category, year)' },
          { name: 'brand', in: 'query', schema: { type: 'string' }, description: 'Filter by brand (supports comma-separated)' },
          { name: 'category', in: 'query', schema: { type: 'string' }, description: 'Filter by category (supports comma-separated)' },
          { name: 'abs', in: 'query', schema: { type: 'string' }, description: 'Filter by ABS type (e.g. dual, single, switchable)' },
          { name: 'cooling', in: 'query', schema: { type: 'string' }, description: 'Filter by cooling system (e.g. liquid, air)' },
          { $ref: '#/components/parameters/minPrice' },
          { $ref: '#/components/parameters/maxPrice' },
          { $ref: '#/components/parameters/minCC' },
          { $ref: '#/components/parameters/maxCC' },
          { $ref: '#/components/parameters/year' },
          { $ref: '#/components/parameters/minYear' },
          { $ref: '#/components/parameters/maxYear' },
          { $ref: '#/components/parameters/sort' },
          { $ref: '#/components/parameters/order' },
          { $ref: '#/components/parameters/page' },
          { $ref: '#/components/parameters/limit' },
        ],
        responses: {
          200: {
            description: 'Paginated list of motorcycles',
            content: {
              'application/json': {
                schema: {
                  type: 'object',
                  properties: {
                    success: { type: 'boolean', example: true },
                    data: { type: 'array', items: { $ref: '#/components/schemas/Motorcycle' } },
                    meta: { $ref: '#/components/schemas/PaginationMeta' },
                  },
                },
              },
            },
          },
          400: { description: 'Invalid query parameters', content: { 'application/json': { schema: { $ref: '#/components/schemas/ErrorResponse' } } } },
        },
      },
    },
    '/api/bikes/search': {
      get: {
        tags: ['Bikes'],
        summary: 'Search motorcycles by keyword',
        parameters: [
          { name: 'q', in: 'query', required: true, schema: { type: 'string' }, example: 'r15' },
          { $ref: '#/components/parameters/minPrice' },
          { $ref: '#/components/parameters/maxPrice' },
          { $ref: '#/components/parameters/minCC' },
          { $ref: '#/components/parameters/maxCC' },
          { $ref: '#/components/parameters/sort' },
          { $ref: '#/components/parameters/order' },
          { $ref: '#/components/parameters/page' },
          { $ref: '#/components/parameters/limit' },
        ],
        responses: {
          200: { description: 'Matching motorcycles' },
          400: { description: 'Missing or invalid search query' },
        },
      },
    },
    '/api/bikes/compare': {
      get: {
        tags: ['Bikes'],
        summary: 'Compare 2 to 5 motorcycles side-by-side',
        parameters: [
          {
            name: 'ids',
            in: 'query',
            required: true,
            schema: { type: 'string' },
            example: '1,2',
            description: 'Comma-separated motorcycle IDs (2 to 5)',
          },
        ],
        responses: {
          200: { description: 'Side-by-side motorcycle comparison and highlights' },
          400: { description: 'Invalid or insufficient IDs' },
          404: { description: 'One or more motorcycle IDs not found' },
        },
      },
    },
    '/api/bikes/brand/{brand}': {
      get: {
        tags: ['Bikes'],
        summary: 'Get motorcycles filtered by brand',
        parameters: [
          { name: 'brand', in: 'path', required: true, schema: { type: 'string' }, example: 'Royal Enfield' },
          { $ref: '#/components/parameters/minPrice' },
          { $ref: '#/components/parameters/maxPrice' },
          { $ref: '#/components/parameters/minCC' },
          { $ref: '#/components/parameters/maxCC' },
          { $ref: '#/components/parameters/sort' },
          { $ref: '#/components/parameters/order' },
          { $ref: '#/components/parameters/page' },
          { $ref: '#/components/parameters/limit' },
        ],
        responses: {
          200: { description: 'Brand motorcycles list' },
        },
      },
    },
    '/api/bikes/category/{category}': {
      get: {
        tags: ['Bikes'],
        summary: 'Get motorcycles filtered by category',
        parameters: [
          { name: 'category', in: 'path', required: true, schema: { type: 'string' }, example: 'Sports' },
          { $ref: '#/components/parameters/minPrice' },
          { $ref: '#/components/parameters/maxPrice' },
          { $ref: '#/components/parameters/minCC' },
          { $ref: '#/components/parameters/maxCC' },
          { $ref: '#/components/parameters/sort' },
          { $ref: '#/components/parameters/order' },
          { $ref: '#/components/parameters/page' },
          { $ref: '#/components/parameters/limit' },
        ],
        responses: {
          200: { description: 'Category motorcycles list' },
        },
      },
    },
    '/api/bikes/{id}': {
      get: {
        tags: ['Bikes'],
        summary: 'Get a specific motorcycle by ID',
        parameters: [{ name: 'id', in: 'path', required: true, schema: { type: 'integer' }, example: 1 }],
        responses: {
          200: {
            description: 'Motorcycle details',
            content: {
              'application/json': {
                schema: {
                  type: 'object',
                  properties: {
                    success: { type: 'boolean', example: true },
                    data: { $ref: '#/components/schemas/Motorcycle' },
                  },
                },
              },
            },
          },
          400: { description: 'Invalid ID format' },
          404: { description: 'Motorcycle not found' },
        },
      },
    },
    '/api/brands': {
      get: {
        tags: ['Metadata'],
        summary: 'Get all brands with model counts, categories, CC range, and price range',
        responses: { 200: { description: 'List of brands' } },
      },
    },
    '/api/categories': {
      get: {
        tags: ['Metadata'],
        summary: 'Get all categories with motorcycle counts',
        responses: { 200: { description: 'List of categories' } },
      },
    },
    '/api/images/licenses': {
      get: {
        tags: ['Metadata'],
        summary: 'Get image attribution and reuse license registry for all local photos',
        responses: { 200: { description: 'List of image attributions and licenses' } },
      },
    },
    '/api/health': {
      get: {
        tags: ['Metadata'],
        summary: 'API health and dataset statistics',
        responses: { 200: { description: 'Health status and database counts' } },
      },
    },
  },
};

module.exports = swaggerDocument;
