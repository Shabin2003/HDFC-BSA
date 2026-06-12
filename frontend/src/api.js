const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function analyzeStatement(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Server error' }));
    throw new Error(error.detail || `Server error: ${response.status}`);
  }

  return response.blob();
}
