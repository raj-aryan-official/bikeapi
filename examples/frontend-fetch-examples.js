/**
 * Frontend Integration Examples (Vanilla JS, React, Next.js)
 * Works seamlessly with the self-hosted India Motorcycle REST API.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_BIKE_API_URL || 'http://localhost:3000';

// 1. Fetch paginated bikes with combined filters & sorting
export async function fetchBikes({
  page = 1,
  limit = 20,
  minPrice,
  maxPrice,
  minCC,
  maxCC,
  brand,
  category,
  sort = 'price',
  order = 'asc',
} = {}) {
  const params = new URLSearchParams({
    page: String(page),
    limit: String(limit),
    sort,
    order,
  });

  if (minPrice !== undefined) params.set('minPrice', String(minPrice));
  if (maxPrice !== undefined) params.set('maxPrice', String(maxPrice));
  if (minCC !== undefined) params.set('minCC', String(minCC));
  if (maxCC !== undefined) params.set('maxCC', String(maxCC));
  if (brand) params.set('brand', brand);
  if (category) params.set('category', category);

  const res = await fetch(`${API_BASE_URL}/api/bikes?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`API error (${res.status}): ${await res.text()}`);
  }
  return res.json();
}

// 2. Search bikes (e.g., ?q=r15)
export async function searchBikes(query, limit = 12) {
  const params = new URLSearchParams({ q: query, limit: String(limit) });
  const res = await fetch(`${API_BASE_URL}/api/bikes/search?${params.toString()}`);
  if (!res.ok) throw new Error(`Search failed (${res.status})`);
  return res.json();
}

// 3. Compare two or more bikes side by side
export async function compareBikes(ids = [1, 2]) {
  const res = await fetch(`${API_BASE_URL}/api/bikes/compare?ids=${ids.join(',')}`);
  if (!res.ok) throw new Error(`Compare failed (${res.status})`);
  return res.json();
}

// 4. Resolve full local image URL (mainImage is returned as '/images/...')
export function getImageUrl(relativePath) {
  if (!relativePath) return `${API_BASE_URL}/images/fallback-bike.svg`;
  if (relativePath.startsWith('http')) return relativePath;
  return `${API_BASE_URL}${relativePath}`;
}

/*
// --- React Component Example ---
import { useEffect, useState } from 'react';
import { fetchBikes, getImageUrl } from './frontend-fetch-examples';

export function BikeCatalog() {
  const [bikes, setBikes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchBikes({ minCC: 150, maxCC: 500, minPrice: 100000, maxPrice: 300000, sort: 'price', order: 'asc' })
      .then((json) => setBikes(json.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading motorcycles...</p>;

  return (
    <div className="grid grid-cols-3 gap-4">
      {bikes.map((bike) => (
        <article key={bike.id}>
          <img src={getImageUrl(bike.mainImage)} alt={`${bike.brand} ${bike.model}`} />
          <h3>{bike.brand} {bike.model} ({bike.year})</h3>
          <p>{bike.exShowroomPriceInr ? `₹${bike.exShowroomPriceInr.toLocaleString('en-IN')}` : 'Price N/A'}</p>
        </article>
      ))}
    </div>
  );
}

// --- Next.js App Router (Server Component) Example ---
export default async function BikesPage() {
  const res = await fetch(`${API_BASE_URL}/api/bikes?category=Sports&limit=10`, {
    next: { revalidate: 3600 },
  });
  const { data: sportsBikes } = await res.json();
  return sportsBikes.map((b) => `${b.brand} ${b.model}`);
}
*/
