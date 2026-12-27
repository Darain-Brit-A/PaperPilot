// Forwards the browser's calls to the FastAPI backend, adding the token from the httpOnly cookie.
import { NextRequest, NextResponse } from "next/server";
import { ACCESS, API, REFRESH, Tokens, clearSession, sameOrigin, setSession, supabase } from "@/lib/session";

async function forward(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const { path } = await params;
  if (request.method !== "GET" && !sameOrigin(request))
    return NextResponse.json({ detail: "Origin not allowed" }, { status: 403 });
  if (path.some((part) => part === "." || part === ".."))
    return NextResponse.json({ detail: "Not found" }, { status: 404 });

  let access = request.cookies.get(ACCESS)?.value;
  const refresh = request.cookies.get(REFRESH)?.value;
  let renewed: Tokens | null = null;
  let expired = false;
  if (!access && refresh) {
    const reply = await supabase("token?grant_type=refresh_token", { refresh_token: refresh });
    if (reply.ok) {
      renewed = await reply.json();
      access = renewed!.access_token;
    } else expired = reply.status < 500;
  }

  const headers = new Headers();
  const type = request.headers.get("content-type");
  if (type) headers.set("Content-Type", type);
  if (access) headers.set("Authorization", `Bearer ${access}`);
  const upstream = await fetch(`${API}/${path.map(encodeURIComponent).join("/")}`, {
    method: request.method,
    headers,
    body: request.method === "GET" ? undefined : await request.arrayBuffer(),
    cache: "no-store",
  });

  const response = new NextResponse(upstream.status === 204 ? null : await upstream.arrayBuffer(), {
    status: upstream.status,
    headers: { "Content-Type": upstream.headers.get("content-type") ?? "application/json" },
  });
  if (renewed) setSession(response, renewed);
  if (expired) clearSession(response);
  return response;
}

export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };
