# India Motorcycle & Scooter REST API

A complete, free, self-hosted REST API built with **Node.js** and **Express.js** providing detailed specifications, ex-showroom prices in INR, and locally hosted openly-licensed images for **1,000+ motorcycles and scooters available in India**.

Zero paid APIs, zero API keys, zero external runtime image hotlinking, and zero paid database services.

---

## Key Features

- **1,000+ Real Indian Two-Wheelers** across 28 brands (`Yamaha`, `KTM`, `Honda`, `Royal Enfield`, `Bajaj`, `TVS`, `Hero`, `Suzuki`, `Kawasaki`, `BMW`, `Triumph`, `Ducati`, `Aprilia`, `Vespa`, `Harley-Davidson`, `Husqvarna`, `Jawa`, `Yezdi`, `Benelli`, `BSA`, `Ather`, `Ola Electric`, `Ultraviolette`, etc.).
- **Zero Invented Data**: Unverified specifications, unavailable prices, or unconfirmed color options are strictly stored as `null`.
- **Self-Hosted Local Images**: Real motorcycle photos downloaded from Wikimedia Commons under open reuse licences (`CC0`, `Public Domain`, `CC BY`, `CC BY-SA`, `GFDL`) stored under `public/images/bikes/`, with full attribution metadata in `data/image-licenses.json`.
- **Guaranteed Non-Broken Images**: Includes a local fallback image (`/images/fallback-bike.svg`) served automatically whenever a photo is unavailable or missing on disk.
- **Full REST Filtering, Search, Sorting & Pagination**: Combined price range, displacement (CC), brand, category, year, cooling, ABS, keyword search, multi-field sorting, and pagination.
- **Side-by-Side Comparison**: Compare 2–5 motorcycles via `/api/bikes/compare?ids=1,2`.
- **Interactive Swagger Docs**: Built-in OpenAPI 3.0 documentation at `/api-docs` and raw spec at `/api-docs.json`.
- **Frontend Ready**: CORS enabled for React, Next.js, Vue, Flutter, and mobile/web clients.

---

## Folder Structure

```text
bikeapi/
├── data/
│   ├── motorcycles.json          # Primary JSON database (1,000+ records)
│   ├── image-licenses.json       # Attribution & reuse license registry for local photos
│   ├── missing-data-report.json  # Audit report of specs/images needing manual collection
│   └── sample-import.json        # Template for importing additional motorcycles
├── examples/
│   ├── frontend-fetch-examples.js # React, Next.js, and Vanilla JS fetch examples
│   └── flutter_api_client.dart    # Flutter / Dart HTTP client example
├── public/
│   └── images/
│       ├── fallback-bike.svg      # Local SVG fallback image
│       └── bikes/                 # Locally stored CC-licensed bike photos by model family
├── scripts/
│   ├── build_dataset.py           # Reproducible dataset builder from verified sources
│   ├── fetch_commons_images.py    # Wikimedia Commons CC-licensed photo & metadata fetcher
│   └── import-bikes.js            # Node.js CLI script for importing new JSON/CSV bikes
├── src/
│   ├── config/
│   │   └── swagger.js             # OpenAPI 3.0.3 Swagger specification
│   ├── controllers/
│   │   └── bikeController.js      # HTTP request/response handlers
│   ├── middleware/
│   │   ├── errorHandler.js        # 404 & global JSON error handler
│   │   └── validate.js            # Query, ID, search, and compare input validation
│   ├── routes/
│   │   ├── bikeRoutes.js          # /api/bikes/* routes
│   │   └── metaRoutes.js          # /api/brands, /categories, /images/licenses, /health
│   ├── services/
│   │   └── bikeService.js         # Filtering, sorting, pagination, comparison logic
│   ├── utils/
│   │   └── apiResponse.js         # Standard JSON response & AppError helpers
│   ├── app.js                     # Express app, Helmet, CORS, static /images, Swagger
│   └── server.js                  # HTTP server entry point
├── tests/
│   └── api.test.js                # Automated endpoint & validation test suite
├── .env.example
├── .gitignore
├── Dockerfile
├── package.json
└── README.md
```

