import { createClient } from "@supabase/supabase-js";

export const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
// Sign-in exists only when Supabase is configured; locally the API uses one fixed user.
export const supabase = url ? createClient(url, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!) : null;

export async function api<T = any>(path: string, options: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const session = supabase ? (await supabase.auth.getSession()).data.session : null;
  if (session) headers.set("Authorization", `Bearer ${session.access_token}`);
  if (options.json !== undefined) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(API + path, {
      ...options, headers, body: options.json !== undefined ? JSON.stringify(options.json) : options.body,
    });
  } catch {
    throw new Error("Cannot reach the PaperPilot API. Is it running?");
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
