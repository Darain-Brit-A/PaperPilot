"use client";
import { use, useEffect, useState } from "react";
import Ask from "@/components/Ask";
import Documents from "@/components/Documents";
import Mock from "@/components/Mock";
import Plan from "@/components/Plan";
import Share from "@/components/Share";
import Topics from "@/components/Topics";
import { api } from "@/lib/api";

const TABS = { Files: Documents, Ask, Topics, "Mock paper": Mock, Plan, Share };

export default function SubjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [tab, setTab] = useState<keyof typeof TABS>("Files");
  const [name, setName] = useState("");
  const [demo, setDemo] = useState(false);
  useEffect(() => {
    api("/subjects").then((all: { id: string; name: string }[]) => setName(all.find((s) => s.id === id)?.name ?? "Subject not found"), () => {});
    api("/health").then((h) => setDemo(h.llm === "demo"), () => {});
  }, [id]);
  const Current = TABS[tab];

  return (
    <div className="space-y-5">
      <h1 className="text-3xl break-words print:hidden">{name}</h1>
      {demo && (
        <p className="bg-mark rounded-md px-3 py-2 text-sm print:hidden">
          Demo mode: no Groq key, so answers are sentences picked from your notes and Tamil is not available.
        </p>
      )}
      <nav aria-label="Subject sections" className="border-rule flex gap-1 overflow-x-auto border-b print:hidden">
        {(Object.keys(TABS) as (keyof typeof TABS)[]).map((t) => (
          <button key={t} onClick={() => setTab(t)} aria-current={t === tab ? "page" : undefined}
            className="aria-[current=page]:border-pen text-muted aria-[current=page]:text-ink cursor-pointer border-b-2 border-transparent px-3 py-2 text-sm font-medium whitespace-nowrap">
            {t}
          </button>
        ))}
      </nav>
      <Current id={id} />
    </div>
  );
}