---

## Installation & Local Setup

### Prerequisites
- **Node.js** `>= 18.0.0` (tested on Node 24)
- **npm** `>= 9.0.0`

### Steps

```bash
# 1. Navigate into the project directory
cd bikeapi

# 2. Install dependencies
npm install

# 3. (Optional) Copy environment template
cp .env.example .env

# 4. Start the API server
npm start
# Or for auto-reload during development:
npm run dev
```

Once running:
- **API Base URL:** `http://localhost:3000`
- **Swagger Docs UI:** `http://localhost:3000/api-docs`
- **OpenAPI Spec JSON:** `http://localhost:3000/api-docs.json`
- **Health Check:** `http://localhost:3000/api/health`

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/bikes` | Get all bikes (supports combined filters, search, sorting, pagination) |
| `GET` | `/api/bikes/:id` | Get a single motorcycle by numeric ID |
| `GET` | `/api/brands` | Get all brands with model counts, categories, CC range, and price range |
| `GET` | `/api/categories` | Get all categories with counts |
| `GET` | `/api/bikes/brand/:brand` | Filter motorcycles by brand (case-insensitive) |
| `GET` | `/api/bikes/category/:category` | Filter motorcycles by category (case-insensitive) |
| `GET` | `/api/bikes/search?q=r15` | Search motorcycles by keyword |
| `GET` | `/api/bikes/compare?ids=1,2` | Compare 2–5 motorcycles side-by-side with spec highlights |
| `GET` | `/api/images/licenses` | Attribution & reuse license registry for all downloaded images |
| `GET` | `/api/health` | Service health and database statistics |
| `GET` | `/images/*` | Locally served motorcycle photos & `/images/fallback-bike.svg` |

### Supported Query Parameters on `/api/bikes`

- **Price filter:** `minPrice=100000&maxPrice=300000`
- **Displacement filter:** `minCC=150&maxCC=500`
- **Year filter:** `year=2025` or `minYear=2020&maxYear=2025`
- **Attribute filters:** `brand=Yamaha`, `category=Sports`, `abs=dual`, `cooling=liquid`, `q=r15`
- **Sorting:** `sort=price|cc|displacement|year|mileage|topSpeed|weight|power|model|brand|id` and `order=asc|desc`
- **Pagination:** `page=1&limit=20` (max `limit=100`)

#### Combined Filter Example
```bash
curl "http://localhost:3000/api/bikes?minPrice=100000&maxPrice=300000&minCC=150&maxCC=500&sort=price&order=asc&page=1&limit=20"
```

---

## Motorcycle JSON Schema

Every entry in `data/motorcycles.json` uses a consistent schema (`null` whenever a specification or price is unavailable):

```json
{
  "id": 1,
  "slug": "bmw-f-450-gs-2026",
  "brand": "BMW",
  "model": "F 450 GS",
  "year": 2026,
  "category": "Adventure",
  "exShowroomPriceInr": 470000,
  "displacementCc": 420,
  "engineType": "Twin-cylinder, 4-stroke, liquid-cooled",
  "maxPower": null,
  "maxTorque": null,
  "mileageKmpl": null,
  "topSpeedKmph": null,
  "transmission": "6-speed manual",
  "fuelTankCapacityLiters": null,
  "kerbWeightKg": null,
  "seatHeightMm": null,
  "coolingSystem": "Liquid Cooled",
  "brakingSystem": "Dual Channel ABS",
  "abs": "Dual Channel ABS",
  "availableColors": null,
  "description": "2026 BMW F 450 GS (Adventure) with 420 cc engine.",
  "mainImage": "/images/bikes/bmw-f-450-gs/main.jpg",
  "galleryImages": ["/images/bikes/bmw-f-450-gs/main.jpg"],
  "imageAttribution": {
    "source": "Wikimedia Commons",
    "license": "CC BY-SA 4.0",
    "artist": "...",
    "commonsUrl": "https://commons.wikimedia.org/wiki/File:..."
  },
  "dataSource": "Manufacturer & Indian Automotive Specifications (2025-2026)"
}
```

---

## Importing New Motorcycles

Use the built-in CLI script (`scripts/import-bikes.js`) to append new bikes from `.json` or `.csv` files without duplicating existing records:

```bash
# Preview changes without modifying motorcycles.json
node scripts/import-bikes.js --file data/sample-import.json --dry-run

# Import records into data/motorcycles.json
npm run import-bikes -- --file path/to/your-bikes.json
```

---

## Running Tests

```bash
npm test
```

The automated test suite (`tests/api.test.js`) uses Node's built-in test runner and `supertest` to verify all endpoints, filters, sorting, pagination, comparison, validation errors, CORS headers, Swagger spec, and local/fallback image serving.

---

## Free Self-Hosted Deployment

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for a complete step-by-step **Render** deployment guide (using [`render.yaml`](render.yaml) or Render Web Service) and full live API usage examples.

Because this API has **no external database** and serves images directly from disk, you can deploy it for free on any Node.js or Docker host:

### Option 1: Render (Free Web Service)
1. Push this repository to GitHub.
2. Create a **New Web Service** on [render.com](https://render.com) connected to your repo.
3. Build Command: `npm install`
4. Start Command: `npm start`
5. Plan: **Free** (Render automatically sets `PORT`).

### Option 2: Koyeb / Railway / Fly.io (Docker)
Use the included `Dockerfile`:
```bash
# Fly.io example
fly launch
fly deploy
```

### Option 3: Self-Hosted Linux VPS / Raspberry Pi
```bash
npm ci --omit=dev
PORT=3000 NODE_ENV=production node src/server.js
# Or manage with PM2:
npx pm2 start src/server.js --name bike-api
```

---

## Frontend Integration Examples

See:
- [`examples/frontend-fetch-examples.js`](examples/frontend-fetch-examples.js) (Vanilla JS, React, Next.js App Router)
- [`examples/flutter_api_client.dart`](examples/flutter_api_client.dart) (Flutter / Dart `http` client)

Quick React/JS snippet:
```js
const res = await fetch('http://localhost:3000/api/bikes?brand=Yamaha&sort=price&order=asc');
const { data, meta } = await res.json();
// Render local images by prefixing API base URL:
// `http://localhost:3000${bike.mainImage}`
```

---

## Data & Images Requiring Manual Collection

To uphold strict accuracy without inventing data, unverified specifications and missing model photos are never guessed and are stored as `null` (or `/images/fallback-bike.svg` for missing photos).

Current dataset audit (from `data/missing-data-report.json`):
- **Total motorcycles & scooters:** `1,006` across `28` brands
- **Bikes with verified local CC/Public-Domain images:** `928` (`896` downloaded photos across `353` model families in `public/images/bikes/`)
- **Bikes using fallback image (`/images/fallback-bike.svg`):** `78` (India-specific or low-volume variants without matching CC-licensed Wikimedia Commons / Openverse photos)
- **Records with `exShowroomPriceInr: null`:** `40` (legacy discontinued models without verified ex-showroom pricing)
- **Records with `displacementCc: null`:** `105` (electric two-wheelers without ICE displacement + niche legacy variants)
- **Records with `maxPower: null`:** `111`
- **Records with `mileageKmpl: null`:** `513`
- **Records with `availableColors: null`:** `286` (legacy trims without verified official paint-scheme lists)

Check `data/missing-data-report.json` (and `/api/health`) for the full audit and sample list of models awaiting manual photography or brochure spec enrichment, then use `npm run import-bikes -- --file <your-file.json>` to merge updates.
