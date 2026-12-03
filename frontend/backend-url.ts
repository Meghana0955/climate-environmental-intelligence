/**
 * Turn whatever was typed into the BACKEND_URL setting into a clean origin.
 *
 * The proxy appends "/api/..." itself, so a trailing slash, "/api", "/health" or "/docs" on the
 * setting would make every request go to a path that does not exist (the backend answers 404).
 * A missing "https://" is added.
 */
export function normalizeBackendUrl(raw: string | undefined, fallback = "http://127.0.0.1:8010"): string {
  let url = (raw ?? "").trim().replace(/^["']|["']$/g, "");
  if (!url) return fallback;
  if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
  url = url.replace(/[?#].*$/, "");
  // Remove trailing slashes and any path the proxy would double up.
  for (;;) {
    const next = url.replace(/\/+$/, "").replace(/\/(api|health|docs)$/i, "");
    if (next === url) break;
    url = next;
  }
  return url;
}
