# Deployment & Usage Guide (Render)

This guide explains how to deploy the **India Motorcycle & Scooter REST API** to **Render** (Free Tier) and how to query the live API and images from your web or mobile apps.

---

## Part 1: Deploying on Render (Free Tier)

Because this project uses a local JSON database (`data/motorcycles.json`) and serves images directly from `public/images/`, **you do not need any external database, S3 bucket, or paid API keys**.

### Option A: Deploy via Render Dashboard (Recommended)

1. Sign in to [https://render.com](https://render.com) with your GitHub account.
2. Click **New +** → **Web Service**.
3. Connect and select the **`raj-aryan-official/bikeapi`** GitHub repository.
4. Configure the service settings:
   - **Name:** `india-motorcycle-api` (or any name you prefer)
   - **Language / Runtime:** `Node`
   - **Branch:** `main`
   - **Root Directory:** *(leave blank)*
   - **Build Command:** `npm install`
   - **Start Command:** `npm start`
   - **Instance Type:** `Free`
5. Expand **Advanced** and set:
   - **Health Check Path:** `/api/health`
   - **Environment Variables:**
     - `NODE_ENV` = `production`
     - `CORS_ORIGIN` = `*` *(or your frontend domain, e.g. `https://myapp.vercel.app`, comma-separated for multiple domains)*
     - *(Do **not** hardcode `PORT` — Render injects `PORT` automatically and `src/server.js` reads `process.env.PORT`.)*
6. Click **Create Web Service**.

Render will clone the repository, install dependencies, and start the server. Once live, your base URL will look like:

```text
https://india-motorcycle-api.onrender.com
```

### Option B: Deploy with Render Blueprint (`render.yaml`)

This repository includes a [`render.yaml`](render.yaml) file preconfigured for Render's Free Node Web Service:

1. In Render, click **New +** → **Blueprint**.
2. Select **`raj-aryan-official/bikeapi`**.
3. Review the `india-motorcycle-api` service and click **Apply**.

---

### Verify Your Deployment

Replace `https://india-motorcycle-api.onrender.com` with your actual Render URL and test:

1. **Health & Dataset Check:**
   `GET https://india-motorcycle-api.onrender.com/api/health`
   Should return `200 OK` with database counts (`1,006` motorcycles, `28` brands, `928` bikes with verified local images).
2. **Interactive Swagger Docs:**
   Open `https://india-motorcycle-api.onrender.com/api-docs` in your browser.
3. **Sample Bikes Request:**
   `GET https://india-motorcycle-api.onrender.com/api/bikes?page=1&limit=5`
4. **Local Image Serving Check:**
   Open `https://india-motorcycle-api.onrender.com/images/fallback-bike.svg` or any `mainImage` path returned by `/api/bikes`.

---

### Render Free Tier Notes

- **Cold Starts:** Render Free web services spin down after 15 minutes of no incoming traffic; the first request after sleep can take ~30–50 seconds.
- **Persistence:** Any changes pushed to `main` on GitHub automatically trigger a fresh Render deploy. Do not rely on runtime writes to disk on Render's ephemeral filesystem; instead, import new bikes locally using `npm run import-bikes` and push to GitHub.

---

## Part 2: How to Use This API

Assume your deployed base URL is:
```text
BASE_URL = https://india-motorcycle-api.onrender.com
```
*(Or `http://localhost:3000` when running locally.)*

### 1. Core Endpoints

| Endpoint | Purpose | Example URL |
| :--- | :--- | :--- |
| `GET /api/bikes` | List bikes with filters, search, sort & pagination | `/api/bikes?page=1&limit=20` |
| `GET /api/bikes/:id` | Get full details of one motorcycle by ID | `/api/bikes/1` |
| `GET /api/brands` | Get all 28 brands + counts, price & CC ranges | `/api/brands` |
| `GET /api/categories` | Get all 12 categories + counts | `/api/categories` |
| `GET /api/bikes/brand/:brand` | Filter bikes by brand (case-insensitive) | `/api/bikes/brand/Royal%20Enfield` |
| `GET /api/bikes/category/:category` | Filter bikes by category (case-insensitive) | `/api/bikes/category/Sports` |
| `GET /api/bikes/search?q=...` | Search across brand, model, category, year, engine | `/api/bikes/search?q=r15` |
| `GET /api/bikes/compare?ids=1,2` | Compare 2–5 bikes side by side with highlights | `/api/bikes/compare?ids=1,2` |
| `GET /api/images/licenses` | Attribution & reuse license registry for photos | `/api/images/licenses` |
| `GET /api/health` | Service status, uptime & dataset statistics | `/api/health` |
| `GET /api-docs` | Interactive Swagger API explorer | `/api-docs` |

---

### 2. Filtering, Searching, Sorting & Pagination

All list endpoints (`/api/bikes`, `/api/bikes/search`, `/api/bikes/brand/:brand`, `/api/bikes/category/:category`) support combining query parameters:

- **Price Range (INR):** `minPrice=100000&maxPrice=300000`
- **Engine Capacity (CC):** `minCC=150&maxCC=500`
- **Year Filters:** `year=2025` or `minYear=2020&maxYear=2025`
- **Attribute Filters:**
  - `brand=Yamaha` (supports comma-separated, e.g. `brand=Yamaha,KTM`)
  - `category=Sports` (supports comma-separated, e.g. `category=Sports,Naked`)
  - `abs=dual` (`dual`, `single`, `switchable`)
  - `cooling=liquid` (`liquid`, `air`, `oil`, `fan`)
- **Keyword Search:** `q=classic`
- **Sorting:**
  - `sort`: `id`, `price`, `cc`, `displacement`, `year`, `mileage`, `topSpeed`, `weight`, `power`, `model`, `brand`
  - `order`: `asc` or `desc`
- **Pagination:**
  - `page`: `1` (default `1`)
  - `limit`: `20` (default `20`, max `100`)

#### Combined cURL Examples

```bash
# 1. Bikes between ₹1L–₹3L and 150cc–500cc, sorted cheapest first
curl "https://india-motorcycle-api.onrender.com/api/bikes?minPrice=100000&maxPrice=300000&minCC=150&maxCC=500&sort=price&order=asc&page=1&limit=20"

# 2. Search for R15 models
curl "https://india-motorcycle-api.onrender.com/api/bikes/search?q=r15"

# 3. Filter by brand + sort by year descending
curl "https://india-motorcycle-api.onrender.com/api/bikes/brand/Royal%20Enfield?sort=year&order=desc"

# 4. Compare two motorcycles side-by-side
curl "https://india-motorcycle-api.onrender.com/api/bikes/compare?ids=1,2"
```

---

### 3. Using Images in Your Frontend

Every motorcycle object returns relative image paths:
```json
{
  "mainImage": "/images/bikes/yamaha-yzf-r15/main.jpg",
  "galleryImages": [
    "/images/bikes/yamaha-yzf-r15/main.jpg",
    "/images/bikes/yamaha-yzf-r15/gallery-1.jpg"
  ],
  "imageAttribution": {
    "source": "Wikimedia Commons",
    "license": "CC BY-SA 4.0",
    "artist": "...",
    "commonsUrl": "https://commons.wikimedia.org/wiki/File:..."
  }
}
```

Prefix `mainImage` and `galleryImages` entries with your API base URL:

```js
const imageUrl = `https://india-motorcycle-api.onrender.com${bike.mainImage}`;
```

- Bikes without a verified CC photo return `"/images/fallback-bike.svg"`.
- Cross-origin image embedding (`<img src="...">`) works out of the box (`Cross-Origin-Resource-Policy: cross-origin`).
- If you display CC-licensed images publicly, retain attribution using `bike.imageAttribution` or `/api/images/licenses`.

---

### 4. Response Format & Error Handling

#### Success Response (`200 OK`)
```json
{
  "success": true,
  "data": [ ... ],
  "meta": {
    "total": 1006,
    "page": 1,
    "limit": 20,
    "totalPages": 51,
    "hasNextPage": true,
    "hasPrevPage": false,
    "sort": "id",
    "order": "asc"
  }
}
```

#### Error Response (`400 Bad Request` / `404 Not Found`)
```json
{
  "success": false,
  "error": {
    "statusCode": 400,
    "message": "'minPrice' cannot be greater than 'maxPrice'."
  }
}
```

*(Note: Any specification or price not verified from manufacturer sources is returned as `null` rather than invented—handle `null` gracefully in your UI, e.g. `bike.exShowroomPriceInr ? '₹' + bike.exShowroomPriceInr.toLocaleString('en-IN') : 'N/A'`.)*

---

### 5. Frontend Quick Snippets

#### React / Next.js
```js
const API = 'https://india-motorcycle-api.onrender.com';

export async function getBikes() {
  const res = await fetch(`${API}/api/bikes?minCC=150&maxCC=500&sort=price&order=asc&limit=20`);
  if (!res.ok) throw new Error('Failed to fetch motorcycles');
  return res.json(); // { success, data, meta }
}
```

#### Flutter / Dart
```dart
final uri = Uri.parse('https://india-motorcycle-api.onrender.com/api/bikes').replace(
  queryParameters: {'brand': 'Yamaha', 'sort': 'price', 'order': 'asc'},
);
final response = await http.get(uri);
```

See [`examples/frontend-fetch-examples.js`](examples/frontend-fetch-examples.js) and [`examples/flutter_api_client.dart`](examples/flutter_api_client.dart) for complete client implementations.

---

### 6. Updating Data & Redeploying

To add new motorcycles locally and push them to Render:

```bash
# 1. Add motorcycles from your JSON or CSV file
npm run import-bikes -- --file path/to/new-bikes.json

# 2. Run tests before pushing
npm test

# 3. Commit and push to GitHub (Render auto-redeploys)
git add data/motorcycles.json
git commit -m "Add new motorcycle specifications"
git push origin main
```
