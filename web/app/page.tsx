"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { errorClass, useAction } from "@/components/useAction";
import { api } from "@/lib/api";

type Subject = { id: string; name: string };

export default function Home() {
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const { busy, error, run } = useAction();
  const load = () => run(async () => setSubjects(await api("/subjects")));
  useEffect(() => { load(); }, []);

  function add(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const name = String(new FormData(form).get("name")).trim();
    if (name) run(async () => { await api("/subjects", { method: "POST", json: { name } }); form.reset(); setSubjects(await api("/subjects")); });
  }

  return (
    <div className="space-y-6">
      <section>
        <h1 className="text-3xl sm:text-4xl">What are you sitting for?</h1>
        <p className="text-muted mt-2 max-w-prose">
          Add a subject, upload its past question papers and your notes, and see what gets asked most,
          answered from your own pages.
        </p>
      </section>
      <form onSubmit={add} className="flex flex-col gap-2 sm:flex-row">
        <label className="sr-only" htmlFor="name">Subject name</label>
        <input id="name" name="name" className="field" placeholder="Operating Systems" maxLength={120} required />
        <button className="btn" disabled={busy}>Add subject</button>
      </form>
      {error && <p role="alert" className={errorClass}>{error}</p>}
      {subjects?.length === 0 && <p className="text-muted">No subjects yet. The first one takes about a minute.</p>}
      <ul className="divide-rule border-rule divide-y border-y">
        {subjects?.map((s) => (
          <li key={s.id}>
            <Link href={`/subjects/${s.id}`} className="hover:bg-mark/40 flex items-baseline justify-between px-2 py-4">
              <span className="font-serif text-xl">{s.name}</span>
              <span className="text-muted text-sm">Open →</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
