// Thin wrapper around fetch for the FastAPI backend.
// Every call sends the mock-login user as X-User-Id and turns API errors into
// readable messages taken from FastAPI's `detail` field.

const USER_KEY = "docs.userId";

export const getUserId = () => localStorage.getItem(USER_KEY);

export function setUserId(id) {
  if (id) localStorage.setItem(USER_KEY, String(id));
  else localStorage.removeItem(USER_KEY);
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function describeError(data, res) {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // Pydantic validation errors: [{loc: ["body", "title"], msg: "..."}]
    return detail
      .map((e) => `${(e.loc || []).slice(1).join(".") || "request"}: ${e.msg}`)
      .join("; ");
  }
  return `Request failed (${res.status} ${res.statusText})`;
}

// `userId` can be passed explicitly so a save that finishes after the user
// switched accounts still goes out as the user who made the edit.
async function request(path, { method = "GET", json, form, userId } = {}) {
  const headers = {};
  const uid = userId ?? getUserId();
  if (uid) headers["X-User-Id"] = uid;

  let body;
  if (form) body = form;
  else if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }

  let res;
  try {
    res = await fetch(`/api${path}`, { method, headers, body });
  } catch {
    throw new ApiError("Can't reach the server. Is the backend running?", 0);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(describeError(data, res), res.status);
  return data;
}

export const api = {
  listUsers: () => request("/users"),
  listDocuments: () => request("/documents"),
  createDocument: (title) => request("/documents", { method: "POST", json: { title } }),
  getDocument: (id) => request(`/documents/${id}`),
  rename: (id, title, userId) =>
    request(`/documents/${id}/title`, { method: "PATCH", json: { title }, userId }),
  updateContent: (id, content_html, userId) =>
    request(`/documents/${id}/content`, { method: "PUT", json: { content_html }, userId }),
  share: (id, email) => request(`/documents/${id}/shares`, { method: "POST", json: { email } }),
  upload: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/documents/upload", { method: "POST", form });
  },
};
