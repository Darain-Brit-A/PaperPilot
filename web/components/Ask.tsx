import { useState } from "react";
import { api } from "@/lib/api";
import { errorClass, useAction } from "./useAction";

type Answer = { answerable: boolean; translated: boolean; demo: boolean; claims: { text: string; quote: string; page: number; filename: string }[] };

export default function Ask({ id }: { id: string }) {
  const [lang, setLang] = useState<"en" | "ta">("en");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const { busy, error, run } = useAction();

  function ask(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const question = String(new FormData(e.currentTarget).get("question")).trim();
    if (question) run(async () => { setAnswer(null); setAnswer(await api(`/subjects/${id}/ask`, { method: "POST", json: { question, lang } })); });
  }

  return (
    <div className="space-y-4">
      <form onSubmit={ask} className="sheet space-y-3">
        <label className="block text-sm font-medium">
          Ask your notes (English or Tamil)
          <textarea name="question" className="field mt-1" rows={3} maxLength={1000} required placeholder="What are the four conditions for deadlock?" />
        </label>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <fieldset className="flex gap-4 text-sm">
            <legend className="sr-only">Answer language</legend>
            <label><input type="radio" checked={lang === "en"} onChange={() => setLang("en")} /> English</label>
            <label><input type="radio" checked={lang === "ta"} onChange={() => setLang("ta")} /> <span lang="ta">தமிழ்</span></label>
          </fieldset>
          <button className="btn" disabled={busy}>{busy ? "Looking through your notes…" : "Answer"}</button>
        </div>
        {error && <p role="alert" className={errorClass}>{error}</p>}
      </form>
      <div aria-live="polite">
        {answer && !answer.answerable && (
          <div className="sheet">
            <h2 className="text-xl">Not in your notes</h2>
            <p className="text-muted text-sm">No passage in the uploaded notes supports an answer, so none is given.</p>
            {answer.demo && <p className="text-pen mt-2 text-sm">Demo mode only matches English words, so it can miss answers that are there. Add a Groq key for real answers and Tamil.</p>}
          </div>
        )}
        {answer?.answerable && (
          <ol className="sheet divide-rule divide-y">
            {lang === "ta" && !answer.translated && <li className="text-pen pb-3 text-sm">Tamil translation was not available, so this is in English.</li>}
            {answer.claims.map((c, i) => (
              <li key={i} className="grid gap-2 py-4 first:pt-0 last:pb-0 sm:grid-cols-[1fr_14rem]">
                <p lang={answer.translated ? "ta" : "en"} className="leading-relaxed">{c.text}</p>
                <aside className="border-pen text-muted border-l-2 pl-3 text-sm">
                  <p className="text-ink font-medium">Page {c.page}</p>
                  <p className="break-words">{c.filename}</p>
                  <q className="mt-1 block italic">{c.quote}</q>
                </aside>
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  );
}
