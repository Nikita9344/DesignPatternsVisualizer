// Thin wrappers over the JSON API. Nothing here knows how anything is drawn.

async function getJson(url) {
  const response = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body && body.detail) detail = body.detail;
    } catch (error) {
      // Response had no JSON body; the status line is the best we have.
    }
    throw new Error(detail);
  }
  return response.json();
}

export const fetchRoles = () => getJson('/api/roles');
export const fetchPatterns = () => getJson('/api/patterns');
export const fetchPattern = (patternId) =>
  getJson(`/api/patterns/${encodeURIComponent(patternId)}`);
