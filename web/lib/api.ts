export const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
// Sign-in exists only when Supabase is configured; locally the API uses one fixed user.
export const signInRequired = !!process.env.NEXT_PUBLIC_SUPABASE_URL;
// With sign-in, calls go through this app's server, which holds the token. Without it, straight to the API.
const BASE = signInRequired ? "/api/pp" : API;

export async function api<T = any>(path: string, options: RequestInit & { json?: unknown; base?: string } = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.json !== undefined) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch((options.base ?? BASE) + path, {
      ...options, headers, body: options.json !== undefined ? JSON.stringify(options.json) : options.body,
    });
  } catch {
    throw new Error("Cannot reach the PaperPilot API. Is it running?");
  }
  if (!response.ok) {
    if (response.status === 401 && signInRequired) window.dispatchEvent(new Event("signed-out"));
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

/** PDFs go straight to the API: web hosts cap request bodies far below the 20 MB upload limit. */
export async function upload(subjectId: string, body: FormData) {
  const headers: Record<string, string> = {};
  if (signInRequired)
    headers["X-Upload-Ticket"] = (await api(`/subjects/${subjectId}/upload-ticket`, { method: "POST" })).ticket;
  return api(`/subjects/${subjectId}/documents`, { method: "POST", body, headers, base: API });
}
