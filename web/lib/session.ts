// Server only. Sign-in tokens live in httpOnly cookies, so page scripts can never read them.
import { NextRequest, NextResponse } from "next/server";

export const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
export const ACCESS = "pp_access";
export const REFRESH = "pp_refresh";

export type Tokens = { access_token: string; refresh_token: string; expires_in: number };

export function supabase(path: string, body?: unknown, token?: string) {
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;
  return fetch(`${process.env.NEXT_PUBLIC_SUPABASE_URL}/auth/v1/${path}`, {
    method: "POST",
    cache: "no-store",
    headers: { apikey: key, Authorization: `Bearer ${token ?? key}`, "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
}

const options = { httpOnly: true, sameSite: "strict", path: "/api", secure: process.env.NODE_ENV === "production" } as const;

export function setSession(response: NextResponse, tokens: Tokens) {
  response.cookies.set(ACCESS, tokens.access_token, { ...options, maxAge: Math.max(tokens.expires_in - 30, 1) });
  response.cookies.set(REFRESH, tokens.refresh_token, { ...options, maxAge: 60 * 60 * 24 * 30 });
}

export function clearSession(response: NextResponse) {
  for (const name of [ACCESS, REFRESH]) response.cookies.set(name, "", { ...options, maxAge: 0 });
}

/** Cookies are sent automatically, so a write must prove it came from our own pages. */
export function sameOrigin(request: NextRequest) {
  const origin = request.headers.get("origin");
  return !!origin && URL.parse(origin)?.host === request.headers.get("host");
}
