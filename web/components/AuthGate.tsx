"use client";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { signInRequired } from "@/lib/api";

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [signedIn, setSignedIn] = useState<boolean | null>(signInRequired ? null : true);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!signInRequired) return;
    fetch("/api/session").then((r) => r.json()).then((s) => setSignedIn(s.signedIn), () => setSignedIn(false));
    const out = () => setSignedIn(false);
    window.addEventListener("signed-out", out);
    return () => window.removeEventListener("signed-out", out);
  }, []);

  // Shared question banks are readable without an account.
  if (path.startsWith("/shared/")) return children;
  if (signedIn === null) return <p className="text-muted">Loading…</p>;
  if (signedIn)
    return (
      <>
        {signInRequired && (
          <div className="mb-3 text-right print:hidden">
            <button className="btn-quiet" onClick={() => fetch("/api/session", { method: "DELETE" }).then(() => setSignedIn(false))}>Sign out</button>
          </div>
        )}
        {children}
      </>
    );

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const credentials = { email: String(form.get("email")), password: String(form.get("password")) };
    const signUp = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") === "up";
    const reply = await fetch("/api/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...credentials, signUp }),
    });
    const data = await reply.json().catch(() => ({}));
    if (data.signedIn) setSignedIn(true);
    setMessage(!reply.ok ? (data.detail ?? "Sign-in failed") : data.signedIn ? "" : "Check your email to confirm the account.");
  }

  return (
    <form onSubmit={submit} className="sheet mx-auto max-w-sm space-y-3">
      <h1 className="text-xl">Sign in</h1>
      <label className="block text-sm">Email<input className="field" name="email" type="email" required autoComplete="email" /></label>
      <label className="block text-sm">Password<input className="field" name="password" type="password" required minLength={8} autoComplete="current-password" /></label>
      <div className="flex gap-2">
        <button className="btn" value="in">Sign in</button>
        <button className="btn-quiet" value="up">Create account</button>
      </div>
      <p role="status" className="text-pen text-sm">{message}</p>
    </form>
  );
}
