import { NextRequest, NextResponse } from "next/server";
import { ACCESS, REFRESH, clearSession, sameOrigin, setSession, supabase } from "@/lib/session";

const refuse = (detail: string, status: number) => NextResponse.json({ detail }, { status });

export function GET(request: NextRequest) {
  return NextResponse.json({ signedIn: request.cookies.has(REFRESH) });
}

export async function POST(request: NextRequest) {
  if (!sameOrigin(request)) return refuse("Origin not allowed", 403);
  const { email, password, signUp } = await request.json();
  const reply = await supabase(signUp ? "signup" : "token?grant_type=password", { email, password });
  const data = await reply.json();
  if (!reply.ok) return refuse(data.msg ?? data.error_description ?? "Sign-in failed", reply.status);
  // Sign-up with email confirmation returns a user but no tokens yet.
  const response = NextResponse.json({ signedIn: !!data.access_token });
  if (data.access_token) setSession(response, data);
  return response;
}

export async function DELETE(request: NextRequest) {
  if (!sameOrigin(request)) return refuse("Origin not allowed", 403);
  const access = request.cookies.get(ACCESS)?.value;
  if (access) await supabase("logout", undefined, access).catch(() => {});
  const response = new NextResponse(null, { status: 204 });
  clearSession(response);
  return response;
}
