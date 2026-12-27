"use client";
import { use, useEffect, useState } from "react";
import TopicBars, { type Topic } from "@/components/TopicBars";
import { api } from "@/lib/api";

export default function Shared({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const [bank, setBank] = useState<{ subject: string; topics: Topic[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api(`/shared/${encodeURIComponent(token)}`).then(setBank, (e: Error) =>
      setError(e.message === "Not found" ? "This link does not work. It may have been revoked." : e.message));
  }, [token]);

  if (error) return <p role="alert" className="text-pen">{error}</p>;
  if (!bank) return <p className="text-muted">Loading…</p>;
  return (
    <div className="space-y-4">
      <h1 className="text-3xl break-words">{bank.subject}</h1>
      <p className="text-muted text-sm">A shared question bank, read only.</p>
      {bank.topics.length === 0 && <p>No topics grouped yet.</p>}
      <TopicBars topics={bank.topics} />
    </div>
  );
}
