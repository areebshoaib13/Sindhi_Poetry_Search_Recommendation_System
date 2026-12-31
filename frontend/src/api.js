const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request(path) {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errData = await response.json();
      if (errData?.detail) detail = errData.detail;
    } catch {
      // ignore non-JSON errors
    }
    throw new Error(detail);
  }
  return response.json();
}

export function fetchHealth() {
  return request("/api/health");
}

export function fetchStatistics() {
  return request("/api/statistics");
}

export function fetchCategories() {
  return request("/api/categories");
}

export function fetchFeaturedPoetry() {
  return request("/api/poetry?featured=true");
}

export function fetchPoetryDetail(id) {
  return request(`/api/poetry/${id}`);
}

export function searchPoetry({ q = "", category = "", melody = "", page = 1, limit = 12 }) {
  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (category.trim()) params.set("category", category.trim());
  if (melody.trim()) params.set("melody", melody.trim());
  params.set("page", String(page));
  params.set("limit", String(limit));
  return request(`/api/search?${params.toString()}`);
}

export function fetchRecommendations(id, limit = 6) {
  return request(`/api/recommendations/${id}?limit=${limit}`);
}
