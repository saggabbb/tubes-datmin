const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '');

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      `Permintaan gagal (HTTP ${response.status})`;
    const error = new Error(typeof message === 'string' ? message : JSON.stringify(message));
    error.status = response.status;
    throw error;
  }

  return data;
}

export function fetchHealth() {
  return request('/api/health');
}

export function fetchCorpus(folder = 'documents', forceRefresh = false) {
  const params = new URLSearchParams({
    folder,
    force_refresh: String(Boolean(forceRefresh)),
  });
  return request(`/api/corpus?${params.toString()}`);
}

export function fetchDocumentPreprocess(filename, folder = 'documents') {
  const params = new URLSearchParams({ folder });
  return request(`/api/documents/${encodeURIComponent(filename)}/preprocess?${params.toString()}`);
}

export function uploadDocumentForPreprocess(file) {
  const formData = new FormData();
  formData.append('file', file);
  return request('/api/upload/preprocess', {
    method: 'POST',
    body: formData,
  });
}

export function searchDocuments({
  query,
  folder = 'documents',
  k1 = 1.5,
  b = 0.75,
  top_n = 10,
}) {
  return request('/api/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, folder, k1, b, top_n }),
  });
}

export function evaluateRetrieval({
  query,
  folder = 'documents',
  k1 = 1.5,
  b = 0.75,
  top_n = 10,
  relevant_docs = [],
  positive_only = true,
}) {
  return request('/api/evaluate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      folder,
      k1,
      b,
      top_n,
      relevant_docs,
      positive_only,
    }),
  });
}
