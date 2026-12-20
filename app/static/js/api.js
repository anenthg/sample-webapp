// @ts-check
/**
 * Small fetch wrapper: same-origin JSON requests with the CSRF header.
 */

/** @returns {string} */
function csrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta?.getAttribute("content") ?? "";
}

export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} message
   */
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

/**
 * @param {string} url
 * @param {{ method?: string }} [options]
 * @returns {Promise<any>}
 */
export async function requestJson(url, options = {}) {
  const method = options.method ?? "GET";
  /** @type {Record<string, string>} */
  const headers = { Accept: "application/json" };
  if (method !== "GET") {
    headers["X-CSRFToken"] = csrfToken();
  }
  const response = await fetch(url, { method, headers, credentials: "same-origin" });
  if (response.status === 401) {
    window.location.assign("/auth/login?next=" + encodeURIComponent(window.location.pathname));
    throw new ApiError(401, "Not signed in");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new ApiError(response.status, body.error ?? `Request failed (${response.status})`);
  }
  return body;
}
