const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const request = require('supertest');
const app = require('../src/app');

describe('India Motorcycle & Scooter REST API', () => {
  it('GET / returns API metadata and discovery links', async () => {
    const res = await request(app).get('/');
    assert.equal(res.status, 200);
    assert.equal(res.body.success, true);
    assert.equal(res.body.documentation, '/api-docs');
  });

  it('GET /api/health returns database stats with >= 1000 bikes', async () => {
    const res = await request(app).get('/api/health');
    assert.equal(res.status, 200);
    assert.equal(res.body.success, true);
    assert.equal(res.body.data.status, 'ok');
    assert.ok(res.body.data.database.totalMotorcycles >= 1000, 'Expected at least 1000 motorcycles');
    assert.ok(res.body.data.database.totalBrands >= 20, 'Expected at least 20 brands');
  });

  it('GET /api/bikes returns paginated motorcycles with default limit 20', async () => {
    const res = await request(app).get('/api/bikes');
    assert.equal(res.status, 200);
    assert.equal(res.body.success, true);
    assert.equal(res.body.data.length, 20);
    assert.equal(res.body.meta.page, 1);
    assert.equal(res.body.meta.limit, 20);
    assert.ok(res.body.meta.total >= 1000);

    const sample = res.body.data[0];
    assert.ok('id' in sample);
    assert.ok('brand' in sample);
    assert.ok('model' in sample);
    assert.ok('year' in sample);
    assert.ok('category' in sample);
    assert.ok('exShowroomPriceInr' in sample);
    assert.ok('displacementCc' in sample);
    assert.ok('mainImage' in sample);
    assert.ok(Array.isArray(sample.galleryImages));
  });

  it('GET /api/bikes?page=2&limit=10 supports pagination', async () => {
    const res = await request(app).get('/api/bikes?page=2&limit=10');
    assert.equal(res.status, 200);
    assert.equal(res.body.data.length, 10);
    assert.equal(res.body.meta.page, 2);
    assert.equal(res.body.meta.limit, 10);
    assert.equal(res.body.meta.hasPrevPage, true);
  });

  it('GET /api/bikes/:id returns a specific motorcycle and 404/400 on bad IDs', async () => {
    const okRes = await request(app).get('/api/bikes/1');
    assert.equal(okRes.status, 200);
    assert.equal(okRes.body.data.id, 1);

    const notFound = await request(app).get('/api/bikes/9999999');
    assert.equal(notFound.status, 404);
    assert.equal(notFound.body.success, false);

    const badId = await request(app).get('/api/bikes/abc');
    assert.equal(badId.status, 400);
    assert.equal(badId.body.success, false);
  });

  it('GET /api/brands returns all brands with counts and ranges', async () => {
    const res = await request(app).get('/api/brands');
    assert.equal(res.status, 200);
    assert.equal(res.body.success, true);
    const brandNames = res.body.data.map((b) => b.brand);
    for (const expected of ['Yamaha', 'KTM', 'Honda', 'Royal Enfield', 'Bajaj', 'TVS', 'Hero', 'Suzuki', 'Kawasaki', 'BMW', 'Triumph', 'Ducati']) {
      assert.ok(brandNames.includes(expected), `Missing brand: ${expected}`);
    }
  });

  it('GET /api/bikes/brand/:brand filters case-insensitively', async () => {
    const res = await request(app).get('/api/bikes/brand/royal%20enfield?limit=50');
    assert.equal(res.status, 200);
    assert.ok(res.body.data.length > 0);
    assert.ok(res.body.data.every((b) => b.brand === 'Royal Enfield'));
  });

  it('GET /api/bikes/category/:category filters by category', async () => {
    const res = await request(app).get('/api/bikes/category/scooter?limit=50');
    assert.equal(res.status, 200);
    assert.ok(res.body.data.length > 0);
    assert.ok(res.body.data.every((b) => b.category.toLowerCase() === 'scooter'));
  });

  it('GET /api/bikes/search?q=r15 finds matching models and rejects empty query', async () => {
    const res = await request(app).get('/api/bikes/search?q=r15');
    assert.equal(res.status, 200);
    assert.ok(res.body.data.length > 0);
    assert.ok(res.body.data.some((b) => b.model.toLowerCase().includes('r15')));

    const bad = await request(app).get('/api/bikes/search');
    assert.equal(bad.status, 400);
  });

  it('GET /api/bikes supports price, CC, sorting, and combined filters', async () => {
    const res = await request(app).get(
      '/api/bikes?minPrice=100000&maxPrice=300000&minCC=150&maxCC=500&sort=price&order=asc&limit=30'
    );
    assert.equal(res.status, 200);
    assert.ok(res.body.data.length > 0);

    let prevPrice = -Infinity;
    for (const bike of res.body.data) {
      assert.ok(bike.exShowroomPriceInr >= 100000 && bike.exShowroomPriceInr <= 300000);
      assert.ok(bike.displacementCc >= 150 && bike.displacementCc <= 500);
      assert.ok(bike.exShowroomPriceInr >= prevPrice, 'Expected ascending price order');
      prevPrice = bike.exShowroomPriceInr;
    }
  });

  it('GET /api/bikes/compare?ids=1,2 compares motorcycles side by side', async () => {
    const res = await request(app).get('/api/bikes/compare?ids=1,2');
    assert.equal(res.status, 200);
    assert.equal(res.body.data.count, 2);
    assert.equal(res.body.data.bikes.length, 2);
    assert.ok(res.body.data.highlights);

    const bad = await request(app).get('/api/bikes/compare?ids=1');
    assert.equal(bad.status, 400);

    const missing = await request(app).get('/api/bikes/compare?ids=1,9999999');
    assert.equal(missing.status, 404);
  });

  it('Validates invalid filter ranges and returns 400', async () => {
    const r1 = await request(app).get('/api/bikes?minPrice=500000&maxPrice=100000');
    assert.equal(r1.status, 400);

    const r2 = await request(app).get('/api/bikes?minCC=500&maxCC=100');
    assert.equal(r2.status, 400);

    const r3 = await request(app).get('/api/bikes?sort=unknownField');
    assert.equal(r3.status, 400);

    const r4 = await request(app).get('/api/bikes?limit=500');
    assert.equal(r4.status, 400);
  });

  it('Serves verified local bike images, fallback SVG image, and missing paths safely without 404s', async () => {
    const listRes = await request(app).get('/api/bikes?limit=50');
    const bikeWithPhoto = listRes.body.data.find((b) => b.mainImage.startsWith('/images/bikes/'));
    assert.ok(bikeWithPhoto, 'Expected at least one bike with a locally stored photo');

    const imgRes = await request(app).get(bikeWithPhoto.mainImage);
    assert.equal(imgRes.status, 200);
    assert.match(imgRes.headers['content-type'], /^image\//);

    const fallback = await request(app).get('/images/fallback-bike.svg');
    assert.equal(fallback.status, 200);
    assert.match(fallback.headers['content-type'], /svg/);

    const missingBikeImg = await request(app).get('/images/bikes/non-existent-model/main.jpg');
    assert.equal(missingBikeImg.status, 200);
    assert.equal(missingBikeImg.headers['x-image-fallback'], 'true');
  });

  it('Exposes CORS headers, Swagger UI/spec, and image licenses registry', async () => {
    const swaggerJson = await request(app).get('/api-docs.json');
    assert.equal(swaggerJson.status, 200);
    assert.equal(swaggerJson.body.openapi, '3.0.3');
    assert.ok(swaggerJson.headers['access-control-allow-origin']);

    const swaggerUi = await request(app).get('/api-docs/');
    assert.equal(swaggerUi.status, 200);
    assert.match(swaggerUi.text, /Swagger UI/i);

    const licenses = await request(app).get('/api/images/licenses');
    assert.equal(licenses.status, 200);
    assert.equal(licenses.body.success, true);
    assert.ok(licenses.body.data.length > 0);
  });
});
