"use client";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { supabase } from "@/lib/api";

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const [signedIn, setSignedIn] = useState<boolean | null>(supabase ? null : true);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => setSignedIn(!!data.session));
    const { data } = supabase.auth.onAuthStateChange((_, session) => setSignedIn(!!session));
    return () => data.subscription.unsubscribe();
  }, []);

  // Shared question banks are readable without an account.
  if (path.startsWith("/shared/")) return children;
  if (signedIn === null) return <p className="text-muted">Loading…</p>;
  if (signedIn)
    return (
      <>
        {supabase && (
          <div className="mb-3 text-right print:hidden">
            <button className="btn-quiet" onClick={() => supabase!.auth.signOut()}>Sign out</button>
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
    const { error } = signUp
      ? await supabase!.auth.signUp(credentials)
      : await supabase!.auth.signInWithPassword(credentials);
    setMessage(error ? error.message : signUp ? "Check your email to confirm the account." : "");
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
